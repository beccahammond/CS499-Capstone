# Becca Hammond
# CS499 Enhancement Three - Databases
# 11/23/2026
# Version 3.0
#
# Purpose: Shows what the compound index changes, using MongoDB's own
# explain("executionStats") output for each rescue query and breed chart.
#
# Each query runs twice:
#   before  hint {"$natural": 1} forces a full collection scan, the way the
#           CS 340 version ran with no index
#   after   MongoDB picks its plan, which should use rescue_query_idx
#
# Usage (from the project folder, after setup_database.py):
#     python benchmarks/explain_queries.py
# It logs in with the DB_USER in .env. The read-only dashboard account is
# enough, since explain only needs permission to read.
#
# This needs a real MongoDB server. mongomock doesn't have explain().

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import connect  # noqa: E402
from grazioso.config import load_config  # noqa: E402
from grazioso.services import rescue_filters as rf  # noqa: E402
from grazioso.services.pipelines import breed_count_pipeline  # noqa: E402

COLLECTION_SCAN = {"$natural": 1}


def plan_stages(plan: dict) -> str:
    """ The stage names in a winning plan, outermost first, like FETCH > IXSCAN """
    # MongoDB 8 wraps the plan in queryPlan when it can run a $group as part
    # of the query itself
    plan = plan.get("queryPlan", plan)
    stages = []
    while plan:
        stages.append(plan.get("stage", "?") + (f" ({plan['indexName']})" if "indexName" in plan else ""))
        plan = plan.get("inputStage") or (plan.get("inputStages") or [None])[0]
    return " > ".join(stages)


def explain_find(database, collection: str, query: dict, hint=None) -> dict:
    command = {"find": collection, "filter": query}
    if hint is not None:
        command["hint"] = hint
    result = database.command("explain", command, verbosity="executionStats")
    stats = result["executionStats"]
    return {"returned": stats["nReturned"], "keys": stats["totalKeysExamined"],
            "docs": stats["totalDocsExamined"], "ms": stats["executionTimeMillis"],
            "plan": plan_stages(result["queryPlanner"]["winningPlan"])}


def explain_aggregate(database, collection: str, pipeline: list, hint=None) -> dict:
    command = {"aggregate": collection, "pipeline": pipeline, "cursor": {}}
    if hint is not None:
        command["hint"] = hint
    result = database.command("explain", command, verbosity="executionStats")
    # The $match part of a pipeline shows up as the first stage's query plan
    first = result["stages"][0]["$cursor"] if "stages" in result else result
    stats = first["executionStats"]
    return {"returned": stats["nReturned"], "keys": stats["totalKeysExamined"],
            "docs": stats["totalDocsExamined"], "ms": stats["executionTimeMillis"],
            "plan": plan_stages(first["queryPlanner"]["winningPlan"])}


def show(label: str, before: dict, after: dict) -> None:
    print(f"{label}")
    for name, row in (("before", before), ("after ", after)):
        print(f"  {name}  {row['returned']:>5} returned  {row['keys']:>6} keys examined  "
              f"{row['docs']:>6} documents examined  {row['ms']:>3} ms  {row['plan']}")
    print()


def main() -> None:
    shelter = connect(load_config())
    shelter.ping()
    database, collection = shelter.database, shelter.collection.name
    total = shelter.count({})
    print(f"{total:,} documents in {database.name}.{collection}\n")

    for rescue_type in (rf.WATER, rf.MOUNTAIN, rf.DISASTER):
        query = rf.get_query(rescue_type)
        show(f"{rescue_type} rescue query",
             explain_find(database, collection, query, COLLECTION_SCAN),
             explain_find(database, collection, query))

    for rescue_type in (rf.WATER, rf.MOUNTAIN, rf.DISASTER):
        pipeline = breed_count_pipeline(rf.get_query(rescue_type))
        show(f"{rescue_type} breed chart (aggregation)",
             explain_aggregate(database, collection, pipeline, COLLECTION_SCAN),
             explain_aggregate(database, collection, pipeline))
    shelter.close()


if __name__ == "__main__":
    main()
