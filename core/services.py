import threading
from django.db import transaction
from .models import GlobalIdSequence

_lock = threading.Lock()

PREFIX_DEFAULT = "CMB"  # Placeholder de prefijo (COCOGUM Base); se ajustará tras ADR COCOGUM ID


def generar_codigo_global(prefijo: str = PREFIX_DEFAULT) -> str:
    """Genera un COCOGUM ID temporal/definitivo simple: <PREFIJO>-<entero>
    (Versión inicial; se reemplazará por estructura formal después del ADR 0003)
    """
    clave_seq = f"SEQ:{prefijo}"
    with _lock:
        with transaction.atomic():
            seq, _ = GlobalIdSequence.objects.select_for_update().get_or_create(clave=clave_seq)
            seq.ultimo_valor += 1
            seq.save(update_fields=['ultimo_valor'])
            return f"{prefijo}-{seq.ultimo_valor:08d}"
