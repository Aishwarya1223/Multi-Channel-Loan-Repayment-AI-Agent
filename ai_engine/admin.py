from django.contrib import admin
from .models import AIModelLog, EmbeddingMetadata, ResponseFeedback

admin.site.register(AIModelLog)
admin.site.register(EmbeddingMetadata)
admin.site.register(ResponseFeedback)
