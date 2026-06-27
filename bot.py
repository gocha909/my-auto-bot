import os
import logging
import time
from dotenv import load_dotenv
from PIL import Image
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ( Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes )
from google import genai
from google.genai import types

# 🔄 იძულებითი გადაწერის რეჟიმი პროქსის ხაფანგების ასაცილებლად
load_dotenv(override=True)

logging.basicConfig(format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO)
logger = logging.getLogger(__name__)

api_key = os.getenv("GEMINI_API_KEY")
token = os.getenv("TELEGRAM_BOT_TOKEN")

client = genai.Client(api_key=api_key)

# 👑 ჩაწერე აქ შენი ნამდვილი ტელეგრამ ID!
OWNER_ID = 2005746345

ALLOWED_FILE = "allowed_users.txt"
USER_PROMO_COOLDOWN = {}

def load_allowed_users():
    if not os.path.exists(ALLOWED_FILE):
        with open(ALLOWED_FILE, "w") as f:
            f.write(f"{OWNER_ID}\n")
        return {OWNER_ID}
    with open(ALLOWED_FILE, "r") as f:
        return {int(line.strip()) for line in f if line.strip().isdigit()}

def add_allowed_user(user_id):
    users = load_allowed_users()
    if user_id not in users:
        with open(ALLOWED_FILE, "a") as f:
            f.write(f"{user_id}\n")

def get_promo_keyboard():
    keyboard = [
        [
            InlineKeyboardButton("📺 YouTube არხი", url="https://www.youtube.com/@Gocha909"),
            InlineKeyboardButton("📸 Instagram პროფაილი", url="https://www.instagram.com/gocha909")
        ]
    ]
    return InlineKeyboardMarkup(keyboard)

# ⏳ მარკეტინგული ფუნქცია: ყოველ 5 წუთში ერთხელ ჯერ რეკლამას აგდებს
async def send_promo_if_needed(update: Update):
    user_id = update.effective_user.id
    current_time = time.time()
    last_promo = USER_PROMO_COOLDOWN.get(user_id, 0)

    # 300 წამი = 5 წუთი
    if current_time - last_promo >= 300:
        USER_PROMO_COOLDOWN[user_id] = current_time
        await update.message.reply_text(
            text="""📢 სანამ თქვენს კითხვაზე პასუხს მიიღებდეთ, არ დაგავიწყდეთ ჩემი არხების გამოწერა საინტერესო ავტო-ვიდეოებისთვის! 🏎️👇""",
            reply_markup=get_promo_keyboard()
        )

SYSTEM_PROMPT = """შენ ხარ გამოცდილი ავტომობილის მექანიკოსი. ეხმარე მომხმარებლებს მანქანის დიაგნოსტიკასა და შეკეთებაში.
პასუხები მიეცი ქართულ ენაზე, მარტივად და გასაგებად. გამოიყენე შესაბამისი ემოჯიები.
თუ მომხმარებელი გიგზავნის ფოტოს, ყურადღებით დაათვალიერე დეტალები (მაგალითად: დაზიანებული დეტალი, ხელსაწყო, პანელზე ანთებული ნიშანი, ზეთის ფერი ან კოდი) და დაუსვი მაქსიმალურად ზუსტი დიაგნოზი.
თუ მომხმარებელი გთხოვს ფოტოებს ან ვიდეოებს, პასუხის ბოლოში ჩაუსვი პირდაპირი Google Images და YouTube ლინკები ინგლისური საძიებო სიტყვებით."""

