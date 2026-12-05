import asyncio
import logging

from TikTokLive import TikTokLiveClient

USERNAME = "epi..momo"

logging.basicConfig(level=logging.INFO)

async def main():
    client = TikTokLiveClient(unique_id=USERNAME)

    print(f"@{USERNAME} のルーム情報を取得します")

    try:
        room = await client.web.fetch_room_info()
        print("ルーム情報:", room)

        if room:
            print("視聴者数候補:")
            for key, value in vars(room).items():
                if any(word in key.lower() for word in ["user", "view", "watch", "count"]):
                    print(key, "=", value)

    except Exception as e:
        print("取得エラー:", repr(e))

if __name__ == "__main__":
    asyncio.run(main())
