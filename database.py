"""Store guest profiles, reports and photographs together in SQLite."""
import sqlite3
from datetime import datetime, timezone
from uuid import uuid4

from rewards import AVATARS
from validation import text_field, validate_report


def connect(db_path):
    db = sqlite3.connect(db_path)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db


def init_database(db_path):
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with connect(db_path) as db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS profiles (
                id TEXT PRIMARY KEY, nickname TEXT NOT NULL, avatar TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS reports (
                id INTEGER PRIMARY KEY, profile_id TEXT NOT NULL REFERENCES profiles(id),
                request_id TEXT NOT NULL, condition TEXT NOT NULL, notes TEXT NOT NULL,
                latitude REAL NOT NULL, longitude REAL NOT NULL, accuracy REAL NOT NULL,
                captured_at REAL NOT NULL, created_at TEXT NOT NULL,
                main_photo BLOB NOT NULL, close_photo BLOB, photo_hash TEXT NOT NULL,
                UNIQUE(profile_id, request_id), UNIQUE(profile_id, photo_hash)
            );
        """)


def create_profile(db_path, values):
    nickname = text_field(values, "nickname", 24)
    avatar = values.get("avatar", "sun")
    if not isinstance(avatar, str) or avatar not in AVATARS:
        raise ValueError("Choose one of the available avatars.")
    profile_id = str(uuid4())
    with connect(db_path) as db:
        db.execute("INSERT INTO profiles VALUES (?, ?, ?)", (profile_id, nickname, avatar))
    return profile_id


def get_profile(db_path, profile_id):
    with connect(db_path) as db:
        return db.execute("SELECT * FROM profiles WHERE id = ?", (profile_id,)).fetchone()


def list_reports(db_path, profile_id):
    with connect(db_path) as db:
        return db.execute("""SELECT id, condition, notes, latitude, longitude, accuracy,
            captured_at, created_at, close_photo IS NOT NULL AS has_close
            FROM reports WHERE profile_id = ? ORDER BY id DESC""", (profile_id,)).fetchall()


def get_report(db_path, profile_id, report_id):
    with connect(db_path) as db:
        return db.execute("""SELECT * FROM reports WHERE profile_id = ? AND id = ?""",
                          (profile_id, report_id)).fetchone()


def save_report(db_path, profile_id, values):
    request_id, condition, notes, location, main, close, photo_hash = validate_report(values)
    with connect(db_path) as db:
        existing = db.execute("SELECT id FROM reports WHERE profile_id = ? AND request_id = ?",
                              (profile_id, request_id)).fetchone()
        if existing:
            return existing["id"], False
        if db.execute("SELECT id FROM reports WHERE profile_id = ? AND photo_hash = ?",
                      (profile_id, photo_hash)).fetchone():
            raise ValueError("You already submitted this main photo. No extra points were awarded.")
        created_at = datetime.now(timezone.utc).strftime("%b %d, %Y %H:%M UTC")
        cursor = db.execute("""INSERT INTO reports (profile_id, request_id, condition, notes,
            latitude, longitude, accuracy, captured_at, created_at, main_photo, close_photo, photo_hash)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (profile_id, request_id, condition, notes, *location, created_at, main, close, photo_hash))
        return cursor.lastrowid, True
