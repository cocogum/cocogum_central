from django.contrib import admin
from django.urls import path, include
from core.views import HomeView, ObjectiveDetailView, NormasNaturalesView, PlatformFeatureDetailView, NewsCommunicationDetailView, SupportSystemDetailView, UnderConstructionView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('accounts/', include('django.contrib.auth.urls')),  # URLs de autenticación Django
    path('api/', include('api.urls')),
    path('vavir/', include('vavir.urls')),
    path('cdocogum/', include('cdocogum.urls')),  # Panel de control Admin000
    path('objetivo/<str:slug>/', ObjectiveDetailView.as_view(), name='objective_detail'),
    path('caracteristica/<str:slug>/', PlatformFeatureDetailView.as_view(), name='platform_feature_detail'),
    path('comunicacion/<str:slug>/', NewsCommunicationDetailView.as_view(), name='news_communication_detail'),
    path('respaldo/<str:slug>/', SupportSystemDetailView.as_view(), name='support_system_detail'),
    path('normas-naturales/', NormasNaturalesView.as_view(), name='normas_naturales'),
    path('en-construccion/', UnderConstructionView.as_view(), name='under_construction'),
    path('', HomeView.as_view(), name='home'),  # <-- Usa .as_view()
]