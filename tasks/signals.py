from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import Task, ActivityLog


@receiver(post_save, sender=Task)
def log_task_created(sender, instance, created, **kwargs):

    if created:
        ActivityLog.objects.create(
            user=instance.creator,
            task=instance,
            action="created"
        )