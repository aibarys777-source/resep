from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from messagelens.models import AuditLog, MessageItem, UserRoleProfile

DEMO_PASSWORD = "MessageLens-Demo-2026"

DEMO_USERS = [
    ("member", UserRoleProfile.Role.MEMBER, False),
    ("other", UserRoleProfile.Role.OTHER, False),
    ("manager", UserRoleProfile.Role.MANAGER, True),
    ("auditor", UserRoleProfile.Role.AUDITOR, False),
]


class Command(BaseCommand):
    help = "Создаёт демо-пользователей с ролями и стартовые данные для MessageLens"

    def handle(self, *args, **options):
        User = get_user_model()
        created_users = {}

        for username, role, is_staff in DEMO_USERS:
            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    "email": f"{username}@messagelens.local",
                    "is_staff": is_staff,
                },
            )
            user.set_password(DEMO_PASSWORD)
            user.is_staff = is_staff
            user.save()

            UserRoleProfile.objects.update_or_create(
                user=user,
                defaults={"role": role},
            )
            created_users[username] = user
            status = "создан" if created else "обновлён"
            self.stdout.write(f"Пользователь {username} ({role}): {status}")

        if not MessageItem.objects.exists():
            MessageItem.objects.create(
                author=created_users["member"],
                title="Статус задачи по кейсу 41",
                body="Базовая структура проекта подготовлена, проверяем доступ по ролям.",
                is_confidential=False,
            )
            MessageItem.objects.create(
                author=created_users["manager"],
                title="Внутренняя заметка руководителя",
                body="Конфиденциальное сообщение доступно только авторизованным ролям с правами просмотра.",
                is_confidential=True,
            )
            MessageItem.objects.create(
                author=created_users["other"],
                title="Внешний комментарий",
                body="Публичное сообщение для проверки ограниченного доступа роли other.",
                is_confidential=False,
            )

        if not AuditLog.objects.exists():
            AuditLog.objects.create(
                actor=created_users["manager"],
                role_snapshot="manager",
                action="seed_demo",
                details="Инициализированы демо-аккаунты и тестовые сообщения.",
            )

        self.stdout.write(self.style.SUCCESS("Демо-данные MessageLens готовы."))
