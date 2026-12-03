import json
from datetime import date, timedelta
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.crops.models import Crop
from apps.disease_detection.models import DiseaseInfo
from apps.expenses.models import Expense, Revenue
from apps.farms.models import CropHistory, Farm
from apps.farmers.models import FarmerProfile
from apps.fertilizer.models import FertilizerApplication
from apps.irrigation.models import WaterUsage
from apps.notifications.models import Notification
from apps.soil_analysis.models import SoilTest
from apps.soil_analysis.services import assess_soil, fertilizer_support
from apps.yield_prediction.models import ActualYieldRecord

User = get_user_model()

DEMO_PASSWORD = "AgriVision123!"

USERS = [
    ("superadmin", "superadmin@agrivision.local", "Aarav", "Mehta", User.Role.SUPER_ADMIN),
    ("agriadmin", "agriadmin@agrivision.local", "Priya", "Nair", User.Role.AGRICULTURAL_ADMIN),
    ("expert", "expert@agrivision.local", "Rohan", "Patil", User.Role.AGRICULTURAL_EXPERT),
    ("farmer", "farmer@agrivision.local", "Suresh", "Kumar", User.Role.FARMER),
    ("researcher", "researcher@agrivision.local", "Ananya", "Rao", User.Role.RESEARCHER),
]

CROP_DATA = [
    ("Apple", "Malus domestica", Crop.Category.FRUIT, "Temperate"),
    ("Banana", "Musa acuminata", Crop.Category.FRUIT, "Year-round"),
    ("Blackgram", "Vigna mungo", Crop.Category.PULSE, "Kharif"),
    ("Chickpea", "Cicer arietinum", Crop.Category.PULSE, "Rabi"),
    ("Coconut", "Cocos nucifera", Crop.Category.FRUIT, "Year-round"),
    ("Coffee", "Coffea arabica", Crop.Category.CASH, "Year-round"),
    ("Cotton", "Gossypium hirsutum", Crop.Category.FIBER, "Kharif"),
    ("Grapes", "Vitis vinifera", Crop.Category.FRUIT, "Winter"),
    ("Jute", "Corchorus olitorius", Crop.Category.FIBER, "Kharif"),
    ("Kidneybeans", "Phaseolus vulgaris", Crop.Category.PULSE, "Kharif"),
    ("Lentil", "Lens culinaris", Crop.Category.PULSE, "Rabi"),
    ("Maize", "Zea mays", Crop.Category.CEREAL, "Kharif"),
    ("Mango", "Mangifera indica", Crop.Category.FRUIT, "Summer"),
    ("Mothbeans", "Vigna aconitifolia", Crop.Category.PULSE, "Kharif"),
    ("Mungbean", "Vigna radiata", Crop.Category.PULSE, "Kharif"),
    ("Muskmelon", "Cucumis melo", Crop.Category.FRUIT, "Summer"),
    ("Orange", "Citrus sinensis", Crop.Category.FRUIT, "Winter"),
    ("Papaya", "Carica papaya", Crop.Category.FRUIT, "Year-round"),
    ("Pigeonpeas", "Cajanus cajan", Crop.Category.PULSE, "Kharif"),
    ("Pomegranate", "Punica granatum", Crop.Category.FRUIT, "Year-round"),
    ("Rice", "Oryza sativa", Crop.Category.CEREAL, "Kharif"),
    ("Watermelon", "Citrullus lanatus", Crop.Category.FRUIT, "Summer"),
    ("Tomato", "Solanum lycopersicum", Crop.Category.VEGETABLE, "Year-round"),
    ("Potato", "Solanum tuberosum", Crop.Category.VEGETABLE, "Rabi"),
    ("Pepper", "Capsicum annuum", Crop.Category.VEGETABLE, "Year-round"),
]

