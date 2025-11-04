import os
from datetime import datetime, timedelta
from dotenv import load_dotenv
from flask import Flask, jsonify, request
from agora_token_builder import RtcTokenBuilder  # مكتبة جديدة لـ Agora

# Load environment variables from .env file
load_dotenv()

# Agora Credentials (read by key name)
AGORA_APP_ID = os.environ.get("AGORA_APP_ID")
AGORA_APP_CERTIFICATE = os.environ.get("AGORA_APP_CERTIFICATE")
BASE_URL = os.environ.get("BASE_URL", "http://localhost:5000")

# Flask App Setup
app = Flask(__name__)

# Helper function to generate an Agora RTC Token
def generate_token(channel_name: str, uid: str = "0", role: int = 1, expiration_hours: int = 24):
    if not AGORA_APP_ID or not AGORA_APP_CERTIFICATE:
        raise ValueError("Missing AGORA_APP_ID or AGORA_APP_CERTIFICATE in .env")

    try:
        uid_int = int(uid) if uid != "0" else 0  # 0 لـ auto UID
        expiration_time = int((datetime.now() + timedelta(hours=expiration_hours)).timestamp())  # Unix timestamp

        token = RtcTokenBuilder.buildTokenWithUid(
            appId=AGORA_APP_ID,
            appCertificate=AGORA_APP_CERTIFICATE,
            channelName=channel_name,
            uid=uid_int,
            role=role,  # 1 = Publisher (للمكالمات)، 2 = Subscriber
            privilegeExpiredTs=expiration_time
        )
        return token
    except Exception as e:
        raise ValueError(f"Failed to generate token: {str(e)}")

@app.route('/token', methods=['GET'])
def get_token():
    channel = request.args.get('channel')
    uid = request.args.get('uid', '0')

    if not channel:
        return jsonify({"error": "Missing 'channel' parameter"}), 400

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
    return f"Agora Token Server is running on {BASE_URL}. Use /token?channel=...&uid=..."

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)