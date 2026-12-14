import unittest

from logic_r2 import get_scenarios_for_assets


class Round2ScenarioTests(unittest.TestCase):
    def test_fridge_gets_electronics_scenarios_not_vehicle_or_home_scenarios(self):
        assets = [
            {
                "name": "tủ lạnh",
                "group": "Nhà ở và tài sản trong nhà",
                "value": 20,
            }
        ]

        scenarios = get_scenarios_for_assets(assets, max_scenarios=4)

        self.assertEqual({scenario["id"] for scenario in scenarios}, {"R7", "R8", "R9", "R10"})
        self.assertTrue(all(scenario["related_asset"] == "tủ lạnh" for scenario in scenarios))
        self.assertTrue(all("tủ lạnh" in scenario["title"].lower() for scenario in scenarios))

    def test_vehicle_assets_receive_only_vehicle_scenarios(self):
        assets = [
            {
                "name": "Xe máy Honda Vision",
                "group": "Phương tiện di chuyển",
                "value": 56,
            }
        ]

        scenarios = get_scenarios_for_assets(assets, max_scenarios=4)

        self.assertEqual(
            {scenario["id"] for scenario in scenarios},
            {"R4", "R5", "R6", "R12"},
        )

    def test_house_asset_gets_four_general_scenarios(self):
        assets = [
            {
                "name": "nhà ở",
                "group": "Nhà ở và tài sản trong nhà",
                "value": 560,
            }
        ]

        scenarios = get_scenarios_for_assets(assets, max_scenarios=4)

        self.assertEqual(len(scenarios), 4)
        self.assertEqual(
            {scenario["id"] for scenario in scenarios},
            {"R1", "R3", "R11", "R13"},
        )

    def test_scenarios_are_distributed_across_multiple_assets(self):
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
        ]

        scenarios = get_scenarios_for_assets(assets, max_scenarios=4)
        related_assets = [scenario["related_asset"] for scenario in scenarios]

        self.assertEqual(related_assets.count("Laptop Dell"), 2)
        self.assertEqual(related_assets.count("Xe máy Honda Vision"), 2)

    def test_unknown_asset_group_does_not_get_unrelated_fallback_scenarios(self):
        scenarios = get_scenarios_for_assets(
            [{"name": "Tài sản lạ", "group": "Nhóm chưa hỗ trợ"}],
            max_scenarios=4,
        )

        self.assertEqual(scenarios, [])


if __name__ == "__main__":
    unittest.main()
