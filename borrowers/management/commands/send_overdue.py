from django.core.management.base import BaseCommand
from borrowers.models import Borrower
from conversations.views import send_meta_text, upload_audio, send_meta_audio
from ai_engine.asr_tts import generate_voice_reply
from ai_engine.llm_agent import generate_reply
import os
import certifi
import tempfile
import logging
from typing import Optional
from conversations.views import normalize_phone
from gtts import gTTS


os.environ["REQUESTS_CA_BUNDLE"] = certifi.where()

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = "Send overdue notifications via WhatsApp (text + voice)"

    def handle(self, *args, **opts):
        borrowers = Borrower.objects.filter(status__iexact="Overdue")

        for b in borrowers:
            # normalize phone number (remove + and spaces)
            to = normalize_phone(b.phone_number)

            try:
                due_date = b.due_date.strftime("%Y-%m-%d")
            except Exception:
                due_date = str(b.due_date)

            text = generate_reply(
                f"Remind {b.name} that their due amount is ₹{b.due_amount} on {b.due_date}.",
                borrower_context="Automated Loan Reminder"
            )


            # -----------------------
            # Send text message
            # -----------------------
            try:
                resp = send_meta_text(to, text)
                print("Send text response:", resp)

                self.stdout.write(self.style.SUCCESS(f"Text sent to {to}"))
            except Exception as e:
                # Log full traceback for debugging but continue to voice step
                logger.exception("Failed to send text to %s", to)
                self.stderr.write(self.style.ERROR(f"Text failed {to}: {e}"))

            # -----------------------
            # Generate and send voice message (robust)
            # -----------------------
            tmp_file_path: Optional[str] = None
            created_tmp_file = False
            try:
                mp3 = generate_voice_reply(text)

                audio_bytes: Optional[bytes] = None

                if mp3 is None:
                    logger.warning("generate_voice_reply returned None for %s", to)
                    try:

                        fd, tmp_file_path = tempfile.mkstemp(suffix=".mp3")
                        os.close(fd)
                        with open(tmp_file_path, "wb") as f:
                            tts = gTTS(text=text, lang="en")
                            tts.write_to_fp(f)
                        created_tmp_file = True
                        logger.info("Used gTTS fallback, saved to %s", tmp_file_path)
                    except Exception:
                        # If fallback unavailable, skip voice gracefully
                        logger.exception("gTTS fallback not available or failed for %s", to)
                        self.stderr.write(self.style.WARNING(f"Voice skipped {to}: TTS unavailable"))
                        continue

                elif isinstance(mp3, str):
                    tmp_file_path = mp3
                elif isinstance(mp3, bytes):
                    audio_bytes = mp3
                elif hasattr(mp3, "content"):
                    # response-like object from httpx/requests
                    audio_bytes = getattr(mp3, "content")
                elif hasattr(mp3, "read"):
                    # file-like
                    audio_bytes = mp3.read()
                else:
                    raise RuntimeError(f"Unsupported return type from generate_voice_reply: {type(mp3)}")

                # If we have raw bytes, write them to a temp file
                if audio_bytes is not None:
                    fd, tmp_file_path = tempfile.mkstemp(suffix=".mp3")
                    os.close(fd)
                    with open(tmp_file_path, "wb") as f:
                        f.write(audio_bytes)
                    created_tmp_file = True

                # Validate file exists before upload
                if not tmp_file_path or not os.path.exists(tmp_file_path):
                    logger.error("No audio file available to upload for %s (path=%s)", to, tmp_file_path)
                    self.stderr.write(self.style.WARNING(f"Voice skipped {to}: audio missing"))
                    continue

                # Determine mime-type from extension
                ext = os.path.splitext(tmp_file_path)[1].lower().lstrip(".")
                if ext in ("mp3", "mpeg"):
                    mime = "audio/mpeg"
                elif ext in ("wav",):
                    mime = "audio/wav"
                else:
                    mime = "application/octet-stream"

                media_id = upload_audio(tmp_file_path) if "upload_audio" in globals() else upload_audio(tmp_file_path)
                if media_id:
                    send_meta_audio(to, media_id)
                    self.stdout.write(self.style.SUCCESS(f"Voice sent to {to}"))
                else:
                    logger.error("upload_audio returned falsy media_id for %s (file %s)", to, tmp_file_path)
                    self.stderr.write(self.style.ERROR(f"Voice upload failed for {to}"))

            except Exception as e:
                logger.exception("Voice failed for %s", to)
                self.stderr.write(self.style.ERROR(f"Voice failed {to}: {e}"))

            finally:
                # cleanup temp file only if we created it here
                if created_tmp_file and tmp_file_path and os.path.exists(tmp_file_path):
                    try:
                        os.remove(tmp_file_path)
                    except Exception:
                        logger.warning("Could not remove temp file %s", tmp_file_path)
