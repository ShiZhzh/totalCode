"""
Menu normalization service:
- OCR/menu token parsing
- synonym normalization
- dish mapping
- allergen merge
"""
from __future__ import annotations

import re
from typing import Any, Callable


DishLookupCallable = Callable[[str], dict[str, Any] | None]


SAFE_SYNONYM_MAP = {
    "番茄炒蛋": "西红柿鸡蛋",
    "西红柿炒蛋": "西红柿鸡蛋",
    "宫保鸡丁": "宫爆鸡丁",
    "宮保雞丁": "宫爆鸡丁",
    "肉夹膜": "肉夹馍",
    "肉夾饃": "肉夹馍",
    "凉皮子": "凉皮",
    "清蒸鲈鱼块": "清蒸鲈鱼",
}


ALLERGEN_KEYWORDS = {
    "蛋（鸡蛋）": ["鸡蛋", "蛋饼", "蛋花", "煎蛋", "炒蛋"],
    "花生": ["花生", "宫爆", "宫保"],
    "大豆（豆腐）": ["豆腐", "豆浆", "黄豆", "大豆", "豆皮", "豆干", "豆制品"],
    "鱼类蛋白（鲈鱼）": ["鱼", "鲈鱼", "三文鱼", "鳕鱼", "鲫鱼", "鱼片"],
    "甲壳类（河虾）": ["虾", "蟹", "贝", "甲壳"],
    "小麦（凉皮/饼）": ["凉皮", "饼", "面", "面条", "馍", "粉", "小麦"],
    "芝麻（凉皮调料）": ["芝麻", "麻酱"],
}


class MenuNormalizer:
    def __init__(self, dish_lookup_fn: DishLookupCallable | None = None):
        self.dish_lookup_fn = dish_lookup_fn

    def normalize(self, ocr_text: str, menu_items: list[str]) -> dict[str, Any]:
        candidates = self._extract_candidates(ocr_text, menu_items)
        normalized_items: list[dict[str, Any]] = []
        merged_allergens: list[str] = []
        matched_dishes: list[str] = []

        for raw in candidates:
            item = self._normalize_single(raw)
            normalized_items.append(item)
            for allergen in item["allergens"]:
                if allergen not in merged_allergens:
                    merged_allergens.append(allergen)
            if item["mappedDishName"] and item["mappedDishName"] not in matched_dishes:
                matched_dishes.append(item["mappedDishName"])

        summary = {
            "candidateCount": len(candidates),
            "normalizedCount": len(normalized_items),
            "matchedDishCount": len(matched_dishes),
            "matchedDishNames": matched_dishes,
            "mergedAllergens": merged_allergens,
        }
        return {"items": normalized_items, "summary": summary}

    def _normalize_single(self, raw_item: str) -> dict[str, Any]:
        cleaned = self._clean_text(raw_item)
        canonical = SAFE_SYNONYM_MAP.get(cleaned, cleaned)
        used_synonym = canonical != cleaned
        allergens = self._infer_allergens(canonical)
        mapped = self._lookup(canonical)

        confidence = 0.55
        mapping_source = "raw"
        mapped_dish_name = ""
        calories = None
        dish_id = None
        if used_synonym:
            confidence += 0.15
            mapping_source = "synonym"
        if mapped:
            dish_id = mapped.get("dishId")
            mapped_dish_name = str(mapped.get("dishName") or "")
            calories = mapped.get("caloriesPer100g")
            for allergen in mapped.get("allergens", []):
                if allergen and allergen not in allergens:
                    allergens.append(allergen)
            confidence += 0.3
            mapping_source = "db_mapped" if not used_synonym else "synonym+db_mapped"

        return {
            "rawItem": raw_item,
            "normalizedText": cleaned,
            "canonicalName": canonical,
            "mappedDishName": mapped_dish_name,
            "dishId": dish_id,
            "caloriesPer100g": calories,
            "allergens": allergens,
            "mappingSource": mapping_source,
            "confidence": round(min(confidence, 0.98), 2),
        }

    def _lookup(self, normalized_name: str) -> dict[str, Any] | None:
        lookup_fn = self.dish_lookup_fn
        if lookup_fn is None:
            from database.agent_menu_dao import lookup_menu_item

            lookup_fn = lookup_menu_item
        try:
            return lookup_fn(normalized_name)
        except Exception:
            return None

    @staticmethod
    def _extract_candidates(ocr_text: str, menu_items: list[str]) -> list[str]:
        candidates = [str(item).strip() for item in menu_items if str(item).strip()]
        if ocr_text.strip():
            raw_tokens = re.split(r"[\n,，、;；|/]+", ocr_text)
            for token in raw_tokens:
                token = token.strip()
                if token:
                    candidates.append(token)
        dedup: list[str] = []
        for item in candidates:
            if item not in dedup:
                dedup.append(item)
        return dedup

    @staticmethod
    def _clean_text(text: str) -> str:
        cleaned = text.strip()
        cleaned = re.sub(r"[¥￥]?\d+(\.\d+)?\s*元?", "", cleaned)
        cleaned = re.sub(r"\([^)]*\)", "", cleaned)
        cleaned = re.sub(r"（[^）]*）", "", cleaned)
        for noise in ["大份", "小份", "中份", "套餐", "加辣", "微辣", "特辣", "免辣", "推荐", "招牌"]:
            cleaned = cleaned.replace(noise, "")
        cleaned = re.sub(r"\s+", "", cleaned)
        return cleaned

    @staticmethod
    def _infer_allergens(text: str) -> list[str]:
        allergens: list[str] = []
        for allergen_name, keywords in ALLERGEN_KEYWORDS.items():
            if any(keyword in text for keyword in keywords):
                allergens.append(allergen_name)
        return allergens

