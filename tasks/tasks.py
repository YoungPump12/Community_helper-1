from celery import shared_task

@shared_task
def send_task_notification(username, task_title):
    print(f"Notification: {username} accepted {task_title}")