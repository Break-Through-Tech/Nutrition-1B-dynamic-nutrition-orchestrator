"""USDA FoodData Central lookup and deterministic macro calculation."""
from __future__ import annotations

import re
from typing import Mapping, Sequence

from .macro_math import IngredientNotFoundError, MacroTotals, round_macro, validate_quantity_g


USDA_DATA_TYPES = ("Foundation", "SR Legacy", "Survey (FNDDS)", "Branded")

# Recipe terms are mapped only to USDA query terms for the same food form.
USDA_QUERY_ALIASES = {
    "oats": "oats raw",
    "low fat greek yogurt": "yogurt greek low fat plain",
    "unflavored whey protein": "protein powder whey based",
    "mustard seeds": "mustard seed whole",
    "curry leaves": "curry leaves",
    "green chili": "peppers hot chili green raw",
    "minced ginger": "ginger root raw",
    "oil": "vegetable oil",
    "dry soya chunks": "textured vegetable protein dry",
    "green peas": "green peas raw",
    "brown rice": "brown rice raw",
    "onion": "onions raw",
    "tomato": "tomatoes red ripe raw",
    "tomato chopped": "tomatoes red ripe raw",
    "cucumber chopped": "cucumber with peel raw",
    "kala chana soaked overnight and boiled": "kala chana boiled",
    "mixed sprouts steamed": "mixed sprouts steamed",
    "olive oil": "olive oil",
    "lemon juice": "lemon juice raw",
    "garam masala": "garam masala",
    "chaat masala": "chaat masala",
}

_SOURCE_PRIORITY = {
    "Foundation": 0,
    "SR Legacy": 1,
    "Survey (FNDDS)": 2,
    "Branded": 3,
}
_COMPOSITE_BRANDED_TERMS = {"with", "coconut", "nuts", "sauce", "sprouted"}


def _normalize_search_text(value: str) -> str:
    return " ".join(re.sub(r"[^a-z0-9]+", " ", value.lower()).split())


def usda_query_for_ingredient(name: str) -> str:
    normalized = _normalize_search_text(name)
    return USDA_QUERY_ALIASES.get(normalized, normalized)


def usda_queries_for_recipes(
    recipes: Sequence[dict], meal_types: Sequence[str]
) -> tuple[str, ...]:
    queries = {
        usda_query_for_ingredient(ingredient.get("name", ""))
        for recipe in recipes
        if recipe.get("meal_type") in meal_types
        for ingredient in recipe.get("ingredients", [])
        if str(ingredient.get("unit", "")).strip().lower() in {"g", "gram", "grams"}
        and ingredient.get("quantity") is not None
        and float(ingredient["quantity"]) > 0
    }
    return tuple(sorted(query for query in queries if query))


def select_usda_food(query: str, candidates: Sequence[Mapping]) -> Mapping | None:
    """Select an exact-form candidate, preferring generic USDA records."""
    required_terms = set(_normalize_search_text(query).split())
    matches = []
    for candidate in candidates:
        description = _normalize_search_text(str(candidate.get("description", "")))
        terms = set(description.split())
        if not required_terms.issubset(terms):
            continue
        data_type = candidate.get("data_type")
        if data_type == "Branded":
            if _COMPOSITE_BRANDED_TERMS.intersection(terms - required_terms):
                continue
        if any(
            candidate.get(field) is None or float(candidate[field]) < 0
            for field in (
                "calories_per_100g",
                "protein_g_per_100g",
                "carbs_g_per_100g",
                "fat_g_per_100g",
            )
        ):
            continue
        matches.append(candidate)

    if not matches:
        return None
    return min(
        matches,
        key=lambda item: (
            _SOURCE_PRIORITY.get(str(item.get("data_type")), 99),
            str(item.get("description", "")).lower(),
            int(item.get("fdc_id", 0)),
        ),
    )


class USDAIngredientCalculator:
    """Calculate recipe macros only from records returned by USDA FDC."""

    def __init__(self, candidates_by_query: Mapping[str, Sequence[Mapping]]) -> None:
        self.candidates_by_query = candidates_by_query

    def __call__(self, ingredient_name: str, quantity_g: float) -> MacroTotals:
        grams = validate_quantity_g(quantity_g)
        query = usda_query_for_ingredient(ingredient_name)
        candidate = select_usda_food(query, self.candidates_by_query.get(query, ()))
        if candidate is None:
            raise IngredientNotFoundError(
                f"No exact USDA FoodData Central record found for '{ingredient_name}'."
            )

        scale = grams / 100.0
        return MacroTotals(
            ingredient=ingredient_name,
            quantity_g=round_macro(grams),
            calories=round_macro(float(candidate["calories_per_100g"]) * scale),
            protein_g=round_macro(float(candidate["protein_g_per_100g"]) * scale),
            carbs_g=round_macro(float(candidate["carbs_g_per_100g"]) * scale),
            fat_g=round_macro(float(candidate["fat_g_per_100g"]) * scale),
            source_fdc_id=int(candidate["fdc_id"]),
            source_data_type=str(candidate["data_type"]),
            source_description=str(candidate["description"]),
        )


async def fetch_usda_candidates(queries: Sequence[str]) -> tuple[dict, dict]:
    """Fetch USDA candidates once per query; return data and safe failure labels."""
    import asyncio

    from API_File import USDAClient

    semaphore = asyncio.Semaphore(5)
    async with USDAClient() as client:
        async def fetch_one(query: str) -> tuple[str, list[dict], str | None]:
            try:
                async with semaphore:
                    foods = await client.search_foods(
                        query,
                        page_size=20,
                        data_types=USDA_DATA_TYPES,
                    )
            except Exception as error:
                response = getattr(error, "response", None)
                status_code = getattr(response, "status_code", None)
                failure = type(error).__name__
                if status_code is not None:
                    failure = f"{failure} (HTTP {status_code})"
                return query, [], failure
            records = [
                {
                    "fdc_id": food.fdc_id,
                    "data_type": food.data_type,
                    "description": food.description,
                    "calories_per_100g": float(food.nutrients_per_100g.calories),
                    "protein_g_per_100g": float(food.nutrients_per_100g.protein_g),
                    "carbs_g_per_100g": float(food.nutrients_per_100g.carbs_g),
                    "fat_g_per_100g": float(food.nutrients_per_100g.fat_g),
                }
                for food in foods
            ]
            return query, records, None

        results = await asyncio.gather(*(fetch_one(query) for query in queries))

    candidates_by_query = {query: records for query, records, _ in results}
    failures = {
        query: failure
        for query, _, failure in results
        if failure is not None
    }
    return candidates_by_query, failures
