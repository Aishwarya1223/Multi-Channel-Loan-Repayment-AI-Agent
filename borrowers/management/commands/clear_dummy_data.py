from django.core.management.base import BaseCommand
from borrowers.models import Borrower
from conversations.models import Conversation

class Command(BaseCommand):
    help = "Delete all borrowers and conversations (dummy data cleanup)"

    def handle(self, *args, **options):
        Conversation.objects.all().delete()
        Borrower.objects.all().delete()
        self.stdout.write(self.style.SUCCESS("🧹 All dummy data deleted successfully!"))