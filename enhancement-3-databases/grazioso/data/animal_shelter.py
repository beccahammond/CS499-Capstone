# Becca Hammond
# CS499 Enhancement Three - Databases
# 11/23/2026
# Version 3.0
# Version 2.0 (11/16/2026): Enhancement Two, Algorithms and Data Structures
# Version 1.0 (11/15/2026): Enhancement One, Software Design and Engineering
# Original: CRUD_Python_Module_5.py, CS340 Module 5 Project 1, 10/5/2025
#
# Purpose: CRUD module for the animals collection in the aac MongoDB database.
# This is the model in the dashboard's Model-View-Controller design. The
# dashboard and the tests call these methods instead of talking to PyMongo
# directly.
#
# Changes from the original:
#   - Credentials are passed to MongoClient as arguments instead of being
#     built into the connection string
#   - Connections have a timeout, and ping() checks the server at startup
#   - Errors are logged and raised as DatabaseError instead of being hidden
#     behind False, [] or 0
#   - read() accepts a projection, which the original design asked for
#   - Every method validates its input the same way
#   - A client can be passed in, so the tests can use mongomock
#
# Changes in Version 2.0:
#   - iterate() streams documents from the cursor one at a time, so callers
#     can process large results in O(1) memory instead of building a list
#   - read_page() returns one page using keyset pagination on _id
#   - count() returns how many documents match, for the page count
#
# Changes in Version 3.0:
#   - aggregate() runs pipelines in the database, so the dashboard gets back
#     10 breed counts instead of every record
#   - create() and update() check documents against the same schema the
#     database enforces, and a rejection from the server's validator is
#     reported as DocumentValidationError instead of a generic failure
#   - update() and delete() refuse an empty filter. In the original, an empty
#     filter changed or deleted every animal in the collection.
#   - Every filter and pipeline is checked for $where, $function and
#     $accumulator, which run JavaScript on the server, and pipelines can't
#     use $out or $merge to write data
#   - has_write_access() reports whether the logged-in account can change
#     data, so the dashboard can warn when it isn't using its read-only user

import logging
from typing import Any, Dict, Iterator, List, Optional

from bson.objectid import ObjectId
from pymongo import ASCENDING, MongoClient
from pymongo.errors import PyMongoError, WriteError

from grazioso.data.schema import ANIMAL_SCHEMA, check_document
from grazioso.exceptions import (DatabaseError, DatabaseUnavailableError,
                                 DocumentValidationError, UnsafeQueryError)

logger = logging.getLogger(__name__)

# Operators that run JavaScript on the server. A filter built from user input
# that slipped one of these in could run any code the server allows. The
# dashboard never needs them, so they are refused everywhere.
BLOCKED_OPERATORS = frozenset({"$where", "$function", "$accumulator"})
# Pipeline stages that write their results into a collection. The CRUD
# module has update() and delete() for changes, so aggregate() stays read-only.
BLOCKED_STAGES = frozenset({"$out", "$merge"})
# MongoDB's error code when a document fails the collection's validator
VALIDATION_FAILED_CODE = 121
# Actions that change data. If the dashboard's account has any of these, it
# isn't using the read-only account.
WRITE_ACTIONS = frozenset({"insert", "update", "remove", "dropCollection", "createIndex"})


