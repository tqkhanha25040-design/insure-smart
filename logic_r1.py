#round1: nhap danh muc tai san
import re
#ds keywords cam
import difflib

COMMON_ASSET_NAMES = [
    "Xe máy Honda Vision", "Xe máy Honda Air Blade", "Xe máy Honda SH",
    "Xe máy Yamaha Exciter", "Ô tô Toyota Vios", "Ô tô VinFast VF5",
    "Laptop MacBook Air", "Laptop MacBook Pro", "Laptop Dell", "Laptop Asus",
    "Điện thoại iPhone", "Điện thoại Samsung Galaxy", "Máy tính bảng iPad",
    "Căn hộ chung cư", "Nhà phố riêng lẻ", "Tivi thông minh", "Tủ lạnh"
]


def check_spelling_suggestion(name: str) -> str | None:
    """Trả về tên gợi ý nếu người dùng gõ gần giống từ khóa phổ biến (độ tương đồng >= 75%)."""
    cleaned = name.strip()
    matches = difflib.get_close_matches(cleaned, COMMON_ASSET_NAMES, n=1, cutoff=0.75)
    if matches and matches[0].lower() != cleaned.lower():
        return matches[0]
    return None


def make_unique_asset_name(name: str, existing_assets: list) -> tuple[str, bool]:
    """
    Nếu tên tài sản đã tồn tại trong danh sách, tự động đánh số (2), (3)...
    Trả về: (tên_mới, có_bị_trùng_không)
    """
    base_name = name.strip()
    existing_names = {a["name"].strip().lower() for a in existing_assets}

    if base_name.lower() not in existing_names:
        return base_name, False

    counter = 2
    while f"{base_name} ({counter})".lower() in existing_names:
        counter += 1
    return f"{base_name} ({counter})", True

INVALID_KEYWORDS=[
"không khí", "khong khi", "âm phủ", "am phu", "đồ chơi", "do choi",
    "mô hình", "mo hinh", "giả", "ảo", "tưởng tượng", "vô hình",
    "ma", "quỷ", "ma ám", "trên trời", "trên mây", "cổ tích",
    "nháp", "test", "abc", "xyz", "nothing", "none", "không có", "rác", "gió", "mây"
]

#cum tu dinh danh tai san
VALID_ASSETS_BY_GROUP = {
    "Phương tiện di chuyển": [
        "xe máy", "xe may", "ô tô", "o to", "xe hơi", "xe hoi", "xe tải", "xe tai",
        "xe đạp", "xe dap", "xe đạp điện", "xe dap dien", "xe điện", "xe dien", "mô tô", "mo to", "xe bán tải",
        "sh", "vision", "air blade", "exciter", "winner", "wave", "sirius", "vespa", "lead",
        "vios", "accent", "mazda", "cx5", "fortuner", "innova", "camry", "vinfast", "vf3", "vf5", "vf8"
    ],
    "Nhà ở và tài sản trong nhà": [
        "căn nhà", "ngôi nhà", "nhà ở", "nhà phố", "nhà riêng", "nhà cấp 4", "nhà trọ", "nhà đất", "nhà xưởng",
        "căn hộ", "can ho", "chung cư", "chung cu", "biệt thự", "biet thu",
        "mặt bằng", "mat bang", "cửa hàng", "cua hang", "kho bãi", "shophouse", "lô đất", "mảnh đất",
        "tivi", "tv", "tủ lạnh", "tu lanh", "máy giặt", "may giat", "điều hòa", "dieu hoa",
        "máy lạnh", "may lanh", "nội thất", "đồ gia dụng"
    ],
    "Thiết bị công nghệ và điện tử": [
        "điện thoại", "dien thoai", "iphone", "samsung", "laptop", "macbook", "ipad",
        "máy tính", "may tinh", "máy ảnh", "may anh", "đồng hồ", "dong ho", "smartwatch", "tai nghe",
        "vàng", "vang", "trang sức", "nhẫn cưới", "dây chuyền"
    ]
}


def infer_asset_group(name: str) -> str | None:
    lower_name = " ".join(name.strip().lower().split())
    matched_groups = [
        group for group, keywords in VALID_ASSETS_BY_GROUP.items()
        if any(re.search(rf"\b{re.escape(keyword)}\b", lower_name) for keyword in keywords)
    ]
    return matched_groups[0] if len(matched_groups) == 1 else None


#cac tu bo nghia hop le
VALID_MODIFIERS = [
    "honda", "yamaha", "suzuki", "toyota", "hyundai", "kia", "ford", "mercedes", "bmw",
    "mới", "cũ", "chính chủ", "gia đình", "cá nhân", "kinh doanh", "cho thuê",
    "1 tầng", "2 tầng", "3 tầng", "4 tầng", "mặt tiền", "hẻm", "nội thành", "ngoại thành"
]

