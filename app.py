import asyncio
import json
import sys
from pathlib import Path

import streamlit as st


PROJECT_ROOT = Path(__file__).resolve().parent
SRC_PATH = PROJECT_ROOT / "src"
if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))


from nutrition_engine import (
    load_recipes,
    MealPlanningAgent,
    OllamaBackend,
    WeeklyMealPlanRequest,
)
from nutrition_engine.usda_macro import (
    USDAIngredientCalculator,
    fetch_usda_candidates,
    usda_queries_for_recipes,
)


RECIPES_PATH = PROJECT_ROOT / "data" / "recipes.json"
LOGO_PATH = PROJECT_ROOT / "assets" / "project_logo.png"



# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------


st.set_page_config(
    page_title="Nutrition Planner",
    page_icon=str(LOGO_PATH),
    layout="wide",
)


st.logo(LOGO_PATH, size="large")


@st.cache_data(ttl=86400, show_spinner=False)
def load_usda_candidates(queries, cache_version):
    return asyncio.run(fetch_usda_candidates(queries))



# --------------------------------------------------
# ACCESSIBLE COLOR SYSTEM
# --------------------------------------------------


st.markdown(
    """
    <style>
    :root {
        --black: #000000;
        --white: #FFFFFF;
        --blue: #213E57;
        --burgundy: #65081F;
        --burgundy-light: #C87F90;
        --light-blue: #C8D9F0;
        --cream: #F1F0EE;
        --peach: #FEC097;
    }


    .stApp,
    [data-testid="stAppViewContainer"],
    [data-testid="stHeader"] {
        background-color: var(--white);
        color: var(--black);
    }


    [data-testid="stLogo"] img {
        max-height: 72px;
        width: auto;
        object-fit: contain;
    }


    h1, h2, h3, h4, h5, h6 {
        color: var(--black) !important;
        font-weight: 700;
        letter-spacing: -0.02em;
    }


    p, li,
    .stMarkdown p,
    .stMarkdown li,
    .stMarkdown strong,
    .stMarkdown b,
    strong, b,
    [data-testid="stCaptionContainer"] p {
        color: var(--black);
        line-height: 1.55;
    }


    /* ---------------- SIDEBAR ---------------- */

    [data-testid="stSidebar"],
    [data-testid="stSidebar"] [data-testid="stSidebarContent"] {
        background-color: var(--blue);
    }


    [data-testid="stSidebar"] {
        border-right: 2px solid var(--black);
    }


    [data-testid="stSidebar"] h1,
    [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] h3,
    [data-testid="stSidebar"] p,
    [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] span,
    [data-testid="stSidebar"] [data-testid="stCaptionContainer"] p,
    [data-testid="stSidebar"] [data-testid="stCheckbox"] label {
        color: var(--white);
    }

    span[data-baseweb="tag"] {
        background-color: var(--light-blue) !important;
        color: var(--black) !important;
    }

    [data-baseweb="popover"] li:hover,
    [data-baseweb="menu"] li:hover {
        background-color: var(--light-blue) !important;
        color: var(--black) !important;
    }


    [data-testid="stSidebar"] input {
        background-color: var(--white);
        color: var(--black);
        border: 2px solid var(--black);
        border-radius: 8px;
    }


    [data-testid="stSidebar"] input::placeholder {
        color: var(--black);
        opacity: 1;
    }


    [data-testid="stSidebar"] [data-baseweb="select"] > div {
        background-color: var(--white);
        border: 2px solid var(--black);
        border-radius: 8px;
    }


    [data-testid="stSidebar"] [data-baseweb="select"] * {
        color: var(--black);
    }

    [data-testid="stSidebar"] [data-baseweb="select"] svg,
    [data-testid="stSidebar"] [data-baseweb="select"] button[aria-label*="Clear"] svg,
    [data-testid="stSidebar"] [data-baseweb="select"] button[aria-label*="clear"] svg {
        color: var(--burgundy);
        fill: var(--burgundy);
        stroke: var(--burgundy);
    }


    [data-testid="stSidebar"] [data-baseweb="tag"] {
        background-color: var(--light-blue);
        color: var(--black);
    }


    [data-testid="stSidebar"] [data-baseweb="slider"] div {
        background-color: var(--light-blue);
    }

    [data-testid="stSidebar"] [data-baseweb="slider"],
    [data-testid="stSidebar"] [data-baseweb="slider"] * {
        color: var(--black) !important;
    }


    [data-testid="stSidebar"] [role="slider"] {
        background-color: var(--white);
        border: 2px solid var(--black);
    }


    /* ---------------- BUTTONS ---------------- */

    .stButton > button[kind="primary"],
    .stDownloadButton > button {
        background-color: var(--burgundy);
        color: var(--white);
        border: 2px solid var(--burgundy);
        border-radius: 10px;
        font-weight: 700;
        min-height: 44px;
        padding: 0.55rem 1.25rem;
    }

    .stDownloadButton > button,
    .stDownloadButton > button * {
        color: var(--white) !important;
    }


    .stButton > button[kind="primary"]:hover,
    .stDownloadButton > button:hover {
        background-color: var(--burgundy-light);
        border-color: var(--black);
        color: var(--white);
    }

    .stButton > button[kind="primary"]:hover,
    .stButton > button[kind="primary"]:hover *,
    .stDownloadButton > button:hover,
    .stDownloadButton > button:hover * {
        color: var(--white) !important;
    }

    .stDownloadButton > button:hover,
    .stDownloadButton > button:hover * {
        color: var(--white) !important;
    }


    .stButton > button[kind="secondary"] {
        background-color: var(--light-blue);
        color: var(--black);
        border: 2px solid var(--black);
        border-radius: 10px;
        font-weight: 600;
        min-height: 44px;
    }

    .stButton > button[kind="secondary"],
    .stButton > button[kind="secondary"] * {
        color: var(--black) !important;
    }


    .stButton > button[kind="secondary"]:hover {
        background-color: var(--burgundy-light);
        color: var(--white);
        border-color: var(--black);
    }

    .stButton > button[kind="secondary"]:hover,
    .stButton > button[kind="secondary"]:hover * {
        color: var(--white) !important;
    }


    [data-testid="stSidebar"] .stButton > button {
        background-color: var(--burgundy);
        color: var(--white);
        border: 2px solid var(--burgundy);
        border-radius: 10px;
        font-weight: 700;
        min-height: 44px;
    }


    [data-testid="stSidebar"] .stButton > button,
    [data-testid="stSidebar"] .stButton > button * {
        color: var(--white) !important;
    }


    [data-testid="stSidebar"] .stButton > button:hover {
        background-color: var(--burgundy-light);
        color: var(--white);
        border-color: var(--black);
    }

    [data-testid="stSidebar"] .stButton > button:hover,
    [data-testid="stSidebar"] .stButton > button:hover * {
        color: var(--white) !important;
    }

    [data-testid="stSidebar"] .stButton > button:active {
        background-color: var(--burgundy);
        color: var(--white);
        border-color: var(--burgundy);
    }


    .stButton > button:disabled,
    .stDownloadButton > button:disabled {
        background-color: var(--white);
        color: var(--black);
        border: 2px solid var(--black);
        cursor: not-allowed;
        opacity: 1;
    }


    /* ---------------- METRICS ---------------- */

    [data-testid="stMetric"] {
        background-color: var(--white);
        border: 1px solid var(--burgundy);
        border-left: 5px solid var(--burgundy);
        border-radius: 12px;
        padding: 16px;
        box-shadow: none;
    }


    [data-testid="stMetricLabel"],
    [data-testid="stMetricLabel"] *,
    [data-testid="stMetricValue"] {
        color: var(--black) !important;
    }


    /* ---------------- EXPANDERS / CONTAINERS ---------------- */

    [data-testid="stExpander"] {
        background-color: var(--light-blue);
        border: 1px solid var(--burgundy);
        border-radius: 12px;
    }


    [data-testid="stExpander"] summary,
    [data-testid="stExpander"] summary * {
        color: var(--black) !important;
        font-weight: 700;
    }

    [data-testid="stExpander"] p,
    [data-testid="stExpander"] li,
    [data-testid="stExpander"] span,
    [data-testid="stExpander"] strong,
    [data-testid="stExpander"] b {
        color: var(--black) !important;
    }


    [data-testid="stExpander"] summary:hover {
        background-color: var(--light-blue);
    }


    [data-testid="stVerticalBlockBorderWrapper"] {
        background-color: var(--white);
        border: 1px solid var(--burgundy);
        border-radius: 12px;
        padding: 12px;
        box-shadow: none;
    }


    /* ---------------- TABS ---------------- */

    button[role="tab"] {
        color: var(--black) !important;
        font-weight: 600;
    }


    button[role="tab"][aria-selected="true"] {
        color: var(--black) !important;
        border-bottom: 3px solid var(--burgundy);
    }


    /* ---------------- INPUTS ---------------- */

    .stTextInput input,
    .stNumberInput input {
        background-color: var(--white);
        color: var(--black);
        border: 2px solid var(--black);
        border-radius: 8px;
    }


    .stTextInput input::placeholder {
        color: var(--black);
        opacity: 1;
    }


    .stTextInput input:focus,
    .stNumberInput input:focus {
        border-color: var(--burgundy);
    }


    /* ---------------- ALERTS ---------------- */

    [data-testid="stAlert"] {
        background-color: var(--white) !important;
        border: 2px solid var(--burgundy) !important;
        border-radius: 10px;
    }


    [data-testid="stAlert"] p,
    [data-testid="stAlert"] span,
    [data-testid="stAlert"] strong,
    [data-testid="stAlert"] li,
    [data-testid="stAlert"] svg {
        color: var(--black) !important;
        fill: var(--black) !important;
    }

    [data-testid="stAlertSuccess"],
    [data-testid="stAlertWarning"] {
        background-color: var(--peach) !important;
        border: 2px solid var(--burgundy) !important;
    }

    [data-testid="stAlertSuccess"] *,
    [data-testid="stAlertWarning"] * {
        border-color: var(--burgundy);
    }

    [data-testid="stAlertSuccess"] > div,
    [data-testid="stAlertSuccess"] > div > div,
    [data-testid="stAlertWarning"] > div,
    [data-testid="stAlertWarning"] > div > div {
        background-color: var(--peach) !important;
    }


    /* ---------------- LINKS ---------------- */

    a,
    .stMarkdown a {
        color: var(--black);
        text-decoration: underline;
        text-underline-offset: 2px;
    }


    a:hover,
    .stMarkdown a:hover {
        color: var(--burgundy);
    }


    /* ---------------- DATAFRAME ---------------- */

    [data-testid="stDataFrame"] {
        border: 1px solid var(--burgundy);
        border-radius: 10px;
        overflow: hidden;
    }


    /* ---------------- SCROLLBAR ---------------- */

    ::-webkit-scrollbar {
        width: 12px;
        height: 12px;
    }


    ::-webkit-scrollbar-track {
        background: var(--cream);
    }


    ::-webkit-scrollbar-thumb {
        background: var(--cream);
        border: none;
        border-radius: 8px;
    }


    ::-webkit-scrollbar-thumb:hover {
        background: var(--cream);
        border: none;
    }


    * {
        scrollbar-color: var(--cream) var(--cream);
    }


    /* ---------------- CHECKBOX / RADIO ---------------- */

    [data-testid="stCheckbox"] label,
    [data-testid="stRadio"] label {
        color: var(--black);
    }


    [data-testid="stSidebar"] [data-testid="stCheckbox"] label {
        color: var(--white);
    }


    /* ---------------- FOCUS ---------------- */

    button:focus-visible,
    a:focus-visible,
    input:focus-visible,
    textarea:focus-visible,
    [role="slider"]:focus-visible,
    [role="checkbox"]:focus-visible,
    [role="tab"]:focus-visible {
        outline: 3px solid var(--black) !important;
        outline-offset: 3px !important;
    }


    [data-testid="stSidebar"] button:focus-visible,
    [data-testid="stSidebar"] input:focus-visible,
    [data-testid="stSidebar"] [role="slider"]:focus-visible {
        outline-color: var(--white) !important;
    }


    @media (prefers-reduced-motion: reduce) {
        *,
        *::before,
        *::after {
            animation-duration: 0.01ms !important;
            animation-iteration-count: 1 !important;
            transition-duration: 0.01ms !important;
            scroll-behavior: auto !important;
        }
    }


    @media (max-width: 768px) {
        [data-testid="stMetric"] {
            padding: 12px;
        }


        [data-testid="stVerticalBlockBorderWrapper"] {
            padding: 8px;
        }


        h1 {
            font-size: 2rem;
        }
    }


    </style>
    """,
    unsafe_allow_html=True,
)



