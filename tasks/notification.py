from background_task import background

@background(schedule=3)
def send_task_notification(username, task_title):
    print(f"{username} accepted {task_title}")