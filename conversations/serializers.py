from rest_framework import serializers
from .models import Conversation

class ConversationSerializer(serializers.ModelSerializer):
    borrower_name = serializers.ReadOnlyField(source='borrower.name')

    class Meta:
        model = Conversation
        fields = "__all__"