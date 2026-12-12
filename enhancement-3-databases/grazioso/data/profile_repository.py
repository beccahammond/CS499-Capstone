# Becca Hammond
# CS499 Enhancement Three - Databases
# 11/23/2026
# Version 3.0
#
# Purpose: Loads the rescue criteria from the rescue_profiles collection.
#
# Until Version 3.0, the breed lists, sex and age ranges were constants in
# Python, so changing a rule meant editing code and redeploying. Now each
# rescue type is one document, for example:
#
#   { name: "Water",
#     breeds: ["Labrador Retriever", "Chesapeake Bay Retriever", "Newfoundland"],
#     sex: "Intact Female", min_age_weeks: 26, max_age_weeks: 156 }
#
# The collection has its own $jsonSchema validator and a unique index on
# name, both created by setup_database.py. Every document is checked again
# here before it is used, because a profile decides which dogs staff see.
#
# Any rescue type without a valid stored profile falls back to the default
# in rescue_filters.py, and the log says why, so one bad edit can't take the
# whole dashboard down.

import logging
from typing import Dict

from pymongo.errors import PyMongoError

from grazioso.exceptions import DatabaseError, InvalidProfileError
from grazioso.services import rescue_filters
from grazioso.services.rescue_filters import RescueProfile

logger = logging.getLogger(__name__)

PROFILE_COLLECTION = "rescue_profiles"


class ProfileRepository(object):
    """ Reads rescue profiles from MongoDB """

    def __init__(self, database, collection_name: str = PROFILE_COLLECTION):
        self.collection = database[collection_name]

    def load(self) -> Dict[str, RescueProfile]:
        """
        Return every rescue profile by name. There are only a few documents,
        so this reads them all in one query. The dashboard caches the result,
        so an edit shows up within the cache's expiry time.
        """
        try:
            documents = list(self.collection.find({}, {"_id": 0}))
        except PyMongoError as error:
            logger.error("Couldn't read rescue profiles: %s", error)
            raise DatabaseError("Could not read the rescue profiles.") from error

        profiles: Dict[str, RescueProfile] = {}
        for document in documents:
            try:
                profile = rescue_filters.profile_from_document(document)
            except InvalidProfileError as error:
                logger.error("%s. Using the built-in default instead.", error)
                continue
            profiles[profile.name] = profile

        for name, default in rescue_filters.RESCUE_PROFILES.items():
            if name not in profiles:
                if documents:
                    logger.warning("No valid stored profile for %s. Using the built-in default.", name)
                profiles[name] = default
        if not documents:
            logger.warning("The %s collection is empty. Run setup_database.py to load it. "
                           "Using the built-in defaults.", self.collection.name)
        return profiles
