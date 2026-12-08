import os
import json

JSON_PATH = os.path.join("data", "kerala_schemes.json")

def find_eligible_schemes(age: int, income: int, ration_card: str, category: str) -> list:
    if not os.path.exists(JSON_PATH):
        return []

    with open(JSON_PATH, "r", encoding="utf-8") as f:
        schemes = json.load(f)

    eligible = []
    for scheme in schemes:
        min_age = scheme.get("min_age", 0)
        max_age = scheme.get("max_age", 120)
        max_income = scheme.get("max_annual_income", float("inf"))
        allowed_cards = scheme.get("allowed_ration_cards", [])
        allowed_categories = scheme.get("allowed_categories", [])

        if not (min_age <= age <= max_age):
            continue
        if income > max_income:
            continue
        if allowed_cards and ration_card not in allowed_cards:
            continue
        if allowed_categories and "All" not in allowed_categories and category not in allowed_categories:
            continue

        eligible.append({
            "name": scheme.get("name", "Unnamed Scheme"),
            "benefit": scheme.get("benefit", "See official portal for details."),
            "official_url": scheme.get("official_url", "https://kerala.gov.in/")
        })

    return eligible