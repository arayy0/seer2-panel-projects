#!/usr/bin/env python3
"""Restore the native treasure UI vector symbols after publishing assets.fla.

The native vector/font/button/clip payloads are from the previously reviewed
NewPetStoragePanel.swf (git blob 6296e639d138de877f6803cc480da11da1b89a26,
source commit 17dddd7ee8a012485b50858d0b42e016255401d2). Only the treasure
controls are extracted; the rest of the library is carried through unchanged.
No assets.fla conversion or rasterization is performed.
"""
from __future__ import annotations
import argparse
import base64
from pathlib import Path
import struct
import zlib

# (SWF tag, native source character ID, payload, character-reference offsets).
# Offsets refer to actual ID fields in DefineEditText/DefineSprite/DefineButton2,
# never arbitrary matching bytes; all shapes have self-contained vector fills.
NATIVE_TAGS = [
    (75, 230, "5gAEBAdTaW1TdW4AAAA=", {}),
    (73, 230, "5gAA", {}),
    (83, 231, "5wBvsNGx3V+/gG+0kZPeT7gAAAEAEBYb/wEeAAAAUuX5NBEtqMn5L7sLmALTHAOyz3NjgAAmbr1mAEs5AOxMLMcgABagAA==", {}),
    (37, 232, "6ABXsKV7CZhtMOYA8ACT9Tz/AgAAAAAAACgAAA==", {230:[10]}),
    (2, 233, "6QBvxdEJ47+MgAEATOj3ABAVTEyh2E3Rr1EWirsJmqw1MGjdsQ2a7MfqtNhUiQAvVtaD+q3kATuA2JvVRRAzhsPuqg3LhJcABdu3vQu1aAKlrliPJ6g1JmS+wm6K+xZ5L7CbosbEJn4jYfdlXkAcqA3Lfs1WhhoyaCedG8pZoR6NGwm5M7Fno07CbkzsWmjPuJTOnGg5p5aBUct/bDRlXMW7EnkuCo5bi2G3NxsSeagFRy2JsNubjYk81AKiEj7Qek+T6HjyeoNSZkvsJ2ivsWWS+wnaLGxB5+I2H3ZV5AHKgNy37NVoX6MmgpEoFeUs0I9GjYTsmdiy0adhOyZ2LPRn3EpnTgFQK39sM2VsxbsSmS4KgVuLYbM3GxKZqAVArYmw2ZuNiUzUArYrkbRd09JR7PcGhDtCUrWMg6DW31TpO2MAsZcYEGBoO6L+pSkvA+m0/YamDVvaDm31r9C7RizH6/l/Qd1hEOg3GUAJZttBgFahs66lbRh1FWjNoN6LWY3RfzJ6KeYnRdzL7KtGB2Tx7RUGpZ0YdB2MwAS1b+npSTpHMDQw0Y8h8rXrIR4yVR/RtBYldzHrpt9lukAQuA2LPRj1HeVc2ZnWln7l80YtxV6qIFbm8v6kTXrX6iyMwATzb6DOitp7Tj2moNiv0Zs4qayVvQo0Y9hw0XQVvjx7ur6MDsoj2ewNS5ox6DMZQAnu0/QcBW7vJm6ldCfdtegyCtuGv9RHou6l3RZ1Fmi9sR2jFqK9GfUuaMeokzY6Dea8Fi7vH2ok24ifHhNgaF+rgyHiYEvWqmgsY37K1EGqukAapA3LRow70FYNRVvwCe2F7Ktat8FixfVGpP2XDQh2ZDUjaMWo62bLQf2U7UY6LwLE7ePNB/Xuc7qj0It286GGrfzGZz31jqoLHrubtliyiuswizrHqJ9F7UmSYAc76bptNDUnROAGpV0YtB7O3us3eylezPaiMFjk/O+pf0b9iN0UdTBq09hJzZ6iXNbsI2qtBY5R4NIAjcBuVvRi2EzVv7F1ox7CNox7Fvoxbiy0Xti30XdhE0Xdi81UOopypmjhoPaqEFjpfcG7XtxU7qi1L+zA7Ezsv+pfHaiE870oC7cAak6S4DYmO6AO0XtRDoy6jrRX13SMlpICea/URaOGl/GRXUCnRvBagu+BaiLVs6l7VTjq3yPHQdzX6i3ZWMxei3qTdZZtnSfQS0XdS9JmB1fr4VNfJbJ4hsBoTaMeYqJQOdZKVqXdGXUT6sPQk0ZdBzNiCrUI91UmYjRdzMbqa0Jt2zZmN1F6FO7PtBfRazEatzQaBVzMzar3QR1YeheA", {}),
    (39, 234, "6gABAIYGBgEA5wAAjgYmAgDoABiqnFJkYXlzAIYGBgMA6QAAQAAAAA==", {231:[9], 232:[17], 233:[33]}),
    (2, 235, "6wBvzVDL47+MAAEATOj3ABANSnTT1JWi1qNt1H6D+7cdRnozak3NtoPSKfga6NGhFmoiArDYnNFnUbZqwVH3OurS2K7NxqUs1GxWaq7UU5s9xBZrdRSCpGK90WNBeRb8C7Vmal/NRmU0WcxuavLh5lwVGlfGpS1buwrat7YqtG3YVtW/uSzVQ7Crop7FVqothW1UexVaqDcXkjQP82jNqW9FDHWCpIL9zMaLGgrIgCHprE0tCLTy/EBYAKmEtXQb0aMicuXm3zGaNOZTNtqYNVnIAogACpcrc1i10YkMBoKaNeRcWB96epNCMFQD2VmS0cJDwAMNmW3Jfot7iv0Vdyn6LW4sc18QLYblU0XNxRaKG5XtFzcUWitEK1+pc0WNR3IeABfq38x+jICtceTcyOW9zxjuW/PVkVvYZkdFvQfjWBGM6rbDLnYyJWb9RBoygrXBnLcl+i1sK+insUui1sLeq6iFq/Qu0W9RDpU9kE8Aw2b3YWdGbYp9G3YWNGYFasuCxkUUWlgLMfozZl47h7jXuoal3aNIYK2Ua40GNVzlxNCzVhgrZRl7QY1XuhRqwwVOlHm6uYhef0I9FjUWyLAATbtD1MAKmqkDdWOg/u0/QhBWhbfGZbRb0HtKH2dEdotgalrXxWx9Vb4K2D8R2EWRUH+vdouxT7rPBYlTy9upaMKM/zMbt02I7dT+wxRtCK2a/Qfzv7GTgJbtA2JDRf2E0FiJPJmWsz6nqWtY9DGFTv6D2jPmWBW/jJ+6xNRFuzzUvAsRL6O1Fuqk1KercBYiX2dqLdF2MKM/1LOrcBW9TJ+jfqXdFHYutF/YRt1BxhTr+pZ0W9R3IqD/Tu3DIfRhyJBW2vZugzIwCFNrDzNTBr9rcsrmS0WwWKD946qDUQ6uDUvgsUo6n1L+qh1EOrfBY+Jx7oRaeHo/I1/IzRY0GY1hFbOO+op0ZdS5pEwBY8n0LouaCuixoVaLmgtqq5P11PtRHo0aFkViM6t7Qe0Y9CLRp0H9GTYrgWOi9BSBnq/aDOjDmYk2B9w197mxNaL2wkaxacFjt3TG5MNF/UV6+brPZWhZouaiORgASnaKW+wsaruMKr/2L3Rc2FKVAC/YdmeBY2xzTrGVNS1p2fk8V1AyJ1UGgpIkALzIR0PKC1Az47zXalTdXGos0V9B/Rp0FZGgvpN2xalPNloQgtQM+Z9l+zI7MFmPBahH8zbLzEL1+ZfZgcxwKarAdCPRX1GUawEvrJ4NS5nu7PYgAA==", {}),
    (39, 236, "7AABAIYGBgEA5wAAjQYmAgDoABiqnFJ0eHQAhgYGAwDrAABAAAAA", {231:[9], 232:[17], 235:[32]}),
    (32, 237, "7QBn4SiX8hMgAQBS5fkAABAViiX8nlUB0VYctgOhVAA=", {}),
    (83, 238, "7gBn+KgH+JOAYAAniAATCAAAAR4AAABM6Pf/ASWJ4jb5gBH0DGbRMr4A5IozXoBo502jngFzw3nMAXJfnTF+ehgHI6+ZCAC8xmMDIAR+FDXwAAEQgrhC5Zagv2ACAP///wD/8+/1mQAQDYigAB5IozXoBomM/RGQITdIL/ApbALSlcAgAQvTgO8dTpzaOffAD4ABAFLl+f8AEBWJcBX9VNqXs1upRzZ7EDmt1KObPUt6trUS5sdRfmv2H/Rv1F+ijqIgWJah4aqyQBagDUp6e0tBzaJp8ZFIBmP1U2pbksA6r29dht41KTpPIDUlatrQfyte0kmtSXq2NR1q3dRVqo9BPK06NuoqBW3IbOxH5fWTlecDQm1bWYvOfGsTW1F2ntXYaNVOCttY5tuO56zzmMyzg0FdVPqUI7AvHXqq69iiTdLcDUr6tjQUjOAkdZidt0qbUX6yynaQXmozBW80dmlRPSjRqMNugibL7KAN3AGpJ1bWojjYAGNG7UqatnQczr3lXM2OpV1bGopy9muzU1GQK1eig4Uk1K+rL1K0k4AFO7MtRRurnOk2gluzfUUvgAEATOj3/wEeAAAATOj3/xElTZEl25KzvO6yzstv7FFl72MuKWpake5qr0uzTadrsyLqpBUCpiV72r5PnVstTcunRmMgGd+s5Y59yjzrAI8A0aPRgIjAkxi1HCvbtjyfLd57Wm71BMFNqUB7ie1vvsrLkLtyC2dy4/gUrNHy5yvRBr6Kd/fUxaiJdKid3CNIC5zmnn1GPe7gzyLFTA8YFGKSo4V760TLYZ9Z+duVgNSsom2LcFSyKHsUQKhrZ3eg6eAA", {}),
    (83, 239, "7wBn+KgH+JOAZ/6niAATCAAAAR4AAABM6Pf/ASWJgkX5tEyvgDkijNegGjnTaOeAXPDecwBcl+dMX56GAcjr5kIALzGYwMgBH4UNmAEfQMXwAAEQgre+5ZaeE6gCAP///wD/8+/1mQAQFYluRhm0TG+AOSKM16AaOfP0ecCLLSC8P6W/90pX/4AH0U4DRHUFr4ABAFLl+f8AEBWJcBX9VNqXs1upRzZ7EDmt1KObPUt6trUS5sdRfmv2H/Rv1F+ijqIgWJah4aqyQBagDUp6e0tBzaJp8ZFIBmP1U2pbksA6r29dht41KTpPIDUlatrQfyte0kmtSXq2NR1q3dRVqo9BPK06NuoqBW3IbOxH5fWTlecDQm1bWYvOfGsTW1F2ntXYaNVOCttY5tuO56zzmMyzg0FdVPqUI7AvHXqq69iiTdLcDUr6tjQUjOAkdZidt0qbUX6yynaQXmozBW80dmlRPSjRqMNugibL7KAN3AGpJ1bWojjYAGNG7UqatnQczr3lXM2OpV1bGopy9muzU1GQK1eig4Uk1K+rL1K0k4AFO7MtRRurnOk2gluzfUUvgAEATOj3/wEeAAAATOj3/xElTZEl25KzvO6yzstv7FFl72MuKWpake5qr0uzTadrsyLqpBUCpiV72r5PnVstTcunRmMgGd+s5Y59yjzrAI8A0aPRgIjAkxi1HCvbtjyfLd57Wm71BMFNqUB7ie1vvsrLkLtyC2dy4/gUrNHy5yvRBr6Kd/fUxaiDcOjAoxYndwjSAuc5p59Rj3u4M8ixUwOSpA2t7DPrPztysa0TINSsom2LcFSyKHsUQKhrZ3eg6eAA", {}),
    (83, 240, "8ABn+KgH+JOAYAAniAATCAABAFLl+f8AEBWJcBX9VNqXs1upRzZ7EDmt1KObPUt6trUS5sdRfmv2H/Rv1F+ijqIgWJah4aqyQBagDUp6e0tBzaJp8ZFIBmP1U2pbksA6r29dht41KTpPIDUlatrQfyte0kmtSXq2NR1q3dRVqo9BPK06NuoqBW3IbOxH5fWTlecDQm1bWYvOfGsTW1F2ntXYaNVOCttY5tuO56zzmMyzg0FdVPqUI7AvHXqq69iiTdLcDUr6tjQUjOAkdZidt0qbUX6yynaQXmozBW80dmlRPSjRqMNugibL7KAN3AGpJ1bWojjYAGNG7UqatnQczr3lXM2OpV1bGopy9muzU1GQK1eig4Uk1K+rL1K0k4AFO7MtRRurnOk2gluzfUUvgAABHgAAAEzo9/8BJYigTD5IozXoBo502jngFzw3nMAXJfnTF+ehgHI6+ZCAC8xmMDIAR+FDZgBH0DGbRMr4AfAAARCCuELllqC/YAIA////AP/z7/WZABANiKAAHkijNegGiYz9EZAhN0gv8ClsAtKVwCABC9OA7x1OnNo598APgAEATOj3/wEeAAAATOj3/xElTZEl25KzvO6yzstv7FFl72MuKWpake5qr0uzTadrsyLqpBUCpiV72r5PnVstTcunRmMgGd+s5Y59yjzrAI8A0aPRgIjAkxi1HCvbtjyfLd57Wm71BMFNqUB7ie1vvsrLkLtyC2dy4/gUrNHy5yvRBr6Kd/fUxaiDcOjAoxYndwjSAuc5p59Rj3u4M8ixUwOSpA2t7DPrPztysa0TINSsom2LcFSyKHsUQKhrZ3eg6eAA", {}),
    (39, 241, "8QABAIYGBgQA8AAAQAAAAA==", {240:[9]}),
    (34, 242, "8gAAAAAP7QABAAAEAe4ABQAABALvAAUAAAQE8QACAMXmZvMzHQCwaM0zTNQACPAABQDF5mbzMx0AsGjNM0zUAAA=", {237:[6], 238:[13], 239:[20], 240:[46], 241:[27]}),
    (83, 243, "8wBn+KgH+JOAYAAniAATCAABAFLl+f8AEBWIohW9hj1XmpR0adywaK+pS1YmwzaN2o00UgVtaGHuTjVt7j12XWUAisgNyZatncX+dN82m5N9W9uMnRsBW7somwx6tnYmtWzuPvVT7Exqp9hi1U2xPaq3UdZXrRq1FWqrkAYoA3Itq2dhq1aexO6toFbcin6iDVS6mDZQZAFJgNSHq39RPlatWluULVt7i+0adRVorgrTMNfcquvIo3EXEgBunyXUVaR3tFSQBOcDclerb1nK2pc1bmw1aNeov0Vdho1UgK0IEv1FOi9qL9VPqUdlU1K+zWbFNqrJAEty5OSbwNSpq2tRBIMABfoy6lPVs6i3Ri1E+i9sLWjECtTJfdRbpUdkGJRAzG6qDUuyWgZ3670sFL2XWwnaqfYo8+nR9ZcGhPuqeUAivANCPVt6CGdOdmB1L2/7oKX8p5gNS5q28xMgoAEm8FVzQt1bOos0adRTor6i/RdzmxrHU9RVp3aBUnp27dRu1lW8ZGFBmM1U2pcjuDcdfK5r5ItOKOhDq2sxudMdZKft36vUVaS3dZaPqLAUnd56j3Rs1Imn9R8AAAEeAAAATOj3/wElieI2+YAR9Axm0TK+AOSKM16AaOdNo54Bc8N5zAFyX50xfnoYByOvmQgAvMZjAyAEfhQ18AABEIK4QuWWoL9gAgD///8A//Pv9ZkAEA2IoAAeSKM16AaJjP0RkCE3SC/wKWwC0pXAIAEL04DvHU6c2jn3wAAA", {}),
    (83, 244, "9ABn+KgH+JOAZ/6niAATCAABAFLl+f8AEBWJaB09Sjo07lg0V9SlqxNhm0btRpopbDHqvAVtaGHuTjVt7j12XWUAisgNyZatncX+dN82m5N9W9uMnRsBW7somwx6tnYmtWzuPvVT7Exqp9hi1U2xPaq3UdZXrRq1FWqrkAYoA3Itq2dhq1aexO6toFbcin6iDVS6mDZQZAFJgNSHq39RPlatWluULVt7i+0adRVorgrTMNfcquvIo3EXEgBunyXUVaR3tFSQBOcDclerb1nK2pc1bmw1aNeov0Vdho1UgK0IEv1FOi9qL9VPqUdlU1K+zWbFNqrJAEty5OSbwNSpq2tRBIMABfoy6lPVs6i3Ri1E+i9sLWjECtTJfdRbpUdkGJRAzG6qDUuyWgZ3670sFL2XWwnaqfYo8+nR9ZcGhPuqeUAivANCPVt6CGdOdmB1L2/7oKX8p5gNS5q28xMgoAEm8FVzQt1bOos0adRTor6i/RdzmxrHU9RVp3aBUnp27dRu1lW8ZGFBmM1U2pcjuDcdfK5r5ItOKOhDq2sxudMdZKft36vUVaS3dZaPqLAUnd56j3Rs1Imn9R8AAAEeAAAATOj3/wElieIVXhQ2YAR9Axm0TK+AOSKM16AaOdNo54Bc8N5zAFyX50xfnoYByOvmQgAvMZjAyAEd8AABEIK3vuWWnhOoAgD///8A//Pv9ZkAEBWJbkYZtExvgDkijNegGjnz9HnAiy0gvD+lv/dKV/+AB9FOA0R1BaAA", {}),
    (39, 245, "9QABAIYGBgMA8wAAQAAAAA==", {243:[9]}),
    (34, 246, "9gAAAAAP7QABAAAEAfMABAAABAL0AAQAAAQE9QACAMXmZvMzHQCwaM0zTNQACPMABADF5mbzMx0AsGjNM0zUAAA=", {237:[6], 243:[13,46], 244:[20], 245:[27]}),
]
PLACEMENTS = [
    bytes.fromhex("26b000f600c55698aac4382584e70074726561737572655175697442746e00"),
    bytes.fromhex("26b100f200c55698aac4382584e700747265617375726546696e69736842746e00"),
    bytes.fromhex("26b200ec00c5b332d9993873a5550074726561737572654d6300"),
    bytes.fromhex("26b300ea00c5b332d9993873a55500747265617375726546696e6973684d6300"),
]
START_MATRIX = bytes.fromhex("c55698aac4382584e700")
NAMES = (b"treasureQuitBtn", b"treasureFinishBtn", b"treasureMc", b"treasureFinishMc")
CHAR_TAGS = {2, 6, 7, 10, 11, 14, 20, 21, 22, 32, 33, 34, 35, 36, 37, 39,
             46, 48, 60, 62, 75, 83, 84, 87, 90, 91}


