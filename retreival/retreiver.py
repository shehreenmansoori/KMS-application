#Center point for the whole retreival folder

from retreival.hybrid import hybrid_search


def retreive(query, organization_id, limit=5):
    return hybrid_search(
        query,
        organization_id=organization_id,
        limit=limit
    )