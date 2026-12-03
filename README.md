# Dynamic Nutrition Orchestrator

### 👥 **Team Members**

| Name             | GitHub Handle | Contribution                                                             | LinkedIn Account                                 |
|------------------|---------------|--------------------------------------------------------------------------|--------------------------------------------------|
| Shirina Daniel   | @shirinadan   | Deterministic macro calculation, recipe scaling, dietary restriction filtering, benchmark evaluation, automated testing, build the Streamlit UI | https://www.linkedin.com/in/shirinadan/                  |
| Lakshmi Jinkala  | @lakshmijinkala | Set up vector DB, Semantic ingredient retrieval | https://www.linkedin.com/in/lakshmijinkala               |
| Sadia Fathima    | @sluggysadi | Build the local recipe seed database and Multi-graph Agent | https://www.linkedin.com/in/sadiafathima         |
| Gesell Gonzalez  | @ggesell17 | Build the USDA FoodData Central API and incorporate Pydantic schemas | https://www.linkedin.com/in/gesell-gonzalez              |

---

## 🎯 **Project Highlights**

- Builds a local recipe database from source recipe documents and stores the normalized output in JSON and CSV files.
- Uses a deterministic macro engine to calculate calories, protein, carbohydrates, and fat from canonical per-100g nutrition values.
- Restricts meal selection by dietary rules such as vegetarian, vegan, dairy-free, nut-free, and gluten-free.
- Resolves raw ingredient strings to USDA FoodData Central records using a local search snapshot and validation set.
- Keeps evaluation reproducible by saving USDA candidates to disk and scoring against a labeled validation CSV instead of relying on a live API.

Relevant source files: [build_recipe_db.py](build_recipe_db.py), [src/nutrition_engine/meal_planner.py](src/nutrition_engine/meal_planner.py), [src/nutrition_engine/ingredient_matcher.py](src/nutrition_engine/ingredient_matcher.py), [scripts/snapshot_usda_candidates.py](scripts/snapshot_usda_candidates.py).

---

## 👩🏽‍💻 **Setup and Installation**

The project expects a local `.env` file with a USDA API key in the environment variable `USDA_API_KEY`. The configuration logic is in [src/nutrition_engine/config.py](src/nutrition_engine/config.py). The project is designed to read the key from the environment or from a repository-root `.env` file.

Manual verification required in a fresh environment:

```bash
pip install -r requirements.txt
```

To capture USDA candidates once and keep evaluation reproducible:

```bash
python scripts/snapshot_usda_candidates.py --validation
```

To run the matcher against the offline validation set:

```bash
python scripts/evaluate_matcher.py
```

To run the repository test suite:

```bash
pytest -q
```

The current repository state was checked with `pytest -q`, and it passed. The matcher evaluation was also reproduced with `python scripts/evaluate_matcher.py` and is reported in the Results section below.

---

## 🏗️ **Project Overview**

This project is a nutrition-planning and constraint-optimization system for high-protein Indian vegetarian meal planning. The repository description in [Challenge-Project-Overview.md](Challenge-Project-Overview.md) states that it is a Tool-Augmented Generation (TAG) system that combines local recipe templates with USDA nutrient density data and a deterministic arithmetic layer to prevent hallucinated macro calculations.

The repo implements that concept in three connected parts:

1. A local recipe seed database built from recipe source documents and stored in JSON and CSV files.
2. A deterministic macro engine that calculates nutritional totals from canonical per-100g values and scales ingredients to servings or nutrition targets.
3. A matcher that resolves raw ingredient names to USDA FDC records so the macro engine can operate on verified nutrition data rather than guessed values.

The most relevant implementation files are [build_recipe_db.py](build_recipe_db.py), [src/nutrition_engine/macro_math.py](src/nutrition_engine/macro_math.py), [src/nutrition_engine/scaling.py](src/nutrition_engine/scaling.py), [src/nutrition_engine/meal_planner.py](src/nutrition_engine/meal_planner.py), and [src/nutrition_engine/ingredient_matcher.py](src/nutrition_engine/ingredient_matcher.py).

The project overview also lists three success criteria:

- Mean absolute error below 2% across a full 7-day generation cycle.
- F1-score above 90% on a validation set of 30 common Indian vegetarian ingredients.
- 100% compliance with zero-repeat ingredient logic across consecutive 48-hour blocks.

Source: [Challenge-Project-Overview.md](Challenge-Project-Overview.md).

---

## 📊 **Data Exploration**

The repository contains a real data pipeline rather than a single static dataset.

Data sources and outputs in the repo:

- Local recipe bank: [data/recipes.json](data/recipes.json)
- Ingredient catalog: [data/ingredients.csv](data/ingredients.csv)
- USDA candidate snapshot: [data/usda_candidates.json](data/usda_candidates.json)
- Validation set for matcher evaluation: [data/validation_set.csv](data/validation_set.csv)
- USDA raw tables: [data/](data/)

