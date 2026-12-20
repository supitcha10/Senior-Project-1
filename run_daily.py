import traceback
from datetime import datetime

import list_scraper
import detail_scraper


def main():
    print("=" * 50)
    print("เริ่ม", datetime.now().isoformat(timespec="seconds"))
    try:
        list_scraper.main()
    except Exception:
        traceback.print_exc()        # หน้ารายการพัง → ยังลองดึงรายละเอียดที่ค้างต่อได้
    try:
        detail_scraper.main()
    except Exception:
        traceback.print_exc()
    print("จบ", datetime.now().isoformat(timespec="seconds"))


if __name__ == "__main__":
    main()