def u16(data, offset=0):
    return struct.unpack_from("<H", data, offset)[0]


def tag(kind, payload):
    n = len(payload)
    return ((struct.pack("<H", kind << 6 | n) if n < 63 else
             struct.pack("<HI", kind << 6 | 63, n)) + payload)


def parse_tags(data):
    pos = 0
    while pos < len(data):
        start = pos
        if pos + 2 > len(data):
            raise ValueError("truncated tag header")
        h = u16(data, pos)
        kind, length = h >> 6, h & 63
        pos += 2
        if length == 63:
            if pos + 4 > len(data):
                raise ValueError("truncated tag size")
            length = struct.unpack_from("<I", data, pos)[0]
            pos += 4
        if pos + length > len(data):
            raise ValueError("truncated tag payload")
        payload = data[pos:pos + length]
        pos += length
        yield kind, payload, data[start:pos]
        if kind == 0:
            if pos != len(data):
                raise ValueError("unexpected bytes after End")
            return
    raise ValueError("missing End tag")


def replace_id(payload, offset, old_id, new_id):
    if u16(payload, offset) != old_id:
        raise ValueError("native ID field does not match source")
    struct.pack_into("<H", payload, offset, new_id)


def native_payloads(mapping):
    for kind, old_id, b64, refs in NATIVE_TAGS:
        payload = bytearray(base64.b64decode(b64))
        replace_id(payload, 0, old_id, mapping[old_id])
        for ref, offsets in refs.items():
            for offset in offsets:
                replace_id(payload, offset, ref, mapping[ref])
        yield kind, bytes(payload)


