"""
vark_support.py — VARK-adapted extras for the AI Learning Assistant.

After the text answer, pages/chatbot.py calls render_vark_extras(), which shows
the cadet's preferred learning aids first and the rest in a "More ways to learn"
expander:

  Aural       🔊 Listen button: reads the answer aloud with the browser's
              built-in speech (Web Speech API) — works offline on the LAN.
  Visual      textbook diagrams for the question (large) + video links
  Kinesthetic video links + a hands-on "try it" nudge toward the practice quiz
  Read/Write  the answer as downloadable notes

Textbook diagrams (find_textbook_figures) are shown to every cadet: the figures
on the textbook pages that the answer was retrieved from, cut out of the book
PDF on the server. Falls back to the old static/images/<stem>/pg<N>_visual.png.

Video links come from video_library.json (built from Video_Library_link.csv by
build_video_library.py), filtered to the cadet's stream.
"""
import html
import io
import json
import os
import re
import sqlite3

import streamlit as st
import streamlit.components.v1 as components

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "sahayak.db")
VIDEO_LIBRARY_PATH = os.path.join(BASE_DIR, "video_library.json")

VARK_STYLES = {"V": "Visual", "A": "Aural", "R": "Read/Write", "K": "Kinesthetic"}
VARK_ICONS = {"V": "👁️", "A": "🎧", "R": "📝", "K": "🛠️"}

MAX_FIGURES = 3          # figures shown per answer
MIN_FIG_SIDE = 80        # px (PDF points) — smaller images are icons/logos
FIG_ZOOM = 2.0           # render scale for cut-out figures


# ── Learning style ────────────────────────────────────────────────────────────
def get_vark_style(username):
    """Return 'V' / 'A' / 'R' / 'K' for this cadet, or '' if not set."""
    if not username:
        return ""
    try:
        with sqlite3.connect(DB_PATH) as conn:
            cols = [r[1] for r in conn.execute("PRAGMA table_info(users)").fetchall()]
            if "vark_style" not in cols:
                return ""
            row = conn.execute("SELECT vark_style FROM users WHERE username=?", (username,)).fetchone()
        return (row[0] or "").strip().upper()[:1] if row else ""
    except Exception:
        return ""


def vark_label(code):
    return VARK_STYLES.get(code, "Not assigned")


