from .models import Task


def complete_task(task):
    task.completed = True
    task.save()
    return task