def validate_asset(name: str, group: str, value: float):
    #kiem duyet 3 lop tranh nhap bua ten tai san
    clean_name = " ".join(name.strip().split())
    lower_name = clean_name.lower()

    #l1: chan chuoi
    if len(clean_name) < 3 or re.fullmatch(r"[\d\W_]+", lower_name) or re.fullmatch(r"(.)\1+", lower_name):
        return False, "Tên tài sản không hợp lệ! Vui lòng nhập tên tài sản cụ thể (ví dụ: Xe máy Vision, Căn hộ chung cư)."

    #l2: chan keyword khong dung
    for bad_word in INVALID_KEYWORDS:
        if re.search(rf"\b{re.escape(bad_word)}\b", lower_name):
            return False, f"Tài sản **'{clean_name}'** mang tính chất ảo hoặc phi thực tế nên không đủ điều kiện tham gia bảo hiểm!"

    #l3: doi chieu tai san & nhom tai san
    allowed_keywords = VALID_ASSETS_BY_GROUP.get(group, [])
    is_matched_group = any(re.search(rf"\b{re.escape(kw)}\b", lower_name) for kw in allowed_keywords)

    #xu ly rieng cac truong hop
    if not is_matched_group:
        if group == "Phương tiện di chuyển" and lower_name.startswith("xe "):
            has_valid_brand = any(re.search(rf"\b{re.escape(mod)}\b", lower_name) for mod in VALID_MODIFIERS)
            if has_valid_brand:
                is_matched_group = True
        elif group == "Nhà ở và tài sản trong nhà" and lower_name.startswith("nhà "):
            has_valid_type = any(re.search(rf"\b{re.escape(mod)}\b", lower_name) for mod in VALID_MODIFIERS)
            if has_valid_type:
                is_matched_group = True

    if not is_matched_group:
        #kiem tra xem chon nhom tai san
        for other_group, keywords in VALID_ASSETS_BY_GROUP.items():
            if other_group != group and any(re.search(rf"\b{re.escape(kw)}\b", lower_name) for kw in keywords):
                return False, f"**'{clean_name}'** thuộc nhóm **{other_group}**, không phải nhóm **{group}**. Hãy chọn lại đúng nhóm!"

        return False, (
            f"Không nhận diện được **'{clean_name}'** là tài sản hợp lệ thuộc nhóm **{group}**. "
            f"Vui lòng ghi rõ loại tài sản (ví dụ: *Xe máy Honda, Ô tô Vios, Căn hộ chung cư, Nhà phố...*)."
        )

    #kiem tra gia tri tai san
    if value <= 0:
        return False, "Giá trị tài sản phải lớn hơn 0 triệu đồng!"

        # Thêm 3 dòng này vào ngay trên return True, "Hợp lệ" (dòng 118):
    is_valid_group, group_msg = validate_asset_input(name, group)
    if not is_valid_group:
        return False, group_msg

    return True, "Hợp lệ"

def validate_asset_input(name: str, group: str):
    clean = " ".join(name.strip().lower().split())
    if len(clean) < 2:
        return False, "Vui lòng nhập tên tài sản cụ thể hơn!"

    keywords = {
        "Phương tiện di chuyển": [
            "xe máy", "xe may", "mô tô", "mo to", "ô tô", "o to", "xe hơi", "xe đạp", "xe dap",
            "xe đạp điện", "xe dap dien", "xe điện",
            "vision", "sh", "air blade", "exciter", "wave", "sirius", "vario", "lead", "winner",
            "vios", "mazda", "civic", "accent", "camry", "cx5", "xpander", "vinfast", "vf"
        ],
        "Thiết bị công nghệ và điện tử": [
            "laptop", "điện thoại", "dien thoai", "iphone", "ipad", "macbook", "máy tính", "may tinh",
            "pc", "tablet", "máy ảnh", "smartwatch", "tai nghe", "samsung", "dell", "asus", "hp", "lenovo", "acer"
        ],
        "Nhà ở và tài sản trong nhà": [
            "căn nhà", "ngôi nhà", "nhà", "nha", "căn hộ", "can ho", "chung cư", "chung cu", "biệt thự", "biet thu",
            "tivi", "tv", "tủ lạnh", "tu lanh", "máy giặt", "may giat", "điều hòa", "dieu hoa", "máy lạnh", "may lanh",
            "nội thất", "đồ gia dụng"
        ]
    }

    # 1. Chặn nhập gộp hoặc nhầm từ khóa của nhóm khác (VD: "xe máy laptop")
    for other_group, words in keywords.items():
        if other_group != group:
            if any(w in clean for w in words):
                return False, f"Tên tài sản không khớp hoặc bị gộp với nhóm '{other_group}'. Vui lòng nhập từng tài sản đúng nhóm!"

    # 2. Bắt buộc tên tài sản phải có ít nhất 1 từ khóa thuộc nhóm đang chọn
    if not any(w in clean for w in keywords.get(group, [])):
        return False, f"Tên tài sản chưa rõ ràng thuộc nhóm '{group}' (VD: Xe máy Vision, Laptop Dell, Căn hộ...)."

    return True, ""