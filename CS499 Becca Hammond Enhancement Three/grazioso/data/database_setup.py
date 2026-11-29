# Becca Hammond
# CS499 Enhancement Three - Databases
# 11/23/2026
# Version 3.0
#
# Purpose: One-time database setup for the dashboard, run by an administrator
# through setup_database.py. Every step is safe to run again: it creates what
# is missing and updates what is already there.
#
# What it sets up:
#   1. A compound index for the rescue queries
#   2. $jsonSchema validators on the animals and rescue_profiles collections
#   3. The rescue_profiles collection, loaded with the default criteria
#   4. Two custom roles and two users, so each account can only do its job:
#        dashboard_reader  find on animals and rescue_profiles, nothing else
#        shelter_admin     find, insert, update and remove on both collections,
#                          but it can't drop collections or change indexes,
#                          validators or users
#      Schema, index and user changes stay with the administrator account
#      that runs this setup.
#
# In CS 340, the dashboard logged in as aacuser, which had readWrite on the
# whole aac database. A bug or an injected query in a read-only dashboard
# could have changed or deleted any record. With dashboard_reader, the
# database itself refuses the write.

import logging
from typing import Dict, Iterable, List, Optional

from pymongo import ASCENDING, IndexModel, MongoClient
from pymongo.errors import OperationFailure

from grazioso.data.schema import ANIMAL_SCHEMA, RESCUE_PROFILE_SCHEMA
from grazioso.services import rescue_filters

logger = logging.getLogger(__name__)

###########################
# Indexes
###########################
# Follows MongoDB's equality, sort, range (ESR) guideline. Fields matched
# exactly go first and the range field goes last:
#   sex_upon_outcome           exact match ("Intact Male")
#   breed                      $in, a short list of exact matches
#   age_upon_outcome_in_weeks  range ($gte and $lte)
# With this order, the server reads only the index keys for the matching
# sex and breeds inside the age range. Without an index it reads every
# document in the collection (a COLLSCAN), so the cost goes from O(n) to
# O(log n + m) for m matching keys.
#
# The trade-off: every insert and update also has to update the index, and
# the index takes disk space and memory. This dashboard reads far more than
# it writes, so the trade is worth it. outcome_type is left out because the
# $nin filter only removes a few records and would make the index larger.
RESCUE_INDEX_NAME = "rescue_query_idx"
ANIMAL_INDEXES = [
    IndexModel([("sex_upon_outcome", ASCENDING), ("breed", ASCENDING),
                ("age_upon_outcome_in_weeks", ASCENDING)], name=RESCUE_INDEX_NAME),
]
PROFILE_INDEXES = [
    # One profile per rescue type. The unique index stops a second "Water"
    # profile from quietly splitting the criteria in two.
    IndexModel([("name", ASCENDING)], name="profile_name_unique", unique=True),
]

###########################
# Validation settings
###########################
# "moderate" checks every insert, and every update to a document that is
# already valid. Existing records that break the rules can still be fixed
# by an update instead of being locked. "error" rejects the write instead of
# only logging a warning.
ANIMAL_VALIDATION_LEVEL = "moderate"
PROFILE_VALIDATION_LEVEL = "strict"
VALIDATION_ACTION = "error"

###########################
# Roles and users
###########################
DASHBOARD_ROLE = "graziosoDashboardReader"
MAINTENANCE_ROLE = "graziosoMaintainer"
DEFAULT_DASHBOARD_USER = "dashboard_reader"
DEFAULT_MAINTENANCE_USER = "shelter_admin"
# MongoDB's error code when a user without permission tries an action
UNAUTHORIZED_CODE = 13


def role_privileges(db_name: str, collections: Iterable[str], actions: List[str]) -> List[dict]:
    """ One privilege per collection. Nothing is granted on the whole database. """
    return [{"resource": {"db": db_name, "collection": name}, "actions": list(actions)}
            for name in collections]


def ensure_indexes(collection, models: List[IndexModel]) -> List[str]:
    """ Create the indexes. An index that already exists is left as it is. """
    return collection.create_indexes(models)


def ensure_validator(database, name: str, schema: dict, level: str) -> str:
    """
    Install a $jsonSchema validator on a collection, creating the collection
    if it doesn't exist yet. Returns "created" or "updated".
    """
    options = {"validator": {"$jsonSchema": schema}, "validationLevel": level,
               "validationAction": VALIDATION_ACTION}
    if name in database.list_collection_names():
        database.command("collMod", name, **options)
        return "updated"
    database.create_collection(name, **options)
    return "created"


def find_invalid(collection, schema: dict, limit: int = 20) -> Dict[str, object]:
    """
    Find existing documents that break the schema, so the person running
    setup can fix them. $nor around $jsonSchema matches documents that fail.
    """
    query = {"$nor": [{"$jsonSchema": schema}]}
    total = collection.count_documents(query)
    sample = list(collection.find(query, {"animal_id": 1, "name": 1, "animal_type": 1,
                                          "age_upon_outcome_in_weeks": 1}).limit(limit))
    return {"count": total, "sample": sample}


