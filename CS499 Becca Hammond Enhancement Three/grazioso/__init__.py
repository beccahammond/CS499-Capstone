# Becca Hammond
# CS499 Enhancement Three - Databases
# 11/23/2026
# Version 3.0
# Version 2.0 (11/16/2026): Enhancement Two, Algorithms and Data Structures
# Version 1.0 (11/15/2026): Enhancement One, Software Design and Engineering
#
# Purpose: Marks the grazioso folder as a Python package. The dashboard is
# split into modules so each piece has one job:
#   config.py                     - loads settings from environment variables
#   exceptions.py                 - custom errors used across the app
#   data/animal_shelter.py        - CRUD module for MongoDB (model)
#   data/schema.py                - $jsonSchema rules for animals and profiles
#   data/profile_repository.py    - loads rescue profiles from MongoDB
#   data/database_setup.py        - indexes, validators, roles and users
#   services/rescue_filters.py    - rescue type criteria (business rules)
#   services/pipelines.py         - aggregation pipelines run in MongoDB
#   services/ranking.py           - suitability scoring and top-k ranking
#   services/cache.py             - least-recently-used cache with expiry
#   layout.py                     - Dash page layout (view)
#   callbacks.py                  - Dash callbacks (controller)

__version__ = "3.0"
