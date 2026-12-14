import json
import os
import re
import time
import uuid
from html import escape as html_escape
import streamlit as st

from leaderboard import (
    LeaderboardError,
    get_supabase_config,
    get_top_scores,
    submit_score,
)
from logic_r1 import (
    validate_asset,
    check_spelling_suggestion,
    make_unique_asset_name,
    validate_asset_input,
    infer_asset_group,
)
from logic_r2 import (
    get_scenarios_for_assets,
    evaluate_round_2,
    RISK_TYPE_OPTIONS,
)
from logic_r3 import (
    calculate_round_3_budget,
    calculate_package_cost,
    evaluate_round_3,
    format_round_3_amount,
)
from logic_r4 import (
    generate_disaster_event,
    evaluate_round_4,
    CLAIM_DECISION_OPTIONS
)

GAME_DURATION_SECONDS = 4 * 60


def load_custom_css():
    css_path = os.path.join(os.path.dirname(__file__), "style.css")
    if os.path.exists(css_path):
        with open(css_path, "r", encoding="utf-8") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)


def render_welcome_hero():
    st.markdown("""
    <div class="insure-hero">
        <span class="hero-corner-decor hero-corner-top-left" aria-hidden="true">🎀</span>
        <span class="hero-corner-decor hero-corner-top-right" aria-hidden="true">✨</span>
        <span class="hero-corner-decor hero-corner-bottom-left" aria-hidden="true">🌷</span>
        <span class="hero-corner-decor hero-corner-bottom-right" aria-hidden="true">💖</span>
        <div class="hero-sticker" aria-hidden="true"><span>🛡️</span><small>AN TÂM MỖI NGÀY</small></div>
        <div class="insure-hero-badge">INSURE SMART • FINTECH SIMULATION</div>
        <h1>Chào mừng đến với INSURE SMART</h1>
        <p>Trải nghiệm mô phỏng quản trị rủi ro cá nhân & thiết kế danh mục bảo hiểm thực tế theo chuẩn thị trường Việt Nam.</p>
    </div>
    <div class="stepper-wrap">
        <div class="step-item"><div class="step-icon" aria-hidden="true">📦</div><div class="step-num">Vòng 1</div><div class="step-title">Khai báo tài sản</div></div>
        <div class="step-item"><div class="step-icon" aria-hidden="true">🔎</div><div class="step-num">Vòng 2</div><div class="step-title">Thẩm định rủi ro</div></div>
        <div class="step-item"><div class="step-icon" aria-hidden="true">🛡️</div><div class="step-num">Vòng 3</div><div class="step-title">Thiết kế gói BH</div></div>
        <div class="step-item"><div class="step-icon" aria-hidden="true">🚨</div><div class="step-num">Vòng 4</div><div class="step-title">Xử lý bồi thường</div></div>
    </div>
    """, unsafe_allow_html=True)


def render_top_header(current_round: int, player_name: str, subtitle: str):
    steps = [
        (1, "Vòng 1", "Khai báo tài sản"),
        (2, "Vòng 2", "Thẩm định rủi ro"),
        (3, "Vòng 3", "Thiết kế gói BH"),
        (4, "Vòng 4", "Xử lý bồi thường"),
    ]
    step_icons = {1: "📦", 2: "🔎", 3: "🛡️", 4: "🚨"}
    round_stickers = {
        1: ("📦", "TÀI SẢN"),
        2: ("🔎", "NHẬN DIỆN RỦI RO"),
        3: ("🛡️", "BẢO VỆ"),
        4: ("🚨", "CASE STUDY"),
        5: ("🏆", "HOÀN THÀNH"),
    }
    sticker, sticker_label = round_stickers.get(current_round, ("✨", "INSURE SMART"))
    step_html = ""
    for num, label, title in steps:
        cls = "active" if num == current_round else ("done" if num < current_round else "")
        step_html += f'<div class="step-item {cls}"><div class="step-icon" aria-hidden="true">{step_icons[num]}</div><div class="step-num">{label}</div><div class="step-title">{title}</div></div>'

    safe_player_name = html_escape(player_name)
    st.markdown(f"""
    <div class="insure-hero">
        <span class="hero-corner-decor hero-corner-top-left" aria-hidden="true">🎀</span>
        <span class="hero-corner-decor hero-corner-top-right" aria-hidden="true">✨</span>
        <span class="hero-corner-decor hero-corner-bottom-left" aria-hidden="true">🌷</span>
        <span class="hero-corner-decor hero-corner-bottom-right" aria-hidden="true">💖</span>
        <div class="hero-sticker" aria-hidden="true"><span>{sticker}</span><small>{sticker_label}</small></div>
        <div class="insure-hero-badge">INSURE SMART • FINTECH SIMULATION</div>
        <h1>Hệ thống Tư vấn & Thẩm định Bảo hiểm Thông minh</h1>
        <div class="player-highlight">
            <div class="player-avatar">♡</div>
            <div class="player-details">
                <span class="player-label">NGƯỜI CHƠI</span>
                <span class="player-name">{safe_player_name}</span>
            </div>
        </div>
        <p>{subtitle}</p>
    </div>
    <div class="stepper-wrap">{step_html}</div>
    """, unsafe_allow_html=True)


