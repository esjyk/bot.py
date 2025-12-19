import telebot
from telebot import types
import pyfiglet
import os
import base64
from flask import Flask, request

# Flask app yaratish
app = Flask(__name__)

# Token xavfsizligi uchun environment variable dan olish yoki shifrlangan holda
def _decode_token():
    """Token ni dekodlash"""
    encoded = "ODUxNDg0NDI4OTpBQUVUSlJvZkZDaWloOHZLTGg5c2x1REctci16UzlTM0pV"
    return base64.b64decode(encoded).decode('utf-8')

# Bot konfiguratsiyasi
class BotConfig:
    def __init__(self):
        self._t = _decode_token()
        self._fonts = self._init_fonts()
        self._user_cache = {}
    
    def _init_fonts(self):
        return {
            'standard': 'standard', 'banner': 'banner', 'banner3': 'banner3',
            'big': 'big', 'block': 'block', 'bubble': 'bubble',
            'digital': 'digital', 'doh': 'doh', 'doom': 'doom',
            'drpepper': 'drpepper', 'epic': 'epic', 'fender': 'fender',
            'graffiti': 'graffiti', 'isometric1': 'isometric1', 'larry3d': 'larry3d',
            'lean': 'lean', 'mini': 'mini', 'script': 'script',
            'shadow': 'shadow', 'slant': 'slant', 'small': 'small',
            'smscript': 'smscript', 'smshadow': 'smshadow', 'smslant': 'smslant',
            'speed': 'speed', 'starwars': 'starwars', 'stop': 'stop', 'thin': 'thin'
        }
    
    def get_token(self):
        return self._t
    
    def get_fonts(self):
        return self._fonts
    
    def cache_user_data(self, uid, data):
        self._user_cache[uid] = data
    
    def get_user_data(self, uid):
        return self._user_cache.get(uid)
    
    def clear_user_data(self, uid):
        if uid in self._user_cache:
            del self._user_cache[uid]

# Global konfiguratsiya
_cfg = BotConfig()
bot = telebot.TeleBot(_cfg.get_token())

# ASCII art generator
class AsciiArtGenerator:
    @staticmethod
    def generate(text, font_style):
        try:
            result_parts = []
            for idx, character in enumerate(text):
                if character == ' ':
                    result_parts.append('\n')
                else:
                    figlet_obj = pyfiglet.Figlet(font=font_style, width=200)
                    char_render = figlet_obj.renderText(character).rstrip()
                    filtered_lines = [l for l in char_render.splitlines() if l.strip()]
                    result_parts.append('\n'.join(filtered_lines))
                
                if idx < len(text) - 1 and character != ' ':
                    result_parts.append('')
            
            return '\n'.join(result_parts)
        except pyfiglet.FontNotFound:
            return f"❌ Font topilmadi: {font_style}"
        except Exception as err:
            return f"❌ Xatolik: {str(err)}"

# Keyboard builder
class KeyboardBuilder:
    @staticmethod
    def build_font_selector():
        keyboard = types.InlineKeyboardMarkup(row_width=4)
        font_buttons = []
        
        for font_name, font_code in _cfg.get_fonts().items():
            btn = types.InlineKeyboardButton(
                text=font_name.upper(),
                callback_data=f"font_{font_code}"
            )
            font_buttons.append(btn)
        
        for i in range(0, len(font_buttons), 3):
            keyboard.row(*font_buttons[i:i + 3])
        
        return keyboard
    
    @staticmethod
    def build_retry_keyboard():
        keyboard = types.InlineKeyboardMarkup()
        keyboard.add(types.InlineKeyboardButton(
            "🔄 Boshqa stil tanlash", 
            callback_data="change_font"
        ))
        return keyboard

# Message handlers
class MessageHandler:
    @staticmethod
    def handle_start(msg):
        welcome_text = (
            "👋 Assalomu alaykum!\n\n"
            "Men matnni ASCII art ga o'giradigan botman.\n\n"
            "📝 Menga istalgan matn yuboring va men uni turli ASCII stillariga o'giraman!\n\n"
            "💡 Masalan: Hello, Salom, 2026,"
        )
        bot.send_message(msg.chat.id, welcome_text)
    
    @staticmethod
    def handle_help(msg):
        help_text = (
            "1.Agar botda yaratilgan ASCII matnni nusxalamoqchi bo'lsangiz koddan nusxa olish (Copy code) tugmasini bosing.\n\n"
            "2.ASCII matnni biror joyga yuborishdan oldin, uning boshi va oxiriga quyidagi belgini (```) qo'yishni unutmang:\n\n\n"
            "❗ Muhim:  Bu belgini oddiy qo'shtirnoq (''') bilan adashtirmang, aks holda ASCII matn buziladi."
            "🔒 Telegram xavfsizlik sababli botlarga avtomatik nusxalashga ruxsat bermaydi. \n\n"
            " Agar muamo bolsa iltimos @Azizbek_7003 ga murojat qiling.\n\nNoqulaylik uchun uzr."
        )
        bot.send_message(msg.chat.id, help_text)
    
    @staticmethod
    def handle_text_input(msg):
        user_text = msg.text
        uid = msg.from_user.id
        
        _cfg.cache_user_data(uid, user_text)
        
        keyboard = KeyboardBuilder.build_font_selector()
        
        bot.send_message(
            msg.chat.id,
            f"📝 Sizning matningiz: {user_text}\n\n🎨 ASCII stil tanlang:",
            reply_markup=keyboard
        )

