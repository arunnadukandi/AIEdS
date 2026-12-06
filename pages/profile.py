import streamlit as st
import sqlite3, hashlib, base64, os, sys

st.set_page_config(page_title="IEAS - Profile", layout="centered",
                   initial_sidebar_state="collapsed")

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)
from theme import inject_theme_polish
from vark_support import get_vark_style, vark_label, VARK_ICONS
DB_PATH  = os.path.join(BASE_DIR, "sahayak.db")

if "role" not in st.session_state or st.session_state.role != "student":
    st.switch_page("login.py")
    st.stop()

ALL_TERMS = [f"Term_{i}" for i in range(1, 9)]
STREAM_OPTIONS = ["ACE", "ECE", "ME"]
STREAM_LABELS = {"ACE": "ACE — Applied Electronics & Communication Engineering",
                 "ECE": "ECE — Electronics & Communication Engineering",
                 "ME":  "ME  — Mechanical Engineering"}

def hash_password(p, salt=""): return hashlib.sha256((salt + p).encode()).hexdigest()
def make_salt(): return base64.b64encode(os.urandom(16)).decode()

def init_upgrade_table():
    with sqlite3.connect(DB_PATH) as conn:
        c = conn.cursor()
        c.execute("""CREATE TABLE IF NOT EXISTS term_upgrade_requests (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            cadet_id       INTEGER NOT NULL,
            current_term   TEXT    NOT NULL,
            requested_term TEXT    NOT NULL,
            status         TEXT    NOT NULL DEFAULT 'pending',
            created_at     TEXT    NOT NULL DEFAULT (datetime('now')),
            reviewed_at    TEXT,
            FOREIGN KEY (cadet_id) REFERENCES users(id)
        )""")
        try:
            c.execute("ALTER TABLE term_upgrade_requests ADD COLUMN requested_stream TEXT NOT NULL DEFAULT ''")
        except sqlite3.OperationalError:
            pass
        conn.commit()
init_upgrade_table()

cadet_name = st.session_state.get("full_name", st.session_state.get("username","Cadet"))
cadet_id   = st.session_state.get("username","—")
cadet_term   = st.session_state.get("term", "") or "Term_1"
cadet_stream = st.session_state.get("stream", "")
cadet_vark   = get_vark_style(cadet_id)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Cinzel:wght@400;600;700;900&family=Cormorant+Garamond:ital,wght@0,300;0,400;0,600;1,300;1,400&display=swap');

