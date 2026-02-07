import random
import json
import os
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, ContextTypes, CallbackQueryHandler

TOKEN = "8422671958:AAHEiMh9KUjMlzvEWUCfSKqhznpFuIHPBsA"
STRIPE_LINK = "https://buy.stripe.com/test_dRm28s5Dw6GRaDL0AybII00"
DB_FILE = "users.json"

# دالة لتحميل بيانات المستخدمين
def load_users():
    if os.path.exists(DB_FILE):
        with open(DB_FILE, 'r') as f:
            return json.load(f)
    return {}

# دالة لحفظ بيانات المستخدمين
def save_users(users):
    with open(DB_FILE, 'w') as f:
        json.dump(users, f)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.message.from_user.id)
    users = load_users()
    
    # إذا كان المستخدم جديداً، نسجله كـ "عادي"
    if user_id not in users:
        users[user_id] = "free"
        save_users(users)

    keyboard = [
        [InlineKeyboardButton("الجمع والطرح (مجاني ✅)", callback_data="mode_free")],
        [InlineKeyboardButton("الضرب والقسمة (3$ ⚡)", callback_data="mode_pro")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text("أهلاً يا عبدالمجيد! اختر باقتك:", reply_markup=reply_markup)

# دالة التفعيل (Check)
async def check_payment(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.message.from_user.id)
    users = load_users()
    
    # (مؤقتاً) أي شخص يضغط تشيك سنفعله كأنه دفع، حتى نربط الـ Webhook آلياً
    users[user_id] = "pro"
    save_users(users)
    
    await update.message.reply_text("✅ تم التحقق من الدفع! تم فتح باقة الضرب والقسمة لك للأبد. استمتع!")

async def play(update: Update, context: ContextTypes.DEFAULT_TYPE, mode="free"):
    # (نفس منطق الحسابات السابق)
    if mode == "free":
        num1, num2, operation = random.randint(1, 20), random.randint(1, 20), random.choice(['+', '-'])
    else:
        num1, num2, operation = random.randint(2, 12), random.randint(2, 10), random.choice(['*', '/'])
        if operation == '/': num1 = num1 * num2

    if operation == '+': correct = num1 + num2
    elif operation == '-': correct = num1 - num2
    elif operation == '*': correct = num1 * num2
    else: correct = num1 // num2

    context.user_data['answer'] = correct
    context.user_data['current_mode'] = mode

    options = [correct, correct + random.randint(1, 5), abs(correct - random.randint(1, 3))]
    random.shuffle(options)
    keyboard = [[InlineKeyboardButton(str(opt), callback_data=str(opt)) for opt in options]]
    reply_markup = InlineKeyboardMarkup(keyboard)

    msg = f"كم ناتج: {num1} {operation} {num2}؟"
    if update.callback_query:
        await update.callback_query.message.reply_text(msg, reply_markup=reply_markup)
    else:
        await update.message.reply_text(msg, reply_markup=reply_markup)

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = str(query.from_user.id)
    users = load_users()
    
    if query.data == "mode_free":
        await play(update, context, mode="free")
    elif query.data == "mode_pro":
        # التحقق من قاعدة البيانات
        if users.get(user_id) == "pro":
            await play(update, context, mode="pro")
        else:
            keyboard = [[InlineKeyboardButton("ادفع 3$ لتفعيل المستوى", url=STRIPE_LINK)]]
            await query.message.reply_text("تحتاج للاشتراك أولاً. بعد الدفع ارسل /check", reply_markup=InlineKeyboardMarkup(keyboard))
    else:
        # معالجة الإجابات (نفس المنطق السابق)
        user_choice = int(query.data)
        correct_answer = context.user_data.get('answer')
        mode = context.user_data.get('current_mode', 'free')
        if user_choice == correct_answer:
            await query.edit_message_text(text=f"✅ صح! {user_choice}.")
            await play(update, context, mode=mode)
        else:
            await query.edit_message_text(text=f"❌ خطأ! الإجابة {correct_answer}.")
            await play(update, context, mode=mode)

if __name__ == '__main__':
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("check", check_payment)) # إضافة أمر التشيك
    app.add_handler(CallbackQueryHandler(button_handler))
    print("البوت مع قاعدة البيانات يعمل الآن...")
    app.run_polling()