from datetime import date, datetime, timedelta

from django.contrib.auth import authenticate, login, logout
from django.db.models import Q
from django.middleware.csrf import get_token
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import ActivityLog, Category, Event, Notification, Reminder, Task
from .serializers import (
    ActivityLogSerializer,
    CategorySerializer,
    EventSerializer,
    NotificationSerializer,
    RegisterSerializer,
    ReminderSerializer,
    SettingsSerializer,
    TaskSerializer,
    UserSerializer,
)
from .services import delete_item, log_action, materialize_user_series, user_zone


@method_decorator(ensure_csrf_cookie, name="dispatch")
class CsrfView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({"csrfToken": get_token(request)})


class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        login(request, user)
        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)


class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        user = authenticate(request, email=request.data.get("email"), password=request.data.get("password"))
        if not user:
            return Response({"detail": "Invalid email or password."}, status=status.HTTP_400_BAD_REQUEST)
        login(request, user)
        log_action(user, "user_logged_in", "Logged in to ScheduleFlow.", user)
        return Response(UserSerializer(user).data)


class LogoutView(APIView):
    def post(self, request):
        log_action(request.user, "user_logged_out", "Logged out of ScheduleFlow.", request.user)
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(APIView):
    def get(self, request):
        return Response(UserSerializer(request.user).data)


class OwnedModelViewSet(viewsets.ModelViewSet):
    def perform_create(self, serializer):
        instance = serializer.save(user=self.request.user)
        log_action(self.request.user, f"{instance.__class__.__name__.lower()}_created", f"Created {instance}.", instance)

    def perform_update(self, serializer):
        instance = serializer.save()
        log_action(self.request.user, f"{instance.__class__.__name__.lower()}_updated", f"Updated {instance}.", instance)

    def perform_destroy(self, instance):
        log_action(self.request.user, f"{instance.__class__.__name__.lower()}_deleted", f"Deleted {instance}.", instance)
        instance.delete()


class CategoryViewSet(OwnedModelViewSet):
    serializer_class = CategorySerializer

    def get_queryset(self):
        return Category.objects.filter(user=self.request.user)


class EventViewSet(viewsets.ModelViewSet):
    serializer_class = EventSerializer

    def get_queryset(self):
        return Event.objects.filter(user=self.request.user, is_cancelled=False).select_related("series", "category")

    def perform_destroy(self, instance):
        delete_item(instance, self.request.query_params.get("scope", "occurrence"))