def render_html_card(tag: str, title: str, desc_html: str, variant: str = "default"):
    card_cls = "fintech-card danger" if variant == "danger" else "fintech-card"
    tag_cls = f"card-tag {variant}" if variant in ("mandatory", "comprehensive") else "card-tag"
    st.markdown(f"""
    <div class="{card_cls}">
        <div class="{tag_cls}">{tag}</div>
        <div class="card-title">{title}</div>
        <div class="card-desc">{desc_html}</div>
    </div>
    """, unsafe_allow_html=True)

def load_packages() -> list:
    json_path = os.path.join(os.path.dirname(__file__), "insurance_products.json")
    with open(json_path, "r", encoding="utf-8") as f:
        return json.load(f)

#trang chào
def render_welcome_screen():
    render_welcome_hero()

    def validate_nickname(raw_name: str):
        clean_name = " ".join(raw_name.strip().split())
        if not clean_name:
            return False, "Vui lòng nhập tên trước khi bắt đầu nhé!"
        if len(clean_name) < 3 or len(clean_name.split()) < 2:
            return False, "Tên phải gồm từ 2 từ trở lên (ví dụ: Minh Anh, Hoàng Nam)!"
        if not re.fullmatch(r"[^\W\d_]+(?:\s+[^\W\d_]+)+", clean_name):
            return False, "Tên chỉ được chứa chữ cái và khoảng trắng (không dùng số hay ký tự đặc biệt)!"
        if re.fullmatch(r"(.)\1+", clean_name.replace(" ", "").lower()):
            return False, "Tên không được chứa ký tự lặp vô nghĩa!"
        return True, clean_name

    def submit_nickname():
        is_valid, result = validate_nickname(st.session_state.get("nickname_input", ""))
        if is_valid:
            st.session_state.nickname = result
            st.session_state.nickname_error = ""
            st.session_state.game_started_at = time.time()
            st.session_state.game_deadline = (
                st.session_state.game_started_at + GAME_DURATION_SECONDS
            )
            st.session_state.game_submission_id = str(uuid.uuid4())
            st.session_state.step = 1
        else:
            st.session_state.nickname_error = result

    with st.form("nickname_form"):
        st.text_input(
            "Nhập tên người chơi:",
            placeholder="Ví dụ: Minh Anh, Tuấn Kiệt, Bảo Ngọc...",
            key="nickname_input"
        )
        nickname_submitted = st.form_submit_button(
            "Bắt đầu hành trình",
            type="primary"
        )

    st.info(
        "**QUY TẮC ĐẶT NICKNAME HỢP LỆ:**\n"
        "- Phải có **từ 2 từ trở lên** và tối thiểu 3 ký tự *(VD: Minh Anh, Hoàng Nam)*.\n"
        "- Chỉ sử dụng **chữ cái và khoảng trắng**.\n"
        "- **Không** nhập toàn số (`12345`), ký tự lặp (`aaaa`) hoặc ký tự đặc biệt (`@`, `#`, `_`...)."
    )

    if nickname_submitted:
        submit_nickname()
        if st.session_state.get("step") == 1:
            st.rerun()

    if st.session_state.get("nickname_error"):
        st.warning(st.session_state.nickname_error)
        st.session_state.nickname_error = ""

    render_leaderboard()

