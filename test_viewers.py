import asyncio
import json

from TikTokLive import TikTokLiveClient

USERNAME = "epi..momo"

async def main():
    client = TikTokLiveClient(unique_id=USERNAME)

    print(f"@{USERNAME} のルーム情報を取得します")

    try:
        room = await client.web.fetch_room_info(unique_id=USERNAME)

        print("取得成功！")
        print(json.dumps(room, ensure_ascii=False, indent=2))

    except Exception as e:
        print("取得エラー:", repr(e))

    finally:
        await client.web.close()

if __name__ == "__main__":
    asyncio.run(main())
