import re


_CAR_NAME_PATTERNS = (
    r"(?<!\w)ô\s+tô(?!\w)",
    r"(?<!\w)o\s+to(?!\w)",
    r"(?<!\w)oto(?!\w)",
    r"(?<!\w)xe\s+hơi(?!\w)",
    r"(?<!\w)(?:suv|sedan|vios|mazda|civic|toyota|hyundai|kia|mercedes|bmw)(?!\w)",
    r"(?<!\w)[457]\s+chỗ(?!\w)",
    r"(?<!\w)vinfast\s+vf(?!\w)",
)


def detect_vehicle_subtype(asset_name: str) -> str:
    normalized_name = str(asset_name).lower()
    if any(re.search(pattern, normalized_name) for pattern in _CAR_NAME_PATTERNS):
        return "car"
    return "motorbike"
