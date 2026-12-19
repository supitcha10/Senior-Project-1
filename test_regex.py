from detail_scraper import IT_TITLE

tests = {
    "Recruitment Officer (Mass)": False,
    "UX/UI Designer": True,
    "Senior Building Technician": False,
    "IT Help Desk Officer": True,
    "Data Analyst": True,
    "AI Content Creator": True,      # ยอมให้ติด (ตั้งใจให้กว้าง)
    "นักวิเคราะห์ข้อมูล": True,
}

for title, expected in tests.items():
    got = bool(IT_TITLE.search(title))
    mark = "✅" if got == expected else "❌"
    print(mark, title, "→", got)