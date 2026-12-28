
import asyncio
import os
import uuid
import html

from aiogram import Bot, Dispatcher, F
from aiogram.types import Message
from aiogram.filters import CommandStart
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from dotenv import load_dotenv

from ocr_service import extract_text
from receipt_parser import extract_receipt_fields


load_dotenv()

TOKEN = os.getenv("BOT_TOKEN")

if not TOKEN:
    raise ValueError("BOT_TOKEN is missing!")

bot = Bot(
    token=TOKEN,
    default=DefaultBotProperties(
        parse_mode=ParseMode.HTML
    )
)

dp = Dispatcher()


# --------------------------------------------------
# FORMAT TELEGRAM RESPONSE
# --------------------------------------------------

def safe(value):

    if value is None or not str(value).strip():
        return "Not detected"

    return html.escape(str(value))


def format_receipt(data):

    return (
        "✅ <b>PAYMENT RECEIPT ANALYSIS</b>\n"
        "━━━━━━━━━━━━━━━━━━━━\n\n"

        "👤 <b>PAYMENT DETAILS</b>\n"
        f"• Payer: {safe(data['payer'])}\n"
        f"• Receiver: {safe(data['receiver'])}\n\n"

        "💰 <b>AMOUNT DETAILS</b>\n"
        f"• Transferred: {safe(data['amount'])}\n"
        f"• Total debited: {safe(data['total_debited'])}\n\n"

        "🧾 <b>TRANSACTION DETAILS</b>\n"
        f"• Reference: <code>{safe(data['reference_number'])}</code>\n"
        f"• Receipt No: <code>{safe(data['receipt_number'])}</code>\n"
        f"• Date: {safe(data['payment_date'])}\n"
        f"• Payment Type: {safe(data['payment_type'])}\n\n"

        "━━━━━━━━━━━━━━━━━━━━\n"
        "ℹ️ <i>Extracted using OCR. "
        "Payment authenticity is not verified.</i>"
    )


# --------------------------------------------------
# START COMMAND
# --------------------------------------------------

@dp.message(CommandStart())
async def start(message: Message):

    if message.chat.type != "private":
        return

    await message.answer(
        "👋 <b>Welcome to Payment Verification Bot!</b>\n\n"
        "Send your payment receipt as an image.\n\n"
        "I will extract the payer, receiver, amount, "
        "transaction reference and other important details."
    )


# --------------------------------------------------
# RECEIVE RECEIPT
# --------------------------------------------------

@dp.message(F.photo)
async def receive_receipt(message: Message):

    if message.chat.type != "private":
        return

    image_path = f"receipt_{uuid.uuid4().hex}.jpg"

    status = None

    try:

        status = await message.answer(
            "📥 Receipt received!\n"
            "🔍 Extracting payment information..."
        )

        photo = message.photo[-1]

        await bot.download(
            photo,
            destination=image_path
        )

        # Run OCR in a separate thread
        text = await asyncio.to_thread(
            extract_text,
            image_path
        )

        if not text.strip():

            await status.edit_text(
                "❌ Could not read this receipt.\n"
                "Please send a clearer image."
            )

            return

        # Extract important information
        data = extract_receipt_fields(text)

        if not any(data.values()):

            await status.edit_text(
                "❌ No payment information detected.\n"
                "Please try another receipt."
            )

            return

        # Send organized result
        response = format_receipt(data)

        await status.edit_text(response)

        print("Receipt processed:", data, flush=True)

    except Exception as error:

        print(f"ERROR: {error}", flush=True)

        if status:

            await status.edit_text(
                "❌ Receipt processing failed.\n"
                "Please try again."
            )

    finally:

        if os.path.exists(image_path):
            os.remove(image_path)


# --------------------------------------------------
# RUN BOT
# --------------------------------------------------

async def main():

    print("Payment Verification Bot is running...")

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
