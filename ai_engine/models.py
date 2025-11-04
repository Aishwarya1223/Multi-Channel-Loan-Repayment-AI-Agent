from django.db import models

# Create your models here.
from django.db import models
from borrowers.models import Borrower

class AIModelLog(models.Model):
    borrower = models.ForeignKey(Borrower, on_delete=models.CASCADE, null=True, blank=True)
    user_query = models.TextField()
    ai_response = models.TextField()
    model_used = models.CharField(max_length=100, default="gpt-4o-mini")
    tokens_used = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Log ({self.model_used}) - {self.created_at.strftime('%Y-%m-%d %H:%M:%S')}"


class EmbeddingMetadata(models.Model):
    borrower = models.ForeignKey(Borrower, on_delete=models.CASCADE)
    vector_id = models.CharField(max_length=255, unique=True)
    chunk_text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Embedding for {self.borrower.name}"


class ResponseFeedback(models.Model):
    log = models.ForeignKey(AIModelLog, on_delete=models.CASCADE, related_name='feedback')
    rating = models.IntegerField(choices=[(1, 'Poor'), (2, 'Fair'), (3, 'Good'), (4, 'Very Good'), (5, 'Excellent')], default=3)
    comment = models.TextField(blank=True, null=True)
    reviewed_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Feedback ({self.rating}) for {self.log.id}"
