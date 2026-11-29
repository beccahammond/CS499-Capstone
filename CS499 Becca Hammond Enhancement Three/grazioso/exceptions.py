# Becca Hammond
# CS499 Enhancement Three - Databases
# 11/23/2026
# Version 3.0
# Version 1.0 (11/15/2026): Enhancement One, Software Design and Engineering
#
# Purpose: Custom exceptions for the Grazioso Salvare dashboard. The original
# CRUD module caught every database error and quietly returned False, an
# empty list or 0, so a failed query looked the same as a query with no
# results. These exceptions let each layer raise a clear error and let the
# dashboard decide what to show the user.
#
# Version 3.0 adds errors for documents that fail the schema, rescue
# profiles that are stored wrong, and queries that try to run unsafe
# operators.


class GraziosoError(Exception):
    """ Base class for every error raised by this application """


class ConfigError(GraziosoError):
    """ A required setting is missing or invalid """


class DatabaseError(GraziosoError):
    """ A MongoDB operation failed """


class DatabaseUnavailableError(DatabaseError):
    """ The MongoDB server could not be reached """


class UnknownRescueTypeError(GraziosoError, ValueError):
    """ The dashboard was asked for a rescue type that does not exist """


class DocumentValidationError(GraziosoError, ValueError):
    """ A document doesn't follow the collection's schema """

    def __init__(self, problems):
        self.problems = list(problems)
        super().__init__("Document failed validation: " + "; ".join(self.problems))


class InvalidProfileError(GraziosoError, ValueError):
    """ A rescue profile stored in the database is missing fields or has bad values """


class UnsafeQueryError(GraziosoError, ValueError):
    """ A query or pipeline uses an operator this application doesn't allow """
