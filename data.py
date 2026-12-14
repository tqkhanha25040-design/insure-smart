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
    # --- NHÓM BẤT ĐỘNG SẢN (4 tình huống chung + 1 cho căn hộ) ---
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
    {
        "id": "R13",
        "group": "Bất động sản",
        "keywords": [],
        "title": "Mưa lớn làm ngập và hư hỏng nội thất {asset}",
        "description": "Mưa lớn khiến nước tràn vào {asset}, làm hư hỏng sàn và đồ đạc bên trong; nhà hàng xóm không bị ảnh hưởng.",
        "correct_type": "Rủi ro tài sản của chính mình",
        "explanation": "Thiệt hại chỉ xảy ra với nhà và tài sản của bạn, không phát sinh trách nhiệm với bên thứ ba."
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
        "title": "Chập điện làm hỏng bo mạch {asset}",
        "description": "Một sự cố điện bất ngờ làm cháy bo mạch hoặc bộ phận điều khiển của {asset}, khiến thiết bị ngừng hoạt động.",
        "correct_type": "Rủi ro tài sản của chính mình",
        "explanation": "Thiệt hại chỉ xảy ra với thiết bị thuộc sở hữu của bạn, không phát sinh thiệt hại cho bên thứ ba."
    },
    {
        "id": "R8",
        "group": "Thiết bị điện tử",
        "keywords": [],
        "title": "Nước xâm nhập làm chập {asset}",
        "description": "Nước từ sự cố rò rỉ hoặc ngập bất ngờ xâm nhập vào {asset}, gây chập mạch và làm thiết bị hư hỏng.",
        "correct_type": "Rủi ro tài sản của chính mình",
        "explanation": "Tổn thất chỉ ảnh hưởng đến thiết bị của bạn; không có tài sản của người khác bị thiệt hại."
    },
    {
        "id": "R9",
        "group": "Thiết bị điện tử",
        "keywords": [],
        "title": "Kẻ gian đột nhập lấy trộm {asset}",
        "description": "Kẻ trộm phá khóa nhà hoặc phòng làm việc ban đêm, có dấu vết cạy phá và lấy đi {asset}.",
        "correct_type": "Rủi ro tài sản của chính mình",
        "explanation": "Tổn thất do trộm cắp xảy ra với tài sản của bạn; tình huống không nêu thiệt hại cho bên thứ ba."
    },
    {
        "id": "R10",
        "group": "Thiết bị điện tử",
        "keywords": [],
        "title": "Chập điện từ {asset} gây cháy lan",
        "description": "Sự cố điện bên trong {asset} làm hỏng thiết bị và gây cháy xém đồ đạc hoặc tài sản của người khác ở gần.",
        "correct_type": "Đồng thời phát sinh cả hai loại tổn thất",
        "explanation": "Thiệt hại vừa xảy ra với thiết bị của bạn, vừa lan sang tài sản của người khác nên có cả tổn thất của mình và trách nhiệm dân sự."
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

