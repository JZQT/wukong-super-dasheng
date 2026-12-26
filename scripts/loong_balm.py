"""Add six wine bonuses to Loong Balm without changing the source wines."""
from __future__ import annotations

from hashlib import sha256
from pathlib import Path

from equipdesc import _fields, _ld, _vi

CONSUME = "Runtime/ConsumeDesc.data"
BUFFS = "NoneRuntime/FUStBuffDesc-Item.data"
ICONS = "NoneRuntime/FUStBuffIconDesc.data"
BASELINES = {
    CONSUME: "74c48d7c0395bfa80e0761d0affcf9ee7bf2c72072c7541206be63f397c1c336",
    BUFFS: "79a2ace931c9f1ba65f83c43f6e831ece15364caab63ba55f9c021795294f4a4",
    ICONS: "bba50595883e99252540f1c998151a6c74259131e5bbde140a58bf629ae2a5a8",
}


def _rows(data: bytes) -> dict[int, bytes]:
    result = {}
    for n, wt, body in _fields(data):
        if (n, wt) != (1, 2):
            raise ValueError("Unexpected table field")
        field, kind, key = _fields(body)[0]
        if (field, kind) != (1, 0) or key in result:
            raise ValueError("Missing or duplicate row ID")
        result[key] = body
    return result


def _bonus(original: bytes, new_id: int, label: str, *, delayed: bool = False) -> bytes:
    """Clone a retail buff, dropping only the leading on-use HP recovery."""
    fields = _fields(original)
    first = next(value for n, wt, value in fields if (n, wt) == (19, 2))
    effect = _fields(first)
    # Generation / RecoverAttr / HP (packed attribute ID 151).
    if (effect[:2] != [(1, 0, 1), (2, 0, 3)] or effect[2][:2] != (5, 2)
            or not effect[2][2].startswith(b"\x97\x01")):
        raise ValueError(f"Unexpected source healing effect for {label}")
    parts = []
    for n, wt, value in fields:
        if n == 1:
            value = new_id
        elif n == 2:
            value = label.encode("utf-8")
        elif n == 19 and value == first:
            continue
        elif delayed and n == 9:
            # Time triggers once on activation. Start at t=1, then t=2..8.
            # Keep 92012 and its 30% instant heal completely untouched.
            parts.append(_vi(8, 1000))
            value = 7000
        parts.append(_vi(n, value) if wt == 0 else _ld(n, value))
    return _ld(1, b"".join(parts))


def build(orig: Path) -> dict[str, bytes]:
    raw = {}
    for entry, expected in BASELINES.items():
        data = (orig / Path(entry).name).read_bytes()
        if sha256(data).hexdigest() != expected:
            raise ValueError(f"Unexpected retail baseline for {entry}")
        raw[entry] = data

    buffs = _rows(raw[BUFFS])
    extra = b"".join((
        _bonus(buffs[92008], 92101, "龙膏·干和烧缓回", delayed=True),
        _bonus(buffs[92019], 92102, "龙膏·琼浆法力"),
        _bonus(buffs[92023], 92103, "龙膏·九霞清醑元气"),
        _bonus(buffs[92009], 92104, "龙膏·蓝桥风月移速"),
    ))
    updated = raw[BUFFS] + extra
    if len(_rows(updated)) != len(buffs) + 4:
        raise ValueError("Unexpected bonus count")

    items = _rows(raw[CONSUME])
    original = items[2012]
    if _fields(original) != [(1, 0, 2012), (2, 0, 1), (4, 2, _vi(2, 92012))]:
        raise ValueError("Unexpected Loong Balm record")
    # Test Pinebrew before Worryfree Brew, and both before Loong Balm's heal.
    # 2816 is Bluebridge Romance's second speed effect, already in Talent.
    triggers = (92025, 92024, 92012, 92101, 92102, 92103, 92104, 2816)
    patched = _vi(1, 2012) + _vi(2, 1) + b"".join(_ld(4, _vi(2, i)) for i in triggers)
    data = raw[CONSUME].replace(_ld(1, original), _ld(1, patched), 1)
    if _rows(data) != {**items, 2012: patched}:
        raise ValueError("Unexpected changes outside Loong Balm")
    # Copy HUD mappings only. Never attach the donor buffs themselves.
    # The shared second speed component (2816) stays unmarked.
    icons = _rows(raw[ICONS])
    icon_data = raw[ICONS]
    for target, source, icon in ((92104, 92009, 3004), (92012, 96029, 1030)):
        donor = icons[source]
        if target in icons or _fields(donor) != [(1, 0, source), (2, 0, icon), (3, 2, b"Guard")]:
            raise ValueError(f"Unexpected HUD mapping for {source} -> {target}")
        icons[target] = _vi(1, target) + donor[len(_vi(1, source)):]
        icon_data += _ld(1, icons[target])
    if _rows(icon_data) != icons:
        raise ValueError("Unexpected HUD mapping change")
    return {CONSUME: data, BUFFS: updated, ICONS: icon_data}
