import random
from data import RISK_SCENARIOS  # Đổi tên module nếu file trong thư mục data của bạn tên khác

RISK_TYPE_OPTIONS = [
    "Rủi ro tài sản của chính mình",
    "Rủi ro trách nhiệm dân sự đối với bên thứ ba",
    "Đồng thời phát sinh cả hai loại tổn thất",
]

def _norm_group(group_name: str) -> str:
    """Chuẩn hóa tên nhóm tài sản giữa Round 1 và dữ liệu RISK_SCENARIOS."""
    g = str(group_name).strip().lower()
    if any(k in g for k in ["phương tiện", "xe", "vehicle"]):
        return "Phương tiện"
    if any(k in g for k in ["điện tử", "công nghệ", "electronics"]):
        return "Thiết bị điện tử"
    if any(k in g for k in ["nhà", "bất động sản", "tài sản", "property"]):
        return "Bất động sản"
    return str(group_name).strip()

def _flatten_scenarios(raw_scenarios) -> list:
    """Chuẩn hóa RISK_SCENARIOS về dạng list các dict bất kể data.py lưu dạng list hay dict theo nhóm."""
    if isinstance(raw_scenarios, list):
        return [item for item in raw_scenarios if isinstance(item, dict)]
    if isinstance(raw_scenarios, dict):
        flattened = []
        for group_key, items in raw_scenarios.items():
            if isinstance(items, list):
                for item in items:
                    if isinstance(item, dict):
                        sc = item.copy()
                        sc.setdefault("group", group_key)
                        flattened.append(sc)
            elif isinstance(items, dict):
                sc = items.copy()
                sc.setdefault("id", group_key)
                flattened.append(sc)
        return flattened
    return []


def get_scenarios_for_assets(assets: list, max_scenarios: int = 4) -> list:
    """Luôn tạo đủ max_scenarios (mặc định 4) tình huống gắn đúng với danh sách tài sản của người chơi."""
    all_scenarios = _flatten_scenarios(RISK_SCENARIOS)
    if not all_scenarios:
        return []

    # Nếu chưa có tài sản thì dùng tài sản mặc định
    working_assets = assets if assets else [{"name": "Tài sản cá nhân", "group": "Thiết bị điện tử"}]

    # Tạo kho ứng viên (cặp tài sản + tình huống phù hợp)
    pool = []
    for a_idx, asset in enumerate(working_assets):
        asset_name = asset.get("name", "Tài sản")
        asset_lower = asset_name.lower()
        target_group = _norm_group(asset.get("group", asset.get("category", "")))

        matched = [
            sc for sc in all_scenarios
            if _norm_group(sc.get("group", "")) == target_group and (
                not sc.get("keywords") or any(kw.lower() in asset_lower for kw in sc["keywords"])
            )
        ]
        if not matched:
            matched = [
                sc for sc in all_scenarios
                if _norm_group(sc.get("group", "")) == target_group and not sc.get("keywords")
            ]
        for sc in matched:
            pool.append((a_idx, asset_name, sc))

    # Dự phòng nếu vẫn ít hơn max_scenarios: bổ sung tình huống nhóm khác gắn với tài sản đầu tiên
    if len(pool) < max_scenarios:
        fallback_name = working_assets[0].get("name", "Tài sản")
        existing_ids = {item[2].get("id") for item in pool}
        for sc in all_scenarios:
            if sc.get("id") not in existing_ids:
                pool.append((0, fallback_name, sc))

    # Chọn ngẫu nhiên không trùng lặp tối đa max_scenarios tình huống
    random.shuffle(pool)
    selected_scenarios = []
    used_pairs = set()

    for idx, (a_idx, asset_name, sc) in enumerate(pool):
        pair_key = (a_idx, sc.get("id"))
        if pair_key in used_pairs:
            continue
        used_pairs.add(pair_key)

        chosen = sc.copy()
        chosen["instance_id"] = f"{chosen.get('id', 'SC')}_{a_idx}_{idx}"
        chosen["related_asset"] = asset_name
        if "title" in chosen and isinstance(chosen["title"], str):
            chosen["title"] = chosen["title"].format(asset=asset_name)
        if "description" in chosen and isinstance(chosen["description"], str):
            chosen["description"] = chosen["description"].format(asset=asset_name)
        selected_scenarios.append(chosen)

        if len(selected_scenarios) == max_scenarios:
            break

    return selected_scenarios


def evaluate_round_2(scenarios: list, user_answers: dict) -> dict:
    """Chấm điểm Round 2 (2 điểm cho mỗi tình huống xác định đúng loại rủi ro)."""
    total_score = 0
    max_score = len(scenarios) * 2
    details = []

    for idx, sc in enumerate(scenarios):
        key_id = sc.get("instance_id", f"{sc.get('id', 'SC')}_{idx}")
        user_choice = user_answers.get(key_id, "")
        correct_type = (
            sc.get("correct_type")
            or sc.get("answer")
            or sc.get("risk_type")
            or sc.get("type")
            or ""
        )
        is_correct = (user_choice == correct_type) and bool(correct_type)
        item_score = 2 if is_correct else 0
        total_score += item_score

        asset_label = sc.get("related_asset", "Tài sản")
        title_label = sc.get("title") or f"Tình huống {idx + 1} ({asset_label})"

        details.append({
            "id": key_id,
            "title": title_label,
            "related_asset": asset_label,
            "description": sc.get("description") or sc.get("context", ""),
            "user_choice": user_choice,
            "correct_type": correct_type,
            "is_correct": is_correct,
            "is_perfect": is_correct,
            "item_score": item_score,
            "explanation": sc.get("explanation") or sc.get("explaination", ""),
        })

    return {
        "score": total_score,
        "max_score": max_score,
        "details": details,
    }