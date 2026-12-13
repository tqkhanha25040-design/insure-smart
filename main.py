import streamlit as st
from ui import (
    render_welcome_screen,
    render_round_1,
    render_round_2,
    render_round_3,
    render_round_4,
    render_final_summary,
    render_game_timer,
    render_timeout_summary,
)
from ui import load_custom_css
st.set_page_config(page_title="INSURE SMART", page_icon="🛡️", layout="centered")
load_custom_css()
#1.Cấu hình tiêu đề trên tab trình duyệt và bố cục trang
#2.Khởi tạo bộ nhớ tạm cho từng người chơi
#Mỗi biến dưới đây sẽ lưu dữ liệu xuyên suốt 4 vòng chơi của 1 sinh viên
if "step" not in st.session_state:
    st.session_state["step"] = 0 #0: màn hình chào mừng, 1..4:các vòng chơi; 5:Tổng kết
if "nickname" not in st.session_state:
    st.session_state["nickname"] = ""
if "assets" not in st.session_state:
    st.session_state["assets"] = [] #danh sách tài sản tạo ở round 1
if "scores" not in st.session_state:
    st.session_state.scores = {"round_1": 0, "round_2":0, "round_3": 0, "round_4": 0} #tổng điểm

#3. Điều hướng màn hình
if st.session_state["step"] == 0:
    render_welcome_screen()
else:
    if st.session_state.get("game_deadline") and st.session_state["step"] in (1, 2, 3, 4):
        render_game_timer()

    if st.session_state["step"] == 1:
        render_round_1()
    elif st.session_state["step"] == 2:
        render_round_2()
    elif st.session_state["step"] == 3:
        render_round_3()
    elif st.session_state["step"] == 4:
        render_round_4()
    elif st.session_state["step"] == 5:
        render_final_summary()
    elif st.session_state["step"] == 6:
        render_timeout_summary()