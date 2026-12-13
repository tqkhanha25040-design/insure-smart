import json
import os
#Danh sách nhóm tài sản
ASSET_GROUPS=[
    "Bất động sản",
    "Phương tiện",
    "Thiết bị điện tử",
    "Tài sản cá nhân khác"
]
# Từ khóa nhận diện để bắt lỗi chọn sai nhóm tài sản
GROUP_KEYWORDS = {
    "Bất động sản": [
        "nhà", "căn hộ", "chung cư", "đất", "biệt thự", "shophouse",
        "phòng trọ", "mặt bằng", "villa", "nhà phố", "cửa hàng", "kho", "xưởng"
    ],
    "Phương tiện": [
        "xe", "ô tô", "oto", "mô tô", "moto", "vision", "sh", "lead",
        "air blade", "exciter", "winner", "wave", "sirius", "vespa",
        "vinfast", "toyota", "honda", "mazda", "hyundai", "kia", "mercedes", "bmw", "tàu", "thuyền"
    ],
    "Thiết bị điện tử": [
        "điện thoại", "iphone", "samsung", "oppo", "xiaomi", "laptop",
        "macbook", "máy tính", "pc", "ipad", "tablet", "máy tính bảng",
        "tivi", "tv", "máy ảnh", "camera", "loa", "tủ lạnh", "máy giặt", "điều hòa"
    ],
    "Tài sản cá nhân khác": [
        "đồng hồ", "rolex", "trang sức", "vàng", "nhẫn", "dây chuyền", "túi xách",
        "tranh", "đàn", "piano", "guitar", "máy chạy bộ", "bàn ghế", "sofa", "tủ", "giường", "két sắt"
    ]
}
#Các lựa chọn phân loại rủi ro
RISK_TYPES=[
    "Rủi ro tài sản của chính mình",
    "Rủi ro trách nhiệm dân sự đối với bên thứ ba",
    "Đồng thời phát sinh cả hai loại tổn thất"
]

