from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from apps.farmers.models import FarmerProfile
from apps.farms.models import Farm

PASSWORD = "AgriVision123!"


def make_user(username="user", role="FARMER", password=PASSWORD, **extra):
    User = get_user_model()
    return User.objects.create_user(
        username=username,
        email=extra.pop("email", f"{username}@example.com"),
        password=password,
        role=role,
        **extra,
    )


def make_farmer(username="farmer", password=PASSWORD, **extra):
    user = make_user(username=username, role="FARMER", password=password, **extra)
    profile = FarmerProfile.objects.create(
        user=user,
        full_name=user.get_full_name() or username,
        phone="+910000000000",
        district="Test District",
        state="Test State",
    )
    return user, profile


def make_farm(profile, name="Test Farm", **extra):
    defaults = {
        "location_name": "Test Location",
        "area_hectares": "2.50",
        "soil_type": "LOAMY",
        "irrigation_type": "DRIP",
        "latitude": "20.593700",
        "longitude": "78.962900",
    }
    defaults.update(extra)
    return Farm.objects.create(owner=profile, name=name, **defaults)


def client_for(user):
    client = APIClient()
    client.force_authenticate(user=user)
    return client


def results(response):
    data = response.data
    if isinstance(data, dict) and "results" in data:
        return data["results"]
    return data
