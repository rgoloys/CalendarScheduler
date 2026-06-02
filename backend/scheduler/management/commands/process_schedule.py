from django.core.management.base import BaseCommand

from scheduler.services import process_schedule


class Command(BaseCommand):
    help = "Materialize recurrence windows, trigger due reminders, and update overdue tasks."

    def handle(self, *args, **options):
        result = process_schedule()
        self.stdout.write(self.style.SUCCESS(f"Schedule processed: {result}"))

