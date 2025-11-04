from django.db import models
from borrowers.models import Borrower

class Conversation(models.Model):
    """
    Stores borrower-AI messages across multiple channels.
    """
    borrower = models.ForeignKey(Borrower, on_delete=models.CASCADE, related_name="conversation_logs")
    sender = models.CharField(
        max_length=10,
        choices=[("Borrower", "Borrower"), ("AI", "AI")],
    )
    message = models.TextField()
    channel = models.CharField(
        max_length=20,
        choices=[
            ("whatsapp", "WhatsApp"),
            ("voice", "Voice"),
            ("dashboard", "Dashboard"),
        ],
        default="whatsapp"
    )
    timestamp = models.DateTimeField(auto_now_add=True)
    is_reply_generated = models.BooleanField(default=False)

    def __str__(self):
        return f"[{self.channel}] {self.borrower.name} - {self.sender}"

    class Meta:
        ordering = ['-timestamp']
        verbose_name = "Conversation"
        verbose_name_plural = "Conversations"