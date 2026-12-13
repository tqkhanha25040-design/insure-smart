import json
import os


def _load_products() -> list:
    json_path = os.path.join(os.path.dirname(__file__), "insurance_products.json")
    with open(json_path, "r", encoding="utf-8") as f:
        return json.load(f)


def _norm_cat(cat: str) -> str:
    c = str(cat).strip().lower()
    if any(k in c for k in ["phương tiện", "xe", "vehicle"]):
        return "Phương tiện di chuyển"
    if any(k in c for k in ["điện tử", "công nghệ", "electronics"]):
        return "Thiết bị công nghệ và điện tử"
    if any(k in c for k in ["nhà", "bất động sản", "tài sản", "property"]):
        return "Nhà ở và tài sản trong nhà"
    return str(cat).strip()


def _detect_vehicle_subtypes(assets: list) -> set:
    """Xác định người chơi đang sở hữu xe máy (motorbike) hay ô tô (car)."""
    subtypes = set()
    car_kws = ["ô tô", "o to", "oto", "xe hơi", "sedan", "suv", "4 chỗ", "5 chỗ", "7 chỗ", "toyota", "mazda", "hyundai", "kia", "mercedes", "bmw", "vinfast vf"]
    for a in assets:
        if _norm_cat(a.get("group", a.get("category", ""))) != "Phương tiện di chuyển":
            continue
        name_lower = str(a.get("name", "")).lower()
        if any(k in name_lower for k in car_kws):
            subtypes.add("car")
        else:
            subtypes.add("motorbike")
    return subtypes


def _is_package_applicable(pkg: dict, assets: list) -> bool:
    """Kiểm tra gói bảo hiểm có phù hợp với nhóm tài sản và loại xe của người chơi không."""
    user_groups = {_norm_cat(a.get("group", a.get("category", ""))) for a in assets}
    pkg_cat = _norm_cat(pkg.get("category") or pkg.get("target_group", ""))
    if pkg_cat not in user_groups:
        return False

    sub_type = pkg.get("sub_type", "all")
    if pkg_cat == "Phương tiện di chuyển" and sub_type in ("car", "motorbike"):
        return sub_type in _detect_vehicle_subtypes(assets)

    return True


def calculate_round_3_budget(assets: list):
    """Cấp ngân sách bảo hiểm bằng 10% tổng giá trị tài sản (đơn vị triệu đồng)."""
    total_asset_value = sum(float(a.get("value", 0)) for a in assets)
    budget = round(total_asset_value * 0.10, 2)
    return total_asset_value, budget


def calculate_package_cost(package: dict, assets: list):
    """Tính phí bảo hiểm thực tế (đơn vị: triệu đồng) khớp với schema insurance_products.json."""
    if not _is_package_applicable(package, assets):
        return 0.0

    fee_type = package.get("fee_type") or package.get("pricing_type", "percent")
    pkg_cat = _norm_cat(package.get("category") or package.get("target_group", ""))
    sub_type = package.get("sub_type", "all")

    # 1. Phí cố định (quy đổi từ VNĐ sang triệu đồng nếu fixed_fee >= 1000)
    if fee_type == "fixed":
        fixed_val = float(package.get("fixed_fee", package.get("fee", 0)))
        if fixed_val >= 1000:
            fixed_val = fixed_val / 1_000_000.0

        # Nếu là bảo hiểm TNDS phương tiện, nhân với số lượng xe cùng loại
        if pkg_cat == "Phương tiện di chuyển" and sub_type in ("car", "motorbike"):
            car_kws = ["ô tô", "o to", "oto", "xe hơi", "sedan", "suv", "4 chỗ", "5 chỗ", "7 chỗ", "toyota", "mazda", "hyundai", "kia", "mercedes", "bmw", "vinfast vf"]
            count = 0
            for a in assets:
                if _norm_cat(a.get("group", a.get("category", ""))) != "Phương tiện di chuyển":
                    continue
                is_car = any(k in str(a.get("name", "")).lower() for k in car_kws)
                if (sub_type == "car" and is_car) or (sub_type == "motorbike" and not is_car):
                    count += 1
            return round(fixed_val * max(count, 1), 4)

        return round(fixed_val, 4)

    # 2. Phí tính theo % giá trị nhóm tài sản (đơn vị triệu đồng)
    car_kws = ["ô tô", "o to", "oto", "xe hơi", "sedan", "suv", "4 chỗ", "5 chỗ", "7 chỗ", "toyota", "mazda", "hyundai", "kia", "mercedes", "bmw", "vinfast vf"]
    base_value = 0.0
    for a in assets:
        if _norm_cat(a.get("group", a.get("category", ""))) != pkg_cat:
            continue
        if pkg_cat == "Phương tiện di chuyển" and sub_type in ("car", "motorbike"):
            is_car = any(k in str(a.get("name", "")).lower() for k in car_kws)
            if (sub_type == "car" and not is_car) or (sub_type == "motorbike" and is_car):
                continue
        base_value += float(a.get("value", 0))

    if "rate_percent" in package:
        rate = float(package["rate_percent"]) / 100.0
    else:
        rate = float(package.get("rate", 0.015))

    # Mức phí tối thiểu thực tế: 0.30 triệu (300.000đ) cho nhà ở, 0.15 triệu (150.000đ) cho nhóm khác
    min_fee = 0.30 if pkg_cat == "Nhà ở và tài sản trong nhà" else 0.15
    cost = round(max(base_value * rate, min_fee), 3)
    return cost