RISK_SCENARIOS = [
    # --- NHÓM BẤT ĐỘNG SẢN (4 tình huống) ---
    {
        "id": "R1",
        "group": "Bất động sản",
        "keywords": [],
        "title": "Chập điện gây cháy khu vực bếp của {asset}",
        "description": "Chập điện gây cháy khu vực bếp của {asset}, làm hư hỏng nội thất và tường bên trong.",
        "correct_type": "Rủi ro tài sản của chính mình",
        "explanation": "Thiệt hại chỉ xảy ra trực tiếp trên tài sản thuộc sở hữu của bạn, chưa lan sang nhà hàng xóm."
    },
    {
        "id": "R2",
        "group": "Bất động sản",
        "keywords": ["chung cư", "căn hộ"],
        "title": "Vỡ ống nước tại {asset} thấm xuống tầng dưới",
        "description": "Ống nước tại {asset} bị vỡ làm thấm dột nặng xuống trần nhà và làm hỏng đồ điện tử của căn hộ tầng dưới.",
        "correct_type": "Rủi ro trách nhiệm dân sự đối với bên thứ ba",
        "explanation": "Thiệt hại phát sinh cho tài sản của hàng xóm (bên thứ ba), bạn có trách nhiệm pháp lý phải bồi thường."
    },
    {
        "id": "R3",
        "group": "Bất động sản",
        "keywords": [],
        "title": "Cháy lan từ {asset} sang nhà liền kề",
        "description": "Sự cố rò rỉ gas tại {asset} gây cháy làm hư hỏng phòng khách nhà bạn và cháy xém mái hiên nhà hàng xóm bên cạnh.",
        "correct_type": "Đồng thời phát sinh cả hai loại tổn thất",
        "explanation": "Vừa thiệt hại tài sản của chính bạn, vừa gây thiệt hại cho tài sản của hàng xóm (bên thứ ba)."
    },
    {
        "id": "R11",
        "group": "Bất động sản",
        "keywords": [],
        "title": "Giông bão làm tốc mái và vỡ kính {asset}",
        "description": "Cơn bão lớn kèm gió giật mạnh làm tốc mái và vỡ toàn bộ hệ thống cửa kính của {asset}.",
        "correct_type": "Rủi ro tài sản của chính mình",
        "explanation": "Thiên tai gây thiệt hại vật chất trực tiếp cho bất động sản của bạn, không phát sinh trách nhiệm với bên thứ ba."
    },

    # --- NHÓM PHƯƠNG TIỆN (4 tình huống) ---
    {
        "id": "R4",
        "group": "Phương tiện",
        "keywords": [],
        "title": "Va quẹt giao thông với {asset}",
        "description": "Bạn điều khiển {asset} lỡ tay va quẹt làm móp cửa ô tô của người khác (xe bạn không hư hại gì).",
        "correct_type": "Rủi ro trách nhiệm dân sự đối với bên thứ ba",
        "explanation": "Bạn gây thiệt hại cho tài sản của người khác (bên thứ ba) và phải bồi thường cho họ."
    },
    {
        "id": "R5",
        "group": "Phương tiện",
        "keywords": [],
        "title": "Mất lái {asset} va vào hàng rào ven đường",
        "description": "Mất lái khiến đầu {asset} bị vỡ và làm gãy hàng rào của một nhà dân ven đường.",
        "correct_type": "Đồng thời phát sinh cả hai loại tổn thất",
        "explanation": "Vừa hư hỏng tài sản của chính bạn (xe), vừa phát sinh trách nhiệm bồi thường cho bên thứ ba (hàng rào nhà dân)."
    },
    {
        "id": "R6",
        "group": "Phương tiện",
        "keywords": [],
        "title": "Mất cắp {asset} tại bãi giữ xe",
        "description": "Kẻ gian bẻ khóa và lấy trộm chiếc {asset} của bạn khi đang dựng trước cửa hàng.",
        "correct_type": "Rủi ro tài sản của chính mình",
        "explanation": "Đây là tổn thất trực tiếp đối với tài sản thuộc sở hữu của bạn, không gây thiệt hại cho bên thứ ba."
    },
    {
        "id": "R12",
        "group": "Phương tiện",
        "keywords": [],
        "title": "Ngập nước gây thủy kích động cơ {asset}",
        "description": "Mưa lớn gây ngập sâu khiến {asset} bị chết máy và hư hỏng nặng hệ thống động cơ bên trong.",
        "correct_type": "Rủi ro tài sản của chính mình",
        "explanation": "Tổn thất vật chất xảy ra trực tiếp trên phương tiện của chính bạn, không gây thiệt hại cho bên thứ ba."
    },

    # --- NHÓM THIẾT BỊ ĐIỆN TỬ (4 tình huống) ---
    {
        "id": "R7",
        "group": "Thiết bị điện tử",
        "keywords": [],
        "title": "Rơi vỡ màn hình {asset}",
        "description": "Bạn vô tình làm rơi {asset} từ trên bàn xuống nền gạch khiến vỡ màn hình.",
        "correct_type": "Rủi ro tài sản của chính mình",
        "explanation": "Đây là tổn thất vật chất đối với thiết bị cá nhân thuộc sở hữu của bạn."
    },
    {
        "id": "R8",
        "group": "Thiết bị điện tử",
        "keywords": [],
        "title": "Đổ nước làm chập mạch {asset}",
        "description": "Đang làm việc, bạn vô tình gạt tay làm đổ ly nước lên {asset} khiến chập cháy bo mạch chủ.",
        "correct_type": "Rủi ro tài sản của chính mình",
        "explanation": "Thiệt hại xảy ra cho thiết bị của chính bạn, không liên quan đến trách nhiệm bồi thường cho bên thứ ba."
    },
    {
        "id": "R9",
        "group": "Thiết bị điện tử",
        "keywords": [],
        "title": "Kẻ gian cạy cửa phòng lấy trộm {asset}",
        "description": "Kẻ trộm phá khóa cửa sổ phòng làm việc ban đêm (có dấu vết cạy phá và trình báo công an) lấy đi chiếc {asset} của bạn.",
        "correct_type": "Rủi ro tài sản của chính mình",
        "explanation": "Tổn thất tài sản do trộm cắp có dấu hiệu đột nhập, thuộc nhóm rủi ro tài sản của chính mình."
    },
    {
        "id": "R10",
        "group": "Thiết bị điện tử",
        "keywords": [],
        "title": "Cháy nổ cục sạc {asset} làm hỏng bàn văn phòng thuê",
        "description": "Cục sạc của {asset} bị chập cháy làm hỏng chiếc {asset} và cháy xém mặt bàn gỗ của văn phòng thuê.",
        "correct_type": "Đồng thời phát sinh cả hai loại tổn thất",
        "explanation": "Vừa làm hỏng thiết bị của chính bạn, vừa gây thiệt hại tài sản của chủ văn phòng cho thuê (bên thứ ba)."
    },
]

def load_insurance_products(filename="insurance_products.json"):
    """Tự động tìm và đọc file JSON sản phẩm bảo hiểm."""
    base_dir = os.path.dirname(os.path.abspath(__file__))
    possible_paths = [
        os.path.join(base_dir, filename),
        os.path.join(os.path.dirname(base_dir), filename),
        filename
    ]
    for path in possible_paths:
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
    raise FileNotFoundError(f"Không tìm thấy {filename} trong: {possible_paths}")

