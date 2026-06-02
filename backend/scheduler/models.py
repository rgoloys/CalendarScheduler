from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver

from .managers import UserManager


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class User(AbstractUser):
    username = None
    email = models.EmailField(unique=True)
    name = models.CharField(max_length=150)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    objects = UserManager()

    def __str__(self):
        return self.email


class UserSettings(TimeStampedModel):
    class Theme(models.TextChoices):
        LIGHT = "light", "Light"
        DARK = "dark", "Dark"

    class CalendarView(models.TextChoices):
        DAY = "timeGridDay", "Day"
        WEEK = "timeGridWeek", "Week"
        MONTH = "dayGridMonth", "Month"

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile_settings")
    timezone = models.CharField(max_length=64, default="UTC")
    theme = models.CharField(max_length=10, choices=Theme.choices, default=Theme.LIGHT)
    default_calendar_view = models.CharField(
        max_length=20, choices=CalendarView.choices, default=CalendarView.MONTH
    )
    browser_notifications = models.BooleanField(default=False)


@receiver(post_save, sender=User)
def create_user_settings(sender, instance, created, **kwargs):
    if created:
        UserSettings.objects.create(user=instance)


class Category(TimeStampedModel):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="categories")
    name = models.CharField(max_length=80)
    color = models.CharField(max_length=7, default="#38BDF8")

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "name"], name="unique_category_name_per_user")
        ]
        ordering = ["name"]

    def __str__(self):
        return self.name


class RecurrenceSeries(TimeStampedModel):
    class TargetType(models.TextChoices):
        EVENT = "event", "Event"
        TASK = "task", "Task"

    class Frequency(models.TextChoices):
        DAILY = "daily", "Daily"
        WEEKLY = "weekly", "Weekly"
        MONTHLY = "monthly", "Monthly"
        YEARLY = "yearly", "Yearly"

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="recurrence_series")
    target_type = models.CharField(max_length=10, choices=TargetType.choices)
    frequency = models.CharField(max_length=10, choices=Frequency.choices)
    interval = models.PositiveSmallIntegerField(default=1)
    starts_on = models.DateField()
    ends_on = models.DateField(null=True, blank=True)
    base_payload = models.JSONField(default=dict)

    class Meta:
        verbose_name_plural = "recurrence series"

    def clean(self):
        if self.interval < 1:
            raise ValidationError({"interval": "Repeat interval must be at least one."})
        if self.ends_on and self.ends_on < self.starts_on:
            raise ValidationError({"ends_on": "Recurrence end must not precede its start."})


class Event(TimeStampedModel):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="events")
    title = models.CharField(max_length=180)
    description = models.TextField(blank=True)
    start_datetime = models.DateTimeField()
    end_datetime = models.DateTimeField()
    location = models.CharField(max_length=180, blank=True)
    category = models.ForeignKey(
        Category, null=True, blank=True, on_delete=models.SET_NULL, related_name="events"
    )
    color = models.CharField(max_length=7, default="#38BDF8")
    series = models.ForeignKey(
        RecurrenceSeries, null=True, blank=True, on_delete=models.CASCADE, related_name="events"
    )
    occurrence_date = models.DateField(null=True, blank=True)
    is_override = models.BooleanField(default=False)
    is_cancelled = models.BooleanField(default=False)

    class Meta:
        ordering = ["start_datetime"]
        constraints = [
            models.UniqueConstraint(
                fields=["series", "occurrence_date"], name="unique_event_series_occurrence"
            )
        ]

    def clean(self):
        if self.end_datetime <= self.start_datetime:
            raise ValidationError({"end_datetime": "End time must be after the start time."})
        if self.category_id and self.category.user_id != self.user_id:
            raise ValidationError({"category": "Choose one of your own categories."})
        if self.series_id and self.series.user_id != self.user_id:
            raise ValidationError({"series": "Series owner must match the event owner."})


class Task(TimeStampedModel):
    class Priority(models.TextChoices):
        LOW = "low", "Low"
        MEDIUM = "medium", "Medium"
        HIGH = "high", "High"
        URGENT = "urgent", "Urgent"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        IN_PROGRESS = "in_progress", "In progress"
        COMPLETED = "completed", "Completed"
        OVERDUE = "overdue", "Overdue"
        CANCELLED = "cancelled", "Cancelled"

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="tasks")
    title = models.CharField(max_length=180)
    description = models.TextField(blank=True)
    due_date = models.DateField(null=True, blank=True)
    due_time = models.TimeField(null=True, blank=True)
    priority = models.CharField(max_length=16, choices=Priority.choices, default=Priority.MEDIUM)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING)
    category = models.ForeignKey(
        Category, null=True, blank=True, on_delete=models.SET_NULL, related_name="tasks"
    )
    series = models.ForeignKey(
        RecurrenceSeries, null=True, blank=True, on_delete=models.CASCADE, related_name="tasks"
    )
    occurrence_date = models.DateField(null=True, blank=True)
    is_override = models.BooleanField(default=False)
    is_cancelled = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["due_date", "due_time", "-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["series", "occurrence_date"], name="unique_task_series_occurrence"
            )
        ]

    def clean(self):
        if self.due_time and not self.due_date:
            raise ValidationError({"due_time": "A due time requires a due date."})
        if self.category_id and self.category.user_id != self.user_id:
            raise ValidationError({"category": "Choose one of your own categories."})
        if self.series_id and self.series.user_id != self.user_id:
            raise ValidationError({"series": "Series owner must match the task owner."})


class Reminder(TimeStampedModel):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        SENT = "sent", "Sent"
        DISMISSED = "dismissed", "Dismissed"
        SNOOZED = "snoozed", "Snoozed"
        FAILED = "failed", "Failed"

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="reminders")
    event = models.OneToOneField(
        Event, null=True, blank=True, on_delete=models.CASCADE, related_name="reminder"
    )
    task = models.OneToOneField(
        Task, null=True, blank=True, on_delete=models.CASCADE, related_name="reminder"
    )
    lead_minutes = models.PositiveIntegerField(default=0)
    trigger_at = models.DateTimeField()
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING)
    snoozed_until = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["trigger_at"]

    def clean(self):
        if bool(self.event_id) == bool(self.task_id):
            raise ValidationError("A reminder must link to exactly one event or task.")
        target = self.event or self.task
        if target and target.user_id != self.user_id:
            raise ValidationError("Reminder owner must match the linked item owner.")


class Notification(TimeStampedModel):
    class Type(models.TextChoices):
        EVENT = "event", "Event"
        TASK = "task", "Task"
        SYSTEM = "system", "System"

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="notifications")
    reminder = models.ForeignKey(
        Reminder, null=True, blank=True, on_delete=models.SET_NULL, related_name="notifications"
    )
    title = models.CharField(max_length=180)
    message = models.TextField()
    type = models.CharField(max_length=10, choices=Type.choices, default=Type.SYSTEM)
    is_read = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]


class ActivityLog(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="activity_logs")
    action_type = models.CharField(max_length=40)
    entity_type = models.CharField(max_length=40, blank=True)
    entity_id = models.PositiveBigIntegerField(null=True, blank=True)
    description = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

