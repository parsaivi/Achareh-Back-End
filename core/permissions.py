from rest_framework import permissions
from .models import User


class IsCustomer(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.is_customer


class IsContractor(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.is_contractor


class IsSupport(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.is_support


class IsAdminUser(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.is_admin_user


class IsSupportOrAdmin(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and (request.user.is_support or request.user.is_admin_user)


class IsCustomerOrContractor(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and (request.user.is_customer or request.user.is_contractor)


class IsOwnerOrSupportOrAdmin(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        if request.user.is_support or request.user.is_admin_user:
            return True
        if hasattr(obj, 'creator'):
            return obj.creator == request.user
        if hasattr(obj, 'user'):
            return obj.user == request.user
        return False


class IsAdvertisementOwner(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        return obj.creator == request.user


class IsTicketOwnerOrSupport(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        if request.user.is_support or request.user.is_admin_user:
            return True
        return obj.creator == request.user


class CanViewAdvertisement(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        from .models import Advertisement
        if request.user.is_support or request.user.is_admin_user:
            return True
        if obj.status == Advertisement.STATUS_CANCELLED:
            return obj.creator == request.user
        return True


class CanRespondToTicket(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and (request.user.is_support or request.user.is_admin_user)
