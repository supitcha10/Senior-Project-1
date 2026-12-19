import sqlite3
from datetime import datetime

DB_PATH = "jobthai.db"


def now():
    """เวลาปัจจุบันเป็นข้อความ เช่น 2026-12-19T23:15:00"""
    return datetime.now().isoformat(timespec="seconds")


def connect():
    """เปิดฐานข้อมูล ถ้ายังไม่มีตารางให้สร้าง"""
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS job_listings (
            job_id      TEXT PRIMARY KEY,
            title       TEXT,
            company     TEXT,
            company_id  TEXT,
            location    TEXT,
            posted_date TEXT,
            salary      TEXT,
            first_seen  TEXT NOT NULL,
            last_seen   TEXT NOT NULL
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS job_details (
            job_id          TEXT PRIMARY KEY,
            http_status     INTEGER,
            select_reason   TEXT,
            description     TEXT,
            qualifications  TEXT,
            job_type_id     TEXT,
            job_type        TEXT,
            sub_job_type_id TEXT,
            sub_job_type    TEXT,
            province_id     TEXT,
            province        TEXT,
            tags_json       TEXT,
            fetched_at      TEXT NOT NULL
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS runs (
            run_id      INTEGER PRIMARY KEY AUTOINCREMENT,
            started_at  TEXT NOT NULL,
            finished_at TEXT,
            pages       INTEGER,
            new_jobs    INTEGER,
            status      TEXT
        )
    """)
    conn.commit()
    return conn


def save_job(conn, job):
    """บันทึกประกาศ 1 รายการ คืน True ถ้าเป็นประกาศใหม่"""
    t = now()
    row = conn.execute(
        "SELECT 1 FROM job_listings WHERE job_id = ?", (job["job_id"],)
    ).fetchone()

    if row is None:   # ไม่เคยเห็น → เพิ่มแถวใหม่
        conn.execute("""
            INSERT INTO job_listings
                (job_id, title, company, company_id, location,
                 posted_date, salary, first_seen, last_seen)
            VALUES
                (:job_id, :title, :company, :company_id, :location,
                 :posted_date, :salary, :t, :t)
        """, {**job, "t": t})
        return True

    # เคยเห็นแล้ว → อัปเดตค่าล่าสุด แต่ไม่แตะ first_seen
    conn.execute("""
        UPDATE job_listings
        SET title = :title, company = :company, location = :location,
            posted_date = :posted_date, salary = :salary, last_seen = :t
        WHERE job_id = :job_id
    """, {**job, "t": t})
    return False


def start_run(conn):
    cur = conn.execute(
        "INSERT INTO runs (started_at, status) VALUES (?, 'running')", (now(),)
    )
    conn.commit()
    return cur.lastrowid


def finish_run(conn, run_id, pages, new_jobs, status):
    conn.execute("""
        UPDATE runs SET finished_at = ?, pages = ?, new_jobs = ?, status = ?
        WHERE run_id = ?
    """, (now(), pages, new_jobs, status, run_id))
    conn.commit()

def get_listings_without_detail(conn):
    """ประกาศที่ยังไม่เคยดึงหน้ารายละเอียด คืน list ของ (job_id, title)"""
    return conn.execute("""
        SELECT l.job_id, l.title
        FROM job_listings AS l
        LEFT JOIN job_details AS d ON l.job_id = d.job_id
        WHERE d.job_id IS NULL
        ORDER BY l.first_seen DESC
    """).fetchall()


def save_detail(conn, job_id, http_status, select_reason, detail):
    """บันทึกผลหน้ารายละเอียด (detail เป็น dict หรือ {} ถ้าดึงไม่ได้)"""
    conn.execute("""
        INSERT OR REPLACE INTO job_details
            (job_id, http_status, select_reason, description, qualifications,
             job_type_id, job_type, sub_job_type_id, sub_job_type,
             province_id, province, tags_json, fetched_at)
        VALUES
            (:job_id, :http_status, :select_reason, :description, :qualifications,
             :job_type_id, :job_type, :sub_job_type_id, :sub_job_type,
             :province_id, :province, :tags_json, :fetched_at)
    """, {
        "job_id": job_id,
        "http_status": http_status,
        "select_reason": select_reason,
        "fetched_at": now(),
        "description": detail.get("description"),
        "qualifications": detail.get("qualifications"),
        "job_type_id": detail.get("job_type_id"),
        "job_type": detail.get("job_type"),
        "sub_job_type_id": detail.get("sub_job_type_id"),
        "sub_job_type": detail.get("sub_job_type"),
        "province_id": detail.get("province_id"),
        "province": detail.get("province"),
        "tags_json": detail.get("tags_json"),
    })
    conn.commit()