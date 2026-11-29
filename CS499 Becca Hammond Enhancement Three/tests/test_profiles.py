# Becca Hammond
# CS499 Enhancement Three - Databases
# 11/23/2026
# Version 3.0
#
# Purpose: Tests for rescue profiles stored in MongoDB: checking a stored
# document, loading the collection, and falling back to the defaults.

import logging
from unittest.mock import MagicMock

import pytest
from pymongo.errors import PyMongoError

from grazioso.data.profile_repository import ProfileRepository
from grazioso.exceptions import DatabaseError, InvalidProfileError
from grazioso.services import rescue_filters as rf

WATER_DOCUMENT = rf.profile_to_document(rf.get_profile(rf.WATER))


def test_document_round_trip():
    for name, profile in rf.RESCUE_PROFILES.items():
        assert rf.profile_from_document(rf.profile_to_document(profile)) == profile


@pytest.mark.parametrize("change", [
    {"breeds": []},
    {"breeds": "Newfoundland"},
    {"sex": "Female"},
    {"min_age_weeks": -1},
    {"min_age_weeks": 200, "max_age_weeks": 100},
    {"breeds": ["Newfoundland", "Newfoundland"]},
    {"name": ""},
])
def test_bad_profiles_are_refused(change):
    with pytest.raises(InvalidProfileError):
        rf.profile_from_document(dict(WATER_DOCUMENT, **change))


def test_missing_field_is_refused():
    document = dict(WATER_DOCUMENT)
    del document["sex"]
    with pytest.raises(InvalidProfileError, match="sex is required"):
        rf.profile_from_document(document)


def test_query_built_from_stored_profile(mock_client):
    collection = mock_client.aac.rescue_profiles
    collection.insert_one(dict(WATER_DOCUMENT, breeds=["Newfoundland"], max_age_weeks=100))
    profiles = ProfileRepository(mock_client.aac).load()
    query = rf.get_query(rf.WATER, profiles)
    assert query["breed"]["$in"] == ["Newfoundland", "Newfoundland Mix"]
    assert query["age_upon_outcome_in_weeks"]["$lte"] == 100


def test_empty_collection_uses_defaults(mock_client, caplog):
    with caplog.at_level(logging.WARNING):
        profiles = ProfileRepository(mock_client.aac).load()
    assert profiles == rf.RESCUE_PROFILES
    assert "setup_database.py" in caplog.text


def test_invalid_stored_profile_falls_back_to_default(mock_client, caplog):
    mock_client.aac.rescue_profiles.insert_one(dict(WATER_DOCUMENT, sex="Female"))
    with caplog.at_level(logging.ERROR):
        profiles = ProfileRepository(mock_client.aac).load()
    assert profiles[rf.WATER] == rf.get_profile(rf.WATER)
    assert "invalid" in caplog.text


def test_database_failure_raises():
    database = MagicMock()
    database.__getitem__.return_value.find.side_effect = PyMongoError("down")
    with pytest.raises(DatabaseError):
        ProfileRepository(database).load()
