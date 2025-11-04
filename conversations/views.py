# views.py
import os
import json
import requests
import certifi
import threading
import traceback
import datetime
from typing import Optional, Dict, Any
from django.conf import settings
from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt

from ai_engine.llm_agent import generate_reply
from ai_engine.asr_tts import generate_voice_reply
from ai_engine.asr_tts import generate_text_from_audio 
import tempfile
import shutil

META_ACCESS_TOKEN = getattr(settings, "META_ACCESS_TOKEN", os.getenv("META_ACCESS_TOKEN", ""))
META_PHONE_NUMBER_ID = getattr(settings, "META_PHONE_NUMBER_ID", os.getenv("META_PHONE_NUMBER_ID", ""))
META_VERIFY_TOKEN = getattr(settings, "META_VERIFY_TOKEN", os.getenv("META_VERIFY_TOKEN", "loan_ai_agent_token"))

# Base URL for media/messages endpoints (versioned)
GRAPH_API_VERSION = "v20.0"
BASE_URL = f"https://graph.facebook.com/{GRAPH_API_VERSION}/{META_PHONE_NUMBER_ID}"

HEADERS = {"Authorization": f"Bearer {META_ACCESS_TOKEN}"} if META_ACCESS_TOKEN else {}

# ensure requests uses system certs
os.environ["REQUESTS_CA_BUNDLE"] = certifi.where()

# Simple in-memory dedupe for message ids (ephemeral, not persistent)
_processed_message_ids = set()
_PROCESSED_TTL_SECONDS = 60 * 60
_last_cleanup = datetime.datetime.utcnow()


# --------------------------------------------------------------------
# Utility helpers
# --------------------------------------------------------------------
def _cleanup_processed_ids():
    global _processed_message_ids, _last_cleanup
    now = datetime.datetime.utcnow()
    if (now - _last_cleanup).total_seconds() > _PROCESSED_TTL_SECONDS:
        _processed_message_ids.clear()
        _last_cleanup = now


def normalize_phone(raw: Optional[str]) -> str:
    """Normalize phone to digits-only string acceptable to WhatsApp Cloud (e.g. '919739285149')."""
    if not raw:
        return ""
    s = str(raw)
    return "".join(ch for ch in s if ch.isdigit())


def upload_audio(file_path: str, timeout: int = 60) -> Optional[str]:
    """
    Upload an audio file to WhatsApp (Graph API) and return media_id.
    Returns None on failure.
    """
    try:
        with open(file_path, "rb") as f:
            files = {"file": (os.path.basename(file_path), f, "audio/mpeg")}
            data = {"messaging_product": "whatsapp"}
            # Do NOT set Content-Type header for multipart; requests will set it.
            r = requests.post(f"{BASE_URL}/media", headers=HEADERS, files=files, data=data, timeout=timeout)
        r.raise_for_status()
        media_id = r.json().get("id")
        print("[upload_audio] uploaded media_id:", media_id)
        return media_id
    except Exception as e:
        print("[upload_audio] failed:", e)
        try:
            print("[upload_audio] response:", getattr(e, "response", None))
        except Exception:
            pass
        return None


def send_meta_audio(to: str, media_id: str) -> Dict[str, Any]:
    """Send an audio message (requires previously uploaded media_id)."""
    if not media_id:
        return {"error": "no_media_id"}

    to_digits = normalize_phone(to)
    payload = {
        "messaging_product": "whatsapp",
        "to": to_digits,
        "type": "audio",
        "audio": {"id": media_id},
    }
    try:
        r = requests.post(f"{BASE_URL}/messages", headers={**HEADERS, "Content-Type": "application/json"}, json=payload, timeout=15)
        r.raise_for_status()
        print("[send_meta_audio] sent:", r.status_code, r.text)
        return r.json()
    except Exception as e:
        print("[send_meta_audio] failed:", e)
        try:
            print("[send_meta_audio] response:", r.status_code, r.text)
        except Exception:
            pass
        return {"error": str(e)}


def send_meta_text(to_number: str, text: str, timeout: int = 10) -> Dict[str, Any]:
    """Send a plain text WhatsApp message using Graph API."""
    if not META_PHONE_NUMBER_ID or not META_ACCESS_TOKEN:
        raise RuntimeError("Missing META_PHONE_NUMBER_ID or META_ACCESS_TOKEN")

    to_digits = normalize_phone(to_number)
    url = f"https://graph.facebook.com/v16.0/{META_PHONE_NUMBER_ID}/messages"
    payload = {
        "messaging_product": "whatsapp",
        "to": to_digits,
        "type": "text",
        "text": {"body": text}
    }
    headers = {"Authorization": f"Bearer {META_ACCESS_TOKEN}"}
    r = requests.post(url, json=payload, headers=headers, timeout=timeout)
    try:
        r.raise_for_status()
    except Exception as e:
        print("[send_meta_text] send failed", getattr(r, "status_code", None), getattr(r, "text", None))
        raise
    print("[send_meta_text] response:", r.status_code, r.text)
    return r.json()


