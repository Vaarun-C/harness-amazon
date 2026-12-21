USD_TO_RMB = 7.2
MAX_ASP = 3000
MAX_KG = 2


def chargeable_kg(weight_kg, dims):
    if not dims:
        return weight_kg
    return max(weight_kg, dims["length"] * dims["width"] * dims["height"] / 5000)


def asp(usd, kg):
    sv = (21.87 * usd * USD_TO_RMB + 1698 * kg + 97) * 1.2441
    margin = 100 if sv < 500 else 70
    return round((sv + margin) * 1.25)


def viable(variant):
    if not variant.get("weight_kg"):
        return False, "no weight"
    variant["kg"] = round(chargeable_kg(variant["weight_kg"], variant.get("dimensions")), 3)
    variant["asp"] = asp(variant["price"]["amount"], variant["kg"])
    if variant["asp"] >= MAX_ASP:
        return False, "asp>=3000"
    if variant["kg"] >= MAX_KG:
        return False, "kg>=2"
    return True, ""
