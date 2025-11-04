import os
from django.core.management.base import BaseCommand
from ai_engine.llm_agent import generate_reply
from ai_engine.asr_tts import generate_voice_reply

class Command(BaseCommand):
    help = "Simulate WhatsApp + Voice agent locally (no internet or APIs)"

    def handle(self, *args, **options):
        print("\n🤖 Offline Loan AI Agent ready. Type 'exit' to quit.\n")
        borrower = input("Enter borrower name: ") or "Aishwarya R"
        while True:
            user_msg = input(f"🧍 {borrower}: ")
            if user_msg.lower() in ["exit", "quit"]:
                break

            print("🤔 Thinking...")
            ai_reply = generate_reply(user_msg, borrower_context=borrower)
            print(f"💬 Agent: {ai_reply}")

            # Generate voice response
            try:
                voice_path = generate_voice_reply(ai_reply)
                if voice_path and os.path.exists(voice_path):
                    print(f"🔊 Voice generated at: {voice_path}")
                else:
                    print("⚠️ No voice file produced.")
            except Exception as e:
                print(f"[TTS ERROR] {e}")

        print("\n✅ Chat session ended.")