def native_placements(mapping):
    for original in PLACEMENTS:
        p = bytearray(original)
        old_id = u16(p, 3)
        replace_id(p, 3, old_id, mapping[old_id])
        yield bytes(p)


def decode_swf(data):
    if data[:3] == b"CWS":
        raw = zlib.decompress(data[8:])
    elif data[:3] == b"FWS":
        raw = data[8:]
    else:
        raise ValueError("expected uncompressed or zlib-compressed SWF")
    if len(raw) + 8 != struct.unpack_from("<I", data, 4)[0]:
        raise ValueError("SWF size mismatch")
    off = (5 + 4 * (raw[0] >> 3) + 7) // 8 + 4
    return data[3:4], raw[:off], list(parse_tags(raw[off:]))


def add_treasure_assets(data):
    version, header, top = decode_swf(data)
    ids = [u16(p) for k, p, _ in top if k in CHAR_TAGS]
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate character IDs")
    candidates = []
    for index, (kind, payload, _) in enumerate(top):
        if kind != 39:
            continue
        inner = list(parse_tags(payload[4:]))
        starts = [p for k, p, _ in inner if k == 26 and p.endswith(b"treasureStartBtn\x00")]
        if starts:
            candidates.append((index, payload, inner, starts))
    if len(candidates) != 1:
        raise ValueError("expected one pet-info sprite with treasureStartBtn")
    index, payload, inner, starts = candidates[0]
    if len(starts) != 1 or starts[0][0] != 0x26 or starts[0][5:-17] != START_MATRIX:
        raise ValueError("original treasureStartBtn transform changed; review treasure placement before republishing")

    existing = {name: [p for k, p, _ in inner if k == 26 and p.endswith(name + b"\x00")]
                for name in NAMES}
    if any(existing.values()):
        if not all(len(v) == 1 for v in existing.values()):
            raise ValueError("partially patched treasure assets; do not duplicate")
        # The four placements retain their exact matrices and reference IDs.
        mapped_start = u16(existing[NAMES[0]][0], 3) - (246 - 230)
        mapping = {i: mapped_start + i - 230 for i in range(230, 247)}
        expected_defs = list(native_payloads(mapping))
        expected_places = list(native_placements(mapping))
        top_defs = [(k, p) for k, p, _ in top if (k in CHAR_TAGS or k == 73)
                    and len(p) >= 2 and u16(p) in set(mapping.values())]
        if top_defs != expected_defs or [existing[n][0] for n in NAMES] != expected_places:
            raise ValueError("existing treasure assets differ from the reviewed native patch")
        return data

    new_depths = {u16(p, 1) for p in PLACEMENTS}
    for kind, p, _ in inner:
        if kind == 26 and u16(p, 1) in new_depths:
            raise ValueError("treasure placement depth already in use")
        if kind == 70 and u16(p, 2) in new_depths:
            raise ValueError("treasure placement depth already in use")
    if u16(payload, 2) != 1 or [k for k, _, _ in inner].count(1) != 1:
        raise ValueError("pet-info sprite must have a single timeline frame")
    first_new = max(ids) + 1
    if first_new + 16 > 65535:
        raise ValueError("no free character ID range")
    mapping = {i: first_new + i - 230 for i in range(230, 247)}
    patched_inner = []
    # Add the reviewed native controls above the existing timeline layers.
    for kind, _, encoded in inner:
        if kind == 1:
            patched_inner.extend(tag(26, p) for p in native_placements(mapping))
        patched_inner.append(encoded)

    patched_sprite = tag(39, payload[:4] + b"".join(patched_inner))
    out = bytearray(header)
    for i, (_, _, raw_tag) in enumerate(top):
        if i == index:
            for k, p in native_payloads(mapping):
                out.extend(tag(k, p))
            out.extend(patched_sprite)
        else:
            out.extend(raw_tag)
    result = b"CWS" + version + struct.pack("<I", len(out) + 8) + zlib.compress(out, 9)
    # Validate the final SWF and run the idempotent verifier.
    decode_swf(result)
    if add_treasure_assets(result) != result:
        raise ValueError("patch is not idempotent")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("assets", type=Path, nargs="?",
                        default=Path(__file__).resolve().parents[1] / "src/_assets/assets.swf")
    parser.add_argument("--check", action="store_true", help="verify already patched without writing")
    args = parser.parse_args()
    source = args.assets.read_bytes()
    result = add_treasure_assets(source)
    if args.check:
        if result != source:
            raise SystemExit("treasure assets not patched")
        print("Native treasure assets verified.")
    elif result == source:
        print("Native treasure assets already patched.")
    else:
        args.assets.write_bytes(result)
        print("Native treasure assets added to", args.assets)


if __name__ == "__main__":
    main()
