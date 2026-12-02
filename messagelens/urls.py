from django.contrib import admin
from django.urls import path

from . import views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", views.dashboard_view, name="dashboard"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("member/", views.member_view, name="member_home"),
    path("other/", views.other_view, name="other_home"),
    path("manager/", views.manager_view, name="manager_home"),
    path("auditor/", views.auditor_view, name="auditor_home"),
    path("audit/", views.audit_logs_view, name="audit_logs"),
]