async def check_access(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    user_id = update.effective_user.id
    allowed_users = load_allowed_users()

    if user_id not in allowed_users:
        await update.message.reply_text(
            text="""🔒 წვდომა შეზღუდულია! მოთხოვნა გაეგზავნა ბოტის მფლობელს დასადასტურებლად.

👇 მანამ კი შეგიძლიათ თვალი ადევნოთ ჩემს არხებს საინტერესო ავტო-კონტენტისთვის:""",
            reply_markup=get_promo_keyboard()
        )

        keyboard = [
            [
                InlineKeyboardButton("✅ დაშვება", callback_data=f"app_{user_id}"),
                InlineKeyboardButton("❌ უარყოფა", callback_data=f"rej_{user_id}")
            ]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await context.bot.send_message(
            chat_id=OWNER_ID,
            text=f"🔔 **მოთხოვნა წვდომაზე:**\n\n"
                 f"👤 სახელი: {update.effective_user.first_name}\n"
                 f"🆔 იუზერნეიმი: @{update.effective_user.username}\n"
                 f"🔑 ID: `{user_id}`\n\n"
                 f"მისცემ უფლებას გამოიყენოს ბოტი?",
            reply_markup=reply_markup
        )
        return False
    return True

async def button_callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if query.from_user.id != OWNER_ID:
        return

    data = query.data
    action, target_id = data.split("_")[0], int(data.split("_")[1])

    if action == "app":
        add_allowed_user(target_id)
        await query.edit_message_text(text=f"✅ მომხმარებელს (ID: {target_id}) წვდომა წარმატებით დაუდასტურდა!")
        try:
            await context.bot.send_message(
                chat_id=target_id,
                text="""🎉 გილოცავთ! მფლობელმა დაადასტურა თქვენი მოთხოვნა. ბოტი მზად არის მუშაობისთვის!

👇 გამოიწერე ჩვენი სოციალური ქსელები:""",
                reply_markup=get_promo_keyboard()
            )
        except Exception: pass
    elif action == "rej":
        await query.edit_message_text(text=f"❌ მომხმარებელს (ID: {target_id}) მოთხოვნა უარესყავით.")
        try:
            await context.bot.send_message(chat_id=target_id, text="""❌ სამწუხაროდ, მფლობელმა უარყო თქვენი მოთხოვნა ბოტის გამოყენებაზე.""")
        except Exception: pass

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await check_access(update, context): return
    await update.message.reply_text(
        text="""🚗 ბოტი მზად არის! მომწერე ტექსტი, ხმოვანი შეტყობინება ან გამომიგზავნე ფოტო დიაგნოსტიკისთვის. 📸🎙️

👇 გამოიწერე ჩემი სოციალური ქსელები საინტერესო ავტო-კონტენტისთვის:""",
        reply_markup=get_promo_keyboard()
    )

async def send_split_message(update: Update, text: str):
    if len(text) > 3500:
        chunks = [text[i:i+3500] for i in range(0, len(text), 3500)]
        for chunk in chunks:
            await update.message.reply_text(text=chunk)
    else:
        await update.message.reply_text(text=text)

async def text_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await check_access(update, context): return

    # ⏳ ჯერ რეკლამა
    await send_promo_if_needed(update)

    user_message = update.message.text
    try:
        try:
            await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="typing")
        except Exception: pass

        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=user_message,
            config=types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT)
        )
        # 🤖 მერე პასუხი
        await send_split_message(update, response.text)
    except Exception as e:
        await update.message.reply_text(text=f"❌ შეცდომა: {str(e)}")

async def voice_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await check_access(update, context): return

    # ⏳ ჯერ რეკლამა
    await send_promo_if_needed(update)

    temp_path = "voice_note.ogg"
    try:
        try:
            await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="typing")
        except Exception: pass

        voice_file = await update.message.voice.get_file()
        await voice_file.download_to_drive(temp_path)
        with open(temp_path, "rb") as f:
            audio_bytes = f.read()
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=[types.Part.from_bytes(data=audio_bytes, mime_type='audio/ogg'), "უპასუხე ქართულად."],
            config=types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT)
        )
        # 🤖 მერე პასუხი
        await send_split_message(update, response.text)
    except Exception as e:
        await update.message.reply_text(text=f"❌ შეცდომა: {str(e)}")
    finally:
        if os.path.exists(temp_path): os.remove(temp_path)

async def photo_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await check_access(update, context): return

    # ⏳ ჯერ რეკლამა
    await send_promo_if_needed(update)

    temp_path = "user_photo.jpg"
    try:
        try:
            await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="typing")
        except Exception: pass

        photo_file = await update.message.photo[-1].get_file()
        await photo_file.download_to_drive(temp_path)

        image = Image.open(temp_path)
        user_caption = update.message.caption or "შეაფასე ეს ფოტო ავტომექანიკოსის ხედვით და დამისვი დიაგნოზი."

        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=[image, user_caption],
            config=types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT)
        )
        # 🤖 მერე პასუხი
        await send_split_message(update, response.text)
    except Exception as e:
        await update.message.reply_text(text=f"❌ ვერ მოხერხდა ფოტოს გაანალიზება: {str(e)}")
    finally:
        if os.path.exists(temp_path): os.remove(temp_path)

def main():
    app = Application.builder().token(token).build()

    logger.info(f"🤖 ბოტის მიერ წაკითხული API გასაღები იწყება: {api_key[:7]}...")

    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CallbackQueryHandler(button_callback_handler))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_handler))
    app.add_handler(MessageHandler(filters.VOICE, voice_handler))
    app.add_handler(MessageHandler(filters.PHOTO, photo_handler))
    logger.info("ბოტი ჩართულია სერვერზე! ✅")
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()