# --------------------------------------------------------------------
# Background worker
# --------------------------------------------------------------------
def _process_incoming_message(sender: str, text: str, message_id: Optional[str] = None):
    
    try:
        print("[worker] start processing", sender, (text or "")[:200], "msgid:", message_id)

        # simple in-memory dedupe
        if message_id:
            _cleanup_processed_ids()
            if message_id in _processed_message_ids:
                print("[worker] duplicate message_id; skipping:", message_id)
                return
            _processed_message_ids.add(message_id)

        norm_sender = normalize_phone(sender) if sender else sender

        # TODO: replace with actual DB lookup for borrower context if available
        borrower_context = f"Inbound from {norm_sender}"

        # generate reply (handle different generate_reply signatures)
        try:
            # first attempt common signature
            reply_text = generate_reply(query=text, borrower_context=borrower_context)
        except TypeError:
            # fallback if your generate_reply expects different args
            try:
                reply_text = generate_reply(text, borrower_context)
            except Exception as e:
                print("[worker] generate_reply fallback failed:", e)
                traceback.print_exc()
                reply_text = "Thanks — we received your message and will get back to you shortly."
        except Exception as e:
            print("[worker] generate_reply failed:", e)
            traceback.print_exc()
            reply_text = "Thanks — we received your message and will get back to you shortly."

        # send text reply
        try:
            resp = send_meta_text(norm_sender, reply_text)
            print("[worker] send_meta_text resp:", resp)
        except Exception as e:
            print("[worker] send_meta_text failed:", e)
            traceback.print_exc()

        # Optionally create & send voice (uncomment if you want voice replies)
        # try:
        #     mp3 = generate_voice_reply(reply_text)
        #     if mp3:
        #         # mp3 can be path, bytes, file-like, or http response-like
        #         tmp_path = None
        #         if isinstance(mp3, str):
        #             tmp_path = mp3
        #         elif isinstance(mp3, bytes):
        #             import tempfile
        #             fd, tmp_path = tempfile.mkstemp(suffix=".mp3")
        #             os.close(fd)
        #             with open(tmp_path, "wb") as f:
        #                 f.write(mp3)
        #         elif hasattr(mp3, "content"):
        #             import tempfile
        #             fd, tmp_path = tempfile.mkstemp(suffix=".mp3")
        #             os.close(fd)
        #             with open(tmp_path, "wb") as f:
        #                 f.write(mp3.content)
        #         elif hasattr(mp3, "read"):
        #             import tempfile
        #             fd, tmp_path = tempfile.mkstemp(suffix=".mp3")
        #             os.close(fd)
        #             with open(tmp_path, "wb") as f:
        #                 f.write(mp3.read())
        #         else:
        #             tmp_path = None
        #
        #         if tmp_path:
        #             media_id = upload_audio(tmp_path)
        #             if media_id:
        #                 send_meta_audio(norm_sender, media_id)
        #             try:
        #                 os.remove(tmp_path)
        #             except Exception:
        #                 pass
        # except Exception as e:
        #     print("[worker] voice generation/send failed:", e)
        #     traceback.print_exc()

        print("[worker] done for", sender)
    except Exception as exc:
        print("[worker] unexpected exception:", exc)
        traceback.print_exc()