#round1
def render_round_1():
    render_top_header(
        1,
        st.session_state.nickname,
        "Vòng 1 · Khai báo tài sản bạn muốn bảo vệ"
    )

    #form nhập tài sản
    form_version = st.session_state.get("asset_form_version", 0)
    name_key = f"asset_name_{form_version}"
    value_key = f"asset_value_{form_version}"
    with st.form(f"asset_form_{form_version}"):
        asset_name = st.text_input(
            "Tên tài sản: ",
            placeholder="Ví dụ: Xe máy Vision, Laptop Dell...",
            key=name_key
        )
        asset_group = infer_asset_group(asset_name)
        st.markdown("**Loại tài sản (tự nhận diện):**")
        if asset_group:
            st.info(asset_group)
        else:
            st.caption("Chưa nhận diện được. Hãy nhập tên cụ thể, ví dụ: Xe đạp, Laptop Dell, Căn nhà.")

        asset_value_raw = st.text_input(
            "Giá trị ước tính (triệu đồng): ",
            placeholder="Ví dụ: 35 (tương đương 35 triệu đồng)",
            key=value_key
        )
        asset_submitted = st.form_submit_button("Thêm vào danh mục")

    if asset_submitted:
        if asset_group is None:
            st.error("Chưa nhận diện được nhóm tài sản. Vui lòng nhập tên tài sản cụ thể hơn.")
        else:
            try:
                asset_value = float(asset_value_raw.replace(",", ".").strip())
            except ValueError:
                asset_value = 0.0
            is_valid, message = validate_asset(asset_name, asset_group, asset_value)
            if not is_valid:
                st.error(message)
            else:
                suggestion = check_spelling_suggestion(asset_name)
                unique_name, is_duplicate = make_unique_asset_name(asset_name, st.session_state.assets)

                st.session_state.assets.append({
                    "name": unique_name,
                    "group": asset_group,
                    "value": asset_value
                })
                st.session_state.asset_form_version = form_version + 1

                notices = []
                if is_duplicate:
                    notices.append(f"ℹ️ Tài sản trùng tên đã được tự động đánh số thành **{unique_name}**.")
                if suggestion:
                    notices.append(f"💡 Mẹo: Bạn vừa nhập *{asset_name.strip()}* (gần giống **{suggestion}**).")
                if notices:
                    st.session_state["r1_notice"] = "\n\n".join(notices)
                st.rerun()

    if st.session_state.get("r1_notice"):
        st.info(st.session_state.pop("r1_notice"))
    #hiển thị danh mục tài sản đã tạo và nút xóa từng món
    st.subheader("Danh mục tài sản của bạn")
    if not st.session_state.assets:
        st.info("Danh mục tài sản đang trống. Hãy thêm ít nhất 1 tài sản ở trên.")
    else:
        total_value=0
        for index, item in enumerate(st.session_state.assets):
            col1,col2,col3=st.columns([3,2,1])
            col1.write(f"**{item['name']}** ({item['group']})")
            col2.write(f"{item['value']:,.0f} triệu đồng")
            if col3.button("Xóa", key=f"del_{index}"):
                st.session_state.assets.pop(index)
                st.rerun()
            total_value+=item['value']
        st.divider()
        st.metric("Tổng giá trị danh mục tài sản", f"{total_value:,.0f} triệu đồng")

        #nút chuyển sang Round 2
        if st.button("Hoàn thành Round 1 => Sang Round 2", type="primary"):
            st.session_state.scores["round_1"] =10 #Cấp đủ 10 điểm cho round 1
            st.session_state.step=2
            st.rerun()

