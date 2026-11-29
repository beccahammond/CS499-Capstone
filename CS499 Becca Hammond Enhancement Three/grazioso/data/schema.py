# Becca Hammond
# CS499 Enhancement Three - Databases
# 11/23/2026
# Version 3.0
#
# Purpose: The rules every animal and rescue profile document has to follow,
# written once as MongoDB $jsonSchema validators.
#
# The same schema is used in two places:
#   1. database_setup.py installs it on the collection, so MongoDB itself
#      rejects a bad insert or update no matter which program sends it.
#   2. check_document() reads it in Python, so the CRUD module can reject a
#      bad document with a clear message before it ever reaches the server.
# Keeping one definition means the two checks can't drift apart.
#
# The original collection had no validation at all, and create() accepted
# any non-empty dictionary, so a typo in a field name or a number stored as
# text went straight into the data the dashboard filters on.

import datetime
import numbers
from typing import Any, Dict, List

###########################
# Allowed values, taken from the Austin Animal Center data
###########################
ANIMAL_TYPES = ["Dog", "Cat", "Other", "Bird", "Livestock"]
SEX_VALUES = ["Intact Male", "Intact Female", "Neutered Male", "Spayed Female", "Unknown"]

# The oldest animal in the data is about 1,077 weeks (20 years) old. 1,560
# weeks (30 years) leaves room without allowing obvious typos.
MAX_AGE_WEEKS = 1560

ANIMAL_SCHEMA: Dict[str, Any] = {
    "bsonType": "object",
    # Every field the dashboard filters, ranks or maps on has to be there
    "required": ["animal_id", "animal_type", "breed", "sex_upon_outcome",
                 "age_upon_outcome_in_weeks", "location_lat", "location_long"],
    "properties": {
        "rec_num": {"bsonType": "number", "minimum": 0},
        "animal_id": {"bsonType": "string", "minLength": 1},
        "animal_type": {"enum": ANIMAL_TYPES},
        "breed": {"bsonType": "string", "minLength": 1},
        "sex_upon_outcome": {"enum": SEX_VALUES},
        # The rescue queries compare this field as a number. Stored as text,
        # the record would never match any rescue type.
        "age_upon_outcome_in_weeks": {"bsonType": "number", "minimum": 0,
                                      "maximum": MAX_AGE_WEEKS},
        "location_lat": {"bsonType": "number", "minimum": -90, "maximum": 90},
        "location_long": {"bsonType": "number", "minimum": -180, "maximum": 180},
        "name": {"bsonType": "string"},
        "outcome_type": {"bsonType": "string"},
        # Compass imported this as a date. Allow text too, for other imports.
        "date_of_birth": {"bsonType": ["date", "string"]},
    },
}

RESCUE_PROFILE_SCHEMA: Dict[str, Any] = {
    "bsonType": "object",
    "required": ["name", "breeds", "sex", "min_age_weeks", "max_age_weeks"],
    "properties": {
        "name": {"bsonType": "string", "minLength": 1},
        # Most preferred breed first. The order sets the ranking weights.
        "breeds": {"bsonType": "array", "minItems": 1, "maxItems": 20,
                   "items": {"bsonType": "string", "minLength": 1}},
        "sex": {"enum": SEX_VALUES},
        "min_age_weeks": {"bsonType": "number", "minimum": 0, "maximum": MAX_AGE_WEEKS},
        "max_age_weeks": {"bsonType": "number", "minimum": 0, "maximum": MAX_AGE_WEEKS},
        "updated_by": {"bsonType": "string"},
    },
}


###########################
# Reading the schema in Python
###########################
def _matches_type(value: Any, bson_type: str) -> bool:
    # bool is a subclass of int in Python, but MongoDB treats it as its own
    # type, so True must not pass as a number
    if bson_type in ("number", "int", "long", "double", "decimal"):
        return isinstance(value, numbers.Number) and not isinstance(value, bool)
    if bson_type == "string":
        return isinstance(value, str)
    if bson_type == "object":
        return isinstance(value, dict)
    if bson_type == "array":
        return isinstance(value, (list, tuple))
    if bson_type == "bool":
        return isinstance(value, bool)
    if bson_type == "date":
        return isinstance(value, datetime.datetime)
    if bson_type == "null":
        return value is None
    raise ValueError(f"Unsupported bsonType in schema: {bson_type}")


def _check(schema: Dict[str, Any], value: Any, path: str, problems: List[str]) -> None:
    bson_type = schema.get("bsonType")
    if bson_type is not None:
        allowed = bson_type if isinstance(bson_type, list) else [bson_type]
        if not any(_matches_type(value, t) for t in allowed):
            problems.append(f"{path} must be {' or '.join(allowed)}")
            return

    if "enum" in schema and value not in schema["enum"]:
        problems.append(f"{path} must be one of: {', '.join(map(str, schema['enum']))}")
    if "minimum" in schema and value < schema["minimum"]:
        problems.append(f"{path} must be at least {schema['minimum']}")
    if "maximum" in schema and value > schema["maximum"]:
        problems.append(f"{path} must be at most {schema['maximum']}")
    if "minLength" in schema and len(value) < schema["minLength"]:
        problems.append(f"{path} can't be empty")
    if "minItems" in schema and len(value) < schema["minItems"]:
        problems.append(f"{path} needs at least {schema['minItems']} item(s)")
    if "maxItems" in schema and len(value) > schema["maxItems"]:
        problems.append(f"{path} can have at most {schema['maxItems']} items")

    if "items" in schema:
        for index, item in enumerate(value):
            _check(schema["items"], item, f"{path}[{index}]", problems)

    if "required" in schema:
        for name in schema["required"]:
            if name not in value:
                problems.append(f"{name} is required")
    for name, rule in schema.get("properties", {}).items():
        if isinstance(value, dict) and name in value:
            _check(rule, value[name], name, problems)


def check_document(schema: Dict[str, Any], document: Any, partial: bool = False) -> List[str]:
    """
    Return a list of problems with document, or an empty list if it passes.
    partial=True skips the required check, for checking only the fields an
    update is about to change.
    """
    if partial:
        schema = {key: value for key, value in schema.items() if key != "required"}
    problems: List[str] = []
    _check(schema, document, "document", problems)
    return problems
