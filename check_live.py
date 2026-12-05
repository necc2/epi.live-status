
import asyncio
import json
import logging
import re
from datetime import datetime, timezone
from pathlib import Path

from TikTokLive import TikTokLiveClient

ROOT = Path(__file__).resolve().parent
CREATORS_FILE = ROOT / "creators.json"
OUTPUT_DIR = ROOT / "dist"
OUTPUT_FILE = OUTPUT_DIR / "status.json"

TIMEOUT_SECONDS = 25
DELAY_BETWEEN_CHECKS = 1.5
MAX_CREATORS = 50

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s"
)
log = logging.getLogger("ikioi")


def now_utc():
    return (
        datetime.now(timezone.utc)
        .isoformat(timespec="seconds")
        .replace("+00:00", "Z")
    )


def load_creators():
    data = json.loads(
        CREATORS_FILE.read_text(encoding="utf-8")
    )

    entries = data.get("creators", [])

    if not isinstance(entries, list):
        raise ValueError("'creators' must be a list")

    if len(entries) > MAX_CREATORS:
        raise ValueError(
            f"登録数は最大{MAX_CREATORS}人です"
        )

    cleaned = []
    seen = set()

    for item in entries:
        if not isinstance(item, dict):
            log.warning(
                "不正な登録行をスキップ: %r", item
            )
            continue

        username = str(
            item.get("username", "")
        ).strip().lstrip("@")

        name = str(
            item.get("name") or username
        ).strip()

        if not username or not re.fullmatch(
            r"[A-Za-z0-9._]+", username
        ):
            log.warning(
                "TikTok IDが不正なためスキップ: %r",
                username
            )
            continue

        if username.lower() in seen:
            log.warning(
                "重複IDをスキップ: %s", username
            )
            continue

        seen.add(username.lower())

        cleaned.append({
            "name": name or username,
            "username": username
        })

    return cleaned


async def check_one(client, creator):
    try:
        result = await asyncio.wait_for(
            client.is_live(
                unique_id=creator["username"]
            ),
            timeout=TIMEOUT_SECONDS
        )

        return "LIVE" if result else "OFFLINE"

    except Exception as exc:
        log.warning(
            "@%s の確認失敗（UNKNOWN）: %s: %s",
            creator["username"],
            type(exc).__name__,
            exc
        )
        return "UNKNOWN"


async def main():
    entries = load_creators()

    results = []

    client = (
        TikTokLiveClient(
            unique_id=entries[0]["username"]
        )
        if entries else None
    )

    for index, creator in enumerate(entries):
        status = await check_one(client, creator)

        results.append({
            **creator,
            "status": status,
            "checked_at": now_utc(),
            "profile_url": (
                f"https://www.tiktok.com/"
                f"@{creator['username']}"
            )
        })

        log.info(
            "%s @%s",
            status,
            creator["username"]
        )

        if index < len(entries) - 1:
            await asyncio.sleep(
                DELAY_BETWEEN_CHECKS
            )

    payload = {
        "generated_at": now_utc(),
        "creators": results
    }

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    OUTPUT_FILE.write_text(
        json.dumps(
            payload,
            ensure_ascii=False,
            indent=2
        ) + "\n",
        encoding="utf-8"
    )

    log.info(
        "出力完了: %s（%d人）",
        OUTPUT_FILE,
        len(results)
    )


if __name__ == "__main__":
    asyncio.run(main())
