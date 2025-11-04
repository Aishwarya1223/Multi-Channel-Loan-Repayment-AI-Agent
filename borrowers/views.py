from rest_framework import status, generics
from rest_framework.decorators import api_view
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from .models import Borrower, BorrowerConversation, BorrowerDocument
from .serializers import (
    BorrowerSerializer,
    BorrowerConversationSerializer,
    BorrowerDocumentSerializer
)
from django.utils import timezone


# List or Create Borrowers
class BorrowerListCreateView(generics.ListCreateAPIView):
    queryset = Borrower.objects.all().order_by('-id')
    serializer_class = BorrowerSerializer


# Retrieve, Update, Delete a Borrower
class BorrowerDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Borrower.objects.all()
    serializer_class = BorrowerSerializer


# Borrower Conversations (GET or POST)
@api_view(['GET', 'POST'])
def borrower_conversations(request, borrower_id):
    """
    GET: Get all conversations for a borrower.
    POST: Add a new borrower/AI message.
    """
    borrower = get_object_or_404(Borrower, id=borrower_id)

    if request.method == 'GET':
        conversations = BorrowerConversation.objects.filter(borrower=borrower).order_by('-timestamp')
        serializer = BorrowerConversationSerializer(conversations, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    elif request.method == 'POST':
        data = request.data
        data['borrower'] = borrower.id
        serializer = BorrowerConversationSerializer(data=data)
        if serializer.is_valid():
            serializer.save()
            # Update borrower's last_interaction time
            borrower.last_interaction = timezone.now()
            borrower.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# Borrower Documents Upload & Fetch
class BorrowerDocumentListCreateView(generics.ListCreateAPIView):
    serializer_class = BorrowerDocumentSerializer

    def get_queryset(self):
        borrower_id = self.kwargs['borrower_id']
        return BorrowerDocument.objects.filter(borrower_id=borrower_id)

    def perform_create(self, serializer):
        borrower_id = self.kwargs['borrower_id']
        borrower = get_object_or_404(Borrower, id=borrower_id)
        serializer.save(borrower=borrower)