from django.db import models

class Borrower(models.Model):
    """
    Stores borrower details and repayment information.
    Used by the AI engine to personalize conversations.
    """
    name = models.CharField(max_length=120)
    phone_number = models.CharField(max_length=15, unique=True)
    email = models.EmailField(blank=True, null=True)
    loan_id = models.CharField(max_length=50, unique=True)
    loan_amount = models.DecimalField(max_digits=12, decimal_places=2)
    due_amount = models.DecimalField(max_digits=12, decimal_places=2)
    due_date = models.DateField()
    status = models.CharField(
        max_length=30,
        choices=[
            ("Active", "Active"),
            ("Overdue", "Overdue"),
            ("Closed", "Closed"),
        ],
        default="Active"
    )
    last_interaction = models.DateTimeField(blank=True, null=True)
    notes = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"{self.name} ({self.loan_id})"

    @property
    def is_overdue(self):
        """Returns True if due_date has passed."""
        from datetime import date
        return self.due_date < date.today() and self.status != "Closed"
    

class BorrowerConversation(models.Model):
    """
    Stores borrower <-> AI conversation logs for all channels.
    (WhatsApp, Voice, Web Dashboard)
    """
    borrower = models.ForeignKey(Borrower, on_delete=models.CASCADE, related_name="conversations")
    message_from = models.CharField(
        max_length=10,
        choices=[("Borrower", "Borrower"), ("AI", "AI")],
    )
    message_text = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)
    channel = models.CharField(
        max_length=20,
        choices=[("whatsapp", "WhatsApp"), ("voice", "Voice"), ("dashboard", "Dashboard")],
        default="whatsapp"
    )

    def __str__(self):
        return f"[{self.channel}] {self.borrower.name} → {self.message_from}"


class BorrowerDocument(models.Model):
    """
    Stores uploaded loan-related documents (optional).
    Can be integrated with RAG pipeline later for context.
    """
    borrower = models.ForeignKey(Borrower, on_delete=models.CASCADE, related_name="documents")
    document_name = models.CharField(max_length=100)
    file = models.FileField(upload_to="borrower_docs/")
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.borrower.name} - {self.document_name}"