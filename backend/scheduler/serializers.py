from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils import timezone
from rest_framework import serializers

from .models import ActivityLog, Category, Event, Notification, Reminder, Task, User, UserSettings
from .services import (
    calculate_trigger_at,
    configure_event,
    configure_task,
    log_action,
    reminder_lead,
    set_item_reminder,
    update_entire_series,
)


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "name", "email"]


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, style={"input_type": "password"})
    timezone = serializers.CharField(write_only=True, required=False, default="UTC")

    class Meta:
        model = User
        fields = ["id", "name", "email", "password", "timezone"]
        read_only_fields = ["id"]

    def validate_password(self, value):
        validate_password(value)
        return value

    def validate_timezone(self, value):
        try:
            ZoneInfo(value)
        except ZoneInfoNotFoundError as exc:
            raise serializers.ValidationError("Use a valid IANA timezone name.") from exc
        return value

    def create(self, validated_data):
        timezone_name = validated_data.pop("timezone", "UTC")
        user = User.objects.create_user(**validated_data)
        user.profile_settings.timezone = timezone_name
        user.profile_settings.save(update_fields=["timezone", "updated_at"])
        log_action(user, "user_registered", "Registered a ScheduleFlow account.", user)
        return user


class SettingsSerializer(serializers.ModelSerializer):
    name = serializers.CharField(source="user.name")
    email = serializers.EmailField(source="user.email")

    class Meta:
        model = UserSettings
        fields = [
            "name",
            "email",
            "timezone",
            "theme",
            "default_calendar_view",
            "browser_notifications",
        ]

    def validate_timezone(self, value):
        try:
            ZoneInfo(value)
        except ZoneInfoNotFoundError as exc:
            raise serializers.ValidationError("Use a valid IANA timezone name.") from exc
        return value

    def validate_email(self, value):
        queryset = User.objects.filter(email__iexact=value)
        if self.instance:
            queryset = queryset.exclude(pk=self.instance.user_id)
        if queryset.exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return value

    def update(self, instance, validated_data):
        user_data = validated_data.pop("user", {})
        for field, value in user_data.items():
            setattr(instance.user, field, value)
        if user_data:
            instance.user.save(update_fields=[*user_data.keys()])
        instance = super().update(instance, validated_data)
        log_action(instance.user, "settings_updated", "Updated account settings.", instance)
        return instance


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name", "color", "created_at", "updated_at"]
        read_only_fields = ["id", "created_at", "updated_at"]

    def validate_color(self, value):
        if len(value) != 7 or not value.startswith("#"):
            raise serializers.ValidationError("Use a six-digit hex color such as #38BDF8.")
        try:
            int(value[1:], 16)
        except ValueError as exc:
            raise serializers.ValidationError("Use a valid hex color.") from exc
        return value.upper()


class OwnedCategoryMixin:
    def validate_category(self, value):
        if value and value.user != self.context["request"].user:
            raise serializers.ValidationError("Choose one of your own categories.")
        return value


def _series_summary(instance):
    if not instance.series_id:
        return None
    series = instance.series
    return {
        "id": series.id,
        "frequency": series.frequency,
        "interval": series.interval,
        "starts_on": series.starts_on,
        "ends_on": series.ends_on,
    }


def _reminder_summary(instance):
    try:
        reminder = instance.reminder
    except Reminder.DoesNotExist:
        return None
    return {
        "id": reminder.id,
        "lead_minutes": reminder.lead_minutes,
        "trigger_at": reminder.trigger_at,
        "status": reminder.status,
        "snoozed_until": reminder.snoozed_until,
    }


class EventSerializer(OwnedCategoryMixin, serializers.ModelSerializer):
    recurrence = serializers.JSONField(write_only=True, required=False, allow_null=True)
    reminder_lead_minutes = serializers.IntegerField(
        write_only=True, required=False, allow_null=True, min_value=0
    )
    series = serializers.SerializerMethodField()
    reminder = serializers.SerializerMethodField()

    class Meta:
        model = Event
        fields = [
            "id",
            "title",
            "description",
            "start_datetime",
            "end_datetime",
            "location",
            "category",
            "color",
            "series",
            "occurrence_date",
            "is_override",
            "recurrence",
            "reminder",
            "reminder_lead_minutes",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "occurrence_date", "is_override", "created_at", "updated_at"]

    def get_series(self, instance):
        return _series_summary(instance)

    def get_reminder(self, instance):
        return _reminder_summary(instance)

    def validate(self, attrs):
        start = attrs.get("start_datetime", getattr(self.instance, "start_datetime", None))
        end = attrs.get("end_datetime", getattr(self.instance, "end_datetime", None))
        if start and end and end <= start:
            raise serializers.ValidationError({"end_datetime": "End time must be after the start time."})
        return attrs

    def create(self, validated_data):
        recurrence = validated_data.pop("recurrence", None)
        lead = validated_data.pop("reminder_lead_minutes", None)
        event = Event(user=self.context["request"].user, **validated_data)
        event.full_clean()
        event.save()
        try:
            configure_event(event, recurrence, lead)
        except ValueError as exc:
            raise serializers.ValidationError(str(exc)) from exc
        log_action(event.user, "event_created", f"Created event {event.title}.", event)
        return event

    def update(self, instance, validated_data):
        recurrence = validated_data.pop("recurrence", None)
        lead = validated_data.pop("reminder_lead_minutes", reminder_lead(instance))
        for field, value in validated_data.items():
            setattr(instance, field, value)
        if instance.series_id and self.context["request"].query_params.get("scope") != "series":
            instance.is_override = True
        instance.full_clean()
        instance.save()
        set_item_reminder(instance, lead)
        if instance.series_id and self.context["request"].query_params.get("scope") == "series":
            update_entire_series(instance, recurrence, lead)
        elif recurrence and not instance.series_id:
            configure_event(instance, recurrence, lead)
        log_action(instance.user, "event_updated", f"Updated event {instance.title}.", instance)
        return instance


