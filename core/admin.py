from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, Advertisement, ContractorRequest, Review, Ticket, ContractorSchedule


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ['username', 'email', 'phone', 'role', 'is_active', 'date_joined']
    list_filter = ['role', 'is_active', 'is_staff']
    search_fields = ['username', 'email', 'phone', 'first_name', 'last_name']
    ordering = ['-date_joined']
    
    fieldsets = UserAdmin.fieldsets + (
        ('اطلاعات اضافی', {'fields': ('role', 'phone')}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('اطلاعات اضافی', {'fields': ('role', 'phone', 'email')}),
    )


@admin.register(Advertisement)
class AdvertisementAdmin(admin.ModelAdmin):
    list_display = ['title', 'creator', 'contractor', 'status', 'category', 'created_at']
    list_filter = ['status', 'category', 'created_at']
    search_fields = ['title', 'description', 'creator__username']
    raw_id_fields = ['creator', 'contractor']
    ordering = ['-created_at']


@admin.register(ContractorRequest)
class ContractorRequestAdmin(admin.ModelAdmin):
    list_display = ['advertisement', 'contractor', 'status', 'created_at']
    list_filter = ['status', 'created_at']
    search_fields = ['advertisement__title', 'contractor__username']
    raw_id_fields = ['advertisement', 'contractor']
    ordering = ['-created_at']


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ['contractor', 'reviewer', 'rating', 'advertisement', 'created_at']
    list_filter = ['rating', 'created_at']
    search_fields = ['contractor__username', 'reviewer__username', 'comment']
    raw_id_fields = ['advertisement', 'contractor', 'reviewer']
    ordering = ['-created_at']


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ['title', 'creator', 'status', 'responder', 'created_at']
    list_filter = ['status', 'created_at']
    search_fields = ['title', 'message', 'creator__username']
    raw_id_fields = ['creator', 'advertisement', 'responder']
    ordering = ['-created_at']


@admin.register(ContractorSchedule)
class ContractorScheduleAdmin(admin.ModelAdmin):
    list_display = ['contractor', 'advertisement', 'start_time', 'end_time', 'location']
    list_filter = ['start_time']
    search_fields = ['contractor__username', 'advertisement__title', 'location']
    raw_id_fields = ['contractor', 'advertisement']
    ordering = ['start_time']
