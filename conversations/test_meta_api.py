import os
import requests
import sys, os

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(ROOT_DIR)
os.chdir(ROOT_DIR)

from ai_engine.llm_agent import generate_reply
from ai_engine.asr_tts import generate_voice_reply

# --------------------------------------------------------------------
# CONFIGURATION
# --------------------------------------------------------------------
META_ACCESS_TOKEN = os.getenv("META_ACCESS_TOKEN", "EAAguGbsB........yourtoken........")
META_PHONE_NUMBER_ID = os.getenv("META_PHONE_NUMBER_ID", "756764724190714")
META_API_URL = f"https://graph.facebook.com/v20.0/{META_PHONE_NUMBER_ID}/messages"
META_MEDIA_URL = f"https://graph.facebook.com/v20.0/{META_PHONE_NUMBER_ID}/media"
TEST_RECEIVER = os.getenv("TEST_RECEIVER", "919739285149")

HEADERS = {
    "Authorization": f"Bearer {META_ACCESS_TOKEN}",
    "Content-Type": "application/json",
}


# --------------------------------------------------------------------
# SEND TEXT MESSAGE
# --------------------------------------------------------------------
def send_text(to, message):
    payload = {
        "messaging_product": "whatsapp",
        "to": to,
        "type": "text",
        "text": {"body": message},
    }
    r = requests.post(META_API_URL, headers=HEADERS, json=payload)
    print("Text Response:", r.status_code, r.text)
    r.raise_for_status()


# --------------------------------------------------------------------
# UPLOAD AUDIO + SEND VOICE MESSAGE
# --------------------------------------------------------------------
def send_voice(to, audio_path):
    # Upload audio file
    headers_upload = {"Authorization": f"Bearer {META_ACCESS_TOKEN}"}
    with open(audio_path, "rb") as f:
        files = {"file": (os.path.basename(audio_path), f, "audio/mpeg")}
        data = {"messaging_product": "whatsapp"}
        upload_resp = requests.post(META_MEDIA_URL, headers=headers_upload, files=files, data=data)
    upload_resp.raise_for_status()
    media_id = upload_resp.json().get("id")
    print("Uploaded media_id:", media_id)

    # Send audio
    payload = {
        "messaging_product": "whatsapp",
        "to": to,
        "type": "audio",
        "audio": {"id": media_id},
    }
    r = requests.post(META_API_URL, headers=HEADERS, json=payload)
    print("Audio Response:", r.status_code, r.text)
    r.raise_for_status()


# --------------------------------------------------------------------
# MAIN TEST FUNCTION
# --------------------------------------------------------------------
if __name__ == "__main__":
    print("🔍 Testing Meta WhatsApp API connection...")

    # 1️⃣ Generate a test AI message
    user_prompt = "Hello, can you explain my loan eligibility?"
    ai_reply = generate_reply(user_prompt, borrower_context="Loan assistant testing mode")
    print("AI Reply:", ai_reply)

    # 2️⃣ Send text message
    send_text(TEST_RECEIVER, ai_reply)

    # 3️⃣ Generate and send voice version
    voice_path = generate_voice_reply(ai_reply)
    send_voice(TEST_RECEIVER, voice_path)

    print("Test complete! Check your WhatsApp inbox for both text and voice message.")