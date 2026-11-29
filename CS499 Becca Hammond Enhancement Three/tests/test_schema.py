# Becca Hammond
# CS499 Enhancement Three - Databases
# 11/23/2026
# Version 3.0
#
# Purpose: Unit tests for the schema rules. The same schema is installed on
# MongoDB by setup_database.py. test_mongodb_integration.py checks that the
# server enforces it the same way.

import datetime

import pytest

from conftest import NEW_ANIMAL, SAMPLE_ANIMALS
from grazioso.data.schema import (ANIMAL_SCHEMA, RESCUE_PROFILE_SCHEMA, _matches_type,
                                  check_document)


def test_valid_animal_passes():
    assert check_document(ANIMAL_SCHEMA, NEW_ANIMAL) == []


def test_every_sample_animal_passes():
    for animal in SAMPLE_ANIMALS:
        assert check_document(ANIMAL_SCHEMA, animal) == [], animal["name"]


def test_missing_fields_are_all_reported():
    problems = check_document(ANIMAL_SCHEMA, {"name": "Rex"})
    assert len([p for p in problems if p.endswith("is required")]) == 7


@pytest.mark.parametrize("field,value,expected", [
    ("age_upon_outcome_in_weeks", "40", "must be number"),
    ("age_upon_outcome_in_weeks", -7.04, "at least 0"),
    ("age_upon_outcome_in_weeks", 5000, "at most"),
    ("location_lat", 91, "at most 90"),
    ("location_long", -181, "at least -180"),
    ("sex_upon_outcome", "Male", "must be one of"),
    ("animal_type", "Dragon", "must be one of"),
    ("breed", "", "can't be empty"),
    ("age_upon_outcome_in_weeks", True, "must be number"),
])
def test_bad_values_are_reported(field, value, expected):
    problems = check_document(ANIMAL_SCHEMA, dict(NEW_ANIMAL, **{field: value}))
    assert any(expected in problem for problem in problems), problems


def test_date_of_birth_can_be_date_or_text():
    assert check_document(ANIMAL_SCHEMA, dict(NEW_ANIMAL, date_of_birth=datetime.datetime(2020, 1, 1))) == []
    assert check_document(ANIMAL_SCHEMA, dict(NEW_ANIMAL, date_of_birth="2020-01-01")) == []
    assert check_document(ANIMAL_SCHEMA, dict(NEW_ANIMAL, date_of_birth=2020)) != []


def test_partial_check_skips_required_fields():
    assert check_document(ANIMAL_SCHEMA, {"outcome_type": "Adoption"}, partial=True) == []
    assert check_document(ANIMAL_SCHEMA, {"location_lat": 100}, partial=True) != []


def test_not_a_document():
    assert check_document(ANIMAL_SCHEMA, ["list"]) == ["document must be object"]


def test_profile_schema():
    good = {"name": "Water", "breeds": ["Newfoundland"], "sex": "Intact Female",
            "min_age_weeks": 26, "max_age_weeks": 156}
    assert check_document(RESCUE_PROFILE_SCHEMA, good) == []
    assert check_document(RESCUE_PROFILE_SCHEMA, dict(good, breeds=[])) != []
    assert check_document(RESCUE_PROFILE_SCHEMA, dict(good, breeds=["Newfoundland", ""])) != []


def test_unsupported_type_in_schema_is_an_error():
    with pytest.raises(ValueError):
        _matches_type(1, "regex")
