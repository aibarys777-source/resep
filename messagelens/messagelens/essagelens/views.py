from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render

from .models import AuditLog, MessageItem, UserRoleProfile


def _get_user_role(user):
    if not user.is_authenticated:
        return None
    profile, _ = UserRoleProfile.objects.get_or_create(
        user=user,
        defaults={"role": UserRoleProfile.Role.MEMBER},
    )
    return profile.role


def _log_action(user, action, details=""):
    AuditLog.objects.create(
        actor=user if user and user.is_authenticated else None,
        role_snapshot=_get_user_role(user) or "anonymous",
        action=action,
        details=details,
    )


def login_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            _log_action(user, "login", f"Вход пользователя {user.username}")
            return redirect("dashboard")
        messages.error(request, "Неверный логин или пароль.")

    return render(request, "login.html")


@login_required
def logout_view(request):
    _log_action(request, "logout", f"Выход пользователя {request.user.username}")
    logout(request)
    return redirect("login")


@login_required
def dashboard_view(request):
    role = _get_user_role(request.user)
    if role == "manager":
        return redirect("manager_home")
    if role == "auditor":
        return redirect("auditor_home")
    if role == "other":
        return redirect("other_home")
    return redirect("member_home")


@login_required
def member_view(request):
    role = _get_user_role(request.user)
    if role not in ("member", "manager", "auditor"):
        _log_action(request.user, "access_denied", "Попытка открыть /member/")
        return HttpResponseForbidden(render(request, "403.html"))

    if request.method == "POST":
        title = request.POST.get("title", "").strip()
        body = request.POST.get("body", "").strip()
        is_confidential = request.POST.get("is_confidential") == "on"
        if title and body:
            msg = MessageItem.objects.create(
                author=request.user,
                title=title,
                body=body,
                is_confidential=is_confidential,
            )
            _log_action(request.user, "create_message", f"Создано сообщение #{msg.id}: {title}")
            messages.success(request, "Сообщение добавлено.")
            return redirect("member_home")
        messages.error(request, "Заполните заголовок и текст сообщения.")

    items = MessageItem.objects.filter(is_confidential=False) | MessageItem.objects.filter(author=request.user)
    return render(
        request,
        "member.html",
        {
            "role": role,
            "items": items.distinct(),
        },
    )


@login_required
def other_view(request):
    role = _get_user_role(request.user)
    if role not in ("other", "manager", "auditor"):
        _log_action(request.user, "access_denied", "Попытка открыть /other/")
        return HttpResponseForbidden(render(request, "403.html"))

    public_items = MessageItem.objects.filter(is_confidential=False)
    return render(
        request,
        "other.html",
        {
            "role": role,
            "items": public_items,
        },
    )


@login_required
def manager_view(request):
    role = _get_user_role(request.user)
    if role not in ("manager",):
        _log_action(request.user, "access_denied", "Попытка открыть /manager/")
        return HttpResponseForbidden(render(request, "403.html"))

    if request.method == "POST":
        delete_id = request.POST.get("delete_id")
        if delete_id:
            msg = get_object_or_404(MessageItem, pk=delete_id)
            title = msg.title
            msg.delete()
            _log_action(request.user, "delete_message", f"Удалено сообщение #{delete_id}: {title}")
            messages.success(request, f"Сообщение «{title}» удалено.")
            return redirect("manager_home")

    all_items = MessageItem.objects.all()
    profiles = UserRoleProfile.objects.select_related("user").all()
    return render(
        request,
        "manager.html",
        {
            "role": role,
            "items": all_items,
            "profiles": profiles,
        },
    )


@login_required
def auditor_view(request):
    role = _get_user_role(request.user)
    if role not in ("auditor", "manager"):
        _log_action(request.user, "access_denied", "Попытка открыть /auditor/")
        return HttpResponseForbidden(render(request, "403.html"))

    logs = AuditLog.objects.select_related("actor").all()[:100]
    return render(
        request,
        "auditor.html",
        {
            "role": role,
            "logs": logs,
        },
    )


@login_required
def audit_logs_view(request):
    role = _get_user_role(request)
    if role not in ("auditor", "manager"):
        _log_action(request.user, "access_denied", "Попытка открыть /audit/")
        return HttpResponseForbidden(render(request, "403.html"))

    logs = AuditLog.objects.select_related("actor").all()[:200]
    return render(
        request,
        "audit.html",
        {
            "role": role,
            "logs": logs,
        },
    )
