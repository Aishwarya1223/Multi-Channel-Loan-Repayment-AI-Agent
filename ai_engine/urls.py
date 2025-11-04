from django.urls import path
from ai_engine import views as ai_views

urlpatterns = [
    path("api/ai/generate-reply/", ai_views.generate_ai_reply, name="generate_ai_reply"),
    path("api/ai/rebuild-embeddings/", ai_views.rebuild_embeddings, name="rebuild_embeddings"),
    path("api/ai/health/", ai_views.health_check, name="health_check"),
]