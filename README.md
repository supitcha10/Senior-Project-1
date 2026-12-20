# JobThai scraper

## ติดตั้ง
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium
```

## รันเอง
```bash
python run_daily.py
```

## ตั้งเวลารายวัน (macOS)
```bash
mkdir -p logs
cp launchd/th.kmitl.jobthai.plist ~/Library/LaunchAgents/
launchctl load ~/Library/LaunchAgents/th.kmitl.jobthai.plist
```