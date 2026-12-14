import unittest

from data import load_insurance_products
from logic_r4 import generate_disaster_event


class Round4CaseStudyTests(unittest.TestCase):
    def test_mo_to_name_matches_motorcycle_policy(self):
        asset = {
            "name": "Xe mô tô",
            "group": "Phương tiện di chuyển",
            "value": 56,
        }
        motorcycle_policy = {
            "name": "Bảo hiểm vật chất xe máy",
            "category": "Phương tiện di chuyển",
            "sub_type": "motorbike",
            "tier": "Comprehensive",
            "deductible": 0.3,
        }

        event = generate_disaster_event(
            [asset],
            [motorcycle_policy],
            target_asset=asset,
        )

        self.assertEqual(event["status"], "COVERED")

    def test_house_policies_accept_descriptive_deductible_values(self):
        products = {
            product["id"]: product
            for product in load_insurance_products()
            if product["id"] in {"prop_pvi", "prop_vbi"}
        }
        asset = {
            "name": "nhà ở",
            "group": "Nhà ở và tài sản trong nhà",
            "value": 560,
        }

        pvi_event = generate_disaster_event(
            [asset],
            [products["prop_pvi"]],
            target_asset=asset,
        )
        vbi_event = generate_disaster_event(
            [asset],
            [products["prop_vbi"]],
            target_asset=asset,
        )

        self.assertEqual(pvi_event["status"], "COVERED")
        self.assertEqual(pvi_event["deductible"], 0)
        self.assertEqual(vbi_event["status"], "COVERED")
        self.assertEqual(vbi_event["deductible"], 2)

    def test_basic_electronics_policy_covers_own_asset_damage(self):
        policy = next(
            product for product in load_insurance_products()
            if product["id"] == "electronics_baominh_0306"
        )
        asset = {
            "name": "Laptop Dell",
            "group": "Thiết bị công nghệ và điện tử",
            "value": 20,
        }

        event = generate_disaster_event([asset], [policy], target_asset=asset)

        self.assertEqual(event["status"], "COVERED")

    def test_event_uses_the_selected_asset(self):
        assets = [
            {
                "name": "Laptop Dell",
                "group": "Thiết bị công nghệ và điện tử",
                "value": 30,
            },
            {
                "name": "Xe máy Honda Vision",
                "group": "Phương tiện di chuyển",
                "value": 56,
            },
            {
                "name": "Ngôi nhà",
                "group": "Nhà ở và tài sản trong nhà",
                "value": 2000,
            },
        ]

        event = generate_disaster_event(
            assets,
            [],
            target_asset=assets[1],
        )

        self.assertEqual(event["asset_name"], "Xe máy Honda Vision")
        self.assertEqual(event["asset_group"], "Phương tiện di chuyển")
        self.assertEqual(event["asset_value"], 56)

    def test_event_still_selects_an_asset_when_no_case_is_given(self):
        assets = [
            {
                "name": "Laptop Dell",
                "group": "Thiết bị công nghệ và điện tử",
                "value": 30,
            }
        ]

        event = generate_disaster_event(assets, [])

        self.assertEqual(event["asset_name"], "Laptop Dell")


if __name__ == "__main__":
    unittest.main()
