"""새 공고만 골라 알린다. 사용법: python -m src.watch [--dry-run]"""
import json
import sys
import traceback
from pathlib import Path

from src import notify
from src.sources import bis_site, mofcom, us_commerce, us_public_inspection

STATE = Path(__file__).resolve().parent.parent / "state" / "seen.json"
# (id 접두사, fetch 함수). 접두사는 각 소스가 만드는 item["id"]의 앞부분과 같아야 한다.
SOURCES = [
    ("us", us_commerce.fetch),
    ("us", us_public_inspection.fetch),  # 게재 예정 문서. id가 같아 정식 게재 시 중복 알림 없음
    ("bis", bis_site.fetch),
    ("cn", mofcom.fetch),
]
MAX_SEEN = 2000  # 상태 파일이 무한정 커지지 않도록 최근 N개만 유지


def main():
    dry_run = "--dry-run" in sys.argv
    seen = json.loads(STATE.read_text()) if STATE.exists() else []
    seen_set = set(seen)
    added, failed = [], []

    for prefix, fetch in SOURCES:
        try:
            items = fetch()
        except Exception:
            # 한 소스가 실패해도 나머지는 계속 처리하고, 마지막에 실패로 종료한다.
            traceback.print_exc()
            failed.append(prefix)
            continue

        new = [i for i in items if i["id"] not in seen_set]
        # 이 소스의 기록이 state에 하나도 없으면 최초 실행: 알림 없이 기록만 한다.
        first_run = not any(s.startswith(prefix + ":") for s in seen_set)
        if first_run:
            print(f"[{prefix}] first run: seeding {len(new)} items without notifying")
        else:
            sent = []
            for item in sorted(new, key=lambda i: i["date"]):
                if notify.send(item, dry_run=dry_run):
                    sent.append(item)
            print(f"[{prefix}] {len(new)} new item(s), {len(sent)} notified")
            if len(sent) < len(new):
                # 전송 실패 항목은 기록하지 않아 다음 실행에서 재시도한다.
                failed.append(prefix)
            new = sent
        added += [i["id"] for i in new]
        seen_set.update(i["id"] for i in new)  # 같은 실행에서 다른 소스가 같은 id를 중복 알리지 않도록

    if not dry_run and added:
        STATE.write_text(json.dumps((added + seen)[:MAX_SEEN], indent=2) + "\n")

    if failed:
        sys.exit(f"sources failed: {', '.join(failed)}")


if __name__ == "__main__":
    main()