CATEGORY_PROFILE = {
    Crop.Category.CEREAL: (110, 18, 34, 500, 1200, 5.8, 8.0, 100, 50, 60, 550),
    Crop.Category.PULSE: (95, 15, 32, 300, 900, 6.0, 8.0, 25, 50, 40, 350),
    Crop.Category.OILSEED: (105, 18, 32, 350, 1000, 6.0, 7.8, 50, 40, 50, 450),
    Crop.Category.FRUIT: (220, 15, 36, 500, 1800, 5.8, 7.8, 80, 50, 80, 900),
    Crop.Category.VEGETABLE: (90, 15, 30, 350, 1100, 5.8, 7.2, 70, 45, 70, 500),
    Crop.Category.FIBER: (160, 20, 35, 500, 1300, 6.0, 8.2, 80, 40, 60, 700),
    Crop.Category.SPICE: (180, 18, 34, 600, 1600, 5.8, 7.5, 60, 40, 60, 800),
    Crop.Category.CASH: (200, 15, 32, 700, 2000, 5.5, 7.0, 80, 45, 70, 900),
    Crop.Category.OTHER: (120, 15, 35, 400, 1000, 5.8, 7.8, 60, 40, 50, 500),
}

DISEASE_LIBRARY = {
    "bacterial": {
        "description": "A bacterial infection that can reduce photosynthetic area and marketable yield.",
        "symptoms": "Small water-soaked spots that darken, may have yellow halos, and can merge into larger lesions.",
        "prevention": "Use clean seed or transplants, rotate away from susceptible crops, avoid overhead irrigation, and sanitize tools.",
        "treatment": "Remove severely affected material. Confirm the pathogen locally before using copper or other approved bactericides.",
        "severity": DiseaseInfo.Severity.MODERATE,
    },
    "early blight": {
        "description": "A fungal disease that commonly starts on older leaves and can spread upward through the canopy.",
        "symptoms": "Brown lesions with concentric rings, often surrounded by yellow tissue; lower leaves are usually affected first.",
        "prevention": "Rotate crops, stake or prune for airflow, remove infected debris, mulch the soil surface, and avoid prolonged leaf wetness.",
        "treatment": "Remove badly affected leaves and consult local extension guidance for an approved fungicide program.",
        "severity": DiseaseInfo.Severity.MODERATE,
    },
    "late blight": {
        "description": "A fast-spreading disease that can cause rapid collapse of foliage and destroy fruit or tubers.",
        "symptoms": "Irregular water-soaked lesions, pale green to brown tissue, white fuzzy growth in humid conditions, and rapid spread.",
        "prevention": "Use resistant varieties, ensure airflow, avoid overhead irrigation, destroy volunteer plants, and monitor during cool wet weather.",
        "treatment": "Act quickly with local extension advice. Remove affected plants and use approved protective fungicides where appropriate.",
        "severity": DiseaseInfo.Severity.HIGH,
    },
    "leaf mold": {
        "description": "A humidity-driven fungal disease that is especially common in protected cultivation.",
        "symptoms": "Pale yellow patches on the upper leaf surface with olive-green to gray mold on the underside.",
        "prevention": "Increase ventilation, reduce leaf wetness, avoid overcrowding, and remove affected leaves.",
        "treatment": "Improve airflow and humidity control; confirm an approved fungicide or biological control with a local expert.",
        "severity": DiseaseInfo.Severity.MODERATE,
    },
    "septoria": {
        "description": "A fungal leaf-spot disease that spreads through rain splash and contaminated debris.",
        "symptoms": "Small circular spots with dark margins and lighter centers; severe infections cause leaf yellowing and drop.",
        "prevention": "Rotate crops, remove debris, mulch, avoid overhead irrigation, and maintain adequate plant spacing.",
        "treatment": "Remove infected leaves and consult local guidance for an appropriate fungicide program.",
        "severity": DiseaseInfo.Severity.MODERATE,
    },
    "spider mite": {
        "description": "A piercing-sucking pest that removes plant sap and can thrive in hot, dry conditions.",
        "symptoms": "Fine stippling, bronzing, webbing, and gradual leaf yellowing. Mites are often visible on leaf undersides.",
        "prevention": "Monitor undersides, maintain plant vigor, conserve natural enemies, and avoid excessive nitrogen.",
        "treatment": "Use a hand lens to confirm mites. Consider miticidal soap or an approved acaricide based on local guidance.",
        "severity": DiseaseInfo.Severity.MODERATE,
    },
    "target spot": {
        "description": "A fungal leaf disease that produces target-like lesions and can reduce fruit quality.",
        "symptoms": "Brown spots with concentric rings, often on older leaves; heavy infection can defoliate plants.",
        "prevention": "Improve airflow, rotate crops, remove infected debris, and avoid overhead irrigation.",
        "treatment": "Remove affected foliage and confirm an approved fungicide program with a local agronomist.",
        "severity": DiseaseInfo.Severity.MODERATE,
    },
    "yellow leaf curl": {
        "description": "A viral disease spread by whiteflies that can severely stunt growth and reduce yield.",
        "symptoms": "Upward curling, yellowing, distorted leaves, stunted growth, and reduced flowering or fruit set.",
        "prevention": "Use resistant varieties, manage whiteflies, use clean transplants, and remove infected plants early.",
        "treatment": "There is no direct cure for the virus. Manage the vector and remove infected plants to reduce spread.",
        "severity": DiseaseInfo.Severity.HIGH,
    },
    "mosaic": {
        "description": "A viral disease that causes mottled foliage and can reduce plant vigor and fruit quality.",
        "symptoms": "Light and dark green mosaic patterns, distortion, stunting, and poor fruit development.",
        "prevention": "Use clean seed, control weeds and vectors, sanitize tools, and remove infected plants.",
        "treatment": "There is no direct cure. Remove infected plants and follow local guidance for vector management.",
        "severity": DiseaseInfo.Severity.HIGH,
    },
}

