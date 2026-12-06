"""
build_video_library.py — turn Video_Library_link.csv into video_library.json for
the AI Learning Assistant (vark_support.find_videos).

Run from the AIEdS root folder whenever the CSV changes:
    python build_video_library.py                      # reads Video_Library_link.csv
    python build_video_library.py path/to/other.csv

CSV columns used: course_code, course_name, unit, topic, youtube_link, keywords,
video_title, notes, approved_by, approved_on.

Stream and semester for each course come from the AT 2025 B.Tech syllabus
(Final Syllabi AT2025): AE.. codes = ACE (Applied Electronics & Communication),
EC.. = ECE, ME.. = ME, CS../SC../SS../SX.. = as listed in each stream's
semester tables. Older-scheme codes (BSC102, PCL402, OEM508 ...) are mapped by
matching their course name to an AT 2025 course; the semester is the first
digit of the code. Courses that match nothing are marked for all streams.
"""
import csv
import json
import os
import re
import sys
from collections import defaultdict

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_PATH = os.path.join(BASE_DIR, "video_library.json")
ALL_STREAMS = ["ACE", "ECE", "ME"]

# Course code -> streams, from the semester tables of the AT 2025 syllabus.
AT25_CODES = {
    # ACE only
    "AE2EDV": ["ACE"],
    "AE2EMS": ["ACE"],
    "AE2FME": ["ACE"],
    "AE2MA2": ["ACE"],
    "AE2PH2": ["ACE"],
    "AE3CAR": ["ACE"],
    "AE3CTE": ["ACE"],
    "AE3CTT": ["ACE"],
    "AE3ELP": ["ACE"],
    "AE3INC": ["ACE"],
    "AE3MA3": ["ACE"],
    "AE3SGS": ["ACE"],
    "AE4ACT": ["ACE"],
    "AE4DSD": ["ACE"],
    "AE4DSP": ["ACE"],
    "AE4FEM": ["ACE"],
    "AE4PRT": ["ACE"],
    "AE4TDS": ["ACE"],
    "AE5CEG": ["ACE"],
    "AE5EMW": ["ACE"],
    "AE5ITC": ["ACE"],
    "AE5MCS": ["ACE"],
    "AE5UST": ["ACE"],
    "AE6ANT": ["ACE"],
    "AE6DCN": ["ACE"],
    "AE6EBS": ["ACE"],
    "AE6SIF": ["ACE"],
    "AE7AIM": ["ACE"],
    "AE7MTR": ["ACE"],
    "AE7PJT": ["ACE"],
    "AE7PPM": ["ACE"],
    "AE7PSE": ["ACE"],
    "AE8MEG": ["ACE"],
    "AE8NAR": ["ACE"],
    "AE8NBD": ["ACE"],
    "AE8NWK": ["ACE"],
    "AE8PGD": ["ACE"],
    "AE8SNW": ["ACE"],
    "AE8STS": ["ACE"],
    "AE8TOS": ["ACE"],
    "AE8YAT": ["ACE"],
    "SX2BGN": ["ACE"],
    "SX3SSP": ["ACE"],
    "SX4NR1": ["ACE"],
    "SX5CWK": ["ACE"],
    "SX5GN1": ["ACE"],
    "SX5NR2": ["ACE"],
    "SX5NS1": ["ACE"],
    "SX5NW1": ["ACE"],
    "SX5SM1": ["ACE"],
    "SX6CWK": ["ACE"],
    "SX6GN2": ["ACE"],
    "SX6NR3": ["ACE"],
    "SX6NS2": ["ACE"],
    "SX6SM2": ["ACE"],
    "SX6SS5": ["ACE"],
    "SX7CWR": ["ACE"],
    "SX7GNR": ["ACE"],
    "SX7NBD": ["ACE"],
    "SX7SIM": ["ACE"],
    # ECE only
    "EC2BEE": ["ECE"],
    "EC2BME": ["ECE"],
    "EC2EDS": ["ECE"],
    "EC2EMS": ["ECE"],
    "EC2FME": ["ECE"],
    "EC2MA2": ["ECE"],
    "EC3CAR": ["ECE"],
    "EC3CTE": ["ECE"],
    "EC3CTT": ["ECE"],
    "EC3EM1": ["ECE"],
    "EC3INM": ["ECE"],
    "EC3MA3": ["ECE"],
    "EC3SGS": ["ECE"],
    "EC3SWC": ["ECE"],
    "EC4CNT": ["ECE"],
    "EC4DSD": ["ECE"],
    "EC4DSP": ["ECE"],
    "EC4EM2": ["ECE"],
    "EC4MNC": ["ECE"],
    "EC4PPM": ["ECE"],
    "EC4PTS": ["ECE"],
    "EC4WTS": ["ECE"],
    "EC5ADC": ["ECE"],
    "EC5CSS": ["ECE"],
    "EC5EMW": ["ECE"],
    "EC5EPS": ["ECE"],
    "EC5ITC": ["ECE"],
    "EC5MCS": ["ECE"],
    "EC5UST": ["ECE"],
    "EC6ACS": ["ECE"],
    "EC6APM": ["ECE"],
    "EC6ATP": ["ECE"],
    "EC6EBS": ["ECE"],
    "EC6MIP": ["ECE"],
    "EC6PES": ["ECE"],
    "EC7AIM": ["ECE"],
    "EC7BSI": ["ECE"],
    "EC7IOT": ["ECE"],
    "EC7MJP": ["ECE"],
    "EC7MTR": ["ECE"],
    "EC7ORB": ["ECE"],
    "EC7SDR": ["ECE"],
    "EC8MEG": ["ECE"],
    "EC8NAR": ["ECE"],
    "EC8NBC": ["ECE"],
    "EC8NGN": ["ECE"],
    "EC8PGD": ["ECE"],
    "EC8SNW": ["ECE"],
    "EC8STS": ["ECE"],
    "EC8TOS": ["ECE"],
    "EC8YAT": ["ECE"],
    "SS7SHT": ["ECE"],
    # ME only
    "ME2BEE": ["ME"],
    "ME2EDG": ["ME"],
    "ME2MA2": ["ME"],
    "ME2MT1": ["ME"],
    "ME2PH2": ["ME"],
    "ME3BTD": ["ME"],
    "ME3ETC": ["ME"],
    "ME3MA3": ["ME"],
    "ME3MAD": ["ME"],
    "ME3MDG": ["ME"],
    "ME3MEC": ["ME"],
    "ME3MSC": ["ME"],
    "ME3MT2": ["ME"],
    "ME3PPM": ["ME"],
    "ME3PSR": ["ME"],
    "ME4AMS": ["ME"],
    "ME4ATD": ["ME"],
    "ME4CAE": ["ME"],
    "ME4FMM": ["ME"],
    "ME4GST": ["ME"],
    "ME4MT3": ["ME"],
    "ME4SOM": ["ME"],
    "ME5FPC": ["ME"],
    "ME5HMN": ["ME"],
    "ME5HMT": ["ME"],
    "ME5ICE": ["ME"],
    "ME5INC": ["ME"],
    "ME5KOM": ["ME"],
    "ME5MNV": ["ME"],
    "ME5NVB": ["ME"],
    "ME5PGS": ["ME"],
    "ME6DM1": ["ME"],
    "ME6HRS": ["ME"],
    "ME6MIP": ["ME"],
    "ME6MTR": ["ME"],
    "ME6NSC": ["ME"],
    "ME6RAC": ["ME"],
    "ME6SMT": ["ME"],
    "ME6TOM": ["ME"],
    "ME7AIM": ["ME"],
    "ME7DM2": ["ME"],
    "ME7MJP": ["ME"],
    "ME7ORB": ["ME"],
    "ME7RAM": ["ME"],
    "ME7TMC": ["ME"],
    "ME8MEG": ["ME"],
    "ME8NAR": ["ME"],
    "ME8NBC": ["ME"],
    "ME8NWK": ["ME"],
    "ME8PGD": ["ME"],
    "ME8SNW": ["ME"],
    "ME8STS": ["ME"],
    "ME8TOS": ["ME"],
    "ME8YAT": ["ME"],
    "SS7SHR": ["ME"],
    # shared by more than one stream
    "CS1CE1": ["ACE", "ECE", "ME"],
    "CS1CHE": ["ACE", "ECE", "ME"],
    "CS1CPR": ["ACE", "ECE", "ME"],
    "CS1EGP": ["ACE", "ECE", "ME"],
    "CS1EN1": ["ACE", "ECE", "ME"],
    "CS1MA1": ["ACE", "ECE", "ME"],
    "CS1NS1": ["ACE", "ECE", "ME"],
    "CS1PH1": ["ACE", "ECE", "ME"],
    "CS2EN2": ["ACE", "ECE", "ME"],
    "CS2EVS": ["ACE", "ECE", "ME"],
    "CS2MMH": ["ACE", "ECE", "ME"],
    "CS2NS2": ["ACE", "ECE", "ME"],
    "CS3FIC": ["ACE", "ECE", "ME"],
    "SC1NS1": ["ACE", "ECE"],
    "SC2NS2": ["ACE", "ECE"],
    "SC3NS3": ["ACE", "ECE", "ME"],
    "SC4NS4": ["ACE", "ECE", "ME"],
    "SC5TOS": ["ACE", "ECE", "ME"],
    "SC6NS5": ["ACE", "ECE", "ME"],
    "SC7NS6": ["ACE", "ECE", "ME"],
    "SS5SHT": ["ECE", "ME"],
}

