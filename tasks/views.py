from django.contrib.auth import get_user_model
from .models import Task, ActivityLog
from rest_framework.permissions import IsAdminUser
from django.db import transaction, models
from rest_framework.response import Response
from rest_framework.decorators import api_view, permission_classes
from rest_framework import status
from .serializers import TaskSerializer
from rest_framework import generics
from rest_framework.viewsets import ModelViewSet
from .models import Task
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter
from rest_framework.decorators import action
from django.contrib.auth.models import User
from .permissions import IsOwnerOrShared
from django.db import models
from .permissions import IsAdminOrModerator
from rest_framework import filters
from django.db.models import Q
from .models import Task, ActivityLog, Rating
from .models import Notification
from .pagination import TaskPagination
from rest_framework.throttling import UserRateThrottle
from django.db.models import Count, Avg
from django.utils import timezone
from datetime import timedelta
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from .tasks import send_task_notification

from rest_framework.permissions import AllowAny

class LoginThrottle(UserRateThrottle):
    rate = "5/minute"

@api_view(['POST'])
def accept_task(request, task_id):

    with transaction.atomic():

        task = Task.objects.select_for_update().get(id=task_id)

        if task.status != "open":
            return Response({"error": "Task already taken"})

        if Task.objects.filter(
            accepted_by=request.user,
            status="accepted"
        ).exists():
         return Response({"error": "User is busy"})
        task.status = "accepted"
        task.accepted_by = request.user
        task.save()

        ActivityLog.objects.create(
        user=request.user,
        task=task,
        action="accepted"
    )
    Notification.objects.create(
    user=task.creator,
    message=f"{request.user.username} accepted your task: {task.title}"
    )

    channel_layer = get_channel_layer()

    async_to_sync(channel_layer.group_send)(
    "notifications",
    {
        "type": "send_notification",
        "message": f"{request.user.username} accepted a task!"
    }
    )

    send_task_notification.delay(
    request.user.username,
    task.title
    )
    send_task_notification(request.user.username, task.title)

    return Response({"success": True})

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def create_task(request):

    serializer = TaskSerializer(data=request.data)

    if serializer.is_valid():
        serializer.save(creator=request.user)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def list_open_tasks(request):

    tasks = Task.objects.filter(status="open").order_by("-created_at")
    serializer = TaskSerializer(tasks, many=True)
    return Response(serializer.data)



class TaskCreateView(generics.CreateAPIView):
    queryset = Task.objects.all()
    serializer_class = TaskSerializer
    permission_classes = [IsOwnerOrShared]

    def perform_create(self, serializer):
        serializer.save(creator=self.request.user)


class TaskViewSet(ModelViewSet):

    queryset = Task.objects.all()
    serializer_class = TaskSerializer
    permission_classes = [AllowAny]#[IsOwnerOrShared]

    pagination_class = TaskPagination

    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter
    ]

    filterset_fields = ["status"]
    search_fields = ["title", "description"]
    ordering_fields = ["created_at"]

    def get_queryset(self):

        user = self.request.user

        return Task.objects.filter(
            Q(creator=user) | Q(accepted_by=user)
        ).distinct()

    def perform_create(self, serializer):
        serializer.save() #(creator=self.request.user)


    @action(detail=True, methods=["post"])
    def complete(self, request, pk=None):
        task = self.get_object()
        task.completed = True
        task.save()

        ActivityLog.objects.create(
          user=request.user,
          task=task,
          action="completed"
    )
        Notification.objects.create(
        user=task.creator,
        message=f"{request.user.username} completed your task: {task.title}"
    )

        return Response({
            "message": "Task marked as complete"
        })


    @action(detail=False, methods=["get"], permission_classes=[IsAdminOrModerator])
    def all_tasks(self, request):

        tasks = Task.objects.all()
        serializer = TaskSerializer(tasks, many=True)

        return Response(serializer.data)


    @action(detail=True, methods=["post"])
    def share(self, request, pk=None):

        task = self.get_object()
        username = request.data.get("username")

        try:
            user = User.objects.get(username=username)

            task.shared_with.add(user)

            return Response({
                "message": f"Task shared with {username}"
            })

        except User.DoesNotExist:
            return Response({
                "error": "User not found"
            }, status=404)
        

