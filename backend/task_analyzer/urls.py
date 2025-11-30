from django.contrib import admin
from django.urls import path, include
from django.views.generic import TemplateView
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    # serve frontend index.html at root
    path('', TemplateView.as_view(template_name='index.html'), name='home'),

    # admin and API
    path('admin/', admin.site.urls),
    path('', include('tasks.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.BASE_DIR.parent / 'frontend')
