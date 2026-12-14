import json
import os

from vehicle_utils import detect_vehicle_subtype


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
    for a in assets:
        if _norm_cat(a.get("group", a.get("category", ""))) != "Phương tiện di chuyển":
            continue
        subtypes.add(detect_vehicle_subtype(a.get("name", "")))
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


def format_round_3_amount(value: float) -> str:
    return f"{value:,.4f}".rstrip("0").rstrip(".")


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
            count = 0
            for a in assets:
                if _norm_cat(a.get("group", a.get("category", ""))) != "Phương tiện di chuyển":
                    continue
                if detect_vehicle_subtype(a.get("name", "")) == sub_type:
                    count += 1
            return round(fixed_val * max(count, 1), 4)

        return round(fixed_val, 4)

    # 2. Phí tính theo % giá trị nhóm tài sản (đơn vị triệu đồng)
    base_value = 0.0
    for a in assets:
        if _norm_cat(a.get("group", a.get("category", ""))) != pkg_cat:
            continue
        if pkg_cat == "Phương tiện di chuyển" and sub_type in ("car", "motorbike"):
            if detect_vehicle_subtype(a.get("name", "")) != sub_type:
                continue
        base_value += float(a.get("value", 0))

    if "rate_percent" in package:
        rate = float(package["rate_percent"]) / 100.0
    else:
        rate = float(package.get("rate", 0.015))

    cost = round(base_value * rate, 4)
    return cost


def _is_essential_package(package: dict) -> bool:
    if "is_essential" in package:
        return bool(package["is_essential"])
    tier = str(package.get("tier", "")).lower()
    return any(key in tier for key in ["cơ bản", "thiết yếu", "bắt buộc", "essential"])


def _is_comprehensive_package(package: dict) -> bool:
    tier = str(package.get("tier", "")).lower()
    return any(key in tier for key in ["toàn diện", "vật chất", "tự nguyện", "comprehensive"])


def _coverage_group(package: dict) -> tuple[str, str]:
    category = _norm_cat(package.get("category") or package.get("target_group", ""))
    sub_type = package.get("sub_type", "all")
    if category == "Phương tiện di chuyển" and sub_type in ("car", "motorbike"):
        return category, sub_type
    return category, "all"


def _evaluate_standard_round_3(
    assets: list,
    selected_ids: list,
    budget: float,
    products: list,
) -> tuple[float, float, list]:
    relevant_essential_groups = {
        _coverage_group(package) for package in products
        if _is_essential_package(package) and _is_package_applicable(package, assets)
    }
    relevant_comp_groups = {
        _coverage_group(package) for package in products
        if _is_comprehensive_package(package) and _is_package_applicable(package, assets)
    }

    selected_set = set(selected_ids)
    selected_packages = [package for package in products if package["id"] in selected_set]
    total_cost = round(
        sum(calculate_package_cost(package, assets) for package in selected_packages),
        4,
    )
    score = 0.0
    feedback = []

    selected_essential_groups = {
        _coverage_group(package) for package in selected_packages
        if _is_essential_package(package) and _is_package_applicable(package, assets)
    }
    if relevant_essential_groups:
        matched_essential = len(selected_essential_groups & relevant_essential_groups)
        essential_score = matched_essential / len(relevant_essential_groups) * 35.0
        score += essential_score
        if matched_essential == len(relevant_essential_groups):
            feedback.append(("success", f"Đã chọn đủ gói thiết yếu / bắt buộc ({essential_score:.1f}/35 điểm)."))
        elif matched_essential:
            feedback.append(("warning", f"Đã chọn gói thiết yếu cho {matched_essential}/{len(relevant_essential_groups)} nhóm tài sản ({essential_score:.1f}/35 điểm)."))
        else:
            feedback.append(("warning", f"Chưa chọn gói thiết yếu / bắt buộc (0/35 điểm); còn {len(relevant_essential_groups)} nhóm tài sản cần được bảo vệ."))
    else:
        feedback.append(("info", "Danh mục này không có gói thiết yếu / bắt buộc phù hợp; mục này không được cộng điểm."))

    selected_comp_groups = {
        _coverage_group(package) for package in selected_packages
        if _is_comprehensive_package(package) and _is_package_applicable(package, assets)
    }
    if relevant_comp_groups:
        matched_comp = len(selected_comp_groups & relevant_comp_groups)
        comprehensive_score = matched_comp / len(relevant_comp_groups) * 15.0
        score += comprehensive_score
        if matched_comp == len(relevant_comp_groups):
            feedback.append(("success", f"Đã chọn đủ nhóm bảo vệ toàn diện / vật chất ({comprehensive_score:.1f}/15 điểm)."))
        elif matched_comp:
            feedback.append(("warning", f"Đã chọn gói toàn diện cho {matched_comp}/{len(relevant_comp_groups)} nhóm tài sản ({comprehensive_score:.1f}/15 điểm)."))
        else:
            feedback.append(("info", f"Chưa chọn gói toàn diện / vật chất phù hợp (0/15 điểm); còn {len(relevant_comp_groups)} nhóm tài sản."))
    else:
        feedback.append(("info", "Danh mục này không có gói bảo vệ toàn diện / vật chất phù hợp."))

    wrong_packages = [
        package for package in selected_packages
        if not _is_package_applicable(package, assets)
    ]
    wrong_penalty = min(10.0, 5.0 * len(wrong_packages))
    score -= wrong_penalty
    if not selected_packages:
        feedback.append(("warning", "Bạn chưa chọn gói nào; không được cộng điểm ngân sách."))
    else:
        budget_notes = []
        if wrong_packages:
            budget_notes.append(
                f"Chọn {len(wrong_packages)} gói không phù hợp, bị trừ {wrong_penalty:.0f} điểm"
            )
        if total_cost > budget:
            score -= 5.0
            budget_notes.append(
                f"Tổng phí ({format_round_3_amount(total_cost)} triệu) vượt "
                f"ngân sách ({format_round_3_amount(budget)} triệu), bị trừ thêm 5 điểm"
            )
        if budget_notes:
            feedback.append(("error" if total_cost > budget else "warning", "; ".join(budget_notes) + "."))
        else:
            feedback.append(
                (
                    "success",
                    "Các gói phù hợp và nằm trong ngân sách "
                    f"({format_round_3_amount(total_cost)}/"
                    f"{format_round_3_amount(budget)} triệu).",
                )
            )

    return round(min(50.0, max(0.0, score)), 1), total_cost, feedback


