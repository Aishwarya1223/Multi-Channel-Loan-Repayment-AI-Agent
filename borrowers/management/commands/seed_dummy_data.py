# borrowers/management/commands/seed_dummy_data.py
from django.core.management.base import BaseCommand
from borrowers.models import Borrower
from conversations.models import Conversation
from django.utils import timezone
import random
import datetime

class Command(BaseCommand):
    help = "Seed dummy borrower and conversation data for testing"

    def handle(self, *args, **options):

        names = [
            ("Aishwarya R","919739285149"),
            ("Sheela M","919740818359"),
        ]

        now = timezone.now()

        for i, (name, phone) in enumerate(names):
            loan_id = f"LN-{1000 + i}"
            loan_amount = random.randint(20000, 200000)
            due_amount = random.randint(1000, min(loan_amount // 4, 50000))
            due_date = (now.date() + datetime.timedelta(days=random.randint(-15, 30)))

            borrower, created = Borrower.objects.get_or_create(
                phone_number=phone,
                defaults={
                    "name": name,
                    "email": f"{name.split()[0].lower()}@example.com",
                    "loan_id": loan_id,
                    "loan_amount": loan_amount,
                    "due_amount": due_amount,
                    "due_date": due_date,
                    "status": random.choice(["Active", "Overdue", "Closed"]),
                    "last_interaction": now - datetime.timedelta(days=random.randint(0, 10)),
                    "notes": "Seed data - test borrower"
                }
            )

            # If borrower already existed, ensure required fields exist
            if not created:
                borrower.loan_id = borrower.loan_id or loan_id
                borrower.loan_amount = borrower.loan_amount or loan_amount
                borrower.due_amount = borrower.due_amount or due_amount
                borrower.due_date = borrower.due_date or due_date
                borrower.save()

            # Create a few conversation messages for each borrower
            convo_msgs = [
                ("Borrower", f"Hello, this is {name}. I need help with my EMI payment."),
                ("AI", "Hi! Sure, I can assist. Can you share your loan ID?"),
                ("Borrower", borrower.loan_id),
                ("AI", f"Thanks. You have ₹{borrower.due_amount} due on {borrower.due_date}. Would you like to pay now?")
            ]

            # Spread timestamps a bit so recent_convos looks natural
            for idx, (sender, msg_text) in enumerate(convo_msgs):
                Conversation.objects.create(
                    borrower=borrower,
                    sender=sender,
                    message=msg_text,
                    channel="whatsapp",
                    is_reply_generated=(sender == "AI"),
                    timestamp=now - datetime.timedelta(hours=(idx + random.randint(1, 48)))
                )

        self.stdout.write(self.style.SUCCESS("Dummy borrowers and conversations seeded successfully!"))
