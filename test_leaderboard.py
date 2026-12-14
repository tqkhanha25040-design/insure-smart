import unittest
from unittest.mock import Mock, patch

import requests

from leaderboard import LeaderboardError, get_top_scores, submit_score


class LeaderboardTests(unittest.TestCase):
    def setUp(self):
        self.config = ("https://example.supabase.co", "test-service-key")

    @patch("leaderboard.requests.post")
    def test_submit_upserts_one_score_per_game(self, post):
        post.return_value = Mock()

        submit_score(self.config, "game-id", "Minh Anh", 72.5, 83421)

        self.assertEqual(
            post.call_args.args[0],
            "https://example.supabase.co/rest/v1/leaderboard_scores",
        )
        self.assertEqual(post.call_args.kwargs["params"], {"on_conflict": "submission_id"})
        self.assertEqual(
            post.call_args.kwargs["headers"]["apikey"],
            "test-service-key",
        )
        self.assertNotIn("Authorization", post.call_args.kwargs["headers"])
        self.assertEqual(
            post.call_args.kwargs["json"],
            {
                "submission_id": "game-id",
                "nickname": "Minh Anh",
                "score": 72.5,
                "duration_ms": 83421,
            },
        )

    @patch("leaderboard.requests.get")
    def test_fetches_top_three_in_score_order(self, get):
        expected = [
            {"nickname": "Minh Anh", "score": 72.5, "duration_ms": 83421}
        ]
        response = Mock()
        response.json.return_value = expected
        get.return_value = response

        result = get_top_scores(self.config)

        self.assertEqual(result, expected)
        self.assertEqual(get.call_args.kwargs["params"]["limit"], 3)
        self.assertEqual(
            get.call_args.kwargs["params"]["select"],
            "nickname,score,duration_ms",
        )
        self.assertEqual(
            get.call_args.kwargs["params"]["order"],
            "score.desc,duration_ms.asc.nullslast,created_at.asc",
        )

    @patch("leaderboard.requests.post", side_effect=requests.Timeout)
    def test_reports_database_connection_failures(self, _post):
        with self.assertRaises(LeaderboardError):
            submit_score(self.config, "game-id", "Minh Anh", 10, 12000)


if __name__ == "__main__":
    unittest.main()
