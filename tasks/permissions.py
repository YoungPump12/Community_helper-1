from rest_framework import permissions


class IsOwnerOrShared(permissions.BasePermission):

    def has_object_permission(self, request, view, obj):

        # owner of the task
        if obj.user == request.user:
            return True

        # user the task was shared with
        if request.user in obj.shared_with.all():
            return True

        return False
    
class IsAdminOrModerator(permissions.BasePermission):

    def has_permission(self, request, view):
        return request.user and request.user.is_staff    