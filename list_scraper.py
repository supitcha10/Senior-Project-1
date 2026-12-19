from playwright.sync_api import sync_playwright
import re
import time

URL = "https://www.jobthai.com/%E0%B8%AB%E0%B8%B2%E0%B8%87%E0%B8%B2%E0%B8%99/%E0%B8%87%E0%B8%B2%E0%B8%99%E0%B8%97%E0%B8%B1%E0%B9%89%E0%B8%87%E0%B8%AB%E0%B8%A1%E0%B8%94"
JOB_LINK = 'a[href*="/th/company/job/"]'
DATE_PATTERN = r"\d{1,2} [ก-๙]+\.[ก-๙]+\. \d{2}"   # เช่น 19 ธ.ค. 69
NEXT_BUTTON = 'a[id^="job-list-pagination-next"]'
DELAY_SECONDS = 10
MAX_PAGES = 3

def get_text(card, selector):
    """อ่านข้อความจาก selector ในการ์ด ถ้าไม่เจอให้คืน None"""
    el = card.locator(selector)
    if el.count() == 0:
        return None
    return el.first.inner_text().strip()


def parse_card(card):
    """อ่านการ์ดประกาศ 1 ใบ แล้วคืนเป็น dict"""
    href = card.get_attribute("href")
    job_id = re.search(r"/job/(\d+)", href).group(1)

    # รหัสบริษัทอยู่ท้าย id ของ span
    company_span = card.locator('span[id^="job-list-company-name"]')
    company_id = None
    if company_span.count() > 0:
        span_id = company_span.first.get_attribute("id")
        company_id = re.search(r"(\d+)$", span_id).group(1)

    # วันที่: หาจากข้อความทั้งการ์ด
    full_text = card.inner_text()
    date_match = re.search(DATE_PATTERN, full_text)


    return {
        "job_id": job_id,
        "title": get_text(card, 'h2[id^="job-card-item"]'),
        "company": get_text(card, 'span[id^="job-list-company-name"] h2'),
        "company_id": company_id,
        "location": get_text(card, "#location-text"),
        "posted_date": date_match.group(0) if date_match else None,
        "salary": get_text(card, "#salary-text"),
    }


def first_job_href(page):
    """href ของการ์ดแรกบนหน้า ใช้เช็กว่าหน้าเปลี่ยนแล้วหรือยัง"""
    return page.locator(JOB_LINK).first.get_attribute("href")


def scrape_current_page(page):
    """อ่านการ์ดทุกใบในหน้าปัจจุบัน"""
    cards = page.locator(JOB_LINK)
    return [parse_card(cards.nth(i)) for i in range(cards.count())]


def main():
    all_jobs = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        page = browser.new_page()
        page.goto(URL)
        page.wait_for_selector(JOB_LINK)

        for page_no in range(1, MAX_PAGES + 1):
            jobs = scrape_current_page(page)
            print(f"หน้า {page_no}: {len(jobs)} ประกาศ")
            all_jobs.extend(jobs)

            if page_no == MAX_PAGES:
                break

            next_btn = page.locator(NEXT_BUTTON)
            if next_btn.count() == 0:
                print("ไม่มีปุ่มหน้าถัดไปแล้ว หยุด")
                break

            old_first = first_job_href(page)
            time.sleep(DELAY_SECONDS) # เว้นระยะก่อนเรียกหน้าถัดไป
            next_btn.first.click()

            # รอจนการ์ดแรกเปลี่ยน (รอนานสุด 30 วินาที)
            page.wait_for_function(
                """([sel, old]) => {
                    const a = document.querySelector(sel);
                    return a && a.getAttribute('href') !== old;
                }""",
                arg=[JOB_LINK, old_first],
                timeout=30000,
            )

        browser.close()

    ids = [j["job_id"] for j in all_jobs]
    print("รวม", len(all_jobs), "รายการ / id ไม่ซ้ำ", len(set(ids)))


if __name__ == "__main__":
    main()