# --------------------------------------------------------------------
# Webhook endpoint
# --------------------------------------------------------------------
@csrf_exempt
def whatsapp_webhook(request):
    # GET verification handshake
    if request.method == "GET":
        mode = request.GET.get("hub.mode")
        token = request.GET.get("hub.verify_token")
        challenge = request.GET.get("hub.challenge")
        print("[webhook] GET verify attempt:", mode, token, "challenge:", challenge)
        if mode == "subscribe" and token == META_VERIFY_TOKEN:
            return HttpResponse(challenge)
        return HttpResponse("Forbidden", status=403)

    # POST incoming messages
    if request.method == "POST":
        import datetime
        print("[webhook] GOT POST at", datetime.datetime.utcnow().isoformat())
        print("[webhook] RAW BODY (first 8k):", request.body.decode("utf-8")[:8000])
        try:
            raw_body = request.body.decode("utf-8")
            payload = json.loads(raw_body)
        except Exception as e:
            print("[webhook] invalid JSON:", e)
            return JsonResponse({"status": "invalid_json"}, status=400)

        # log truncated body for debugging
        try:
            print("[webhook] RAW BODY (truncated):", raw_body[:8000])
        except Exception:
            pass

        # robust extraction
        try:
            found = False
            for entry in payload.get("entry", []):
                # iterate changes (typical for WhatsApp Cloud)
                for change in entry.get("changes", []) or []:
                    value = change.get("value", {}) or {}
                    metadata = value.get("metadata", {}) or {}
                    contacts = value.get("contacts", []) or []
                    messages = value.get("messages", []) or []

                    # sometimes messages may appear directly under entry['changes'] or other shapes
                    if not messages and entry.get("messaging"):
                        messages = entry.get("messaging", [])

                    for msg in messages:
                        found = True
                        message_id = msg.get("id") or msg.get("message_id")
                        sender = msg.get("from") or (contacts[0].get("wa_id") if contacts else None) or metadata.get("phone_number_id")
                        mtype = msg.get("type") or (msg.get("message") or {}).get("type")
                        text = ""

                        if mtype == "text":
                            text = msg.get("text", {}).get("body") or ""
                        elif mtype == "interactive":
                            interactive = msg.get("interactive", {}) or (msg.get("message") or {}).get("interactive", {})
                            if interactive.get("button_reply"):
                                text = interactive["button_reply"].get("title") or interactive["button_reply"].get("id", "")
                            elif interactive.get("list_reply"):
                                text = interactive["list_reply"].get("title") or interactive["list_reply"].get("id", "")
                        elif mtype in ("audio", "voice"):
                            # WhatsApp sends audio info under msg['audio'] or msg['voice'] depending on payload
                            media_id = None
                            if "audio" in msg and isinstance(msg["audio"], dict):
                                media_id = msg["audio"].get("id")
                            elif "voice" in msg and isinstance(msg["voice"], dict):
                                media_id = msg["voice"].get("id")
                            # fallback to any media id fields
                            if not media_id:
                                media_id = msg.get("id") or msg.get("message_id")

                            if media_id:
                                try:
                                    # 1) Get media metadata (this returns a temporary download URL)
                                    media_meta_url = f"https://graph.facebook.com/v20.0/{media_id}"
                                    meta_resp = requests.get(media_meta_url, headers=HEADERS, timeout=10)
                                    meta_resp.raise_for_status()
                                    meta_json = meta_resp.json()
                                    download_url = meta_json.get("url") or meta_json.get("secure_url")

                                    if not download_url:
                                        print("[webhook] audio: no download url in media metadata:", meta_json)
                                        text = "[voice message - download failed]"
                                    else:
                                        # 2) Download actual audio bytes
                                        dl_resp = requests.get(download_url, headers=HEADERS, timeout=30, stream=True)
                                        dl_resp.raise_for_status()

                                        # 3) Save to a temp file with proper suffix (WhatsApp often sends .ogg/opus)
                                        fd, tmp_path = tempfile.mkstemp(suffix=".ogg")
                                        os.close(fd)
                                        with open(tmp_path, "wb") as out_f:
                                            shutil.copyfileobj(dl_resp.raw, out_f)

                                        print("[webhook] downloaded audio to:", tmp_path)

                                        # 4) Transcribe using your function
                                        try:
                                            transcript = generate_text_from_audio(tmp_path)
                                            # sanitize transcript
                                            text = transcript.strip() if isinstance(transcript, str) else str(transcript)
                                            print("[webhook] transcript:", (text or "")[:400])
                                        except Exception as e:
                                            print("[webhook] transcription failed:", e)
                                            traceback.print_exc()
                                            text = "[voice message - transcription failed]"

                                        # 5) cleanup temp file immediately after transcription
                                        try:
                                            os.remove(tmp_path)
                                        except Exception:
                                            pass

                                except Exception as e:
                                    print("[webhook] failed handling audio media:", e)
                                    traceback.print_exc()
                                    text = "[voice message - error downloading]"
                            else:
                                print("[webhook] no media_id found for audio message")
                                text = "[voice message]"
                        else:
                            text = msg.get("text", {}).get("body") or msg.get("body") or ""
                            if not text and "message" in msg:
                                text = json.dumps(msg["message"])[:512]

                        print("[webhook] incoming:", {"sender": sender, "type": mtype, "text": (text or "")[:240], "message_id": message_id})

                        # OPTIONAL synchronous ack for debug:
                        # try:
                        #     send_meta_text(sender, "Got your message — we'll reply shortly.")
                        # except Exception as e:
                        #     print("[webhook] quick ack failed:", e)

                        # start worker (background)
                        thread = threading.Thread(target=_process_incoming_message, args=(sender, text, message_id))
                        thread.daemon = True
                        thread.start()

            if not found:
                print("[webhook] no message found in payload")
            # Always return quickly
            return JsonResponse({"status": "received"})
        except Exception as exc:
            print("[webhook] processing error:", exc)
            traceback.print_exc()
            return JsonResponse({"status": "error", "error": str(exc)}, status=500)

    return HttpResponse("Invalid method", status=405)


def get_conversations(request, borrower_id):
    """Return conversation list for a borrower - replace with real DB logic."""
    # TODO: implement real retrieval
    return JsonResponse({"borrower_id": borrower_id, "conversations": []})


@csrf_exempt
def send_message(request, borrower_id):
    """Send a message to borrower_id (placeholder)."""
    # TODO: implement mapping borrower_id -> phone and real sending
    try:
        body = json.loads(request.body.decode("utf-8") or "{}")
    except Exception:
        body = {}
    text = body.get("text", "Hello")
    # lookup borrower's phone in DB here
    # phone = ...
    return JsonResponse({"borrower_id": borrower_id, "status": "not_implemented", "text": text})


@csrf_exempt
def voice_webhook(request):
    """Placeholder for voice / media webhook handling if you use voice transcription."""
    try:
        payload = json.loads(request.body.decode("utf-8") or "{}")
    except Exception:
        payload = {}
    print("[voice_webhook] payload:", json.dumps(payload)[:2000])
    return JsonResponse({"status": "voice webhook received"})