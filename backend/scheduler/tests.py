from datetime import date, datetime, time, timedelta, timezone as datetime_timezone

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from .models import ActivityLog, Category, Event, Notification, Task, User
from .services import configure_event, configure_task, delete_item, materialize_series, process_due_reminders


class AccountIsolationTests(TestCase):
    def setUp(self):
        self.alice = User.objects.create_user(email="alice@example.com", name="Alice", password="Password123!")
        self.bob = User.objects.create_user(email="bob@example.com", name="Bob", password="Password123!")
        self.alice_category = Category.objects.create(user=self.alice, name="Alice category")
        self.bob_category = Category.objects.create(user=self.bob, name="Bob category")
        self.bob_event = Event.objects.create(
            user=self.bob,
            title="Bob private event",
            start_datetime=timezone.now() + timedelta(days=1),
            end_datetime=timezone.now() + timedelta(days=1, hours=1),
        )
        ActivityLog.objects.create(user=self.bob, action_type="private", description="Bob private log")
        self.client = APIClient()
        self.client.force_login(self.alice)

    def test_owned_querysets_hide_other_accounts(self):
        category_ids = [item["id"] for item in self.client.get("/api/categories/").json()]
        self.assertEqual(category_ids, [self.alice_category.id])
        self.assertEqual(self.client.get(f"/api/events/{self.bob_event.id}/").status_code, 404)
        self.assertEqual(self.client.get("/api/logs/").json(), [])

    def test_cannot_assign_another_accounts_category(self):
        response = self.client.post(
            "/api/tasks/",
            {"title": "Private task", "category": self.bob_category.id},
            format="json",
        )
        self.assertEqual(response.status_code, 400)


class RecurrenceTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email="owner@example.com", name="Owner", password="Password123!")

    def test_monthly_occurrences_clamp_from_original_day(self):
        event = Event.objects.create(
            user=self.user,
            title="Month end",
            start_datetime=datetime(2028, 1, 31, 9, 0, tzinfo=datetime_timezone.utc),
            end_datetime=datetime(2028, 1, 31, 10, 0, tzinfo=datetime_timezone.utc),
        )
        configure_event(event, {"frequency": "monthly", "ends_on": "2028-04-30"})
        materialize_series(event.series, date(2028, 1, 1), date(2028, 4, 30))
        dates = list(event.series.events.order_by("occurrence_date").values_list("occurrence_date", flat=True))
        self.assertEqual(dates, [date(2028, 1, 31), date(2028, 2, 29), date(2028, 3, 31), date(2028, 4, 30)])

    def test_cancelled_occurrence_is_not_regenerated(self):
        event = Event.objects.create(
            user=self.user,
            title="Daily",
            start_datetime=datetime(2028, 1, 1, 9, 0, tzinfo=datetime_timezone.utc),
            end_datetime=datetime(2028, 1, 1, 10, 0, tzinfo=datetime_timezone.utc),
        )
        configure_event(event, {"frequency": "daily", "ends_on": "2028-01-03"})
        second = event.series.events.get(occurrence_date=date(2028, 1, 2))
        delete_item(second)
        materialize_series(event.series, date(2028, 1, 1), date(2028, 1, 3))
        second.refresh_from_db()
        self.assertTrue(second.is_cancelled)
        self.assertEqual(event.series.events.filter(occurrence_date=date(2028, 1, 2)).count(), 1)


class ReminderTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email="reminder@example.com", name="Reminder", password="Password123!")

    def test_due_reminder_creates_private_notification(self):
        task = Task.objects.create(
            user=self.user,
            title="Send report",
            due_date=timezone.localdate(),
            due_time=(timezone.localtime() - timedelta(minutes=1)).time().replace(microsecond=0),
        )
        configure_task(task, reminder_lead_minutes=0)
        count = process_due_reminders()
        self.assertEqual(count, 1)
        self.assertTrue(Notification.objects.filter(user=self.user, title="Send report reminder").exists())