STOP = set("""a an and the of in on for to with by from as at or is are be its into via
using use i ii iii iv v vi vii viii introduction intro basics basic fundamentals
fundamental principles practice practices applied elements""".split())


def nk(s):
    return re.sub(r"[^a-z0-9]+", " ", (s or "").lower()).strip()


def name_tokens(name):
    return {w for w in nk(name).split() if w not in STOP and len(w) > 1}


def semester_of(code):
    m = re.match(r"^[A-Z]{2}(\d)", code)          # AT 2025 style: AE3SGS -> 3
    if m:
        return int(m.group(1))
    m = re.match(r"^[A-Z]{3}(\d)\d\d$", code)     # older style: PCL402 -> 4
    return int(m.group(1)) if m else None


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(BASE_DIR, "Video_Library_link.csv")
    with open(src, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))

    # course name for each AT 2025 code (taken from the CSV itself)
    at25_names = defaultdict(set)
    for r in rows:
        code = r["course_code"].strip()
        if code in AT25_CODES and r["course_name"].strip():
            at25_names[code].add(r["course_name"].strip())
    at25_tok = {c: set().union(*(name_tokens(n) for n in ns)) for c, ns in at25_names.items()}

    # name of each course code (some rows leave course_name empty)
    code_name = {}
    for r in rows:
        if r["course_name"].strip():
            code_name.setdefault(r["course_code"].strip(), r["course_name"].strip())

    def streams_for(code):
        if code in AT25_CODES:
            return list(AT25_CODES[code]), "syllabus"
        toks = name_tokens(code_name.get(code, ""))
        if not toks:
            return list(ALL_STREAMS), "unmatched"
        scored = [(len(toks & t) / len(toks | t), c) for c, t in at25_tok.items() if t]
        best = max((s for s, _ in scored), default=0.0)
        if best >= 0.6:
            # every AT 2025 course with a near-equal name (e.g. "Machine Learning"
            # is AI & ML in ACE, ECE and ME)
            hits = {st for s, c in scored if s >= 0.5 and s >= best - 0.2 for st in AT25_CODES[c]}
            return sorted(hits), "name match"
        return list(ALL_STREAMS), "unmatched"

    course_info = {}
    videos = {}
    for r in rows:
        url = (r.get("youtube_link") or "").strip()
        code = r["course_code"].strip()
        if not url or not code:
            continue
        if code not in course_info:
            streams, how = streams_for(code)
            course_info[code] = {"name": code_name.get(code, ""), "streams": streams,
                                 "semester": semester_of(code), "mapped_by": how}
        topic = (r.get("topic") or "").strip()
        title = (r.get("video_title") or "").strip() or topic
        kws = [k.strip() for k in (r.get("keywords") or "").split(";") if k.strip()]
        approved = (r.get("approved_by") or "").strip()
        if approved.startswith("<"):
            approved = ""
        v = videos.setdefault(url, {"url": url, "title": title, "topics": [], "keywords": [],
                                    "courses": [], "units": [], "note": "", "approved_by": approved})
        if topic and topic not in v["topics"]:
            v["topics"].append(topic)
        for k in kws:
            if k.lower() not in (x.lower() for x in v["keywords"]):
                v["keywords"].append(k)
        if code not in v["courses"]:
            v["courses"].append(code)
        unit = (r.get("unit") or "").strip()
        if unit and unit not in v["units"]:
            v["units"].append(unit)
        if not v["note"]:
            note = re.sub(r"^Curated .*?pending\.\s*", "", (r.get("notes") or "").strip())
            v["note"] = re.split(r"\s*Source:", note)[0][:300]

    out = {"source": os.path.basename(src), "courses": course_info, "videos": list(videos.values())}
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False)

    by = defaultdict(int)
    for c in course_info.values():
        by[c["mapped_by"]] += 1
    print(f"{len(rows)} rows -> {len(videos)} videos across {len(course_info)} courses -> {OUT_PATH}")
    print("Course stream mapping: " + ", ".join(f"{k} {n}" for k, n in sorted(by.items())))
    for s in ALL_STREAMS:
        n = sum(1 for v in videos.values() if any(s in course_info[c]["streams"] for c in v["courses"]))
        print(f"  {s}: {n} videos")


if __name__ == "__main__":
    main()