#round2
def render_round_2():
    render_top_header(
        2,
        st.session_state.nickname,
        "Vòng 2 · Cùng phân tích rủi ro cho tài sản của bạn"
    )

    if "r2_scenarios" not in st.session_state:
        st.session_state.r2_scenarios = get_scenarios_for_assets(st.session_state.get("assets", []), max_scenarios=4)

    scenarios = st.session_state.r2_scenarios
    if not scenarios:
        st.error("Không tìm thấy tình huống phù hợp với loại tài sản đã khai báo.")
        return

    user_answers = {}
    round_scored = "r2_result" in st.session_state

    for idx, sc in enumerate(scenarios):
        with st.container(border=True):
            st.subheader(f"Tình huống {idx + 1}: {sc['title']}")
            st.caption(f"Tài sản liên quan: **{sc.get('related_asset', 'Tài sản cá nhân')}**")
            st.write(sc.get("description") or sc.get("context", ""))

            key_id = sc.get("instance_id", f"{sc['id']}_{idx}")
            choice = st.selectbox(
                "Tình huống này thuộc loại tổn thất nào?",
                RISK_TYPE_OPTIONS,
                index=None,
                placeholder="Chọn loại tổn thất...",
                key=f"r2_choice_{key_id}",
                disabled=round_scored
            )
            user_answers[key_id] = choice

    if st.button("Hoàn thành Round 2 & xem điểm", type="primary", disabled=round_scored):
        st.session_state.r2_result = evaluate_round_2(scenarios, user_answers)
        st.rerun()

    if "r2_result" in st.session_state:
        res = st.session_state.r2_result
        st.success(f"Điểm của bạn: **{res['score']} / {res['max_score']} điểm**")
        for d in res["details"]:
            with st.expander(f"{'✅' if d['is_perfect'] else '💡'} Giải thích: {d['title']} ({d['item_score']}/2 điểm)"):
                st.write(f"**Tình huống:** {d['description']}")
                st.write(f"**Lựa chọn của bạn:** {d['user_choice']}")
                st.write(f"**Đáp án chuẩn:** {d['correct_type']}")
                if d["explanation"]:
                    st.info(d["explanation"])

        st.divider()
        if st.button("➡️ Tiếp tục sang Round 3: Thiết kế gói bảo hiểm", type="primary"):
            st.session_state["r2_score"] = res["score"]
            st.session_state["round"] = 3
            st.session_state["current_round"] = 3
            st.session_state["step"] = 3
            st.rerun()

#round 3
def render_round_3():
    render_top_header(
        3,
        st.session_state.nickname,
        "Vòng 3 · Chọn gói bảo hiểm phù hợp với ngân sách"
    )

    assets = st.session_state.get("assets", [])
    total_val, budget = calculate_round_3_budget(assets)
    related_assets = ", ".join(
        html_escape(str(asset.get("name", "Tài sản")))
        for asset in assets
    ) or "Chưa có tài sản được khai báo"

    st.info(
        f"Tổng giá trị tài sản khai báo: **{format_round_3_amount(total_val)} triệu đồng** | "
        f"Ngân sách bảo hiểm được cấp (10%): "
        f"**{format_round_3_amount(budget)} triệu đồng/năm**\n\n"
        f"**Tài sản liên quan:** {related_assets}"
    )

    products = load_packages()
    selected_ids = []
    round_scored = "r3_result" in st.session_state

    st.subheader("Danh mục các gói bảo hiểm:")
    for pkg in products:
        cost = calculate_package_cost(pkg, assets)
        benefits = pkg.get("benefits", "")
        if isinstance(benefits, list):
            benefits = " • ".join(benefits)
        label = (
            f"{pkg['name']} ({pkg.get('provider', 'Bảo hiểm')}) — "
            f"Phí: {format_round_3_amount(cost)} triệu/năm"
        )
        if st.checkbox(label, key=f"r3_pkg_{pkg['id']}", disabled=round_scored):
            selected_ids.append(pkg["id"])
        exclusion_note = ""
        if pkg.get("id") == "electronics_baominh_0306":
            exclusion_note = (
                " | Lưu ý: Gói bảo hiểm này loại trừ rủi ro lốc xoáy, "
                "gió giật và bão từ cấp 8 trở lên."
            )
        st.caption(
            f"Nhóm bảo vệ: **{pkg.get('target_group', pkg.get('category', ''))}** | "
            f"{benefits}{exclusion_note}"
        )
        st.divider()

    if st.button("Hoàn tất & Chấm điểm Round 3", type="primary", disabled=round_scored):
        score, total_cost, feedback = evaluate_round_3(assets, selected_ids, budget)
        st.session_state.selected_pkg_ids = selected_ids
        st.session_state.r3_score = score
        st.session_state.r3_total_cost = total_cost
        st.session_state.r3_feedback = feedback
        st.session_state.r3_result = (score, total_cost, feedback)
        st.rerun()

    if "r3_result" in st.session_state:
        score, total_cost, feedback = st.session_state.r3_result
        st.subheader(
            f"KẾT QUẢ ROUND 3: {score} / 50 ĐIỂM "
            f"(Tổng phí: {format_round_3_amount(total_cost)} triệu đồng)"
        )
        for level, msg in feedback:
            getattr(st, level)(msg)

        if st.button("Tiếp tục sang Round 4: Thử thách Sự cố",type="primary"):
            st.session_state.step = 4
            st.rerun()
