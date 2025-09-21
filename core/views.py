from django.utils import timezone
from django.views.generic import TemplateView
from django.conf import settings

class HomeView(TemplateView):
    template_name = "home.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx.update({
            "project_name": getattr(settings, "PROJECT_NAME", "COCOGUM Central"),
            "generated_at": timezone.now(),
            "repo_url": getattr(settings, "REPO_URL", None),
            "objectives": [
                "Asignar y custodiar identificadores globales únicos",
                "Servir catálogo geográfico normalizado y versionado",
                "Orquestar flujos de verificación y gobernanza",
                "Facilitar expansión multi-país con coherencia de datos",
            ],
            "future_portals": [
                {"name": "Portal Colombia", "status": "Plan", "url": "#"},
                {"name": "Portal Brasil", "status": "Exploración", "url": "#"},
                {"name": "Portal México", "status": "Exploración", "url": "#"},
            ],
        })
        return ctx