HEALTHY_DETAILS = {
    "description": "The benchmark classifier did not identify a disease class for this leaf image.",
    "symptoms": "No clear disease symptom was identified by the model. Visual inspection is still recommended.",
    "prevention": "Continue scouting, maintain crop hygiene, avoid unnecessary pesticide use, and keep records of field observations.",
    "treatment": "No treatment is indicated by this screening result. Confirm any concerns with a local agricultural extension officer.",
    "severity": DiseaseInfo.Severity.LOW,
}


def _split_label(label):
    if "___" in label:
        crop_part, disease_part = label.split("___", 1)
    else:
        parts = label.split("_")
        crop_part, disease_part = parts[0], "_".join(parts[1:]) or label
    crop_name = crop_part.replace("__", " ").replace("_", " ").strip()
    disease_name = disease_part.replace("__", " ").replace("_", " ").strip()
    if crop_name.lower() == "pepper":
        crop_name = "Pepper (bell)"
    return crop_name, disease_name


def _disease_details(disease_name, is_healthy):
    if is_healthy:
        return HEALTHY_DETAILS
    lower = disease_name.lower()
    for keyword, details in DISEASE_LIBRARY.items():
        if keyword in lower:
            return details
    return {
        "description": "A plant-health condition identified by the benchmark image classifier.",
        "symptoms": "Inspect the leaf and surrounding plants for lesions, discoloration, pests, or abnormal growth.",
        "prevention": "Use clean planting material, rotate crops, maintain airflow, and avoid unnecessary leaf wetness.",
        "treatment": "Confirm the diagnosis with a local agricultural extension officer or plant clinic before applying pesticides.",
        "severity": DiseaseInfo.Severity.UNKNOWN,
    }