#round 4
def render_round_4():
    render_top_header(
        4,
        st.session_state.nickname,
        "Vòng 4 · Thử thách danh mục trước sự cố bất ngờ"
    )

    assets = st.session_state.get("assets", [])
    products = load_packages()
    selected_ids = st.session_state.get("selected_pkg_ids", [])
    purchased_packages = [p for p in products if p["id"] in selected_ids]

    # Chọn tài sản làm case study trước khi tạo sự cố cho tài sản đó.
    if "r4_event" not in st.session_state:
        if assets:
            st.subheader("Chọn tài sản làm case study")
            if len(assets) > 1:
                asset_index = st.selectbox(
                    "Bạn muốn xử lý sự cố với tài sản nào?",
                    range(len(assets)),
                    format_func=lambda index: (
                        f"{assets[index]['name']} — {assets[index]['group']} "
                        f"({assets[index]['value']:,.2f} triệu đồng)"
                    ),
                    key="r4_case_asset_index",
                )
            else:
                asset_index = 0
                st.info(
                    f"Case study sẽ sử dụng tài sản duy nhất của bạn: "
                    f"**{assets[asset_index]['name']}**."
                )

            if st.button("Bắt đầu case study", type="primary"):
                st.session_state.r4_event = generate_disaster_event(
                    assets,
                    purchased_packages,
                    target_asset=assets[asset_index],
                )
                st.rerun()
            return

        st.session_state.r4_event = generate_disaster_event(assets, purchased_packages)

    ev = st.session_state.r4_event

    # Hiển thị thông tin sự cố & thiệt hại
    st.error(f"**Sự cố bất ngờ:** {ev['title']}")
    st.write(ev["description"])

    col1, col2, col3 = st.columns(3)
    col1.metric("Tài sản bị ảnh hưởng", ev["asset_name"])
    col2.metric("Giá trị tài sản", f"{ev['asset_value']:,.2f} triệu")
    col3.metric("Thiệt hại ước tính", f"{ev['damage_amount']:,.2f} triệu")

    st.caption(f"Hợp đồng bảo hiểm liên quan đã mua ở Round 3: **{ev['policy_name']}**")
    st.divider()

    # Người chơi đưa ra quyết định bồi thường
    st.subheader("Xử lý yêu cầu bồi thường (Claim Decision)")
    user_decision = st.radio(
        "Căn cứ vào gói bảo hiểm bạn đã chọn và điều khoản loại trừ, trường hợp này được xử lý thế nào?",
        CLAIM_DECISION_OPTIONS,
        index=None,
        key="r4_user_decision",
        disabled="r4_result" in st.session_state
    )

    if st.button(
        "Xác nhận & Tính toán bồi thường",
        type="primary",
        disabled="r4_result" in st.session_state
    ):
        st.session_state.r4_result = evaluate_round_4(ev, user_decision)
        st.session_state.game_completed_at = min(
            time.time(),
            st.session_state.game_deadline,
        )
        st.session_state.step = 5
        st.rerun()


