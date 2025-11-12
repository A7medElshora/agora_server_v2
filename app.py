# app.py (معدل: تحسين الـ error handling في generate_token)
import os
import random
from datetime import datetime, timedelta
from dotenv import load_dotenv
from flask import Flask, jsonify, request
from agora_token_builder import RtcTokenBuilder

# Load environment variables from .env file
load_dotenv()

# Agora Credentials
AGORA_APP_ID = os.environ.get("AGORA_APP_ID")
AGORA_APP_CERTIFICATE = os.environ.get("AGORA_APP_CERTIFICATE")
BASE_URL = os.environ.get("BASE_URL", "http://localhost:5000")

# Flask App Setup
app = Flask(__name__)

# تخزين المكالمات: {channel: {'scheduled_time': dt, 'creator_user_id': str}}
scheduled_calls = {}

# قاعدة بيانات بسيطة للمستخدمين (email -> {'password': ..., 'user_id': ...})
users = {
    'admin@example.com': {'password': 'password123', 'user_id': 'user_001'},
    'user1@example.com': {'password': 'pass123', 'user_id': 'user_002'},
    'test@gmail.com': {'password': '123456', 'user_id': 'user_003'},
}

# Helper function to generate a random 4-digit channel name
def generate_random_channel():
    return str(random.randint(1000, 9999))

# Helper function to generate an Agora RTC Token
def generate_token(channel_name: str, uid: str = "0", role: int = 1, expiration_hours: int = 24):
    if not AGORA_APP_ID or not AGORA_APP_CERTIFICATE:
        raise ValueError("Missing AGORA_APP_ID or AGORA_APP_CERTIFICATE in .env")

    try:
        uid_int = int(uid) if uid != "0" else 0  # تأكد إن uid رقم أو 0
        if uid != "0" and not str(uid).isdigit():
            raise ValueError("UID must be a numeric string or '0'")
        expiration_time = int((datetime.now() + timedelta(hours=expiration_hours)).timestamp())

        token = RtcTokenBuilder.buildTokenWithUid(
            appId=AGORA_APP_ID,
            appCertificate=AGORA_APP_CERTIFICATE,
            channelName=channel_name,
            uid=uid_int,
            role=role,
            privilegeExpiredTs=expiration_time
        )
        return token
    except ValueError as ve:
        raise ValueError(f"Invalid UID or token generation failed: {str(ve)}")
    except Exception as e:
        raise ValueError(f"Failed to generate token: {str(e)}")

@app.route('/login', methods=['POST'])
def login():
    try:
        data = request.get_json()
        email = data.get('username')
        password = data.get('password')

        if not email or not password:
            return jsonify({"error": "Missing email or password"}), 400

        if email not in users or users[email]['password'] != password:
            return jsonify({"error": "Invalid email or password"}), 401

        user_id = users[email]['user_id']
        return jsonify({"user_id": user_id, "message": "Login successful"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/create_call', methods=['POST'])
def create_call():
    try:
        data = request.get_json()
        if not data or 'scheduled_time' not in data or 'user_id' not in data:
            return jsonify({"error": "Missing 'scheduled_time' or 'user_id' parameter"}), 400
        
        scheduled_str = data['scheduled_time']
        user_id = data['user_id']
        try:
            scheduled_dt = datetime.strptime(scheduled_str, '%Y-%m-%d %H:%M')
        except ValueError:
            return jsonify({"error": "Invalid date format. Use YYYY-MM-DD HH:MM"}), 400
        
        channel = generate_random_channel()
        scheduled_calls[channel] = {'scheduled_time': scheduled_dt, 'creator_user_id': user_id}
        
        return jsonify({
            'channel': channel,
            'scheduled_time': scheduled_str,
            'message': f'Call created for channel {channel} at {scheduled_str}. Share the channel code with the receiver.'
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/get_schedule', methods=['GET'])
def get_schedule():
    channel = request.args.get('channel')
    if not channel:
        return jsonify({"error": "Missing 'channel' parameter"}), 400
    
    if channel not in scheduled_calls:
        return jsonify({"error": "Channel not found"}), 404
    
    scheduled_data = scheduled_calls[channel]
    scheduled_str = scheduled_data['scheduled_time'].strftime('%Y-%m-%d %H:%M')
    
    return jsonify({
        'channel': channel,
        'scheduled_time': scheduled_str
    })

@app.route('/token', methods=['GET'])
def get_token():
    channel = request.args.get('channel')
    uid = request.args.get('uid', '0')

    if not channel:
        return jsonify({"error": "Missing 'channel' parameter"}), 400
    
    if channel not in scheduled_calls:
        return jsonify({"error": "Channel not found. Create a call first."}), 404
    
    scheduled_data = scheduled_calls[channel]
    scheduled_dt = scheduled_data['scheduled_time']
    now = datetime.now()
    
    if now < scheduled_dt:
        time_diff = scheduled_dt - now
        minutes = int(time_diff.total_seconds() / 60)
        return jsonify({"error": f"Call starts in {minutes} minutes. Scheduled for {scheduled_dt.strftime('%Y-%m-%d %H:%M')}"}), 403
    
    try:
        token = generate_token(channel, uid)
        return jsonify({
            'channel': channel,
            'uid': uid,
            'token': token
        })
    except ValueError as e:
        return jsonify({"error": str(e)}), 400

@app.route('/', methods=['GET'])
def home():
    return f"Agora Token Server is running on {BASE_URL}. Use /login (POST), /create_call (POST), /get_schedule?channel=..., then /token?channel=...&uid=..."

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)