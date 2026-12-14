import random

CLAIM_DECISION_OPTIONS = [
    "Được bảo hiểm chi trả (Sự cố thuộc phạm vi bảo vệ & đã mua gói phù hợp)",
    "Từ chối bồi thường (Chưa mua gói bảo hiểm cho tài sản này ở Round 3)",
    "Từ chối bồi thường (Thuộc điều khoản loại trừ: hao mòn, sơ suất, thiên tai không mở rộng)",
]

import re

from vehicle_utils import detect_vehicle_subtype

def _parse_deductible(raw_val, damage_amount: float) -> float:
    """Chuyển đổi mức miễn thường từ số hoặc chuỗi mô tả (VD: '10% - 20%...') sang số tiền cụ thể."""
    if isinstance(raw_val, (int, float)):
        return float(raw_val)

    text = str(raw_val).strip().lower()
    if "không khấu trừ" in text or "không áp dụng" in text:
        return 0.0

    try:
        return float(text)
    except ValueError:
        pass

    amount_match = re.search(
        r"(\d[\d.,]*)\s*(?:vnđ|vnd|đồng|đ)(?=\W|$)",
        text,
    )
    if amount_match:
        amount_text = amount_match.group(1)
        if re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+", amount_text):
            amount = float(re.sub(r"[.,]", "", amount_text))
        else:
            amount = float(amount_text.replace(",", "."))
        return round(amount / 1_000_000, 2)

    million_match = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:triệu|million)\b", text)
    if million_match:
        return round(float(million_match.group(1).replace(",", ".")), 2)

    pct_match = re.search(r"(\d+(?:[.,]\d+)?)\s*%", text)
    if pct_match:
        pct = float(pct_match.group(1).replace(",", ".")) / 100.0
        return round(damage_amount * pct, 2)

    return 0.0

# Ngân hàng sự cố thực tế theo 3 nhóm tài sản chuẩn
DISASTER_EVENTS = {
    "Phương tiện di chuyển": [
        {
            "title": "Va chạm giao thông bất ngờ tại ngã tư",
            "description": "Xe đang lưu thông đúng luật thì bị xe khác va quệt mạnh vào phần thân vỏ và đèn pha.",
            "damage_ratio": 0.25,
            "min_damage": 2.0,
            "is_covered_by_policy": True,
            "deductible_rate": 0.05,  # Khấu trừ 5% giá trị tổn thất (tối thiểu 0.5 triệu)
            "min_deductible": 0.5,
            "exclusion_reason": "",
            "explanation": "Va chạm bất ngờ ngoài ý muốn thuộc phạm vi bảo hiểm vật chất xe. Tuy nhiên, doanh nghiệp bảo hiểm áp dụng mức miễn thường/khấu trừ (5% tổn thất, tối thiểu 500.000đ) để hạn chế trục lợi."
        },
        {
            "title": "Ngập nước thủy kích do cố lái qua hầm chui ngập sâu",
            "description": "Trời mưa lớn ngập sâu, người lái cố tình khởi động lại xe khi chết máy dẫn đến cong tay biên động cơ.",
            "damage_ratio": 0.40,
            "min_damage": 5.0,
            "is_covered_by_policy": False,
            "deductible_rate": 1.0,
            "min_deductible": 0.0,
            "exclusion_reason": "Hành vi cố tình khởi động xe trong vùng ngập nước (lỗi chủ quan / không mua điều khoản bổ sung thủy kích) thuộc diện loại trừ bồi thường.",
            "explanation": "Bảo hiểm chỉ chi trả rủi ro bất ngờ, khách quan. Việc cố tình đề nổ lại xe khi ngập nước làm trầm trọng thêm tổn thất nên bị từ chối bồi thường."
        },
    ],
    "Thiết bị công nghệ và điện tử": [
        {
            "title": "Rơi vỡ màn hình & bo mạch do trượt tay bất ngờ",
            "description": "Trong lúc làm việc tại quán cà phê, người đi đường vô ý va vào bàn làm thiết bị rơi xuống nền gạch.",
            "damage_ratio": 0.35,
            "min_damage": 1.5,
            "is_covered_by_policy": True,
            "deductible_rate": 0.10,  # Khấu trừ 10% tổn thất cho thiết bị điện tử (tối thiểu 0.3 triệu)
            "min_deductible": 0.3,
            "exclusion_reason": "",
            "explanation": "Tai nạn rơi vỡ bất ngờ do tác động bên ngoài thuộc phạm vi bảo hiểm thiết bị điện tử. Người được bảo hiểm đồng chi trả 10% mức khấu trừ theo hợp đồng."
        },
        {
            "title": "Chai pin & giảm hiệu năng sau 2 năm sử dụng",
            "description": "Pin thiết bị bị phồng nhẹ và sụt dung lượng nhanh do quá trình sạc xả hàng ngày.",
            "damage_ratio": 0.12,
            "min_damage": 0.8,
            "is_covered_by_policy": False,
            "deductible_rate": 1.0,
            "min_deductible": 0.0,
            "exclusion_reason": "Hao mòn tự nhiên và xuống cấp linh kiện theo thời gian sử dụng nằm trong điều khoản loại trừ tiêu chuẩn.",
            "explanation": "Bảo hiểm không bảo vệ các tổn thất chắc chắn xảy ra do hao mòn tự nhiên (wear & tear). Người chơi phải tự chi trả 100% chi phí thay pin."
        },
    ],
    "Nhà ở và tài sản trong nhà": [
        {
            "title": "Chập điện gây cháy cục bộ khu vực bếp",
            "description": "Sự cố quá tải đường dây âm tường gây cháy tủ bếp và làm hư hại các thiết bị gia dụng xung quanh.",
            "damage_ratio": 0.20,
            "min_damage": 8.0,
            "is_covered_by_policy": True,
            "deductible_rate": 0.05,  # Khấu trừ 5% tổn thất tài sản (tối thiểu 1.0 triệu)
            "min_deductible": 1.0,
            "exclusion_reason": "",
            "explanation": "Cháy, nổ do sự cố điện bất ngờ là rủi ro cơ bản được bảo hiểm nhà tư nhân chi trả sau khi trừ mức khấu trừ quy định trên hợp đồng."
        },
        {
            "title": "Mất trộm tiền mặt & trang sức để hớ hênh không khóa cửa",
            "description": "Kẻ gian đột nhập qua cửa ban công không khóa và lấy đi tài sản có giá trị cao để trên bàn.",
            "damage_ratio": 0.15,
            "min_damage": 5.0,
            "is_covered_by_policy": False,
            "deductible_rate": 1.0,
            "min_deductible": 0.0,
            "exclusion_reason": "Mất trộm không có dấu hiệu cạy phá (do sơ suất không khóa cửa) và tiền mặt/trang sức không khai báo riêng đều bị loại trừ.",
            "explanation": "Hợp đồng bảo hiểm nhà ở chỉ bồi thường trộm cắp khi có dấu hiệu đột nhập, cạy phá bằng vũ lực và loại trừ tiền mặt/vàng bạc."
        },
    ],
}