def _finalize_game_on_timeout():
    st.session_state.game_completed_at = st.session_state.get(
        "game_deadline",
        time.time(),
    )
    current_step = st.session_state.get("step", 0)
    assets = st.session_state.get("assets", [])
    scores = st.session_state.setdefault("scores", {})

    round_1_score = 10 if assets and current_step >= 1 else 0
    scores["round_1"] = round_1_score

    round_2_result = st.session_state.get("r2_result")
    scenarios = st.session_state.get("r2_scenarios", [])
    if current_step >= 2 or round_2_result:
        if round_2_result is None:
            user_answers = {}
            for index, scenario in enumerate(scenarios):
                key_id = scenario.get(
                    "instance_id",
                    f"{scenario.get('id', 'SC')}_{index}",
                )
                user_answers[key_id] = st.session_state.get(f"r2_choice_{key_id}")
            round_2_result = evaluate_round_2(scenarios, user_answers)
            st.session_state.r2_result = round_2_result
        st.session_state.r2_score = round_2_result["score"]
        round_2_max = round_2_result["max_score"]
    else:
        st.session_state.r2_score = 0
        round_2_max = 0

    if current_step >= 3 or "r3_result" in st.session_state:
        if "r3_result" not in st.session_state:
            products = load_packages()
            selected_ids = [
                product["id"] for product in products
                if st.session_state.get(f"r3_pkg_{product['id']}", False)
            ]
            _, budget = calculate_round_3_budget(assets)
            result = evaluate_round_3(assets, selected_ids, budget)
            st.session_state.selected_pkg_ids = selected_ids
            st.session_state.r3_result = result
        st.session_state.r3_score = st.session_state.r3_result[0]
    else:
        st.session_state.r3_score = 0

    if current_step >= 4 and "r4_event" in st.session_state:
        if "r4_result" not in st.session_state:
            user_decision = st.session_state.get("r4_user_decision")
            if user_decision is not None:
                st.session_state.r4_result = evaluate_round_4(
                    st.session_state.r4_event,
                    user_decision,
                )
        st.session_state.r4_score = st.session_state.get(
            "r4_result", {}
        ).get("score", 0)
    else:
        st.session_state.r4_score = 0

    st.session_state.timeout_scores = {
        "round_1": round_1_score,
        "round_2": st.session_state.r2_score,
        "round_2_max": round_2_max,
        "round_3": st.session_state.r3_score,
        "round_4": st.session_state.r4_score,
    }
    st.session_state.game_timed_out = True
    st.session_state.step = 6


@st.fragment(run_every="1s")
def render_game_timer():
    deadline = st.session_state.get("game_deadline")
    if deadline is None:
        return

    seconds_left = max(0, int(deadline - time.time() + 0.999))
    if seconds_left == 0:
        if not st.session_state.get("game_timed_out"):
            _finalize_game_on_timeout()
        st.rerun(scope="app")
        return

    minutes, seconds = divmod(seconds_left, 60)
    st.info(f"⏳ Thời gian còn lại: **{minutes:02d}:{seconds:02d}**")


def render_timeout_summary():
    scores = st.session_state.get("timeout_scores", {})
    total_score = sum(
        scores.get(key, 0)
        for key in ("round_1", "round_2", "round_3", "round_4")
    )

    render_top_header(
        5,
        st.session_state.nickname,
        "Đã hết 4 phút · Kết quả các phần đã hoàn thành"
    )
    st.error("Hết thời gian! Hệ thống đã tự động chấm các phần bạn đã làm.")
    st.markdown(f"""
    <div class="final-score-card">
        <div class="final-score-label">TỔNG ĐIỂM ĐẠT ĐƯỢC</div>
        <div class="final-score-value">{total_score}<span> điểm</span></div>
    </div>
    """, unsafe_allow_html=True)
    st.caption("Câu chưa trả lời và các vòng chưa thực hiện không được tính điểm.")

    columns = st.columns(4)
    columns[0].metric("Vòng 1 · Tài sản", f"{scores.get('round_1', 0)} / 10")
    round_2_max = scores.get("round_2_max", 0)
    round_2_value = (
        f"{scores.get('round_2', 0)} / {round_2_max}"
        if round_2_max
        else "Chưa thực hiện"
    )
    columns[1].metric("Vòng 2 · Rủi ro", round_2_value)
    columns[2].metric("Vòng 3 · Bảo hiểm", f"{scores.get('round_3', 0)} / 50")
    columns[3].metric("Vòng 4 · Bồi thường", f"{scores.get('round_4', 0)} / 30")

    render_leaderboard(total_score)

    if st.button("Chơi lại từ đầu", type="primary"):
        for key in list(st.session_state.keys()):
            del st.session_state[key]
        st.rerun()