# Callback handlers
class CallbackHandler:
    @staticmethod
    def handle_font_choice(call):
        uid = call.from_user.id
        selected_font = call.data.replace('font_', '')
        
        user_text = _cfg.get_user_data(uid)
        
        if not user_text:
            bot.answer_callback_query(call.id, "❌ Matn topilmadi")
            bot.edit_message_text(
                "❌ Matn topilmadi. Iltimos qaytadan matn yuboring.",
                call.message.chat.id,
                call.message.message_id
            )
            return
        
        bot.answer_callback_query(call.id, f"⏳ Yaratilmoqda...")
        bot.edit_message_text(
            f"⏳ ASCII art yaratilmoqda ({selected_font} stili)...",
            call.message.chat.id,
            call.message.message_id
        )
        
        ascii_output = AsciiArtGenerator.generate(user_text, selected_font)
        
        if ascii_output.startswith("❌"):
            bot.edit_message_text(
                ascii_output,
                call.message.chat.id,
                call.message.message_id
            )
        else:
            if len(ascii_output) > 3900:
                output_message = (
                    f"🎨 Font: {selected_font.upper()}\n\n"
                    "⚠️ Natija juda uzun, qisqartirilgan versiya:\n\n"
                    f"```\n{ascii_output[:3700]}\n...```"
                )
            else:
                output_message = (
                    f"🎨 Font: {selected_font.upper()}\n\n"
                    f"```\n{ascii_output}\n @YourTextArt_bot```"
                )
            
            bot.edit_message_text(
                output_message,
                call.message.chat.id,
                call.message.message_id,
                parse_mode='Markdown'
            )
        
        retry_keyboard = KeyboardBuilder.build_retry_keyboard()
        bot.send_message(
            call.message.chat.id,
            "Boshqa stil tanlashni xohlaysizmi?",
            reply_markup=retry_keyboard
        )
    
    @staticmethod
    def handle_font_change(call):
        uid = call.from_user.id
        user_text = _cfg.get_user_data(uid)
        
        if not user_text:
            bot.answer_callback_query(call.id, "❌ Matn topilmadi")
            bot.edit_message_text(
                "❌ Matn topilmadi. Iltimos qaytadan matn yuboring.",
                call.message.chat.id,
                call.message.message_id
            )
            return
        
        keyboard = KeyboardBuilder.build_font_selector()
        
        bot.answer_callback_query(call.id)
        bot.edit_message_text(
            f"📝 Sizning matningiz: {user_text}\n\n🎨 ASCII stil tanlang:",
            call.message.chat.id,
            call.message.message_id,
            reply_markup=keyboard
        )

# Bot handler registrations
@bot.message_handler(commands=['start'])
def start_cmd(msg):
    MessageHandler.handle_start(msg)

@bot.message_handler(commands=['help'])
def help_cmd(msg):
    MessageHandler.handle_help(msg)

@bot.message_handler(func=lambda m: True)
def text_input(msg):
    MessageHandler.handle_text_input(msg)

@bot.callback_query_handler(func=lambda c: c.data.startswith('font_'))
def font_selection(call):
    CallbackHandler.handle_font_choice(call)

@bot.callback_query_handler(func=lambda c: c.data == 'change_font')
def font_change(call):
    CallbackHandler.handle_font_change(call)

# Webhook endpoint
@app.route('/' + _cfg.get_token(), methods=['POST'])
def webhook():
    """Webhook endpoint"""
    if request.headers.get('content-type') == 'application/json':
        json_data = request.get_json()
        update = telebot.types.Update.de_json(json_data)
        bot.process_new_updates([update])
        return '', 200
    else:
        return '', 403

@app.route('/')
def index():
    return "Bot is running!", 200

@app.route('/set_webhook')
def set_webhook():
    """Webhook o'rnatish uchun"""
    webhook_url = f"https://your-app-name.onrender.com/{_cfg.get_token()}"
    bot.remove_webhook()
    bot.set_webhook(url=webhook_url)
    return f"Webhook set to {webhook_url}", 200

# Main execution
if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
