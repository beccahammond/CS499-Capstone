# Becca Hammond
# CS499 Enhancement Three - Databases
# 11/23/2026
# Version 3.0
#
# Purpose: Sets up MongoDB for the dashboard. Run it once as an administrator:
#     python setup_database.py
# It is safe to run again later. See grazioso/data/database_setup.py for
# what each step does.
#
# Settings come from .env, the same as the dashboard:
#   SETUP_DB_USER, SETUP_DB_PASSWORD   An account with the root role. Leave
#                                      both blank if authorization isn't
#                                      turned on yet.
#   DASHBOARD_DB_USER                  Default dashboard_reader
#   DASHBOARD_DB_PASSWORD
#   MAINTENANCE_DB_USER                Default shelter_admin
#   MAINTENANCE_DB_PASSWORD
# A missing password is asked for at the prompt, so it never has to be
# typed on the command line, where it would end up in the shell history.

import argparse
import getpass
import logging
import os
import sys

from dotenv import load_dotenv
from pymongo import MongoClient
from pymongo.errors import PyMongoError

from grazioso.config import (DEFAULT_AUTH_SOURCE, DEFAULT_COLLECTION, DEFAULT_DB_HOST,
                             DEFAULT_DB_NAME, DEFAULT_DB_PORT, setup_logging)
from grazioso.data import database_setup
from grazioso.data.profile_repository import PROFILE_COLLECTION

logger = logging.getLogger("setup_database")


def ask(name: str, prompt: str) -> str:
    value = os.environ.get(name, "")
    return value if value else getpass.getpass(prompt)


def main() -> int:
    parser = argparse.ArgumentParser(description="Set up MongoDB for the Grazioso Salvare dashboard")
    parser.add_argument("--skip-users", action="store_true",
                        help="only set up the index, validators and profiles")
    args = parser.parse_args()

    load_dotenv()
    setup_logging()
    host = os.environ.get("DB_HOST") or DEFAULT_DB_HOST
    port = int(os.environ.get("DB_PORT") or DEFAULT_DB_PORT)
    db_name = os.environ.get("DB_NAME") or DEFAULT_DB_NAME
    animals = os.environ.get("DB_COLLECTION") or DEFAULT_COLLECTION
    admin_user = os.environ.get("SETUP_DB_USER") or None

    client = MongoClient(host=host, port=port, username=admin_user,
                         password=os.environ.get("SETUP_DB_PASSWORD") if admin_user else None,
                         authSource=os.environ.get("DB_AUTH_SOURCE") or DEFAULT_AUTH_SOURCE,
                         serverSelectionTimeoutMS=5000)

    users = {}
    if not args.skip_users:
        users = dict(
            dashboard_user=os.environ.get("DASHBOARD_DB_USER") or database_setup.DEFAULT_DASHBOARD_USER,
            dashboard_password=ask("DASHBOARD_DB_PASSWORD", "Password for the dashboard account: "),
            maintenance_user=os.environ.get("MAINTENANCE_DB_USER") or database_setup.DEFAULT_MAINTENANCE_USER,
            maintenance_password=ask("MAINTENANCE_DB_PASSWORD", "Password for the maintenance account: "),
        )

    try:
        report = database_setup.run_setup(client, db_name, animals, PROFILE_COLLECTION, **users)
        enforced = database_setup.authorization_enforced(host, port, db_name)
    except (PyMongoError, ValueError) as error:
        logger.error("Setup stopped: %s", error)
        return 1
    finally:
        client.close()

    print("\n".join(report))
    if enforced:
        print("Authorization is on, so the roles above are enforced.")
    else:
        print("WARNING: authorization is off, so anyone who can reach the server can read and "
              "change data, and the roles above aren't enforced. See the README to turn it on.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
