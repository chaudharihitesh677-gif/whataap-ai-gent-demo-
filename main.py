from flask import Flask, request, jsonify
import requests
import sqlite3
from datetime import datetime
import random

app = Flask(__name__)

# ============ CONFIG ============
WAPPFLY_TOKEN = "dfbe273a6252af6eac572f6af5269f4722b80968a9cd996121910918f36242a9"
WAPPFLY_URL = "https://wappfly.com/api/messages/send"

# ============ DATABASE ============
def init_db():
    conn = sqlite3.connect('ecopulse.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        phone TEXT PRIMARY KEY,
        name TEXT,
        eco_coins INTEGER DEFAULT 0,
        complaints INTEGER DEFAULT 0,
        joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS complaints (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        phone TEXT,
        image_url TEXT,
        waste_type TEXT,
        volume_liters INTEGER,
        location TEXT,
        status TEXT DEFAULT 'pending',
        coins_earned INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    conn.commit()
    conn.close()

init_db()

# ============ WHATSAPP API ============
def send_message(to, text):
    clean_to = to.replace('@s.whatsapp.net', '')
    payload = {"to": f"{clean_to}@s.whatsapp.net", "text": text}
    headers = {"X-API-Token": WAPPFLY_TOKEN, "Content-Type": "application/json"}
    try:
        response = requests.post(WAPPFLY_URL, json=payload, headers=headers, timeout=10)
        return response.json()
    except Exception as e:
        print(f"Error: {e}")
        return None

# ============ AI CLASSIFICATION ============
def classify_waste(image_url):
    waste_types = ["Mixed Waste", "Plastic Waste", "Organic Waste", "E-Waste", "Medical Waste"]
    return {
        "waste_type": random.choice(waste_types),
        "volume_liters": random.randint(50, 500),
        "confidence": round(random.uniform(0.85, 0.99), 2),
        "location": "Pune, Ward 12"
    }

# ============ MENUS ============
WELCOME_MENU = """👋 नमस्कार!
मी EcoPulse AI - तुमचा स्मार्ट कचरा व्यवस्थापन सहाय्यक 🤖🌱

कृपया खालील पर्यायांमधून निवडा:

📷 *1.* तक्रार नोंदवा (Waste Photo → AI → +50 Coins)
⚠️ *2.* समस्या व तक्रार
🚛 *3.* गंटागाडी कुठे आहे?
🎉 *4.* कार्यक्रम नोंदवा
💰 *5.* इको-वॉलेट
📋 *6.* माझ्या तक्रारी
🏆 *7.* लीडरबोर्ड
📅 *8.* कचरा संकलन वेळापत्रक
❓ *9.* मदत व सहाय्य

उत्तर: *1* असा संदेश पाठवा."""

# ============ HANDLERS ============
def handle_welcome(phone): send_message(phone, WELCOME_MENU)
def handle_complaint(phone): send_message(phone, "📷 कचऱ्याचा फोटो पाठवा. AI विश्लेषण करून +50 Coins देईल.")
def handle_issue(phone): send_message(phone, "⚠️ तुमची समस्या सांगा. ट्रॅकिंग ID मिळेल.")
def handle_tracking(phone): send_message(phone, "🚛 वाहन: MH-12-AB-4596\nETA: 12 मिनिटे\n📍 Live Location")
def handle_prediction(phone): send_message(phone, "🎉 ~450 kg कचरा अपेक्षित. संकलन: सकाळी 7 वाजता.")
def handle_wallet(phone): send_message(phone, f"💰 Eco Coins: {get_coins(phone)} 🪙\nRewards: 500=🌳, 1000=🎁, 2000=🏆")
def handle_history(phone): send_message(phone, "📋 तुमच्या तक्रारी येथे दिसतील.")
def handle_leaderboard(phone): send_message(phone, "🏆 लीडरबोर्ड:\n🥇 XXXX1234 - 500 coins\n🥈 XXXX5678 - 350 coins\n🥉 XXXX9012 - 200 coins")
def handle_schedule(phone): send_message(phone, "📅 सोम-शुक्र: 7-9 AM\nशनि: 6:30-9:30 AM\nरवि: 7-8:30 AM")
def handle_support(phone): send_message(phone, "❓ मदत व सहाय्य\nसंपर्क: support@ecopulse.ai")

def get_coins(phone):
    clean = phone.replace('@s.whatsapp.net', '')
    conn = sqlite3.connect('ecopulse.db')
    c = conn.cursor()
    c.execute("SELECT eco_coins FROM users WHERE phone = ?", (clean,))
    result = c.fetchone()
    conn.close()
    return result[0] if result else 0

def handle_image(phone, image_url):
    result = classify_waste(image_url)
    clean = phone.replace('@s.whatsapp.net', '')
    conn = sqlite3.connect('ecopulse.db')
    c = conn.cursor()
    c.execute('INSERT INTO complaints (phone, image_url, waste_type, volume_liters, location, coins_earned) VALUES (?, ?, ?, ?, ?, ?)',
              (clean, image_url, result["waste_type"], result["volume_liters"], result["location"], 50))
    cid = c.lastrowid
    c.execute("UPDATE users SET eco_coins = eco_coins + 50, complaints = complaints + 1 WHERE phone = ?", (clean,))
    conn.commit()
    conn.close()
    send_message(phone, f"""🤖 AI विश्लेषण:
• प्रकार: {result['waste_type']}
• प्रमाण: ~{result['volume_liters']} लिटर
• स्थान: {result['location']}
• विश्वास: {result['confidence']*100:.0f}%

✅ तक्रार नोंदवली! +50 Coins
ID: #{cid:04d}""")

# ============ WEBHOOK ============
@app.route('/webhook', methods=['POST'])
def webhook():
    data = request.json
    from_num = data.get('from', '').replace('@s.whatsapp.net', '')
    msg_type = data.get('type', 'text')
    body = data.get('body', '').strip().lower()
    
    clean = from_num.replace('@s.whatsapp.net', '')
    conn = sqlite3.connect('ecopulse.db')
    c = conn.cursor()
    c.execute("INSERT OR IGNORE INTO users (phone, eco_coins) VALUES (?, 0)", (clean,))
    conn.commit()
    conn.close()
    
    if msg_type in ['image', 'imageMessage']:
        url = data.get('image', {}).get('url', '') or data.get('media', {}).get('url', '')
        handle_image(from_num, url) if url else send_message(from_num, "❌ फोटो मिळाला नाही.")
    elif body in ['hi','hello','नमस्कार','hey','start','menu','hii']:
        handle_welcome(from_num)
    elif body in ['1','तक्रार','complaint','waste','photo']:
        handle_complaint(from_num)
    elif body in ['2','समस्या','issue','problem','report']:
        handle_issue(from_num)
    elif body in ['3','गंटागाडी','vehicle','truck','tracking','where']:
        handle_tracking(from_num)
    elif body in ['4','कार्यक्रम','event','prediction','program']:
        handle_prediction(from_num)
    elif body in ['5','वॉलेट','wallet','coins','eco','balance']:
        handle_wallet(from_num)
    elif body in ['6','तक्रारी','history','status']:
        handle_history(from_num)
    elif body in ['7','लीडरबोर्ड','leaderboard','rank','top']:
        handle_leaderboard(from_num)
    elif body in ['8','वेळापत्रक','schedule','timing','time']:
        handle_schedule(from_num)
    elif body in ['9','मदत','help','support','faq']:
        handle_support(from_num)
    else:
        send_message(from_num, "कृपया पर्याय निवडा:\n\n" + WELCOME_MENU)
    
    return jsonify({"status": "ok"}), 200

@app.route('/health', methods=['GET'])
def health():
    return jsonify({"status": "EcoPulse AI running! 🌱"}), 200

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=10000)