# --------------------------------------------------
# PAGE HEADER
# --------------------------------------------------


st.title("Dynamic Nutrition Planner")


st.caption(
    "Generate and verify a personalized 7-day meal plan."
)



# --------------------------------------------------
# SIDEBAR: MEAL PLAN SETTINGS
# --------------------------------------------------


st.sidebar.header("Meal Plan Settings")


restrictions = st.sidebar.multiselect(
    "Dietary restrictions",
    ["vegetarian", "vegan", "dairy free", "nut free", "gluten free"],
)


meal_types = st.sidebar.multiselect(
    "Meals per day",
    ["breakfast", "lunch", "dinner", "snack"],
    default=["breakfast", "lunch", "dinner"],
)


excluded_text = st.sidebar.text_input(
    "Excluded ingredients",
    placeholder="mushroom, egg",
)


excluded = tuple(
    value.strip()
    for value in excluded_text.split(",")
    if value.strip()
)


days = st.sidebar.slider(
    "Days",
    min_value=1,
    max_value=14,
    value=7,
)


servings = st.sidebar.number_input(
    "Servings",
    min_value=1,
    max_value=12,
    value=1,
)


no_repeat_days = st.sidebar.slider(
    "No-repeat period",
    min_value=0,
    max_value=7,
    value=2,
)


