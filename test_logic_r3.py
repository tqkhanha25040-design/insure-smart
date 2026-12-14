import json
from pathlib import Path
import unittest

from logic_r3 import (
    calculate_package_cost,
    calculate_round_3_budget,
    evaluate_round_3,
    format_round_3_amount,
)


def load_products():
    with Path(__file__).with_name("insurance_products.json").open(
        encoding="utf-8"
    ) as file:
        return json.load(file)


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

    def test_round_3_amounts_hide_unnecessary_trailing_zeros(self):
        self.assertEqual(format_round_3_amount(560), "560")
        self.assertEqual(format_round_3_amount(0.5600), "0.56")
        self.assertEqual(format_round_3_amount(0.448), "0.448")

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

    def test_motorcycle_rates_follow_json_without_an_undocumented_minimum(self):
        products = {product["id"]: product for product in load_products()}
        small_motorbike = [
            {
                "name": "Xe mô tô",
                "group": products["moto_comprehensive_pti"]["category"],
                "value": 5,
            }
        ]

        self.assertEqual(
            calculate_package_cost(
                products["moto_comprehensive_pti"],
                small_motorbike,
            ),
            0.075,
        )
        self.assertEqual(
            calculate_package_cost(products["veh_tnds_moto"], small_motorbike),
            0.066,
        )

    def test_house_package_scores_follow_the_requested_quality_and_duplicate_rules(self):
        products = {product["id"]: product for product in load_products()}
        house = [
            {
                "name": "Ngôi nhà",
                "group": products["prop_pvi"]["category"],
                "value": 500,
            }
        ]
        _, budget = calculate_round_3_budget(house)

        vbi_score, _, vbi_feedback = evaluate_round_3(house, ["prop_vbi"], budget)
        pvi_score, _, pvi_feedback = evaluate_round_3(house, ["prop_pvi"], budget)
        score_with_both, _, both_feedback = evaluate_round_3(
            house,
            ["prop_pvi", "prop_vbi"],
            budget,
        )

        self.assertEqual(vbi_score, 50)
        self.assertEqual(pvi_score, 48)
        self.assertEqual(score_with_both, 35)
        self.assertIn("Lựa chọn tối ưu (50/50 điểm)!", vbi_feedback[0][1])
        self.assertIn("chưa bao gồm ngập lụt", pvi_feedback[0][1])
        self.assertIn("trùng gói nhà ở", both_feedback[1][1])

    def test_mixed_home_and_vehicle_scores_are_averaged(self):
        assets = [
            {
                "name": "Ngôi nhà",
                "group": "Nhà ở và tài sản trong nhà",
                "value": 500,
            },
            {
                "name": "Xe máy Honda Vision",
                "group": "Phương tiện di chuyển",
                "value": 56,
            },
        ]
        _, budget = calculate_round_3_budget(assets)

        score, _, feedback = evaluate_round_3(
            assets,
            ["prop_vbi", "veh_tnds_moto"],
            budget,
        )

        self.assertEqual(score, 42.5)
        self.assertTrue(any("trung bình" in message for _, message in feedback))

    def test_electronics_package_scores_follow_the_requested_quality_rules(self):
        products = {product["id"]: product for product in load_products()}
        phone = [
            {
                "name": "iPhone",
                "group": products["electronics_baominh_0306"]["category"],
                "value": 20,
            }
        ]

        baoviet_score, _, baoviet_feedback = evaluate_round_3(
            phone, ["electronics_baoviet_415"], 100
        )
        baominh_score, _, baominh_feedback = evaluate_round_3(
            phone, ["electronics_baominh_0306"], 100
        )
        both_score, _, _ = evaluate_round_3(
            phone,
            ["electronics_baominh_0306", "electronics_baoviet_415"],
            100,
        )

        self.assertEqual(baoviet_score, 50)
        self.assertEqual(baominh_score, 48)
        self.assertEqual(both_score, 35)
        self.assertIn("Lựa chọn tối ưu (50/50 điểm)!", baoviet_feedback[0][1])
        self.assertIn("loại trừ rủi ro lốc xoáy", baominh_feedback[0][1])

    def test_electronics_scoring_remains_separate_in_a_mixed_asset_portfolio(self):
        assets = [
            {
                "name": "iPhone",
                "group": "Thiết bị công nghệ và điện tử",
                "value": 20,
            },
            {
                "name": "Xe máy Honda Vision",
                "group": "Phương tiện di chuyển",
                "value": 56,
            },
        ]
        _, budget = calculate_round_3_budget(assets)

        score, _, feedback = evaluate_round_3(
            assets,
            ["electronics_baoviet_415", "veh_tnds_moto"],
            budget,
        )

        self.assertEqual(score, 42.5)
        self.assertTrue(
            any("thiết bị điện tử: 50.0/50" in message for _, message in feedback)
        )

    def test_replacement_electronics_rates_use_decimal_rate_values(self):
        products = {product["id"]: product for product in load_products()}
        phone = [
            {
                "name": "iPhone",
                "group": products["electronics_baominh_0306"]["category"],
                "value": 20,
            }
        ]

        self.assertEqual(
            calculate_package_cost(
                products["electronics_baominh_0306"],
                phone,
            ),
            0.7,
        )
        self.assertEqual(
            calculate_package_cost(
                products["electronics_baoviet_415"],
                phone,
            ),
            0.9,
        )


if __name__ == "__main__":
    unittest.main()
