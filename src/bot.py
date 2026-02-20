import telebot
from telebot import types
import requests
import db
import base  

bot = telebot.TeleBot(base.TOKEN)
user_data = {}  

# ========================
@bot.message_handler(commands=['start'])
def send_welcome(message):
    bot.send_message(message.chat.id, "به بات رزرو بلیط هواپیما خوش آمدید!\nبرای رزرو /book را ارسال کنید.")

# ========================
@bot.message_handler(commands=['book'])
def book_command(message):
    markup = types.InlineKeyboardMarkup()
    btn_internal = types.InlineKeyboardButton("پرواز داخلی", callback_data="internal")
    btn_foreign = types.InlineKeyboardButton("پرواز خارجی", callback_data="foreign")
    markup.add(btn_internal, btn_foreign)
    bot.send_message(message.chat.id, "لطفاً نوع پرواز را انتخاب کنید:", reply_markup=markup)

# ========================
@bot.callback_query_handler(func=lambda call: True)
def callback_inline(call):
    chat_id = call.message.chat.id
    
    if call.data in ["internal", "foreign"]:
        user_data[chat_id] = {"flight_type": call.data}

        r = requests.get(f"http://127.0.0.1:8000/cities/{call.data}/origins")
        origins = r.json()["cities"]
        markup = types.InlineKeyboardMarkup()
        for city in origins:
            markup.add(types.InlineKeyboardButton(city, callback_data=f"origin_{city}"))
        bot.send_message(chat_id, "لطفاً مبدا را انتخاب کنید:", reply_markup=markup)
    
    elif call.data.startswith("origin_"):
        origin = call.data.split("_")[1]
        user_data[chat_id]["origin"] = origin
        flight_type = user_data[chat_id]["flight_type"]

        r = requests.get(f"http://127.0.0.1:8000/cities/{flight_type}/destinations")
        destinations = r.json()["cities"]
        markup = types.InlineKeyboardMarkup()
        for city in destinations:
            markup.add(types.InlineKeyboardButton(city, callback_data=f"destination_{city}"))
        bot.send_message(chat_id, "لطفاً مقصد را انتخاب کنید:", reply_markup=markup)
    
    elif call.data.startswith("destination_"):
        destination = call.data.split("_")[1]
        user_data[chat_id]["destination"] = destination
        bot.send_message(chat_id, f"مبدا: {user_data[chat_id]['origin']}\nمقصد: {destination}\nحالا لطفاً مشخصات خود را وارد کنید.")

        bot.send_message(chat_id, "نام:")
        bot.register_next_step_handler_by_chat_id(chat_id, get_name)

# ========================
def get_name(message):
    chat_id = message.chat.id
    user_data[chat_id]["name"] = message.text
    bot.send_message(chat_id, "نام خانوادگی:")
    bot.register_next_step_handler_by_chat_id(chat_id, get_lname)

def get_lname(message):
    chat_id = message.chat.id
    user_data[chat_id]["lname"] = message.text
    bot.send_message(chat_id, "کد ملی:")
    bot.register_next_step_handler_by_chat_id(chat_id, get_national_id)

def get_national_id(message):
    chat_id = message.chat.id
    user_data[chat_id]["national_id"] = message.text
    bot.send_message(chat_id, "شماره تماس:")
    bot.register_next_step_handler_by_chat_id(chat_id, get_phone)

def get_phone(message):
    chat_id = message.chat.id
    user_data[chat_id]["phone"] = message.text

    user_id = db.insert_user(
        user_data[chat_id]["name"],
        user_data[chat_id]["lname"],
        user_data[chat_id]["national_id"],
        user_data[chat_id]["phone"]
    )
    flight_id = db.get_flight_id(
        user_data[chat_id]["origin"],
        user_data[chat_id]["destination"]
    )
    if flight_id:
        db.book_ticket(user_id, flight_id)
        bot.send_message(chat_id, "رزرو بلیت با موفقیت انجام شد! ✅")
    else:
        bot.send_message(chat_id, "متاسفانه پرواز پیدا نشد 😢")

# ========================
if __name__ == '__main__':
    bot.infinity_polling()
