from django.contrib import admin

from apps.soil_analysis.models import SoilTest


@admin.register(SoilTest)
class SoilTestAdmin(admin.ModelAdmin):
    list_display = ("farm", "sampled_on", "soil_ph", "nitrogen", "phosphorus", "potassium", "source")
    list_filter = ("source", "sampled_on")
    search_fields = ("farm__name", "lab_name", "notes")
