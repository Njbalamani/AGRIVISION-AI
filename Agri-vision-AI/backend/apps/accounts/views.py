from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.db.models import Q
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from rest_framework import generics, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView

from apps.accounts.models import UserActivity
from apps.accounts.serializers import (
    AdminUserSerializer,
    LoginSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    RegisterSerializer,
    UserActivitySerializer,
    UserSerializer,
)
from apps.audit.services import log_audit
from core.permissions import IsAdministrator
from core.utils import get_client_ip

User = get_user_model()


class RegisterView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_scope = "login"

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        UserActivity.objects.create(
            user=user,
            activity_type=UserActivity.ActivityType.REGISTER,
            description="Account registered",
            ip_address=get_client_ip(request),
            user_agent=request.META.get("HTTP_USER_AGENT", "")[:400],
        )
        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)


class LoginView(TokenObtainPairView):
    permission_classes = [permissions.AllowAny]
    serializer_class = LoginSerializer
    throttle_scope = "login"

    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        user_id = (response.data or {}).get("user", {}).get("id")
        user = User.objects.filter(pk=user_id).first() if user_id else None
        if response.status_code == status.HTTP_200_OK and user:
            UserActivity.objects.create(
                user=user,
                activity_type=UserActivity.ActivityType.LOGIN,
                description="User logged in",
                ip_address=get_client_ip(request),
                user_agent=request.META.get("HTTP_USER_AGENT", "")[:400],
            )
            log_audit(request, "LOGIN", f"Login for {user.username}", entity_type="User", entity_id=user.pk)
        return response


class ProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user

    def perform_update(self, serializer):
        user = serializer.save()
        UserActivity.objects.create(
            user=user,
            activity_type=UserActivity.ActivityType.PROFILE_UPDATE,
            description="Profile updated",
            ip_address=get_client_ip(self.request),
            user_agent=self.request.META.get("HTTP_USER_AGENT", "")[:400],
        )


class PasswordResetRequestView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_scope = "login"

    def post(self, request):
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"].lower()
        user = User.objects.filter(email__iexact=email, is_active=True).first()
        payload = {"detail": "If an account exists for that email, password reset instructions have been sent."}
        if user:
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            token = default_token_generator.make_token(user)
            frontend_url = request.data.get("frontend_url", "http://localhost:5173").rstrip("/")
            reset_url = f"{frontend_url}/reset-password?uid={uid}&token={token}"
            send_mail(
                "Reset your AgriVision AI password",
                f"Use this link to reset your password: {reset_url}",
                settings.DEFAULT_FROM_EMAIL,
                [user.email],
                fail_silently=True,
            )
            UserActivity.objects.create(
                user=user,
                activity_type=UserActivity.ActivityType.PASSWORD_RESET_REQUEST,
                description="Password reset requested",
                ip_address=get_client_ip(request),
                user_agent=request.META.get("HTTP_USER_AGENT", "")[:400],
            )
            if settings.DEBUG:
                payload["debug_reset"] = {"uid": uid, "token": token}
        return Response(payload)


class PasswordResetConfirmView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_scope = "login"

    def post(self, request):
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            uid = force_str(urlsafe_base64_decode(serializer.validated_data["uid"]))
            user = User.objects.get(pk=uid)
        except (TypeError, ValueError, OverflowError, User.DoesNotExist):
            return Response({"detail": "Invalid reset link."}, status=status.HTTP_400_BAD_REQUEST)
        if not default_token_generator.check_token(user, serializer.validated_data["token"]):
            return Response({"detail": "Invalid or expired reset token."}, status=status.HTTP_400_BAD_REQUEST)
        user.set_password(serializer.validated_data["new_password"])
        user.save(update_fields=["password"])
        UserActivity.objects.create(
            user=user,
            activity_type=UserActivity.ActivityType.PASSWORD_RESET,
            description="Password reset completed",
            ip_address=get_client_ip(request),
            user_agent=request.META.get("HTTP_USER_AGENT", "")[:400],
        )
        log_audit(request, "UPDATE", f"Password reset for {user.username}", entity_type="User", entity_id=user.pk)
        return Response({"detail": "Password updated successfully."})


class ActivityListView(generics.ListAPIView):
    serializer_class = UserActivitySerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [OrderingFilter]
    ordering_fields = ["created_at", "activity_type"]
    search_fields = ["description", "activity_type"]

    def get_queryset(self):
        queryset = UserActivity.objects.select_related("user")
        if self.request.user.role not in {"SUPER_ADMIN", "AGRICULTURAL_ADMIN"}:
            queryset = queryset.filter(user=self.request.user)
        user_id = self.request.query_params.get("user")
        if user_id and self.request.user.role in {"SUPER_ADMIN", "AGRICULTURAL_ADMIN"}:
            queryset = queryset.filter(user_id=user_id)
        activity_type = self.request.query_params.get("type")
        if activity_type:
            queryset = queryset.filter(activity_type=activity_type)
        return queryset


class UserViewSet(viewsets.ModelViewSet):
    serializer_class = AdminUserSerializer
    permission_classes = [permissions.IsAuthenticated, IsAdministrator]
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["username", "email", "first_name", "last_name", "phone"]
    ordering_fields = ["date_joined", "last_login", "role", "username"]

    def get_queryset(self):
        queryset = User.objects.all()
        role = self.request.query_params.get("role")
        if role:
            queryset = queryset.filter(role=role)
        search = self.request.query_params.get("search")
        if search:
            queryset = queryset.filter(Q(username__icontains=search) | Q(email__icontains=search))
        return queryset

    @action(detail=True, methods=["post"], permission_classes=[permissions.IsAuthenticated, IsAdministrator])
    def toggle_active(self, request, pk=None):
        user = self.get_object()
        if user == request.user:
            return Response({"detail": "You cannot deactivate your own account."}, status=status.HTTP_400_BAD_REQUEST)
        user.is_active = not user.is_active
        user.save(update_fields=["is_active"])
        return Response({"id": user.id, "is_active": user.is_active})
