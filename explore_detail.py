import requests
from bs4 import BeautifulSoup

JOB_ID = "239560"
URL = f"https://www.jobthai.com/th/job/{JOB_ID}"
HEADERS = {
    "User-Agent": "KMITL-student-research/0.1 (contact: 67070188@kmitl.ac.th)"
}

resp = requests.get(URL, headers=HEADERS, timeout=30)
print("status:", resp.status_code)

# เก็บ HTML ไว้เปิดดูเอง
with open("sample_detail.html", "w", encoding="utf-8") as f:
    f.write(resp.text)

soup = BeautifulSoup(resp.text, "html.parser")
lines = [l.strip() for l in soup.get_text("\n").split("\n") if l.strip()]
for i, line in enumerate(lines[:150]):
    print(i, line)