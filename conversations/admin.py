from django.contrib import admin
from .models import Conversation

@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    list_display = ("borrower", "sender", "channel", "timestamp", "is_reply_generated")
    list_filter = ("channel", "sender")
    search_fields = ("borrower__name", "message")