class TaskSerializer(OwnedCategoryMixin, serializers.ModelSerializer):
    recurrence = serializers.JSONField(write_only=True, required=False, allow_null=True)
    reminder_lead_minutes = serializers.IntegerField(
        write_only=True, required=False, allow_null=True, min_value=0
    )
    series = serializers.SerializerMethodField()
    reminder = serializers.SerializerMethodField()

    class Meta:
        model = Task
        fields = [
            "id",
            "title",
            "description",
            "due_date",
            "due_time",
            "priority",
            "status",
            "category",
            "series",
            "occurrence_date",
            "is_override",
            "completed_at",
            "recurrence",
            "reminder",
            "reminder_lead_minutes",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "occurrence_date", "is_override", "completed_at", "created_at", "updated_at"]

    def get_series(self, instance):
        return _series_summary(instance)

    def get_reminder(self, instance):
        return _reminder_summary(instance)

    def validate(self, attrs):
        due_date = attrs.get("due_date", getattr(self.instance, "due_date", None))
        due_time = attrs.get("due_time", getattr(self.instance, "due_time", None))
        if due_time and not due_date:
            raise serializers.ValidationError({"due_time": "A due time requires a due date."})
        return attrs

    def create(self, validated_data):
        recurrence = validated_data.pop("recurrence", None)
        lead = validated_data.pop("reminder_lead_minutes", None)
        task = Task(user=self.context["request"].user, **validated_data)
        task.full_clean()
        task.save()
        try:
            configure_task(task, recurrence, lead)
        except ValueError as exc:
            raise serializers.ValidationError(str(exc)) from exc
        log_action(task.user, "task_created", f"Created task {task.title}.", task)
        return task

    def update(self, instance, validated_data):
        recurrence = validated_data.pop("recurrence", None)
        lead = validated_data.pop("reminder_lead_minutes", reminder_lead(instance))
        for field, value in validated_data.items():
            setattr(instance, field, value)
        if instance.status == Task.Status.COMPLETED and not instance.completed_at:
            instance.completed_at = timezone.now()
        elif instance.status != Task.Status.COMPLETED:
            instance.completed_at = None
        if instance.series_id and self.context["request"].query_params.get("scope") != "series":
            instance.is_override = True
        instance.full_clean()
        instance.save()
        set_item_reminder(instance, lead)
        if instance.series_id and self.context["request"].query_params.get("scope") == "series":
            update_entire_series(instance, recurrence, lead)
        elif recurrence and not instance.series_id:
            configure_task(instance, recurrence, lead)
        log_action(instance.user, "task_updated", f"Updated task {instance.title}.", instance)
        return instance


class ReminderSerializer(serializers.ModelSerializer):
    class Meta:
        model = Reminder
        fields = [
            "id",
            "event",
            "task",
            "lead_minutes",
            "trigger_at",
            "status",
            "snoozed_until",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "trigger_at", "status", "snoozed_until", "created_at", "updated_at"]

    def validate(self, attrs):
        event = attrs.get("event", getattr(self.instance, "event", None))
        task = attrs.get("task", getattr(self.instance, "task", None))
        if bool(event) == bool(task):
            raise serializers.ValidationError("Choose exactly one event or task.")
        user = self.context["request"].user
        if (event and event.user != user) or (task and task.user != user):
            raise serializers.ValidationError("Choose one of your own events or tasks.")
        return attrs

    def create(self, validated_data):
        item = validated_data.get("event") or validated_data.get("task")
        reminder = Reminder(user=self.context["request"].user, **validated_data)
        reminder.trigger_at = calculate_trigger_at(item, reminder.lead_minutes)
        reminder.full_clean()
        reminder.save()
        log_action(reminder.user, "reminder_created", f"Created reminder for {item.title}.", reminder)
        return reminder

    def update(self, instance, validated_data):
        for field, value in validated_data.items():
            setattr(instance, field, value)
        item = instance.event or instance.task
        instance.trigger_at = calculate_trigger_at(item, instance.lead_minutes)
        instance.status = Reminder.Status.PENDING
        instance.snoozed_until = None
        instance.full_clean()
        instance.save()
        log_action(instance.user, "reminder_updated", f"Updated reminder for {item.title}.", instance)
        return instance


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ["id", "title", "message", "type", "is_read", "created_at"]
        read_only_fields = ["id", "title", "message", "type", "created_at"]


class ActivityLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = ActivityLog
        fields = ["id", "action_type", "entity_type", "entity_id", "description", "created_at"]
