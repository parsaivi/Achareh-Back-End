from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.validators import MinValueValidator, MaxValueValidator


class User(AbstractUser):
    ROLE_CUSTOMER = 'customer'
    ROLE_CONTRACTOR = 'contractor'
    ROLE_SUPPORT = 'support'
    ROLE_ADMIN = 'admin'
    
    ROLE_CHOICES = [
        (ROLE_CUSTOMER, 'مشتری'),
        (ROLE_CONTRACTOR, 'پیمانکار'),
        (ROLE_SUPPORT, 'پشتیبان'),
        (ROLE_ADMIN, 'مدیر سامانه'),
    ]
    
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=ROLE_CUSTOMER)
    phone = models.CharField(max_length=15, blank=True, null=True, unique=True)
    
    class Meta:
        db_table = 'users'
    
    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"
    
    @property
    def is_customer(self):
        return self.role == self.ROLE_CUSTOMER
    
    @property
    def is_contractor(self):
        return self.role == self.ROLE_CONTRACTOR
    
    @property
    def is_support(self):
        return self.role == self.ROLE_SUPPORT
    
    @property
    def is_admin_user(self):
        return self.role == self.ROLE_ADMIN or self.is_superuser


class Advertisement(models.Model):
    STATUS_OPEN = 'open'
    STATUS_ASSIGNED = 'assigned'
    STATUS_DONE = 'done'
    STATUS_CANCELLED = 'cancelled'
    
    STATUS_CHOICES = [
        (STATUS_OPEN, 'باز'),
        (STATUS_ASSIGNED, 'تخصیص شده'),
        (STATUS_DONE, 'انجام شده'),
        (STATUS_CANCELLED, 'لغو شده'),
    ]
    
    title = models.CharField(max_length=255)
    description = models.TextField()
    category = models.CharField(max_length=100)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_OPEN)
    creator = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_advertisements')
    contractor = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, 
        related_name='assigned_advertisements'
    )
    execution_time = models.DateTimeField(null=True, blank=True)
    execution_location = models.CharField(max_length=255, null=True, blank=True)
    contractor_completed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'advertisements'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.title} - {self.get_status_display()}"


class ContractorRequest(models.Model):
    STATUS_PENDING = 'pending'
    STATUS_ACCEPTED = 'accepted'
    STATUS_REJECTED = 'rejected'
    STATUS_CANCELLED = 'cancelled'
    
    STATUS_CHOICES = [
        (STATUS_PENDING, 'در انتظار'),
        (STATUS_ACCEPTED, 'پذیرفته شده'),
        (STATUS_REJECTED, 'رد شده'),
        (STATUS_CANCELLED, 'لغو شده'),
    ]
    
    advertisement = models.ForeignKey(
        Advertisement, on_delete=models.CASCADE, related_name='contractor_requests'
    )
    contractor = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='work_requests'
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'contractor_requests'
        unique_together = ['advertisement', 'contractor']
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.contractor.username} -> {self.advertisement.title}"


class Review(models.Model):
    advertisement = models.ForeignKey(
        Advertisement, on_delete=models.CASCADE, related_name='reviews'
    )
    contractor = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='received_reviews'
    )
    reviewer = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='given_reviews'
    )
    rating = models.IntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    comment = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'reviews'
        unique_together = ['advertisement', 'reviewer']
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Review for {self.contractor.username} - {self.rating}/5"


class Ticket(models.Model):
    STATUS_OPEN = 'open'
    STATUS_IN_PROGRESS = 'in_progress'
    STATUS_CLOSED = 'closed'
    
    STATUS_CHOICES = [
        (STATUS_OPEN, 'باز'),
        (STATUS_IN_PROGRESS, 'در حال بررسی'),
        (STATUS_CLOSED, 'بسته'),
    ]
    
    title = models.CharField(max_length=255)
    message = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_OPEN)
    creator = models.ForeignKey(User, on_delete=models.CASCADE, related_name='tickets')
    advertisement = models.ForeignKey(
        Advertisement, on_delete=models.SET_NULL, null=True, blank=True, 
        related_name='tickets'
    )
    response = models.TextField(blank=True, null=True)
    responder = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='responded_tickets'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'tickets'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.title} - {self.get_status_display()}"


class ContractorSchedule(models.Model):
    contractor = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='schedules'
    )
    advertisement = models.ForeignKey(
        Advertisement, on_delete=models.CASCADE, related_name='schedules'
    )
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    location = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'contractor_schedules'
        ordering = ['start_time']
    
    def __str__(self):
        return f"{self.contractor.username} - {self.advertisement.title}"
