from django.contrib import admin

from apps.crops.models import Crop


@admin.register(Crop)
class CropAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "season", "ideal_ph_min", "ideal_ph_max", "is_active")
    search_fields = ("name", "scientific_name")
    list_filter = ("category", "is_active")
