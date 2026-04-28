import unittest

from services.menu_normalizer import MenuNormalizer


class MenuNormalizerTestCase(unittest.TestCase):
    def test_synonym_mapping_and_allergen_merge(self):
        def fake_lookup(name: str):
            if name == "西红柿鸡蛋":
                return {
                    "dishId": 12,
                    "dishName": "西红柿鸡蛋",
                    "caloriesPer100g": 90.0,
                    "allergens": ["蛋（鸡蛋）"],
                }
            if name == "凉皮":
                return {
                    "dishId": 37,
                    "dishName": "凉皮",
                    "caloriesPer100g": 120.0,
                    "allergens": ["小麦（凉皮/饼）", "花生（凉皮调料）"],
                }
            return None

        normalizer = MenuNormalizer(dish_lookup_fn=fake_lookup)
        out = normalizer.normalize(
            ocr_text="番茄炒蛋 18元, 凉皮 16元",
            menu_items=["宫保鸡丁", "番茄炒蛋"],
        )
        items = out["items"]
        summary = out["summary"]

        self.assertGreaterEqual(len(items), 3)
        self.assertIn("蛋（鸡蛋）", summary["mergedAllergens"])
        self.assertIn("小麦（凉皮/饼）", summary["mergedAllergens"])
        mapped_names = [i["mappedDishName"] for i in items]
        self.assertIn("西红柿鸡蛋", mapped_names)


if __name__ == "__main__":
    unittest.main()

