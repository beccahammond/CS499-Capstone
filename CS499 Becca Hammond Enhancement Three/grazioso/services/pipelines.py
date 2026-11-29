# Becca Hammond
# CS499 Enhancement Three - Databases
# 11/23/2026
# Version 3.0
#
# Purpose: Aggregation pipelines the dashboard runs inside MongoDB.
#
# Version 1.0 counted breeds for the pie chart by downloading every matching
# record and running pandas value_counts(). Version 2.0 streamed only the
# breed field and counted in Python, which was faster but still sent every
# matching record over the network. This pipeline does the grouping and
# counting on the server and sends back at most 10 small documents.


def breed_count_pipeline(query: dict, limit: int = 10) -> list:
    """
    Count animals by breed for the records that match query and return the
    most common breeds first.

    $match runs first so it can use the compound index for rescue queries.
    Ties in the count are broken by breed name, so the chart is the same
    every time.
    """
    pipeline = []
    if query:
        pipeline.append({"$match": query})
    pipeline += [
        {"$group": {"_id": "$breed", "count": {"$sum": 1}}},
        {"$sort": {"count": -1, "_id": 1}},
        {"$limit": limit},
    ]
    return pipeline
