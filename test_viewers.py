import asyncio
import logging

from TikTokLive import TikTokLiveClient
from TikTokLive.events import ConnectEvent, DisconnectEvent, RoomUserSeqEvent

USERNAME = "epi..momo"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s"
)

client = TikTokLiveClient(unique_id=USERNAME)


@client.on(ConnectEvent)
async def on_connect(event):
    print("接続成功！")
    print("Room ID:", client.room_id)


@client.on(RoomUserSeqEvent)
async def on_viewers(event):
    print("視聴者数情報:", event)


@client.on(DisconnectEvent)
async def on_disconnect(event):
    print("接続終了")


async def main():
    print(f"@{USERNAME} の視聴者数取得テスト開始")

    try:
        await client.start()
    except Exception as e:
        print("接続エラー:", repr(e))


if __name__ == "__main__":
    asyncio.run(main())
