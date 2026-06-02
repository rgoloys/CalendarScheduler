from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import (
    ActivityLog,
    Category,
    Event,
    Notification,
    RecurrenceSeries,
    Reminder,
    Task,
    User,
    UserSettings,
)


@admin.register(User)
class ScheduleFlowUserAdmin(UserAdmin):
    ordering = ["email"]
    list_display = ["email", "name", "is_staff", "is_active"]
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Profile", {"fields": ("name",)}),
        ("Permissions", {"fields": ("is_active", "is_staff", "is_superuser")}),
    )
    add_fieldsets = (
        (None, {"fields": ("email", "name", "password1", "password2")}),
    )
    search_fields = ["email", "name"]


admin.site.register(
    [UserSettings, Category, RecurrenceSeries, Event, Task, Reminder, Notification, ActivityLog]
)

