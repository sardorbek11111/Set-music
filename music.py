import asyncio
import logging
import os
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import CommandStart
from aiogram.types import FSInputFile
from aiogram.utils.keyboard import InlineKeyboardBuilder
import yt_dlp

# --- SOZLAMALAR ---
API_TOKEN = '8047970771:AAEzt_P17_2kKMd1TRxOjFTYkEQYnIXvrbg'
logging.basicConfig(level=logging.INFO)

bot = Bot(token=API_TOKEN)
dp = Dispatcher()


# --- 1. START ---
@dp.message(CommandStart())
async def cmd_start(message: types.Message):
    await message.answer("Musiqa nomini yozing (FFmpeg-siz versiya) 🎧")


# --- 2. QIDIRUV ---
@dp.message(F.text)
async def search_handler(message: types.Message):
    query = message.text
    if query.startswith("/"): return

    wait_msg = await message.answer(f"🔎 <b>{query}</b> qidirilmoqda...", parse_mode="HTML")

    try:
        # Faqat qidirish uchun opsiyalar
        search_opts = {
            'quiet': True,
            'noplaylist': True,
            'extract_flat': True,
            'default_search': 'ytsearch10'
        }

        def search_youtube():
            with yt_dlp.YoutubeDL(search_opts) as ydl:
                # 10 ta natija qidiramiz
                info = ydl.extract_info(f"ytsearch10:{query}", download=False)
                return info.get('entries', [])

        results = await asyncio.to_thread(search_youtube)

        if not results:
            await wait_msg.edit_text("Hech narsa topilmadi.")
            return

        builder = InlineKeyboardBuilder()
        text_response = "⬇️ <b>Tanlang:</b>\n\n"

        for idx, video in enumerate(results, start=1):
            title = video.get('title', 'Noma\'lum')
            vid_id = video.get('id')

            text_response += f"{idx}. {title}\n"
            builder.button(text=f"{idx}", callback_data=f"dl_{vid_id}")

        builder.adjust(1)
        await wait_msg.delete()
        await message.answer(text=text_response, reply_markup=builder.as_markup(), parse_mode="HTML")

    except Exception as e:
        logging.error(e)
        await wait_msg.edit_text("Xatolik yuz berdi.")


# --- 3. YUKLAB OLISH (FFMPEG-SIZ) ---
@dp.callback_query(F.data.startswith("dl_"))
async def download_callback(call: types.CallbackQuery):
    await call.answer("Yuklanmoqda...")
    status_msg = await call.message.answer("🎵 Musiqa yuklanmoqda (m4a format)...")

    video_id = call.data.split("_")[1]
    video_url = f"https://www.youtube.com/watch?v={video_id}"

    # Fayl nomi
    filename = f"downloads/{video_id}.m4a"

    # MUHIM: Bu yerda konvertatsiya qilmaymiz, shunchaki 'm4a' audioni olamiz
    ydl_opts_download = {
        'format': 'bestaudio[ext=m4a]/best[ext=mp4]/best',  # Eng yaxshi m4a audioni tanlash
        'outtmpl': filename,
        'quiet': True,
        'noplaylist': True
        # Postprocessors (FFmpeg) olib tashlandi!
    }

    try:
        def download_music():
            with yt_dlp.YoutubeDL(ydl_opts_download) as ydl:
                info = ydl.extract_info(video_url, download=True)
                return info.get('title', 'Musiqa')

        video_title = await asyncio.to_thread(download_music)

        await status_msg.edit_text("📤 Yuborilmoqda...")

        if os.path.exists(filename):
            audio = FSInputFile(filename)
            # Telegram m4a faylni ham audio qilib yubora oladi
            await call.message.answer_audio(audio, caption=f"🎧 {video_title}", title=video_title)
        else:
            await status_msg.edit_text("⚠️ Fayl topilmadi.")

        await status_msg.delete()

    except Exception as e:
        logging.error(f"Xatolik: {e}")
        await status_msg.edit_text("⚠️ Yuklashda xatolik.")

    finally:
        if os.path.exists(filename):
            os.remove(filename)


async def main():
    if not os.path.exists('downloads'):
        os.makedirs('downloads')
    await dp.start_polling(bot)


if __name__ == '__main__':
    asyncio.run(main())
