from django.contrib import admin
from .models import Task, ActivityLog
from .models import Notification
from .models import Rating



admin.site.register(Task)
admin.site.register(ActivityLog)
admin.site.register(Notification)
admin.site.register(Rating)