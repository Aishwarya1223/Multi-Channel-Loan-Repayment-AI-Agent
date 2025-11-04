from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from django.views.decorators.csrf import csrf_exempt
from borrowers.models import Borrower
from ai_engine.llm_agent import generate_reply
from ai_engine.rag_pipeline import create_vectorstore, retrieve_context
from ai_engine.models import AIModelLog
import traceback


@api_view(['POST'])
@csrf_exempt
def generate_ai_reply(request):
    """
    API endpoint: Generate an AI reply for a given borrower query.
    Request JSON:
    {
        "borrower_id": 1,
        "query": "I can’t pay this week, please give me more time."
    }
    """
    try:
        borrower_id = request.data.get("borrower_id")
        query = request.data.get("query")

        if not borrower_id or not query:
            return Response(
                {"error": "borrower_id and query are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        borrower = Borrower.objects.get(id=borrower_id)
        borrower_context = retrieve_context(query)

        ai_response = generate_reply(query, borrower_context)

        AIModelLog.objects.create(
            borrower=borrower,
            user_query=query,
            ai_response=ai_response,
            model_used="gpt-4o-mini"
        )

        return Response({
            "borrower": borrower.name,
            "query": query,
            "response": ai_response
        }, status=status.HTTP_200_OK)

    except Borrower.DoesNotExist:
        return Response({"error": "Borrower not found."}, status=status.HTTP_404_NOT_FOUND)

    except Exception as e:
        traceback.print_exc()
        return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@csrf_exempt
def rebuild_embeddings(request):
    """
    API endpoint: Recreate borrower embeddings (RAG database).
    Use this when borrower data updates or new ones are added.
    """
    try:
        create_vectorstore()
        return Response({"message": "Borrower embeddings rebuilt successfully!"}, status=status.HTTP_200_OK)
    except Exception as e:
        traceback.print_exc()
        return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
def health_check(request):
    """
    Simple health check for the AI Engine.
    """
    return Response({"status": "AI Engine active"}, status=status.HTTP_200_OK)