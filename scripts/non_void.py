"""Combine five same-tier Spirit passives without changing the active skill."""
import struct
from pathlib import Path

from equipdesc import _fields, _ld, _read_varint, _vi
from loong_balm_text import ZH, check_hash, require, string_pool

TALENTS = "00Main/PBTable/Runtime/TalentSDesc.data"
SPIRITS = "00Main/PBTable/Runtime/SoulSkillDesc.data"
TALENT_SHA = "4d303fa3f2e64b63fa9765198065425fb656dc18c24af55de59f5f652e912496"
SPIRIT_SHA = "93a5205571c8436e765eebcab210203f453fc145b0f36b37a105d0591dffe217"
ORIGINAL = "受到攻击时，恢复少许气力"
# One EffectTalentDesc, with the original descriptions on separate lines.
DESCRIPTION = "\r\n".join((
    "【不空】受到攻击时，恢复少许气力",
    "【百足虫】增加些微移动速度",
    "【青冉冉】缓慢恢复些微生命",
    "【地狼】打中对手时，额外获得些微棍势",
    "【黑脸鬼】增加少许蓄力时积攒棍势的速度",
))

# Ranks 1–3, 4–5 and 6. Columns are Non-Void, Centipede Guai, Verdant
# Glow, Earth Wolf (AddBuffIDs) and Charface (PassiveSkillIDs).
TIERS = (
    (303172, 303100, 303161, 303162, 303188),
    (303472, 303400, 303461, 303462, 303488),
    (303672, 303600, 303661, 303662, 303688),
)
RANKS = {8020 + 100 * i: TIERS[t][0] for i, t in enumerate((0, 0, 0, 1, 1, 2))}


def patch_talents(raw: bytes) -> bytes:
    check_hash(raw, TALENT_SHA)
    rows = {_fields(row)[0][2]: row for _, _, row in _fields(raw)}
    require(len(rows) == 347, "Unexpected talent table")

    def effect(talent, field):
        value, = (v for n, w, v in _fields(rows[talent]) if (n, w) == (field, 2))
        require(value.isdigit(), f"Unexpected effect in talent {talent}")
        return value

    for tier in TIERS:
        target = tier[0]
        buffs = [effect(t, 6) for t in tier[:4]]
        passive = effect(tier[4], 5)
        old = _ld(6, buffs[0])
        require(rows[target].count(old) == 1 and len(set(buffs)) == 4, "Ambiguous buff list")
        new = _ld(5, passive) + _ld(6, b",".join(buffs))
        rows[target] = rows[target].replace(old, new, 1)
    return b"".join(_ld(1, row) for row in rows.values())


def patch_spirits(raw: bytes) -> bytes:
    check_hash(raw, SPIRIT_SHA)
    # Keep fixed32 values, resource paths, skill IDs and upgrade costs byte-exact.
    result = bytearray()
    seen = set()
    for tag, wire, row in _fields(raw):
        require((tag, wire) == (1, 2) and row[0] == 8, "Invalid spirit table")
        key, _ = _read_varint(row, 1)
        if key in RANKS:
            old = _ld(30, ORIGINAL.encode())
            require(row.endswith(_vi(29, RANKS[key]) + old), f"Wrong talent for {key}")
            row = row[:-len(old)] + _ld(30, DESCRIPTION.encode())
            seen.add(key)
        result.extend(_ld(1, row))
    require(seen == RANKS.keys(), "Missing Non-Void rank")
    return bytes(result)


def patch_zh(raw: bytes) -> bytes:
    pool = string_pool(raw)
    prefix = raw[:pool[0][2]]
    indices = set()
    for rank in RANKS:
        for suffix in ("", ".All"):
            key = f"SoulSkillDesc.{rank}.EffectTalentDesc{suffix}\0".encode()
            require(prefix.count(key) == 1, f"Missing or duplicate key for {rank}")
            index, = struct.unpack_from("<I", prefix, prefix.index(key) + len(key) + 4)
            indices.add(index)
    # Only these twelve keys reference the shared string in the supported build.
    index, = indices
    text, refs, start, end = pool[index]
    require(text == ORIGINAL and refs == 2 * len(RANKS), "Unexpected localization references")
    value = (DESCRIPTION + "\0").encode("utf-16le")
    return raw[:start] + struct.pack("<i", -(len(value) // 2)) + value + raw[end:]


def build(orig: Path, localized: bytes) -> dict[str, bytes]:
    return {
        TALENTS: patch_talents((orig / Path(TALENTS).name).read_bytes()),
        SPIRITS: patch_spirits((orig / Path(SPIRITS).name).read_bytes()),
        ZH: patch_zh(localized),
    }
