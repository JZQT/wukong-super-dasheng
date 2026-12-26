"""Simplified Chinese item and HUD descriptions for Loong Balm (2012)."""
from __future__ import annotations

import hashlib
import re
import struct
from pathlib import Path

from equipdesc import _fields, _ld, _vi

ITEMS = "00Main/PBTable/Runtime/ItemDesc.data"
ZH = "Localization/Game/zh/Game.locres"

DETAIL = "\r\n".join((
    "每饮一口，立刻恢复当前上限三成的<{0}_KW>生命</>，其后片时内再缓缓恢复四成八分。",
    "生命危急时饮酒，大大增加恢复量。生命过半时，则可获得一定<{0}_KW>棍势</>。",
    "饮罢，恢复少许<{0}_KW>法力</>，获得一定<{0}_KW>元气</>。",
    "片时内，少许增加<{0}_KW>移动速度</>，并使下次<{0}_KW>攻击</>造成更多伤害。",
))
HUD = ("恢复三成<{0}_KW>生命</>，随后缓缓恢复，危急时恢复更多\r\n"
       "恢复法力，获得元气。生命过半时，另得棍势\r\n"
       "少许增加移动速度，增加下次招式的伤害")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def check_hash(data, expected):
    require(hashlib.sha256(data).hexdigest() == expected, "Unexpected baseline version")
    return data


def patch_items(raw):
    check_hash(raw, "fd3853a54728893dd3bc7594fb741916d164d2fa0b98023084b20a731da20cd1")
    rows = _fields(raw)
    require(len(rows) == 952, "Unexpected item count")
    target, = (i for i, (_, _, data) in enumerate(rows) if _fields(data)[0] == (1, 0, 2012))
    old = rows[target][2]
    fields = _fields(old)
    require((2, 2, "龙膏".encode()) in fields, "Unexpected wine name")
    originals = {n: v.decode() for n, wt, v in fields if n in (15, 24)}
    text = {15: DETAIL.encode(), 24: HUD.encode()}
    new = b"".join(_vi(n, v) if wt == 0 else _ld(n, text.get(n, v)) for n, wt, v in fields)
    updated = raw.replace(_ld(1, old), _ld(1, new), 1)
    result = _fields(updated)
    require([i for i, row in enumerate(result) if row != rows[i]] == [target], "Unrelated item changed")
    require(_fields(result[target][2]) == [(n, wt, text.get(n, v)) for n, wt, v in fields],
            "Unexpected item fields")
    return updated, originals


def string_pool(raw):
    require(raw[16] == 3, "Only optimized v3 resources are supported")
    offset, = struct.unpack_from("<q", raw, 17)
    total, = struct.unpack_from("<I", raw, offset)
    strings = []
    p = offset + 4
    for _ in range(total):
        length, = struct.unpack_from("<i", raw, p)
        end = p + 4 + (length if length >= 0 else -length * 2)
        value = raw[p+4:end].decode("utf-16le" if length < 0 else "utf-8").rstrip("\0")
        references, = struct.unpack_from("<i", raw, end)
        strings.append((value, references, p, end))
        p = end + 4
    require(p == len(raw), "Unexpected string pool size")
    return strings


def plain(text):
    return re.sub(r"<[^>]+>", "", text)


def patch_zh(raw, originals):
    pool = string_pool(raw)
    prefix = raw[:pool[0][2]]
    updates = {}
    for field, label, text in ((15, "EffectDesc", DETAIL), (24, "HudEffectDesc", HUD)):
        for suffix in ("", ".Zhy", ".All", ".Rich"):
            key = ("ItemDesc.2012." + label + suffix).encode() + b"\0"
            require(prefix.count(key) == 1, "Missing or ambiguous key")
            index, = struct.unpack_from("<I", prefix, prefix.index(key) + len(key) + 4)
            format_text = plain if suffix in (".All", ".Rich") else str
            require(pool[index][:2] == (format_text(originals[field]), 2), "Shared or wrong source text")
            updates.setdefault(index, []).append(format_text(text))
    require(len(updates) == 4 and all(len(v) == 2 and v[0] == v[1] for v in updates.values()),
            "Unexpected localized variants")
    # Keep the original namespace/key map, source hashes, counts and all non-target strings.
    out = bytearray(raw)
    for index in sorted(updates, reverse=True):
        _, _, start, end = pool[index]
        value = (updates[index][0] + "\0").encode("utf-16le")
        out[start:end] = struct.pack("<i", -(len(value) // 2)) + value
    parsed = string_pool(out)
    require(out.startswith(prefix) and len(parsed) == len(pool), "Resource index changed")
    for i, (value, refs, _, _) in enumerate(pool):
        require(parsed[i][:2] == (updates.get(i, [value])[0], refs), f"Bad localized string {i}")
    return bytes(out)


def build(orig: Path) -> dict[str, bytes]:
    items, originals = patch_items((orig / "ItemDesc.data").read_bytes())
    raw = check_hash((orig / "Game.locres").read_bytes(),
                     "3a581cea320f36056d5fa5176c7b04d4d3d64a492fe6afa95e0437ac4345b830")
    return {ITEMS: items, ZH: patch_zh(raw, originals)}
