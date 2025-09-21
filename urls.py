from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path, include
from core.views import HomeView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('api.urls')),
    path('geo/', include('cocogum_geo.urls')),
]

if settings.DEBUG:
	urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
"""DEPRECADO: Este archivo `urls.py` raíz ya no es usado.

El archivo activo de ruteo es `central/urls.py`.
Se deja un shim de cortesía que redirige a central para evitar confusión si
alguien intenta importarlo accidentalmente.
"""
from central.urls import *  # noqa:F401,F403
