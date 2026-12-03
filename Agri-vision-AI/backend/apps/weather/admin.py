from django.contrib import admin

from apps.weather.models import WeatherSnapshot


@admin.register(WeatherSnapshot)
class WeatherSnapshotAdmin(admin.ModelAdmin):
    list_display = ("farm", "source", "is_sample_data", "temperature_c", "rainfall_mm", "fetched_at")
    list_filter = ("is_sample_data", "source")
    search_fields = ("farm__name", "condition")
