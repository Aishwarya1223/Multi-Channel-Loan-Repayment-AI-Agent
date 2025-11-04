from django.db import models
from django.utils import timezone


class DailyConversationStat(models.Model):
    """
    Stores number of borrower-AI interactions per day and per channel.
    Helps visualize usage trends in dashboard charts.
    """
    date = models.DateField(default=timezone.now, db_index=True)
    channel = models.CharField(
        max_length=20,
        choices=[
            ("whatsapp", "WhatsApp"),
            ("voice", "Voice"),
            ("dashboard", "Dashboard"),
        ],
        default="whatsapp",
    )
    total_conversations = models.PositiveIntegerField(default=0)

    class Meta:
        unique_together = ("date", "channel")
        ordering = ["-date"]

    def __str__(self):
        return f"{self.date} | {self.channel} | {self.total_conversations}"


class BorrowerSummary(models.Model):
    """
    Keeps aggregated borrower repayment and overdue statistics for dashboard display.
    Useful for daily/weekly reporting.
    """
    date = models.DateField(default=timezone.now, db_index=True)
    total_borrowers = models.PositiveIntegerField(default=0)
    active_borrowers = models.PositiveIntegerField(default=0)
    overdue_borrowers = models.PositiveIntegerField(default=0)
    recovery_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0.00)

    class Meta:
        ordering = ["-date"]

    def __str__(self):
        return f"{self.date} | Active: {self.active_borrowers}, Overdue: {self.overdue_borrowers}"

    def save(self, *args, **kwargs):
        """Auto-calculate recovery rate if possible."""
        if self.total_borrowers > 0:
            self.recovery_rate = round(
                ((self.total_borrowers - self.overdue_borrowers) / self.total_borrowers) * 100, 2
            )
        super().save(*args, **kwargs)


class AIResponseMetric(models.Model):
    """
    Stores AI performance metrics like average response time and accuracy of understanding.
    Helps analyze how effective the AI system is in handling borrower interactions.
    """
    date = models.DateField(default=timezone.now, db_index=True)
    avg_response_time = models.FloatField(default=0.0, help_text="Average response time in seconds")
    success_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0.00, help_text="Percentage of successful replies")
    total_queries = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["-date"]

    def __str__(self):
        return f"{self.date} | Success: {self.success_rate}% | Avg time: {self.avg_response_time}s"