protein_target = st.sidebar.number_input(
    "Daily protein target (grams)",
    min_value=10.0,
    max_value=500.0,
    value=140.0,
)


calorie_cap = st.sidebar.number_input(
    "Daily calorie cap",
    min_value=500.0,
    max_value=5000.0,
    value=2000.0,
)


use_ollama = st.sidebar.checkbox(
    "Use local Ollama recipe ranking",
    value=False,
)


generate = st.sidebar.button(
    "Generate Meal Plan",
    type="secondary",
)



# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------


def format_macro(value, unit):
    if value is None:
        return "Unavailable"


    return f"{value:,.1f} {unit}"



def format_quantity(ingredient):
    quantity = ingredient.get("quantity")
    unit = ingredient.get("unit")
    quantity_text = ingredient.get("quantity_text")


    if quantity is not None:
        if unit:
            return f"{quantity:g} {unit}"


        return f"{quantity:g}"


    return quantity_text or "Quantity not specified"



# --------------------------------------------------
# LOAD RECIPE DATABASE
# --------------------------------------------------


try:
    recipes = load_recipes(RECIPES_PATH)


except (OSError, json.JSONDecodeError, ValueError) as error:
    st.error(f"Could not load the recipe database: {error}")
    st.stop()



# --------------------------------------------------
# VALIDATE USER INPUT
# --------------------------------------------------