def _evaluate_house_round_3(
    assets: list,
    selected_ids: list,
    budget: float,
    products: list,
) -> tuple[float, float, list]:
    selected_set = set(selected_ids)
    selected_packages = [package for package in products if package["id"] in selected_set]
    selected_house_packages = [
        package for package in selected_packages
        if _norm_cat(package.get("category") or package.get("target_group", ""))
        == "Nhà ở và tài sản trong nhà"
        and _is_package_applicable(package, assets)
    ]
    selected_house_ids = {package["id"] for package in selected_house_packages}
    total_cost = round(
        sum(calculate_package_cost(package, assets) for package in selected_packages),
        4,
    )
    house_cost = round(
        sum(calculate_package_cost(package, assets) for package in selected_house_packages),
        4,
    )

    score = 30.0 if selected_house_ids else 0.0
    quality_points = 5.0 if "prop_vbi" in selected_house_ids else (
        3.0 if "prop_pvi" in selected_house_ids else 0.0
    )
    score += quality_points
    feedback = []

    if selected_house_ids:
        if len(selected_house_ids) == 1 and house_cost <= budget:
            score += 15.0
            if selected_house_ids == {"prop_pvi"}:
                feedback.append(
                    (
                        "success",
                        "Bạn đã chọn đúng bảo hiểm cho nhà ở và không mua trùng gói "
                        "(đạt 48/50 điểm). Tuy nhiên, gói PVI chỉ bảo vệ các rủi ro cơ "
                        "bản (cháy nổ, sét, bão từ cấp 8, xe đâm/cây đổ) mà chưa bao "
                        "gồm ngập lụt, vỡ/rò rỉ đường ống nước, trộm cướp và chi phí "
                        "thuê nhà tạm như VBI (hụt 2 điểm chất lượng gói).",
                    )
                )
            elif selected_house_ids == {"prop_vbi"}:
                feedback.append(
                    (
                        "success",
                        "Lựa chọn tối ưu (50/50 điểm)! Gói VBI bảo vệ toàn diện cả "
                        "khung nhà lẫn nội thất trước cháy nổ, giông bão, lũ lụt, "
                        "vỡ/rò rỉ ống nước và trộm cướp đột nhập, kèm hỗ trợ thuê "
                        "nhà tạm 6 tháng và đền bù hàng xóm mà không gây lãng phí "
                        "ngân sách.",
                    )
                )
            else:
                feedback.append(("info", f"Điểm bảo vệ nhà ở: 30/30; chất lượng gói: {quality_points:g} điểm."))
                feedback.append(("success", "Chỉ chọn một gói phù hợp và nằm trong ngân sách: +15 điểm tối ưu."))
        else:
            feedback.append(("info", f"Điểm bảo vệ nhà ở: 30/30; chất lượng gói: {quality_points:g} điểm."))
            if len(selected_house_ids) > 1:
                feedback.append(("warning", "Đã chọn trùng gói nhà ở; không cộng 15 điểm tối ưu ngân sách."))
            else:
                feedback.append(("warning", "Phí gói vượt ngân sách nên không được cộng 15 điểm tối ưu."))
    else:
        feedback.append(("warning", "Chưa chọn gói bảo hiểm nhà ở phù hợp; chưa được cộng điểm phần nhà."))

    wrong_packages = [
        package for package in selected_packages
        if not _is_package_applicable(package, assets)
    ]
    wrong_penalty = min(10.0, 5.0 * len(wrong_packages))
    score -= wrong_penalty
    if wrong_packages:
        feedback.append(("error", f"Chọn {len(wrong_packages)} gói không phù hợp, bị trừ {wrong_penalty:.0f} điểm."))

    if total_cost > budget:
        score -= 5.0
        feedback.append(
            (
                "error",
                f"Tổng phí ({format_round_3_amount(total_cost)} triệu) vượt "
                f"ngân sách ({format_round_3_amount(budget)} triệu), bị trừ thêm 5 điểm.",
            )
        )

    return round(min(50.0, max(0.0, score)), 1), total_cost, feedback