class TaskViewSet(viewsets.ModelViewSet):
    serializer_class = TaskSerializer

    def get_queryset(self):
        queryset = Task.objects.filter(user=self.request.user, is_cancelled=False).select_related("series", "category")
        for field in ["status", "priority", "category"]:
            value = self.request.query_params.get(field)
            if value:
                queryset = queryset.filter(**{field: value})
        return queryset

    def perform_destroy(self, instance):
        delete_item(instance, self.request.query_params.get("scope", "occurrence"))

    @action(detail=True, methods=["patch"])
    def status(self, request, pk=None):
        task = self.get_object()
        serializer = self.get_serializer(task, data={"status": request.data.get("status")}, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class ReminderViewSet(viewsets.ModelViewSet):
    serializer_class = ReminderSerializer

    def get_queryset(self):
        return Reminder.objects.filter(user=self.request.user).select_related("event", "task")

    @action(detail=True, methods=["patch"])
    def snooze(self, request, pk=None):
        reminder = self.get_object()
        minutes = int(request.data.get("minutes", 10))
        if minutes < 1:
            return Response({"detail": "Snooze must be at least one minute."}, status=status.HTTP_400_BAD_REQUEST)
        reminder.status = Reminder.Status.SNOOZED
        reminder.snoozed_until = timezone.now() + timedelta(minutes=minutes)
        reminder.save(update_fields=["status", "snoozed_until", "updated_at"])
        log_action(request.user, "reminder_snoozed", "Snoozed a reminder.", reminder)
        return Response(self.get_serializer(reminder).data)

    @action(detail=True, methods=["patch"])
    def dismiss(self, request, pk=None):
        reminder = self.get_object()
        reminder.status = Reminder.Status.DISMISSED
        reminder.save(update_fields=["status", "updated_at"])
        log_action(request.user, "reminder_dismissed", "Dismissed a reminder.", reminder)
        return Response(self.get_serializer(reminder).data)


class NotificationViewSet(
    mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.UpdateModelMixin, viewsets.GenericViewSet
):
    serializer_class = NotificationSerializer

    def get_queryset(self):
        queryset = Notification.objects.filter(user=self.request.user)
        if self.request.query_params.get("unread") == "true":
            queryset = queryset.filter(is_read=False)
        return queryset

    @action(detail=True, methods=["patch"])
    def read(self, request, pk=None):
        notification = self.get_object()
        notification.is_read = True
        notification.save(update_fields=["is_read", "updated_at"])
        return Response(self.get_serializer(notification).data)


class ActivityLogViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    serializer_class = ActivityLogSerializer

    def get_queryset(self):
        return ActivityLog.objects.filter(user=self.request.user)


class SettingsView(APIView):
    def get(self, request):
        return Response(SettingsSerializer(request.user.profile_settings).data)

    def put(self, request):
        serializer = SettingsSerializer(request.user.profile_settings, data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def patch(self, request):
        serializer = SettingsSerializer(request.user.profile_settings, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class CalendarView(APIView):
    def get(self, request):
        try:
            range_start = date.fromisoformat(request.query_params["start"][:10])
            range_end = date.fromisoformat(request.query_params["end"][:10])
        except (KeyError, ValueError):
            return Response({"detail": "Provide valid start and end dates."}, status=status.HTTP_400_BAD_REQUEST)
        if range_end < range_start or range_end - range_start > timedelta(days=366):
            return Response({"detail": "Calendar range must be between zero and 366 days."}, status=status.HTTP_400_BAD_REQUEST)
        materialize_user_series(request.user, range_start, range_end)
        zone = user_zone(request.user)
        start_at = datetime.combine(range_start, datetime.min.time(), zone)
        end_at = datetime.combine(range_end + timedelta(days=1), datetime.min.time(), zone)
        events = Event.objects.filter(
            user=request.user, is_cancelled=False, start_datetime__lt=end_at, end_datetime__gte=start_at
        ).select_related("series", "category")
        tasks = Task.objects.filter(
            user=request.user, is_cancelled=False, due_date__gte=range_start, due_date__lte=range_end
        ).select_related("series", "category")
        context = {"request": request}
        return Response(
            {
                "events": EventSerializer(events, many=True, context=context).data,
                "tasks": TaskSerializer(tasks, many=True, context=context).data,
            }
        )


class DashboardView(APIView):
    def get(self, request):
        now = timezone.now()
        zone = user_zone(request.user)
        local_today = now.astimezone(zone).date()
        day_start = datetime.combine(local_today, datetime.min.time(), zone)
        day_end = day_start + timedelta(days=1)
        events = Event.objects.filter(user=request.user, is_cancelled=False)
        tasks = Task.objects.filter(user=request.user, is_cancelled=False)
        context = {"request": request}
        return Response(
            {
                "today_events": EventSerializer(
                    events.filter(start_datetime__gte=day_start, start_datetime__lt=day_end)[:5],
                    many=True,
                    context=context,
                ).data,
                "today_tasks": TaskSerializer(tasks.filter(due_date=local_today)[:5], many=True, context=context).data,
                "upcoming_events": EventSerializer(
                    events.filter(start_datetime__gte=now)[:5], many=True, context=context
                ).data,
                "upcoming_tasks": TaskSerializer(
                    tasks.filter(due_date__gte=local_today)
                    .exclude(status__in=[Task.Status.COMPLETED, Task.Status.CANCELLED])[:5],
                    many=True,
                    context=context,
                ).data,
                "counts": {
                    "pending_tasks": tasks.filter(status=Task.Status.PENDING).count(),
                    "completed_tasks": tasks.filter(status=Task.Status.COMPLETED).count(),
                    "overdue_tasks": tasks.filter(status=Task.Status.OVERDUE).count(),
                    "pending_reminders": Reminder.objects.filter(
                        user=request.user, status__in=[Reminder.Status.PENDING, Reminder.Status.SNOOZED]
                    ).count(),
                },
                "recent_logs": ActivityLogSerializer(ActivityLog.objects.filter(user=request.user)[:8], many=True).data,
            }
        )
