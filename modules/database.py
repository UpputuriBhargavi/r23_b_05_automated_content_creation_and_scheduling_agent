import sqlite3
from pathlib import Path
from datetime import datetime

DB = Path(__file__).resolve().parents[1] / "data" / "content.db"
DB.parent.mkdir(exist_ok=True)

def connect():
    c = sqlite3.connect(DB, check_same_thread=False)
    c.row_factory = sqlite3.Row
    return c

def init_db():
    with connect() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS posts(
            id TEXT PRIMARY KEY, topic TEXT, title TEXT, caption TEXT, hashtags TEXT,
            content_json TEXT, image_paths TEXT, audio_path TEXT, video_path TEXT,
            platform TEXT, scheduled_at TEXT, status TEXT DEFAULT 'Draft',
            publish_result TEXT, created_at TEXT)""")

def save_post(row):
    with connect() as c:
        c.execute("""INSERT OR REPLACE INTO posts
        (id,topic,title,caption,hashtags,content_json,image_paths,audio_path,video_path,
         platform,scheduled_at,status,publish_result,created_at)
        VALUES (:id,:topic,:title,:caption,:hashtags,:content_json,:image_paths,:audio_path,
        :video_path,:platform,:scheduled_at,:status,:publish_result,:created_at)""", row)

def get_posts():
    with connect() as c:
        return [dict(r) for r in c.execute("SELECT * FROM posts ORDER BY created_at DESC")]

def get_due_posts(now_iso):
    with connect() as c:
        return [dict(r) for r in c.execute(
            "SELECT * FROM posts WHERE status='Scheduled' AND scheduled_at<=?", (now_iso,))]

def update_status(post_id, status, result=""):
    with connect() as c:
        c.execute("UPDATE posts SET status=?, publish_result=? WHERE id=?",
                  (status, result, post_id))
