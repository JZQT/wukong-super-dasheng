"""Four sets of eight curio effects. Resolve every source before changing a row."""
from __future__ import annotations

import struct
from collections import Counter

import equipdesc
from equipdesc import _fields, _ld, _vi
from loong_balm import _rows
from loong_balm_text import ZH, plain, require, string_pool
from non_void import TALENTS


# The first ID is the equipped curio. Order here is the order shown in the UI.
GROUPS = (
    (16017, 16037, 16002, 16032, 16004, 16019, 16015, 16036),  # 日金乌
    (16014, 16003, 16033, 16009, 16010, 16018, 16020, 16022),  # 月玉兔
    (16023, 16001, 16029, 16034, 16008, 16006, 16013, 16024),  # 琥珀念珠
    (16040, 16012, 16031, 16028, 16005, 16011, 16021, 16035),  # 神铁碎片
)
# Sun and Moon have unused, dedicated one-level talent rows in the game.
# Amber and Stone already use theirs, but have no retail attribute rows.
LINKS = {
    16017: (6017, 106017),
    16014: (6014, 106014),
    16023: (6023, 106023),
    16040: (6040, 106040),
}


def combine_talent(target, sources, talents):
    """Keep passive groups and trigger IDs intact, including the host's own."""
    row = _fields(talents[target])
    require((9, 0, 1) in row and (4, 2, b"10") in row, f"Invalid talent {target}")
    if target not in sources:
        require(not any(k in (5, 6) for k, _, _ in row), "Expected reserved talent")
    effects = []
    for field in (5, 6):
        ids = []
        for source in sources:
            for n, w, value in _fields(talents[source]):
                if (n, w) == (field, 2):
                    ids.extend(value.split(b","))
        require(len(ids) == len(set(ids)) and all(i.isdigit() for i in ids),
                f"Invalid or repeated effect on {target}")
        if ids:
            effects.append((field, 2, b",".join(ids)))
    merged = [f for f in row if f[0] not in (5, 6)] + effects
    return b"".join(_vi(n, v) if w == 0 else _ld(n, v)
                    for n, w, v in sorted(merged, key=lambda f: f[0]))


def localized(raw, original, descriptions):
    """Keep .All free of markup, even when it shared a string with rich text."""
    pool = string_pool(raw)
    prefix = bytearray(raw[:pool[0][2]])
    updates = {}
    additions = []
    for item, desc in descriptions.items():
        for suffix, fmt in (("", str), (".All", plain)):
            key = f"EquipDesc.{item}.EquipEffectDesc{suffix}\0".encode()
            require(prefix.count(key) == 1, f"Invalid key {key!r}")
            # The four bytes after the terminated key are the source hash.
            pos = prefix.index(key) + len(key) + 4
            index, = struct.unpack_from("<I", prefix, pos)
            old, refs, _, _ = pool[index]
            require(old == fmt(original[item][14]), f"Stale description {item}{suffix}")
            if item == 16023:
                require(refs == 2, "Unexpected shared Amber string")
                if suffix:
                    require(index in updates, "Amber keys no longer share text")
                    struct.pack_into("<I", prefix, pos, len(pool) + len(additions))
                    additions.append(fmt(desc))
                    continue
            else:
                require(refs == 1, f"Shared text on {item}{suffix}")
            require(index not in updates, "Conflicting localization edits")
            updates[index] = fmt(desc)
    require(len(updates) == 7 and len(additions) == 1, "Incomplete curio text")
    struct.pack_into("<I", prefix, len(prefix) - 4, len(pool) + len(additions))

    def entry(text):
        data = (text + "\0").encode("utf-16le")
        return struct.pack("<i", -(len(data) // 2)) + data + struct.pack("<I", 1)

    out = bytearray(prefix)
    for i, (_, _, start, end) in enumerate(pool):
        out += entry(updates[i]) if i in updates else raw[start:end+4]
    for text in additions:
        out += entry(text)
    return bytes(out)


def apply(equipment, attributes, extra):
    """Apply to staged copies after the armor, gourd, wine and Spirit patches."""
    ids = [i for group in GROUPS for i in group]
    require(len(set(ids)) == len(ids) == 32 and 16026 not in ids, "Wrong curio selection")
    rows = {r["ID"]: r for r in equipment["List"]}
    original = {i: equipdesc.field_map(rows[i], strict=True) for i in ids}
    attrs = {r["ID"]: r for r in attributes["List"]}
    talents = _rows(extra[TALENTS])
    texts = {}
    for group in GROUPS:
        host = group[0]
        attr_id, talent_id = LINKS[host]
        base = original[host]
        require(len(group) == 8 and base.get(12, attr_id) == attr_id
                and base.get(13, talent_id) == talent_id, f"Unexpected links for {host}")
        if host in (16014, 16017):
            require(base[11] == 21 and 13 not in base and base[3].encode() in talents[talent_id],
                    "Sun/Moon set or talent mismatch")
        totals = Counter()
        sources = []
        lines = []
        for i in group:
            src = original[i]
            require(src[2] == 7 and (12 in src or 13 in src), f"Invalid curio {i}")
            if 12 in src:
                for stat in attrs[src[12]]["Attrs"]:
                    totals[stat["AttrID"]] += stat["Value"]
            if 13 in src:
                sources.append(src[13])
            lines.append(f"【{src[3]}】{src[14]}")
        # Sum matching attributes once. This includes all four resistances and
        # also keeps signed values such as White Fox Brush's duration modifier.
        if 12 not in base:
            require(attr_id not in attrs, f"Attribute ID {attr_id} already in use")
            attrs[attr_id] = {"ID": attr_id}
            attributes["List"].append(attrs[attr_id])
        attrs[attr_id]["Attrs"] = [{"AttrID": k, "Value": v} for k, v in totals.items()]
        talents[talent_id] = combine_talent(talent_id, sources, talents)
        texts[host] = "\r\n".join(lines)
        for field, value in ((12, attr_id), (13, talent_id), (14, texts[host])):
            equipdesc._set_field(rows[host], field, value)
    extra[TALENTS] = b"".join(_ld(1, row) for row in talents.values())
    extra[ZH] = localized(extra[ZH], original, texts)
