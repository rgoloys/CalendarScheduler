from celery import shared_task

from .services import process_schedule as run_schedule


@shared_task
def process_schedule():
    return run_schedule()

