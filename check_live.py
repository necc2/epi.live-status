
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
HISTORY_FILE = ROOT / "history.json"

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
        raise ValueError("登録数は最大50人です")

    cleaned = []
    seen = set()

    for item in entries:
        if not isinstance(item, dict):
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
            log.warning("不正なTikTok ID: %r", username)
            continue

        if username.lower() in seen:
            log.warning("重複ID: %s", username)
            continue

        seen.add(username.lower())

        cleaned.append({
            "name": name or username,
            "username": username
        })

    return cleaned


def load_history():
    if not HISTORY_FILE.exists():
        return {
            "updated_at": None,
            "creators": {}
        }

    try:
        data = json.loads(
            HISTORY_FILE.read_text(encoding="utf-8")
        )

        if not isinstance(data.get("creators"), dict):
            raise ValueError("履歴データの形式が不正です")

        return data

    except Exception as exc:
        raise RuntimeError(
            f"履歴ファイルを読み込めません: {exc}"
        )


def save_history(history):
    history["updated_at"] = now_utc()

    temp_file = HISTORY_FILE.with_suffix(".tmp")

    temp_file.write_text(
        json.dumps(
            history,
            ensure_ascii=False,
            indent=2
        ) + "\n",
        encoding="utf-8"
    )

    temp_file.replace(HISTORY_FILE)


def update_history(history, creator, status, checked_at, viewer_count=None):
    username = creator["username"]

    record = history["creators"].setdefault(
        username,
        {
            "name": creator["name"],
            "active_session": None,
            "sessions": []
        }
    )

    record["name"] = creator["name"]

    if status == "LIVE":
        if record["active_session"] is None:
            record["active_session"] = {
                "started_at": checked_at,
                "viewer_samples": []
            }

            log.info(
                "配信開始を記録: @%s",
                username
            )

        active = record["active_session"]
        samples = active.setdefault("viewer_samples", [])

        if viewer_count is not None:
            samples.append({
                "checked_at": checked_at,
                "user_count": viewer_count
            })

    elif status == "OFFLINE":
        active = record["active_session"]

        if active is not None:
            started_at = datetime.fromisoformat(
                active["started_at"].replace("Z", "+00:00")
            )

            ended_at = datetime.fromisoformat(
                checked_at.replace("Z", "+00:00")
            )

            duration = max(
                0,
                int((ended_at - started_at).total_seconds())
            )

            record["sessions"].append({
                "started_at": active["started_at"],
                "ended_at": checked_at,
                "duration_seconds": duration,
                "viewer_samples": active.get("viewer_samples", [])
            })

            record["active_session"] = None

            log.info(
                "配信終了を記録: @%s（%d秒）",
                username,
                duration
            )

    # UNKNOWNの場合は履歴を変更しない


async def check_one(client, creator):
    username = creator["username"]

    try:
        is_live = await asyncio.wait_for(
            client.is_live(unique_id=username),
            timeout=TIMEOUT_SECONDS
        )

        if not is_live:
            return "OFFLINE", None

        viewer_count = None

        try:
            room = await asyncio.wait_for(
                client.web.fetch_room_info(unique_id=username),
                timeout=10
            )

            if isinstance(room, dict):
                value = room.get("user_count")
                if value is not None:
                    viewer_count = int(value)

        except Exception as exc:
            log.warning(
                "@%s の視聴者数取得失敗: %s: %s",
                username,
                type(exc).__name__,
                exc
            )

        return "LIVE", viewer_count

    except Exception as exc:
        log.warning(
            "@%s の確認失敗（UNKNOWN）: %s: %s",
            username,
            type(exc).__name__,
            exc
        )
        return "UNKNOWN", None


async def main():
    entries = load_creators()
    history = load_history()

    results = []

    client = (
        TikTokLiveClient(
            unique_id=entries[0]["username"]
        )
        if entries else None
    )

    for index, creator in enumerate(entries):
        status, viewer_count = await check_one(client, creator)
        checked_at = now_utc()

        results.append({
            **creator,
            "status": status,
            "viewer_count": viewer_count,
            "checked_at": checked_at,
            "profile_url": (
                f"https://www.tiktok.com/"
                f"@{creator['username']}"
            )
        })

        update_history(
            history,
            creator,
            status,
            checked_at,
            viewer_count
        )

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

    save_history(history)

    log.info(
        "出力完了: %s（%d人）",
        OUTPUT_FILE,
        len(results)
    )

    log.info(
        "履歴保存完了: %s",
        HISTORY_FILE
    )


if __name__ == "__main__":
    asyncio.run(main())
