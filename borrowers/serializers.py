from rest_framework import serializers
from .models import Borrower, BorrowerConversation, BorrowerDocument

class BorrowerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Borrower
        fields = "__all__"


class BorrowerConversationSerializer(serializers.ModelSerializer):
    borrower_name = serializers.ReadOnlyField(source='borrower.name')

    class Meta:
        model = BorrowerConversation
        fields = "__all__"


class BorrowerDocumentSerializer(serializers.ModelSerializer):
    borrower_name = serializers.ReadOnlyField(source='borrower.name')

    class Meta:
        model = BorrowerDocument
        fields = "__all__"