if not generate:
    st.info(
        "Configure your preferences, then select Generate Meal Plan."
    )
    st.stop()


if not meal_types:
    st.warning("Select at least one meal type.")
    st.stop()



# --------------------------------------------------
# CREATE MEAL PLAN REQUEST
# --------------------------------------------------


try:
    request = WeeklyMealPlanRequest(
        restrictions=tuple(restrictions),
        excluded_ingredients=excluded,
        meal_types=tuple(meal_types),
        days=int(days),
        servings=int(servings),
        target_protein_g_per_day=float(protein_target),
        max_calories_per_day=float(calorie_cap),
        no_repeat_days=int(no_repeat_days),
    )


except ValueError as error:
    st.error(str(error))
    st.stop()



# --------------------------------------------------
# INITIALIZE MEAL PLANNING AGENT
# --------------------------------------------------


usda_queries = usda_queries_for_recipes(recipes, meal_types)
try:
    with st.spinner("Looking up ingredient nutrition in USDA FoodData Central..."):
        usda_candidates, usda_lookup_failures = load_usda_candidates(
            usda_queries,
            cache_version=2,
        )
except Exception as error:
    usda_candidates = {}
    usda_lookup_failures = {"USDA": type(error).__name__}

if usda_lookup_failures:
    st.warning(
        "Some USDA lookups failed. Those ingredients will be excluded from "
        "partial macro totals and listed as unresolved."
    )
    with st.expander(f"USDA lookups to retry ({len(usda_lookup_failures)})"):
        for query, reason in usda_lookup_failures.items():
            st.caption(f"{query}: {reason}")

