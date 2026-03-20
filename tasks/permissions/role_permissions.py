from rest_framework.permissions import BasePermission


class IsAdminOrModerator(BasePermission):

    def has_permission(self, request, view):

        role = request.user.profile.role

        if role in ["admin", "moderator"]:
            return True

        return False