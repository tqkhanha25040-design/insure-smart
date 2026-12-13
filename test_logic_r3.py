import unittest

from logic_r3 import calculate_round_3_budget, evaluate_round_3


class Round3ScoringTests(unittest.TestCase):
    def setUp(self):
        self.assets = [
            {
                "name": "Xe máy Honda Vision",
                "group": "Phương tiện di chuyển",
                "value": 56,
            }
        ]
        _, self.budget = calculate_round_3_budget(self.assets)

    def test_budget_is_ten_percent_of_asset_value(self):
        self.assertEqual(self.budget, 5.6)

    def test_selecting_no_packages_awards_no_points(self):
        score, _, feedback = evaluate_round_3(self.assets, [], self.budget)

        self.assertEqual(score, 0)
        self.assertIn("chưa chọn gói nào", feedback[2][1])
        self.assertEqual(len(feedback), 3)

    def test_essential_package_awards_35_points(self):
        score, _, _ = evaluate_round_3(
            self.assets, ["veh_tnds_moto"], self.budget
        )

        self.assertEqual(score, 35)

    def test_comprehensive_package_awards_15_points(self):
        score, _, _ = evaluate_round_3(
            self.assets, ["moto_comprehensive_pti"], self.budget
        )

        self.assertEqual(score, 15)

    def test_both_applicable_packages_award_50_points(self):
        score, _, _ = evaluate_round_3(
            self.assets,
            ["veh_tnds_moto", "moto_comprehensive_pti"],
            self.budget,
        )

        self.assertEqual(score, 50)

    def test_car_packages_for_motorbike_do_not_earn_points(self):
        score, total_cost, feedback = evaluate_round_3(
            self.assets, ["veh_tnds_car", "veh_material_car"], self.budget
        )

        self.assertEqual(score, 0)
        self.assertEqual(total_cost, 0)
        self.assertIn("bị trừ 10 điểm", feedback[2][1])

    def test_extra_wrong_package_deducts_at_most_ten_points(self):
        score, _, feedback = evaluate_round_3(
            self.assets,
            ["veh_tnds_moto", "moto_comprehensive_pti", "veh_tnds_car"],
            self.budget,
        )

        self.assertEqual(score, 45)
        self.assertIn("bị trừ 5 điểm", feedback[2][1])
        self.assertEqual(len(feedback), 3)


if __name__ == "__main__":
    unittest.main()