[data-testid="stSidebar"],[data-testid="collapsedControl"],
#MainMenu,footer,header,[data-testid="stToolbar"] { display:none !important; }
:root { --navy:#030d1c; --gold:#c9a45c; --goldl:#e8c87a; }
html,body { background:#030d1c !important; }
.stApp { background:linear-gradient(135deg,#030d1c 0%,#051630 50%,#030d1c 100%) !important; min-height:100vh; }
.block-container { padding:40px 40px !important; max-width:680px !important; margin:0 auto !important; }

/* Back button */
.stButton>button {
    background:rgba(6,16,40,0.80) !important;
    border:1px solid rgba(201,164,92,0.35) !important;
    border-radius:20px !important; height:34px !important;
    padding:0 18px !important; font-family:'Cinzel',serif !important;
    font-size:10px !important; letter-spacing:0.16em !important;
    color:rgba(245,233,200,0.90) !important; width:auto !important;
    box-shadow:none !important;
}
.stButton>button:hover {
    background:rgba(201,164,92,0.14) !important;
    border-color:rgba(201,164,92,0.60) !important; transform:none !important;
}
.stFormSubmitButton>button {
    background:linear-gradient(135deg,#b8923e,#e8c87a,#c9a45c) !important;
    color:#030d1c !important; font-family:'Cinzel',serif !important;
    font-weight:900 !important; font-size:11px !important;
    letter-spacing:0.26em !important; border:none !important;
    border-radius:8px !important; height:46px !important; width:100% !important;
}
.stTextInput label { color:var(--goldl) !important; font-size:10px !important; letter-spacing:0.20em !important; text-transform:uppercase !important; font-family:'Cinzel',serif !important; font-weight:700 !important; }
.stTextInput input { background-color:rgba(6,16,40,0.80) !important; border:1px solid rgba(201,164,92,0.35) !important; border-radius:8px !important; color:white !important; font-size:15px !important; height:44px !important; }
.stTextInput input:focus { border-color:var(--gold) !important; box-shadow:0 0 0 3px rgba(201,164,92,0.13) !important; }
.stAlert { border-radius:8px !important; background:rgba(3,13,28,0.92) !important; }
</style>
""", unsafe_allow_html=True)

inject_theme_polish()

# Back button
if st.button("← Back to Dashboard"):
    st.switch_page("pages/student.py")

st.markdown(f"""
<div style="text-align:center; padding:30px 0 20px 0;">
    <div style="font-size:72px; margin-bottom:12px;">👤</div>
    <p style="font-family:'Cinzel',serif; font-size:10px; letter-spacing:0.45em;
       color:#c9a45c; text-transform:uppercase; margin-bottom:8px;">Cadet Profile</p>
    <h1 style="font-family:'Cinzel',serif; font-size:36px; font-weight:900;
        background:linear-gradient(180deg,#fff 0%,#e8c87a 55%,#c9a45c 100%);
        -webkit-background-clip:text; -webkit-text-fill-color:transparent;
        background-clip:text; letter-spacing:0.06em; margin-bottom:0;">
        {cadet_name}
    </h1>
</div>

<div style="background:rgba(4,14,34,0.90); border:1px solid rgba(201,164,92,0.25);
     border-radius:16px; padding:28px 32px; margin-bottom:28px; position:relative; overflow:hidden;">
<div style="position:absolute;top:0;left:10%;right:10%;height:1px;
     background:linear-gradient(90deg,transparent,rgba(201,164,92,0.45),transparent);"></div>

<table style="width:100%; border-collapse:collapse;">
    <tr>
        <td style="font-family:'Cinzel',serif; font-size:9px; letter-spacing:0.22em;
                   color:#c9a45c; text-transform:uppercase; padding:12px 0 12px 0;
                   width:38%; border-bottom:1px solid rgba(201,164,92,0.10);">Academy ID</td>
        <td style="font-family:'Cormorant Garamond',serif; font-size:17px;
                   color:white; padding:12px 0; border-bottom:1px solid rgba(201,164,92,0.10);">
                   {cadet_id}</td>
    </tr>
    <tr>
        <td style="font-family:'Cinzel',serif; font-size:9px; letter-spacing:0.22em;
                   color:#c9a45c; text-transform:uppercase; padding:12px 0;
                   border-bottom:1px solid rgba(201,164,92,0.10);">Full Name</td>
        <td style="font-family:'Cormorant Garamond',serif; font-size:17px;
                   color:white; padding:12px 0; border-bottom:1px solid rgba(201,164,92,0.10);">
                   {st.session_state.get("full_name","—")}</td>
    </tr>
    <tr>
        <td style="font-family:'Cinzel',serif; font-size:9px; letter-spacing:0.22em;
                   color:#c9a45c; text-transform:uppercase; padding:12px 0;
                   border-bottom:1px solid rgba(201,164,92,0.10);">Role</td>
        <td style="font-family:'Cormorant Garamond',serif; font-size:17px;
                   color:white; padding:12px 0; border-bottom:1px solid rgba(201,164,92,0.10);">Student</td>
    </tr>
    <tr>
        <td style="font-family:'Cinzel',serif; font-size:9px; letter-spacing:0.22em;
                   color:#c9a45c; text-transform:uppercase; padding:12px 0;
                   border-bottom:1px solid rgba(201,164,92,0.10);">Current Term</td>
        <td style="font-family:'Cormorant Garamond',serif; font-size:17px;
                   color:white; padding:12px 0; border-bottom:1px solid rgba(201,164,92,0.10);">
                   {cadet_term.replace("_", " ")}</td>
    </tr>
    <tr>
        <td style="font-family:'Cinzel',serif; font-size:9px; letter-spacing:0.22em;
                   color:#c9a45c; text-transform:uppercase; padding:12px 0;
                   border-bottom:1px solid rgba(201,164,92,0.10);">Stream</td>
        <td style="font-family:'Cormorant Garamond',serif; font-size:17px;
                   color:white; padding:12px 0; border-bottom:1px solid rgba(201,164,92,0.10);">
                   {STREAM_LABELS.get(cadet_stream, "Not yet assigned" if not cadet_stream else cadet_stream)}</td>
    </tr>
    <tr>
        <td style="font-family:'Cinzel',serif; font-size:9px; letter-spacing:0.22em;
                   color:#c9a45c; text-transform:uppercase; padding:12px 0;">Learning Style</td>
        <td style="font-family:'Cormorant Garamond',serif; font-size:17px;
                   color:white; padding:12px 0;">
                   {VARK_ICONS.get(cadet_vark, "")} {vark_label(cadet_vark)}</td>
    </tr>
</table>
</div>

<p style="font-family:'Cinzel',serif; font-size:9px; letter-spacing:0.35em;
   color:#c9a45c; text-transform:uppercase; text-align:center; margin-bottom:16px;">
   ✏ &nbsp; Update Details
</p>
""", unsafe_allow_html=True)

with st.form("pf"):
    nn  = st.text_input("Full Name", value=st.session_state.get("full_name",""))
    cp  = st.text_input("Current Password", type="password")
    np_ = st.text_input("New Password (blank = keep current)", type="password")
    if st.form_submit_button("Save Changes", use_container_width=True):
        if cp:
            with sqlite3.connect(DB_PATH) as conn:
                row = conn.execute("SELECT salt, password_hash FROM users WHERE id=?",
                                   (st.session_state.user_id,)).fetchone()
                db_salt, db_hash = row if row else ("", None)
                if db_hash is not None and hash_password(cp, db_salt) == db_hash:
                    if np_:
                        new_salt = make_salt()
                        conn.execute("UPDATE users SET full_name=?, password_hash=?, salt=? WHERE id=?",
                                     (nn, hash_password(np_, new_salt), new_salt, st.session_state.user_id))
                    else:
                        conn.execute("UPDATE users SET full_name=? WHERE id=?",
                                     (nn, st.session_state.user_id))
                    conn.commit()
                    st.success("Profile updated successfully!")
                    st.session_state.full_name = nn
                    st.rerun()
                else:
                    st.error("Current password is incorrect.")
        else:
            st.warning("Please enter your current password.")

# ── Request Term Upgrade ─────────────────────────────────────────────────────
st.markdown("""
<p style="font-family:'Cinzel',serif; font-size:9px; letter-spacing:0.35em;
   color:#c9a45c; text-transform:uppercase; text-align:center; margin:32px 0 16px;">
   🎓 &nbsp; Request Term Upgrade
</p>
""", unsafe_allow_html=True)

with sqlite3.connect(DB_PATH) as conn:
    pending = conn.execute(
        "SELECT requested_term, requested_stream, created_at FROM term_upgrade_requests "
        "WHERE cadet_id=? AND status='pending' ORDER BY created_at DESC LIMIT 1",
        (st.session_state.user_id,)
    ).fetchone()
    last_reviewed = conn.execute(
        "SELECT requested_term, requested_stream, status, reviewed_at FROM term_upgrade_requests "
        "WHERE cadet_id=? AND status!='pending' ORDER BY reviewed_at DESC LIMIT 1",
        (st.session_state.user_id,)
    ).fetchone()

if pending:
    req_term, req_stream, req_at = pending
    stream_txt = f" &nbsp;·&nbsp; Stream: {STREAM_LABELS.get(req_stream, req_stream)}" if req_stream else ""
    st.markdown(f"""
    <div style="background:rgba(4,8,20,0.96); border:1px solid rgba(232,160,32,0.55);
                border-left:3px solid #e8a020; border-radius:10px; padding:16px 20px; margin-bottom:8px;">
        <div style="font-family:'Cinzel',serif; font-size:10px; letter-spacing:0.14em;
                    color:#ffcb6b; text-transform:uppercase; margin-bottom:6px;">⏳ Pending Review</div>
        <div style="font-family:'Cormorant Garamond',serif; font-size:15px; color:rgba(245,233,200,0.90);">
            Requested Term: {req_term.replace("_"," ")}{stream_txt}<br>
            <span style="font-size:12px; color:rgba(245,233,200,0.55);">Submitted {req_at} — awaiting admin approval.</span>
        </div>
    </div>
    """, unsafe_allow_html=True)
elif cadet_term == "Term_8":
    st.info("You're already at the final term — no further upgrade available.")
else:
    if last_reviewed:
        rt_term, rt_stream, rt_status, rt_at = last_reviewed
        if rt_status == "rejected":
            st.markdown(f"""
            <div style="background:rgba(4,8,20,0.96); border:1px solid rgba(255,90,90,0.55);
                        border-left:3px solid #ff5a5a; border-radius:10px; padding:12px 18px; margin-bottom:14px;
                        font-family:'Cormorant Garamond',serif; font-size:14px; color:rgba(255,150,150,0.90);">
                Your last request (Term {rt_term.replace("_"," ")}) was not approved on {rt_at}. You may submit a new one below.
            </div>
            """, unsafe_allow_html=True)

    upgrade_options = [t for t in ALL_TERMS if t > cadet_term]  # lexicographic works: Term_1 < Term_2 < ...
    with st.form("term_upgrade_form"):
        req_term = st.selectbox("Requested Term", upgrade_options, key="req_term_sel")
        req_stream = ""
        if req_term != "Term_1":
            req_stream = st.selectbox(
                "Stream (as allotted)", STREAM_OPTIONS,
                format_func=lambda x: STREAM_LABELS.get(x, x), key="req_stream_sel"
            )
        if st.form_submit_button("Submit Upgrade Request", use_container_width=True):
            with sqlite3.connect(DB_PATH) as conn:
                conn.execute(
                    "INSERT INTO term_upgrade_requests (cadet_id, current_term, requested_term, requested_stream) "
                    "VALUES (?, ?, ?, ?)",
                    (st.session_state.user_id, cadet_term, req_term, req_stream)
                )
                conn.commit()
            st.success(f"Request submitted for {req_term.replace('_',' ')} — an admin will review it shortly.")
            st.rerun()
