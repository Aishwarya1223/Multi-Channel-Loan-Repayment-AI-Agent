from django.contrib import admin
from .models import Borrower, BorrowerConversation, BorrowerDocument

@admin.register(Borrower)
class BorrowerAdmin(admin.ModelAdmin):
    list_display = ("name", "loan_id", "loan_amount", "due_date", "status", "last_interaction")
    search_fields = ("name", "loan_id", "phone_number")
    list_filter = ("status",)

@admin.register(BorrowerConversation)
class BorrowerConversationAdmin(admin.ModelAdmin):
    list_display = ("borrower", "message_from", "channel", "timestamp")
    search_fields = ("borrower__name", "message_text")

@admin.register(BorrowerDocument)
class BorrowerDocumentAdmin(admin.ModelAdmin):
    list_display = ("borrower", "document_name", "uploaded_at")
