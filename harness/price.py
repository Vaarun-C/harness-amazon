USD_TO_RMB = 7.2
MAX_ASP = 3000
MAX_KG = 2


def chargeable_kg(weight_kg, dims):
    sides = [(dims or {}).get(k) for k in ("length", "width", "height")]
    volumetric = sides[0] * sides[1] * sides[2] / 5000 if all(sides) else 0
    return max(weight_kg or 0, volumetric)


def asp(usd, kg):
    sv = (21.87 * usd * USD_TO_RMB + 1698 * kg + 97) * 1.2441
    margin = 100 if sv < 500 else 70
    return round((sv + margin) * 1.25)


def viable(variant):
    variant["kg"] = round(chargeable_kg(variant.get("weight_kg"), variant.get("dimensions")), 3)
    if not variant["kg"]:
        return False, "no weight"
    variant["asp"] = asp(variant["price"]["amount"], variant["kg"])
    if variant["asp"] >= MAX_ASP:
        return False, "asp>=3000"
    if variant["kg"] >= MAX_KG:
        return False, "kg>=2"
    return True, ""
