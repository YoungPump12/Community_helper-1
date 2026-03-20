from django.urls import path
from .views import create_task, get_notifications, list_open_tasks, rate_user, user_reputation
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import TaskViewSet
from .views import admin_dashboard
from .views import analytics_dashboard

urlpatterns = [
    path("create/", create_task),
    path("open/", list_open_tasks),
    path("admin-dashboard/", admin_dashboard),
    path("notifications/", get_notifications),
    path("tasks/<int:task_id>/rate/", rate_user),
    path("users/<str:username>/reputation/", user_reputation),
    path("analytics/", analytics_dashboard),
]

router = DefaultRouter()
router.register(r"", TaskViewSet, basename="tasks")

urlpatterns = [
    path("", include(router.urls)),
]