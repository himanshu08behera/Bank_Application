from rest_framework.permissions import BasePermission


class IsAccountOwner(BasePermission):
    # Object level permission: "is this account really MINE?"
    # DRF calls has_object_permission only when the view calls self.check_object_permissions(request, obj).
    message = 'You do not have permission to access this account.'

    def has_object_permission(self, request, view, obj):
        return obj.customer.user_id == request.user.id
