import pytest

from nutrition_engine.macro_math import IngredientNotFoundError
from nutrition_engine.usda_macro import (
    USDAIngredientCalculator,
    select_usda_food,
    usda_queries_for_recipes,
)


def candidate(fdc_id, data_type, description, calories=100, protein=10, carbs=20, fat=3):
    return {
        "fdc_id": fdc_id,
        "data_type": data_type,
        "description": description,
        "calories_per_100g": calories,
        "protein_g_per_100g": protein,
        "carbs_g_per_100g": carbs,
        "fat_g_per_100g": fat,
    }


def test_exact_usda_branded_food_can_supply_spice_macros():
    calculator = USDAIngredientCalculator({
        "garam masala": [candidate(987, "Branded", "ACME GARAM MASALA")]
    })

    result = calculator("garam masala", 2)

    assert result.calories == 2.0
    assert result.source_fdc_id == 987
    assert result.source_data_type == "Branded"


def test_generic_usda_record_is_preferred_over_branded_record():
    selected = select_usda_food("olive oil", [
        candidate(2, "Branded", "Store Olive Oil"),
        candidate(1, "SR Legacy", "Oil, olive, salad or cooking"),
    ])

    assert selected["fdc_id"] == 1


def test_composite_branded_item_is_not_used_as_single_ingredient():
    selected = select_usda_food("curry leaves", [
        candidate(3, "Branded", "Coconut Curry Snack with Curry Leaves")
    ])

    assert selected is None


def test_unknown_food_still_raises_in_usda_calculator():
    calculator = USDAIngredientCalculator({})

    with pytest.raises(IngredientNotFoundError):
        calculator("unknown herb", 2)


def test_usda_query_collection_skips_explicit_zero_gram_items():
    recipes = [{
        "meal_type": "breakfast",
        "ingredients": [
            {"name": "oats", "quantity": 50, "unit": "g"},
            {"name": "green chili", "quantity": 0, "unit": "g"},
        ],
    }]

    assert usda_queries_for_recipes(recipes, ("breakfast",)) == ("oats raw",)