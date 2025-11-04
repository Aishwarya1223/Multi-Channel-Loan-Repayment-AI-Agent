from django.urls import path
from . import views

urlpatterns = [
    path("api/borrowers/", views.BorrowerListCreateView.as_view(), name="borrower-list"),
    path("api/borrowers/<int:pk>/", views.BorrowerDetailView.as_view(), name="borrower-detail"),
    path("api/borrowers/<int:borrower_id>/conversations/", views.borrower_conversations, name="borrower-conversations"),
    path("api/borrowers/<int:borrower_id>/documents/", views.BorrowerDocumentListCreateView.as_view(), name="borrower-documents"),
]