def seed_profiles(collection, profiles: Dict[str, rescue_filters.RescueProfile]) -> List[str]:
    """
    Add any default profile that isn't stored yet. A profile that is already
    there is never overwritten, so changes staff made are kept.
    Returns the names that were added.
    """
    added = []
    for name, profile in profiles.items():
        result = collection.update_one({"name": name},
                                       {"$setOnInsert": rescue_filters.profile_to_document(profile)},
                                       upsert=True)
        if result.upserted_id is not None:
            added.append(name)
    return added


def ensure_role(admin_db, role: str, privileges: List[dict]) -> str:
    """ Create the role, or update its privileges if it already exists """
    existing = admin_db.command("rolesInfo", role)["roles"]
    if existing:
        admin_db.command("updateRole", role, privileges=privileges, roles=[])
        return "updated"
    admin_db.command("createRole", role, privileges=privileges, roles=[])
    return "created"


def ensure_user(admin_db, user: str, password: str, roles: List[str]) -> str:
    """
    Create the user, or reset its password and roles if it already exists.
    Users live in the admin database, which is the DB_AUTH_SOURCE the
    dashboard already uses.
    """
    if not password:
        raise ValueError(f"A password is required for {user}")
    role_refs = [{"role": role, "db": "admin"} for role in roles]
    existing = admin_db.command("usersInfo", user)["users"]
    if existing:
        admin_db.command("updateUser", user, pwd=password, roles=role_refs)
        return "updated"
    admin_db.command("createUser", user, pwd=password, roles=role_refs)
    return "created"


def authorization_enforced(host: str, port: int, db_name: str, timeout_ms: int = 5000) -> bool:
    """
    Check whether the server makes clients log in. Users and roles only
    protect anything when authorization is turned on. Connects without a
    username and tries to list collections, which the server refuses with
    code 13 when authorization is on.
    """
    client = MongoClient(host=host, port=port, serverSelectionTimeoutMS=timeout_ms)
    try:
        client[db_name].list_collection_names()
        return False
    except OperationFailure as error:
        if error.code == UNAUTHORIZED_CODE:
            return True
        raise
    finally:
        client.close()


def run_setup(client, db_name: str, animals_name: str, profiles_name: str,
              dashboard_user: Optional[str] = None, dashboard_password: Optional[str] = None,
              maintenance_user: Optional[str] = None,
              maintenance_password: Optional[str] = None) -> List[str]:
    """
    Run every setup step and return a short report, one line per step.
    Leave the users and passwords as None to skip creating users.
    """
    database = client[db_name]
    animals = database[animals_name]
    report = []

    index_names = ensure_indexes(animals, ANIMAL_INDEXES)
    report.append(f"Index on {animals_name}: {', '.join(index_names)}")

    invalid = find_invalid(animals, ANIMAL_SCHEMA)
    action = ensure_validator(database, animals_name, ANIMAL_SCHEMA, ANIMAL_VALIDATION_LEVEL)
    report.append(f"Validator on {animals_name}: {action} ({ANIMAL_VALIDATION_LEVEL})")
    if invalid["count"]:
        report.append(f"  {invalid['count']} existing record(s) break the schema and should be fixed:")
        for document in invalid["sample"]:
            report.append(f"    _id {document['_id']}  animal_id {document.get('animal_id')}  "
                          f"age_upon_outcome_in_weeks {document.get('age_upon_outcome_in_weeks')}")

    action = ensure_validator(database, profiles_name, RESCUE_PROFILE_SCHEMA, PROFILE_VALIDATION_LEVEL)
    report.append(f"Validator on {profiles_name}: {action} ({PROFILE_VALIDATION_LEVEL})")
    ensure_indexes(database[profiles_name], PROFILE_INDEXES)
    added = seed_profiles(database[profiles_name], rescue_filters.RESCUE_PROFILES)
    report.append(f"Rescue profiles added: {', '.join(added) if added else 'none (already stored)'}")

    if dashboard_user or maintenance_user:
        admin_db = client["admin"]
        collections = [animals_name, profiles_name]
        report.append("Role " + DASHBOARD_ROLE + ": " + ensure_role(
            admin_db, DASHBOARD_ROLE, role_privileges(db_name, collections, ["find"])))
        report.append("Role " + MAINTENANCE_ROLE + ": " + ensure_role(
            admin_db, MAINTENANCE_ROLE,
            role_privileges(db_name, collections, ["find", "insert", "update", "remove"])))
        if dashboard_user:
            report.append(f"User {dashboard_user}: "
                          + ensure_user(admin_db, dashboard_user, dashboard_password, [DASHBOARD_ROLE]))
        if maintenance_user:
            report.append(f"User {maintenance_user}: "
                          + ensure_user(admin_db, maintenance_user, maintenance_password,
                                        [MAINTENANCE_ROLE]))
    return report