# ── Plain text for speech / notes ─────────────────────────────────────────────
def answer_to_plain_text(md):
    t = md or ""
    t = re.sub(r"```.*?```", " ", t, flags=re.S)                 # code / ASCII diagrams
    t = re.sub(r"\$\$.*?\$\$", " (see the equation on screen) ", t, flags=re.S)
    t = re.sub(r"\$([^$]+)\$", r"\1", t)
    t = re.sub(r"\\[a-zA-Z]+", " ", t)                            # leftover LaTeX commands
    t = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", t)                   # images
    t = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", t)                # links
    t = re.sub(r"<[^>]+>", " ", t)                                # html
    t = re.sub(r"[#*_>`|{}]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


# ── 🔊 Speaker button ─────────────────────────────────────────────────────────
def render_speaker_button(answer_md, key):
    text = answer_to_plain_text(answer_md)
    if not text:
        return
    js_text = json.dumps(text)
    components.html(f"""
<div style="font-family:Rajdhani,sans-serif;display:flex;gap:8px;align-items:center;">
  <button id="play_{key}" style="background:linear-gradient(90deg,#c9a45c,#f5d98a);border:none;border-radius:8px;
      padding:7px 16px;font-weight:700;font-size:15px;color:#241a08;cursor:pointer;">🔊 Listen</button>
  <button id="stop_{key}" style="background:rgba(201,164,92,0.15);border:1px solid #c9a45c;border-radius:8px;
      padding:7px 14px;font-weight:700;font-size:15px;color:#f5d98a;cursor:pointer;">⏹ Stop</button>
  <span id="msg_{key}" style="color:#c9f0d6;font-size:13px;"></span>
</div>
<script>
(function() {{
  const text = {js_text};
  const synth = window.speechSynthesis;
  const msg = document.getElementById("msg_{key}");
  if (!synth) {{ msg.textContent = "This browser cannot read aloud."; return; }}
  function pickVoice() {{
    const v = synth.getVoices();
    return v.find(x => x.localService && /en[-_]IN/i.test(x.lang))
        || v.find(x => x.localService && /^en/i.test(x.lang))
        || v.find(x => /^en/i.test(x.lang)) || null;
  }}
  document.getElementById("play_{key}").onclick = function() {{
    synth.cancel();
    // Long answers: speak sentence by sentence (some browsers stop after ~15 s)
    const parts = text.match(/[^.!?]+[.!?]*/g) || [text];
    const voice = pickVoice();
    parts.forEach(function(p) {{
      const u = new SpeechSynthesisUtterance(p.trim());
      if (voice) u.voice = voice;
      u.rate = 0.95;
      synth.speak(u);
    }});
    msg.textContent = "Reading the answer…";
  }};
  document.getElementById("stop_{key}").onclick = function() {{ synth.cancel(); msg.textContent = ""; }};
}})();
</script>""", height=52)


# ── 🎬 Video links ────────────────────────────────────────────────────────────
# video_library.json is built from Video_Library_link.csv by build_video_library.py:
# each video has its course codes, topics and keywords; each course has the
# streams (ACE / ECE / ME) and semester from the AT 2025 B.Tech syllabus.
_STOP = set("""a an and the of in on for to with by from as at or is are be it its into
what why how when which who whom does do did can could should would will explain
describe define state derive find give show write list between difference using use
about this that these those me my i you your please briefly detail details example
examples""".split())


def _nk(s):
    return re.sub(r"[^a-z0-9]+", " ", (s or "").lower()).strip()


def _toks(s):
    return {w for w in _nk(s).split() if w not in _STOP and len(w) > 1}


@st.cache_resource(show_spinner=False)
def _load_video_library(mtime):
    try:
        with open(VIDEO_LIBRARY_PATH, encoding="utf-8") as f:
            lib = json.load(f)
    except Exception:
        return []
    courses = lib.get("courses", {})
    index = []
    for v in lib.get("videos", []):
        cs = [courses.get(c, {}) for c in v.get("courses", [])]
        index.append({
            "v": v,
            "kws": [(" " + k + " ", len(k.split())) for k in {_nk(x) for x in v.get("keywords", [])} if k],
            "topic_toks": set().union(*(_toks(t) for t in v.get("topics", []))) if v.get("topics") else set(),
            "course_toks": set().union(*(_toks(c.get("name", "")) for c in cs)) if cs else set(),
            "streams": {s for c in cs for s in c.get("streams", [])},
            "sems": {c.get("semester") for c in cs if c.get("semester")},
        })
    return index


def find_videos(question, subject, stream="", term="", limit=3):
    """Return up to `limit` video dicts for this question, best first.

    Only videos of courses in the cadet's stream (or common courses) are used;
    a cadet with no stream yet (Term 1) sees all. Ranked by keyword phrases
    found in the question, topic words shared with it, a match between the
    course name and the dashboard subject, and the cadet's current semester."""
    mtime = os.path.getmtime(VIDEO_LIBRARY_PATH) if os.path.exists(VIDEO_LIBRARY_PATH) else 0
    index = _load_video_library(mtime)
    if not index:
        return []
    q = " " + _nk(question) + " "
    q_toks = _toks(question)
    subj_toks = _toks(subject)
    m = re.search(r"\d+", term or "")
    sem = int(m.group()) if m else None
    stream = (stream or "").upper()
    scored = []
    for e in index:
        if stream and e["streams"] and stream not in e["streams"]:
            continue
        kw = sum(n for k, n in e["kws"] if k in q)
        topic = len(q_toks & e["topic_toks"])
        if not kw and not topic:
            continue
        score = kw + 0.75 * topic
        if subj_toks and e["course_toks"] and subj_toks & e["course_toks"]:
            score += 2
        if sem and sem in e["sems"]:
            score += 1
        if score >= 2.5:
            scored.append((score, e["v"]))
    scored.sort(key=lambda x: -x[0])
    return [v for _, v in scored[:limit]]


def render_video_links(question, subject):
    vids = find_videos(question, subject,
                       stream=st.session_state.get("stream", ""),
                       term=st.session_state.get("selected_term", "") or st.session_state.get("term", ""))
    if not vids:
        st.caption("🎬 No video in the library matches this question yet.")
        return
    st.markdown("**🎬 Videos on this topic**")
    for v in vids:
        topic = (v.get("topics") or [""])[0]
        # AT 2025 codes (e.g. EC3SGS) before older-scheme codes (e.g. PCL402)
        codes = sorted(v.get("courses", []), key=lambda c: 0 if re.match(r"^[A-Z]{2}\d", c) else 1)
        extra = " · ".join(x for x in [", ".join(codes[:3]),
                                        topic if topic != v.get("title") else ""] if x)
        line = f"▶️ [{v.get('title') or topic or 'Video'}]({v['url']})"
        if extra:
            line += (f"  \n<span style='font-size:12px;color:rgba(245,233,200,0.65);'>"
                     f"{html.escape(extra)}</span>")
        st.markdown(line, unsafe_allow_html=True)


# ── 📐 Textbook diagrams ──────────────────────────────────────────────────────
def find_book_pdf(base_dir, term, subject, manual, stem):
    """Locate the textbook PDF behind a FAISS stem (same rules as Study Materials)."""
    try:
        from subject_catalog import find_term_pdfs, pdf_matches_subject, _nk as cat_nk
    except Exception:
        return None
    stems = {cat_nk(x) for x in (stem, manual) if x}
    for fname, full in find_term_pdfs(base_dir, term):
        if pdf_matches_subject(fname, subject or "", stems):
            return full
    return None


@st.cache_data(show_spinner=False, max_entries=256)
def _page_figures(pdf_path, page_no, mtime):
    """PNG bytes of the figures on one (1-based) page: embedded images and
    vector-drawn diagrams, each cut out with a small margin."""
    import fitz
    out = []
    doc = fitz.open(pdf_path)
    try:
        if not (1 <= page_no <= len(doc)):
            return out
        page = doc[page_no - 1]
        pr = page.rect
        rects = []
        for img in page.get_images(full=True):
            for r in page.get_image_rects(img[0]):
                if r.width >= MIN_FIG_SIDE and r.height >= MIN_FIG_SIDE:
                    rects.append(fitz.Rect(r))
        # Scanned page: one image covering the whole page = no separable figure
        # -> show the whole scanned page instead.
        if len(rects) == 1 and rects[0].get_area() > 0.8 * pr.get_area():
            pix = page.get_pixmap(matrix=fitz.Matrix(1.5, 1.5))
            return [pix.tobytes("png")]
        # Vector diagrams: merge nearby drawing boxes into figure regions
        boxes = [fitz.Rect(d["rect"]) for d in page.get_drawings()
                 if d["rect"].width > 2 or d["rect"].height > 2]
        regions = []
        for b in boxes:
            b = b + (-6, -6, 6, 6)
            for reg in regions:
                if reg.intersects(b):
                    reg |= b
                    break
            else:
                regions.append(fitz.Rect(b))
        changed = True
        while changed:                     # second pass: merge overlapping regions
            changed = False
            for i in range(len(regions)):
                for j in range(i + 1, len(regions)):
                    if regions[i].intersects(regions[j]):
                        regions[i] |= regions.pop(j)
                        changed = True
                        break
                if changed:
                    break
        for reg in regions:
            # skip table rules / underlines: thin or page-wide horizontal strips
            if reg.width >= MIN_FIG_SIDE and reg.height >= MIN_FIG_SIDE and reg.get_area() < 0.9 * pr.get_area():
                rects.append(reg)
        # drop regions inside other regions
        rects = [r for r in rects if not any(o != r and o.contains(r) for o in rects)]
        rects.sort(key=lambda r: -r.get_area())
        for r in rects[:MAX_FIGURES]:
            clip = (r + (-8, -8, 8, 8)) & pr
            pix = page.get_pixmap(matrix=fitz.Matrix(FIG_ZOOM, FIG_ZOOM), clip=clip)
            out.append(pix.tobytes("png"))
    finally:
        doc.close()
    return out


def find_textbook_figures(base_dir, term, subject, manual, stem, pages):
    """Return [(png_bytes_or_path, caption)] for the retrieved pages, best first."""
    figs, seen = [], set()
    pdf_path = find_book_pdf(base_dir, term, subject, manual, stem)
    for p in pages:
        if not p or p in seen:
            continue
        seen.add(p)
        got = []
        if pdf_path:
            try:
                got = _page_figures(pdf_path, int(p), os.path.getmtime(pdf_path))
            except Exception:
                got = []
        if not got:   # old indexer's page renders (0-based page number in name)
            old = os.path.join(base_dir, "static", "images", stem or "", f"pg{int(p) - 1}_visual.png")
            if os.path.exists(old):
                got = [old]
        for g in got:
            figs.append((g, f"Textbook figure — page {p}"))
            if len(figs) >= MAX_FIGURES:
                return figs
    return figs


def render_figures(figs, large=False):
    if not figs:
        return
    st.markdown("**📐 Diagrams from your textbook**")
    if large or len(figs) == 1:
        for img, cap in figs:
            st.image(img, caption=cap, use_container_width=True)
    else:
        cols = st.columns(len(figs))
        for c, (img, cap) in zip(cols, figs):
            with c:
                st.image(img, caption=cap, use_container_width=True)


# ── Everything after the answer text ──────────────────────────────────────────
def render_vark_extras(answer_md, question, extras, key):
    """extras: dict saved on the chat message —
       {"style", "subject", "figures": [(img, caption)]}"""
    style = extras.get("style", "")
    subject = extras.get("subject", "")
    figs = extras.get("figures") or []

    def aural():
        render_speaker_button(answer_md, f"{key}_a")

    def visual(large):
        render_figures(figs, large=large)
        render_video_links(question, subject)

    def kin():
        render_video_links(question, subject)
        st.info("🛠️ Try it yourself: work a similar problem on paper, then take the "
                "practice quiz below to check your understanding.")

    def readwrite():
        st.download_button("📝 Download this answer as notes",
                           data=f"# {question}\n\n{answer_md}\n",
                           file_name="aieds_notes.md", mime="text/markdown", key=f"{key}_dl")

    if style:
        st.markdown(f"<p style='font-family:Cinzel,serif;font-size:11px;letter-spacing:0.14em;"
                    f"color:rgba(201,164,92,0.85);margin:8px 0 4px;'>{VARK_ICONS.get(style, '')} "
                    f"For your learning style: {vark_label(style)}</p>", unsafe_allow_html=True)
    if style == "A":
        aural(); render_figures(figs)
    elif style == "V":
        visual(large=True)
    elif style == "K":
        render_figures(figs); kin()
    elif style == "R":
        readwrite(); render_figures(figs)
    else:
        render_figures(figs)

    with st.expander("More ways to learn this"):
        if style != "A":
            aural()
        if style not in ("V", "K"):
            render_video_links(question, subject)
        if style != "R":
            readwrite()
