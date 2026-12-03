def nutrient_status(value, low, high):
    if value is None:
        return "unknown"
    if value < low:
        return "low"
    if value < high:
        return "medium"
    return "high"


def assess_soil(soil_ph, nitrogen, phosphorus, potassium, organic_carbon=None):
    if soil_ph < 5.5:
        ph_status = "strongly acidic"
        ph_note = "Lime may be needed. Confirm lime rate with a laboratory recommendation."
    elif soil_ph < 6.5:
        ph_status = "slightly acidic"
        ph_note = "Suitable for many crops, but monitor acid-loving and sensitive crops separately."
    elif soil_ph <= 7.5:
        ph_status = "neutral"
        ph_note = "pH is in a generally favorable range for most field crops."
    elif soil_ph <= 8.5:
        ph_status = "alkaline"
        ph_note = "Micronutrient availability may decline. Avoid unnecessary lime and add organic matter."
    else:
        ph_status = "strongly alkaline"
        ph_note = "Correct with expert guidance; high pH can reduce phosphorus and micronutrient availability."
    nutrients = {
        "nitrogen": {
            "value": nitrogen,
            "status": nutrient_status(nitrogen, 40, 80),
            "guidance": "Split nitrogen applications and avoid applying before heavy rain.",
        },
        "phosphorus": {
            "value": phosphorus,
            "status": nutrient_status(phosphorus, 20, 50),
            "guidance": "Place phosphorus near the root zone rather than broadcasting on eroded slopes.",
        },
        "potassium": {
            "value": potassium,
            "status": nutrient_status(potassium, 30, 80),
            "guidance": "Potassium demand rises during fruiting and grain filling.",
        },
    }
    findings = []
    for name, item in nutrients.items():
        if item["status"] == "low":
            findings.append(f"{name.capitalize()} is low in this sample.")
        elif item["status"] == "high":
            findings.append(f"{name.capitalize()} is high; avoid unnecessary {name} fertilizer.")
    if ph_status in {"strongly acidic", "strongly alkaline"}:
        findings.append(f"Soil reaction is {ph_status} and needs attention.")
    score = 100
    score -= abs(soil_ph - 6.8) * 12
    score -= max(0, 40 - nitrogen) * 0.15
    score -= max(0, 20 - phosphorus) * 0.25
    score -= max(0, 30 - potassium) * 0.18
    if organic_carbon is not None:
        score += min(float(organic_carbon), 2.0) * 4
    return {
        "overall_score": round(min(max(score, 0), 100), 1),
        "ph": {"value": soil_ph, "status": ph_status, "guidance": ph_note},
        "nutrients": nutrients,
        "organic_carbon": {
            "value": organic_carbon,
            "status": nutrient_status(organic_carbon, 0.5, 1.0) if organic_carbon is not None else "unknown",
            "guidance": "Maintain organic matter with crop residues, compost, and diversified rotations.",
        },
        "findings": findings,
        "disclaimer": "This is a rule-based screening aid. Units and thresholds vary by laboratory method. Confirm all fertilizer, lime, and amendment decisions with an accredited soil laboratory or local extension service.",
    }


def fertilizer_support(assessment, area_hectares):
    area = float(area_hectares)
    deficits = {}
    for nutrient, target in {"nitrogen": 80, "phosphorus": 40, "potassium": 80}.items():
        value = float(assessment["nutrients"][nutrient]["value"])
        deficits[nutrient] = round(max(target - value, 0) * area, 2)
    return {
        "method": "illustrative_nutrient_balance",
        "nutrient_deficit_units": deficits,
        "note": "Deficits are expressed in the same units as the submitted soil test and are illustrative only. Do not convert these values to fertilizer bags without local calibration.",
    }
