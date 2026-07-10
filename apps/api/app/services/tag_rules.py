"""Editable keyword rules for conservative descriptive tag suggestions."""

COUNTRY_TAG_RULES: dict[str, list[str]] = {
    "russia": ["russia", "russian", "moscow", "kremlin"],
    "ukraine": ["ukraine", "ukrainian", "kyiv", "kiev"],
    "china": ["china", "chinese", "beijing"],
    "iran": ["iran", "iranian", "tehran"],
    "syria": ["syria", "syrian", "damascus"],
}

REGION_TAG_RULES: dict[str, list[str]] = {
    "eastern europe": ["eastern europe", "black sea", "baltic"],
    "middle east": ["middle east", "levant", "gulf states"],
    "indo-pacific": ["indo-pacific", "south china sea", "taiwan strait"],
}

TOPIC_TAG_RULES: dict[str, list[str]] = {
    "cyber": ["cyber", "malware", "ransomware", "phishing", "ddos", "botnet"],
    "energy": ["energy", "infrastructure", "grid", "power plant", "pipeline"],
    "sanctions": ["sanctions", "sanctioned", "asset freeze", "export control"],
    "terrorism": ["terrorism", "terrorist", "insurgency", "al-qaeda", "isis", "isil"],
    "media/influence": [
        "media",
        "journalism",
        "propaganda",
        "information operations",
        "disinformation",
    ],
    "government": ["government", "ministry", "official statement", "parliament"],
    "security": ["security", "military", "defense", "intelligence", "conflict"],
}

ORGANIZATION_TAG_RULES: dict[str, list[str]] = {
    "nato": ["nato", "north atlantic treaty organization"],
    "un": ["united nations", "security council"],
    "eu": ["european union", "european commission"],
}

TAG_RULES: dict[str, list[str]] = {
    **COUNTRY_TAG_RULES,
    **REGION_TAG_RULES,
    **TOPIC_TAG_RULES,
    **ORGANIZATION_TAG_RULES,
}

COUNTRY_TO_REGION: dict[str, str] = {
    "russia": "Eastern Europe",
    "ukraine": "Eastern Europe",
    "iran": "Middle East",
    "syria": "Middle East",
    "china": "Indo-Pacific",
}
