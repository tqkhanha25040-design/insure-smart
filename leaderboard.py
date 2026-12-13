import os

import requests
import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError


class LeaderboardError(RuntimeError):
    """Raised when the hosted leaderboard cannot be reached or parsed."""


def get_supabase_config():
    try:
        url = os.environ.get("SUPABASE_URL") or st.secrets["SUPABASE_URL"]
        key = (
            os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
            or st.secrets["SUPABASE_SERVICE_ROLE_KEY"]
        )
    except (KeyError, StreamlitSecretNotFoundError):
        return None
    if not url or not key:
        return None
    return url.rstrip("/"), key


def submit_score(
    config: tuple[str, str],
    submission_id: str,
    nickname: str,
    score: float,
) -> None:
    url, key = config
    try:
        response = requests.post(
            f"{url}/rest/v1/leaderboard_scores",
            params={"on_conflict": "submission_id"},
            headers={
                "apikey": key,
                "Authorization": f"Bearer {key}",
                "Content-Type": "application/json",
                "Prefer": "resolution=merge-duplicates,return=minimal",
            },
            json={
                "submission_id": submission_id,
                "nickname": nickname,
                "score": score,
            },
            timeout=10,
        )
        response.raise_for_status()
    except requests.RequestException as exc:
        raise LeaderboardError(
            "Không thể lưu điểm lên bảng xếp hạng. Vui lòng thử lại sau."
        ) from exc


def get_top_scores(config: tuple[str, str]) -> list[dict]:
    url, key = config
    try:
        response = requests.get(
            f"{url}/rest/v1/leaderboard_scores",
            params={
                "select": "nickname,score",
                "order": "score.desc,created_at.asc",
                "limit": 3,
            },
            headers={
                "apikey": key,
                "Authorization": f"Bearer {key}",
            },
            timeout=10,
        )
        response.raise_for_status()
        results = response.json()
    except requests.RequestException as exc:
        raise LeaderboardError(
            "Không thể tải bảng xếp hạng. Vui lòng thử lại sau."
        ) from exc

    if not isinstance(results, list):
        raise LeaderboardError("Dữ liệu bảng xếp hạng không hợp lệ.")
    return results