The recipe database is built by [build_recipe_db.py](build_recipe_db.py). It normalizes recipe records and writes both the full list of recipe objects and a deduplicated flat list of ingredients. The code also records each ingredient’s example unit and numeric quantity flag.

The USDA search snapshot is created by [scripts/snapshot_usda_candidates.py](scripts/snapshot_usda_candidates.py). That script explains why the project stores a snapshot: USDA content can change over time, so the evaluation should be reproducible from a saved candidate set instead of a live API result.

The validation set is managed by [scripts/label_validation_set.py](scripts/label_validation_set.py) and is the ground truth used by [src/nutrition_engine/matcher_eval.py](src/nutrition_engine/matcher_eval.py). It labels raw ingredient names with an expected USDA FDC ID where appropriate.

---

## 🧠 **Model Development**

This project is not a traditional supervised-learning model with a training set and a learned classifier. The code describes a deterministic, rule-based macro and planning pipeline: it normalizes ingredient names, expands synonyms, filters composite ingredients, scores USDA candidates, and computes nutrition deterministically.

The relevant implementation files are:

- [src/nutrition_engine/ingredient_matcher.py](src/nutrition_engine/ingredient_matcher.py): normalization, synonym mapping, composite detection, candidate scoring, and accept-threshold decision.
- [src/nutrition_engine/usda_search.py](src/nutrition_engine/usda_search.py): adaptation layer between the search API and matcher Candidate objects.
- [src/nutrition_engine/semantic_ingredient_search.py](src/nutrition_engine/semantic_ingredient_search.py): local semantic candidate retrieval over ingredient names or individual recipe occurrences.
- [src/nutrition_engine/macro_math.py](src/nutrition_engine/macro_math.py): caloric and macronutrient totals from per-100g values.
- [src/nutrition_engine/meal_planner.py](src/nutrition_engine/meal_planner.py): diet-aware recipe selection and weekly planning logic.
- [src/nutrition_engine/benchmarks.py](src/nutrition_engine/benchmarks.py): benchmark cases and evaluation helper functions.

The project’s acceptance metric is an F1 score computed on a validation set of 30 items, with a target greater than 90%. The code enforces this in [src/nutrition_engine/matcher_eval.py](src/nutrition_engine/matcher_eval.py), where `meets_target` is defined as `f1 > 0.90`.

### Semantic retrieval

The project also maintains two local vector collections for candidate retrieval. The `recipe_ingredients` collection contains 126 unique ingredient names, while `recipe_ingredient_occurrences` preserves 165 recipe-specific ingredient slots. The contextual collection stores recipe name, cuisine, meal type, diet tags, neighboring ingredients, ingredient and recipe notes, quantities, source document, and instructions. Both collections use `sentence-transformers/all-MiniLM-L6-v2` and cosine distance.

Source: [src/nutrition_engine/semantic_ingredient_search.py](src/nutrition_engine/semantic_ingredient_search.py), [scripts/build_ingredient_vector_index.py](scripts/build_ingredient_vector_index.py), and [docs/task9_contextual_semantic_evaluation.md](docs/task9_contextual_semantic_evaluation.md).

Semantic retrieval returns recipe candidates only. A similarity score ranks candidates; it does not confirm ingredient identity or assign a USDA FDC ID.

---

## 📈 **Results & Key Findings**

### Original matcher evaluation

The original offline matcher was reproduced from the current repository code:

```bash
python scripts/evaluate_matcher.py
```

Current code output:

- Validation rows: 30
- True positives: 19
- False positives: 4
- False negatives: 0
- True negatives: 7
- Precision: 82.61%
- Recall: 100.00%
- F1: 90.48%
- Target (>90%): MET

Sources:

- Current code output: `python scripts/evaluate_matcher.py`.
- [scripts/evaluate_matcher.py](scripts/evaluate_matcher.py) and [src/nutrition_engine/matcher_eval.py](src/nutrition_engine/matcher_eval.py).
- [data/validation_set.csv](data/validation_set.csv) and [data/usda_candidates.json](data/usda_candidates.json).

The reproduced current snapshot produced four false positives:

- Brown rice
- Extra-firm tofu, cubed
- Low-fat Greek yogurt
- Unflavored whey protein

Source: current output from `python scripts/evaluate_matcher.py`.

This exact-ID result was also reported by [team_documents/Task 6 - Ingredient matching.md](team_documents/Task%206%20-%20Ingredient%20matching.md) as F1 90.48%, precision 82.61%, and recall 100.00%. That team document is a saved report.

### Latest Task 6B all-FDC evaluation

