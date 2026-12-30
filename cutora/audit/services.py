import hashlib

from .models import AuditLog


def log_action(request, action, target_type="", target_id="", shop=None, metadata=None):
    ip = request.META.get("REMOTE_ADDR", "")
    ip_hash = hashlib.sha256(ip.encode()).hexdigest() if ip else ""

    actor_role = ""
    if hasattr(request.user, "platform_role"):
        actor_role = request.user.platform_role

    return AuditLog.objects.create(
        actor=request.user if request.user.is_authenticated else None,
        actor_role=actor_role,
        shop=shop,
        action=action,
        target_type=target_type,
        target_id=str(target_id) if target_id else "",
        ip_hash=ip_hash,
        metadata=metadata or {},
    )