class AnimalShelter(object):
    """ CRUD operations for Animal collection in MongoDB """

    def __init__(self,
                 user: str,
                 password: str,
                 host: str = 'localhost',
                 port: int = 27017,
                 db_name: str = 'aac',
                 collection_name: str = 'animals',
                 auth_source: str = 'admin',
                 timeout_ms: int = 5000,
                 client: Optional[MongoClient] = None,
                 schema: Optional[dict] = None):

        # Initialize Connection
        #
        # Passing the username and password as arguments means PyMongo
        # handles the encoding. Building them into a mongodb:// string, like
        # the original did, breaks when a password has an @ or : in it.
        #
        # client lets the tests hand in a mongomock client instead of a real
        # server. In normal use it is left as None.
        if client is None:
            client = MongoClient(host=host,
                                 port=port,
                                 username=user,
                                 password=password,
                                 authSource=auth_source,
                                 serverSelectionTimeoutMS=timeout_ms)
        self.client = client
        self.database = self.client[db_name]
        self.collection = self.database[collection_name]
        self.schema = schema if schema is not None else ANIMAL_SCHEMA

    # Check that the server is reachable before the dashboard starts.
    # Raises DatabaseUnavailableError instead of letting the first query hang.
    def ping(self) -> None:
        try:
            self.client.admin.command('ping')
        except PyMongoError as error:
            logger.error("MongoDB is not reachable: %s", error)
            raise DatabaseUnavailableError("Could not connect to the database.") from error

    # Shared input check for every method. The original checked inputs two
    # different ways depending on the method.
    @staticmethod
    def _require_dict(value: Any, name: str, allow_empty: bool = True) -> Dict[str, Any]:
        if not isinstance(value, dict):
            raise ValueError(f"`{name}` must be a dict")
        if not allow_empty and not value:
            raise ValueError(f"`{name}` must be a non-empty dict")
        return value

    # Walk a filter or pipeline and refuse any operator in BLOCKED_OPERATORS,
    # however deeply it is nested. O(size of the query).
    @classmethod
    def _require_safe(cls, value: Any) -> None:
        if isinstance(value, dict):
            for key, inner in value.items():
                if key in BLOCKED_OPERATORS:
                    raise UnsafeQueryError(f"The {key} operator is not allowed")
                cls._require_safe(inner)
        elif isinstance(value, (list, tuple)):
            for inner in value:
                cls._require_safe(inner)

    @staticmethod
    def _require_filter(query: dict, action: str) -> None:
        # An empty filter matches every document. For a read that is how
        # Reset works, but for update or delete it would change the whole
        # collection, so it has to be refused.
        if not query:
            raise ValueError(f"{action} needs a filter. An empty filter would affect every animal.")

    # A write the server's validator rejected comes back as a WriteError with
    # code 121. Report that as a validation problem instead of a failure.
    @staticmethod
    def _raise_write_error(error: PyMongoError, action: str):
        if isinstance(error, WriteError) and error.code == VALIDATION_FAILED_CODE:
            logger.warning("%s rejected by the database schema: %s", action, error)
            raise DocumentValidationError(["the database's schema rejected the document"]) from error
        logger.error("%s failed: %s", action, error)
        raise DatabaseError(f"Could not {action.lower()} the document(s).") from error

    # Implement the C Create in CRUD. Insert a single document.
    # The document is checked against the schema first, so a bad record is
    # rejected with a list of what's wrong instead of a server error.
    # Returns True if the insert succeeds. Raises DocumentValidationError for
    # a bad document and DatabaseError if the insert fails.
    def create(self, document: dict) -> bool:
        document = self._require_dict(document, "document", allow_empty=False)
        problems = check_document(self.schema, document)
        if problems:
            raise DocumentValidationError(problems)
        try:
            result = self.collection.insert_one(document)
            return bool(result.inserted_id)
        except PyMongoError as error:
            self._raise_write_error(error, "Create")

    # Implement the R Read in CRUD.
    # query is the key/value lookup for find(). projection picks which fields
    # come back, for example {'_id': 0} to leave out the ObjectId that the
    # data table can't display.
    def read(self, query: dict, projection: Optional[dict] = None) -> List[dict]:
        query = self._require_dict(query, "query")
        self._require_safe(query)
        if projection is not None:
            projection = self._require_dict(projection, "projection")
        try:
            cursor = self.collection.find(query, projection)
            return list(cursor)
        except PyMongoError as error:
            logger.error("Read failed for query %s: %s", query, error)
            raise DatabaseError("Could not read from the database.") from error

    # Stream matching documents one at a time.
    # read() builds the whole result into a list, which is O(n) memory. This
    # hands each document to the caller as the cursor fetches it, so the
    # caller only holds what it decides to keep, such as the top k in
    # ranking.py. Errors are still raised as DatabaseError, even partway
    # through the results.
    def iterate(self, query: dict, projection: Optional[dict] = None) -> Iterator[dict]:
        query = self._require_dict(query, "query")
        self._require_safe(query)
        if projection is not None:
            projection = self._require_dict(projection, "projection")
        try:
            for document in self.collection.find(query, projection):
                yield document
        except PyMongoError as error:
            logger.error("Read failed for query %s: %s", query, error)
            raise DatabaseError("Could not read from the database.") from error

    # Return one page of results using keyset (range-based) pagination.
    #
    # The obvious way to page is skip(page * size).limit(size), but MongoDB
    # still walks past every skipped document, so page p costs O(p * size)
    # and the last page of 10,000 records costs about as much as loading them
    # all. Keyset pagination remembers the last _id on the previous page and
    # asks for _id values greater than it. _id always has an index, so each
    # page is an index seek plus page_size documents: O(log n + size).
    #
    # The trade-off is that you can only move from a page you have already
    # seen. Jumping straight to page 500 means walking forward to it.
    #
    # after_id: last _id from the previous page, or None for the first page
    # Returns (documents, last_id). last_id is None when there are no more pages.
    def read_page(self, query: dict, after_id: Optional[Any] = None, page_size: int = 10,
                  projection: Optional[dict] = None):
        query = self._require_dict(query, "query")
        self._require_safe(query)
        if page_size <= 0:
            raise ValueError("`page_size` must be greater than 0")
        if projection is not None:
            projection = self._require_dict(projection, "projection")
            # _id is needed to know where the page ends, so it can't be left
            # out here. The caller removes it before display if it wants to.
            projection = {key: value for key, value in projection.items()
                          if not (key == "_id" and not value)} or None

        page_query = dict(query)
        if after_id is not None:
            if isinstance(after_id, str):
                after_id = ObjectId(after_id)
            # Combine with any existing filter instead of replacing it
            page_query = {"$and": [query, {"_id": {"$gt": after_id}}]} if query else {"_id": {"$gt": after_id}}

        try:
            cursor = (self.collection.find(page_query, projection)
                      .sort("_id", ASCENDING)
                      .limit(page_size))
            documents = list(cursor)
        except PyMongoError as error:
            logger.error("Page read failed for query %s: %s", query, error)
            raise DatabaseError("Could not read from the database.") from error

        last_id = documents[-1]["_id"] if len(documents) == page_size else None
        return documents, last_id

    # Count matching documents without loading them
    def count(self, query: dict) -> int:
        query = self._require_dict(query, "query")
        self._require_safe(query)
        try:
            return int(self.collection.count_documents(query))
        except PyMongoError as error:
            logger.error("Count failed for query %s: %s", query, error)
            raise DatabaseError("Could not count documents.") from error

    # Run an aggregation pipeline in the database and return the results.
    # Grouping and counting in MongoDB means only the summary crosses the
    # network. Each stage must be a dict with one operator, and stages that
    # write data or run JavaScript are refused.
    def aggregate(self, pipeline: List[dict]) -> List[dict]:
        if not isinstance(pipeline, list) or not pipeline:
            raise ValueError("`pipeline` must be a non-empty list of stages")
        for stage in pipeline:
            if not isinstance(stage, dict) or len(stage) != 1:
                raise ValueError("Each pipeline stage must be a dict with one operator")
            name = next(iter(stage))
            if name in BLOCKED_STAGES:
                raise UnsafeQueryError(f"The {name} stage is not allowed")
        self._require_safe(pipeline)
        try:
            return list(self.collection.aggregate(pipeline))
        except PyMongoError as error:
            logger.error("Aggregation failed: %s", error)
            raise DatabaseError("Could not summarize the data.") from error

    # Check whether the account this object logged in with can change data.
    # Returns True or False, or None if the server can't say (for example,
    # when authorization is turned off). Uses connectionStatus, which every
    # user is allowed to run on themselves.
    def has_write_access(self) -> Optional[bool]:
        try:
            status = self.client.admin.command("connectionStatus", showPrivileges=True)
        except (PyMongoError, NotImplementedError, TypeError) as error:
            logger.info("Couldn't check the account's privileges: %s", error)
            return None
        auth_info = status.get("authInfo", {})
        if not auth_info.get("authenticatedUsers"):
            return None
        for privilege in auth_info.get("authenticatedUserPrivileges", []):
            resource = privilege.get("resource", {})
            # An empty db name means the privilege covers every database
            if resource.get("db") in ("", self.database.name) and \
                    WRITE_ACTIONS.intersection(privilege.get("actions", [])):
                return True
        return False

    # Implement the U Update in CRUD.
    # query: MongoDB filter dict (e.g., {"name": "Lucy"})
    # new_values: fields to set (e.g., {"outcome_type": "Adoption"})
    # many: True -> update_many, False -> update_one
    # Returns the number of documents modified.
    #
    # Version 3.0: the filter can't be empty, the new values can't contain
    # operators or change _id, and they are checked against the schema.
    def update(self, query: dict, new_values: dict, many: bool = True) -> int:
        query = self._require_dict(query, "query")
        self._require_filter(query, "Update")
        self._require_safe(query)
        new_values = self._require_dict(new_values, "new_values", allow_empty=False)
        for key in new_values:
            if key.startswith("$") or key == "_id":
                raise UnsafeQueryError(f"Can't set the field {key!r}")
        problems = check_document(self.schema, new_values, partial=True)
        if problems:
            raise DocumentValidationError(problems)
        try:
            if many:
                result = self.collection.update_many(query, {"$set": new_values})
            else:
                result = self.collection.update_one(query, {"$set": new_values})
            return int(result.modified_count)
        except PyMongoError as error:
            self._raise_write_error(error, "Update")

    # Implement the D Delete in CRUD.
    # query: MongoDB filter dict (e.g., {"rec_num": 123})
    # many: True -> delete_many, False -> delete_one
    # Returns the number of documents deleted.
    #
    # Version 3.0: the filter can't be empty, so a missing filter can no
    # longer delete the whole collection.
    def delete(self, query: dict, many: bool = True) -> int:
        query = self._require_dict(query, "query")
        self._require_filter(query, "Delete")
        self._require_safe(query)
        try:
            if many:
                result = self.collection.delete_many(query)
            else:
                result = self.collection.delete_one(query)
            return int(result.deleted_count)
        except PyMongoError as error:
            logger.error("Delete failed for query %s: %s", query, error)
            raise DatabaseError("Could not delete the documents.") from error

    # Close the connection when the app shuts down. The original never
    # closed its client.
    def close(self) -> None:
        self.client.close()
