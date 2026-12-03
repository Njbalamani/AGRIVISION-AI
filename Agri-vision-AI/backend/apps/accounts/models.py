from django.contrib.auth.models import AbstractUser
from django.db import models

from core.models import TimeStampedModel


class User(AbstractUser):
    class Role(models.TextChoices):
        SUPER_ADMIN = "SUPER_ADMIN", "Super Admin"
        AGRICULTURAL_ADMIN = "AGRICULTURAL_ADMIN", "Agricultural Administrator"
        AGRICULTURAL_EXPERT = "AGRICULTURAL_EXPERT", "Agricultural Expert"
        FARMER = "FARMER", "Farmer"
        RESEARCHER = "RESEARCHER", "Researcher"

    role = models.CharField(max_length=32, choices=Role.choices, default=Role.FARMER)
    phone = models.CharField(max_length=24, blank=True)
    address = models.CharField(max_length=255, blank=True)
    district = models.CharField(max_length=100, blank=True)
    state = models.CharField(max_length=100, blank=True)
    country = models.CharField(max_length=100, blank=True, default="India")
    postal_code = models.CharField(max_length=20, blank=True)
    profile_image = models.ImageField(upload_to="profiles/", blank=True, null=True)
    is_verified = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-date_joined"]

    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.role})"

    @property
    def display_name(self):
        return self.get_full_name() or self.username


class UserActivity(TimeStampedModel):
    class ActivityType(models.TextChoices):
        LOGIN = "LOGIN", "Login"
        LOGIN_FAILED = "LOGIN_FAILED", "Failed login"
        LOGOUT = "LOGOUT", "Logout"
        REGISTER = "REGISTER", "Registration"
        PASSWORD_RESET_REQUEST = "PASSWORD_RESET_REQUEST", "Password reset requested"
        PASSWORD_RESET = "PASSWORD_RESET", "Password reset completed"
        PROFILE_UPDATE = "PROFILE_UPDATE", "Profile updated"
        DATA_ACCESS = "DATA_ACCESS", "Data access"

    user = models.ForeignKey(
        "accounts.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="activities",
    )
    activity_type = models.CharField(max_length=40, choices=ActivityType.choices)
    description = models.CharField(max_length=255)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=400, blank=True)
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.activity_type} - {self.user_id}"
