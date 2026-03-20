from django.conf import settings
from django.db import models
from django.contrib.auth.models import User


class Task(models.Model):

    STATUS_CHOICES = [
        ("open", "Open"),
        ("accepted", "Accepted"),
        ("completed", "Completed"),
    ]

    title = models.CharField(max_length=200)
    description = models.TextField()

    creator = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="created_tasks"
    )

    accepted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="accepted_tasks"
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="open"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title
    

class TaskSharedWith(models.Model):
    task = models.ForeignKey(
        Task,
        on_delete=models.CASCADE
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE
    )

    completed = models.BooleanField(default=False)

   

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
     return f"{self.user.username} shared on {self.task.title}"   
    

#pump this helps you see the activity log of the tasks, who created it, who accepted it, who completed it and who shared it. It will be useful for the admin to see the activity log of the tasks and to see who is doing what with the tasks. It will also be useful for the users to see the activity log of their tasks and to see who is doing what with their tasks.

class ActivityLog(models.Model):

    ACTIONS = [
        ("created", "Task Created"),
        ("accepted", "Task Accepted"),
        ("completed", "Task Completed"),
        ("shared", "Task Shared"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE
    )

    task = models.ForeignKey(
        "Task",
        on_delete=models.CASCADE
    )

    action = models.CharField(
        max_length=20,
        choices=ACTIONS
    )

    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user} {self.action} {self.task.title}"    
    



class Notification(models.Model):

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications"
    )

    message = models.TextField()

    is_read = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Notification for {self.user.username}"    
    


class Rating(models.Model):

    task = models.ForeignKey(
        "Task",
        on_delete=models.CASCADE
    )

    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="given_ratings"
    )

    rated_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="received_ratings"
    )

    stars = models.PositiveIntegerField(
    choices=[
        (1,"1⭐"),
        (2,"2⭐"),
        (3,"3⭐"),
        (4,"4⭐"),
        (5,"5⭐")
    ]
   )
    comment = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.reviewer} rated {self.rated_user} {self.stars}⭐"    
    


CATEGORY_CHOICES = [
    ("delivery", "Delivery"),
    ("cleaning", "Cleaning"),
    ("shopping", "Shopping"),
    ("repair", "Repair"),
    ("other", "Other"),
]

category = models.CharField(
    max_length=50,
    choices=CATEGORY_CHOICES,
    default="other"
)    