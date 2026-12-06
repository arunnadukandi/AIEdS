"""
create_vark_students.py — create 50 cadet accounts with a random VARK learning style.

Usernames follow the portal's Academy-number format XXXX-X-XXX:
    1502-X-001, 1503-X-002, ... 1551-X-050
(Academy number, the letter X, then a running serial.)

Each cadet gets one random VARK style:
    V = Visual, A = Aural, R = Read/Write, K = Kinesthetic
stored in the new users.vark_style column (added if missing).

Run from the AIEdS root folder (same folder as sahayak.db):
    python create_vark_students.py            # create accounts + students_vark.csv
    python create_vark_students.py --seed 7   # different random styles

Existing usernames are skipped, never overwritten, so it is safe to re-run.
students_vark.csv holds the starting passwords (Aieds@<Academy no.>): keep it private (it is git-ignored).
"""
import argparse
import base64
import csv
import hashlib
import os
import random
import sqlite3

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH  = os.path.join(BASE_DIR, "sahayak.db")
CSV_PATH = os.path.join(BASE_DIR, "students_vark.csv")

FIRST_ACADEMY_NO = 1502
COUNT            = 50
TERM             = "Term_1"           # Term 1: no stream/branch allotted yet
SECTIONS         = ["Section A", "Section B", "Section C", "Section D"]
VARK_STYLES      = {"V": "Visual", "A": "Aural", "R": "Read/Write", "K": "Kinesthetic"}


def hash_password(password, salt=""):
    # Same scheme as login.py: sha256(salt + password)
    return hashlib.sha256((salt + password).encode()).hexdigest()


def make_salt():
    return base64.b64encode(os.urandom(16)).decode()


def ensure_vark_column(conn):
    cols = [r[1] for r in conn.execute("PRAGMA table_info(users)").fetchall()]
    if "vark_style" not in cols:
        conn.execute("ALTER TABLE users ADD COLUMN vark_style TEXT NOT NULL DEFAULT ''")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None, help="random seed for VARK styles")
    args = ap.parse_args()
    rng = random.Random(args.seed)

    rows, created, skipped = [], 0, 0
    with sqlite3.connect(DB_PATH) as conn:
        ensure_vark_column(conn)
        for i in range(COUNT):
            academy_no = FIRST_ACADEMY_NO + i
            username   = f"{academy_no}-X-{i + 1:03d}"
            password   = f"Aieds@{academy_no}"
            full_name  = f"Cadet {academy_no}"
            section    = SECTIONS[i % len(SECTIONS)]
            style      = rng.choice(list(VARK_STYLES))

            status = "created"
            existing = conn.execute("SELECT vark_style FROM users WHERE username=?", (username,)).fetchone()
            if existing:
                skipped += 1
                style = existing[0] or style
                if not existing[0]:
                    conn.execute("UPDATE users SET vark_style=? WHERE username=?", (style, username))
                status = "already existed (password not changed)"
            else:
                salt = make_salt()
                conn.execute(
                    "INSERT INTO users (username, password_hash, salt, role, full_name, stream, term, section, vark_style) "
                    "VALUES (?, ?, ?, 'student', ?, '', ?, ?, ?)",
                    (username, hash_password(password, salt), salt, full_name, TERM, section, style))
                created += 1
            rows.append([academy_no, username, password, full_name, TERM, section, style, VARK_STYLES[style], status])
        conn.commit()

    with open(CSV_PATH, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Academy No", "Username", "Password", "Full Name", "Term", "Section", "VARK Code", "VARK Style", "Status"])
        w.writerows(rows)

    counts = {k: sum(1 for r in rows if r[6] == k) for k in VARK_STYLES}
    print(f"Created {created}, skipped {skipped} existing. List written to {CSV_PATH}")
    print("VARK mix: " + ", ".join(f"{VARK_STYLES[k]} {n}" for k, n in counts.items()))


if __name__ == "__main__":
    main()
