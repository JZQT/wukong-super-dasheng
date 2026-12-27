"""Raise the carry limits of consumable medicines, preserving all other items."""
from collections import Counter

from equipdesc import _fields, _ld, _vi

ELIXIR = 4  # ConsumeDesc.ConsumeType, distinct from ItemDesc.ItemType
CARRY_MAX = 7
MULTIPLIER = 10


def raise_limits(items: bytes, consume: bytes) -> bytes:
    # Recipes and permanent stat upgrades can share names with consumables.
    targets = set()
    for _, _, row in _fields(consume):
        fields = _fields(row)
        if (2, 0, ELIXIR) in fields:
            targets.add(fields[0][2])
    if len(targets) != 22:
        raise ValueError("Expected 22 consumable medicines")

    limits = Counter()
    result = bytearray()
    for tag, wire, row in _fields(items):
        if (tag, wire) != (1, 2):
            raise ValueError("Unexpected ItemDesc layout")
        fields = _fields(row)
        item_id = fields[0][2]
        if item_id in targets:
            targets.remove(item_id)
            (limit,) = (value for n, w, value in fields if (n, w) == (CARRY_MAX, 0))
            limits[limit] += 1
            row = b"".join(
                _vi(n, limit * MULTIPLIER) if n == CARRY_MAX else
                _vi(n, value) if w == 0 else _ld(n, value)
                for n, w, value in fields
            )
        result.extend(_ld(1, row))
    if targets or limits != {1: 6, 3: 4, 6: 6, 9: 6}:
        raise ValueError(f"Unexpected retail medicine limits: {limits}, missing IDs: {targets}")
    return bytes(result)