macro_calculator = USDAIngredientCalculator(usda_candidates)


if use_ollama:
    agent = MealPlanningAgent(
        recipes,
        macro_calculator=macro_calculator,
        backend=OllamaBackend(
            timeout_seconds=30.0,
        ),
    )


else:
    agent = MealPlanningAgent(recipes, macro_calculator=macro_calculator)



# --------------------------------------------------
# GENERATE MEAL PLAN
# --------------------------------------------------


result = agent.plan_week(request)



# --------------------------------------------------
# WEEKLY SUMMARY
# --------------------------------------------------


st.subheader("Weekly Summary")


totals = result.weekly_totals

if not totals["complete"]:
    st.warning(
        "Partial USDA totals are shown where records were found. Unresolved "
        "ingredients are excluded, so nutrition targets are not verified."
    )


weekly_columns = st.columns(4)


weekly_columns[0].metric(
    "Calories",
    format_macro(totals["calories"], "kcal"),
)


weekly_columns[1].metric(
    "Protein",
    format_macro(totals["protein_g"], "g"),
)


weekly_columns[2].metric(
    "Carbohydrates",
    format_macro(totals["carbs_g"], "g"),
)


weekly_columns[3].metric(
    "Fat",
    format_macro(totals["fat_g"], "g"),
)



st.success(f"Planner source: {result.source}")



# --------------------------------------------------
# DAILY MEAL PLANS
# --------------------------------------------------


tabs = st.tabs(
    [f"Day {day['day']}" for day in result.days]
)