@api_view(["GET"])
@permission_classes([IsAdminUser])
def admin_dashboard(request):

    User = get_user_model()

    total_users = User.objects.count()
    total_tasks = Task.objects.count()
    open_tasks = Task.objects.filter(status="open").count()
    accepted_tasks = Task.objects.filter(status="accepted").count()
    completed_tasks = Task.objects.filter(completed=True).count()

    recent_logs = ActivityLog.objects.order_by("-timestamp")[:10]

    logs_data = []

    for log in recent_logs:
        logs_data.append({
            "user": log.user.username,
            "action": log.action,
            "task": log.task.title,
            "time": log.timestamp
        })

    return Response({
        "total_users": total_users,
        "total_tasks": total_tasks,
        "open_tasks": open_tasks,
        "accepted_tasks": accepted_tasks,
        "completed_tasks": completed_tasks,
        "recent_activity": logs_data
    })        


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def get_notifications(request):

    notifications = Notification.objects.filter(
        user=request.user
    ).order_by("-created_at")

    data = []

    for n in notifications:
        data.append({
            "message": n.message,
            "is_read": n.is_read,
            "time": n.created_at
        })

    return Response(data)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def rate_user(request, task_id):

    try:
        task = Task.objects.get(id=task_id)

        if task.creator != request.user:
            return Response(
                {"error": "Only task creator can rate"},
                status=403
            )

        stars = request.data.get("stars")
        comment = request.data.get("comment", "")

        rating = Rating.objects.create(
            task=task,
            reviewer=request.user,
            rated_user=task.accepted_by,
            stars=stars,
            comment=comment
        )

        return Response({
            "message": "Rating submitted",
            "stars": rating.stars
        })

    except Task.DoesNotExist:
        return Response({"error": "Task not found"}, status=404)
    


@api_view(["GET"])
def user_reputation(request, username):

    from django.contrib.auth.models import User

    try:
        user = User.objects.get(username=username)

        ratings = user.received_ratings.all()

        total = ratings.count()

        if total == 0:
            average = 0
        else:
            average = sum(r.stars for r in ratings) / total

        return Response({
            "user": username,
            "average_rating": average,
            "total_reviews": total
        })

    except User.DoesNotExist:
        return Response({"error": "User not found"}, status=404)    
    



@api_view(["GET"])
@permission_classes([IsAuthenticated])
def analytics_dashboard(request):

    today = timezone.now().date()
    last_7_days = today - timedelta(days=7)

    total_tasks = Task.objects.count()
    open_tasks = Task.objects.filter(status="open").count()
    accepted_tasks = Task.objects.filter(status="accepted").count()
    completed_tasks = Task.objects.filter(status="completed").count()

    tasks_today = Task.objects.filter(created_at__date=today).count()

    tasks_per_day = (
        Task.objects.filter(created_at__date__gte=last_7_days)
        .values("created_at__date")
        .annotate(count=Count("id"))
        .order_by("created_at__date")
    )

    tasks_by_category = (
        Task.objects.values("category")
        .annotate(count=Count("id"))
    )

    avg_rating = Rating.objects.aggregate(
        average=Avg("stars")
    )

    return Response({
        "total_tasks": total_tasks,
        "open_tasks": open_tasks,
        "accepted_tasks": accepted_tasks,
        "completed_tasks": completed_tasks,
        "tasks_today": tasks_today,
        "tasks_per_day": tasks_per_day,
        "tasks_by_category": tasks_by_category,
        "average_rating": avg_rating["average"]
    })    