def _norm_cat(cat: str) -> str:
    c = str(cat).strip().lower()
    if any(k in c for k in ["phương tiện", "xe", "vehicle"]):
        return "Phương tiện di chuyển"
    if any(k in c for k in ["điện tử", "công nghệ", "electronics"]):
        return "Thiết bị công nghệ và điện tử"
    if any(k in c for k in ["nhà", "tài sản", "property"]):
        return "Nhà ở và tài sản trong nhà"
    return cat


import random

CLAIM_DECISION_OPTIONS = [
    "Được bảo hiểm chi trả (Sự cố thuộc phạm vi bảo vệ & đã mua gói phù hợp)",
    "Từ chối bồi thường (Chưa mua gói bảo hiểm cho tài sản này ở Round 3)",
    "Từ chối bồi thường (Thuộc điều khoản loại trừ: hao mòn, sơ suất, thiên tai không mở rộng hoặc sai phạm vi gói)"
]


def _detect_vehicle_subtype(asset_name: str) -> str:
    return detect_vehicle_subtype(asset_name)


def _find_matching_policies(asset: dict, purchased_packages: list):
    """
    Tìm hợp đồng phù hợp nhất (Vật chất/Toàn diện) và hợp đồng cơ bản (TNDS/Essential)
    mà người chơi đã mua ở Round 3 cho tài sản gặp sự cố.
    """
    group = asset.get("group", "")
    sub_type = _detect_vehicle_subtype(asset.get("name", "")) if group == "Phương tiện di chuyển" else None

    matched_comp = None
    matched_essential = None

    for pkg in purchased_packages:
        pkg_group = pkg.get("category") or pkg.get("group", "")
        if pkg_group != group:
            continue

        # Tách biệt xe máy và ô tô
        if group == "Phương tiện di chuyển":
            pkg_sub = pkg.get("sub_type", "")
            pkg_name_lower = pkg.get("name", "").lower()
            if sub_type == "motorbike":
                if pkg_sub == "car" or ("ô tô" in pkg_name_lower and "xe máy" not in pkg_name_lower):
                    continue
            elif sub_type == "car":
                if pkg_sub == "motorbike" or ("xe máy" in pkg_name_lower and "ô tô" not in pkg_name_lower):
                    continue

        tier = (pkg.get("tier") or "").lower()
        protection = str(pkg.get("target_protection", "")).lower()
        if (
            tier in ("comprehensive", "toàn diện", "tự nguyện")
            or "tài sản bản thân" in protection
        ):
            matched_comp = pkg
        else:
            matched_essential = pkg

    return matched_comp, matched_essential


