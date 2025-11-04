from django.urls import path
from . import views

urlpatterns = [
    # WhatsApp Webhooks
    path("webhooks/whatsapp/", views.whatsapp_webhook, name="whatsapp_webhook"),
    path("webhooks/voice/", views.voice_webhook, name="voice_webhook"),

    # Conversation Endpoints (for your dashboard / API)
    path("conversations/<int:borrower_id>/", views.get_conversations, name="get_conversations"),
    path("conversations/<int:borrower_id>/send/", views.send_message, name="send_message"),
]