"""
شغّله مرة واحدة على جهازك (Termux مثلاً):
    pip install telethon
    python gen_session.py

يطلب منك: API_ID, API_HASH, رقم هاتفك، الكود، وكلمة سر التحقق بخطوتين إن وُجدت.
ثم يطبع SESSION_STRING (سرّي جداً - يعطي وصولاً كاملاً لحسابك، لا تنشره أبداً)
ويعرض قنواتك مع أرقامها لاستعمالها كـ STORAGE_CHAT.
"""
import asyncio

from telethon import TelegramClient
from telethon.sessions import StringSession


async def main():
    api_id = int(input("API_ID: ").strip())
    api_hash = input("API_HASH: ").strip()
    client = TelegramClient(StringSession(), api_id, api_hash)
    await client.start()
    print("\n===== SESSION_STRING (احفظه كمتغير بيئة في Render فقط) =====")
    print(client.session.save())
    print("=============================================================\n")
    print("قنواتك/مجموعاتك (استعمل الرقم كـ STORAGE_CHAT، أو اتركه فارغاً لاستعمال الرسائل المحفوظة):")
    async for d in client.iter_dialogs(limit=60):
        if d.is_channel or d.is_group:
            print(f"  {d.id}   {d.name}")
    await client.disconnect()


asyncio.run(main())