[evaluation_results/task_6b/README.md](evaluation_results/task_6b/README.md) identifies [evaluation_results/task_6b/all_fdc_ingredient_equivalence_20261118T045607Z/evaluation_report.md](evaluation_results/task_6b/all_fdc_ingredient_equivalence_20261118T045607Z/evaluation_report.md) as the current final Task 6B evaluation.

Its primary ambiguity-excluded ingredient-equivalence results are saved-report values:

| Metric | Original NLP | All-FDC |
|---|---:|---:|
| Precision | 88.89% | 90.91% |
| Recall | 94.12% | 100.00% |
| F1 | 91.43% | 95.24% |
| Accuracy | 88.46% | 93.10% |
| Assignment rate | 73.33% | 76.67% |
| Abstention rate | 26.67% | 23.33% |

Source: [evaluation_results/task_6b/all_fdc_ingredient_equivalence_20261118T045607Z/evaluation_report.md](evaluation_results/task_6b/all_fdc_ingredient_equivalence_20261118T045607Z/evaluation_report.md), saved report.

The all-FDC result excluded 1 ambiguous row from its denominator of 29 rows; the original NLP result excluded 4 ambiguous rows from its denominator of 26 rows. The reported totals are:

- Original NLP: TP 16, FP 2, TN 7, FN 1.
- All-FDC: TP 20, FP 2, TN 7, FN 0.

Under conservative all-30-row scoring in the same saved report:

- Original NLP F1: 82.05%.
- All-FDC F1: 93.02%.

Source: the same saved all-FDC evaluation report.

The saved report explicitly says that no matcher was rerun and no live USDA calls were made during this recalculation. It reused archived candidates and direct record details. Therefore, these equivalence-aware numbers are **saved-report results**, not independent current-code output.

#### Semantic retrieval: saved and reproduced observations

The Task 9 evaluation uses six qualitative ingredient queries: `moong dal`, `rajma`, `atta`, `ajwain`, `kala namak`, and `paneer`. It compares Phase 1 keyword candidates, the ingredient-only semantic index, and the contextual occurrence index. It reports no precision, recall, F1, or top-k accuracy because those measures require an independently reviewed retrieval label set.

For example, adding the supplied recipe context for `rajma` moved the exact `rajma` occurrence to rank 1. It also ranked `oil` and `low-fat paneer` from the same recipe at ranks 2 and 3, demonstrating that recipe context can add useful provenance but may promote unrelated neighboring ingredients.

Source: [evaluation_results/task_9/contextual_semantic_retrieval/evaluation_summary.md](evaluation_results/task_9/contextual_semantic_retrieval/evaluation_summary.md), [evaluation_results/task_9/contextual_semantic_retrieval/retrieval_comparison.md](evaluation_results/task_9/contextual_semantic_retrieval/retrieval_comparison.md), and [docs/task9_contextual_semantic_evaluation.md](docs/task9_contextual_semantic_evaluation.md).

The `rajma` context-aware result was independently reproduced from the current code:

- `rajma`: similarity 0.8470
- `oil`: similarity 0.8186
- `low-fat paneer`: similarity 0.8180

The ingredient-only reproduction for `rajma` returned `rajma` at 1.0000, `rajma, soaked overnight` at 0.7139, and `kasuri methi` at 0.4412. These similarity values are ranking signals, not confidence estimates or identity evidence.

---

### Limitations

- **The result clears the target narrowly.** The measured F1 is 90.48%, just 0.48 percentage points above the 90% threshold.
- **Some errors concern record choice, not ingredient identification.** For extra-firm tofu, low-fat Greek yogurt, and whey protein, the matcher found the intended food but selected a branded record instead of an available lab-analyzed record. 
- **The labels include judgment calls.** When multiple USDA records are defensible, one was selected for the validation set, with the rationale documented in the `notes` column of [data/validation_set.csv](data/validation_set.csv).
- **Validation set has no correct labeled record for hing, kasuri methi, and ajwain hing, kasuri methi, and ajwain.** The validation set marks these ingredients as having no correct record, and the matcher declines them. 
- **Semantic retrieval is candidate generation, not FDC-ID matching.** The Task 9 reports show useful local variants and recipe provenance, but similarity does not establish identity or nutrient equivalence.

---

## 🚀 **Next Steps**
- Work towards recipe generation, and overall incorporation of more recipes. 
- Improve the matcher by reviewing the remaining false positives shown in the evaluation output.
- Expand the label set or synonym rules as needed.

---

## 🙏 **Acknowledgements**

We want to thank our Challenge Advisor, Sakshi, for the opportunity to work on this project, and we want to thank our AI Studio Coach, Sai, for not just helping us in this endeavor, but also for being understanding and checking in on us

- Challenge Advisor: FNU Sakshi, sakshi.lindner@gmail.com
- AI Studio Coach: Sai Duddu
