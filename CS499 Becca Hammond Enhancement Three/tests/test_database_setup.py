# Becca Hammond
# CS499 Enhancement Three - Databases
# 11/23/2026
# Version 3.0
#
# Purpose: Tests for the database setup steps. Indexes and profiles are
# tested with mongomock. Validators, roles and users use MongoDB commands
# mongomock doesn't have, so those tests check the commands sent. The same
# steps are run against a real server in test_mongodb_integration.py.

from unittest.mock import MagicMock

import pytest

from grazioso.data import database_setup as setup
from grazioso.data.schema import ANIMAL_SCHEMA
from grazioso.services import rescue_filters as rf


def test_rescue_index_follows_equality_sort_range(mock_client):
    collection = mock_client.aac.animals
    setup.ensure_indexes(collection, setup.ANIMAL_INDEXES)
    keys = collection.index_information()[setup.RESCUE_INDEX_NAME]["key"]
    assert [name for name, _direction in keys] == [
        "sex_upon_outcome", "breed", "age_upon_outcome_in_weeks"]


def test_rescue_query_fields_match_the_index():
    # The query and the index have to agree for the index to be used
    query_fields = list(rf.get_query(rf.WATER))[:3]
    assert query_fields == ["sex_upon_outcome", "breed", "age_upon_outcome_in_weeks"]


def test_seed_adds_missing_profiles_once(mock_client):
    collection = mock_client.aac.rescue_profiles
    assert sorted(setup.seed_profiles(collection, rf.RESCUE_PROFILES)) == sorted(rf.RESCUE_PROFILES)
    assert setup.seed_profiles(collection, rf.RESCUE_PROFILES) == []
    assert collection.count_documents({}) == 3


def test_seed_keeps_changes_staff_made(mock_client):
    collection = mock_client.aac.rescue_profiles
    setup.seed_profiles(collection, rf.RESCUE_PROFILES)
    collection.update_one({"name": rf.WATER}, {"$set": {"max_age_weeks": 100}})
    setup.seed_profiles(collection, rf.RESCUE_PROFILES)
    assert collection.find_one({"name": rf.WATER})["max_age_weeks"] == 100


def test_validator_created_on_new_collection():
    database = MagicMock()
    database.list_collection_names.return_value = []
    assert setup.ensure_validator(database, "animals", ANIMAL_SCHEMA, "moderate") == "created"
    options = database.create_collection.call_args.kwargs
    assert options["validator"] == {"$jsonSchema": ANIMAL_SCHEMA}
    assert options["validationAction"] == "error"


def test_validator_updated_on_existing_collection():
    database = MagicMock()
    database.list_collection_names.return_value = ["animals"]
    assert setup.ensure_validator(database, "animals", ANIMAL_SCHEMA, "moderate") == "updated"
    args = database.command.call_args
    assert args.args == ("collMod", "animals")
    assert args.kwargs["validationLevel"] == "moderate"


def test_dashboard_role_can_only_find():
    privileges = setup.role_privileges("aac", ["animals", "rescue_profiles"], ["find"])
    assert all(p["actions"] == ["find"] for p in privileges)
    # Every privilege names a collection, so nothing covers the whole database
    assert all(p["resource"]["collection"] for p in privileges)


@pytest.mark.parametrize("existing,expected", [([], "createRole"), ([{"role": "x"}], "updateRole")])
def test_ensure_role(existing, expected):
    admin_db = MagicMock()
    admin_db.command.side_effect = lambda name, *a, **k: {"roles": existing} if name == "rolesInfo" else {}
    setup.ensure_role(admin_db, "r", [])
    assert admin_db.command.call_args.args[0] == expected


@pytest.mark.parametrize("existing,expected", [([], "createUser"), ([{"user": "x"}], "updateUser")])
def test_ensure_user(existing, expected):
    admin_db = MagicMock()
    admin_db.command.side_effect = lambda name, *a, **k: {"users": existing} if name == "usersInfo" else {}
    setup.ensure_user(admin_db, "dashboard_reader", "secret", [setup.DASHBOARD_ROLE])
    call = admin_db.command.call_args
    assert call.args[0] == expected
    assert call.kwargs["roles"] == [{"role": setup.DASHBOARD_ROLE, "db": "admin"}]


def test_user_needs_a_password():
    with pytest.raises(ValueError):
        setup.ensure_user(MagicMock(), "dashboard_reader", "", [setup.DASHBOARD_ROLE])