@st.fragment(run_every="10s")
def render_leaderboard(total_score: float | None = None):
    st.divider()
    st.subheader("🏆 Bảng xếp hạng Top 3")
    st.caption("Tự cập nhật mỗi 10 giây")
    config = get_supabase_config()
    if config is None:
        if total_score is not None:
            st.warning(
                "Bảng xếp hạng chưa được cấu hình. Chủ ứng dụng cần thêm "
                "SUPABASE_URL và SUPABASE_SECRET_KEY vào Streamlit Secrets."
            )
        return

    if total_score is not None and not st.session_state.get("leaderboard_submitted"):
        submission_id = st.session_state.get("game_submission_id")
        if not submission_id:
            submission_id = str(uuid.uuid4())
            st.session_state.game_submission_id = submission_id
        started_at = st.session_state.get("game_started_at")
        completed_at = st.session_state.get("game_completed_at")
        if started_at is None or completed_at is None:
            st.error("Không xác định được thời gian hoàn thành lượt chơi.")
            return
        duration_ms = min(
            GAME_DURATION_SECONDS * 1000,
            max(0, round((completed_at - started_at) * 1000)),
        )
        try:
            submit_score(
                config,
                submission_id,
                st.session_state.nickname,
                total_score,
                duration_ms,
            )
        except LeaderboardError as exc:
            st.error(str(exc))
        else:
            st.session_state.leaderboard_submitted = True

    try:
        top_scores = get_top_scores(config)
    except LeaderboardError as exc:
        st.error(str(exc))
        return

    if not top_scores:
        st.info("Chưa có điểm nào được ghi nhận. Hãy là người đầu tiên!")
        return

    st.table([
        {
            "Hạng": rank,
            "Người chơi": entry["nickname"],
            "Điểm": entry["score"],
            "Thời gian": (
                f"{entry['duration_ms'] // 60000}:"
                f"{(entry['duration_ms'] // 1000) % 60:02d}."
                f"{entry['duration_ms'] % 1000:03d}"
                if entry.get("duration_ms") is not None
                else "Chưa có"
            ),
        }
        for rank, entry in enumerate(top_scores, start=1)
    ])


def render_final_summary():
    res = st.session_state["r4_result"]
    r1_score = st.session_state.get("scores", {}).get("round_1", 0)
    r2_score = st.session_state.get("r2_score", 0)
    r3_score = st.session_state.get("r3_score", 0)
    total_score = r1_score + r2_score + r3_score + res["score"]
    safe_player_name = html_escape(st.session_state.nickname)

    render_top_header(
        5,
        st.session_state.nickname,
        "Bạn đã hoàn thành hành trình INSURE SMART!"
    )
    st.markdown(f"""
    <div class="final-score-card">
        <div class="final-score-label">NGƯỜI CHƠI</div>
        <div class="final-player-name">{safe_player_name}</div>
        <div class="final-score-label">TỔNG ĐIỂM CỦA BẠN</div>
        <div class="final-score-value">{total_score}<span> điểm</span></div>
    </div>
    """, unsafe_allow_html=True)

    st.subheader("Điểm từng vòng")
    round_2_max = st.session_state.get("r2_result", {}).get("max_score", 0)
    score_columns = st.columns(4)
    score_columns[0].metric("Vòng 1 · Tài sản", f"{r1_score} / 10")
    score_columns[1].metric("Vòng 2 · Rủi ro", f"{r2_score} / {round_2_max}")
    score_columns[2].metric("Vòng 3 · Bảo hiểm", f"{r3_score} / 50")
    score_columns[3].metric("Vòng 4 · Bồi thường", f"{res['score']} / {res['max_score']}")

    st.subheader("Kết quả bồi thường")
    if res["is_correct"]:
        st.success(f"Chính xác! (+{res['score']}/{res['max_score']} điểm) — Kết luận: **{res['actual_outcome']}**")
    else:
        st.warning(f"Chưa chính xác (0/{res['max_score']} điểm) — Kết luận đúng là: **{res['actual_outcome']}**")

    col1, col2, col3 = st.columns(3)
    col1.metric("Tổng thiệt hại", f"{res['damage_amount']:,.2f} triệu")
    col2.metric("Bảo hiểm chi trả", f"{res['insurer_pays']:,.2f} triệu")
    col3.metric("Người chơi tự chịu", f"{res['player_bears']:,.2f} triệu")
    st.info(f"**Phân tích nghiệp vụ:** {res['explanation']}")
    render_leaderboard(total_score)

    col_btn1, col_btn2 = st.columns(2)
    with col_btn1:
        if st.button("Thử tình huống sự cố khác"):
            del st.session_state["r4_event"]
            del st.session_state["r4_result"]
            st.session_state.pop("r4_case_asset_index", None)
            st.session_state.pop("leaderboard_submitted", None)
            st.session_state.step = 4
            st.rerun()
    with col_btn2:
        if st.button("Chơi lại từ đầu"):
            for key in list(st.session_state.keys()):
                del st.session_state[key]
            st.rerun()