def _evaluate_electronics_round_3(
    assets: list,
    selected_ids: list,
    budget: float,
    products: list,
) -> tuple[float, float, list]:
    selected_set = set(selected_ids)
    selected_packages = [package for package in products if package["id"] in selected_set]
    applicable_electronics_ids = {
        package["id"] for package in selected_packages
        if package["id"] in {
            "electronics_baominh_0306",
            "electronics_baoviet_415",
        }
        and _is_package_applicable(package, assets)
    }
    total_cost = round(
        sum(calculate_package_cost(package, assets) for package in selected_packages),
        4,
    )

    baominh_selected = "electronics_baominh_0306" in applicable_electronics_ids
    baoviet_selected = "electronics_baoviet_415" in applicable_electronics_ids
    if baominh_selected and baoviet_selected:
        score = 35.0
        feedback = [("warning", "Chọn cả Bảo Minh và Bảo Việt: 35/50 điểm do trùng phạm vi bảo vệ.")]
    elif baoviet_selected:
        score = 50.0
        feedback = [
            (
                "success",
                "Lựa chọn tối ưu (50/50 điểm)! Gói Bảo Việt bảo vệ toàn diện thiết bị "
                "điện tử, dữ liệu ngoại vi và chi phí gián đoạn hoạt động, đồng thời "
                "chịu được thiên tai tới bão cấp 9 (chỉ loại trừ từ cấp 10 trở lên) "
                "mà không gây lãng phí ngân sách.",
            )
        ]
    elif baominh_selected:
        score = 48.0
        feedback = [
            (
                "success",
                "Bạn đã chọn đúng bảo hiểm cho thiết bị điện tử và không mua trùng gói "
                "(đạt 48/50 điểm). Tuy nhiên, gói Bảo Minh loại trừ rủi ro lốc xoáy, "
                "gió giật và bão từ cấp 8 trở lên nên phạm vi bảo vệ hẹp hơn Bảo Việt "
                "(hụt 2 điểm chất lượng gói).",
            )
        ]
    else:
        score = 0.0
        feedback = [("warning", "Chưa chọn gói bảo hiểm thiết bị điện tử phù hợp (0/50 điểm).")]

    wrong_packages = [
        package for package in selected_packages
        if not _is_package_applicable(package, assets)
    ]
    wrong_penalty = min(10.0, 5.0 * len(wrong_packages))
    score -= wrong_penalty
    if wrong_packages:
        feedback.append(
            ("error", f"Chọn {len(wrong_packages)} gói không phù hợp, bị trừ {wrong_penalty:.0f} điểm.")
        )

    if not selected_packages:
        feedback.append(("warning", "Bạn chưa chọn gói nào; không được cộng điểm ngân sách."))
    elif total_cost > budget:
        score -= 5.0
        feedback.append(
            (
                "error",
                f"Tổng phí ({format_round_3_amount(total_cost)} triệu) vượt "
                f"ngân sách ({format_round_3_amount(budget)} triệu), bị trừ thêm 5 điểm.",
            )
        )
    else:
        feedback.append(
            (
                "success",
                "Các gói phù hợp và nằm trong ngân sách "
                f"({format_round_3_amount(total_cost)}/"
                f"{format_round_3_amount(budget)} triệu).",
            )
        )

    return round(min(50.0, max(0.0, score)), 1), total_cost, feedback


