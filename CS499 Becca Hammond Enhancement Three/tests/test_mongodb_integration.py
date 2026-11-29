# Becca Hammond
# CS499 Enhancement Three - Databases
# 11/23/2026
# Version 3.0
#
# Purpose: Checks the database setup against a real MongoDB server, for the
# things mongomock can't do: explain plans, $jsonSchema validation and user
# permissions.
#
# These tests are skipped unless MONGO_TEST_URI points to a server with an
# account that has the root role, for example:
#     MONGO_TEST_URI=mongodb://admin:password@localhost:27017/?authSource=admin
# They create and then drop a database named grazioso_test, so they never
# touch the real aac data. GitHub Actions runs them against a MongoDB
# container.

import os
import uuid

import pytest
from pymongo import MongoClient
from pymongo.errors import OperationFailure, WriteError

from conftest import NEW_ANIMAL, SAMPLE_ANIMALS
from grazioso.data import database_setup as setup
from grazioso.data.animal_shelter import AnimalShelter
from grazioso.data.profile_repository import PROFILE_COLLECTION, ProfileRepository
from grazioso.exceptions import DocumentValidationError
from grazioso.services import rescue_filters as rf

URI = os.environ.get("MONGO_TEST_URI")
TEST_DB = "grazioso_test"
pytestmark = pytest.mark.skipif(not URI, reason="MONGO_TEST_URI is not set")


@pytest.fixture(scope="module")
def admin_client():
    client = MongoClient(URI, serverSelectionTimeoutMS=5000)
    client.drop_database(TEST_DB)
    client[TEST_DB].animals.insert_many([dict(a) for a in SAMPLE_ANIMALS])
    yield client
    client.drop_database(TEST_DB)
    for user in ("it_dashboard", "it_maintainer"):
        try:
            client.admin.command("dropUser", user)
        except OperationFailure:
            pass
    client.close()


@pytest.fixture(scope="module")
def passwords():
    return {"dashboard": uuid.uuid4().hex, "maintainer": uuid.uuid4().hex}


@pytest.fixture(scope="module")
def setup_report(admin_client, passwords):
    return setup.run_setup(admin_client, TEST_DB, "animals", PROFILE_COLLECTION,
                           dashboard_user="it_dashboard", dashboard_password=passwords["dashboard"],
                           maintenance_user="it_maintainer",
                           maintenance_password=passwords["maintainer"])


def _login(admin_client, user, password):
    host, port = admin_client.address
    return AnimalShelter(user, password, host=host, port=port, db_name=TEST_DB)


def test_setup_is_safe_to_run_twice(admin_client, setup_report, passwords):
    again = setup.run_setup(admin_client, TEST_DB, "animals", PROFILE_COLLECTION,
                            dashboard_user="it_dashboard", dashboard_password=passwords["dashboard"])
    assert any("updated" in line for line in again)
    assert admin_client[TEST_DB][PROFILE_COLLECTION].count_documents({}) == 3


def test_rescue_query_uses_the_index(admin_client, setup_report):
    plan = admin_client[TEST_DB].command(
        "explain", {"find": "animals", "filter": rf.get_query(rf.DISASTER)},
        verbosity="executionStats")
    assert setup.RESCUE_INDEX_NAME in str(plan["queryPlanner"]["winningPlan"])
    assert "COLLSCAN" not in str(plan["queryPlanner"]["winningPlan"])


def test_server_rejects_invalid_document(admin_client, setup_report):
    with pytest.raises(WriteError) as error:
        admin_client[TEST_DB].animals.insert_one({"name": "Rex", "age_upon_outcome_in_weeks": "2"})
    assert error.value.code == 121


def test_server_accepts_valid_document(admin_client, setup_report):
    admin_client[TEST_DB].animals.insert_one(dict(NEW_ANIMAL, animal_id="A-valid"))


def test_server_rejects_bad_profile(admin_client, setup_report):
    with pytest.raises(WriteError):
        admin_client[TEST_DB][PROFILE_COLLECTION].update_one(
            {"name": rf.WATER}, {"$set": {"breeds": []}})


def test_server_rejects_duplicate_profile(admin_client, setup_report):
    with pytest.raises(WriteError):
        admin_client[TEST_DB][PROFILE_COLLECTION].insert_one(
            rf.profile_to_document(rf.get_profile(rf.WATER)))


def test_python_and_server_schema_agree(admin_client, setup_report):
    # Documents the Python check refuses should be refused by the server too
    bad = [dict(NEW_ANIMAL, location_lat=95), dict(NEW_ANIMAL, sex_upon_outcome="Male"),
           dict(NEW_ANIMAL, age_upon_outcome_in_weeks=-1)]
    shelter = AnimalShelter("", "", client=admin_client, db_name=TEST_DB)
    for document in bad:
        with pytest.raises(DocumentValidationError):
            shelter.create(dict(document))
        with pytest.raises(WriteError):
            admin_client[TEST_DB].animals.insert_one(dict(document))


def test_dashboard_account_can_read(admin_client, setup_report, passwords):
    shelter = _login(admin_client, "it_dashboard", passwords["dashboard"])
    assert shelter.count(rf.get_query(rf.DISASTER)) == 3
    assert len(ProfileRepository(shelter.database).load()) == 3
    assert shelter.has_write_access() is False


def test_dashboard_account_cannot_write(admin_client, setup_report, passwords):
    shelter = _login(admin_client, "it_dashboard", passwords["dashboard"])
    with pytest.raises(OperationFailure) as error:
        shelter.collection.insert_one(dict(NEW_ANIMAL))
    assert error.value.code == setup.UNAUTHORIZED_CODE
    with pytest.raises(OperationFailure):
        shelter.collection.delete_many({"breed": "Rottweiler"})


def test_maintenance_account_can_edit_but_not_drop(admin_client, setup_report, passwords):
    shelter = _login(admin_client, "it_maintainer", passwords["maintainer"])
    assert shelter.update({"name": "Zeke"}, {"outcome_type": "Adoption"}) == 1
    assert shelter.has_write_access() is True
    with pytest.raises(OperationFailure):
        shelter.collection.drop()
    with pytest.raises(OperationFailure):
        shelter.database.command("collMod", "animals", validator={})
