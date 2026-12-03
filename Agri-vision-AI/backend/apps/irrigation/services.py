from datetime import timedelta

from django.utils import timezone

from apps.irrigation.models import IrrigationRecommendation

STAGE_COEFFICIENTS = {
    "initial": 0.6,
    "development": 0.8,
    "vegetative": 0.9,
    "flowering": 1.05,
    "mid": 1.05,
    "grain filling": 1.0,
    "maturity": 0.8,
    "late": 0.85,
}


def coefficient_for_stage(stage):
    value = (stage or "").strip().lower()
    for key, coefficient in STAGE_COEFFICIENTS.items():
        if key in value:
            return coefficient
    return 0.9


def recommend_irrigation(user, payload, farm=None, crop=None):
    area = float(payload.get("area_hectares") or (farm.area_hectares if farm else 1.0))
    et0 = float(payload.get("reference_et0_mm_day") or max(2.0, min(7.5, 0.16 * payload["temperature_c"])))
    kc = float(payload.get("crop_coefficient") or coefficient_for_stage(payload.get("crop_stage")))
    crop_requirement = et0 * kc
    effective_rain = min(float(payload["rainfall_mm"]) * 0.8, crop_requirement)
    moisture = float(payload["soil_moisture_percent"])
    if moisture >= 70:
        moisture_factor = 0.0
    elif moisture >= 50:
        moisture_factor = 0.35
    elif moisture >= 30:
        moisture_factor = 0.7
    else:
        moisture_factor = 1.0
    net_mm = max(crop_requirement - effective_rain, 0.0) * moisture_factor
    liters_per_hectare = net_mm * 10000
    total_liters = liters_per_hectare * area
    if net_mm >= 20:
        frequency = 1
    elif net_mm >= 10:
        frequency = 2
    else:
        frequency = 3
    schedule = []
    today = timezone.localdate()
    for offset in range(0, 7, frequency):
        day = today + timedelta(days=offset)
        schedule.append(
            {
                "date": day.isoformat(),
                "liters": round(total_liters, 1),
                "millimeters": round(net_mm, 2),
                "note": "Apply early morning or late afternoon to reduce evaporation.",
            }
        )
    if net_mm == 0:
        notes = (
            "No irrigation is recommended from this screening calculation because soil moisture is adequate "
            "or effective rainfall covers the estimated crop demand. Check the root zone again tomorrow."
        )
    else:
        notes = (
            f"Estimated net requirement is {net_mm:.1f} mm over {area:.2f} hectares. "
            "This is a rule-based water-balance screening using FAO-56 concepts, not a live sensor or pump-control system. "
            "Verify with a rain gauge, soil-moisture probe, or local extension guidance before irrigating."
        )
    recommendation = IrrigationRecommendation.objects.create(
        user=user,
        farm=farm,
        crop=crop,
        crop_stage=payload.get("crop_stage", ""),
        soil_moisture_percent=moisture,
        temperature_c=payload["temperature_c"],
        rainfall_mm=payload["rainfall_mm"],
        area_hectares=area,
        reference_et0_mm_day=round(et0, 4),
        crop_coefficient=round(kc, 4),
        net_water_requirement_mm=round(net_mm, 4),
        recommended_total_liters=round(total_liters, 2),
        recommended_liters_per_hectare=round(liters_per_hectare, 2),
        frequency_days=frequency,
        schedule=schedule,
        notes=notes,
    )
    return recommendation
