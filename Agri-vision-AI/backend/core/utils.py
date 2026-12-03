import uuid
from pathlib import Path

from django.conf import settings
from PIL import Image, UnidentifiedImageError
from rest_framework.exceptions import ValidationError


def get_client_ip(request):
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def validate_image_upload(uploaded_file):
    max_bytes = settings.MODEL_MAX_UPLOAD_MB * 1024 * 1024
    if uploaded_file.size > max_bytes:
        raise ValidationError(f"Image exceeds the {settings.MODEL_MAX_UPLOAD_MB} MB limit.")
    extension = Path(uploaded_file.name).suffix.lower()
    if extension not in {".jpg", ".jpeg", ".png", ".webp"}:
        raise ValidationError("Only JPG, JPEG, PNG, and WEBP images are accepted.")
    try:
        image = Image.open(uploaded_file)
        image.verify()
        uploaded_file.seek(0)
        image = Image.open(uploaded_file)
        width, height = image.size
        uploaded_file.seek(0)
    except (UnidentifiedImageError, OSError):
        raise ValidationError("The uploaded file is not a valid image.")
    if width < 64 or height < 64:
        raise ValidationError("Image dimensions must be at least 64x64 pixels.")
    if width > 8000 or height > 8000:
        raise ValidationError("Image dimensions are too large.")
    return {"width": width, "height": height, "format": image.format}


def image_upload_path(instance, filename):
    extension = Path(filename).suffix.lower() or ".jpg"
    return f"disease/{instance.user_id or 'anonymous'}/{uuid.uuid4().hex}{extension}"


def is_privileged(user):
    return getattr(user, "role", None) in {"SUPER_ADMIN", "AGRICULTURAL_ADMIN", "AGRICULTURAL_EXPERT"}


def is_admin(user):
    return getattr(user, "role", None) in {"SUPER_ADMIN", "AGRICULTURAL_ADMIN"}