def evaluate_round_3(assets: list, selected_ids: list, budget: float):
    products = _load_products()
    def _is_essential(pkg: dict) -> bool:
        if "is_essential" in pkg:
            return bool(pkg["is_essential"])
        tier = str(pkg.get("tier", "")).lower()
        return any(k in tier for k in ["cơ bản", "thiết yếu", "bắt buộc", "essential"])

    def _is_comprehensive(pkg: dict) -> bool:
        tier = str(pkg.get("tier", "")).lower()
        return any(k in tier for k in ["toàn diện", "vật chất", "tự nguyện", "comprehensive"])

    relevant_essential_ids = {
        pkg["id"] for pkg in products
        if _is_essential(pkg) and _is_package_applicable(pkg, assets)
    }
    relevant_comp_ids = {
        pkg["id"] for pkg in products
        if _is_comprehensive(pkg) and _is_package_applicable(pkg, assets)
    }

    selected_set = set(selected_ids)
    selected_packages = [pkg for pkg in products if pkg["id"] in selected_set]
    total_cost = round(sum(calculate_package_cost(pkg, assets) for pkg in selected_packages), 3)

    score = 0.0
    feedback = []

    # 1. Điểm bao phủ gói thiết yếu / bắt buộc (35 điểm)
    if relevant_essential_ids:
        matched_ess = len(selected_set & relevant_essential_ids)
        essential_score = (matched_ess / len(relevant_essential_ids)) * 35.0
        score += essential_score
        if matched_ess == len(relevant_essential_ids):
            feedback.append(("success", f"Đã chọn đủ gói bảo hiểm thiết yếu / bắt buộc ({essential_score:.1f}/35 điểm)."))
        elif matched_ess:
            feedback.append(("warning", f"Đã chọn {matched_ess}/{len(relevant_essential_ids)} gói thiết yếu / bắt buộc ({essential_score:.1f}/35 điểm); vẫn còn thiếu gói cho một số tài sản."))
        else:
            feedback.append(("warning", f"Chưa chọn gói bảo hiểm thiết yếu / bắt buộc (0/35 điểm); còn thiếu {len(relevant_essential_ids)} gói phù hợp."))
    else:
        feedback.append(("info", "Danh mục tài sản không có gói thiết yếu / bắt buộc phù hợp; mục này không được cộng điểm."))

    # 2. Điểm bảo vệ toàn diện / vật chất (15 điểm)
    if relevant_comp_ids:
        matched_comp = len(selected_set & relevant_comp_ids)
        comprehensive_score = (matched_comp / len(relevant_comp_ids)) * 15.0
        score += comprehensive_score
        if matched_comp == len(relevant_comp_ids):
            feedback.append(("success", f"Đã chọn đủ gói bảo vệ thiệt hại vật chất phù hợp ({comprehensive_score:.1f}/15 điểm)."))
        elif matched_comp > 0:
            feedback.append(("warning", f"Đã chọn {matched_comp}/{len(relevant_comp_ids)} gói bảo vệ vật chất ({comprehensive_score:.1f}/15 điểm); vẫn còn thiếu gói phù hợp cho một số tài sản."))
        else:
            feedback.append(("info", f"Chưa chọn gói bảo vệ thiệt hại vật chất phù hợp (0/15 điểm); còn thiếu {len(relevant_comp_ids)} gói."))
    else:
        feedback.append(("info", "Danh mục tài sản không có gói bảo vệ vật chất phù hợp; mục này không được cộng điểm."))

    # 3. Kiểm tra lựa chọn sai và ngân sách; không cộng điểm chỉ vì chưa mua bảo hiểm.
    wrong_packages = [pkg for pkg in selected_packages if not _is_package_applicable(pkg, assets)]
    wrong_package_penalty = min(10.0, 5.0 * len(wrong_packages))
    score -= wrong_package_penalty
    if not selected_packages:
        feedback.append(("warning", "Bạn chưa chọn gói nào; chưa thể đánh giá phân bổ ngân sách và không được cộng điểm ngân sách."))
    else:
        budget_feedback = []
        if wrong_packages:
            budget_feedback.append(
                f"Chọn {len(wrong_packages)} gói không phù hợp, bị trừ {wrong_package_penalty:.0f} điểm (tối đa 10 điểm)"
            )
        if total_cost > budget:
            score -= 5.0
            budget_feedback.append(
                f"Tổng phí ({total_cost:,.3f} triệu) vượt ngân sách ({budget:,.2f} triệu), bị trừ thêm 5 điểm"
            )
        if budget_feedback:
            level = "error" if total_cost > budget else "warning"
            feedback.append((level, "; ".join(budget_feedback) + "."))
        else:
            feedback.append(("success", f"Các gói đã chọn phù hợp và nằm trong ngân sách ({total_cost:,.3f}/{budget:,.2f} triệu); không có điểm thưởng riêng cho mục này."))

    score = round(min(50.0, max(0.0, score)), 1)
    return score, total_cost, feedback