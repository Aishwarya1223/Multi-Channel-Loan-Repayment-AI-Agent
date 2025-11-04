# test_meta_voice.py
import os
import sys
import time
import tempfile
import requests
import certifi
from dotenv import load_dotenv
import os, certifi
os.environ["REQUESTS_CA_BUNDLE"] = certifi.where()

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.append(ROOT_DIR)
os.chdir(ROOT_DIR)

load_dotenv()
os.environ["REQUESTS_CA_BUNDLE"] = certifi.where()

META_ACCESS_TOKEN = os.getenv("META_ACCESS_TOKEN")
META_PHONE_NUMBER_ID = os.getenv("META_PHONE_NUMBER_ID")
RECIPIENT = os.getenv("TEST_RECEIVER", "+919739285149")

if not META_ACCESS_TOKEN or not META_PHONE_NUMBER_ID or not RECIPIENT:
    raise SystemExit("Please set META_ACCESS_TOKEN, META_PHONE_NUMBER_ID and TEST_RECEIVER in your .env")

BASE = f"https://graph.facebook.com/v20.0/{META_PHONE_NUMBER_ID}"
HEADERS = {"Authorization": f"Bearer {META_ACCESS_TOKEN}"}

# import your TTS function (optional)
try:
    from ai_engine.asr_tts import generate_voice_reply  # your existing TTS
except Exception as e:
    generate_voice_reply = None
    print("Warning: could not import generate_voice_reply from ai_engine.asr_tts:", e)

# fallback TTS using gTTS
def fallback_gtts(text: str) -> str:
    """Use gTTS to create an mp3 and return filepath."""
    try:
        from gtts import gTTS
    except Exception as e:
        raise RuntimeError("gTTS not installed. pip install gTTS") from e

    tts = gTTS(text=text, lang="en")
    fd, path = tempfile.mkstemp(suffix=".mp3")
    os.close(fd)
    tts.save(path)
    return path

def normalize_phone(raw: str) -> str:
    return "".join(ch for ch in str(raw) if ch.isdigit())

def upload_media(file_path: str) -> str:
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File not found: {file_path}")
    with open(file_path, "rb") as f:
        files = {"file": (os.path.basename(file_path), f, "audio/mpeg")}
        data = {"messaging_product": "whatsapp"}
        r = requests.post(f"{BASE}/media", headers=HEADERS, files=files, data=data, timeout=60)
    r.raise_for_status()
    j = r.json()
    media_id = j.get("id")
    if not media_id:
        raise RuntimeError(f"Upload succeeded but no media id returned: {j}")
    return media_id

def send_audio(to: str, media_id: str):
    to_digits = normalize_phone(to)
    payload = {"messaging_product": "whatsapp", "to": to_digits, "type": "audio", "audio": {"id": media_id}}
    r = requests.post(f"{BASE}/messages", headers={**HEADERS, "Content-Type": "application/json"}, json=payload, timeout=15)
    r.raise_for_status()
    return r.json()

if __name__ == "__main__":
    TEXT = os.getenv("TEST_VOICE_TEXT", "Hello — this is a test voice message from your Loan AI Agent.")
    print("Text for TTS:", TEXT)

    mp3_path = None

    # 1) First try your existing generate_voice_reply (if available)
    if generate_voice_reply:
        try:
            print("Trying existing generate_voice_reply()...")
            mp3_path = generate_voice_reply(TEXT)
            if mp3_path:
                print("generate_voice_reply returned:", mp3_path)
            else:
                print("generate_voice_reply returned None or empty path.")
        except Exception as e:
            print("generate_voice_reply raised error:", e)
            mp3_path = None

    # 2) If that failed, use gTTS fallback
    if not mp3_path or not os.path.exists(mp3_path):
        print("Using fallback gTTS to produce mp3...")
        try:
            mp3_path = fallback_gtts(TEXT)
            print("gTTS produced:", mp3_path)
        except Exception as e:
            raise SystemExit("Fallback TTS failed: " + str(e))

    # 3) Upload and send
    try:
        print("Uploading audio to Meta...")
        media_id = upload_media(mp3_path)
        print("Uploaded. media_id =", media_id)
    except Exception as e:
        raise SystemExit("Upload failed: " + str(e))

    try:
        print("Sending audio message to", RECIPIENT)
        resp = send_audio(RECIPIENT, media_id)
        print("Send response:", resp)
    except Exception as e:
        raise SystemExit("Send failed: " + str(e))

    # 4) Optionally poll message status
    msg_id = resp.get("messages", [{}])[0].get("id")
    if msg_id:
        print("Message id:", msg_id)
        for i in range(6):
            rr = requests.get(f"https://graph.facebook.com/v20.0/{msg_id}", headers=HEADERS)
            print("Status poll:", rr.status_code, rr.text)
            time.sleep(1)
    else:
        print("No message id in response; check API response above.")

    print("Done.")
