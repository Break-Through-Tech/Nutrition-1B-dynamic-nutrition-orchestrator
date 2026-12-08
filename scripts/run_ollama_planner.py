"""Generate a meal plan using local Ollama ranking and deterministic guardrails.

Example:
    python scripts/run_ollama_planner.py --days 2 --meal-types breakfast lunch
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from nutrition_engine.meal_planner import (  # noqa: E402
    MealPlanningAgent,
    OllamaBackend,
    WeeklyMealPlanRequest,
    load_recipes,
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default="llama3.2:3b")
    parser.add_argument("--endpoint", default="http://localhost:11434/api/generate")
    parser.add_argument("--timeout", type=float, default=120.0)
    parser.add_argument("--days", type=int, default=7)
    parser.add_argument("--servings", type=int, default=1)
    parser.add_argument("--meal-types", nargs="+", default=["breakfast", "lunch", "dinner"])
    parser.add_argument(
        "--restriction",
        action="append",
        choices=("vegetarian", "vegan", "dairy-free", "nut-free", "gluten-free"),
        default=None,
        help="May be repeated. Defaults to vegetarian.",
    )
    parser.add_argument("--exclude", action="append", default=[], help="Ingredient to exclude; repeatable.")
    parser.add_argument("--protein", type=float, default=140.0, help="Minimum daily protein in grams.")
    parser.add_argument("--max-calories", type=float, default=2000.0)
    parser.add_argument("--no-repeat-days", type=int, default=2)
    parser.add_argument("--output", type=Path, help="Optional path to save the plan JSON.")
    args = parser.parse_args()

    restrictions = tuple(args.restriction or ["vegetarian"])
    try:
        request = WeeklyMealPlanRequest(
            restrictions=restrictions,
            excluded_ingredients=tuple(args.exclude),
            meal_types=tuple(args.meal_types),
            days=args.days,
            servings=args.servings,
            target_protein_g_per_day=args.protein,
            max_calories_per_day=args.max_calories,
            no_repeat_days=args.no_repeat_days,
        )
    except ValueError as error:
        parser.error(str(error))

    agent = MealPlanningAgent(
        load_recipes(REPO_ROOT / "data" / "recipes.json"),
        backend=OllamaBackend(
            model=args.model,
            endpoint=args.endpoint,
            timeout_seconds=args.timeout,
        ),
    )
    plan = agent.plan_week(request).to_dict()
    rendered = json.dumps(plan, indent=2, ensure_ascii=False)

    if args.output:
        args.output.write_text(rendered + "\n", encoding="utf-8")
        print(f"Plan saved to {args.output}")
        print(f"Planner source: {plan['source']}")
        print(f"Weekly nutrition complete: {plan['weekly_totals']['complete']}")
        for warning in plan["warnings"]:
            print(f"Warning: {warning}", file=sys.stderr)
    else:
        print(rendered)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
