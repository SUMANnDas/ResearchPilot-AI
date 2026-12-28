"""Reciprocal Rank Fusion (RRF) for transparent hybrid vector + FTS retrieval."""

from collections.abc import Iterable


def reciprocal_rank_fusion(
    ranked_lists: Iterable[list[dict[str, object]]],
    *,
    id_key: str = "id",
    k: int = 60,
    limit: int = 6,
) -> list[dict[str, object]]:
    """Fuse multiple ranked chunk lists using standard RRF: sum(1 / (k + rank))."""
    scores: dict[str, float] = {}
    records: dict[str, dict[str, object]] = {}

    for results in ranked_lists:
        seen_in_list: set[str] = set()
        for rank, item in enumerate(results, start=1):
            item_id = str(item.get(id_key) or "")
            if not item_id or item_id in seen_in_list:
                continue
            seen_in_list.add(item_id)
            scores[item_id] = scores.get(item_id, 0.0) + (1.0 / (k + rank))
            if item_id not in records:
                records[item_id] = dict(item)

    sorted_ids = sorted(scores.keys(), key=lambda key: scores[key], reverse=True)
    fused: list[dict[str, object]] = []
    for item_id in sorted_ids[: max(1, limit)]:
        row = dict(records[item_id])
        row["rrf_score"] = round(scores[item_id], 6)
        fused.append(row)
    return fused
