from apps.fertilizer.models import FertilizerRecommendation

DEFAULT_TARGETS = {"nitrogen": 80.0, "phosphorus": 40.0, "potassium": 80.0}


def _status(value, target):
    if value is None:
        return "unknown"
    ratio = value / target if target else 1
    if ratio < 0.5:
        return "low"
    if ratio < 0.9:
        return "medium"
    return "high"


def recommend_fertilizer(user, payload, farm, crop=None, soil_test=None):
    area = float(payload.get("area_hectares") or farm.area_hectares)
    values = {
        "nitrogen": float(payload["nitrogen"]),
        "phosphorus": float(payload["phosphorus"]),
        "potassium": float(payload["potassium"]),
    }
    targets = {
        "nitrogen": float(getattr(crop, "nitrogen_requirement", None) or DEFAULT_TARGETS["nitrogen"]) if crop else DEFAULT_TARGETS["nitrogen"],
        "phosphorus": float(getattr(crop, "phosphorus_requirement", None) or DEFAULT_TARGETS["phosphorus"]) if crop else DEFAULT_TARGETS["phosphorus"],
        "potassium": float(getattr(crop, "potassium_requirement", None) or DEFAULT_TARGETS["potassium"]) if crop else DEFAULT_TARGETS["potassium"],
    }
    statuses = {name: _status(values[name], targets[name]) for name in values}
    deficits = {name: round(max(targets[name] - values[name], 0.0), 2) for name in values}
    deficiencies = [name for name, status in statuses.items() if status in {"low", "medium"}]
    recommendations = []
    if statuses["nitrogen"] != "high":
        recommendations.append(
            "Nitrogen: split applications across active growth stages and avoid applying immediately before heavy rain. "
            "Use urea or another locally approved nitrogen source."
        )
    if statuses["phosphorus"] != "high":
        recommendations.append(
            "Phosphorus: band or place phosphorus near the seed/root zone at planting rather than broadcasting on slopes."
        )
    if statuses["potassium"] != "high":
        recommendations.append(
            "Potassium: apply before peak fruiting or grain filling using muriate of potash unless chloride-sensitive crops require sulphate of potash."
        )
    if statuses["nitrogen"] == "high" and statuses["phosphorus"] == "high" and statuses["potassium"] == "high":
        recommendations.append("All three major nutrients are high relative to the reference targets. Avoid blanket fertilizer application.")
    ph = float(payload["soil_ph"])
    if ph < 5.5:
        recommendations.append("Soil is strongly acidic. Ask a laboratory for a lime recommendation before the next season.")
    elif ph > 8.0:
        recommendations.append("Soil is alkaline. Avoid lime, add organic matter, and confirm any acidifying amendment with an expert.")
    if payload.get("organic_carbon") is not None and float(payload["organic_carbon"]) < 0.5:
        recommendations.append("Organic carbon is low. Add compost or well-rotted manure and retain crop residues where feasible.")
    estimated = {
        "nutrient_deficits_same_units_as_soil_test": {
            "nitrogen": round(deficits["nitrogen"] * area, 2),
            "phosphorus": round(deficits["phosphorus"] * area, 2),
            "potassium": round(deficits["potassium"] * area, 2),
        },
        "area_hectares": area,
        "target_reference_values": targets,
        "method": "illustrative nutrient balance; no fertilizer blend is prescribed",
    }
    disclaimer = (
        "This is a rule-based decision-support output. Soil-test units and extraction methods vary. "
        "The nutrient deficits are not fertilizer product weights. Confirm product, rate, timing, and method with "
        "an accredited soil laboratory, licensed agronomist, or local extension service."
    )
    return FertilizerRecommendation.objects.create(
        user=user,
        farm=farm,
        crop=crop,
        soil_test=soil_test,
        nitrogen=values["nitrogen"],
        phosphorus=values["phosphorus"],
        potassium=values["potassium"],
        soil_ph=ph,
        area_hectares=area,
        deficiencies=[
            {"nutrient": name, "status": statuses[name], "current": values[name], "target": targets[name]}
            for name in values
        ],
        recommendations=recommendations,
        estimated_quantities=estimated,
        disclaimer=disclaimer,
        is_lab_confirmed=bool(soil_test and soil_test.source == soil_test.Source.LAB_CONFIRMED),
    )