def generate_disaster_event(
    assets: list,
    purchased_packages: list,
    target_asset: dict | None = None,
) -> dict:
    """Sinh sự cố thực tế dựa trên tài sản người chơi đã khai báo và đối chiếu hợp đồng Round 3."""
    if target_asset is None:
        target_asset = random.choice(assets) if assets else {
            "group": "Phương tiện di chuyển",
            "name": "xe máy",
            "value": 34.0
        }

    group = target_asset.get("group", "Phương tiện di chuyển")
    asset_name = target_asset.get("name", "Tài sản")
    asset_value = float(target_asset.get("value", 30.0))

    # Kịch bản sự cố thiệt hại vật chất trực tiếp của tài sản
    if group == "Phương tiện di chuyển":
        title = "Va chạm giao thông bất ngờ tại ngã tư"
        description = "Xe đang lưu thông đúng luật thì bị xe khác va quệt mạnh vào phần thân vỏ và đèn pha."
        damage_amount = round(min(asset_value * 0.25, 15.0), 2)
    elif group == "Thiết bị công nghệ và điện tử":
        title = "Rơi vỡ màn hình khi di chuyển"
        description = "Thiết bị vô tình tuột tay rơi xuống nền cứng làm nứt vỡ toàn bộ cụm màn hình hiển thị và cảm ứng."
        damage_amount = round(min(asset_value * 0.30, 8.0), 2)
    else:
        title = "Chập điện gây cháy cục bộ khu vực bếp"
        description = "Sự cố chập mạch thiết bị điện gây cháy lan làm hư hỏng tủ bếp và một số đồ gia dụng trong nhà."
        damage_amount = round(min(asset_value * 0.10, 50.0), 2)

    matched_comp, matched_essential = _find_matching_policies(target_asset, purchased_packages)

    if matched_comp:
        policy_name = matched_comp["name"]
        deductible = _parse_deductible(
            matched_comp.get("deductible", 0.30),
            damage_amount,
        )
        status = "COVERED"
    elif matched_essential:
        policy_name = matched_essential["name"]
        deductible = 0.0
        status = "WRONG_SCOPE"
    else:
        policy_name = "Không có hợp đồng hiệu lực"
        deductible = 0.0
        status = "NO_POLICY"

    return {
        "title": title,
        "description": description,
        "asset_name": asset_name,
        "asset_group": group,
        "asset_value": asset_value,
        "damage_amount": damage_amount,
        "policy_name": policy_name,
        "deductible": deductible,
        "status": status,
    }


def evaluate_round_4(ev: dict, user_decision: str) -> dict:
    """Chấm điểm quyết định bồi thường và tính toán số tiền chi trả thực tế."""
    status = ev["status"]
    damage = ev["damage_amount"]
    deductible = ev.get("deductible", 0.30)

    if status == "COVERED":
        expected_option = CLAIM_DECISION_OPTIONS[0]
        actual_outcome = "Được bảo hiểm chi trả"
        insurer_pays = round(max(0.0, damage - deductible), 2)
        player_bears = round(damage - insurer_pays, 2)
        explanation = (
            f"Bạn đã mua đúng gói **{ev['policy_name']}** bảo vệ thiệt hại vật chất cho chính tài sản. "
            f"Doanh nghiệp bảo hiểm chi trả **{insurer_pays:,.2f} triệu đồng** sau khi áp dụng mức miễn thường/khấu trừ **{deductible:,.2f} triệu đồng/vụ**."
        )
    elif status == "WRONG_SCOPE":
        expected_option = CLAIM_DECISION_OPTIONS[2]
        actual_outcome = "Từ chối bồi thường (Sai phạm vi bảo vệ của hợp đồng)"
        insurer_pays = 0.0
        player_bears = damage
        explanation = (
            f"Bạn chỉ mới mua **{ev['policy_name']}**. Gói TNDS bắt buộc chỉ bồi thường thiệt hại cho **bên thứ ba** (nạn nhân), "
            f"**không** chi trả chi phí sửa chữa thân vỏ cho chính xe của bạn. Để được đền bù tổn thất này cần mua thêm **Bảo hiểm Thiệt hại Vật chất Xe máy (PTI)**."
        )
    else:
        expected_option = CLAIM_DECISION_OPTIONS[1]
        actual_outcome = "Từ chối bồi thường (Chưa mua bảo hiểm cho tài sản này)"
        insurer_pays = 0.0
        player_bears = damage
        explanation = (
            f"Tại thời điểm xảy ra sự cố, **{ev['asset_name']}** chưa có hợp đồng bảo hiểm vật chất hiệu lực nên bạn phải tự chi trả toàn bộ **{damage:,.2f} triệu đồng**."
        )

    is_correct = (user_decision == expected_option)
    max_score = 30
    score = max_score if is_correct else 0

    return {
        "is_correct": is_correct,
        "score": score,
        "max_score": max_score,
        "actual_outcome": actual_outcome,
        "damage_amount": damage,
        "insurer_pays": insurer_pays,
        "player_bears": player_bears,
        "explanation": explanation,
    }