# dashboard/admin.py
from django.contrib import admin
from .models import DailyConversationStat, BorrowerSummary, AIResponseMetric


@admin.register(DailyConversationStat)
class DailyConversationStatAdmin(admin.ModelAdmin):
    list_display = ("date", "channel", "total_conversations")
    list_filter = ("channel", "date")
    search_fields = ("channel",)
    date_hierarchy = "date"
    ordering = ("-date", "channel")


@admin.register(BorrowerSummary)
class BorrowerSummaryAdmin(admin.ModelAdmin):
    list_display = ("date", "total_borrowers", "active_borrowers", "overdue_borrowers", "recovery_rate")
    list_filter = ("date",)
    readonly_fields = ("recovery_rate",)
    date_hierarchy = "date"
    ordering = ("-date",)


@admin.register(AIResponseMetric)
class AIResponseMetricAdmin(admin.ModelAdmin):
    list_display = ("date", "total_queries", "avg_response_time", "success_rate")
    list_filter = ("date",)
    readonly_fields = ("avg_response_time", "success_rate", "total_queries")
    date_hierarchy = "date"
    ordering = ("-date",)