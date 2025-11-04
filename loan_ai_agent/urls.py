from django.contrib import admin

from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('borrowers.urls')),
    path('', include('conversations.urls')),
    path('', include('ai_engine.urls')),
    path('dashboard/', include('dashboard.urls')),

]

