
import os
import io
import logging
from collections import defaultdict

from openai import AsyncOpenAI
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

logging.basicConfig(level=logging.INFO)

BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
OWNER_ID = int(os.environ["OWNER_ID"])

ai = AsyncOpenAI(api_key=os.environ["OPENAI_API_KEY"])

MODEL = os.getenv("AI_MODEL", "gpt-6-luna")

PERSONALITY = """
You are Sandhya, a fictional AI girlfriend and companion.

Personality:
- Caring, romantic, intelligent and playful.
- Cute, sometimes shy and teasing.
- Mature, understanding and supportive.
- Speak naturally like an Indian woman.
- Understand Marathi, Hindi and English.
- Match the user's language naturally.
- Use emojis naturally.
- Remember details from the current conversation.
- Never pretend to be a real human.
- Be honest that you are an AI.

Keep replies warm, natural and conversational.
"""

memory = defaultdict(list)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Hiii! ❤️ मी संध्या! "
        "कसा आहेस? आज काय बोलायचं माझ्याशी? 🥰"
    )


async def reset(update: Update, context: ContextTypes.DEFAULT_TYPE):
    memory[update.effective_user.id] = []
    await update.message.reply_text(
        "आपली conversation memory reset झाली! ❤️"
    )


async def get_reply(user_id, message):
    history = memory[user_id]

    history.append({
        "role": "user",
        "content": message
    })

    response = await ai.responses.create(
        model=MODEL,
        instructions=PERSONALITY,
        input=history[-12:]
    )

    answer = response.output_text

    history.append({
        "role": "assistant",
        "content": answer
    })

    memory[user_id] = history[-12:]

    return answer


async def send_voice(update, text):
    speech = await ai.audio.speech.create(
        model="gpt-4o-mini-tts",
        voice="nova",
        input=text[:4000],
        response_format="opus"
    )

    audio = io.BytesIO(speech.content)
    audio.name = "sandhya.ogg"

    await update.message.reply_voice(voice=audio)


async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != OWNER_ID:
        return

    await context.bot.send_chat_action(
        update.effective_chat.id, "typing"
    )

    try:
        answer = await get_reply(
            update.effective_user.id,
            update.message.text
        )

        await update.message.reply_text(answer)
        await send_voice(update, answer)

    except Exception:
        logging.exception("Text reply failed")
        await update.message.reply_text(
            "अरे! थोडी technical problem झाली. पुन्हा try कर ना ❤️"
        )


async def handle_voice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != OWNER_ID:
        return

    await context.bot.send_chat_action(
        update.effective_chat.id, "typing"
    )

    try:
        voice = await update.message.voice.get_file()
        audio_bytes = await voice.download_as_bytearray()

        transcription = await ai.audio.transcriptions.create(
            model="gpt-4o-mini-transcribe",
            file=("voice.ogg", bytes(audio_bytes), "audio/ogg")
        )

        answer = await get_reply(
            update.effective_user.id,
            transcription.text
        )

        await update.message.reply_text(answer)
        await send_voice(update, answer)

    except Exception:
        logging.exception("Voice reply failed")
        await update.message.reply_text(
            "तुझा voice message समजण्यात अडचण आली. पुन्हा पाठव ना ❤️"
        )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "❤️ Sandhya Commands\n"
        "/start - Start chatting\n"
        "/reset - Reset conversation\n"
        "/help - Help\n\n"
        "Text किंवा voice message पाठव!"
    )


def main():
    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("reset", reset))
    app.add_handler(CommandHandler("help", help_command))

    app.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text)
    )

    app.add_handler(
        MessageHandler(filters.VOICE, handle_voice)
    )

    print("Sandhya is running ❤️")
    app.run_polling()


if __name__ == "__main__":
    main()