def evaluate_round_3(assets: list, selected_ids: list, budget: float):
    products = _load_products()
    home_assets = [
        asset for asset in assets
        if _norm_cat(asset.get("group", asset.get("category", "")))
        == "Nhà ở và tài sản trong nhà"
    ]
    electronics_assets = [
        asset for asset in assets
        if _norm_cat(asset.get("group", asset.get("category", "")))
        == "Thiết bị công nghệ và điện tử"
    ]
    other_assets = [
        asset for asset in assets
        if _norm_cat(asset.get("group", asset.get("category", "")))
        != "Nhà ở và tài sản trong nhà"
    ]

    if electronics_assets and len(electronics_assets) < len(assets):
        electronics_product_ids = {
            package["id"] for package in products
            if _norm_cat(package.get("category") or package.get("target_group", ""))
            == "Thiết bị công nghệ và điện tử"
        }
        electronics_selected_ids = [
            package_id for package_id in selected_ids
            if package_id in electronics_product_ids
        ]
        other_selected_ids = [
            package_id for package_id in selected_ids
            if package_id not in electronics_product_ids
        ]
        _, electronics_budget = calculate_round_3_budget(electronics_assets)
        other_portfolio_assets = [
            asset for asset in assets
            if _norm_cat(asset.get("group", asset.get("category", "")))
            != "Thiết bị công nghệ và điện tử"
        ]
        _, other_budget = calculate_round_3_budget(other_portfolio_assets)
        electronics_score, _, electronics_feedback = _evaluate_electronics_round_3(
            electronics_assets,
            electronics_selected_ids,
            electronics_budget,
            products,
        )
        other_score, _, other_feedback = evaluate_round_3(
            other_portfolio_assets,
            other_selected_ids,
            other_budget,
        )
        selected_set = set(selected_ids)
        selected_packages = [
            package for package in products
            if package["id"] in selected_set
        ]
        total_cost = round(
            sum(calculate_package_cost(package, assets) for package in selected_packages),
            4,
        )
        score = round((electronics_score + other_score) / 2.0, 1)
        feedback = [
            ("info", f"Điểm phần thiết bị điện tử: {electronics_score}/50."),
            *electronics_feedback,
            ("info", f"Điểm phần tài sản khác: {other_score}/50."),
            *other_feedback,
            ("success", f"Điểm Round 3 là trung bình hai phần: {score}/50."),
        ]
        return score, total_cost, feedback

    if not home_assets:
        if electronics_assets and len(electronics_assets) == len(assets):
            return _evaluate_electronics_round_3(assets, selected_ids, budget, products)
        return _evaluate_standard_round_3(assets, selected_ids, budget, products)

    if not other_assets:
        return _evaluate_house_round_3(home_assets, selected_ids, budget, products)

    house_package_ids = {
        package["id"] for package in products
        if _norm_cat(package.get("category") or package.get("target_group", ""))
        == "Nhà ở và tài sản trong nhà"
    }
    house_selected_ids = [
        package_id for package_id in selected_ids
        if package_id in house_package_ids
    ]
    other_selected_ids = [
        package_id for package_id in selected_ids
        if package_id not in house_package_ids
    ]
    _, house_budget = calculate_round_3_budget(home_assets)
    _, other_budget = calculate_round_3_budget(other_assets)

    house_score, _, house_feedback = _evaluate_house_round_3(
        home_assets,
        house_selected_ids,
        house_budget,
        products,
    )
    if electronics_assets and len(electronics_assets) == len(other_assets):
        other_score, _, other_feedback = _evaluate_electronics_round_3(
            other_assets,
            other_selected_ids,
            other_budget,
            products,
        )
    else:
        other_score, _, other_feedback = _evaluate_standard_round_3(
            other_assets,
            other_selected_ids,
            other_budget,
            products,
        )

    selected_set = set(selected_ids)
    selected_packages = [
        package for package in products
        if package["id"] in selected_set
    ]
    total_cost = round(
        sum(calculate_package_cost(package, assets) for package in selected_packages),
        4,
    )
    score = round((house_score + other_score) / 2.0, 1)
    feedback = [
        ("info", f"Điểm phần nhà ở: {house_score}/50."),
        *house_feedback,
        ("info", f"Điểm phần tài sản khác: {other_score}/50."),
        *other_feedback,
        ("success", f"Điểm Round 3 là trung bình hai phần: {score}/50."),
    ]
    return score, total_cost, feedback