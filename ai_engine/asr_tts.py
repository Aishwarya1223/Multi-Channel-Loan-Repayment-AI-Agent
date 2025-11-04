# ai_engine/asr_tts.py
import os
import tempfile
import logging
from typing import Optional
from dotenv import load_dotenv
load_dotenv()
logger = logging.getLogger(__name__)
import openai
os.environ['OPENAI_API_KEY'] = os.getenv("OPENAI_API_KEY")


USE_OFFLINE_TTS = os.getenv("USE_OFFLINE_TTS", "1") == "1"
PREFERRED_EXT = os.getenv("TTS_PREFERRED_EXT", "mp3")


print("META_ACCESS_TOKEN set? ", bool(os.getenv("META_ACCESS_TOKEN")))
print("META_PHONE_NUMBER_ID:", os.getenv("META_PHONE_NUMBER_ID"))
import os, requests
token = os.getenv("META_ACCESS_TOKEN")
r = requests.get("https://graph.facebook.com/v20.0/me", params={"access_token": token}, timeout=10)
print(r.status_code)
print(r.text)

def _write_bytes_to_tempfile(audio_bytes: bytes, suffix: str) -> str:
    import tempfile, os
    fd, path = tempfile.mkstemp(suffix=suffix)
    os.close(fd)
    with open(path, "wb") as f:
        f.write(audio_bytes)
    return path

def generate_voice_reply(text: str) -> Optional[str]:
    """
    Generate TTS for `text`. Returns path to an audio file (mp3/wav) or None.
    Uses OpenAI TTS, falling back to offline pyttsx3 if configured.
    """
    if not text:
        raise ValueError("text required")
    try:

        try:
            # Try high-level method if available
            client = getattr(openai, "Audio", None)
            if client is not None and hasattr(openai, "audio") and hasattr(openai.audio, "speak"):
                pass

            resp = openai.audio.speech.create(
                model="tts-1",     # or other TTS model from OpenAI docs
                voice="alloy",     # optional voice; check docs for available voice names
                input=text
            )
            # Some SDKs return an object with a `.stream_to_file()` helper:
            try:
                # If resp has stream_to_file, use it
                tmp = tempfile.mktemp(suffix=".mp3")
                if hasattr(resp, "stream_to_file"):
                    resp.stream_to_file(tmp)
                    logger.info("Saved OpenAI TTS to %s", tmp)
                    return tmp
            except Exception:
                pass
            
            audio_bytes = None
            if hasattr(resp, "content"):
                audio_bytes = resp.content
            elif isinstance(resp, dict) and resp.get("audio"):
                audio_bytes = resp["audio"]
            elif hasattr(resp, "audio"):
                audio_bytes = getattr(resp, "audio")
            # If we got bytes, write them out
            if audio_bytes:
                ext = ".mp3" if PREFERRED_EXT == "mp3" else ".wav"
                return _write_bytes_to_tempfile(audio_bytes, suffix=ext)

            # If none of the above worked, log and fall through to fallback
            logger.warning("OpenAI response did not include audio bytes directly; resp type: %s", type(resp))

        except AttributeError:
            # Fallback: call REST endpoint directly with requests if SDK variant doesn't expose helper
            import requests
            headers = {"Authorization": f"Bearer {os.getenv('OPENAI_API_KEY')}"}
            url = "https://api.openai.com/v1/audio/speech"
            payload = {"model": "tts-1", "voice": "alloy", "input": text}
            r = requests.post(url, json=payload, headers=headers, timeout=30)
            if r.status_code == 200 and r.content:
                ext = ".mp3" if PREFERRED_EXT == "mp3" else ".wav"
                return _write_bytes_to_tempfile(r.content, suffix=ext)
            else:
                logger.error("OpenAI audio endpoint returned %s: %s", r.status_code, r.text)
    except Exception as e:
        logger.exception("OpenAI TTS failed: %s", e)

    if USE_OFFLINE_TTS:
        try:
            import pyttsx3, tempfile, os
            fd, wav_path = tempfile.mkstemp(suffix=".wav")
            os.close(fd)
            engine = pyttsx3.init()
            engine.save_to_file(text, wav_path)
            engine.runAndWait()
            logger.info("Saved offline pyttsx3 TTS to %s", wav_path)
            if PREFERRED_EXT == "mp3":
                # optional conversion if pydub + ffmpeg present
                try:
                    from pydub import AudioSegment
                    mp3_path = wav_path[:-4] + ".mp3"
                    AudioSegment.from_wav(wav_path).export(mp3_path, format="mp3")
                    os.remove(wav_path)
                    return mp3_path
                except Exception as conv_e:
                    logger.warning("Could not convert wav->mp3: %s; returning wav", conv_e)
            return wav_path
        except Exception as e:
            logger.exception("Offline fallback pyttsx3 failed: %s", e)

    logger.error("All TTS methods failed; returning None")
    return None
def generate_text_from_audio(file_path: str) -> str:
    """
    Transcribe an audio file (like WhatsApp .ogg voice message) into text.
    Uses OpenAI Whisper API (model: whisper-1).
    """
    openai.api_key = os.getenv("OPENAI_API_KEY")

    try:
        with open(file_path, "rb") as audio_file:
            transcription = openai.Audio.transcriptions.create(
                model="whisper-1",
                file=audio_file
            )
        text = transcription.text.strip()
        print("[generate_text_from_audio] Transcribed text:", text)
        return text
    except Exception as e:
        print("[generate_text_from_audio] Error during transcription:", e)
        return "[Unintelligible voice message]"