for tab, day in zip(tabs, result.days):


    with tab:


        nutrition = day["nutrition"]


        st.subheader("Daily Nutrition")


        daily_columns = st.columns(4)


        daily_columns[0].metric(
            "Calories",
            format_macro(nutrition["calories"], "kcal"),
        )


        daily_columns[1].metric(
            "Protein",
            format_macro(nutrition["protein_g"], "g"),
        )


        daily_columns[2].metric(
            "Carbohydrates",
            format_macro(nutrition["carbs_g"], "g"),
        )


        daily_columns[3].metric(
            "Fat",
            format_macro(nutrition["fat_g"], "g"),
        )



        # Nutrition target status


        if nutrition["targets_met"] is True:
            st.success("Daily nutrition targets met")


        elif nutrition["targets_met"] is False:
            st.error("Daily nutrition targets not met")


        else:
            st.warning(
                "Daily target compliance cannot be verified"
            )



        # Daily warnings


        if day["warnings"]:


            with st.expander("Daily Warnings"):


                for warning in day["warnings"]:
                    st.warning(warning)



        # Empty day handling


        if not day["meals"]:
            st.info(
                "No meals could be assigned to this day."
            )
            continue



        # Individual meals


        for meal in day["meals"]:


            with st.container(border=True):


                recipe = meal["recipe"]
                meal_nutrition = meal["nutrition"]


                st.subheader(recipe["name"])


                st.caption(
                    meal["meal_type"].title()
                )



                # Individual meal macros


                meal_columns = st.columns(4)


                meal_columns[0].metric(
                    "Calories",
                    format_macro(
                        meal_nutrition["calories"], "kcal"
                    ),
                )


                meal_columns[1].metric(
                    "Protein",
                    format_macro(
                        meal_nutrition["protein_g"], "g"
                    ),
                )


                meal_columns[2].metric(
                    "Carbohydrates",
                    format_macro(
                        meal_nutrition["carbs_g"], "g"
                    ),
                )


                meal_columns[3].metric(
                    "Fat",
                    format_macro(
                        meal_nutrition["fat_g"], "g"
                    ),
                )



                # Macro verification


                if not meal_nutrition["complete"]:


                    unresolved = ", ".join(
                        meal_nutrition["unresolved_ingredients"]
                    )


                    st.warning(
                        "Partial USDA macro totals; unresolved ingredients are "
                        f"excluded: {unresolved}"
                    )

                if meal_nutrition["usda_sources"]:
                    with st.expander("USDA nutrition records"):
                        for source in meal_nutrition["usda_sources"]:
                            st.caption(
                                f"{source['ingredient']}: {source['description']} "
                                f"({source['data_type']}, FDC {source['fdc_id']})"
                            )



                # Ingredients


                st.markdown("**Ingredients**")


                for ingredient in recipe["ingredients"]:


                    st.write(
                        f"- {ingredient.get('name', 'Unnamed ingredient')}: "
                        f"{format_quantity(ingredient)}"
                    )



                # Cooking instructions


                instructions = recipe.get("instructions", [])


                if instructions:


                    st.markdown("**Instructions**")


                    for index, instruction in enumerate(
                        instructions,
                        start=1,
                    ):


                        st.write(
                            f"{index}. {instruction}"
                        )



# --------------------------------------------------
# MACRO VERIFICATION LOG
# --------------------------------------------------


verification_log = []


for day in result.days:


    for meal in day["meals"]:


        nutrition = meal["nutrition"]


        verification_log.append({


            "day": day["day"],


            "meal": meal["meal_type"],


            "recipe": meal["recipe"]["name"],


            "calories": nutrition["calories"],


            "protein_g": nutrition["protein_g"],


            "carbs_g": nutrition["carbs_g"],


            "fat_g": nutrition["fat_g"],


            "verified": nutrition["complete"],


            "unresolved": ", ".join(
                nutrition["unresolved_ingredients"]
            ),


        })



with st.expander(
    "Real-Time Macro Verification Log",
    expanded=True,
):


    if verification_log:


        st.dataframe(
            verification_log,
            use_container_width=True,
            hide_index=True,
        )


    else:


        st.info(
            "No macro records were generated."
        )



# --------------------------------------------------
# PLANNER WARNINGS
# --------------------------------------------------


if result.warnings:


    with st.expander("Planner Warnings"):


        for warning in result.warnings:
            st.warning(warning)



# --------------------------------------------------
# REJECTED RECIPES
# --------------------------------------------------


if result.rejected:


    with st.expander("Excluded Recipes"):


        for rejected in result.rejected:


            st.write(
                f"{rejected['recipe_id']}: "
                f"{rejected['reason']}"
            )



# --------------------------------------------------
# DOWNLOAD MEAL PLAN
# --------------------------------------------------


st.download_button(
    "Download Meal Plan",
    data=json.dumps(
        result.to_dict(),
        indent=2,
        ensure_ascii=False,
    ),
    file_name="meal-plan.json",
    mime="application/json",
)