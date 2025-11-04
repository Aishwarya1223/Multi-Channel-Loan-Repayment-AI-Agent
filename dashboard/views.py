# dashboard/views.py
from django.shortcuts import render
from django.db.models import Count
from django.utils import timezone
from datetime import timedelta
from rest_framework.decorators import api_view
from rest_framework.response import Response

from borrowers.models import Borrower
from conversations.models import Conversation

def home(request):
    # quick KPIs
    total_borrowers = Borrower.objects.count()
    overdue_count = Borrower.objects.filter(status="Overdue").count()
    active_conversations = Conversation.objects.filter(timestamp__gte=timezone.now()-timedelta(days=1)).count()

    # recent items
    recent_convos = Conversation.objects.select_related('borrower').order_by('-timestamp')[:10]

    context = {
        'total_borrowers': total_borrowers,
        'overdue_count': overdue_count,
        'active_conversations': active_conversations,
        'recent_convos': recent_convos,
    }
    return render(request, "dashboard/home2.html", context)

@api_view(['GET'])
def api_conversation_volume(request):
    days = int(request.GET.get('days', 7))
    labels = []
    values = []
    today = timezone.now().date()
    for i in range(days-1, -1, -1):
        day = today - timedelta(days=i)
        count = Conversation.objects.filter(
            timestamp__date=day
        ).count()
        labels.append(day.strftime("%Y-%m-%d"))
        values.append(count)
    return Response({"labels": labels, "values": values})

@api_view(['GET'])
def api_overdue_summary(request):
    by_status = Borrower.objects.values('status').annotate(count=Count('id'))
    data = {x['status']: x['count'] for x in by_status}
    return Response(data)