class Command(BaseCommand):
    help = "Seed demo users, crops, farms, disease guidance, field records, and sample predictions."

    def add_arguments(self, parser):
        parser.add_argument("--password", default=DEMO_PASSWORD, help="Password assigned to newly created demo users.")

    def handle(self, *args, **options):
        password = options["password"]
        users = self._seed_users(password)
        crops = self._seed_crops()
        profile = self._seed_farmer_profile(users["FARMER"])
        farm = self._seed_farm(profile)
        self._seed_crop_history(farm, crops)
        soil_test = self._seed_soil(farm, users["FARMER"])
        self._seed_finances(farm, crops, users["FARMER"])
        self._seed_field_records(farm, crops, users["FARMER"])
        self._seed_disease_info()
        self._seed_notifications(users)
        self._seed_sample_outputs(farm, crops, soil_test, users["FARMER"])
        self.stdout.write(self.style.SUCCESS("Demo data seeded successfully."))
        self.stdout.write(f"Demo login: farmer / {password}")
        self.stdout.write(f"Admin login: superadmin / {password}")

    def _seed_users(self, password):
        created_users = {}
        for username, email, first_name, last_name, role in USERS:
            user, created = User.objects.get_or_create(
                username=username,
                defaults={"email": email},
            )
            user.email = email
            user.first_name = first_name
            user.last_name = last_name
            user.role = role
            user.is_verified = True
            user.is_active = True
            user.is_staff = role in {User.Role.SUPER_ADMIN, User.Role.AGRICULTURAL_ADMIN}
            user.is_superuser = role == User.Role.SUPER_ADMIN
            if created:
                user.set_password(password)
            user.save()
            created_users[role] = user
            state = "Created" if created else "Updated"
            self.stdout.write(f"{state} {role.lower()} user: {username}")
        return created_users

    def _seed_crops(self):
        crops = {}
        for name, scientific_name, category, season in CROP_DATA:
            duration, temp_min, temp_max, rain_min, rain_max, ph_min, ph_max, n, p, k, water = CATEGORY_PROFILE[category]
            crop, _ = Crop.objects.update_or_create(
                name=name,
                defaults={
                    "scientific_name": scientific_name,
                    "category": category,
                    "season": season,
                    "duration_days": duration,
                    "ideal_temperature_min": temp_min,
                    "ideal_temperature_max": temp_max,
                    "ideal_rainfall_min": rain_min,
                    "ideal_rainfall_max": rain_max,
                    "ideal_ph_min": ph_min,
                    "ideal_ph_max": ph_max,
                    "nitrogen_requirement": n,
                    "phosphorus_requirement": p,
                    "potassium_requirement": k,
                    "water_requirement_mm": water,
                    "description": f"{name} reference profile used for demonstration and decision support.",
                    "is_active": True,
                },
            )
            crops[name] = crop
        self.stdout.write(f"Seeded {len(crops)} crop profiles.")
        return crops

    def _seed_farmer_profile(self, user):
        profile, _ = FarmerProfile.objects.update_or_create(
            user=user,
            defaults={
                "full_name": "Suresh Kumar",
                "gender": FarmerProfile.Gender.MALE,
                "phone": "+91-98765-43210",
                "village": "Ozar",
                "district": "Nashik",
                "state": "Maharashtra",
                "country": "India",
                "address": "Plot 14, Ozar Village, Nashik",
                "experience_years": 12,
                "primary_crop": "Tomato",
                "bio": "Demo farmer profile for the AgriVision AI reference deployment.",
                "is_verified": True,
            },
        )
        return profile

    def _seed_farm(self, profile):
        farm, _ = Farm.objects.update_or_create(
            owner=profile,
            name="Green Valley Farm",
            defaults={
                "location_name": "Ozar, Nashik, Maharashtra",
                "latitude": 20.1046,
                "longitude": 73.9267,
                "area_hectares": 3.5,
                "soil_type": Farm.SoilType.BLACK,
                "irrigation_type": Farm.IrrigationType.DRIP,
                "water_source": "Farm pond and borewell",
                "ownership_type": Farm.OwnershipType.OWNED,
                "established_date": date(2018, 6, 1),
                "notes": "Demo farm used for API and dashboard walkthroughs.",
            },
        )
        return farm

    def _seed_crop_history(self, farm, crops):
        records = [
            ("Tomato", "Kharif", 2023, 1.2, 18.4, 22.1),
            ("Maize", "Kharif", 2024, 1.5, 5.8, 8.7),
            ("Rice", "Kharif", 2025, 0.8, 4.1, 3.3),
        ]
        for crop_name, season, year, area, yield_amount, production in records:
            CropHistory.objects.update_or_create(
                farm=farm,
                crop=crops[crop_name],
                season=season,
                year=year,
                defaults={
                    "area_hectares": area,
                    "yield_amount": yield_amount,
                    "production_amount": production,
                    "notes": "Seeded demonstration crop history.",
                },
            )

    def _seed_soil(self, farm, user):
        values = {
            "soil_ph": 6.8,
            "nitrogen": 62.0,
            "phosphorus": 38.0,
            "potassium": 70.0,
            "organic_carbon": 0.68,
            "moisture_percent": 42.0,
            "electrical_conductivity": 0.42,
        }
        assessment = assess_soil(
            values["soil_ph"],
            values["nitrogen"],
            values["phosphorus"],
            values["potassium"],
            values["organic_carbon"],
        )
        soil_test, _ = SoilTest.objects.update_or_create(
            farm=farm,
            sampled_on=date(2025, 6, 15),
            defaults={
                "user": user,
                "source": SoilTest.Source.LAB_CONFIRMED,
                "lab_name": "Nashik Soil Testing Laboratory",
                "notes": "Seeded demonstration laboratory report.",
                "assessment": assessment,
                "fertilizer_support": fertilizer_support(assessment, farm.area_hectares),
                **values,
            },
        )
        return soil_test

    def _seed_finances(self, farm, crops, user):
        expenses = [
            ("SEED", 12500, date(2025, 6, 5), "Tomato hybrid seed", "Local seed supplier"),
            ("FERTILIZER", 18400, date(2025, 6, 20), "Basal fertilizer", "Krishi Agro Centre"),
            ("IRRIGATION", 7200, date(2025, 7, 2), "Drip maintenance", "Nashik Irrigation Services"),
            ("LABOR", 26000, date(2025, 8, 12), "Weeding and staking", "Farm labor team"),
        ]
        for category, amount, expense_date, description, vendor in expenses:
            Expense.objects.update_or_create(
                user=user,
                farm=farm,
                description=description,
                expense_date=expense_date,
                defaults={
                    "crop": crops["Tomato"],
                    "category": category,
                    "season": "Kharif 2025",
                    "amount": amount,
                    "vendor": vendor,
                },
            )
        Revenue.objects.update_or_create(
            user=user,
            farm=farm,
            revenue_date=date(2025, 9, 18),
            season="Kharif 2025",
            defaults={
                "crop": crops["Tomato"],
                "quantity": 18400,
                "unit": "kg",
                "unit_price": 22.5,
                "amount": 414000,
                "buyer": "Nashik Vegetable Market",
                "notes": "Seeded demonstration sale.",
            },
        )

    def _seed_field_records(self, farm, crops, user):
        ActualYieldRecord.objects.update_or_create(
            user=user,
            farm=farm,
            crop_name="Tomato",
            season="Kharif",
            year=2024,
            defaults={
                "crop": crops["Tomato"],
                "area_hectares": 1.2,
                "actual_yield": 17.8,
                "unit": "tonnes/hectare",
                "notes": "Seeded historical yield used for demonstration.",
            },
        )
        WaterUsage.objects.update_or_create(
            user=user,
            farm=farm,
            usage_date=date(2025, 8, 15),
            defaults={"liters": 42000, "source": "Drip irrigation", "notes": "Seeded demonstration water-use record."},
        )
        FertilizerApplication.objects.update_or_create(
            user=user,
            farm=farm,
            product_name="NPK 19:19:19",
            applied_on=date(2025, 7, 10),
            defaults={
                "crop": crops["Tomato"],
                "quantity_kg": 45,
                "notes": "Seeded demonstration application record.",
            },
        )

    def _seed_disease_info(self):
        manifest_path = Path(settings.ML_ARTIFACTS_DIR) / "manifest.json"
        if not manifest_path.exists():
            self.stdout.write(self.style.WARNING("Model manifest not found; skipped disease-info seeding."))
            return
        with manifest_path.open("r", encoding="utf-8") as handle:
            manifest = json.load(handle)
        labels = manifest.get("DISEASE_DETECTION", {}).get("classes", [])
        for label in labels:
            crop_name, disease_name = _split_label(label)
            is_healthy = "healthy" in disease_name.lower()
            details = _disease_details(disease_name, is_healthy)
            DiseaseInfo.objects.update_or_create(
                label=label,
                defaults={
                    "crop_name": crop_name,
                    "disease_name": "Healthy" if is_healthy else disease_name,
                    "is_healthy": is_healthy,
                    "description": details["description"],
                    "symptoms": details["symptoms"],
                    "prevention": details["prevention"],
                    "treatment": details["treatment"],
                    "severity": details["severity"],
                    "source_reference": "PlantVillage benchmark dataset and general integrated pest-management guidance.",
                },
            )
        self.stdout.write(f"Seeded {len(labels)} disease-information records.")

    def _seed_notifications(self, users):
        notifications = [
            ("Welcome to AgriVision AI", "Your demo workspace is ready. Review the farm dashboard and prediction tools.", "INFO"),
            ("Weather sample mode", "Weather records are generated in sample mode until a provider API key is configured.", "SYSTEM"),
            ("Soil-test reminder", "The latest demo soil test is more than six months old. Collect a fresh sample before the next season.", "ALERT"),
        ]
        for user in users.values():
            for title, message, notification_type in notifications:
                Notification.objects.update_or_create(
                    user=user,
                    title=title,
                    defaults={
                        "message": message,
                        "notification_type": notification_type,
                        "action_url": "/dashboard",
                    },
                )

    def _seed_sample_outputs(self, farm, crops, soil_test, user):
        from apps.crop_recommendation.models import CropRecommendation
        from apps.crop_recommendation.services import recommend_crop
        from apps.fertilizer.models import FertilizerRecommendation
        from apps.fertilizer.services import recommend_fertilizer
        from apps.irrigation.models import IrrigationRecommendation
        from apps.irrigation.services import recommend_irrigation
        from apps.weather.models import WeatherSnapshot
        from apps.weather.services import fetch_weather
        from apps.yield_prediction.models import YieldPrediction
        from apps.yield_prediction.services import predict_yield

        try:
            if not CropRecommendation.objects.filter(user=user).exists():
                recommend_crop(
                    user,
                    {
                        "nitrogen": 80,
                        "phosphorus": 42,
                        "potassium": 65,
                        "temperature": 26,
                        "humidity": 72,
                        "soil_ph": 6.7,
                        "rainfall": 180,
                    },
                    farm=farm,
                )
        except Exception as exc:
            self.stdout.write(self.style.WARNING(f"Skipped crop-recommendation sample: {exc}"))

        try:
            if not YieldPrediction.objects.filter(user=user).exists():
                predict_yield(
                    user,
                    {
                        "crop_name": "Tomato",
                        "season": "Kharif",
                        "state": "Maharashtra",
                        "year": 2026,
                        "area_hectares": 3.5,
                        "rainfall": 820,
                        "temperature": 27,
                        "humidity": 71,
                        "nitrogen": 62,
                        "phosphorus": 38,
                        "potassium": 70,
                        "soil_ph": 6.8,
                        "fertilizer": 120,
                        "pesticide": 8,
                        "historical_yield": 17.8,
                    },
                    farm=farm,
                    crop=crops["Tomato"],
                )
        except Exception as exc:
            self.stdout.write(self.style.WARNING(f"Skipped yield-prediction sample: {exc}"))

        try:
            if not WeatherSnapshot.objects.filter(farm=farm).exists():
                fetch_weather(user, farm)
        except Exception as exc:
            self.stdout.write(self.style.WARNING(f"Skipped weather sample: {exc}"))

        try:
            if not IrrigationRecommendation.objects.filter(farm=farm).exists():
                recommend_irrigation(
                    user,
                    {
                        "crop_stage": "flowering",
                        "soil_moisture_percent": 38,
                        "temperature_c": 29,
                        "rainfall_mm": 2,
                        "area_hectares": 3.5,
                    },
                    farm=farm,
                    crop=crops["Tomato"],
                )
        except Exception as exc:
            self.stdout.write(self.style.WARNING(f"Skipped irrigation sample: {exc}"))

        try:
            if not FertilizerRecommendation.objects.filter(farm=farm).exists():
                recommend_fertilizer(
                    user,
                    {
                        "nitrogen": soil_test.nitrogen,
                        "phosphorus": soil_test.phosphorus,
                        "potassium": soil_test.potassium,
                        "soil_ph": soil_test.soil_ph,
                        "organic_carbon": soil_test.organic_carbon,
                        "area_hectares": 3.5,
                    },
                    farm,
                    crop=crops["Tomato"],
                    soil_test=soil_test,
                )
        except Exception as exc:
            self.stdout.write(self.style.WARNING(f"Skipped fertilizer sample: {exc}"))
