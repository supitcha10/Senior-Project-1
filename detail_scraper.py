import re
import db
import time
import json
import requests
from bs4 import BeautifulSoup
from urllib.parse import urlparse, parse_qs

DETAIL_URL = "https://www.jobthai.com/th/job/{job_id}"
HEADERS = {
    "User-Agent": "KMITL-student-research/0.1 (contact: 67070188@kmitl.ac.th)"
}
TAG_KEYS = ["jobtype", "subjobtype", "province", "district", "businesstype"]
DELAY_SECONDS = 10
MAX_DETAILS_PER_RUN = 300     # เพดานต่อวัน กันรันนานเกินไป
SAMPLE_MOD = 20               # 1 ใน 20 = 5%

IT_TITLE = re.compile(
    r"developer|programmer|โปรแกรมเมอร์|software|ซอฟต์แวร์|data|ข้อมูล|analyst|"
    r"ไอที|คอมพิวเตอร์|system|ระบบ|network|เครือข่าย|devops|cloud|security|"
    r"web|mobile|application|tester|machine learning|database|help ?desk|"
    r"support|engineer|digital|ดิจิทัล|automation|"
    r"\bIT\b|\bAI\b|\bQA\b|\bBI\b|\bML\b|\bUX\b|\bUI\b",
    re.IGNORECASE,
)

def select_reason(job_id, title):
    """คืนเหตุผลที่จะดึงหน้ารายละเอียด หรือ None ถ้าไม่ดึง"""
    if title and IT_TITLE.search(title):
        return "keyword"
    if int(job_id) % SAMPLE_MOD == 0:
        return "sample"
    return None

# รูปแบบข้อมูลส่วนบุคคลที่ต้องลบออกจากเนื้อความ
PII_PATTERNS = [
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), "[EMAIL]"),
    (re.compile(r"(?:\+66|0)\d{1,2}[-\s]?\d{3}[-\s]?\d{3,4}"), "[PHONE]"),
    (re.compile(r"line\s*(?:id)?\s*[:：]?\s*@?[\w.-]+", re.IGNORECASE), "[LINE]"),
]


def scrub_pii(text):
    """แทนที่อีเมล เบอร์โทร และ LINE ID ด้วยป้ายกำกับ"""
    if text is None:
        return None
    for pattern, label in PII_PATTERNS:
        text = pattern.sub(label, text)
    return text


def parse_tags(soup):
    """อ่านแท็กหมวดงาน คืนเป็น list ของ dict"""
    tags = []
    for a in soup.select("#tag a"):
        query = parse_qs(urlparse(a.get("href", "")).query)
        for key in TAG_KEYS:
            if key in query:
                tags.append({
                    "type": key,
                    "id": query[key][0],
                    "name": a.get_text(strip=True),
                })
    return tags


def parse_detail(html):
    """แยกฟิลด์จาก HTML ของหน้ารายละเอียด"""
    soup = BeautifulSoup(html, "html.parser")

    desc_el = soup.select_one("#job-detail")
    description = desc_el.get_text("\n", strip=True) if desc_el else None

    qualifications = [li.get_text(strip=True)
                      for li in soup.select("#job-properties-wrapper li")]

    tags = parse_tags(soup)

    def first_tag(t):
        """คืน (id, name) ของแท็กประเภท t ตัวแรก ถ้าไม่มีคืน (None, None)"""
        for tag in tags:
            if tag["type"] == t:
                return tag["id"], tag["name"]
        return None, None

    job_type_id, job_type = first_tag("jobtype")
    sub_job_type_id, sub_job_type = first_tag("subjobtype")
    province_id, province = first_tag("province")

    return {
        "description": scrub_pii(description),
        "qualifications": scrub_pii("\n".join(qualifications)) if qualifications else None,
        "job_type_id": job_type_id,
        "job_type": job_type,
        "sub_job_type_id": sub_job_type_id,
        "sub_job_type": sub_job_type,
        "province_id": province_id,
        "province": province,
        "tags_json": json.dumps(tags, ensure_ascii=False),
    }


def fetch_detail(job_id):
    """ดึงหน้ารายละเอียด คืน (status_code, html)"""
    resp = requests.get(DETAIL_URL.format(job_id=job_id),
                        headers=HEADERS, timeout=30)
    return resp.status_code, resp.text

def main():
    conn = db.connect()
    pending = db.get_listings_without_detail(conn)
    targets = [(jid, select_reason(jid, title)) for jid, title in pending]
    targets = [(jid, r) for jid, r in targets if r is not None]
    print(f"ยังไม่ดึง {len(pending)} รายการ, เข้าเกณฑ์ {len(targets)} รายการ")
    targets = targets[:MAX_DETAILS_PER_RUN]
    
    for i, (job_id, reason) in enumerate(targets, start=1):
        status, html = fetch_detail(job_id)

        if status == 200:
            db.save_detail(conn, job_id, status, reason, parse_detail(html))
            print(f"[{i}/{len(targets)}] {job_id} ok ({reason})")
        elif status in (404, 410):
            db.save_detail(conn, job_id, status, reason, {})   # ประกาศถูกลบ จดไว้จะได้ไม่ดึงซ้ำ
            print(f"[{i}/{len(targets)}] {job_id} ไม่พบประกาศ")
        else:
            print(f"สถานะ {status} ผิดปกติ หยุดเพื่อไม่ให้กระทบระบบ")
            break

        time.sleep(DELAY_SECONDS)

    conn.close()


if __name__ == "__main__":
    main()