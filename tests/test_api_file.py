from decimal import Decimal

from API_File import USDAClient, _nutrient_amounts
from nutrition_engine import config


def test_usda_client_loads_key_from_git_ignored_dotenv(tmp_path, monkeypatch):
    env_file = tmp_path / ".env"
    env_file.write_text("USDA_API_KEY=local-test-key\n", encoding="utf-8")
    monkeypatch.delenv("USDA_API_KEY", raising=False)
    monkeypatch.setattr(config, "DEFAULT_ENV_PATH", env_file)

    client = USDAClient()

    assert client.api_key == "local-test-key"


def test_foundation_energy_value_is_used_when_legacy_energy_is_absent():
    nutrients = _nutrient_amounts({
        "foodNutrients": [
            {"nutrientId": 2047, "value": 379},
            {"nutrientId": 1003, "value": 13.15},
            {"nutrientId": 1005, "value": 67.7},
            {"nutrientId": 1004, "value": 6.52},
        ]
    })

    assert nutrients.calories == Decimal("379")


def test_legacy_energy_value_takes_precedence_over_atwater_values():
    nutrients = _nutrient_amounts({
        "foodNutrients": [
            {"nutrientId": 2047, "value": 379},
            {"nutrientId": 2048, "value": 380},
            {"nutrientId": 1008, "value": 381},
        ]
    })

    assert nutrients.calories == Decimal("381")