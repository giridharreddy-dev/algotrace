"""Security, Cryptography, Computer Networks, String Matching, and OS/Systems algorithms.

Pure Python standard library only for full CLI and Pyodide compatibility.
Exports SEC_NET_CS_CATALOG and SEC_NET_CS_RUNNERS for modular registration.
"""

from __future__ import annotations

import contextlib
import heapq
import math
from collections import deque
from collections.abc import Callable

from .core import Algorithm, Recorder

CRYPTO_DISCLAIMER = (
    "Educational Demonstration Only — Not Production-Secure. "
    "Verifies textbook/specification steps only; do not use custom educational implementations for real security."
)

# ---------------------------------------------------------------------------
# Catalog helper builders
# ---------------------------------------------------------------------------


def _crypto(
    title: str,
    best: str,
    average: str,
    worst: str,
    space: str,
    note: str,
    pseudocode: tuple[str, ...],
    *,
    input_mode: str = "params",
    view: str = "table",
    family: str = "crypto",
    defaults: dict | None = None,
    prerequisites: tuple[str, ...] = (),
    tags: tuple[str, ...] = (),
) -> Algorithm:
    return Algorithm(
        title=title,
        category="crypto_math",
        best=best,
        average=average,
        worst=worst,
        space=space,
        note=note,
        pseudocode=tuple(pseudocode),
        family=family,
        view=view,
        input_mode=input_mode,
        defaults=defaults,
        prerequisites=prerequisites,
        educational_disclaimer=CRYPTO_DISCLAIMER,
        tags=tags,
    )


def _network(
    title: str,
    best: str,
    average: str,
    worst: str,
    space: str,
    note: str,
    pseudocode: tuple[str, ...],
    *,
    input_mode: str = "params",
    view: str = "table",
    family: str = "network",
    defaults: dict | None = None,
    prerequisites: tuple[str, ...] = (),
    tags: tuple[str, ...] = (),
) -> Algorithm:
    return Algorithm(
        title=title,
        category="network",
        best=best,
        average=average,
        worst=worst,
        space=space,
        note=note,
        pseudocode=tuple(pseudocode),
        family=family,
        view=view,
        input_mode=input_mode,
        defaults=defaults,
        prerequisites=prerequisites,
        tags=tags,
    )


def _string(
    title: str,
    best: str,
    average: str,
    worst: str,
    space: str,
    note: str,
    pseudocode: tuple[str, ...],
    *,
    view: str = "table",
    defaults: dict | None = None,
    prerequisites: tuple[str, ...] = (),
    tags: tuple[str, ...] = (),
) -> Algorithm:
    return Algorithm(
        title=title,
        category="string",
        best=best,
        average=average,
        worst=worst,
        space=space,
        note=note,
        pseudocode=tuple(pseudocode),
        family="string_matching",
        view=view,
        input_mode="text_pair",
        defaults=defaults,
        prerequisites=prerequisites,
        tags=tags,
    )


def _os_geo(
    title: str,
    best: str,
    average: str,
    worst: str,
    space: str,
    note: str,
    pseudocode: tuple[str, ...],
    *,
    input_mode: str = "params",
    view: str = "table",
    family: str = "systems",
    defaults: dict | None = None,
    prerequisites: tuple[str, ...] = (),
    tags: tuple[str, ...] = (),
) -> Algorithm:
    return Algorithm(
        title=title,
        category="os_geometry",
        best=best,
        average=average,
        worst=worst,
        space=space,
        note=note,
        pseudocode=tuple(pseudocode),
        family=family,
        view=view,
        input_mode=input_mode,
        defaults=defaults,
        prerequisites=prerequisites,
        tags=tags,
    )


# ---------------------------------------------------------------------------
# 1. Cryptography & Number Theory (36)
# ---------------------------------------------------------------------------


def _bitwise_byte_pass(rec: Recorder, text: str, op_label: str, fn: Callable[[int], int], *, extra_meta: dict | None = None) -> dict:
    raw = text.encode("utf-8")
    headers = ["Index", "Char", "Dec", "Binary", "Operation", "Result Bin", "Result Hex", "Out Char"]
    rows: list[list] = []
    out_bytes: list[int] = []
    if not raw:
        rows.append(["—", "—", 0, "00000000", op_label, "00000000", "0x00", "—"])
        rec.emit_table("bitwise", "Empty input string; zero bytes processed.", 1, headers, rows, active_cells=[(0, 4)])
        res = {"input": text, "bytes": [], "hex": "", "output": ""}
        if extra_meta:
            res.update(extra_meta)
        return res

    for idx, b in enumerate(raw):
        rec.step()
        res_b = fn(b) & 0xFF
        out_bytes.append(res_b)
        in_ch = chr(b) if 32 <= b < 127 else f"\\x{b:02x}"
        out_ch = chr(res_b) if 32 <= res_b < 127 else f"\\x{res_b:02x}"
        rows.append([idx, in_ch, b, f"{b:08b}", op_label, f"{res_b:08b}", f"0x{res_b:02x}", out_ch])
        rec.emit_table(
            "bitwise",
            f"Byte[{idx}] ({in_ch}): 0x{b:02x} {op_label} -> 0x{res_b:02x} (masked/shifted bit representation).",
            2,
            headers,
            rows[-20:],
            active_cells=[(min(len(rows), 20) - 1, 5), (min(len(rows), 20) - 1, 6)],
            writes=1,
        )
    out_str = "".join(chr(v) if 32 <= v < 127 else f"\\x{v:02x}" for v in out_bytes)
    res = {"input": text, "bytes": out_bytes, "hex": bytes(out_bytes).hex(), "output": out_str}
    if extra_meta:
        res.update(extra_meta)
    return res


def xor_with_0(rec: Recorder, config: dict) -> dict:
    return _bitwise_byte_pass(rec, config["text"], "^ 0 (0x00)", lambda b: b ^ 0)


def and_with_127(rec: Recorder, config: dict) -> dict:
    return _bitwise_byte_pass(rec, config["text"], "& 127 (0x7F)", lambda b: b & 127)


def xor_with_127(rec: Recorder, config: dict) -> dict:
    return _bitwise_byte_pass(rec, config["text"], "^ 127 (0x7F)", lambda b: b ^ 127)


def _parse_shift_mask_spec(pattern: str, params: dict) -> tuple[str, int, int]:
    direction = str(params.get("direction", "")).lower().strip()
    shift = params.get("shift")
    mask = params.get("mask")
    if direction in ("left", "right", "rotl", "rotr") and isinstance(shift, int):
        if shift < 0:
            raise ValueError("Bit shift count must be non-negative.")
        m = int(mask) & 0xFF if isinstance(mask, int) else 0xFF
        eff_shift = shift % 8 if direction in ("rotl", "rotr") else min(shift, 8)
        return direction, eff_shift, m
    p = pattern.strip().lower()
    dir_mode = "left"
    shift_amt = 1
    mask_val = 0xFF
    if p:
        if ">>" in p or "rshift" in p or "right" in p:
            dir_mode = "right"
        elif "rotl" in p:
            dir_mode = "rotl"
        elif "rotr" in p:
            dir_mode = "rotr"
        digits = []
        cur = ""
        for ch in p:
            if ch.isdigit() or (cur == "0" and ch == "x") or (cur.startswith("0x") and ch in "0123456789abcdef"):
                cur += ch
            else:
                if cur:
                    digits.append(cur)
                    cur = ""
        if cur:
            digits.append(cur)
        parsed_nums = []
        for token in digits:
            with contextlib.suppress(ValueError):
                parsed_nums.append(int(token, 16 if token.startswith("0x") else 10))
        if parsed_nums:
            shift_amt = parsed_nums[0] % 8 if dir_mode in ("rotl", "rotr") else min(max(0, parsed_nums[0]), 8)
            if len(parsed_nums) >= 2:
                mask_val = parsed_nums[1] & 0xFF
        else:
            shift_amt = (sum(p.encode("utf-8")) % 7) + 1
    return dir_mode, shift_amt, mask_val


def bitwise_shift_mask(rec: Recorder, config: dict) -> dict:
    mode, shift, mask = _parse_shift_mask_spec(config.get("pattern", ""), config.get("params", {}))

    def transform(b: int) -> int:
        if mode == "right":
            v = b >> shift
        elif mode == "rotl":
            s = shift % 8
            v = ((b << s) | (b >> (8 - s))) & 0xFF
        elif mode == "rotr":
            s = shift % 8
            v = ((b >> s) | (b << (8 - s))) & 0xFF
        else:
            v = (b << shift) & 0xFF
        return v & mask

    sym = {
        "left": f"<< {shift} & 0x{mask:02X}",
        "right": f">> {shift} & 0x{mask:02X}",
        "rotl": f"ROTL({shift}) & 0x{mask:02X}",
        "rotr": f"ROTR({shift}) & 0x{mask:02X}",
    }[mode]
    return _bitwise_byte_pass(
        rec,
        config["text"],
        sym,
        transform,
        extra_meta={"mode": mode, "shift": shift, "mask": mask},
    )


def _shift_alpha(ch: str, k: int) -> str:
    if "A" <= ch <= "Z":
        return chr((ord(ch) - 65 + k) % 26 + 65)
    if "a" <= ch <= "z":
        return chr((ord(ch) - 97 + k) % 26 + 97)
    return ch


def caesar_cipher(rec: Recorder, config: dict) -> dict:
    text = config["text"]
    pattern = config["pattern"].strip()
    shift = 3
    if pattern:
        try:
            shift = int(pattern)
        except ValueError:
            shift = (sum(ord(c) for c in pattern) % 25) + 1
    shift_mod = shift % 26
    headers = ["Pos", "Plain", "P-Idx", "Shift", "C-Idx", "Cipher", "Decrypted"]
    rows: list[list] = []
    enc_chars: list[str] = []
    dec_chars: list[str] = []
    if not text:
        rows.append(["—", "—", "—", shift_mod, "—", "—", "—"])
        rec.emit_table("caesar", "Empty input; nothing to shift.", 1, headers, rows, active_cells=[(0, 3)])
        return {"plaintext": text, "shift": shift_mod, "ciphertext": "", "decrypted": ""}
    for i, ch in enumerate(text):
        rec.step()
        c_ch = _shift_alpha(ch, shift_mod)
        d_ch = _shift_alpha(c_ch, -shift_mod)
        enc_chars.append(c_ch)
        dec_chars.append(d_ch)
        p_idx = (ord(ch.upper()) - 65) if ("A" <= ch <= "Z" or "a" <= ch <= "z") else "—"
        c_idx = (ord(c_ch.upper()) - 65) if ("A" <= c_ch <= "Z" or "a" <= c_ch <= "z") else "—"
        rows.append([i, ch, p_idx, f"+{shift_mod}", c_idx, c_ch, d_ch])
        rec.emit_table("caesar", f"Shift '{ch}' by +{shift_mod} mod 26 -> '{c_ch}'.", 2, headers, rows[-24:], active_cells=[(min(len(rows), 24) - 1, 5)], writes=1)
    return {"plaintext": text, "shift": shift_mod, "ciphertext": "".join(enc_chars), "decrypted": "".join(dec_chars)}


def _build_sub_alphabet(pattern: str) -> str:
    seen: set[str] = set()
    letters: list[str] = []
    for ch in pattern.upper():
        if "A" <= ch <= "Z" and ch not in seen:
            seen.add(ch)
            letters.append(ch)
    if not letters:
        return "QWERTYUIOPASDFGHJKLZXCVBNM"
    for code in range(65, 91):
        ch = chr(code)
        if ch not in seen:
            seen.add(ch)
            letters.append(ch)
    return "".join(letters)


def substitution_cipher(rec: Recorder, config: dict) -> dict:
    text = config["text"]
    key_alpha = _build_sub_alphabet(config["pattern"])
    enc_map = {chr(65 + i): key_alpha[i] for i in range(26)}
    dec_map = {key_alpha[i]: chr(65 + i) for i in range(26)}
    headers = ["Pos", "Plain", "Mapped To", "Decrypted"]
    rows: list[list] = []
    enc_chars: list[str] = []
    dec_chars: list[str] = []
    if not text:
        rows.append(["—", "—", key_alpha, "—"])
        rec.emit_table("sub", "Substitution key ready; empty input.", 1, headers, rows, active_cells=[(0, 2)])
        return {"plaintext": text, "key_alphabet": key_alpha, "ciphertext": "", "decrypted": ""}
    for i, ch in enumerate(text):
        rec.step()
        if "A" <= ch <= "Z" or "a" <= ch <= "z":
            up = ch.upper()
            mapped = enc_map[up]
            c_ch = mapped if ch.isupper() else mapped.lower()
            orig = dec_map[mapped]
            d_ch = orig if ch.isupper() else orig.lower()
        else:
            c_ch = d_ch = ch
        enc_chars.append(c_ch)
        dec_chars.append(d_ch)
        rows.append([i, ch, c_ch, d_ch])
        rec.emit_table("sub", f"Substitute ASCII letter '{ch}' -> '{c_ch}' using permutation table.", 2, headers, rows[-24:], active_cells=[(min(len(rows), 24) - 1, 2)], writes=1)
    return {"plaintext": text, "key_alphabet": key_alpha, "ciphertext": "".join(enc_chars), "decrypted": "".join(dec_chars)}


def _parse_int_tokens(text: str) -> list[int]:
    tokens = [tok.strip() for tok in text.replace(",", " ").split() if tok.strip()]
    out: list[int] = []
    for tok in tokens:
        try:
            out.append(int(tok))
        except ValueError:
            return []
    return out


def hill_cipher(rec: Recorder, config: dict) -> dict:
    text = config["text"]
    pattern = config["pattern"].strip()
    nums = _parse_int_tokens(pattern)
    if len(nums) == 4:
        k = [[nums[0] % 26, nums[1] % 26], [nums[2] % 26, nums[3] % 26]]
        det = (k[0][0] * k[1][1] - k[0][1] * k[1][0]) % 26
        if math.gcd(det, 26) != 1:
            raise ValueError("Hill 2x2 key matrix must be invertible modulo 26 (gcd(det, 26) == 1).")
    elif pattern:
        raise ValueError("Hill 2x2 cipher pattern must supply 4 integer key entries (or be empty for default key).")
    else:
        k = [[3, 3], [2, 5]]
        det = (k[0][0] * k[1][1] - k[0][1] * k[1][0]) % 26
    det_inv = pow(det, -1, 26)
    k_inv = [
        [(k[1][1] * det_inv) % 26, (-k[0][1] * det_inv) % 26],
        [(-k[1][0] * det_inv) % 26, (k[0][0] * det_inv) % 26],
    ]
    clean = [ch.upper() for ch in text if "A" <= ch <= "Z" or "a" <= ch <= "z"]
    if len(clean) % 2 == 1:
        clean.append("X")
    headers = ["Block", "Plain Vec", "Key * Vec (mod 26)", "Cipher", "Inv * C (mod 26)", "Decrypted"]
    rows: list[list] = []
    enc: list[str] = []
    dec: list[str] = []
    if not clean:
        rows.append(["—", "—", str(k), "—", str(k_inv), "—"])
        rec.emit_table("hill", "No A-Z letters to encrypt with 2x2 Hill key.", 1, headers, rows, active_cells=[(0, 2)])
        return {"plaintext": "", "key": k, "inverse_key": k_inv, "ciphertext": "", "decrypted": ""}
    for i in range(0, len(clean), 2):
        rec.step()
        v = [ord(clean[i]) - 65, ord(clean[i + 1]) - 65]
        c = [
            (k[0][0] * v[0] + k[0][1] * v[1]) % 26,
            (k[1][0] * v[0] + k[1][1] * v[1]) % 26,
        ]
        d = [
            (k_inv[0][0] * c[0] + k_inv[0][1] * c[1]) % 26,
            (k_inv[1][0] * c[0] + k_inv[1][1] * c[1]) % 26,
        ]
        c_str = chr(c[0] + 65) + chr(c[1] + 65)
        d_str = chr(d[0] + 65) + chr(d[1] + 65)
        enc.append(c_str)
        dec.append(d_str)
        rows.append([clean[i] + clean[i + 1], str(v), str(c), c_str, str(d), d_str])
        rec.emit_table("hill", f"Block {clean[i]}{clean[i + 1]} * K mod 26 -> {c_str}.", 3, headers, rows[-24:], active_cells=[(min(len(rows), 24) - 1, 3)], writes=1)
    return {
        "plaintext": "".join(clean),
        "key": k,
        "inverse_key": k_inv,
        "ciphertext": "".join(enc),
        "decrypted": "".join(dec),
    }


def vigenere_cipher(rec: Recorder, config: dict) -> dict:
    text = config["text"]
    raw_key = [ch.upper() for ch in config["pattern"] if "A" <= ch <= "Z" or "a" <= ch <= "z"]
    key = "".join(raw_key) if raw_key else "KEY"
    headers = ["Pos", "Plain", "Key Char", "Shift", "Cipher", "Decrypted"]
    rows: list[list] = []
    enc: list[str] = []
    dec: list[str] = []
    if not text:
        rows.append(["—", "—", key, 0, "—", "—"])
        rec.emit_table("vigenere", "Empty input string.", 1, headers, rows, active_cells=[(0, 2)])
        return {"plaintext": text, "key": key, "ciphertext": "", "decrypted": ""}
    k_idx = 0
    for i, ch in enumerate(text):
        rec.step()
        if "A" <= ch <= "Z" or "a" <= ch <= "z":
            kch = key[k_idx % len(key)]
            shift = ord(kch) - 65
            c_ch = _shift_alpha(ch, shift)
            d_ch = _shift_alpha(c_ch, -shift)
            k_idx += 1
        else:
            kch, shift, c_ch, d_ch = "—", 0, ch, ch
        enc.append(c_ch)
        dec.append(d_ch)
        rows.append([i, ch, kch, shift, c_ch, d_ch])
        rec.emit_table("vigenere", f"Encrypt '{ch}' with key '{kch}' (+{shift}) -> '{c_ch}'.", 2, headers, rows[-24:], active_cells=[(min(len(rows), 24) - 1, 4)], writes=1)
    return {"plaintext": text, "key": key, "ciphertext": "".join(enc), "decrypted": "".join(dec)}


def _playfair_grid(key: str) -> tuple[list[list[str]], dict[str, tuple[int, int]]]:
    seen: set[str] = set()
    seq: list[str] = []
    for ch in key.upper() + "ABCDEFGHIKLMNOPQRSTUVWXYZ":
        if "A" <= ch <= "Z":
            c = "I" if ch == "J" else ch
            if c not in seen:
                seen.add(c)
                seq.append(c)
    grid = [seq[r * 5 : (r + 1) * 5] for r in range(5)]
    pos = {grid[r][c]: (r, c) for r in range(5) for c in range(5)}
    return grid, pos


def playfair_cipher(rec: Recorder, config: dict) -> dict:
    text = config["text"]
    key = config["pattern"] or "PLAYFAIREXAMPLE"
    grid, pos = _playfair_grid(key)
    letters = ["I" if ch.upper() == "J" else ch.upper() for ch in text if "A" <= ch <= "Z" or "a" <= ch <= "z"]
    pairs: list[tuple[str, str]] = []
    idx = 0
    while idx < len(letters):
        a = letters[idx]
        if idx + 1 < len(letters) and letters[idx + 1] != a:
            b = letters[idx + 1]
            idx += 2
        else:
            b = "Q" if a == "X" else "X"
            idx += 1
        pairs.append((a, b))

    def step_pair(a: str, b: str, d: int) -> tuple[str, str, str]:
        ra, ca = pos[a]
        rb, cb = pos[b]
        if ra == rb:
            return grid[ra][(ca + d) % 5], grid[rb][(cb + d) % 5], "row"
        if ca == cb:
            return grid[(ra + d) % 5][ca], grid[(rb + d) % 5][cb], "col"
        return grid[ra][cb], grid[rb][ca], "rect"

    headers = ["Pair", "Pos A", "Pos B", "Rule", "Cipher", "Decrypted"]
    rows: list[list] = []
    enc: list[str] = []
    dec: list[str] = []
    if not pairs:
        rows.append(["—", "—", "—", "empty", "—", "—"])
        rec.emit_table("playfair", "No letters to pair in Playfair 5x5 grid.", 1, headers, rows, active_cells=[(0, 3)], extra={"matrix": grid})
        return {"plaintext": "", "key": key, "matrix": grid, "ciphertext": "", "decrypted": ""}
    for a, b in pairs:
        rec.step()
        c1, c2, rule = step_pair(a, b, 1)
        d1, d2, _ = step_pair(c1, c2, -1)
        enc.append(c1 + c2)
        dec.append(d1 + d2)
        rows.append([a + b, str(list(pos[a])), str(list(pos[b])), rule, c1 + c2, d1 + d2])
        rec.emit_table(
            "playfair",
            f"Digram {a}{b} ({rule}) -> {c1}{c2}.",
            3,
            headers,
            rows[-24:],
            active_cells=[(min(len(rows), 24) - 1, 4)],
            extra={"matrix": grid},
            writes=1,
        )
    return {
        "plaintext": "".join(a + b for a, b in pairs),
        "key": key,
        "matrix": grid,
        "ciphertext": "".join(enc),
        "decrypted": "".join(dec),
    }


def affine_cipher(rec: Recorder, config: dict) -> dict:
    text = config["text"]
    nums = _parse_int_tokens(config["pattern"])
    if len(nums) >= 2:
        a, b = nums[0], nums[1] % 26
        if math.gcd(a, 26) != 1:
            raise ValueError("Affine multiplier 'a' must be coprime to 26 (gcd(a, 26) == 1).")
    else:
        a, b = 5, 8
    a_inv = pow(a, -1, 26)
    headers = ["Pos", "Plain", "x", "E(x)=(ax+b)%26", "Cipher", "Decrypted"]
    rows: list[list] = []
    enc: list[str] = []
    dec: list[str] = []
    if not text:
        rows.append(["—", "—", "—", f"({a}*x+{b})%26", "—", "—"])
        rec.emit_table("affine", "Empty input string.", 1, headers, rows, active_cells=[(0, 3)])
        return {"plaintext": text, "a": a, "b": b, "a_inv": a_inv, "ciphertext": "", "decrypted": ""}
    for i, ch in enumerate(text):
        rec.step()
        if "A" <= ch <= "Z" or "a" <= ch <= "z":
            x = ord(ch.upper()) - 65
            y = (a * x + b) % 26
            dx = (a_inv * (y - b)) % 26
            c_ch = chr(y + 65) if ch.isupper() else chr(y + 97)
            d_ch = chr(dx + 65) if ch.isupper() else chr(dx + 97)
        else:
            x, y, c_ch, d_ch = "—", "—", ch, ch
        enc.append(c_ch)
        dec.append(d_ch)
        rows.append([i, ch, x, y, c_ch, d_ch])
        rec.emit_table("affine", f"Affine map '{ch}' -> '{c_ch}'.", 2, headers, rows[-24:], active_cells=[(min(len(rows), 24) - 1, 4)], writes=1)
    return {"plaintext": text, "a": a, "b": b, "a_inv": a_inv, "ciphertext": "".join(enc), "decrypted": "".join(dec)}


def rail_fence_cipher(rec: Recorder, config: dict) -> dict:
    text = config["text"]
    nums = _parse_int_tokens(config["pattern"])
    rails = max(1, min(16, nums[0])) if nums else 3
    n = len(text)
    headers = ["Pos", "Char", "Assigned Rail", "Rail Contents"]
    rows: list[list] = []
    if n == 0 or rails == 1 or rails >= n:
        rows.append([0, text or "—", 0, text or "—"])
        rec.emit_table("rail_fence", f"Rail fence with {rails} rails on length {n}.", 1, headers, rows, active_cells=[(0, 3)])
        return {"plaintext": text, "rails": rails, "ciphertext": text, "decrypted": text}
    tracks = [[] for _ in range(rails)]
    rail_seq: list[int] = []
    r, step_dir = 0, 1
    for i, ch in enumerate(text):
        rec.step()
        tracks[r].append(ch)
        rail_seq.append(r)
        rows.append([i, ch, r, "".join(tracks[r])])
        rec.emit_table("rail_fence", f"Place '{ch}' on rail {r}.", 2, headers, rows, active_cells=[(len(rows) - 1, 2)], writes=1)
        if r == 0:
            step_dir = 1
        elif r == rails - 1:
            step_dir = -1
        r += step_dir
    cipher = "".join("".join(t) for t in tracks)
    # Decrypt using exact rail counts
    counts = [len(t) for t in tracks]
    rec_tracks = []
    pos = 0
    for c in counts:
        rec_tracks.append(deque(cipher[pos : pos + c]))
        pos += c
    decrypted = "".join(rec_tracks[ri].popleft() for ri in rail_seq)
    return {"plaintext": text, "rails": rails, "ciphertext": cipher, "decrypted": decrypted}


def columnar_transposition(rec: Recorder, config: dict) -> dict:
    text = config["text"]
    key = config["pattern"].strip() or "ZEBRAS"
    ncols = len(key)
    order = sorted(range(ncols), key=lambda idx: (key[idx], idx))
    n = len(text)
    headers = ["Key Rank", "Key Char", "Col Index", "Column Data"]
    rows: list[list] = []
    if n == 0:
        rows.append([0, key[0], 0, "—"])
        rec.emit_table("columnar", "Empty text; nothing to transpose.", 1, headers, rows, active_cells=[(0, 0)])
        return {"plaintext": text, "key": key, "order": order, "ciphertext": "", "decrypted": ""}
    cols: list[list[str]] = [[] for _ in range(ncols)]
    for i, ch in enumerate(text):
        rec.step()
        cols[i % ncols].append(ch)
    out_chunks: list[str] = []
    for rank, col_idx in enumerate(order):
        rec.step()
        col_str = "".join(cols[col_idx])
        out_chunks.append(col_str)
        rows.append([rank, key[col_idx], col_idx, col_str])
        rec.emit_table("columnar", f"Read column {col_idx} ('{key[col_idx]}') -> '{col_str}'.", 3, headers, rows, active_cells=[(len(rows) - 1, 3)], writes=1)
    cipher = "".join(out_chunks)
    # Irregular decryption
    base_len, rem = divmod(n, ncols)
    dec_cols = [""] * ncols
    pos = 0
    for col_idx in order:
        col_len = base_len + (1 if col_idx < rem else 0)
        dec_cols[col_idx] = cipher[pos : pos + col_len]
        pos += col_len
    decrypted = "".join(dec_cols[i % ncols][i // ncols] for i in range(n))
    return {"plaintext": text, "key": key, "order": order, "ciphertext": cipher, "decrypted": decrypted}


# --- 5.3 Symmetric Ciphers (DES, 3DES, AES-128, Blowfish, RC4, ChaCha20) ---

_DES_IP = (
    58, 50, 42, 34, 26, 18, 10, 2, 60, 52, 44, 36, 28, 20, 12, 4,
    62, 54, 46, 38, 30, 22, 14, 6, 64, 56, 48, 40, 32, 24, 16, 8,
    57, 49, 41, 33, 25, 17, 9, 1, 59, 51, 43, 35, 27, 19, 11, 3,
    61, 53, 45, 37, 29, 21, 13, 5, 63, 55, 47, 39, 31, 23, 15, 7,
)
_DES_FP = (
    40, 8, 48, 16, 56, 24, 64, 32, 39, 7, 47, 15, 55, 23, 63, 31,
    38, 6, 46, 14, 54, 22, 62, 30, 37, 5, 45, 13, 53, 21, 61, 29,
    36, 4, 44, 12, 52, 20, 60, 28, 35, 3, 43, 11, 51, 19, 59, 27,
    34, 2, 42, 10, 50, 18, 58, 26, 33, 1, 41, 9, 49, 17, 57, 25,
)
_DES_E = (
    32, 1, 2, 3, 4, 5, 4, 5, 6, 7, 8, 9, 8, 9, 10, 11, 12, 13, 12, 13, 14, 15, 16, 17,
    16, 17, 18, 19, 20, 21, 20, 21, 22, 23, 24, 25, 24, 25, 26, 27, 28, 29, 28, 29, 30, 31, 32, 1,
)
_DES_P = (
    16, 7, 20, 21, 29, 12, 28, 17, 1, 15, 23, 26, 5, 18, 31, 10,
    2, 8, 24, 14, 32, 27, 3, 9, 19, 13, 30, 6, 22, 11, 4, 25,
)
_DES_PC1 = (
    57, 49, 41, 33, 25, 17, 9, 1, 58, 50, 42, 34, 26, 18, 10, 2, 59, 51, 43, 35, 27, 19, 11, 3, 60, 52, 44, 36,
    63, 55, 47, 39, 31, 23, 15, 7, 62, 54, 46, 38, 30, 22, 14, 6, 61, 53, 45, 37, 29, 21, 13, 5, 28, 20, 12, 4,
)
_DES_PC2 = (
    14, 17, 11, 24, 1, 5, 3, 28, 15, 6, 21, 10, 23, 19, 12, 4, 26, 8, 16, 7, 27, 20, 13, 2,
    41, 52, 31, 37, 47, 55, 30, 40, 51, 45, 33, 48, 44, 49, 39, 56, 34, 53, 46, 42, 50, 36, 29, 32,
)
_DES_SHIFTS = (1, 1, 2, 2, 2, 2, 2, 2, 1, 2, 2, 2, 2, 2, 2, 1)
_DES_SBOXES = (
    ((14, 4, 13, 1, 2, 15, 11, 8, 3, 10, 6, 12, 5, 9, 0, 7), (0, 15, 7, 4, 14, 2, 13, 1, 10, 6, 12, 11, 9, 5, 3, 8), (4, 1, 14, 8, 13, 6, 2, 11, 15, 12, 9, 7, 3, 10, 5, 0), (15, 12, 8, 2, 4, 9, 1, 7, 5, 11, 3, 14, 10, 0, 6, 13)),
    ((15, 1, 8, 14, 6, 11, 3, 4, 9, 7, 2, 13, 12, 0, 5, 10), (3, 13, 4, 7, 15, 2, 8, 14, 12, 0, 1, 10, 6, 9, 11, 5), (0, 14, 7, 11, 10, 4, 13, 1, 5, 8, 12, 6, 9, 3, 2, 15), (13, 8, 10, 1, 3, 15, 4, 2, 11, 6, 7, 12, 0, 5, 14, 9)),
    ((10, 0, 9, 14, 6, 3, 15, 5, 1, 13, 12, 7, 11, 4, 2, 8), (13, 7, 0, 9, 3, 4, 6, 10, 2, 8, 5, 14, 12, 11, 15, 1), (13, 6, 4, 9, 8, 15, 3, 0, 11, 1, 2, 12, 5, 10, 14, 7), (1, 10, 13, 0, 6, 9, 8, 7, 4, 15, 14, 3, 11, 5, 2, 12)),
    ((7, 13, 14, 3, 0, 6, 9, 10, 1, 2, 8, 5, 11, 12, 4, 15), (13, 8, 11, 5, 6, 15, 0, 3, 4, 7, 2, 12, 1, 10, 14, 9), (10, 6, 9, 0, 12, 11, 7, 13, 15, 1, 3, 14, 5, 2, 8, 4), (3, 15, 0, 6, 10, 1, 13, 8, 9, 4, 5, 11, 12, 7, 2, 14)),
    ((2, 12, 4, 1, 7, 10, 11, 6, 8, 5, 3, 15, 13, 0, 14, 9), (14, 11, 2, 12, 4, 7, 13, 1, 5, 0, 15, 10, 3, 9, 8, 6), (4, 2, 1, 11, 10, 13, 7, 8, 15, 9, 12, 5, 6, 3, 0, 14), (11, 8, 12, 7, 1, 14, 2, 13, 6, 15, 0, 9, 10, 4, 5, 3)),
    ((12, 1, 10, 15, 9, 2, 6, 8, 0, 13, 3, 4, 14, 7, 5, 11), (10, 15, 4, 2, 7, 12, 9, 5, 6, 1, 13, 14, 0, 11, 3, 8), (9, 14, 15, 5, 2, 8, 12, 3, 7, 0, 4, 10, 1, 13, 11, 6), (4, 3, 2, 12, 9, 5, 15, 10, 11, 14, 1, 7, 6, 0, 8, 13)),
    ((4, 11, 2, 14, 15, 0, 8, 13, 3, 12, 9, 7, 5, 10, 6, 1), (13, 0, 11, 7, 4, 9, 1, 10, 14, 3, 5, 12, 2, 15, 8, 6), (1, 4, 11, 13, 12, 3, 7, 14, 10, 15, 6, 8, 0, 5, 9, 2), (6, 11, 13, 8, 1, 4, 10, 7, 9, 5, 0, 15, 14, 2, 3, 12)),
    ((13, 2, 8, 4, 6, 15, 11, 1, 10, 9, 3, 14, 5, 0, 12, 7), (1, 15, 13, 8, 10, 3, 7, 4, 12, 5, 6, 11, 0, 14, 9, 2), (7, 11, 4, 1, 9, 12, 14, 2, 0, 6, 10, 13, 15, 3, 5, 8), (2, 1, 14, 7, 4, 10, 8, 13, 15, 12, 9, 0, 3, 5, 6, 11)),
)


def _permute(val: int, width: int, table: tuple[int, ...]) -> int:
    out = 0
    for pos in table:
        out = (out << 1) | ((val >> (width - pos)) & 1)
    return out


def _des_subkeys(key64: int) -> list[int]:
    k56 = _permute(key64, 64, _DES_PC1)
    c = (k56 >> 28) & 0xFFFFFFF
    d = k56 & 0xFFFFFFF
    keys: list[int] = []
    for sh in _DES_SHIFTS:
        c = ((c << sh) | (c >> (28 - sh))) & 0xFFFFFFF
        d = ((d << sh) | (d >> (28 - sh))) & 0xFFFFFFF
        keys.append(_permute((c << 28) | d, 56, _DES_PC2))
    return keys


def _des_f(r32: int, subkey48: int) -> int:
    expanded = _permute(r32, 32, _DES_E) ^ subkey48
    out32 = 0
    for box_idx in range(8):
        chunk = (expanded >> (42 - 6 * box_idx)) & 0x3F
        row = ((chunk >> 4) & 2) | (chunk & 1)
        col = (chunk >> 1) & 0xF
        out32 = (out32 << 4) | _DES_SBOXES[box_idx][row][col]
    return _permute(out32, 32, _DES_P)


def _des_block(block64: int, key64: int, *, decrypt: bool = False, trace_rounds: list[tuple] | None = None) -> int:
    subkeys = _des_subkeys(key64)
    if decrypt:
        subkeys = list(reversed(subkeys))
    ip = _permute(block64, 64, _DES_IP)
    left = (ip >> 32) & 0xFFFFFFFF
    right = ip & 0xFFFFFFFF
    for rnd, sk in enumerate(subkeys, 1):
        f_val = _des_f(right, sk)
        nxt_left, nxt_right = right, left ^ f_val
        if trace_rounds is not None:
            trace_rounds.append((rnd, f"{left:08x}", f"{right:08x}", f"{sk:012x}", f"{f_val:08x}", f"{nxt_left:08x}", f"{nxt_right:08x}"))
        left, right = nxt_left, nxt_right
    pre_fp = (right << 32) | left
    return _permute(pre_fp, 64, _DES_FP)


def _parse_block_hex_or_text(raw: str, size: int, default_hex: str) -> bytes:
    no_space = raw.replace(" ", "").lower()
    if no_space.startswith("0x") and len(no_space) == 2 + size * 2:
        no_space = no_space[2:]
    if no_space and len(no_space) == size * 2 and all(c in "0123456789abcdef" for c in no_space):
        return bytes.fromhex(no_space)
    if not raw:
        return bytes.fromhex(default_hex)
    data = raw.encode("utf-8")[:size]
    return data.ljust(size, b"\x00")


def _resolve_crypto_inputs(config: dict, pt_keys: tuple[str, ...], key_keys: tuple[str, ...]) -> tuple[str, str]:
    params = config.get("params") or {}
    raw_params = config.get("raw_params") or {}
    has_text = bool(config.get("has_text"))
    has_pattern = bool(config.get("has_pattern"))
    pt_raw = ""
    for k in pt_keys:
        if k in raw_params and raw_params[k] not in (None, ""):
            pt_raw = str(raw_params[k])
            break
    else:
        if has_text:
            pt_raw = str(config.get("text") or "")
        else:
            for k in pt_keys:
                if params.get(k) not in (None, ""):
                    pt_raw = str(params[k])
                    break
            else:
                pt_raw = str(config.get("text") or "")
    key_raw = ""
    for k in key_keys:
        if k in raw_params and raw_params[k] not in (None, ""):
            key_raw = str(raw_params[k])
            break
    else:
        if has_pattern:
            key_raw = str(config.get("pattern") or "")
        else:
            for k in key_keys:
                if params.get(k) not in (None, ""):
                    key_raw = str(params[k])
                    break
            else:
                key_raw = str(config.get("pattern") or "")
    return pt_raw, key_raw


def des_cipher(rec: Recorder, config: dict) -> dict:
    pt_raw, key_raw = _resolve_crypto_inputs(config, ("plaintext_hex", "plaintext"), ("key_hex", "key"))
    pt_bytes = _parse_block_hex_or_text(pt_raw, 8, "0123456789abcdef")
    key_bytes = _parse_block_hex_or_text(key_raw, 8, "133457799bbcdff1")
    pt_int = int.from_bytes(pt_bytes, "big")
    key_int = int.from_bytes(key_bytes, "big")
    rounds: list[tuple] = []
    ct_int = _des_block(pt_int, key_int, decrypt=False, trace_rounds=rounds)
    dec_int = _des_block(ct_int, key_int, decrypt=True)
    headers = ["Round", "L(i-1)", "R(i-1)", "Subkey (48b)", "f(R, K)", "L(i)", "R(i)"]
    rows: list[list] = []
    for entry in rounds:
        rec.step()
        rows.append(list(entry))
        rec.emit_table("des_round", f"DES Round {entry[0]}: R={entry[6]}.", 3, headers, rows, active_cells=[(len(rows) - 1, 6)], writes=1)
    return {
        "plaintext_hex": pt_bytes.hex(),
        "key_hex": key_bytes.hex(),
        "ciphertext_hex": ct_int.to_bytes(8, "big").hex(),
        "decrypted_hex": dec_int.to_bytes(8, "big").hex(),
    }


def triple_des(rec: Recorder, config: dict) -> dict:
    pt_raw, key_raw = _resolve_crypto_inputs(config, ("plaintext_hex", "plaintext"), ("key_hex", "key"))
    pt_bytes = _parse_block_hex_or_text(pt_raw, 8, "0123456789abcdef")
    cleaned_k = key_raw.replace(" ", "").lower()
    if cleaned_k and all(c in "0123456789abcdef" for c in cleaned_k) and len(cleaned_k) in (16, 32, 48):
        kb = bytes.fromhex(cleaned_k)
    elif key_raw:
        kb = key_raw.encode("utf-8")[:24].ljust(24, b"\x00")
    else:
        kb = bytes.fromhex("133457799bbcdff10123456789abcdef133457799bbcdff1")
    if len(kb) == 8:
        k1 = k2 = k3 = int.from_bytes(kb, "big")
    elif len(kb) == 16:
        k1 = k3 = int.from_bytes(kb[:8], "big")
        k2 = int.from_bytes(kb[8:16], "big")
    else:
        k1 = int.from_bytes(kb[:8], "big")
        k2 = int.from_bytes(kb[8:16], "big")
        k3 = int.from_bytes(kb[16:24], "big")

    pt_int = int.from_bytes(pt_bytes, "big")
    s1 = _des_block(pt_int, k1, decrypt=False)
    s2 = _des_block(s1, k2, decrypt=True)
    s3 = _des_block(s2, k3, decrypt=False)
    # Decrypt DED: D(K1, E(K2, D(K3, C)))
    d1 = _des_block(s3, k3, decrypt=True)
    d2 = _des_block(d1, k2, decrypt=False)
    d3 = _des_block(d2, k1, decrypt=True)
    headers = ["Stage", "Mode", "Key (hex)", "Input (hex)", "Output (hex)"]
    stages = [
        ("1 (E)", "Encrypt K1", f"{k1:016x}", f"{pt_int:016x}", f"{s1:016x}"),
        ("2 (D)", "Decrypt K2", f"{k2:016x}", f"{s1:016x}", f"{s2:016x}"),
        ("3 (E)", "Encrypt K3", f"{k3:016x}", f"{s2:016x}", f"{s3:016x}"),
        ("Verify", "D-E-D Roundtrip", "K3->K2->K1", f"{s3:016x}", f"{d3:016x}"),
    ]
    rows: list[list] = []
    for st in stages:
        rec.step()
        rows.append(list(st))
        rec.emit_table("3des", f"3DES Stage {st[0]}: {st[4]}.", 2, headers, rows, active_cells=[(len(rows) - 1, 4)], writes=1)
    return {
        "plaintext_hex": pt_bytes.hex(),
        "key_hex": kb.hex(),
        "ciphertext_hex": f"{s3:016x}",
        "decrypted_hex": f"{d3:016x}",
    }


def _gf_mul(a: int, b: int) -> int:
    res = 0
    for _ in range(8):
        if b & 1:
            res ^= a
        hi = a & 0x80
        a = (a << 1) & 0xFF
        if hi:
            a ^= 0x1B
        b >>= 1
    return res


def _gf_inv(a: int) -> int:
    if a == 0:
        return 0
    res, base, exp = 1, a, 254
    while exp:
        if exp & 1:
            res = _gf_mul(res, base)
        base = _gf_mul(base, base)
        exp >>= 1
    return res


def _build_aes_sboxes() -> tuple[tuple[int, ...], tuple[int, ...]]:
    sbox = [0] * 256
    inv = [0] * 256
    for x in range(256):
        b = _gf_inv(x)
        s = b ^ ((b << 1) | (b >> 7)) ^ ((b << 2) | (b >> 6)) ^ ((b << 3) | (b >> 5)) ^ ((b << 4) | (b >> 4)) ^ 0x63
        s &= 0xFF
        sbox[x] = s
        inv[s] = x
    return tuple(sbox), tuple(inv)


_AES_SBOX, _AES_INV_SBOX = _build_aes_sboxes()
_AES_RCON = (0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x40, 0x80, 0x1B, 0x36)


def _aes_expand_key(key: bytes) -> list[list[int]]:
    w = [list(key[4 * i : 4 * (i + 1)]) for i in range(4)]
    for i in range(4, 44):
        temp = w[i - 1].copy()
        if i % 4 == 0:
            temp = [_AES_SBOX[temp[1]], _AES_SBOX[temp[2]], _AES_SBOX[temp[3]], _AES_SBOX[temp[0]]]
            temp[0] ^= _AES_RCON[i // 4 - 1]
        w.append([w[i - 4][j] ^ temp[j] for j in range(4)])
    return [[b for word in w[4 * r : 4 * (r + 1)] for b in word] for r in range(11)]


def _aes_state_hex(state: list[list[int]]) -> str:
    return "".join(f"{state[r][c]:02x}" for c in range(4) for r in range(4))


def _aes_encrypt_block(block: bytes, round_keys: list[list[int]], trace: list[tuple] | None = None) -> bytes:
    state = [[block[r + 4 * c] for c in range(4)] for r in range(4)]

    def add_rk(rk: list[int]):
        for c in range(4):
            for r in range(4):
                state[r][c] ^= rk[r + 4 * c]

    add_rk(round_keys[0])
    if trace is not None:
        trace.append((0, "AddRoundKey", _aes_state_hex(state), bytes(round_keys[0]).hex()))
    for rnd in range(1, 11):
        for r in range(4):
            for c in range(4):
                state[r][c] = _AES_SBOX[state[r][c]]
        s_sub = _aes_state_hex(state)
        for r in range(1, 4):
            state[r] = state[r][r:] + state[r][:r]
        s_shift = _aes_state_hex(state)
        if rnd < 10:
            for c in range(4):
                a0, a1, a2, a3 = state[0][c], state[1][c], state[2][c], state[3][c]
                state[0][c] = _gf_mul(2, a0) ^ _gf_mul(3, a1) ^ a2 ^ a3
                state[1][c] = a0 ^ _gf_mul(2, a1) ^ _gf_mul(3, a2) ^ a3
                state[2][c] = a0 ^ a1 ^ _gf_mul(2, a2) ^ _gf_mul(3, a3)
                state[3][c] = _gf_mul(3, a0) ^ a1 ^ a2 ^ _gf_mul(2, a3)
            s_mix = _aes_state_hex(state)
        else:
            s_mix = "skipped"
        add_rk(round_keys[rnd])
        if trace is not None:
            trace.append((rnd, f"Sub:{s_sub[:8]}.. Shift:{s_shift[:8]}.. Mix:{s_mix[:8]}..", _aes_state_hex(state), bytes(round_keys[rnd]).hex()))
    return bytes(state[r][c] for c in range(4) for r in range(4))


def _aes_decrypt_block(block: bytes, round_keys: list[list[int]]) -> bytes:
    state = [[block[r + 4 * c] for c in range(4)] for r in range(4)]

    def add_rk(rk: list[int]):
        for c in range(4):
            for r in range(4):
                state[r][c] ^= rk[r + 4 * c]

    add_rk(round_keys[10])
    for rnd in range(9, -1, -1):
        for r in range(1, 4):
            state[r] = state[r][-r:] + state[r][:-r]
        for r in range(4):
            for c in range(4):
                state[r][c] = _AES_INV_SBOX[state[r][c]]
        add_rk(round_keys[rnd])
        if rnd > 0:
            for c in range(4):
                a0, a1, a2, a3 = state[0][c], state[1][c], state[2][c], state[3][c]
                state[0][c] = _gf_mul(14, a0) ^ _gf_mul(11, a1) ^ _gf_mul(13, a2) ^ _gf_mul(9, a3)
                state[1][c] = _gf_mul(9, a0) ^ _gf_mul(14, a1) ^ _gf_mul(11, a2) ^ _gf_mul(13, a3)
                state[2][c] = _gf_mul(13, a0) ^ _gf_mul(9, a1) ^ _gf_mul(14, a2) ^ _gf_mul(11, a3)
                state[3][c] = _gf_mul(11, a0) ^ _gf_mul(13, a1) ^ _gf_mul(9, a2) ^ _gf_mul(14, a3)
    return bytes(state[r][c] for c in range(4) for r in range(4))


def aes_rijndael(rec: Recorder, config: dict) -> dict:
    pt_raw, key_raw = _resolve_crypto_inputs(config, ("plaintext_hex", "plaintext"), ("key_hex", "key"))
    pt_bytes = _parse_block_hex_or_text(pt_raw, 16, "3243f6a8885a308d313198a2e0370734")
    key_bytes = _parse_block_hex_or_text(key_raw, 16, "2b7e151628aed2a6abf7158809cf4f3c")
    round_keys = _aes_expand_key(key_bytes)
    trace: list[tuple] = []
    ct_bytes = _aes_encrypt_block(pt_bytes, round_keys, trace=trace)
    dec_bytes = _aes_decrypt_block(ct_bytes, round_keys)
    headers = ["Round", "Sub-steps Summary", "State (hex)", "Round Key (hex)"]
    rows: list[list] = []
    for entry in trace:
        rec.step()
        rows.append(list(entry))
        rec.emit_table("aes_round", f"AES-128 Round {entry[0]} state={entry[2]}.", 4, headers, rows, active_cells=[(len(rows) - 1, 2)], writes=1)
    return {
        "plaintext_hex": pt_bytes.hex(),
        "key_hex": key_bytes.hex(),
        "ciphertext_hex": ct_bytes.hex(),
        "decrypted_hex": dec_bytes.hex(),
    }


_BLOWFISH_CACHE: tuple[tuple[int, ...], tuple[tuple[int, ...], ...]] | None = None


def _blowfish_pi_init() -> tuple[tuple[int, ...], tuple[tuple[int, ...], ...]]:
    global _BLOWFISH_CACHE
    if _BLOWFISH_CACHE is not None:
        return _BLOWFISH_CACHE
    hex_words = 1042
    bits = hex_words * 32 + 64
    c3_over_24 = 640320**3 // 24

    def bs(a: int, b: int) -> tuple[int, int, int]:
        if b - a == 1:
            if a == 0:
                p_ab = q_ab = 1
            else:
                p_ab = (6 * a - 5) * (2 * a - 1) * (6 * a - 1)
                q_ab = a * a * a * c3_over_24
            t_ab = p_ab * (13591409 + 545140134 * a)
            if a & 1:
                t_ab = -t_ab
            return p_ab, q_ab, t_ab
        m = (a + b) // 2
        pam, qam, tam = bs(a, m)
        pmb, qmb, tmb = bs(m, b)
        return pam * pmb, qam * qmb, qmb * tam + pam * tmb

    digits = int(hex_words * 32 * math.log10(2)) + 20
    terms = int(digits / 14.181647462725477) + 2
    _, q, t = bs(0, terms)
    one = 1 << bits
    sqrt_c = math.isqrt(10005 * one * one)
    frac = ((q * 426880 * sqrt_c) // t) - (3 << bits)
    words = [(frac >> (bits - 32 * (i + 1))) & 0xFFFFFFFF for i in range(hex_words)]
    p_init = tuple(words[:18])
    s_init = tuple(tuple(words[18 + 256 * k : 18 + 256 * (k + 1)]) for k in range(4))
    _BLOWFISH_CACHE = (p_init, s_init)
    return _BLOWFISH_CACHE


def _bf_f(x: int, s: list[list[int]]) -> int:
    a = (x >> 24) & 0xFF
    b = (x >> 16) & 0xFF
    c = (x >> 8) & 0xFF
    d = x & 0xFF
    return (((s[0][a] + s[1][b]) & 0xFFFFFFFF) ^ s[2][c]) + s[3][d] & 0xFFFFFFFF


def _bf_encrypt(xl: int, xr: int, p: list[int], s: list[list[int]], trace: list[tuple] | None = None) -> tuple[int, int]:
    for i in range(16):
        xl ^= p[i]
        xr ^= _bf_f(xl, s)
        if trace is not None:
            trace.append((i + 1, f"{xl:08x}", f"{xr:08x}", f"{p[i]:08x}"))
        xl, xr = xr, xl
    xl, xr = xr, xl
    xr ^= p[16]
    xl ^= p[17]
    return xl & 0xFFFFFFFF, xr & 0xFFFFFFFF


def _bf_decrypt(xl: int, xr: int, p: list[int], s: list[list[int]]) -> tuple[int, int]:
    for i in range(17, 1, -1):
        xl ^= p[i]
        xr ^= _bf_f(xl, s)
        xl, xr = xr, xl
    xl, xr = xr, xl
    xr ^= p[1]
    xl ^= p[0]
    return xl & 0xFFFFFFFF, xr & 0xFFFFFFFF


def blowfish_cipher(rec: Recorder, config: dict) -> dict:
    raw_params = config.get("raw_params") or {}
    pt_raw, key_raw = _resolve_crypto_inputs(config, ("plaintext_hex", "plaintext"), ("key_hex", "key"))
    pt_bytes = _parse_block_hex_or_text(pt_raw, 8, "0000000000000000")
    explicit_text_key = "key" in raw_params and "key_hex" not in raw_params
    cleaned_k = key_raw.replace(" ", "").lower()
    if cleaned_k.startswith("0x") and not explicit_text_key:
        cleaned_k = cleaned_k[2:]
    if ("key_hex" in raw_params or "key" in raw_params) and not key_raw:
        raise ValueError("Blowfish key cannot be empty.")
    if not explicit_text_key and cleaned_k and len(cleaned_k) % 2 == 0 and 8 <= len(cleaned_k) <= 112 and all(c in "0123456789abcdef" for c in cleaned_k):
        key_bytes = bytes.fromhex(cleaned_k)
    elif key_raw:
        key_bytes = key_raw.encode("utf-8")[:56]
    else:
        key_bytes = bytes.fromhex("0000000000000000")
    if len(key_bytes) < 4:
        raise ValueError("Blowfish key must be between 4 and 56 bytes (32..448 bits).")
    p_init, s_init = _blowfish_pi_init()
    p = list(p_init)
    s = [list(box) for box in s_init]
    klen = len(key_bytes)
    k_idx = 0
    for i in range(18):
        word = 0
        for _ in range(4):
            word = ((word << 8) | key_bytes[k_idx]) & 0xFFFFFFFF
            k_idx = (k_idx + 1) % klen
        p[i] ^= word
    xl, xr = 0, 0
    for i in range(0, 18, 2):
        xl, xr = _bf_encrypt(xl, xr, p, s)
        p[i], p[i + 1] = xl, xr
    for box in s:
        for i in range(0, 256, 2):
            xl, xr = _bf_encrypt(xl, xr, p, s)
            box[i], box[i + 1] = xl, xr

    in_l = int.from_bytes(pt_bytes[:4], "big")
    in_r = int.from_bytes(pt_bytes[4:], "big")
    trace: list[tuple] = []
    out_l, out_r = _bf_encrypt(in_l, in_r, p, s, trace=trace)
    dec_l, dec_r = _bf_decrypt(out_l, out_r, p, s)
    headers = ["Round", "L_i (hex)", "R_i (hex)", "P_i (hex)"]
    rows: list[list] = []
    for entry in trace:
        rec.step()
        rows.append(list(entry))
        rec.emit_table("blowfish", f"Blowfish Round {entry[0]}: L={entry[1]}, R={entry[2]}.", 3, headers, rows, active_cells=[(len(rows) - 1, 1), (len(rows) - 1, 2)], writes=1)
    ct_bytes = out_l.to_bytes(4, "big") + out_r.to_bytes(4, "big")
    dec_bytes = dec_l.to_bytes(4, "big") + dec_r.to_bytes(4, "big")
    return {
        "plaintext_hex": pt_bytes.hex(),
        "key_hex": key_bytes.hex(),
        "ciphertext_hex": ct_bytes.hex(),
        "decrypted_hex": dec_bytes.hex(),
    }


def rc4_stream(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    raw_params = config.get("raw_params") or {}
    if "plaintext_hex" in raw_params:
        pt = bytes.fromhex(str(raw_params["plaintext_hex"]).replace(" ", ""))
    elif "plaintext" in raw_params:
        pt = str(raw_params["plaintext"]).encode("utf-8")
    elif config.get("has_text"):
        pt = str(config.get("text") or "").encode("utf-8")
    elif "plaintext_hex" in params:
        pt = bytes.fromhex(str(params["plaintext_hex"]).replace(" ", ""))
    else:
        pt = str(params.get("plaintext") or config.get("text") or "").encode("utf-8")

    if "key_hex" in raw_params:
        key = bytes.fromhex(str(raw_params["key_hex"]).replace(" ", ""))
    elif "key" in raw_params:
        key = str(raw_params["key"]).encode("utf-8")
    elif config.get("has_pattern"):
        key = str(config.get("pattern") or "").encode("utf-8")
    elif "key_hex" in params:
        key = bytes.fromhex(str(params["key_hex"]).replace(" ", ""))
    else:
        key_str = str(params.get("key") or config.get("pattern") or "")
        key = key_str.encode("utf-8") if key_str else b"Key"
    if len(key) == 0:
        raise ValueError("RC4 key cannot be empty.")

    s = list(range(256))
    j = 0
    for i in range(256):
        rec.step()
        j = (j + s[i] + key[i % len(key)]) % 256
        s[i], s[j] = s[j], s[i]
    headers = ["Step", "i", "j", "Keystream Byte", "Plain Byte", "Cipher Hex"]
    rows: list[list] = [["KSA", 255, j, "S[0..255] permuted", "—", "—"]]
    rec.emit_table("rc4_ksa", "RC4 KSA complete over 256-byte state array.", 2, headers, rows, active_cells=[(0, 3)])

    i = j = 0
    keystream: list[int] = []
    cipher: list[int] = []
    for idx, pb in enumerate(pt):
        rec.step()
        i = (i + 1) % 256
        j = (j + s[i]) % 256
        s[i], s[j] = s[j], s[i]
        kb = s[(s[i] + s[j]) % 256]
        cb = pb ^ kb
        keystream.append(kb)
        cipher.append(cb)
        rows.append([f"PRGA[{idx}]", i, j, f"0x{kb:02X}", f"0x{pb:02X}", f"{cb:02X}"])
        rec.emit_table("rc4_prga", f"PRGA byte {idx}: k=0x{kb:02X}, c=0x{cb:02X}.", 4, headers, rows, active_cells=[(len(rows) - 1, 5)], writes=1)
    ct_hex = "".join(f"{b:02X}" for b in cipher)
    decrypted_bytes = bytes(c ^ k for c, k in zip(cipher, keystream, strict=True))
    return {
        "key_hex": key.hex().upper(),
        "keystream_hex": "".join(f"{b:02X}" for b in keystream),
        "ciphertext_hex": ct_hex,
        "decrypted": decrypted_bytes.decode("utf-8", errors="replace"),
    }


def _rotl32(v: int, n: int) -> int:
    return ((v << n) | (v >> (32 - n))) & 0xFFFFFFFF


def _parse_u32(val: object) -> int:
    if isinstance(val, str):
        s = val.strip().lower()
        return int(s, 16 if s.startswith("0x") else 10) & 0xFFFFFFFF
    return int(val) & 0xFFFFFFFF


def chacha20_quarter(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    raw_state = params.get("state", ["0x11111111", "0x01020304", "0x9b8d6f43", "0x01234567"])
    if isinstance(raw_state, list) and len(raw_state) == 4:
        a, b, c, d = (_parse_u32(x) for x in raw_state)
    else:
        a = _parse_u32(params.get("a", "0x11111111"))
        b = _parse_u32(params.get("b", "0x01020304"))
        c = _parse_u32(params.get("c", "0x9b8d6f43"))
        d = _parse_u32(params.get("d", "0x01234567"))

    headers = ["ARX Step", "Operation", "a (hex)", "b (hex)", "c (hex)", "d (hex)"]
    rows: list[list] = [["Init", "Input words", f"{a:08x}", f"{b:08x}", f"{c:08x}", f"{d:08x}"]]
    rec.emit_table("chacha_qr", "Initial ChaCha20 4-word quarter-round state.", 1, headers, rows, active_cells=[(0, 2), (0, 3), (0, 4), (0, 5)])

    steps = (
        ("a+=b; d^=a; d<<<=16", lambda a, b, c, d: (((a + b) & 0xFFFFFFFF), b, c, _rotl32(d ^ ((a + b) & 0xFFFFFFFF), 16))),
        ("c+=d; b^=c; b<<<=12", lambda a, b, c, d: (a, _rotl32(b ^ ((c + d) & 0xFFFFFFFF), 12), ((c + d) & 0xFFFFFFFF), d)),
        ("a+=b; d^=a; d<<<=8", lambda a, b, c, d: (((a + b) & 0xFFFFFFFF), b, c, _rotl32(d ^ ((a + b) & 0xFFFFFFFF), 8))),
        ("c+=d; b^=c; b<<<=7", lambda a, b, c, d: (a, _rotl32(b ^ ((c + d) & 0xFFFFFFFF), 7), ((c + d) & 0xFFFFFFFF), d)),
    )
    for idx, (desc, fn) in enumerate(steps, 1):
        rec.step()
        a, b, c, d = fn(a, b, c, d)
        rows.append([f"Step {idx}", desc, f"{a:08x}", f"{b:08x}", f"{c:08x}", f"{d:08x}"])
        rec.emit_table("chacha_qr", f"ARX {desc}", idx + 1, headers, rows, active_cells=[(len(rows) - 1, 2), (len(rows) - 1, 3), (len(rows) - 1, 4), (len(rows) - 1, 5)], writes=1)
    return {"output": [a, b, c, d], "output_hex": [f"{x:08x}" for x in (a, b, c, d)]}


# --- 5.4 Asymmetric & Signatures ---


def _is_prime(n: int) -> bool:
    if n < 2:
        return False
    for p in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):
        if n == p:
            return True
        if n % p == 0:
            return False
    if n.bit_length() > 128:
        raise ValueError("Primality check modulus must fit within 128 bits for interactive tracing.")
    d = n - 1
    s = 0
    while d % 2 == 0:
        d //= 2
        s += 1
    for a in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):
        if a >= n:
            continue
        x = pow(a, d, n)
        if x == 1 or x == n - 1:
            continue
        for _ in range(s - 1):
            x = pow(x, 2, n)
            if x == 1:
                return False
            if x == n - 1:
                break
        else:
            return False
    return True


def rsa_cipher(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    p = int(params.get("p", 61))
    q = int(params.get("q", 53))
    e = int(params.get("e", 17))
    m = int(params.get("message", 65))
    if not (_is_prime(p) and _is_prime(q)) or p == q:
        raise ValueError("RSA requires two distinct prime numbers p and q.")
    n = p * q
    phi = (p - 1) * (q - 1)
    if math.gcd(e, phi) != 1 or not (1 < e < phi):
        raise ValueError("RSA public exponent e must satisfy 1 < e < phi(n) and gcd(e, phi(n)) == 1.")
    if not (0 <= m < n):
        raise ValueError("RSA message integer must satisfy 0 <= message < n.")
    d = pow(e, -1, phi)
    c = pow(m, e, n)
    m_dec = pow(c, d, n)
    headers = ["Stage", "Formula", "Value"]
    steps = [
        ("Keygen: n", f"{p} * {q}", n),
        ("Keygen: phi(n)", f"({p}-1)*({q}-1)", phi),
        ("Keygen: d", f"{e}^-1 mod {phi}", d),
        ("Encrypt: c", f"{m}^{e} mod {n}", c),
        ("Decrypt: m'", f"{c}^{d} mod {n}", m_dec),
    ]
    rows: list[list] = []
    for line_no, row in enumerate(steps, 1):
        rec.step()
        rows.append(list(row))
        rec.emit_table("rsa", f"{row[0]} = {row[2]}", min(line_no, 5), headers, rows, active_cells=[(len(rows) - 1, 2)], writes=1)
    return {"n": n, "phi": phi, "e": e, "d": d, "message": m, "ciphertext": c, "decrypted": m_dec}


def diffie_hellman(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    p = int(params.get("p", 23))
    g = int(params.get("g", 5))
    a = int(params.get("a", 6))
    b = int(params.get("b", 15))
    if not _is_prime(p) or p < 3:
        raise ValueError("Diffie-Hellman prime modulus p must be an odd prime.")
    if not (1 < g < p):
        raise ValueError("Diffie-Hellman generator g must satisfy 1 < g < p.")
    if a < 1 or b < 1:
        raise ValueError("Diffie-Hellman private keys a and b must be positive integers.")
    pub_a = pow(g, a, p)
    pub_b = pow(g, b, p)
    sec_a = pow(pub_b, a, p)
    sec_b = pow(pub_a, b, p)
    headers = ["Party", "Step", "Expression", "Result"]
    rows: list[list] = []
    for line_no, entry in enumerate(
        [
            ("Alice", "Public A", f"{g}^{a} mod {p}", pub_a),
            ("Bob", "Public B", f"{g}^{b} mod {p}", pub_b),
            ("Alice", "Shared S_A", f"{pub_b}^{a} mod {p}", sec_a),
            ("Bob", "Shared S_B", f"{pub_a}^{b} mod {p}", sec_b),
        ],
        1,
    ):
        rec.step()
        rows.append(list(entry))
        rec.emit_table("dh", f"{entry[0]} computes {entry[1]} = {entry[3]}.", min(line_no, 4), headers, rows, active_cells=[(len(rows) - 1, 3)], writes=1)
    return {"p": p, "g": g, "public_a": pub_a, "public_b": pub_b, "shared_alice": sec_a, "shared_bob": sec_b}


def elgamal_cipher(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    p = int(params.get("p", 467))
    g = int(params.get("g", 2))
    x = int(params.get("x", 127))
    k = int(params.get("k", 213))
    m = int(params.get("message", 331))
    if not _is_prime(p) or p < 3 or not (0 <= m < p):
        raise ValueError("ElGamal requires prime p >= 3 and 0 <= message < p.")
    if not (1 < g < p):
        raise ValueError("ElGamal generator g must satisfy 1 < g < p.")
    if not (1 <= x < p - 1) or not (1 <= k < p - 1):
        raise ValueError("ElGamal secret x and nonce k must satisfy 1 <= x, k < p - 1.")
    y = pow(g, x, p)
    c1 = pow(g, k, p)
    s = pow(y, k, p)
    c2 = (m * s) % p
    s_dec = pow(c1, x, p)
    m_dec = (c2 * pow(s_dec, -1, p)) % p
    headers = ["Phase", "Variable", "Computation", "Value"]
    rows: list[list] = []
    for idx, entry in enumerate(
        [
            ("Keygen", "y", f"{g}^{x} mod {p}", y),
            ("Encrypt", "c1", f"{g}^{k} mod {p}", c1),
            ("Encrypt", "s", f"{y}^{k} mod {p}", s),
            ("Encrypt", "c2", f"{m} * {s} mod {p}", c2),
            ("Decrypt", "s'", f"{c1}^{x} mod {p}", s_dec),
            ("Decrypt", "m'", f"{c2} * {s_dec}^-1 mod {p}", m_dec),
        ],
        1,
    ):
        rec.step()
        rows.append(list(entry))
        rec.emit_table("elgamal", f"{entry[0]}: {entry[1]} = {entry[3]}.", min(idx, 5), headers, rows, active_cells=[(len(rows) - 1, 3)], writes=1)
    return {"p": p, "g": g, "y": y, "c1": c1, "c2": c2, "message": m, "decrypted": m_dec}


def dsa_signature(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    p = int(params.get("p", 1019))
    q = int(params.get("q", 509))
    g = int(params.get("g", 4))
    x = int(params.get("x", 123))
    k = int(params.get("k", 77))
    msg = str(params.get("message", "ALGOTRACE"))
    verify_msg = str(params.get("verify_message", msg))
    if not (_is_prime(p) and _is_prime(q)) or (p - 1) % q != 0 or not (1 < g < p) or pow(g, q, p) != 1:
        raise ValueError("DSA requires prime p, q with q | (p-1), 1 < g < p, and ord(g) == q.")
    if not (1 <= x < q and 1 <= k < q):
        raise ValueError("DSA secrets x and k must lie in [1, q-1].")

    h_sign = int(_sha256_bytes(msg.encode("utf-8")).hex(), 16) % q
    h_ver = int(_sha256_bytes(verify_msg.encode("utf-8")).hex(), 16) % q
    y = pow(g, x, p)
    r = pow(g, k, p) % q
    s = (pow(k, -1, q) * (h_sign + x * r)) % q
    if r == 0 or s == 0:
        raise ValueError("DSA r or s became zero; choose another ephemeral k.")
    w = pow(s, -1, q)
    u1 = (h_ver * w) % q
    u2 = (r * w) % q
    v = ((pow(g, u1, p) * pow(y, u2, p)) % p) % q
    valid = v == r

    headers = ["Step", "Symbol", "Value"]
    rows: list[list] = []
    for idx, entry in enumerate(
        [
            ("Public key", "y = g^x mod p", y),
            ("Digest", "H(m) mod q", h_sign),
            ("Sign r", "(g^k mod p) mod q", r),
            ("Sign s", "k^-1(H(m)+xr) mod q", s),
            ("Verify w", "s^-1 mod q", w),
            ("Verify v", "((g^u1 * y^u2) mod p) mod q", v),
            ("Result", "v == r", valid),
        ],
        1,
    ):
        rec.step()
        rows.append(list(entry))
        rec.emit_table("dsa", f"DSA {entry[0]}: {entry[2]}.", min(idx, 6), headers, rows, active_cells=[(len(rows) - 1, 2)], writes=1)
    return {"p": p, "q": q, "g": g, "y": y, "r": r, "s": s, "v": v, "valid": valid}


def _ec_add(pt1: tuple[int, int] | None, pt2: tuple[int, int] | None, a: int, p: int) -> tuple[int, int] | None:
    if pt1 is None:
        return pt2
    if pt2 is None:
        return pt1
    x1, y1 = pt1
    x2, y2 = pt2
    if x1 == x2 and (y1 + y2) % p == 0:
        return None
    if pt1 == pt2:
        if y1 % p == 0:
            return None
        lam = ((3 * x1 * x1 + a) * pow(2 * y1, -1, p)) % p
    else:
        lam = ((y2 - y1) * pow((x2 - x1) % p, -1, p)) % p
    x3 = (lam * lam - x1 - x2) % p
    y3 = (lam * (x1 - x3) - y1) % p
    return (x3, y3)


def _ec_mul(k: int, pt: tuple[int, int], a: int, p: int) -> tuple[int, int] | None:
    res: tuple[int, int] | None = None
    addend: tuple[int, int] | None = pt
    n = k
    while n > 0:
        if n & 1:
            res = _ec_add(res, addend, a, p)
        addend = _ec_add(addend, addend, a, p)
        n >>= 1
    return res


def ecdh_toy(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    p = int(params.get("p", 17))
    if p < 5 or not _is_prime(p):
        raise ValueError("ECDH prime modulus p must be a prime >= 5.")
    a = int(params.get("a", 2))
    b = int(params.get("b", 2))
    if (4 * (a**3) + 27 * (b**2)) % p == 0:
        raise ValueError("Elliptic curve is singular modulo p (4a^3 + 27b^2 == 0 mod p).")
    gx, gy = params.get("G", [5, 1])
    g = (int(gx) % p, int(gy) % p)
    d_a = int(params.get("d_a", 3))
    d_b = int(params.get("d_b", 7))
    if d_a <= 0 or d_b <= 0:
        raise ValueError("ECDH private keys d_a and d_b must be positive integers.")
    if (g[1] ** 2) % p != (g[0] ** 3 + a * g[0] + b) % p:
        raise ValueError("Base point G does not lie on elliptic curve y^2 = x^3 + ax + b (mod p).")
    q_a = _ec_mul(d_a, g, a, p)
    q_b = _ec_mul(d_b, g, a, p)
    s_a = _ec_mul(d_a, q_b, a, p) if q_b else None
    s_b = _ec_mul(d_b, q_a, a, p) if q_a else None
    headers = ["Party", "Operation", "Point (x, y)"]
    rows: list[list] = []
    for idx, entry in enumerate(
        [
            ("Curve", f"y^2 = x^3 + {a}x + {b} (mod {p})", list(g)),
            ("Alice", f"Q_A = {d_a}*G", list(q_a) if q_a else "O"),
            ("Bob", f"Q_B = {d_b}*G", list(q_b) if q_b else "O"),
            ("Alice", f"S_A = {d_a}*Q_B", list(s_a) if s_a else "O"),
            ("Bob", f"S_B = {d_b}*Q_A", list(s_b) if s_b else "O"),
        ],
        1,
    ):
        rec.step()
        rows.append([entry[0], entry[1], str(entry[2])])
        rec.emit_table("ecdh", f"{entry[0]}: {entry[1]} -> {entry[2]}.", min(idx, 5), headers, rows, active_cells=[(len(rows) - 1, 2)], writes=1)
    return {
        "q_a": list(q_a) if q_a else None,
        "q_b": list(q_b) if q_b else None,
        "shared_alice": list(s_a) if s_a else None,
        "shared_bob": list(s_b) if s_b else None,
    }


# --- 5.5 Hashing & MAC (Pure Python bitwise RFC/FIPS implementations) ---

_MD5_S = (
    7, 12, 17, 22, 7, 12, 17, 22, 7, 12, 17, 22, 7, 12, 17, 22,
    5, 9, 14, 20, 5, 9, 14, 20, 5, 9, 14, 20, 5, 9, 14, 20,
    4, 11, 16, 23, 4, 11, 16, 23, 4, 11, 16, 23, 4, 11, 16, 23,
    6, 10, 15, 21, 6, 10, 15, 21, 6, 10, 15, 21, 6, 10, 15, 21,
)
_MD5_K = tuple(int(abs(math.sin(i + 1)) * (1 << 32)) & 0xFFFFFFFF for i in range(64))


def _md5_bytes(data: bytes, rec: Recorder | None = None) -> bytes:
    msg = bytearray(data)
    orig_bits = (len(msg) * 8) & 0xFFFFFFFFFFFFFFFF
    msg.append(0x80)
    while len(msg) % 64 != 56:
        msg.append(0)
    msg.extend(orig_bits.to_bytes(8, "little"))

    a0, b0, c0, d0 = 0x67452301, 0xEFCDAB89, 0x98BADCFE, 0x10325476
    headers = ["Block", "Step", "Round Func", "A", "B", "C", "D"]
    rows: list[list] = []
    for blk in range(0, len(msg), 64):
        m = [int.from_bytes(msg[blk + 4 * j : blk + 4 * (j + 1)], "little") for j in range(16)]
        a, b, c, d = a0, b0, c0, d0
        for i in range(64):
            if rec is not None:
                rec.step()
            if i < 16:
                f = (b & c) | ((~b) & d)
                g = i
                fn_name = "F"
            elif i < 32:
                f = (d & b) | ((~d) & c)
                g = (5 * i + 1) % 16
                fn_name = "G"
            elif i < 48:
                f = b ^ c ^ d
                g = (3 * i + 5) % 16
                fn_name = "H"
            else:
                f = c ^ (b | (~d))
                g = (7 * i) % 16
                fn_name = "I"
            temp = (a + f + _MD5_K[i] + m[g]) & 0xFFFFFFFF
            a, d, c, b = d, c, b, (b + _rotl32(temp, _MD5_S[i])) & 0xFFFFFFFF
            if rec is not None and (i % 8 == 7 or i == 0 or i == 63):
                rows.append([blk // 64, i, fn_name, f"{a:08x}", f"{b:08x}", f"{c:08x}", f"{d:08x}"])
                rec.emit_table("md5", f"MD5 block {blk // 64} step {i} ({fn_name}).", 3, headers, rows, active_cells=[(len(rows) - 1, 3), (len(rows) - 1, 4)], writes=1)
        a0 = (a0 + a) & 0xFFFFFFFF
        b0 = (b0 + b) & 0xFFFFFFFF
        c0 = (c0 + c) & 0xFFFFFFFF
        d0 = (d0 + d) & 0xFFFFFFFF
    return b"".join(x.to_bytes(4, "little") for x in (a0, b0, c0, d0))


def md5_hash(rec: Recorder, config: dict) -> dict:
    raw = config["text"].encode("utf-8")
    digest = _md5_bytes(raw, rec).hex()
    return {"input": config["text"], "length_bytes": len(raw), "digest": digest}


def _sha1_bytes(data: bytes, rec: Recorder | None = None) -> bytes:
    msg = bytearray(data)
    orig_bits = (len(msg) * 8) & 0xFFFFFFFFFFFFFFFF
    msg.append(0x80)
    while len(msg) % 64 != 56:
        msg.append(0)
    msg.extend(orig_bits.to_bytes(8, "big"))

    h0, h1, h2, h3, h4 = 0x67452301, 0xEFCDAB89, 0x98BADCFE, 0x10325476, 0xC3D2E1F0
    headers = ["Block", "t", "a", "b", "c", "d", "e"]
    rows: list[list] = []
    for blk in range(0, len(msg), 64):
        w = [int.from_bytes(msg[blk + 4 * j : blk + 4 * (j + 1)], "big") for j in range(16)]
        for t in range(16, 80):
            w.append(_rotl32(w[t - 3] ^ w[t - 8] ^ w[t - 14] ^ w[t - 16], 1))
        a, b, c, d, e = h0, h1, h2, h3, h4
        for t in range(80):
            if rec is not None:
                rec.step()
            if t < 20:
                f, k = (b & c) | ((~b) & d), 0x5A827999
            elif t < 40:
                f, k = b ^ c ^ d, 0x6ED9EBA1
            elif t < 60:
                f, k = (b & c) | (b & d) | (c & d), 0x8F1BBCDC
            else:
                f, k = b ^ c ^ d, 0xCA62C1D6
            temp = (_rotl32(a, 5) + f + e + k + w[t]) & 0xFFFFFFFF
            e, d, c, b, a = d, c, _rotl32(b, 30), a, temp
            if rec is not None and (t % 10 == 9 or t == 0 or t == 79):
                rows.append([blk // 64, t, f"{a:08x}", f"{b:08x}", f"{c:08x}", f"{d:08x}", f"{e:08x}"])
                rec.emit_table("sha1", f"SHA-1 block {blk // 64} round {t}.", 3, headers, rows, active_cells=[(len(rows) - 1, 2)], writes=1)
        h0 = (h0 + a) & 0xFFFFFFFF
        h1 = (h1 + b) & 0xFFFFFFFF
        h2 = (h2 + c) & 0xFFFFFFFF
        h3 = (h3 + d) & 0xFFFFFFFF
        h4 = (h4 + e) & 0xFFFFFFFF
    return b"".join(x.to_bytes(4, "big") for x in (h0, h1, h2, h3, h4))


def sha1_hash(rec: Recorder, config: dict) -> dict:
    raw = config["text"].encode("utf-8")
    digest = _sha1_bytes(raw, rec).hex()
    return {"input": config["text"], "length_bytes": len(raw), "digest": digest}


_SHA256_H = (
    0x6A09E667, 0xBB67AE85, 0x3C6EF372, 0xA54FF53A,
    0x510E527F, 0x9B05688C, 0x1F83D9AB, 0x5BE0CD19,
)
_SHA256_K = (
    0x428A2F98, 0x71374491, 0xB5C0FBCF, 0xE9B5DBA5, 0x3956C25B, 0x59F111F1, 0x923F82A4, 0xAB1C5ED5,
    0xD807AA98, 0x12835B01, 0x243185BE, 0x550C7DC3, 0x72BE5D74, 0x80DEB1FE, 0x9BDC06A7, 0xC19BF174,
    0xE49B69C1, 0xEFBE4786, 0x0FC19DC6, 0x240CA1CC, 0x2DE92C6F, 0x4A7484AA, 0x5CB0A9DC, 0x76F988DA,
    0x983E5152, 0xA831C66D, 0xB00327C8, 0xBF597FC7, 0xC6E00BF3, 0xD5A79147, 0x06CA6351, 0x14292967,
    0x27B70A85, 0x2E1B2138, 0x4D2C6DFC, 0x53380D13, 0x650A7354, 0x766A0ABB, 0x81C2C92E, 0x92722C85,
    0xA2BFE8A1, 0xA81A664B, 0xC24B8B70, 0xC76C51A3, 0xD192E819, 0xD6990624, 0xF40E3585, 0x106AA070,
    0x19A4C116, 0x1E376C08, 0x2748774C, 0x34B0BCB5, 0x391C0CB3, 0x4ED8AA4A, 0x5B9CCA4F, 0x682E6FF3,
    0x748F82EE, 0x78A5636F, 0x84C87814, 0x8CC70208, 0x90BEFFFA, 0xA4506CEB, 0xBEF9A3F7, 0xC67178F2,
)


def _rotr32(v: int, n: int) -> int:
    return ((v >> n) | (v << (32 - n))) & 0xFFFFFFFF


def _sha256_bytes(data: bytes, rec: Recorder | None = None) -> bytes:
    msg = bytearray(data)
    orig_bits = (len(msg) * 8) & 0xFFFFFFFFFFFFFFFF
    msg.append(0x80)
    while len(msg) % 64 != 56:
        msg.append(0)
    msg.extend(orig_bits.to_bytes(8, "big"))

    h = list(_SHA256_H)
    headers = ["Block", "t", "a", "b", "c", "d", "e", "f", "g", "h"]
    rows: list[list] = []
    for blk in range(0, len(msg), 64):
        w = [int.from_bytes(msg[blk + 4 * j : blk + 4 * (j + 1)], "big") for j in range(16)]
        for t in range(16, 64):
            s0 = _rotr32(w[t - 15], 7) ^ _rotr32(w[t - 15], 18) ^ (w[t - 15] >> 3)
            s1 = _rotr32(w[t - 2], 17) ^ _rotr32(w[t - 2], 19) ^ (w[t - 2] >> 10)
            w.append((w[t - 16] + s0 + w[t - 7] + s1) & 0xFFFFFFFF)
        a, b, c, d, e, f, g, hh = h
        for t in range(64):
            if rec is not None:
                rec.step()
            s1 = _rotr32(e, 6) ^ _rotr32(e, 11) ^ _rotr32(e, 25)
            ch = (e & f) ^ ((~e) & g)
            temp1 = (hh + s1 + ch + _SHA256_K[t] + w[t]) & 0xFFFFFFFF
            s0 = _rotr32(a, 2) ^ _rotr32(a, 13) ^ _rotr32(a, 22)
            maj = (a & b) ^ (a & c) ^ (b & c)
            temp2 = (s0 + maj) & 0xFFFFFFFF
            hh, g, f, e, d, c, b, a = g, f, e, (d + temp1) & 0xFFFFFFFF, c, b, a, (temp1 + temp2) & 0xFFFFFFFF
            if rec is not None and (t % 8 == 7 or t == 0 or t == 63):
                rows.append([blk // 64, t, *(f"{v:08x}" for v in (a, b, c, d, e, f, g, hh))])
                rec.emit_table("sha256", f"SHA-256 block {blk // 64} round {t}.", 3, headers, rows, active_cells=[(len(rows) - 1, 2), (len(rows) - 1, 6)], writes=1)
        for i, v in enumerate((a, b, c, d, e, f, g, hh)):
            h[i] = (h[i] + v) & 0xFFFFFFFF
    return b"".join(x.to_bytes(4, "big") for x in h)


def sha256_hash(rec: Recorder, config: dict) -> dict:
    raw = config["text"].encode("utf-8")
    digest = _sha256_bytes(raw, rec).hex()
    return {"input": config["text"], "length_bytes": len(raw), "digest": digest}


def _hmac_sha256_raw(key: bytes, data: bytes) -> tuple[bytes, bytes, bytes, bytes]:
    key_p = _sha256_bytes(key) if len(key) > 64 else key
    key_p = key_p.ljust(64, b"\x00")
    ipad = bytes(b ^ 0x36 for b in key_p)
    opad = bytes(b ^ 0x5C for b in key_p)
    inner = _sha256_bytes(ipad + data)
    outer = _sha256_bytes(opad + inner)
    return key_p, inner, outer, ipad


def _hmac_sha256_prepared(ipad: bytes, opad: bytes, data: bytes) -> bytes:
    inner = _sha256_bytes(ipad + data)
    return _sha256_bytes(opad + inner)


def hmac_sha256(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    raw_params = config.get("raw_params") or {}
    if "text_hex" in raw_params or (not config.get("has_text") and "text_hex" in params):
        data = bytes.fromhex(str(params["text_hex"]).replace(" ", ""))
    else:
        data = config["text"].encode("utf-8")
    if "key_hex" in raw_params or (not config.get("has_pattern") and "key_hex" in params):
        key = bytes.fromhex(str(params["key_hex"]).replace(" ", ""))
    else:
        key = config["pattern"].encode("utf-8")
    key_p, inner, outer, _ = _hmac_sha256_raw(key, data)
    headers = ["Stage", "Operation", "Hex Preview"]
    rows: list[list] = []
    for idx, entry in enumerate(
        [
            ("1. Key Pad", "Pad/hash key to 64B block", key_p.hex()[:32] + "..."),
            ("2. Inner Hash", "SHA256((K' ^ 0x36) || msg)", inner.hex()),
            ("3. Outer Hash", "SHA256((K' ^ 0x5c) || inner)", outer.hex()),
        ],
        1,
    ):
        rec.step()
        rows.append(list(entry))
        rec.emit_table("hmac", f"HMAC-SHA256 {entry[0]}.", idx, headers, rows, active_cells=[(len(rows) - 1, 2)], writes=1)
    return {"digest": outer.hex(), "inner_hash": inner.hex(), "key_len": len(key), "msg_len": len(data)}


def pbkdf2_hmac(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    password = config["text"].encode("utf-8")
    salt = config["pattern"].encode("utf-8")
    iterations = int(params.get("iterations", 2))
    dk_len = int(params.get("dk_len", 32))
    if not (1 <= iterations <= 100):
        raise ValueError("PBKDF2 educational iterations must be between 1 and 100.")
    if not (1 <= dk_len <= 64):
        raise ValueError("PBKDF2 dk_len must be between 1 and 64 bytes.")
    blocks = math.ceil(dk_len / 32)
    derived = bytearray()
    headers = ["Block", "Iteration j", "U_j (prefix)", "T_i (XOR acc)"]
    rows: list[list] = []
    key_p = _sha256_bytes(password) if len(password) > 64 else password
    key_p = key_p.ljust(64, b"\x00")
    ipad = bytes(b ^ 0x36 for b in key_p)
    opad = bytes(b ^ 0x5C for b in key_p)
    for b_idx in range(1, blocks + 1):
        u_prev = _hmac_sha256_prepared(ipad, opad, salt + b_idx.to_bytes(4, "big"))
        t_acc = bytearray(u_prev)
        rec.step()
        rows.append([b_idx, 1, u_prev.hex()[:24] + "...", bytes(t_acc).hex()[:24] + "..."])
        rec.emit_table("pbkdf2", f"Block {b_idx} iteration 1.", 2, headers, rows[-24:], active_cells=[(min(len(rows), 24) - 1, 3)], writes=1)
        for j in range(2, iterations + 1):
            rec.step()
            u_prev = _hmac_sha256_prepared(ipad, opad, u_prev)
            for k in range(32):
                t_acc[k] ^= u_prev[k]
            rows.append([b_idx, j, u_prev.hex()[:24] + "...", bytes(t_acc).hex()[:24] + "..."])
            rec.emit_table("pbkdf2", f"Block {b_idx} iteration {j}.", 3, headers, rows[-24:], active_cells=[(min(len(rows), 24) - 1, 3)], writes=1)
        derived.extend(t_acc)
    dk = bytes(derived[:dk_len]).hex()
    return {"derived_key": dk, "iterations": iterations, "dk_len": dk_len}


# --- 5.7 Cryptographic Math ---


def euclidean_gcd(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    a = abs(int(params.get("a", 252)))
    b = abs(int(params.get("b", 105)))
    headers = ["Step", "a", "b", "q = a // b", "r = a % b"]
    rows: list[list] = []
    step_no = 0
    while b != 0:
        rec.step()
        step_no += 1
        q, r = divmod(a, b)
        rows.append([step_no, a, b, q, r])
        rec.emit_table("gcd", f"{a} = {q} * {b} + {r}.", 2, headers, rows, active_cells=[(len(rows) - 1, 4)], writes=1)
        a, b = b, r
    if not rows:
        rows.append([1, a, 0, "—", 0])
        rec.emit_table("gcd", f"Base case gcd({a}, 0) = {a}.", 3, headers, rows, active_cells=[(0, 1)])
    return {"gcd": a, "steps": len(rows)}


def extended_euclidean(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    a = int(params.get("a", 240))
    b = int(params.get("b", 46))
    old_r, r = a, b
    old_s, s = 1, 0
    old_t, t = 0, 1
    headers = ["Step", "q", "r", "s (coeff a)", "t (coeff b)"]
    rows: list[list] = [[0, "—", old_r, old_s, old_t]]
    rec.emit_table("ext_gcd", f"Initialize Extended GCD for ({a}, {b}).", 1, headers, rows, active_cells=[(0, 2)])
    step_no = 0
    while r != 0:
        rec.step()
        step_no += 1
        q = old_r // r
        old_r, r = r, old_r - q * r
        old_s, s = s, old_s - q * s
        old_t, t = t, old_t - q * t
        rows.append([step_no, q, old_r, old_s, old_t])
        rec.emit_table("ext_gcd", f"Step {step_no}: r={old_r}, s={old_s}, t={old_t}.", 3, headers, rows, active_cells=[(len(rows) - 1, 2), (len(rows) - 1, 3), (len(rows) - 1, 4)], writes=1)
    if old_r < 0:
        old_r, old_s, old_t = -old_r, -old_s, -old_t
        rows.append([step_no + 1, "sign", old_r, old_s, old_t])
        rec.emit_table("ext_gcd", f"Normalize GCD sign -> gcd={old_r}, s={old_s}, t={old_t}.", 4, headers, rows, active_cells=[(len(rows) - 1, 2), (len(rows) - 1, 3), (len(rows) - 1, 4)], writes=1)
    return {"gcd": old_r, "x": old_s, "y": old_t, "identity_ok": a * old_s + b * old_t == old_r}


def modular_exponentiation(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    base = int(params.get("base", 7))
    exp = int(params.get("exp", 13))
    mod = int(params.get("mod", 11))
    if mod <= 0 or exp < 0:
        raise ValueError("Modular exponentiation requires exp >= 0 and mod > 0.")
    res = 1 % mod
    cur = base % mod
    e = exp
    headers = ["Step", "LSB (e & 1)", "base_pow", "result"]
    rows: list[list] = [[0, "init", cur, res]]
    rec.emit_table("modexp", f"Compute {base}^{exp} mod {mod} by square-and-multiply.", 1, headers, rows, active_cells=[(0, 3)])
    step_no = 0
    while e > 0:
        rec.step()
        step_no += 1
        bit = e & 1
        if bit:
            res = (res * cur) % mod
        cur = (cur * cur) % mod
        e >>= 1
        rows.append([step_no, bit, cur, res])
        rec.emit_table("modexp", f"Bit={bit}: result={res}, next_base={cur}.", 3 if bit else 4, headers, rows, active_cells=[(len(rows) - 1, 3)], writes=1)
    return {"base": base, "exp": exp, "mod": mod, "result": res}


def modular_inverse(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    a = int(params.get("a", 17))
    m = int(params.get("m", 43))
    if m <= 1:
        raise ValueError("Modulus m must be > 1.")
    old_r, r = a % m, m
    old_s, s = 1, 0
    headers = ["Step", "q", "r", "s"]
    rows: list[list] = [[0, "—", old_r, old_s]]
    step_no = 0
    while r != 0:
        rec.step()
        step_no += 1
        q = old_r // r
        old_r, r = r, old_r - q * r
        old_s, s = s, old_s - q * s
        rows.append([step_no, q, old_r, old_s])
        rec.emit_table("modinv", f"Step {step_no}: r={old_r}, s={old_s}.", 2, headers, rows, active_cells=[(len(rows) - 1, 3)], writes=1)
    inv = (old_s % m) if old_r == 1 else None
    return {"a": a, "m": m, "gcd": old_r, "inverse": inv}


def fermat_euler_totient(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    a = int(params.get("a", 3))
    n = int(params.get("n", 10))
    if n < 1:
        raise ValueError("n must be >= 1.")
    if n > 10**12:
        raise ValueError("Educational prime-factor totient supports n <= 10^12.")
    phi = n
    tmp = n
    factors: list[int] = []
    headers = ["Factor p", "Multiplicity", "Remaining", "phi(n) update"]
    rows: list[list] = []
    d = 2
    while d * d <= tmp:
        if tmp % d == 0:
            rec.step()
            cnt = 0
            while tmp % d == 0:
                tmp //= d
                cnt += 1
            phi = phi - phi // d
            factors.append(d)
            rows.append([d, cnt, tmp, phi])
            rec.emit_table("totient", f"Prime factor {d}^{cnt} multiplies totient by (1 - 1/{d}) -> phi={phi}.", 2, headers, rows, active_cells=[(len(rows) - 1, 3)], writes=1)
        d = 3 if d == 2 else d + 2
    if tmp > 1:
        phi = phi - phi // tmp
        factors.append(tmp)
        rows.append([tmp, 1, 1, phi])
        rec.emit_table("totient", f"Prime factor {tmp}^1 -> phi={phi}.", 3, headers, rows, active_cells=[(len(rows) - 1, 3)], writes=1)
    if not rows:
        rows.append(["—", 0, 1, phi])
        rec.emit_table("totient", f"phi({n}) = {phi}.", 3, headers, rows, active_cells=[(0, 3)])
    coprime = math.gcd(a, n) == 1
    euler_val = pow(a, phi, n) if n > 1 else 0
    return {"n": n, "a": a, "phi": phi, "prime_factors": factors, "coprime": coprime, "a_pow_phi_mod_n": euler_val}


def chinese_remainder(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    rems = [int(x) for x in params.get("remainders", [2, 3, 2])]
    mods = [int(m) for m in params.get("moduli", [3, 5, 7])]
    if not rems or len(rems) != len(mods) or any(m <= 0 for m in mods):
        raise ValueError("CRT requires matching non-empty positive moduli and remainders.")
    for i in range(len(mods)):
        for j in range(i + 1, len(mods)):
            if math.gcd(mods[i], mods[j]) != 1:
                raise ValueError("CRT moduli must be pairwise coprime.")
    big_m = 1
    for m in mods:
        big_m *= m
    total = 0
    headers = ["i", "a_i", "m_i", "M_i = M/m_i", "y_i = M_i^-1 mod m_i", "Term"]
    rows: list[list] = []
    for i, (ai, mi) in enumerate(zip(rems, mods, strict=True)):
        rec.step()
        m_i = big_m // mi
        y_i = pow(m_i, -1, mi)
        term = (ai % mi) * m_i * y_i
        total += term
        rows.append([i, ai, mi, m_i, y_i, term])
        rec.emit_table("crt", f"Congruence {i}: x ≡ {ai} (mod {mi}) adds {term}.", 3, headers, rows, active_cells=[(len(rows) - 1, 5)], writes=1)
    x = total % big_m
    return {"x": x, "modulus": big_m, "verified": all(x % m == a % m for a, m in zip(rems, mods, strict=True))}


def sieve_eratosthenes(rec: Recorder, config: dict) -> dict:
    n = int(config["params"].get("n", 50))
    if not (0 <= n <= 300):
        raise ValueError("Sieve bound n must be between 0 and 300.")
    headers = ["Prime p", "Marked Multiples", "Primes <= n Count"]
    rows: list[list] = []
    if n < 2:
        rows.append(["—", "none", 0])
        rec.emit_table("sieve_e", f"No primes <= {n}.", 1, headers, rows, active_cells=[(0, 2)])
        return {"n": n, "primes": [], "count": 0}
    is_prime = [True] * (n + 1)
    is_prime[0] = is_prime[1] = False
    p = 2
    while p * p <= n:
        rec.step()
        if is_prime[p]:
            marked = []
            for mult in range(p * p, n + 1, p):
                if is_prime[mult]:
                    marked.append(mult)
                is_prime[mult] = False
            rows.append([p, str(marked[:10]) + ("..." if len(marked) > 10 else ""), sum(is_prime)])
            rec.emit_table("sieve_e", f"Sieve p={p}: crossed out {len(marked)} composite(s).", 3, headers, rows, active_cells=[(len(rows) - 1, 0)], writes=1)
        p += 1
    primes = [i for i, flag in enumerate(is_prime) if flag]
    if not rows:
        rows.append([2, "[]", len(primes)])
        rec.emit_table("sieve_e", f"Primes up to {n}: {primes}.", 4, headers, rows, active_cells=[(0, 2)])
    return {"n": n, "primes": primes, "count": len(primes)}


def sieve_atkin(rec: Recorder, config: dict) -> dict:
    limit = int(config["params"].get("limit", 60))
    if not (0 <= limit <= 300):
        raise ValueError("Sieve of Atkin limit must be between 0 and 300.")
    headers = ["Phase", "Details", "Active Candidates"]
    rows: list[list] = []
    if limit < 2:
        rows.append(["Base", "limit < 2", "[]"])
        rec.emit_table("sieve_atkin", "No primes below 2.", 1, headers, rows, active_cells=[(0, 2)])
        return {"limit": limit, "primes": [], "count": 0}
    sieve = [False] * (limit + 1)
    root = math.isqrt(limit)
    for x in range(1, root + 1):
        for y in range(1, root + 1):
            rec.step()
            n = 4 * x * x + y * y
            if n <= limit and n % 12 in (1, 5):
                sieve[n] ^= True
            n = 3 * x * x + y * y
            if n <= limit and n % 12 == 7:
                sieve[n] ^= True
            n = 3 * x * x - y * y
            if x > y and n <= limit and n % 12 == 11:
                sieve[n] ^= True
    rows.append(["Quadratic Forms", f"Scanned x,y in 1..{root}", sum(sieve)])
    rec.emit_table("sieve_atkin", "Completed mod-12 quadratic form parity flips.", 2, headers, rows, active_cells=[(0, 2)], writes=1)
    for r in range(5, root + 1):
        if sieve[r]:
            r2 = r * r
            for k in range(r2, limit + 1, r2):
                rec.step()
                sieve[k] = False
            rows.append([f"Square Elim r={r}", f"Cleared multiples of {r2}", sum(sieve)])
            rec.emit_table("sieve_atkin", f"Eliminated multiples of {r}^2={r2}.", 4, headers, rows, active_cells=[(len(rows) - 1, 2)], writes=1)
    primes = [p for p in (2, 3) if p <= limit] + [i for i in range(5, limit + 1) if sieve[i]]
    return {"limit": limit, "primes": primes, "count": len(primes)}


# ---------------------------------------------------------------------------
# 2. Computer Networks (14)
# ---------------------------------------------------------------------------


def _adj_list(graph: dict) -> dict[str, list[tuple[str, float]]]:
    adj: dict[str, list[tuple[str, float]]] = {u: [] for u in graph["nodes"]}
    directed = bool(graph["directed"])
    for edge in graph["edges"]:
        u, v, w = edge["u"], edge["v"], edge["weight"]
        adj[u].append((v, w))
        if not directed and u != v:
            adj[v].append((u, w))
    return adj


def distance_vector_routing(rec: Recorder, config: dict) -> dict:
    g = config["graph"]
    nodes, edges, directed = g["nodes"], g["edges"], g["directed"]
    weighted = any(e["weight"] != 1 for e in edges)
    if not nodes:
        rec.emit_graph("dv", "Empty network graph.", 1, nodes, edges, directed=directed, weighted=weighted)
        return {"converged": True, "rounds": 0, "routing_tables": {}, "negative_cycle": False}
    adj = _adj_list(g)
    # dv[u][dest] = (cost, next_hop)
    dv: dict[str, dict[str, tuple[float | None, str | None]]] = {
        u: {v: (0, u) if u == v else (None, None) for v in nodes} for u in nodes
    }
    for u in nodes:
        for v, w in adj[u]:
            prev = dv[u][v][0]
            if prev is None or w < prev:
                dv[u][v] = (w, v)

    rounds = 0
    neg_cycle = False
    eps = 1e-9
    for rnd in range(1, len(nodes) + 1):
        changed = False
        rounds = rnd
        next_dv = {u: dict(tbl) for u, tbl in dv.items()}
        for u in nodes:
            rec.step()
            for nbr, cost_un in adj[u]:
                nbr_tbl = dv[nbr]
                for dest in nodes:
                    d_nd = nbr_tbl[dest][0]
                    if d_nd is None:
                        continue
                    cand = cost_un + d_nd
                    cur = next_dv[u][dest][0]
                    if cur is None or cand < cur - eps:
                        if rnd == len(nodes):
                            neg_cycle = True
                            break
                        next_dv[u][dest] = (cand, nbr)
                        changed = True
                if neg_cycle:
                    break
            if neg_cycle:
                break
        dv = next_dv
        rec.emit_graph(
            "dv_round",
            f"Distance Vector round {rnd}: {'negative cycle detected!' if neg_cycle else 'tables updated via Bellman-Ford relaxation' if changed else 'converged (no distance vector changes)'}.",
            3,
            nodes,
            edges,
            directed=directed,
            weighted=weighted,
            active_nodes=nodes if changed else (),
            extra={"round": rnd, "routing_tables": {u: {d: [c, nh] for d, (c, nh) in tbl.items()} for u, tbl in dv.items()}},
            work_steps=len(edges),
        )
        if not changed or neg_cycle:
            break
    return {
        "converged": not neg_cycle,
        "rounds": rounds,
        "negative_cycle": neg_cycle,
        "routing_tables": {u: {d: {"cost": c, "next_hop": nh} for d, (c, nh) in tbl.items()} for u, tbl in dv.items()},
    }


def link_state_routing(rec: Recorder, config: dict) -> dict:
    g = config["graph"]
    nodes, edges, directed = g["nodes"], g["edges"], g["directed"]
    weighted = any(e["weight"] != 1 for e in edges)
    if not nodes:
        rec.emit_graph("ospf", "Empty network graph.", 1, nodes, edges, directed=directed, weighted=weighted)
        return {"source": None, "distances": {}, "forwarding_table": {}, "spf_edges": []}
    for e in edges:
        if e["weight"] < 0:
            raise ValueError("Link-state OSPF routing requires non-negative link costs.")
    src = g["start"] or nodes[0]
    adj = _adj_list(g)
    dist: dict[str, float | None] = {u: None for u in nodes}
    parent: dict[str, str | None] = {u: None for u in nodes}
    dist[src] = 0
    pq: list[tuple[float, str]] = [(0, src)]
    visited: list[str] = []
    visited_set: set[str] = set()
    spf_edges: list[list[str]] = []

    while pq:
        rec.step()
        d_u, u = heapq.heappop(pq)
        if u in visited_set:
            continue
        visited_set.add(u)
        visited.append(u)
        if parent[u] is not None:
            spf_edges.append([parent[u], u])
        frontier = [v for _, v in pq if v not in visited_set]
        rec.emit_graph(
            "ospf_spf",
            f"SPF finalize {u} at cost {d_u}.",
            3,
            nodes,
            edges,
            directed=directed,
            weighted=weighted,
            active_nodes=[u],
            active_edges=spf_edges,
            visited_nodes=visited,
            frontier_nodes=frontier,
            extra={"distances": dist},
            work_steps=1,
        )
        for v, w in adj[u]:
            if v in visited_set:
                continue
            nd = d_u + w
            if dist[v] is None or nd < dist[v]:
                dist[v] = nd
                parent[v] = u
                heapq.heappush(pq, (nd, v))

    forwarding: dict[str, dict] = {}
    for dest in nodes:
        if dist[dest] is None:
            forwarding[dest] = {"cost": None, "next_hop": None, "path": []}
            continue
        path = []
        cur: str | None = dest
        while cur is not None:
            path.append(cur)
            cur = parent[cur]
        path.reverse()
        nh = path[1] if len(path) > 1 else src
        forwarding[dest] = {"cost": dist[dest], "next_hop": nh, "path": path}
    return {"source": src, "distances": dist, "forwarding_table": forwarding, "spf_edges": spf_edges}


def path_vector_routing(rec: Recorder, config: dict) -> dict:
    g = config["graph"]
    nodes, edges, directed = g["nodes"], g["edges"], g["directed"]
    weighted = any(e["weight"] != 1 for e in edges)
    if not nodes:
        rec.emit_graph("bgp", "Empty AS graph.", 1, nodes, edges, directed=directed, weighted=weighted)
        return {"destination": None, "routes": {}, "loops_prevented": 0}
    dest = g["goal"] or nodes[-1]
    # Reverse reachability for path advertisement from dest back toward peers
    incoming: dict[str, list[str]] = {u: [] for u in nodes}
    for e in edges:
        u, v = e["u"], e["v"]
        incoming[v].append(u)
        if not directed and u != v:
            incoming[u].append(v)

    best_path: dict[str, list[str] | None] = {u: None for u in nodes}
    best_path[dest] = [dest]
    loops_prevented = 0
    for rnd in range(1, len(nodes) + 1):
        changed = False
        active_edges: list[list[str]] = []
        for x in nodes:
            if best_path[x] is None:
                continue
            for peer in incoming[x]:
                rec.step()
                if peer in best_path[x]:
                    loops_prevented += 1
                    continue
                cand = [peer, *best_path[x]]
                cur = best_path[peer]
                if cur is None or (len(cand), cand) < (len(cur), cur):
                    best_path[peer] = cand
                    active_edges.append([peer, x])
                    changed = True
        rec.emit_graph(
            "bgp_update",
            f"BGP round {rnd} to {dest} (loops prevented: {loops_prevented}).",
            3,
            nodes,
            edges,
            directed=directed,
            weighted=weighted,
            active_edges=active_edges,
            visited_nodes=[u for u, p in best_path.items() if p is not None],
            extra={"loops_prevented": loops_prevented, "routes": best_path},
            work_steps=max(1, len(active_edges)),
        )
        if not changed:
            break
    routes = {
        u: {"as_path": p, "hops": len(p) - 1, "next_hop": p[1] if len(p) > 1 else u} if p else None
        for u, p in best_path.items()
    }
    return {"destination": dest, "routes": routes, "loops_prevented": loops_prevented}


def flooding_routing(rec: Recorder, config: dict) -> dict:
    g = config["graph"]
    nodes, edges, directed = g["nodes"], g["edges"], g["directed"]
    weighted = any(e["weight"] != 1 for e in edges)
    if not nodes:
        rec.emit_graph("flood", "Empty network graph.", 1, nodes, edges, directed=directed, weighted=weighted)
        return {"reached_goal": False, "reached_nodes": [], "transmissions": 0, "suppressed": 0, "min_hops_to_goal": None}
    src = g["start"] or nodes[0]
    goal = g["goal"] or nodes[-1]
    ttl = int(config["params"].get("ttl", max(1, len(nodes))))
    adj = _adj_list(g)
    seen: dict[str, int] = {src: 0}
    queue: deque[tuple[str, int, str | None]] = deque([(src, ttl, None)])
    transmissions = 0
    suppressed = 0
    wave_edges: list[list[str]] = []

    while queue:
        rec.step()
        u, rem_ttl, prev = queue.popleft()
        hops = ttl - rem_ttl
        rec.emit_graph(
            "flood_hop",
            f"Node {u} at hop {hops} (TTL={rem_ttl}).",
            3,
            nodes,
            edges,
            directed=directed,
            weighted=weighted,
            active_nodes=[u],
            active_edges=wave_edges[-6:],
            visited_nodes=list(seen),
            frontier_nodes=[q[0] for q in queue],
            extra={"transmissions": transmissions, "suppressed": suppressed},
            work_steps=1,
        )
        if rem_ttl <= 0:
            continue
        for v, _ in adj[u]:
            if v == prev:
                continue
            transmissions += 1
            wave_edges.append([u, v])
            if v not in seen:
                seen[v] = hops + 1
                queue.append((v, rem_ttl - 1, u))
            else:
                suppressed += 1

    return {
        "reached_goal": goal in seen,
        "reached_nodes": list(seen),
        "transmissions": transmissions,
        "suppressed": suppressed,
        "min_hops_to_goal": seen.get(goal),
    }


def leaky_bucket(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    cap = max(0, int(params.get("capacity", 10)))
    rate = max(0, int(params.get("leak_rate", 3)))
    arrivals = [max(0, int(x)) for x in params.get("arrivals", [4, 7, 2, 5, 0, 8, 1])]
    level = 0
    total_arr = total_sent = total_drop = 0
    headers = ["Tick", "Incoming", "Accepted", "Dropped", "Leaked", "Level After"]
    rows: list[list] = []
    if not arrivals:
        rows.append([0, 0, 0, 0, 0, 0])
        rec.emit_table("leaky", "No arrivals to shape.", 1, headers, rows, active_cells=[(0, 5)])
    for t, inc in enumerate(arrivals, 1):
        rec.step()
        space = max(0, cap - level)
        accepted = min(inc, space)
        dropped = inc - accepted
        level += accepted
        leaked = min(level, rate)
        level -= leaked
        total_arr += inc
        total_sent += leaked
        total_drop += dropped
        rows.append([t, inc, accepted, dropped, leaked, level])
        rec.emit_table("leaky", f"t={t}: +{accepted} (-{dropped} drop), leaked {leaked}, level={level}.", 3, headers, rows, active_cells=[(len(rows) - 1, 3), (len(rows) - 1, 4)], writes=1)
    return {"total_arrived": total_arr, "total_sent": total_sent, "total_dropped": total_drop, "final_level": level}


def token_bucket(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    cap = max(0, int(params.get("capacity", 10)))
    rate = max(0, int(params.get("refill_rate", 3)))
    tokens = min(cap, max(0, int(params.get("initial_tokens", cap))))
    arrivals = [max(0, int(x)) for x in params.get("arrivals", [2, 6, 4, 8, 1, 5])]
    total_arr = total_sent = total_drop = 0
    headers = ["Tick", "Tokens Start", "Packet Size", "Status", "Tokens After"]
    rows: list[list] = []
    if not arrivals:
        rows.append([0, tokens, 0, "idle", tokens])
        rec.emit_table("token", "No packets to police.", 1, headers, rows, active_cells=[(0, 4)])
    for t, pkt in enumerate(arrivals, 1):
        rec.step()
        tokens = min(cap, tokens + rate)
        start_tok = tokens
        total_arr += pkt
        if tokens >= pkt:
            tokens -= pkt
            total_sent += pkt
            status = "sent"
        else:
            total_drop += pkt
            status = "dropped"
        rows.append([t, start_tok, pkt, status, tokens])
        rec.emit_table("token", f"t={t}: packet {pkt} -> {status} (tokens={tokens}).", 3, headers, rows, active_cells=[(len(rows) - 1, 3)], writes=1)
    return {"total_arrived": total_arr, "total_sent": total_sent, "total_dropped": total_drop, "final_tokens": tokens}


def _loss_counts(raw: object) -> dict[int, int]:
    counts: dict[int, int] = {}
    if isinstance(raw, list):
        for item in raw:
            k = int(item)
            counts[k] = counts.get(k, 0) + 1
    return counts


def stop_and_wait_arq(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    total = max(0, min(32, int(params.get("total_frames", 5))))
    lost_frames = _loss_counts(params.get("lost_frames", [2]))
    lost_acks = _loss_counts(params.get("lost_acks", [4]))
    delivered: list[int] = []
    transmissions = 0
    headers = ["Round", "Frame ID", "Seq (1-bit)", "Event", "Delivered"]
    rows: list[list] = []
    if total == 0:
        rows.append([0, "—", 0, "no frames", "[]"])
        rec.emit_table("saw_arq", "Zero frames requested.", 1, headers, rows, active_cells=[(0, 3)])
        return {"delivered": [], "transmissions": 0}
    rnd = 0
    for fid in range(total):
        seq = fid % 2
        while True:
            rec.step()
            rnd += 1
            transmissions += 1
            if lost_frames.get(fid, 0) > 0:
                lost_frames[fid] -= 1
                rows.append([rnd, fid, seq, "Frame lost -> timeout", str(delivered)])
                rec.emit_table("saw_arq", f"Frame {fid} (seq={seq}) lost; retrying.", 2, headers, rows, active_cells=[(len(rows) - 1, 3)], writes=1)
                continue
            if fid not in delivered:
                delivered.append(fid)
            if lost_acks.get(fid, 0) > 0:
                lost_acks[fid] -= 1
                rows.append([rnd, fid, seq, "ACK lost -> timeout (dup ignored)", str(delivered)])
                rec.emit_table("saw_arq", f"ACK for frame {fid} lost; sender retries.", 3, headers, rows, active_cells=[(len(rows) - 1, 3)], writes=1)
                continue
            rows.append([rnd, fid, seq, "ACK received", str(delivered)])
            rec.emit_table("saw_arq", f"Frame {fid} acknowledged.", 4, headers, rows, active_cells=[(len(rows) - 1, 4)], writes=1)
            break
    return {"delivered": delivered, "transmissions": transmissions}


def go_back_n_arq(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    total = max(0, min(32, int(params.get("total_frames", 7))))
    win = max(1, min(16, int(params.get("window_size", 4))))
    lost_frames = _loss_counts(params.get("lost_frames", [2, 5]))
    delivered: list[int] = []
    transmissions = 0
    base = 0
    rnd = 0
    headers = ["Round", "Window [base..end)", "Sent", "Event", "Next Expected"]
    rows: list[list] = []
    if total == 0:
        rows.append([0, "[]", "[]", "no frames", 0])
        rec.emit_table("gbn_arq", "Zero frames requested.", 1, headers, rows, active_cells=[(0, 3)])
        return {"delivered": [], "transmissions": 0}
    while base < total:
        rec.step()
        rnd += 1
        end = min(total, base + win)
        batch = list(range(base, end))
        transmissions += len(batch)
        first_lost = None
        for fid in batch:
            if lost_frames.get(fid, 0) > 0:
                lost_frames[fid] -= 1
                first_lost = fid
                break
            if fid == len(delivered):
                delivered.append(fid)
        if first_lost is None:
            base = end
            ev = f"Cumulative ACK {base}"
        else:
            base = first_lost
            ev = f"Frame {first_lost} lost -> Go-Back to {base}"
        rows.append([rnd, f"[{batch[0]}..{batch[-1]}]", str(batch), ev, len(delivered)])
        rec.emit_table("gbn_arq", ev, 3 if first_lost is not None else 2, headers, rows, active_cells=[(len(rows) - 1, 3)], writes=1)
    return {"delivered": delivered, "transmissions": transmissions}


def selective_repeat_arq(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    total = max(0, min(32, int(params.get("total_frames", 8))))
    win = max(1, min(16, int(params.get("window_size", 4))))
    lost_frames = _loss_counts(params.get("lost_frames", [2, 5]))
    acked: set[int] = set()
    delivered: list[int] = []
    transmissions = 0
    base = 0
    rnd = 0
    headers = ["Round", "Sent Frames", "Lost (NACK)", "Sender Base", "Delivered"]
    rows: list[list] = []
    if total == 0:
        rows.append([0, "[]", "[]", 0, "[]"])
        rec.emit_table("sr_arq", "Zero frames requested.", 1, headers, rows, active_cells=[(0, 3)])
        return {"delivered": [], "transmissions": 0}
    while base < total:
        rec.step()
        rnd += 1
        end = min(total, base + win)
        to_send = [fid for fid in range(base, end) if fid not in acked]
        transmissions += len(to_send)
        lost_now = []
        for fid in to_send:
            if lost_frames.get(fid, 0) > 0:
                lost_frames[fid] -= 1
                lost_now.append(fid)
            else:
                acked.add(fid)
        while base < total and base in acked:
            delivered.append(base)
            base += 1
        rows.append([rnd, str(to_send), str(lost_now), base, str(delivered)])
        rec.emit_table("sr_arq", f"SR round {rnd}: sent {to_send}, lost {lost_now}, base={base}.", 3, headers, rows, active_cells=[(len(rows) - 1, 2), (len(rows) - 1, 3)], writes=1)
    return {"delivered": delivered, "transmissions": transmissions}


def tcp_congestion_control(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    cwnd = max(1, int(params.get("initial_cwnd", 1)))
    ssthresh = max(2, int(params.get("initial_ssthresh", 8)))
    events = params.get(
        "events",
        ["ack", "ack", "ack", "ack", "ack", "triple_dup_ack", "ack", "ack", "timeout", "ack", "ack"],
    )
    headers = ["RTT", "Event", "Phase", "cwnd", "ssthresh"]
    rows: list[list] = [[0, "init", "Slow Start", cwnd, ssthresh]]
    history = [{"rtt": 0, "cwnd": cwnd, "ssthresh": ssthresh, "phase": "Slow Start"}]
    rec.emit_table("tcp_cc", f"Initial cwnd={cwnd}, ssthresh={ssthresh}.", 1, headers, rows, active_cells=[(0, 3), (0, 4)])
    for rtt, ev in enumerate(events, 1):
        rec.step()
        ev_s = str(ev).lower()
        if ev_s == "timeout":
            ssthresh = max(2, cwnd // 2)
            cwnd = 1
            phase = "Timeout -> Slow Start"
        elif ev_s in ("triple_dup_ack", "fast_retransmit", "dup_ack"):
            ssthresh = max(2, cwnd // 2)
            cwnd = max(1, min(cwnd, ssthresh))
            phase = "Fast Recovery -> CA"
        elif ev_s == "ack":
            if cwnd < ssthresh:
                cwnd = min(cwnd * 2, ssthresh)
                phase = "Slow Start"
            else:
                cwnd += 1
                phase = "Congestion Avoidance"
        else:
            raise ValueError(f"Unknown TCP congestion event {ev!r}; expected 'ack', 'triple_dup_ack', or 'timeout'.")
        rows.append([rtt, ev_s, phase, cwnd, ssthresh])
        history.append({"rtt": rtt, "cwnd": cwnd, "ssthresh": ssthresh, "phase": phase})
        rec.emit_table("tcp_cc", f"RTT {rtt} ({ev_s}): {phase}, cwnd={cwnd}, ssthresh={ssthresh}.", 3, headers, rows[-24:], active_cells=[(min(len(rows), 24) - 1, 3), (min(len(rows), 24) - 1, 4)], writes=1)
    return {"final_cwnd": cwnd, "final_ssthresh": ssthresh, "history": history}


def _to_bits(s: str) -> str:
    clean = s.strip()
    if clean and all(c in "01" for c in clean):
        return clean
    return "".join(f"{b:08b}" for b in s.encode("utf-8"))


def parity_check(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    bits = _to_bits(str(params.get("bits", "1011001"))) or "0"
    mode = str(params.get("mode", "even")).lower()
    if mode not in ("even", "odd"):
        raise ValueError(f"Parity mode must be 'even' or 'odd', got {mode!r}.")
    flip = params.get("flip_bit", 2)
    ones = bits.count("1")
    p_bit = str(ones % 2) if mode == "even" else str((ones + 1) % 2)
    codeword = bits + p_bit
    rx = list(codeword)
    flipped_idx = None
    if flip is not None and type(flip) is int and 0 <= flip < len(rx):
        rx[flip] = "1" if rx[flip] == "0" else "0"
        flipped_idx = flip
    rx_str = "".join(rx)
    rx_ones = rx_str.count("1")
    ok = (rx_ones % 2 == 0) if mode == "even" else (rx_ones % 2 == 1)
    headers = ["Stage", "Bitstring", "Ones Count", "Parity Valid?"]
    rows = [
        ["Original Data", bits, ones, "—"],
        [f"Codeword ({mode})", codeword, codeword.count("1"), True],
        [f"Received (flip={flipped_idx})", rx_str, rx_ones, ok],
    ]
    for idx in range(len(rows)):
        rec.step()
        rec.emit_table("parity", f"Parity stage {rows[idx][0]}.", idx + 1, headers, rows[: idx + 1], active_cells=[(idx, 3)], writes=1)
    return {"data": bits, "parity_bit": p_bit, "codeword": codeword, "received": rx_str, "error_detected": not ok}


def checksum_16bit(rec: Recorder, config: dict) -> dict:
    raw = config["text"].encode("utf-8")
    padded = raw + (b"\x00" if len(raw) % 2 == 1 else b"")
    words = [int.from_bytes(padded[i : i + 2], "big") for i in range(0, len(padded), 2)] or [0]
    acc = 0
    headers = ["Word #", "Hex (16-bit)", "Running Sum (with wrap)"]
    rows: list[list] = []
    for idx, w in enumerate(words):
        rec.step()
        acc += w
        acc = (acc & 0xFFFF) + (acc >> 16)
        acc = (acc & 0xFFFF) + (acc >> 16)
        rows.append([idx, f"0x{w:04X}", f"0x{acc:04X}"])
        rec.emit_table("checksum", f"Add word 0x{w:04X} -> sum 0x{acc:04X}.", 2, headers, rows, active_cells=[(len(rows) - 1, 2)], writes=1)
    checksum = (~acc) & 0xFFFF
    verify_sum = acc + checksum
    verify_sum = (verify_sum & 0xFFFF) + (verify_sum >> 16)
    verify_comp = (~verify_sum) & 0xFFFF
    rows.append(["Checksum", f"0x{checksum:04X}", f"Verify=~(sum+cs)=0x{verify_comp:04X}"])
    rec.emit_table("checksum", f"16-bit checksum=0x{checksum:04X}, verification=0x{verify_comp:04X}.", 4, headers, rows, active_cells=[(len(rows) - 1, 1), (len(rows) - 1, 2)], writes=1)
    return {"checksum": checksum, "checksum_hex": f"{checksum:04x}", "verify_complement": verify_comp, "words": words}


def _crc_mod2_div(dividend: str, divisor: str, rec: Recorder | None = None, rows: list[list] | None = None, headers: list[str] | None = None) -> str:
    k = len(divisor)
    buf = list(dividend)
    total_shifts = len(dividend) - k + 1
    emit_stride = 1 if total_shifts <= 32 else max(1, total_shifts // 24)
    for i in range(total_shifts):
        if rec is not None:
            rec.step()
        qbit = buf[i]
        if qbit == "1":
            for j in range(k):
                buf[i + j] = "0" if buf[i + j] == divisor[j] else "1"
        if rec is not None and rows is not None and headers is not None and (i % emit_stride == 0 or i == total_shifts - 1):
            rem_win = "".join(buf[i : i + k])
            buf_view = "".join(buf) if len(buf) <= 48 else f"...{''.join(buf[max(0, i - 6) : min(len(buf), i + k + 18)])}..."
            rows.append([i, qbit, rem_win, buf_view])
            vis = rows[-20:]
            rec.emit_table("crc", f"CRC shift {i}: quotient={qbit} ({'XOR divisor to clear leading 1-bit' if qbit == '1' else 'leading 0-bit so skip XOR'}).", 2, headers, vis, active_cells=[(len(vis) - 1, 2)], writes=1)
    return "".join(buf[-(k - 1) :]) if k > 1 else ""


def crc_remainder(rec: Recorder, config: dict) -> dict:
    raw_data = config["text"]
    raw_poly = config["pattern"].strip() or "1011"
    if not all(c in "01" for c in raw_poly) or "1" not in raw_poly:
        raise ValueError("CRC generator polynomial must be a non-zero binary bitstring (e.g. '1011').")
    poly = raw_poly[raw_poly.index("1") :]
    deg = len(poly) - 1
    if deg < 1:
        raise ValueError("CRC generator polynomial must have degree >= 1 (e.g. '1011', not single-bit '1').")
    data_bits = _to_bits(raw_data) or "0"
    padded = data_bits + ("0" * deg)
    headers = ["Shift", "Quotient Bit", "Window After XOR", "Full Buffer"]
    rows: list[list] = []
    rem = _crc_mod2_div(padded, poly, rec, rows, headers)
    codeword = data_bits + rem
    verify_rem = _crc_mod2_div(codeword, poly)
    if not rows:
        rows.append([0, "0", rem or "0", codeword])
        rec.emit_table("crc", f"CRC remainder={rem}.", 3, headers, rows, active_cells=[(0, 2)])
    return {
        "data_bits": data_bits,
        "polynomial": poly,
        "remainder": rem,
        "codeword": codeword,
        "verify_remainder": verify_rem,
    }


def hamming_code_7_4(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    data_str = str(params.get("data_bits", "1011")).strip()
    if len(data_str) != 4 or not all(c in "01" for c in data_str):
        raise ValueError("Hamming(7,4) requires 4 binary data bits (e.g. '1011').")
    err_pos = int(params.get("error_pos", 5))
    d1, d2, d3, d4 = (int(c) for c in data_str)
    p1 = d1 ^ d2 ^ d4
    p2 = d1 ^ d3 ^ d4
    p4 = d2 ^ d3 ^ d4
    cw = [p1, p2, d1, p4, d2, d3, d4]
    rx = cw.copy()
    if 1 <= err_pos <= 7:
        rx[err_pos - 1] ^= 1
    s1 = rx[0] ^ rx[2] ^ rx[4] ^ rx[6]
    s2 = rx[1] ^ rx[2] ^ rx[5] ^ rx[6]
    s4 = rx[3] ^ rx[4] ^ rx[5] ^ rx[6]
    syndrome = (s4 << 2) | (s2 << 1) | s1
    corrected = rx.copy()
    if syndrome != 0:
        corrected[syndrome - 1] ^= 1
    decoded = f"{corrected[2]}{corrected[4]}{corrected[5]}{corrected[6]}"
    headers = ["Stage", "b1(p1)", "b2(p2)", "b3(d1)", "b4(p4)", "b5(d2)", "b6(d3)", "b7(d4)", "Note"]
    rows: list[list] = []
    stages = [
        ("Encoded", cw, f"p1={p1}, p2={p2}, p4={p4}"),
        ("Received", rx, f"Injected flip at bit {err_pos}" if 1 <= err_pos <= 7 else "No error"),
        ("Corrected", corrected, f"Syndrome={syndrome} ({s4}{s2}{s1}) -> decoded={decoded}"),
    ]
    for idx, (label, vec, note) in enumerate(stages, 1):
        rec.step()
        rows.append([label, *vec, note])
        active = [(len(rows) - 1, syndrome)] if syndrome and idx >= 2 else [(len(rows) - 1, 8)]
        rec.emit_table("hamming", note, idx, headers, rows, active_cells=active, writes=1)
    return {
        "data_bits": data_str,
        "codeword": "".join(str(b) for b in cw),
        "received": "".join(str(b) for b in rx),
        "syndrome": syndrome,
        "corrected": "".join(str(b) for b in corrected),
        "decoded_data": decoded,
    }


# ---------------------------------------------------------------------------
# 3. String Matching (9)
# ---------------------------------------------------------------------------


def naive_string_match(rec: Recorder, config: dict) -> dict:
    text, pattern = config["text"], config["pattern"]
    n, m = len(text), len(pattern)
    matches: list[int] = []
    headers = ["Shift i", "Window", "Matched Chars", "Result"]
    rows: list[list] = []
    if m == 0 or m > n:
        rows.append([0, text, 0, "no match (empty/oversize pattern)"])
        rec.emit_table("naive_str", "Nothing to match.", 1, headers, rows, active_cells=[(0, 3)])
        return {"matches": matches, "count": 0}
    for i in range(n - m + 1):
        j = 0
        while j < m:
            rec.step()
            if rec.compare(text[i + j], pattern[j], (), 3) != 0:
                break
            j += 1
        ok = j == m
        if ok:
            matches.append(i)
        rows.append([i, text[i : i + m], j, "MATCH" if ok else f"mismatch@{j}"])
        rec.emit_table("naive_str", f"Shift {i}: {'MATCH' if ok else f'mismatch at {j}'}.", 4 if ok else 3, headers, rows, active_cells=[(len(rows) - 1, 3)], writes=1)
    return {"matches": matches, "count": len(matches)}


def kmp_matcher(rec: Recorder, config: dict) -> dict:
    text, pattern = config["text"], config["pattern"]
    n, m = len(text), len(pattern)
    if m == 0:
        rec.emit_table("kmp", "Empty pattern.", 1, ["Index", "Char", "q", "Event"], [[0, "—", 0, "empty pattern"]], active_cells=[(0, 3)])
        return {"matches": [], "lps": [], "count": 0}
    lps = [0] * m
    length = 0
    i = 1
    while i < m:
        rec.step()
        if rec.compare(pattern[i], pattern[length], (), 2) == 0:
            length += 1
            lps[i] = length
            i += 1
        elif length != 0:
            length = lps[length - 1]
        else:
            lps[i] = 0
            i += 1
    headers = ["TextIdx i", "Text[i]", "PatIdx q", "Action", "Matches"]
    rows: list[list] = [[0, text[0] if text else "—", 0, f"LPS={lps}", "[]"]]
    rec.emit_table("kmp", f"Built KMP LPS table: {lps}.", 2, headers, rows, active_cells=[(0, 3)])
    matches: list[int] = []
    ti = pj = 0
    while ti < n:
        rec.step()
        if rec.compare(text[ti], pattern[pj], (), 4) == 0:
            ti += 1
            pj += 1
            if pj == m:
                matches.append(ti - pj)
                rows.append([ti - 1, text[ti - 1], pj, f"MATCH @ {ti - pj}", str(matches)])
                rec.emit_table("kmp", f"Match found at index {ti - pj}.", 5, headers, rows, active_cells=[(len(rows) - 1, 3)], writes=1)
                pj = lps[pj - 1]
        elif pj != 0:
            pj = lps[pj - 1]
        else:
            ti += 1
    if len(rows) == 1:
        rows.append([n, "—", pj, "scan complete", str(matches)])
        rec.emit_table("kmp", "Scan complete.", 5, headers, rows, active_cells=[(len(rows) - 1, 3)])
    return {"matches": matches, "lps": lps, "count": len(matches)}


def rabin_karp(rec: Recorder, config: dict) -> dict:
    text, pattern = config["text"], config["pattern"]
    n, m = len(text), len(pattern)
    base, mod = 256, 101
    headers = ["Shift i", "Window", "Window Hash", "Pat Hash", "Status"]
    rows: list[list] = []
    if m == 0 or m > n:
        rows.append([0, text, 0, 0, "no match"])
        rec.emit_table("rk", "Empty or oversize pattern.", 1, headers, rows, active_cells=[(0, 4)])
        return {"matches": [], "spurious_hits": 0, "count": 0}
    h = pow(base, m - 1, mod)
    p_hash = t_hash = 0
    for i in range(m):
        rec.step()
        p_hash = (base * p_hash + ord(pattern[i])) % mod
        t_hash = (base * t_hash + ord(text[i])) % mod
    matches: list[int] = []
    spurious = 0
    for i in range(n - m + 1):
        rec.step()
        if p_hash == t_hash:
            if rec.compare(text[i : i + m], pattern, (), 4) == 0:
                matches.append(i)
                status = "EXACT MATCH"
            else:
                spurious += 1
                status = "spurious hit"
        else:
            status = "hash miss"
        rows.append([i, text[i : i + m], t_hash, p_hash, status])
        rec.emit_table("rk", f"Shift {i}: h={t_hash} vs p={p_hash} ({status}).", 4, headers, rows, active_cells=[(len(rows) - 1, 4)], writes=1)
        if i < n - m:
            t_hash = (base * (t_hash - ord(text[i]) * h) + ord(text[i + m])) % mod
    return {"matches": matches, "spurious_hits": spurious, "count": len(matches)}


def boyer_moore_bad_char(rec: Recorder, config: dict) -> dict:
    text, pattern = config["text"], config["pattern"]
    n, m = len(text), len(pattern)
    headers = ["Shift s", "Window", "Mismatch j", "Shift By", "Status"]
    rows: list[list] = []
    if m == 0 or m > n:
        rows.append([0, text, "—", 0, "no match"])
        rec.emit_table("bm", "Empty or oversize pattern.", 1, headers, rows, active_cells=[(0, 4)])
        return {"matches": [], "bad_char_table": {}, "shifts": 0, "count": 0}
    bad_char = {ch: idx for idx, ch in enumerate(pattern)}
    matches: list[int] = []
    shifts = 0
    s = 0
    while s <= n - m:
        j = m - 1
        while j >= 0:
            rec.step()
            if rec.compare(pattern[j], text[s + j], (), 3) != 0:
                break
            j -= 1
        if j < 0:
            matches.append(s)
            step_s = m - bad_char.get(text[s + m], -1) if s + m < n else 1
            rows.append([s, text[s : s + m], "all", step_s, "MATCH"])
            rec.emit_table("bm", f"Match at {s}; shift by {step_s}.", 4, headers, rows, active_cells=[(len(rows) - 1, 4)], writes=1)
        else:
            step_s = max(1, j - bad_char.get(text[s + j], -1))
            rows.append([s, text[s : s + m], j, step_s, f"mismatch '{text[s + j]}'"])
            rec.emit_table("bm", f"Mismatch at j={j}; bad-char shift {step_s}.", 5, headers, rows, active_cells=[(len(rows) - 1, 3)], writes=1)
        s += step_s
        shifts += 1
    return {"matches": matches, "bad_char_table": bad_char, "shifts": shifts, "count": len(matches)}


def z_algorithm(rec: Recorder, config: dict) -> dict:
    text, pattern = config["text"], config["pattern"]
    m, n = len(pattern), len(text)
    headers = ["Index k", "Char", "Z[k]", "[L, R]", "Match?"]
    rows: list[list] = []
    if m == 0 or m > n:
        rows.append([0, "—", 0, "[0, 0]", False])
        rec.emit_table("z_algo", "Empty or oversize pattern.", 1, headers, rows, active_cells=[(0, 2)])
        return {"matches": [], "z_array": [], "count": 0}
    # Use None sentinel so no text/pattern character can collide with separator
    combined: list[str | None] = [*pattern, None, *text]
    total = len(combined)
    z = [0] * total
    l_ptr = r_ptr = 0
    matches: list[int] = []
    for k in range(1, total):
        rec.step()
        if k <= r_ptr:
            z[k] = min(r_ptr - k + 1, z[k - l_ptr])
        while k + z[k] < total and combined[z[k]] is not None and combined[k + z[k]] is not None and rec.compare(combined[z[k]], combined[k + z[k]], (), 3) == 0:
            z[k] += 1
        if k + z[k] - 1 > r_ptr:
            l_ptr, r_ptr = k, k + z[k] - 1
        is_match = k > m and z[k] == m
        if is_match:
            matches.append(k - m - 1)
        if k > m or z[k] > 0:
            rows.append([k, combined[k] or "<SEP>", z[k], f"[{l_ptr}, {r_ptr}]", is_match])
            vis = rows[-24:]
            rec.emit_table("z_algo", f"Z[{k}]={z[k]} (Z-box [{l_ptr},{r_ptr}] reuses prefix match).", 4, headers, vis, active_cells=[(len(vis) - 1, 2)], writes=1)
    if not rows:
        rows.append([0, "—", 0, "[0, 0]", False])
        rec.emit_table("z_algo", "Z-array computed.", 4, headers, rows, active_cells=[(0, 2)])
    return {"matches": matches, "z_array": z, "count": len(matches)}


def aho_corasick(rec: Recorder, config: dict) -> dict:
    text = config["text"]
    raw_patterns = [p.strip() for p in config["pattern"].split(",") if p.strip()]
    trie: list[dict[str, int]] = [{}]
    fail: list[int] = [0]
    output: list[list[str]] = [[]]
    labels: list[str] = ["root(0)"]

    for pat in raw_patterns:
        cur = 0
        for ch in pat:
            rec.step()
            if ch not in trie[cur]:
                trie[cur][ch] = len(trie)
                trie.append({})
                fail.append(0)
                output.append([])
                labels.append(f"s{len(trie) - 1}:{ch}")
            cur = trie[cur][ch]
        if pat not in output[cur]:
            output[cur].append(pat)

    q: deque[int] = deque()
    for _ch, nxt in trie[0].items():
        fail[nxt] = 0
        q.append(nxt)
    while q:
        rec.step()
        r = q.popleft()
        for ch, u in trie[r].items():
            q.append(u)
            f = fail[r]
            while f and ch not in trie[f]:
                f = fail[f]
            fail[u] = trie[f].get(ch, 0)
            for out_p in output[fail[u]]:
                if out_p not in output[u]:
                    output[u].append(out_p)

    items = [{"id": idx, "label": labels[idx], "fail": fail[idx], "out": output[idx]} for idx in range(len(trie))]
    rec.emit_structure("ac_trie", f"Built Aho-Corasick automaton with {len(trie)} state(s).", 2, "aho_corasick", items, pointers={"state": 0, "patterns": raw_patterns}, active_indices=[0])

    matches_by_pat: dict[str, list[int]] = {p: [] for p in raw_patterns}
    all_matches: list[dict] = []
    state = 0
    for idx, ch in enumerate(text):
        rec.step()
        while state and ch not in trie[state]:
            state = fail[state]
        state = trie[state].get(ch, 0)
        for pat in output[state]:
            start = idx - len(pat) + 1
            matches_by_pat[pat].append(start)
            all_matches.append({"pattern": pat, "index": start, "end": idx})
        rec.emit_structure(
            "ac_scan",
            f"Text[{idx}]='{ch}' -> state {state}, hits={output[state]}.",
            4,
            "aho_corasick",
            items,
            pointers={"state": state, "text_idx": idx, "hits": output[state]},
            active_indices=[state],
            writes=1 if output[state] else 0,
        )
    return {"patterns": raw_patterns, "matches": matches_by_pat, "all_matches": all_matches, "states": len(trie)}


def manacher_palindrome(rec: Recorder, config: dict) -> dict:
    text = config["text"]
    headers = ["T-Index", "Token", "Radius P[i]", "Center C", "Right R", "Best Len"]
    rows: list[list] = []
    if not text:
        rows.append([0, "—", 0, 0, 0, 0])
        rec.emit_table("manacher", "Empty string has palindrome length 0.", 1, headers, rows, active_cells=[(0, 5)])
        return {"longest": "", "start": 0, "end": -1, "length": 0, "radii": []}
    # Unique sentinel markers avoiding collision with any string character
    tokens: list[str | None] = [None]
    for ch in text:
        tokens.append(ch)
        tokens.append(None)
    m = len(tokens)
    p = [0] * m
    c = r = best_i = best_len = 0
    for i in range(m):
        rec.step()
        mirror = 2 * c - i
        if i < r:
            p[i] = min(r - i, p[mirror])
        while (
            i + 1 + p[i] < m
            and i - 1 - p[i] >= 0
            and (tokens[i + 1 + p[i]] is None) == (tokens[i - 1 - p[i]] is None)
            and rec.compare(
                tokens[i + 1 + p[i]] if tokens[i + 1 + p[i]] is not None else "<SEP>",
                tokens[i - 1 - p[i]] if tokens[i - 1 - p[i]] is not None else "<SEP>",
                (),
                3,
            )
            == 0
        ):
            p[i] += 1
        if i + p[i] > r:
            c, r = i, i + p[i]
        if p[i] > best_len:
            best_len, best_i = p[i], i
        if tokens[i] is not None or p[i] > 0 or i == m - 1:
            rows.append([i, tokens[i] if tokens[i] is not None else "#", p[i], c, r, best_len])
            vis = rows[-24:]
            rec.emit_table("manacher", f"i={i}: P[i]={p[i]} (mirror reuse / expand around center C={c}, R={r}).", 4, headers, vis, active_cells=[(len(vis) - 1, 2)], writes=1)
    start = (best_i - best_len) // 2
    substr = text[start : start + best_len]
    return {"longest": substr, "start": start, "end": start + best_len - 1, "length": best_len, "radii": p}


def longest_common_prefix(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    if isinstance(params.get("words"), list):
        words = [str(w) for w in params["words"]]
    else:
        raw = config["text"].strip()
        pat = config["pattern"].strip()
        if "," in raw:
            words = [w.strip() for w in raw.split(",") if w.strip()]
        elif " " in raw:
            words = [w for w in raw.split() if w]
        elif raw and pat:
            words = [raw, pat]
        elif raw:
            words = [raw]
        else:
            words = []
    if not words:
        rec.emit_structure("lcp", "No words provided; LCP is empty.", 1, "lcp", [], pointers={"lcp": "", "length": 0}, active_indices=[])
        return {"words": [], "lcp": "", "length": 0}
    prefix = words[0]
    rec.emit_structure("lcp", f"Start LCP candidate='{prefix}'.", 1, "lcp", words, pointers={"prefix": prefix, "word_idx": 0}, active_indices=[0])
    for idx in range(1, len(words)):
        w = words[idx]
        while not w.startswith(prefix):
            rec.step()
            prefix = prefix[:-1]
            if not prefix:
                break
        rec.emit_structure(
            "lcp",
            f"Compare with '{w}' -> prefix='{prefix}'.",
            3,
            "lcp",
            words,
            pointers={"prefix": prefix, "word_idx": idx},
            active_indices=[idx],
            writes=1,
        )
    return {"words": words, "lcp": prefix, "length": len(prefix)}


def suffix_array_build(rec: Recorder, config: dict) -> dict:
    text = config["text"]
    pattern = config["pattern"]
    n = len(text)
    headers = ["SA[i]", "LCP[i]", "Suffix"]
    rows: list[list] = []
    if n == 0:
        rows.append(["—", 0, ""])
        rec.emit_table("suffix_array", "Empty text has empty suffix array.", 1, headers, rows, active_cells=[(0, 0)])
        return {"text": text, "suffix_array": [], "lcp_array": [], "suffixes": [], "pattern_matches": []}

    sa = list(range(n))
    rank = [ord(c) for c in text]
    k = 1
    while k < n:
        rec.step()
        sa.sort(key=lambda idx: (rank[idx], rank[idx + k] if idx + k < n else -1))
        tmp = [0] * n
        for i in range(1, n):
            a, b = sa[i - 1], sa[i]
            pair_a = (rank[a], rank[a + k] if a + k < n else -1)
            pair_b = (rank[b], rank[b + k] if b + k < n else -1)
            tmp[b] = tmp[a] + (1 if pair_a != pair_b else 0)
        rank = tmp
        k <<= 1
        if rank[sa[-1]] == n - 1:
            break

    # Kasai's LCP array
    lcp = [0] * n
    inv = [0] * n
    for i, s_idx in enumerate(sa):
        inv[s_idx] = i
    h = 0
    for i in range(n):
        rec.step()
        if inv[i] > 0:
            j = sa[inv[i] - 1]
            while i + h < n and j + h < n and text[i + h] == text[j + h]:
                h += 1
            lcp[inv[i]] = h
            if h > 0:
                h -= 1

    for pos, s_idx in enumerate(sa):
        rows.append([s_idx, lcp[pos], text[s_idx:]])
        rec.emit_table("suffix_array", f"SA[{pos}]={s_idx}, LCP={lcp[pos]}, suffix='{text[s_idx:]}'.", 3, headers, rows, active_cells=[(len(rows) - 1, 0), (len(rows) - 1, 1)], writes=1)

    pat_matches: list[int] = []
    if pattern:
        pat_matches = sorted(s_idx for s_idx in sa if text[s_idx : s_idx + len(pattern)] == pattern)
    return {
        "text": text,
        "suffix_array": sa,
        "lcp_array": lcp,
        "suffixes": [text[i:] for i in sa],
        "pattern_matches": pat_matches,
    }


# ---------------------------------------------------------------------------
# 4. OS, Geometry & Systems (25)
# ---------------------------------------------------------------------------


def _augmented_from_params(params: dict) -> list[list[float]]:
    mat = params.get("matrix", [[2, 1, -1], [-3, -1, 2], [-2, 1, 2]])
    rhs = params.get("rhs", [8, -11, -3])
    if not mat or not mat[0] or len(mat) != len(rhs):
        raise ValueError("Matrix must be non-empty and its row count must match RHS vector length.")
    cols = len(mat[0])
    if any(len(row) != cols for row in mat):
        raise ValueError("Matrix rows must all have uniform column width.")
    return [[float(v) for v in row] + [float(rhs[i])] for i, row in enumerate(mat)]


def gaussian_elimination(rec: Recorder, config: dict) -> dict:
    aug = _augmented_from_params(config["params"])
    n = len(aug)
    m = len(aug[0]) - 1
    max_entry = max((abs(aug[r][c]) for r in range(n) for c in range(m)), default=0.0)
    piv_tol = max(1e-30, max_entry * 1e-10)
    rhs_tol = max(1e-30, max(max_entry, max((abs(aug[r][m]) for r in range(n)), default=0.0)) * 1e-8)
    headers = [f"x{j}" for j in range(m)] + ["RHS"]
    rec.emit_table("gauss", "Initial augmented matrix [A | b].", 1, headers, [[round(v, 4) for v in r] for r in aug], active_cells=[])
    row_idx = 0
    piv_cols: list[int] = []
    for col in range(m):
        if row_idx >= n:
            break
        rec.step()
        piv = max(range(row_idx, n), key=lambda r: abs(aug[r][col]))
        if abs(aug[piv][col]) <= piv_tol:
            continue
        if piv != row_idx:
            aug[row_idx], aug[piv] = aug[piv], aug[row_idx]
        for r in range(row_idx + 1, n):
            factor = aug[r][col] / aug[row_idx][col]
            for c in range(col, m + 1):
                aug[r][c] -= factor * aug[row_idx][c]
        piv_cols.append(col)
        rec.emit_table("gauss", f"Eliminated column {col} below pivot row {row_idx}.", 3, headers, [[round(v, 4) for v in r] for r in aug], active_cells=[(row_idx, col)], writes=1)
        row_idx += 1

    for r in range(n):
        if all(abs(aug[r][c]) <= piv_tol for c in range(m)) and abs(aug[r][m]) > rhs_tol:
            return {"status": "inconsistent", "solution": None, "echelon": [[round(v, 6) for v in row] for row in aug]}
    if len(piv_cols) < m:
        return {"status": "singular", "solution": None, "echelon": [[round(v, 6) for v in row] for row in aug]}
    x_exact = [0.0] * m
    for i in range(m - 1, -1, -1):
        rec.step()
        s = aug[i][m] - sum(aug[i][j] * x_exact[j] for j in range(i + 1, m))
        x_exact[i] = s / aug[i][i]
    x = [round(v, 6) for v in x_exact]
    rec.emit_table("back_sub", f"Back-substitution solution: {x}.", 3, headers, [[round(v, 4) for v in r] for r in aug], active_cells=[(m - 1, m)], writes=1)
    return {"status": "unique", "solution": x, "echelon": [[round(v, 6) for v in row] for row in aug]}


def gauss_jordan(rec: Recorder, config: dict) -> dict:
    aug = _augmented_from_params(config["params"])
    n = len(aug)
    m = len(aug[0]) - 1
    max_entry = max((abs(aug[r][c]) for r in range(n) for c in range(m)), default=0.0)
    piv_tol = max(1e-30, max_entry * 1e-10)
    rhs_tol = max(1e-30, max(max_entry, max((abs(aug[r][m]) for r in range(n)), default=0.0)) * 1e-8)
    headers = [f"x{j}" for j in range(m)] + ["RHS"]
    rec.emit_table("gj", "Initial augmented matrix [A | b].", 1, headers, [[round(v, 4) for v in r] for r in aug], active_cells=[])
    row_idx = 0
    piv_cols: list[int] = []
    for col in range(m):
        if row_idx >= n:
            break
        rec.step()
        piv = max(range(row_idx, n), key=lambda r: abs(aug[r][col]))
        if abs(aug[piv][col]) <= piv_tol:
            continue
        aug[row_idx], aug[piv] = aug[piv], aug[row_idx]
        div = aug[row_idx][col]
        for c in range(col, m + 1):
            aug[row_idx][c] /= div
        for r in range(n):
            if r != row_idx and abs(aug[r][col]) > 0.0:
                factor = aug[r][col]
                for c in range(col, m + 1):
                    aug[r][c] -= factor * aug[row_idx][c]
        piv_cols.append(col)
        rec.emit_table("gj", f"Normalized pivot ({row_idx}, {col}) and cleared column.", 3, headers, [[round(v, 4) for v in r] for r in aug], active_cells=[(row_idx, col)], writes=1)
        row_idx += 1

    for r in range(n):
        if all(abs(aug[r][c]) <= piv_tol for c in range(m)) and abs(aug[r][m]) > rhs_tol:
            return {"status": "inconsistent", "solution": None, "rref": [[round(v, 6) for v in row] for row in aug]}
    if len(piv_cols) < m:
        return {"status": "singular", "solution": None, "rref": [[round(v, 6) for v in row] for row in aug]}
    sol = [round(aug[i][m], 6) for i in range(m)]
    return {"status": "unique", "solution": sol, "rref": [[round(v, 6) for v in row] for row in aug]}


def _cross(o: list[float], a: list[float], b: list[float]) -> float:
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def _dist2(a: list[float], b: list[float]) -> float:
    return (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2


def _points_bounds(pts: list[list[float]]) -> dict[str, float]:
    if not pts:
        return {"minX": 0.0, "maxX": 10.0, "minY": 0.0, "maxY": 10.0}
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return {"minX": min(xs), "maxX": max(xs), "minY": min(ys), "maxY": max(ys)}


def _unique_points(raw: list) -> list[list[float]]:
    seen: set[tuple[float, float]] = set()
    pts: list[list[float]] = []
    for pt in raw:
        x, y = float(pt[0]), float(pt[1])
        if (x, y) not in seen:
            seen.add((x, y))
            pts.append([x, y])
    return pts


def _rel_cross_eps(o: list[float], a: list[float], b: list[float]) -> float:
    return 1e-12 * max(_dist2(o, a), _dist2(o, b), _dist2(a, b), 1e-30)


def graham_scan(rec: Recorder, config: dict) -> dict:
    raw = config["params"].get("points", [[0, 3], [1, 1], [2, 2], [4, 4], [0, 0], [1, 2], [3, 1], [3, 3]])
    pts = _unique_points(raw)
    bounds = _points_bounds(pts)
    if len(pts) <= 1:
        rec.emit_structure("hull", "Trivial convex hull.", 1, "points", pts, active_indices=[0] if pts else [], extra={"hull": pts, "bounds": bounds})
        return {"hull": pts, "count": len(pts)}
    anchor = min(pts, key=lambda p: (p[1], p[0]))
    others = [p for p in pts if p != anchor]
    others.sort(key=lambda p: (math.atan2(p[1] - anchor[1], p[0] - anchor[0]), _dist2(anchor, p)))
    filtered: list[list[float]] = []
    for p in others:
        if filtered and abs(_cross(anchor, filtered[-1], p)) <= _rel_cross_eps(anchor, filtered[-1], p):
            if _dist2(anchor, p) >= _dist2(anchor, filtered[-1]):
                filtered[-1] = p
        else:
            filtered.append(p)
    hull: list[list[float]] = [anchor]
    idx_map = {tuple(p): i for i, p in enumerate(pts)}
    for p in filtered:
        rec.step()
        while len(hull) >= 2 and _cross(hull[-2], hull[-1], p) <= _rel_cross_eps(hull[-2], hull[-1], p):
            hull.pop()
        hull.append(p)
        rec.emit_structure(
            "hull_step",
            f"Hull stack size {len(hull)} after {p} (discards right turns to preserve convexity).",
            3,
            "points",
            pts,
            pointers={"hull_len": len(hull)},
            active_indices=[idx_map[tuple(p)]],
            extra={"hull": hull.copy(), "bounds": bounds},
            writes=1,
        )
    return {"hull": hull, "count": len(hull)}


def jarvis_march(rec: Recorder, config: dict) -> dict:
    raw = config["params"].get("points", [[0, 3], [1, 1], [2, 2], [4, 4], [0, 0], [1, 2], [3, 1], [3, 3]])
    pts = _unique_points(raw)
    bounds = _points_bounds(pts)
    if len(pts) <= 1:
        rec.emit_structure("hull", "Trivial convex hull.", 1, "points", pts, active_indices=[0] if pts else [], extra={"hull": pts, "bounds": bounds})
        return {"hull": pts, "count": len(pts)}
    start = min(pts, key=lambda p: (p[1], p[0]))
    hull: list[list[float]] = []
    cur = start
    idx_map = {tuple(p): i for i, p in enumerate(pts)}
    while True:
        rec.step()
        hull.append(cur)
        nxt = pts[0] if pts[0] != cur else pts[1]
        for cand in pts:
            if cand == cur:
                continue
            cr = _cross(cur, nxt, cand)
            eps = _rel_cross_eps(cur, nxt, cand)
            if cr < -eps or (abs(cr) <= eps and _dist2(cur, cand) > _dist2(cur, nxt)):
                nxt = cand
        rec.emit_structure(
            "hull_step",
            f"Gift-wrap from {cur} to {nxt} (most counter-clockwise outer vertex).",
            3,
            "points",
            pts,
            pointers={"hull_len": len(hull)},
            active_indices=[idx_map[tuple(cur)], idx_map[tuple(nxt)]],
            extra={"hull": hull.copy(), "bounds": bounds},
            writes=1,
        )
        cur = nxt
        if cur == start or len(hull) > len(pts):
            break
    return {"hull": hull, "count": len(hull)}


def line_segment_intersection(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    raw_params = config.get("raw_params") or {}
    segs = params.get("segments")
    has_explicit_pts = any(k in raw_params for k in ("p1", "q1", "p2", "q2"))
    if ("segments" in raw_params or not has_explicit_pts) and isinstance(segs, list) and len(segs) >= 2:
        p1, q1 = [float(segs[0][0][0]), float(segs[0][0][1])], [float(segs[0][1][0]), float(segs[0][1][1])]
        p2, q2 = [float(segs[1][0][0]), float(segs[1][0][1])], [float(segs[1][1][0]), float(segs[1][1][1])]
    else:
        p1 = [float(v) for v in params.get("p1", [1, 1])]
        q1 = [float(v) for v in params.get("q1", [6, 5])]
        p2 = [float(v) for v in params.get("p2", [1, 5])]
        q2 = [float(v) for v in params.get("q2", [6, 1])]

    def orient(a: list[float], b: list[float], c: list[float]) -> int:
        val = _cross(a, b, c)
        if abs(val) <= _rel_cross_eps(a, b, c):
            return 0
        return 1 if val > 0 else 2

    def on_seg(a: list[float], b: list[float], c: list[float]) -> bool:
        tol = 1e-12 * max(abs(a[0] - c[0]), abs(a[1] - c[1]), 1.0)
        return min(a[0], c[0]) - tol <= b[0] <= max(a[0], c[0]) + tol and min(a[1], c[1]) - tol <= b[1] <= max(a[1], c[1]) + tol

    rec.step()
    o1, o2 = orient(p1, q1, p2), orient(p1, q1, q2)
    o3, o4 = orient(p2, q2, p1), orient(p2, q2, q1)
    intersect = (o1 != o2 and o3 != o4) or (
        (o1 == 0 and on_seg(p1, p2, q1))
        or (o2 == 0 and on_seg(p1, q2, q1))
        or (o3 == 0 and on_seg(p2, p1, q2))
        or (o4 == 0 and on_seg(p2, q1, q2))
    )
    pt: list[float] | None = None
    denom = (p1[0] - q1[0]) * (p2[1] - q2[1]) - (p1[1] - q1[1]) * (p2[0] - q2[0])
    scale = max(_dist2(p1, q1), _dist2(p2, q2), 1e-30)
    if intersect and abs(denom) > 1e-12 * scale:
        t = ((p1[0] - p2[0]) * (p2[1] - q2[1]) - (p1[1] - p2[1]) * (p2[0] - q2[0])) / denom
        pt = [round(p1[0] + t * (q1[0] - p1[0]), 6), round(p1[1] + t * (q1[1] - p1[1]), 6)]
    items = [p1, q1, p2, q2] + ([pt] if pt else [])
    bounds = _points_bounds(items)
    rec.emit_structure(
        "geom_intersect",
        f"Segments {'intersect' if intersect else 'do not intersect'}" + (f" at {pt}." if pt else "."),
        3,
        "points",
        items,
        pointers={"intersect": intersect, "point": pt},
        active_indices=[4] if pt else ([0, 1, 2, 3] if intersect else []),
        extra={"hull": [], "bounds": bounds, "intersect": intersect, "point": pt},
        writes=1,
    )
    return {"intersect": intersect, "point": pt, "orientations": [o1, o2, o3, o4]}


def run_length_encoding(rec: Recorder, config: dict) -> dict:
    text = config["text"]
    headers = ["Run #", "Char", "Count", "Encoded Token"]
    rows: list[list] = []
    if not text:
        rows.append([0, "—", 0, ""])
        rec.emit_table("rle", "Empty input string.", 1, headers, rows, active_cells=[(0, 3)])
        return {"runs": [], "encoded": "", "decoded": ""}
    runs: list[list] = []
    i = 0
    while i < len(text):
        rec.step()
        ch = text[i]
        cnt = 1
        while i + cnt < len(text) and text[i + cnt] == ch:
            cnt += 1
        runs.append([ch, cnt])
        rows.append([len(runs), ch, cnt, f"{cnt}{ch}"])
        rec.emit_table("rle", f"Run '{ch}' x {cnt}.", 2, headers, rows, active_cells=[(len(rows) - 1, 3)], writes=1)
        i += cnt
    encoded = "".join(f"{cnt}{ch}" for ch, cnt in runs)
    decoded = "".join(ch * cnt for ch, cnt in runs)
    return {"runs": runs, "encoded": encoded, "decoded": decoded}


def lzw_compression(rec: Recorder, config: dict) -> dict:
    text = config["text"]
    headers = ["Step", "Current w", "Next k", "Emit Code", "New Dict Entry"]
    rows: list[list] = []
    raw = text.encode("utf-8")
    if not raw:
        rows.append([0, "", "", "—", "—"])
        rec.emit_table("lzw", "Empty input string.", 1, headers, rows, active_cells=[(0, 3)])
        return {"codes": [], "decoded": "", "input_bytes": 0, "code_count": 0, "dict_size": 256}
    dictionary: dict[bytes, int] = {bytes([i]): i for i in range(256)}
    next_code = 256
    w = b""
    codes: list[int] = []
    for idx, b in enumerate(raw):
        rec.step()
        k = bytes([b])
        wk = w + k
        if wk in dictionary:
            w = wk
        else:
            codes.append(dictionary[w])
            dictionary[wk] = next_code
            rows.append([idx, w.decode("utf-8", errors="replace"), k.decode("utf-8", errors="replace"), dictionary[w], f"{wk.decode('utf-8', errors='replace')}={next_code}"])
            next_code += 1
            rec.emit_table("lzw", f"Emit code {codes[-1]}; add '{wk!r}'->{next_code - 1}.", 3, headers, rows, active_cells=[(len(rows) - 1, 3)], writes=1)
            w = k
    if w:
        codes.append(dictionary[w])
        rows.append([len(raw), w.decode("utf-8", errors="replace"), "EOF", dictionary[w], "—"])
        rec.emit_table("lzw", f"Emit final code {codes[-1]}.", 4, headers, rows, active_cells=[(len(rows) - 1, 3)], writes=1)

    # Lossless LZW decode
    dec_dict: dict[int, bytes] = {i: bytes([i]) for i in range(256)}
    dec_next = 256
    prev = dec_dict[codes[0]]
    out = bytearray(prev)
    for code in codes[1:]:
        rec.step()
        if code in dec_dict:
            entry = dec_dict[code]
        elif code == dec_next:
            entry = prev + prev[:1]
        else:
            raise ValueError("Corrupt LZW code stream.")
        out.extend(entry)
        dec_dict[dec_next] = prev + entry[:1]
        dec_next += 1
        prev = entry
    return {
        "codes": codes,
        "decoded": bytes(out).decode("utf-8"),
        "input_bytes": len(raw),
        "code_count": len(codes),
        "dict_size": next_code,
    }


def conv_2d_filter(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    img = [[float(v) for v in row] for row in params.get("image", [[1, 2, 3, 0], [0, 1, 2, 3], [3, 0, 1, 2], [2, 3, 0, 1]])]
    ker = [[float(v) for v in row] for row in params.get("kernel", [[1, 0, -1], [1, 0, -1], [1, 0, -1]])]
    padding = str(params.get("padding", "valid")).lower()
    if not img or not ker or not img[0] or not ker[0]:
        raise ValueError("Image and kernel must be non-empty 2D matrices.")
    ih, iw = len(img), len(img[0])
    kh, kw = len(ker), len(ker[0])
    if ih > 32 or iw > 32 or kh > 16 or kw > 16 or any(len(r) != iw for r in img) or any(len(r) != kw for r in ker):
        raise ValueError("Conv2D image must be rectangular <= 32x32 and kernel <= 16x16.")
    if padding == "same":
        ph_top = (kh - 1) // 2
        ph_bot = (kh - 1) - ph_top
        pw_left = (kw - 1) // 2
        pw_right = (kw - 1) - pw_left
        padded = [[0.0] * (iw + pw_left + pw_right) for _ in range(ih + ph_top + ph_bot)]
        for r in range(ih):
            for c in range(iw):
                padded[r + ph_top][c + pw_left] = img[r][c]
        src = padded
    else:
        src = img
    sh, sw = len(src), len(src[0])
    oh, ow = sh - kh + 1, sw - kw + 1
    if oh <= 0 or ow <= 0:
        rec.emit_table("conv2d", "Kernel larger than image in valid mode.", 1, ["Info"], [["Kernel exceeds image"]], active_cells=[(0, 0)])
        return {"output": [], "padding": padding}
    out = [[0.0] * ow for _ in range(oh)]
    headers = [f"c{c}" for c in range(ow)]
    for r in range(oh):
        for c in range(ow):
            rec.step()
            acc = 0.0
            for kr in range(kh):
                for kc in range(kw):
                    acc += src[r + kr][c + kc] * ker[kr][kc]
            out[r][c] = round(acc, 6)
            rec.emit_table("conv2d", f"Output[{r}][{c}] = {out[r][c]}.", 3, headers, out, active_cells=[(r, c)], writes=1)
    return {"output": out, "padding": padding}


def newton_raphson(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    coeffs = [float(c) for c in params.get("coeffs", [1, 0, -2])]
    x = float(params.get("x0", 1.5))
    tol = float(params.get("tol", 1e-8))
    max_iter = max(1, min(100, int(params.get("max_iter", 25))))
    if not coeffs:
        raise ValueError("Polynomial coefficients list cannot be empty.")

    def eval_poly(val: float) -> tuple[float, float]:
        fx = 0.0
        dfx = 0.0
        for c in coeffs[:-1]:
            fx = fx * val + c
            dfx = dfx * val + fx
        fx = fx * val + coeffs[-1]
        return fx, dfx

    headers = ["Iter", "x_k", "f(x_k)", "f'(x_k)", "x_{k+1}", "|dx|"]
    rows: list[list] = []
    converged = False
    for it in range(1, max_iter + 1):
        rec.step()
        try:
            fx, dfx = eval_poly(x)
        except OverflowError:
            rows.append([it, str(x), "overflow", "overflow", str(x), "diverged"])
            rec.emit_table("newton", f"Newton iterate diverged at iteration {it}.", 3, headers, rows, active_cells=[(len(rows) - 1, 1)])
            break
        if not (math.isfinite(fx) and math.isfinite(dfx)):
            break
        if abs(dfx) < 1e-12:
            rows.append([it, round(x, 8), round(fx, 8), 0.0, round(x, 8), "zero_deriv"])
            rec.emit_table("newton", f"Derivative near zero at x={x:.6f}; stopped.", 3, headers, rows, active_cells=[(len(rows) - 1, 3)])
            break
        nxt = x - fx / dfx
        if not math.isfinite(nxt) or abs(nxt) > 1e15:
            break
        diff = abs(nxt - x)
        rows.append([it, round(x, 8), round(fx, 8), round(dfx, 8), round(nxt, 8), round(diff, 10)])
        rec.emit_table("newton", f"Iter {it}: x={nxt:.6f}, |dx|={diff:.2e}.", 4, headers, rows, active_cells=[(len(rows) - 1, 4)], writes=1)
        x = nxt
        try:
            fx_next, _ = eval_poly(x)
        except OverflowError:
            fx_next = float("inf")
        if diff <= tol and (math.isfinite(fx_next) and abs(fx_next) <= tol):
            converged = True
            break
        if math.isfinite(fx_next) and abs(fx_next) <= tol:
            converged = True
            break
    return {"root": round(x, 8), "converged": converged, "iterations": len(rows)}


def _normalize_processes(params: dict) -> list[dict]:
    raw = params.get(
        "processes",
        [
            {"pid": "P1", "arrival": 0, "burst": 5, "priority": 2},
            {"pid": "P2", "arrival": 1, "burst": 3, "priority": 1},
            {"pid": "P3", "arrival": 2, "burst": 8, "priority": 4},
            {"pid": "P4", "arrival": 3, "burst": 6, "priority": 3},
        ],
    )
    out = []
    for idx, p in enumerate(raw):
        out.append(
            {
                "pid": str(p.get("pid", f"P{idx + 1}")),
                "arrival": max(0, int(p.get("arrival", 0))),
                "burst": max(1, int(p.get("burst", 1))),
                "priority": int(p.get("priority", idx + 1)),
                "order": idx,
            }
        )
    return out


def _finalize_sched(rec: Recorder, kind: str, procs: list[dict], gantt: list[dict]) -> dict:
    n = len(procs)
    headers = ["PID", "Arrival", "Burst", "Completion", "Turnaround", "Waiting"]
    rows: list[list] = []
    for p in procs:
        tat = p["completion"] - p["arrival"]
        wt = tat - p["burst"]
        p["turnaround"] = tat
        p["waiting"] = wt
        rows.append([p["pid"], p["arrival"], p["burst"], p["completion"], tat, wt])
    if not rows:
        rows.append(["—", 0, 0, 0, 0, 0])
    rec.emit_table(kind, f"Schedule complete for {n} process(es).", 3, headers, rows, active_cells=[(len(rows) - 1, 5)], writes=1)
    avg_wt = round(sum(p["waiting"] for p in procs) / n, 4) if n else 0.0
    avg_tat = round(sum(p["turnaround"] for p in procs) / n, 4) if n else 0.0
    return {"processes": procs, "gantt": gantt, "avg_waiting": avg_wt, "avg_turnaround": avg_tat}


def cpu_fcfs(rec: Recorder, config: dict) -> dict:
    procs = sorted(_normalize_processes(config["params"]), key=lambda p: (p["arrival"], p["order"]))
    t = 0
    gantt: list[dict] = []
    headers = ["PID", "Start", "End", "Wait"]
    rows: list[list] = []
    for p in procs:
        rec.step()
        if t < p["arrival"]:
            t = p["arrival"]
        start = t
        t += p["burst"]
        p["completion"] = t
        gantt.append({"pid": p["pid"], "start": start, "end": t})
        rows.append([p["pid"], start, t, start - p["arrival"]])
        rec.emit_table("fcfs", f"Run {p['pid']} [{start}..{t}].", 2, headers, rows, active_cells=[(len(rows) - 1, 2)], writes=1)
    return _finalize_sched(rec, "fcfs", procs, gantt)


def cpu_sjf(rec: Recorder, config: dict) -> dict:
    procs = _normalize_processes(config["params"])
    preemptive = bool(config["params"].get("preemptive", False))
    n = len(procs)
    if not n:
        return _finalize_sched(rec, "sjf", [], [])
    rem = [p["burst"] for p in procs]
    done = 0
    t = 0
    gantt: list[dict] = []
    headers = ["Time", "PID", "Remaining", "Phase"]
    rows: list[list] = []
    while done < n:
        rec.step()
        ready = [i for i in range(n) if procs[i]["arrival"] <= t and rem[i] > 0]
        if not ready:
            t = min(procs[i]["arrival"] for i in range(n) if rem[i] > 0)
            continue
        idx = min(ready, key=lambda i: (rem[i], procs[i]["arrival"], procs[i]["order"]))
        if preemptive:
            start = t
            t += 1
            rem[idx] -= 1
            if gantt and gantt[-1]["pid"] == procs[idx]["pid"] and gantt[-1]["end"] == start:
                gantt[-1]["end"] = t
            else:
                gantt.append({"pid": procs[idx]["pid"], "start": start, "end": t})
            if rem[idx] == 0:
                procs[idx]["completion"] = t
                done += 1
        else:
            start = t
            t += rem[idx]
            rem[idx] = 0
            procs[idx]["completion"] = t
            done += 1
            gantt.append({"pid": procs[idx]["pid"], "start": start, "end": t})
        rows.append([t, procs[idx]["pid"], rem[idx], "SRTF" if preemptive else "SJF"])
        rec.emit_table("sjf", f"t={t}: {procs[idx]['pid']} remaining={rem[idx]}.", 3, headers, rows, active_cells=[(len(rows) - 1, 2)], writes=1)
    return _finalize_sched(rec, "sjf", procs, gantt)


def cpu_round_robin(rec: Recorder, config: dict) -> dict:
    procs = sorted(_normalize_processes(config["params"]), key=lambda p: (p["arrival"], p["order"]))
    quantum = max(1, int(config["params"].get("quantum", 2)))
    n = len(procs)
    if not n:
        return _finalize_sched(rec, "rr", [], [])
    rem = [p["burst"] for p in procs]
    q: deque[int] = deque()
    next_arr = 0
    t = procs[0]["arrival"]
    while next_arr < n and procs[next_arr]["arrival"] <= t:
        q.append(next_arr)
        next_arr += 1
    gantt: list[dict] = []
    headers = ["Slice", "PID", "Start", "End", "Remaining"]
    rows: list[list] = []
    while q or next_arr < n:
        rec.step()
        if not q:
            t = procs[next_arr]["arrival"]
            while next_arr < n and procs[next_arr]["arrival"] <= t:
                q.append(next_arr)
                next_arr += 1
        idx = q.popleft()
        run_for = min(quantum, rem[idx])
        start = t
        t += run_for
        rem[idx] -= run_for
        gantt.append({"pid": procs[idx]["pid"], "start": start, "end": t})
        while next_arr < n and procs[next_arr]["arrival"] <= t:
            q.append(next_arr)
            next_arr += 1
        if rem[idx] > 0:
            q.append(idx)
        else:
            procs[idx]["completion"] = t
        rows.append([len(gantt), procs[idx]["pid"], start, t, rem[idx]])
        rec.emit_table("rr", f"RR slice {procs[idx]['pid']} [{start}..{t}], rem={rem[idx]}.", 3, headers, rows, active_cells=[(len(rows) - 1, 4)], writes=1)
    return _finalize_sched(rec, "rr", procs, gantt)


def cpu_priority_sched(rec: Recorder, config: dict) -> dict:
    procs = _normalize_processes(config["params"])
    higher_better = bool(config["params"].get("higher_is_better", False))
    n = len(procs)
    if not n:
        return _finalize_sched(rec, "prio", [], [])
    done_flag = [False] * n
    done = 0
    t = 0
    gantt: list[dict] = []
    headers = ["PID", "Priority", "Start", "End"]
    rows: list[list] = []
    while done < n:
        rec.step()
        ready = [i for i in range(n) if not done_flag[i] and procs[i]["arrival"] <= t]
        if not ready:
            t = min(procs[i]["arrival"] for i in range(n) if not done_flag[i])
            continue
        idx = min(ready, key=lambda i: (-procs[i]["priority"] if higher_better else procs[i]["priority"], procs[i]["arrival"], procs[i]["order"]))
        start = t
        t += procs[idx]["burst"]
        procs[idx]["completion"] = t
        done_flag[idx] = True
        done += 1
        gantt.append({"pid": procs[idx]["pid"], "start": start, "end": t})
        rows.append([procs[idx]["pid"], procs[idx]["priority"], start, t])
        rec.emit_table("prio", f"Schedule {procs[idx]['pid']} (prio={procs[idx]['priority']}) [{start}..{t}].", 3, headers, rows, active_cells=[(len(rows) - 1, 1)], writes=1)
    return _finalize_sched(rec, "prio", procs, gantt)


def bankers_algorithm(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    alloc = [[int(v) for v in r] for r in params.get("allocation", [[0, 1, 0], [2, 0, 0], [3, 0, 2], [2, 1, 1], [0, 0, 2]])]
    max_need = [[int(v) for v in r] for r in params.get("max_need", [[7, 5, 3], [3, 2, 2], [9, 0, 2], [2, 2, 2], [4, 3, 3]])]
    avail = [int(v) for v in params.get("available", [3, 3, 2])]
    n = len(alloc)
    m = len(avail)
    if len(max_need) != n or any(len(r) != m for r in alloc) or any(len(r) != m for r in max_need):
        raise ValueError("Allocation, max_need, and available resource dimensions must match.")
    if any(v < 0 for row in alloc for v in row) or any(v < 0 for v in avail):
        raise ValueError("Allocation and available resource counts must be non-negative.")
    need = [[max_need[i][j] - alloc[i][j] for j in range(m)] for i in range(n)]
    if any(v < 0 for row in need for v in row):
        raise ValueError("Process allocation cannot exceed declared max_need.")
    work = avail.copy()
    finish = [False] * n
    safe_seq: list[str] = []
    headers = ["Step", "Process", "Need", "Work Before", "Work After"]
    rows: list[list] = []
    if n == 0:
        rec.emit_table("bankers", "Zero processes: system is trivially safe.", 1, headers, [[0, "None", "[]", str(work), str(work)]])
        return {"safe": True, "safe_sequence": [], "need": [], "final_work": work}
    while len(safe_seq) < n:
        rec.step()
        progressed = False
        for i in range(n):
            if not finish[i] and all(need[i][j] <= work[j] for j in range(m)):
                w_before = work.copy()
                for j in range(m):
                    work[j] += alloc[i][j]
                finish[i] = True
                pid = f"P{i}"
                safe_seq.append(pid)
                rows.append([len(safe_seq), pid, str(need[i]), str(w_before), str(work)])
                rec.emit_table("bankers", f"Grant {pid} because Need <= Work; freed resources raise Work to {work}.", 3, headers, rows[-24:], active_cells=[(min(len(rows), 24) - 1, 4)], writes=1)
                progressed = True
                break
        if not progressed:
            break
    safe = len(safe_seq) == n
    if not rows:
        rows.append([0, "None", str(need), str(work), "UNSAFE"])
        rec.emit_table("bankers", "Unsafe state: no process can finish.", 4, headers, rows, active_cells=[(0, 4)])
    elif not safe:
        rows.append(["HALT", "Deadlock Risk", "—", str(work), "UNSAFE"])
        rec.emit_table("bankers", f"Unsafe after {safe_seq}.", 4, headers, rows, active_cells=[(len(rows) - 1, 4)])
    return {"safe": safe, "safe_sequence": safe_seq, "need": need, "final_work": work}


def _page_replace(rec: Recorder, config: dict, policy: str) -> dict:
    params = config["params"]
    pages = [int(p) for p in params.get("pages", [7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2])]
    cap = int(params.get("frames", 3))
    if cap <= 0:
        raise ValueError("Page frame capacity must be >= 1.")
    frames: list[int] = []
    fifo_q: deque[int] = deque()
    last_used: dict[int, int] = {}
    loaded_at: dict[int, int] = {}
    faults = hits = 0
    headers = ["Step", "Page", "Status", "Evicted", "Frames"]
    rows: list[list] = []
    if not pages:
        rows.append([0, "—", "empty", "—", "[]"])
        rec.emit_table(f"page_{policy}", "Empty page reference string.", 1, headers, rows, active_cells=[(0, 4)])
        return {"faults": 0, "hits": 0, "hit_ratio": 0.0, "final_frames": []}
    for step_idx, page in enumerate(pages):
        rec.step()
        evicted: int | str = "—"
        if page in frames:
            hits += 1
            status = "HIT"
        else:
            faults += 1
            status = "FAULT"
            if len(frames) < cap:
                frames.append(page)
                fifo_q.append(page)
                loaded_at[page] = step_idx
            else:
                if policy == "fifo":
                    victim = fifo_q.popleft()
                    slot = frames.index(victim)
                    frames[slot] = page
                    fifo_q.append(page)
                elif policy == "lru":
                    victim = min(frames, key=lambda p: last_used[p])
                    slot = frames.index(victim)
                    frames[slot] = page
                else:  # optimal
                    def next_use(p: int, cur_idx: int = step_idx) -> tuple[int, int]:
                        for j in range(cur_idx + 1, len(pages)):
                            if pages[j] == p:
                                return (0, j)
                        return (1, -loaded_at.get(p, 0))

                    victim = max(frames, key=next_use)
                    slot = frames.index(victim)
                    frames[slot] = page
                loaded_at[page] = step_idx
                evicted = victim
        last_used[page] = step_idx
        rows.append([step_idx + 1, page, status, evicted, str(frames)])
        rec.emit_table(f"page_{policy}", f"Ref {page}: {status} -> frames={frames}.", 3, headers, rows, active_cells=[(len(rows) - 1, 2)], writes=1 if status == "FAULT" else 0)
    return {"faults": faults, "hits": hits, "hit_ratio": round(hits / len(pages), 4), "final_frames": frames}


def page_fifo(rec: Recorder, config: dict) -> dict:
    return _page_replace(rec, config, "fifo")


def page_lru(rec: Recorder, config: dict) -> dict:
    return _page_replace(rec, config, "lru")


def page_optimal(rec: Recorder, config: dict) -> dict:
    return _page_replace(rec, config, "optimal")


def _disk_trace(rec: Recorder, kind: str, head: int, order: list[int]) -> dict:
    headers = ["Step", "From", "To", "Seek Distance", "Total Movement"]
    rows: list[list] = []
    cur = head
    total = 0
    if not order:
        rows.append([0, head, head, 0, 0])
        rec.emit_table(kind, "No disk requests pending.", 1, headers, rows, active_cells=[(0, 4)])
        return {"head": head, "order": [], "total_movement": 0}
    for idx, nxt in enumerate(order, 1):
        rec.step()
        dist = abs(nxt - cur)
        total += dist
        rows.append([idx, cur, nxt, dist, total])
        rec.emit_table(kind, f"Seek {cur} -> {nxt} (dist={dist}, total={total}).", 3, headers, rows, active_cells=[(len(rows) - 1, 3), (len(rows) - 1, 4)], writes=1)
        cur = nxt
    return {"head": head, "order": order, "total_movement": total}


def _disk_params(params: dict) -> tuple[list[int], int, int]:
    reqs = [int(x) for x in params.get("requests", [98, 183, 37, 122, 14, 124, 65, 67])]
    head = int(params.get("head", 53))
    size = max(1, int(params.get("disk_size", 200)))
    if not (0 <= head < size) or any(not (0 <= r < size) for r in reqs):
        raise ValueError(f"Disk head and requests must lie within [0, {size - 1}].")
    return reqs, head, size


def disk_fcfs(rec: Recorder, config: dict) -> dict:
    reqs, head, _ = _disk_params(config["params"])
    return _disk_trace(rec, "disk_fcfs", head, reqs)


def disk_sstf(rec: Recorder, config: dict) -> dict:
    reqs, head, _ = _disk_params(config["params"])
    pending = reqs.copy()
    cur = head
    order: list[int] = []
    while pending:
        rec.step()
        best_i = min(range(len(pending)), key=lambda i: (abs(pending[i] - cur), i))
        nxt = pending.pop(best_i)
        order.append(nxt)
        cur = nxt
    return _disk_trace(rec, "disk_sstf", head, order)


def disk_scan(rec: Recorder, config: dict) -> dict:
    reqs, head, size = _disk_params(config["params"])
    direction = str(config["params"].get("direction", "left")).lower()
    at_head = [r for r in reqs if r == head]
    left = sorted(r for r in reqs if r < head)
    right = sorted(r for r in reqs if r > head)
    if direction == "right":
        order = at_head + right + ([size - 1] if left and (not right or right[-1] != size - 1) else []) + list(reversed(left))
    else:
        order = at_head + list(reversed(left)) + ([0] if right and (not left or left[0] != 0) else []) + right
    return _disk_trace(rec, "disk_scan", head, order)


def disk_cscan(rec: Recorder, config: dict) -> dict:
    reqs, head, size = _disk_params(config["params"])
    direction = str(config["params"].get("direction", "right")).lower()
    at_head = [r for r in reqs if r == head]
    left = sorted(r for r in reqs if r < head)
    right = sorted(r for r in reqs if r > head)
    if direction == "left":
        tail_left = [0] if right and (not left or left[0] != 0) else []
        head_right = [size - 1] if right and right[-1] != size - 1 else []
        order = at_head + list(reversed(left)) + tail_left + head_right + list(reversed(right))
    else:
        tail_right = [size - 1] if left and (not right or right[-1] != size - 1) else []
        head_left = [0] if left and left[0] != 0 else []
        order = at_head + right + tail_right + head_left + left
    return _disk_trace(rec, "disk_cscan", head, order)


# --- Compiler Design (Thompson NFA, Subset DFA, FIRST/FOLLOW, LL(1)) ---


_REGEX_CONCAT = ("concat",)


def _regex_to_postfix(regex: str) -> list[str | tuple[str]]:
    if not regex:
        return []
    # Insert internal concatenation tuple sentinel (never collides with any string character)
    out_tokens: list[str | tuple[str]] = []
    unary = {"*", "+", "?"}
    prev_can_end = False
    i = 0
    while i < len(regex):
        ch = regex[i]
        if ch == "\\" and i + 1 < len(regex):
            tok = "\\" + regex[i + 1]
            i += 2
            cur_can_start = True
            cur_can_end = True
        else:
            tok = ch
            i += 1
            cur_can_start = tok not in unary and tok not in ("|", ")")
            cur_can_end = tok not in ("|", "(")
        if prev_can_end and cur_can_start:
            out_tokens.append(_REGEX_CONCAT)
        out_tokens.append(tok)
        prev_can_end = cur_can_end

    prec: dict[str | tuple[str], int] = {"|": 1, _REGEX_CONCAT: 2, "*": 3, "+": 3, "?": 3}
    postfix: list[str | tuple[str]] = []
    ops: list[str | tuple[str]] = []
    for tok in out_tokens:
        if tok == "(":
            ops.append(tok)
        elif tok == ")":
            while ops and ops[-1] != "(":
                postfix.append(ops.pop())
            if not ops:
                raise ValueError("Unmatched ')' in regular expression.")
            ops.pop()
        elif tok in prec:
            while ops and ops[-1] != "(" and prec.get(ops[-1], 0) >= prec[tok]:
                postfix.append(ops.pop())
            ops.append(tok)
        else:
            postfix.append(tok)
    while ops:
        op = ops.pop()
        if op == "(":
            raise ValueError("Unmatched '(' in regular expression.")
        postfix.append(op)
    return postfix


def _build_thompson_nfa(regex: str) -> tuple[int, int, list[dict], set[str]]:
    postfix = _regex_to_postfix(regex)
    if not postfix:
        return 0, 1, [{"u": 0, "v": 1, "sym": "ε", "eps": True}], set()
    state_cnt = 0
    transitions: list[dict] = []
    alphabet: set[str] = set()

    def new_state() -> int:
        nonlocal state_cnt
        s = state_cnt
        state_cnt += 1
        return s

    stack: list[tuple[int, int]] = []
    for tok in postfix:
        if tok == _REGEX_CONCAT:
            if len(stack) < 2:
                raise ValueError(f"Invalid regular expression {regex!r}: missing concatenation operand.")
            s2, e2 = stack.pop()
            s1, e1 = stack.pop()
            transitions.append({"u": e1, "v": s2, "sym": "ε", "eps": True})
            stack.append((s1, e2))
        elif tok == "|":
            if len(stack) < 2:
                raise ValueError(f"Invalid regular expression {regex!r}: missing alternation operand.")
            s2, e2 = stack.pop()
            s1, e1 = stack.pop()
            ns, ne = new_state(), new_state()
            transitions.extend(
                [
                    {"u": ns, "v": s1, "sym": "ε", "eps": True},
                    {"u": ns, "v": s2, "sym": "ε", "eps": True},
                    {"u": e1, "v": ne, "sym": "ε", "eps": True},
                    {"u": e2, "v": ne, "sym": "ε", "eps": True},
                ]
            )
            stack.append((ns, ne))
        elif tok == "*":
            if not stack:
                raise ValueError(f"Invalid regular expression {regex!r}: '*' missing operand.")
            s1, e1 = stack.pop()
            ns, ne = new_state(), new_state()
            transitions.extend(
                [
                    {"u": ns, "v": s1, "sym": "ε", "eps": True},
                    {"u": ns, "v": ne, "sym": "ε", "eps": True},
                    {"u": e1, "v": s1, "sym": "ε", "eps": True},
                    {"u": e1, "v": ne, "sym": "ε", "eps": True},
                ]
            )
            stack.append((ns, ne))
        elif tok == "+":
            if not stack:
                raise ValueError(f"Invalid regular expression {regex!r}: '+' missing operand.")
            s1, e1 = stack.pop()
            ns, ne = new_state(), new_state()
            transitions.extend(
                [
                    {"u": ns, "v": s1, "sym": "ε", "eps": True},
                    {"u": e1, "v": s1, "sym": "ε", "eps": True},
                    {"u": e1, "v": ne, "sym": "ε", "eps": True},
                ]
            )
            stack.append((ns, ne))
        elif tok == "?":
            if not stack:
                raise ValueError(f"Invalid regular expression {regex!r}: '?' missing operand.")
            s1, e1 = stack.pop()
            ns, ne = new_state(), new_state()
            transitions.extend(
                [
                    {"u": ns, "v": s1, "sym": "ε", "eps": True},
                    {"u": ns, "v": ne, "sym": "ε", "eps": True},
                    {"u": e1, "v": ne, "sym": "ε", "eps": True},
                ]
            )
            stack.append((ns, ne))
        else:
            lit = tok.removeprefix("\\")
            s1, e1 = new_state(), new_state()
            transitions.append({"u": s1, "v": e1, "sym": lit, "eps": False})
            alphabet.add(lit)
            stack.append((s1, e1))
    if len(stack) != 1:
        raise ValueError("Invalid regular expression syntax.")
    start, accept = stack[0]
    return start, accept, transitions, alphabet


def _eps_closure(states: set[int], transitions: list[dict]) -> frozenset[int]:
    closure = set(states)
    q = deque(states)
    while q:
        u = q.popleft()
        for tr in transitions:
            if tr["u"] == u and tr.get("eps", tr["sym"] == "ε") and tr["v"] not in closure:
                closure.add(tr["v"])
                q.append(tr["v"])
    return frozenset(closure)


def _nfa_accepts(start: int, accept: int, transitions: list[dict], text: str) -> bool:
    cur = _eps_closure({start}, transitions)
    for ch in text:
        nxt = {tr["v"] for tr in transitions if tr["u"] in cur and not tr.get("eps", False) and tr["sym"] == ch}
        cur = _eps_closure(nxt, transitions)
    return accept in cur


def regex_thompson_nfa(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    regex = str(params.get("regex", "(a|b)*abb"))
    test_str = str(params.get("test_string", "aabb"))
    start, accept, transitions, _alphabet = _build_thompson_nfa(regex)
    all_states = sorted({start, accept} | {tr["u"] for tr in transitions} | {tr["v"] for tr in transitions})
    nodes = [f"q{s}" for s in all_states]
    edges = [{"u": f"q{tr['u']}", "v": f"q{tr['v']}", "label": tr["sym"]} for tr in transitions]

    cur = _eps_closure({start}, transitions)
    rec.emit_graph(
        "nfa_init",
        f"Thompson NFA built ({len(nodes)} states); initial ε-closure={[f'q{s}' for s in sorted(cur)]}.",
        2,
        nodes,
        edges,
        directed=True,
        weighted=False,
        active_nodes=[f"q{s}" for s in sorted(cur)],
        colors={f"q{accept}": 1, f"q{start}": 0},
        work_steps=len(transitions),
    )
    for ch in test_str:
        rec.step()
        nxt = {tr["v"] for tr in transitions if tr["u"] in cur and not tr.get("eps", False) and tr["sym"] == ch}
        cur = _eps_closure(nxt, transitions)
        rec.emit_graph(
            "nfa_step",
            f"Read '{ch}' -> active NFA states {[f'q{s}' for s in sorted(cur)]}.",
            3,
            nodes,
            edges,
            directed=True,
            weighted=False,
            active_nodes=[f"q{s}" for s in sorted(cur)],
            colors={f"q{accept}": 1},
            work_steps=1,
        )
    accepted = accept in cur
    return {
        "regex": regex,
        "test_string": test_str,
        "accepted": accepted,
        "start": f"q{start}",
        "accept": f"q{accept}",
        "state_count": len(nodes),
        "transition_count": len(edges),
    }


def nfa_to_dfa_subset(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    regex = str(params.get("regex", "(a|b)*abb"))
    test_str = str(params.get("test_string", "aabb"))
    start, accept, transitions, alphabet = _build_thompson_nfa(regex)
    sorted_alpha = sorted(alphabet)

    start_set = _eps_closure({start}, transitions)
    dfa_map: dict[frozenset[int], str] = {start_set: "D0"}
    dfa_sets: list[frozenset[int]] = [start_set]
    dfa_trans: dict[tuple[str, str], str] = {}
    dfa_edges: list[dict] = []
    accept_states: set[str] = set()
    q: deque[frozenset[int]] = deque([start_set])

    while q:
        rec.step()
        s_set = q.popleft()
        s_name = dfa_map[s_set]
        if accept in s_set:
            accept_states.add(s_name)
        for sym in sorted_alpha:
            move_set = {tr["v"] for tr in transitions if tr["u"] in s_set and not tr.get("eps", False) and tr["sym"] == sym}
            if not move_set:
                continue
            target_set = _eps_closure(move_set, transitions)
            if target_set not in dfa_map:
                if len(dfa_sets) >= 128:
                    raise ValueError("Subset construction exceeded 128 DFA states (exponential NFA state blowup).")
                t_name = f"D{len(dfa_sets)}"
                dfa_map[target_set] = t_name
                dfa_sets.append(target_set)
                q.append(target_set)
            else:
                t_name = dfa_map[target_set]
            dfa_trans[(s_name, sym)] = t_name
            dfa_edges.append({"u": s_name, "v": t_name, "label": sym})
        rec.emit_graph(
            "subset_step",
            f"Expanded DFA state {s_name} = {sorted(s_set)}.",
            3,
            [dfa_map[st] for st in dfa_sets],
            dfa_edges,
            directed=True,
            weighted=False,
            active_nodes=[s_name],
            visited_nodes=list(accept_states),
            colors={st: 1 for st in accept_states},
            work_steps=1,
        )

    cur_dfa: str | None = "D0"
    for ch in test_str:
        rec.step()
        cur_dfa = dfa_trans.get((cur_dfa, ch)) if cur_dfa is not None else None
        if cur_dfa is None:
            break
    accepted = cur_dfa in accept_states if cur_dfa is not None else False
    return {
        "regex": regex,
        "test_string": test_str,
        "accepted": accepted,
        "nfa_agrees": accepted == _nfa_accepts(start, accept, transitions, test_str),
        "dfa_states": {dfa_map[st]: sorted(st) for st in dfa_sets},
        "accept_states": sorted(accept_states),
        "transitions": [{"from": u, "sym": s, "to": v} for (u, s), v in sorted(dfa_trans.items())],
    }


_DEFAULT_GRAMMAR = {
    "start": "E",
    "productions": {
        "E": ["T E'"],
        "E'": ["+ T E'", "ε"],
        "T": ["F T'"],
        "T'": ["* F T'", "ε"],
        "F": ["( E )", "id"],
    },
}


def _compute_first_follow(grammar: dict) -> tuple[str, dict[str, list[list[str]]], dict[str, set[str]], dict[str, set[str]]]:
    raw_prods = grammar.get("productions", _DEFAULT_GRAMMAR["productions"])
    if not raw_prods:
        raise ValueError("Grammar productions cannot be empty.")
    prods: dict[str, list[list[str]]] = {}
    for nt, alts in raw_prods.items():
        parsed_alts: list[list[str]] = []
        for rhs in alts:
            if isinstance(rhs, str):
                toks = [t for t in rhs.split() if t]
                parsed_alts.append(toks or ["ε"])
            else:
                parsed_alts.append([str(sym) for sym in rhs] or ["ε"])
            if "$" in parsed_alts[-1]:
                raise ValueError("Reserved symbol '$' cannot appear inside grammar productions.")
        prods[str(nt)] = parsed_alts
    default_start = next(iter(prods))
    start = str(grammar.get("start") or default_start)
    if start not in prods:
        raise ValueError(f"Grammar start symbol {start!r} not found in productions.")
    non_terminals = set(prods)
    first: dict[str, set[str]] = {nt: set() for nt in non_terminals}

    def first_of_seq(seq: list[str]) -> set[str]:
        if not seq or seq == ["ε"]:
            return {"ε"}
        res: set[str] = set()
        for sym in seq:
            if sym == "ε":
                continue
            if sym not in non_terminals:
                res.add(sym)
                return res
            res |= first[sym] - {"ε"}
            if "ε" not in first[sym]:
                return res
        res.add("ε")
        return res

    changed = True
    while changed:
        changed = False
        for nt, alts in prods.items():
            for rhs in alts:
                f_rhs = first_of_seq(rhs)
                before = len(first[nt])
                first[nt] |= f_rhs
                if len(first[nt]) != before:
                    changed = True

    follow: dict[str, set[str]] = {nt: set() for nt in non_terminals}
    follow[start].add("$")
    changed = True
    while changed:
        changed = False
        for lhs, alts in prods.items():
            for rhs in alts:
                for idx, sym in enumerate(rhs):
                    if sym not in non_terminals:
                        continue
                    trailer = rhs[idx + 1 :]
                    f_trail = first_of_seq(trailer) if trailer else {"ε"}
                    before = len(follow[sym])
                    follow[sym] |= f_trail - {"ε"}
                    if "ε" in f_trail:
                        follow[sym] |= follow[lhs]
                    if len(follow[sym]) != before:
                        changed = True
    return start, prods, first, follow


def _extract_grammar_param(config: dict) -> dict:
    params = config["params"]
    raw = config.get("raw_params") or {}
    if isinstance(params.get("grammar"), dict):
        return params["grammar"]
    if "productions" in raw and isinstance(raw["productions"], dict):
        prods = raw["productions"]
        if not prods:
            raise ValueError("Grammar productions cannot be empty.")
        start = raw.get("start")
        if start is None or start not in prods:
            start = next(iter(prods))
        return {"start": start, "productions": prods}
    if isinstance(params.get("productions"), dict):
        prods = params["productions"]
        if not prods:
            raise ValueError("Grammar productions cannot be empty.")
        start = raw.get("start") if "productions" in raw else params.get("start")
        if start is None or start not in prods:
            start = next(iter(prods))
        return {"start": start, "productions": prods}
    return _DEFAULT_GRAMMAR


def first_follow_sets(rec: Recorder, config: dict) -> dict:
    grammar = _extract_grammar_param(config)
    start, prods, first, follow = _compute_first_follow(grammar)
    headers = ["Non-Terminal", "Productions", "FIRST", "FOLLOW"]
    rows: list[list] = []
    for nt in prods:
        rec.step()
        alts_str = " | ".join(" ".join(rhs) for rhs in prods[nt])
        rows.append([nt, alts_str, sorted(first[nt]), sorted(follow[nt])])
        rec.emit_table("first_follow", f"{nt}: FIRST={sorted(first[nt])}, FOLLOW={sorted(follow[nt])}.", 3, headers, rows, active_cells=[(len(rows) - 1, 2), (len(rows) - 1, 3)], writes=1)
    return {
        "start": start,
        "first": {nt: sorted(vals) for nt, vals in first.items()},
        "follow": {nt: sorted(vals) for nt, vals in follow.items()},
    }


def ll1_parse_table(rec: Recorder, config: dict) -> dict:
    params = config["params"]
    grammar = _extract_grammar_param(config)
    tokens = [str(t) for t in params.get("tokens", ["id", "+", "id", "*", "id"])]
    if "$" in tokens:
        raise ValueError("Token '$' is reserved as the LL(1) end-of-input marker.")
    start, prods, first, follow = _compute_first_follow(grammar)
    non_terminals = set(prods)

    def first_of_seq(seq: list[str]) -> set[str]:
        if not seq or seq == ["ε"]:
            return {"ε"}
        res: set[str] = set()
        for sym in seq:
            if sym == "ε":
                continue
            if sym not in non_terminals:
                res.add(sym)
                return res
            res |= first[sym] - {"ε"}
            if "ε" not in first[sym]:
                return res
        res.add("ε")
        return res

    table: dict[str, dict[str, list[str]]] = {nt: {} for nt in prods}
    conflicts: list[str] = []
    # Detect direct/indirect left recursion (fatal to LL(1) top-down predictive parsing even without alt ambiguity).
    for src_nt in prods:
        visited_lr: set[str] = set()
        stack_lr: list[str] = []
        for rhs in prods[src_nt]:
            for sym in rhs:
                if sym in non_terminals:
                    stack_lr.append(sym)
                    if "ε" not in first[sym]:
                        break
                elif sym != "ε":
                    break
        while stack_lr:
            cur_nt = stack_lr.pop()
            if cur_nt == src_nt:
                conflicts.append(f"Left recursion involving {src_nt}")
                break
            if cur_nt in visited_lr:
                continue
            visited_lr.add(cur_nt)
            for rhs in prods[cur_nt]:
                for sym in rhs:
                    if sym in non_terminals:
                        stack_lr.append(sym)
                        if "ε" not in first[sym]:
                            break
                    elif sym != "ε":
                        break
    for nt, alts in prods.items():
        for rhs in alts:
            rec.step()
            f_rhs = first_of_seq(rhs)
            for term in f_rhs - {"ε"}:
                if term in table[nt]:
                    conflicts.append(f"M[{nt}, {term}]")
                table[nt][term] = rhs
            if "ε" in f_rhs:
                for term in follow[nt]:
                    if term in table[nt]:
                        conflicts.append(f"M[{nt}, {term}]")
                    table[nt][term] = rhs

    # Predictive stack trace
    headers = ["Step", "Stack", "Remaining Input", "Action"]
    rows: list[list] = []
    stack = ["$", start]
    inp = [*tokens, "$"]
    ptr = 0
    accepted = False
    derivation: list[str] = []
    if conflicts:
        rows.append([0, str(stack), " ".join(inp), f"LL(1) conflict: {conflicts}"])
        rec.emit_table("ll1", "Grammar is not LL(1).", 2, headers, rows, active_cells=[(0, 3)])
    else:
        step_no = 0
        while stack:
            rec.step()
            step_no += 1
            top = stack[-1]
            look = inp[ptr] if ptr < len(inp) else "$"
            if top == "$" and look == "$":
                rows.append([step_no, str(stack), "$", "ACCEPT"])
                rec.emit_table("ll1", "LL(1) parse accepted.", 4, headers, rows, active_cells=[(len(rows) - 1, 3)], writes=1)
                accepted = True
                break
            if top not in non_terminals:
                if top == look:
                    stack.pop()
                    ptr += 1
                    rows.append([step_no, str(stack), " ".join(inp[ptr:]), f"Match '{look}'"])
                    rec.emit_table("ll1", f"Matched terminal '{look}'.", 3, headers, rows, active_cells=[(len(rows) - 1, 3)], writes=1)
                else:
                    rows.append([step_no, str(stack), " ".join(inp[ptr:]), f"Syntax Error: expected {top}, got {look}"])
                    rec.emit_table("ll1", f"Syntax error at '{look}'.", 4, headers, rows, active_cells=[(len(rows) - 1, 3)])
                    break
            else:
                prod = table[top].get(look)
                if prod is None:
                    rows.append([step_no, str(stack), " ".join(inp[ptr:]), f"No rule M[{top}, {look}]"])
                    rec.emit_table("ll1", f"Missing LL(1) entry M[{top}, {look}].", 4, headers, rows, active_cells=[(len(rows) - 1, 3)])
                    break
                stack.pop()
                if prod != ["ε"]:
                    stack.extend(reversed(prod))
                rule_str = f"{top} -> {' '.join(prod)}"
                derivation.append(rule_str)
                rows.append([step_no, str(stack), " ".join(inp[ptr:]), rule_str])
                rec.emit_table("ll1", f"Expand {rule_str}.", 3, headers, rows, active_cells=[(len(rows) - 1, 3)], writes=1)
    return {
        "is_ll1": not conflicts,
        "conflicts": conflicts,
        "table": {nt: {t: " ".join(r) for t, r in row.items()} for nt, row in table.items()},
        "accepted": accepted,
        "derivation": derivation,
    }


# ---------------------------------------------------------------------------
# Catalog & Runners Export (84 Algorithms)
# ---------------------------------------------------------------------------

_DEFAULT_GRAPH_ROUTING = {
    "nodes": ["R1", "R2", "R3", "R4", "R5"],
    "edges": [
        ["R1", "R2", 2],
        ["R1", "R3", 5],
        ["R2", "R3", 1],
        ["R2", "R4", 4],
        ["R3", "R4", 2],
        ["R3", "R5", 6],
        ["R4", "R5", 1],
    ],
    "directed": False,
    "start": "R1",
    "goal": "R5",
}

SEC_NET_CS_CATALOG: dict[str, Algorithm] = {
    # --- 5.1 CNS Lab Bitwise (4) ---
    "xor_with_0": _crypto(
        "XOR string with 0",
        "O(n)", "O(n)", "O(n)", "O(n)",
        "CNS Lab 1a: XOR each ASCII/UTF-8 byte with 0 (identity under XOR).",
        ("for each byte b in text:", "    emit b ^ 0x00 (unchanged)"),
        input_mode="text_pair",
        family="cns_bitwise",
        defaults={"text": "Hello World", "pattern": "0"},
        tags=("cns-lab", "bitwise", "xor"),
    ),
    "and_with_127": _crypto(
        "AND string with 127 (0x7F)",
        "O(n)", "O(n)", "O(n)", "O(n)",
        "CNS Lab 1b: Bitwise AND with 127 clears the high bit to mask 7-bit ASCII.",
        ("for each byte b in text:", "    emit b & 0x7F (7-bit ASCII mask)"),
        input_mode="text_pair",
        family="cns_bitwise",
        defaults={"text": "Hello World", "pattern": "127"},
        tags=("cns-lab", "bitwise", "and"),
    ),
    "xor_with_127": _crypto(
        "XOR string with 127 (0x7F)",
        "O(n)", "O(n)", "O(n)", "O(n)",
        "CNS Lab 1b: Bitwise XOR with 127 inverts the lower 7 bits (self-inverse involution).",
        ("for each byte b in text:", "    emit b ^ 0x7F"),
        input_mode="text_pair",
        family="cns_bitwise",
        defaults={"text": "Hello World", "pattern": "127"},
        tags=("cns-lab", "bitwise", "xor"),
    ),
    "bitwise_shift_mask": _crypto(
        "Bitwise shift & mask",
        "O(n)", "O(n)", "O(n)", "O(n)",
        "Demonstrates byte-level left/right shifts, circular rotations, and bit masking.",
        ("parse shift mode, amount, and 8-bit mask", "for each byte b in text:", "    apply shift/rotate and mask & 0xFF"),
        input_mode="text_pair",
        family="cns_bitwise",
        defaults={"text": "ALGO", "pattern": "<<1 & 0xFF"},
        tags=("cns-lab", "bitwise", "shift"),
    ),
    # --- 5.2 Classical Ciphers (8) ---
    "caesar_cipher": _crypto(
        "Caesar cipher",
        "O(n)", "O(n)", "O(n)", "O(n)",
        "Monoalphabetic shift cipher shifting A-Z by key k modulo 26.",
        ("parse shift k mod 26", "shift each letter by +k mod 26", "decrypt by -k mod 26 to verify"),
        input_mode="text_pair",
        family="classical_cipher",
        defaults={"text": "Hello, World!", "pattern": "3"},
        tags=("classical", "substitution"),
    ),
    "substitution_cipher": _crypto(
        "Monoalphabetic substitution cipher",
        "O(n)", "O(n)", "O(n)", "O(n)",
        "Maps A-Z onto a keyed 26-letter permutation alphabet.",
        ("construct 26-letter keyed permutation", "map each letter through substitution table", "invert table to verify decryption"),
        input_mode="text_pair",
        family="classical_cipher",
        defaults={"text": "SECURITYLAB", "pattern": "QWERTYUIOPASDFGHJKLZXCVBNM"},
        tags=("classical", "substitution"),
    ),
    "hill_cipher": _crypto(
        "Hill cipher (2x2 mod 26)",
        "O(n)", "O(n)", "O(n)", "O(n)",
        "Polygraphic linear algebra cipher multiplying 2-letter vectors by an invertible 2x2 matrix mod 26.",
        ("validate gcd(det(K), 26) == 1 and compute K^-1 mod 26", "pad digraphs with X if odd length", "multiply K * v mod 26 per digraph"),
        input_mode="text_pair",
        family="classical_cipher",
        defaults={"text": "HELP", "pattern": "3,3,2,5"},
        prerequisites=("Invertible 2x2 key matrix mod 26",),
        tags=("classical", "linear-algebra"),
    ),
    "vigenere_cipher": _crypto(
        "Vigenere cipher",
        "O(n)", "O(n)", "O(n)", "O(n)",
        "Polyalphabetic substitution cycling key letters across plaintext letters.",
        ("repeat alphabetic key over plaintext", "shift each letter by key_char - 'A' mod 26", "reverse shift to verify roundtrip"),
        input_mode="text_pair",
        family="classical_cipher",
        defaults={"text": "ATTACKATDAWN", "pattern": "LEMON"},
        tags=("classical", "polyalphabetic"),
    ),
    "playfair_cipher": _crypto(
        "Playfair digraph cipher",
        "O(n)", "O(n)", "O(n)", "O(n)",
        "5x5 I/J-merged key square encrypting letter pairs by row, column, or rectangle rules.",
        ("build 5x5 I/J-merged key square", "split digraphs inserting X on repeats", "apply row/column/rectangle shifts"),
        input_mode="text_pair",
        family="classical_cipher",
        defaults={"text": "HIDETHEGOLDINTHETREESTUMP", "pattern": "PLAYFAIREXAMPLE"},
        tags=("classical", "digraph"),
    ),
    "affine_cipher": _crypto(
        "Affine cipher",
        "O(n)", "O(n)", "O(n)", "O(n)",
        "Linear cipher E(x) = (a*x + b) mod 26 with gcd(a, 26) == 1.",
        ("verify gcd(a, 26) == 1 and compute a^-1 mod 26", "encrypt E(x) = (a*x + b) mod 26", "decrypt D(y) = a^-1*(y - b) mod 26"),
        input_mode="text_pair",
        family="classical_cipher",
        defaults={"text": "AFFINECIPHER", "pattern": "5,8"},
        prerequisites=("gcd(a, 26) == 1",),
        tags=("classical", "modular-arithmetic"),
    ),
    "rail_fence_cipher": _crypto(
        "Rail fence transposition",
        "O(n)", "O(n)", "O(n)", "O(n)",
        "Zig-zag transposition across k rails read off row by row.",
        ("parse number of rails k", "write characters in zig-zag across rails", "read rails top-to-bottom for ciphertext"),
        input_mode="text_pair",
        family="classical_cipher",
        defaults={"text": "WEAREDISCOVEREDFLEEATONCE", "pattern": "3"},
        tags=("classical", "transposition"),
    ),
    "columnar_transposition": _crypto(
        "Columnar transposition cipher",
        "O(n)", "O(n)", "O(n)", "O(n)",
        "Writes plaintext row-wise into keyword columns and reads columns in sorted key order.",
        ("rank keyword columns alphabetically", "fill grid row-by-row", "read columns in key rank order"),
        input_mode="text_pair",
        family="classical_cipher",
        defaults={"text": "WEAREDISCOVEREDFLEEATONCE", "pattern": "ZEBRAS"},
        tags=("classical", "transposition"),
    ),
    # --- 5.3 Symmetric Ciphers (6) ---
    "des_cipher": _crypto(
        "DES (64-bit FIPS 46-3)",
        "O(1)", "O(1)", "O(1)", "O(1)",
        "Canonical 16-round Feistel cipher with IP, 48-bit round subkeys, 8 S-boxes, P-box, and FP.",
        ("derive 16 48-bit subkeys via PC-1 and PC-2", "apply Initial Permutation IP -> L0, R0", "run 16 Feistel rounds with E, S-boxes, P", "swap L16/R16 and apply Inverse IP"),
        family="symmetric",
        defaults={"params": {"plaintext_hex": "0123456789abcdef", "key_hex": "133457799bbcdff1"}},
        tags=("feistel", "fips-46-3", "block-cipher"),
    ),
    "triple_des": _crypto(
        "Triple DES (3DES EDE)",
        "O(1)", "O(1)", "O(1)", "O(1)",
        "Applies DES Encrypt(K1) -> Decrypt(K2) -> Encrypt(K3) and verifies D(K1,E(K2,D(K3,C))).",
        ("split 192-bit key into K1, K2, K3", "compute E(K3, D(K2, E(K1, P)))", "verify roundtrip D(K1, E(K2, D(K3, C)))"),
        family="symmetric",
        defaults={"params": {"plaintext_hex": "0123456789abcdef", "key_hex": "133457799bbcdff10123456789abcdef133457799bbcdff1"}},
        tags=("feistel", "ede", "block-cipher"),
    ),
    "aes_rijndael": _crypto(
        "AES-128 (Rijndael FIPS 197)",
        "O(1)", "O(1)", "O(1)", "O(1)",
        "Full FIPS 197 AES-128: KeyExpansion, SubBytes, ShiftRows, MixColumns, AddRoundKey, and InvCipher.",
        ("expand 16-byte key to 11 round keys", "initial AddRoundKey (round 0)", "for rounds 1..9: SubBytes, ShiftRows, MixColumns, AddRoundKey", "round 10: SubBytes, ShiftRows, AddRoundKey"),
        family="symmetric",
        defaults={"params": {"plaintext_hex": "3243f6a8885a308d313198a2e0370734", "key_hex": "2b7e151628aed2a6abf7158809cf4f3c"}},
        tags=("aes", "fips-197", "spn"),
    ),
    "blowfish_cipher": _crypto(
        "Blowfish (64-bit Feistel)",
        "O(1)", "O(1)", "O(1)", "O(1)",
        "16-round Feistel cipher initializing P-array and S-boxes from fractional bits of pi.",
        ("initialize P[0..17] and S[0..3][0..255] from pi-3", "XOR key cyclically and self-encrypt zero block 521 times", "run 16 Feistel rounds with F(XL)"),
        family="symmetric",
        defaults={"params": {"plaintext_hex": "0000000000000000", "key_hex": "0000000000000000"}},
        tags=("feistel", "blowfish"),
    ),
    "rc4_stream": _crypto(
        "RC4 stream cipher (KSA + PRGA)",
        "O(n)", "O(n)", "O(n)", "O(1)",
        "Key-Scheduling Algorithm (KSA) + Pseudo-Random Generation Algorithm (PRGA) XOR stream.",
        ("init S = [0..255]", "KSA: permute S using key bytes", "for each plaintext byte:", "    PRGA: advance i, j, swap S[i], S[j], XOR byte"),
        input_mode="text_pair",
        family="symmetric",
        defaults={"text": "Plaintext", "pattern": "Key"},
        tags=("stream-cipher", "rc4"),
    ),
    "chacha20_quarter": _crypto(
        "ChaCha20 Quarter Round (RFC 8439)",
        "O(1)", "O(1)", "O(1)", "O(1)",
        "ARX (Add-Rotate-XOR) quarter-round transformation on four 32-bit state words.",
        ("load 4 32-bit words (a, b, c, d)", "a += b; d ^= a; d <<<= 16", "c += d; b ^= c; b <<<= 12", "a += b; d ^= a; d <<<= 8", "c += d; b ^= c; b <<<= 7"),
        family="symmetric",
        defaults={"params": {"state": ["0x11111111", "0x01020304", "0x9b8d6f43", "0x01234567"]}},
        tags=("arx", "rfc-8439", "chacha20"),
    ),
    # --- 5.4 Asymmetric & Signatures (5) ---
    "rsa_cipher": _crypto(
        "RSA cryptosystem",
        "O(log^3 n)", "O(log^3 n)", "O(log^3 n)", "O(log n)",
        "Textbook RSA key generation, modular exponentiation encryption, and private-key decryption.",
        ("compute n = p*q and phi = (p-1)*(q-1)", "choose e coprime to phi", "compute d = e^-1 mod phi", "encrypt c = m^e mod n", "decrypt m' = c^d mod n"),
        family="asymmetric",
        defaults={"params": {"p": 61, "q": 53, "e": 17, "message": 65}},
        tags=("public-key", "rsa"),
    ),
    "diffie_hellman": _crypto(
        "Diffie-Hellman key exchange",
        "O(log e)", "O(log e)", "O(log e)", "O(1)",
        "Two parties exchange public residues g^a mod p and g^b mod p to derive identical shared secret g^(ab) mod p.",
        ("Alice sends A = g^a mod p", "Bob sends B = g^b mod p", "Alice computes B^a mod p", "Bob computes A^b mod p"),
        family="asymmetric",
        defaults={"params": {"p": 23, "g": 5, "a": 6, "b": 15}},
        tags=("key-exchange", "discrete-log"),
    ),
    "elgamal_cipher": _crypto(
        "ElGamal encryption",
        "O(log p)", "O(log p)", "O(log p)", "O(1)",
        "Probabilistic public-key encryption over cyclic group Z_p*.",
        ("public key y = g^x mod p", "c1 = g^k mod p", "s = y^k mod p", "c2 = m * s mod p", "decrypt m' = c2 * (c1^x)^-1 mod p"),
        family="asymmetric",
        defaults={"params": {"p": 467, "g": 2, "x": 127, "k": 213, "message": 331}},
        tags=("public-key", "elgamal"),
    ),
    "dsa_signature": _crypto(
        "DSA digital signature",
        "O(log p)", "O(log p)", "O(log p)", "O(1)",
        "Digital Signature Algorithm signing SHA-256 digest and verifying (r, s) modulo subgroup prime q.",
        ("compute H(m) mod q and y = g^x mod p", "r = (g^k mod p) mod q", "s = k^-1 (H(m) + x*r) mod q", "w = s^-1 mod q", "u1 = H(m)*w, u2 = r*w mod q", "accept iff ((g^u1 * y^u2) mod p) mod q == r"),
        family="asymmetric",
        defaults={"params": {"p": 1019, "q": 509, "g": 4, "x": 123, "k": 77, "message": "ALGOTRACE"}},
        tags=("signature", "dsa"),
    ),
    "ecdh_toy": _crypto(
        "ECDH (toy prime-field curve)",
        "O(log k)", "O(log k)", "O(log k)", "O(1)",
        "Elliptic-curve Diffie-Hellman using double-and-add point arithmetic over y^2 = x^3 + ax + b (mod p).",
        ("verify G lies on y^2 = x^3 + ax + b (mod p)", "Alice computes Q_A = d_A * G", "Bob computes Q_B = d_B * G", "Alice computes S_A = d_A * Q_B", "Bob computes S_B = d_B * Q_A"),
        family="asymmetric",
        defaults={"params": {"p": 17, "a": 2, "b": 2, "G": [5, 1], "d_a": 3, "d_b": 7}},
        tags=("ecc", "ecdh", "key-exchange"),
    ),
    # --- 5.5 Hashing & MAC (5) ---
    "md5_hash": _crypto(
        "MD5 hash (RFC 1321)",
        "O(n)", "O(n)", "O(n)", "O(1)",
        "Pure Python RFC 1321 128-bit Merkle-Damgard digest tracing 64 F/G/H/I compression steps.",
        ("pad message with 0x80 and 64-bit little-endian length", "for each 512-bit block:", "    run 64 bitwise rounds (F, G, H, I)", "output little-endian (A, B, C, D)"),
        input_mode="text_pair",
        family="hash_mac",
        defaults={"text": "abc", "pattern": ""},
        tags=("hash", "rfc-1321", "md5"),
    ),
    "sha1_hash": _crypto(
        "SHA-1 hash (FIPS 180-4)",
        "O(n)", "O(n)", "O(n)", "O(1)",
        "Pure Python FIPS 180-4 160-bit hash with 80-word message schedule and compression rounds.",
        ("pad message with 0x80 and 64-bit big-endian length", "expand 16 words to W[0..79]", "run 80 compression rounds updating (a..e)", "output 160-bit digest"),
        input_mode="text_pair",
        family="hash_mac",
        defaults={"text": "abc", "pattern": ""},
        tags=("hash", "fips-180-4", "sha1"),
    ),
    "sha256_hash": _crypto(
        "SHA-256 hash (FIPS 180-4)",
        "O(n)", "O(n)", "O(n)", "O(1)",
        "Pure Python FIPS 180-4 256-bit digest tracing sigma/Sigma/Ch/Maj bitwise compression.",
        ("pad message with 0x80 and 64-bit big-endian length", "expand W[0..63] via sigma0, sigma1", "run 64 compression rounds over (a..h)", "output 256-bit digest"),
        input_mode="text_pair",
        family="hash_mac",
        defaults={"text": "abc", "pattern": ""},
        tags=("hash", "fips-180-4", "sha256"),
    ),
    "hmac_sha256": _crypto(
        "HMAC-SHA256 (RFC 4231)",
        "O(n)", "O(n)", "O(n)", "O(1)",
        "Keyed-hash MAC computing SHA256((K' ^ opad) || SHA256((K' ^ ipad) || msg)).",
        ("normalize key K' to 64 bytes", "inner = SHA256((K' ^ 0x36) || msg)", "outer = SHA256((K' ^ 0x5c) || inner)"),
        input_mode="text_pair",
        family="hash_mac",
        defaults={"text": "what do ya want for nothing?", "pattern": "Jefe"},
        tags=("mac", "hmac", "rfc-4231"),
    ),
    "pbkdf2_hmac": _crypto(
        "PBKDF2-HMAC-SHA256 (RFC 8018)",
        "O(c * n)", "O(c * n)", "O(c * n)", "O(1)",
        "Password-based key derivation chaining bounded HMAC-SHA256 iterations with XOR accumulation.",
        ("U_1 = HMAC(P, S || INT(i))", "for j = 2..c: U_j = HMAC(P, U_{j-1})", "T_i = U_1 ^ U_2 ^ ... ^ U_c"),
        input_mode="text_pair",
        family="hash_mac",
        defaults={"text": "password", "pattern": "salt", "params": {"iterations": 2, "dk_len": 32}},
        tags=("kdf", "pbkdf2", "rfc-8018"),
    ),
    # --- 5.7 Cryptographic Math (8) ---
    "euclidean_gcd": _crypto(
        "Euclidean GCD",
        "O(1)", "O(log min(a,b))", "O(log min(a,b))", "O(1)",
        "Repeatedly replaces (a, b) with (b, a mod b) until remainder is zero.",
        ("while b != 0:", "    q, r = divmod(a, b); a, b = b, r", "return a"),
        family="number_theory",
        defaults={"params": {"a": 252, "b": 105}},
        tags=("number-theory", "gcd"),
    ),
    "extended_euclidean": _crypto(
        "Extended Euclidean algorithm",
        "O(1)", "O(log min(a,b))", "O(log min(a,b))", "O(1)",
        "Computes gcd(a, b) and Bezout coefficients (x, y) satisfying a*x + b*y = gcd(a, b).",
        ("init r=(a,b), s=(1,0), t=(0,1)", "while r != 0:", "    q = old_r // r; update (r, s, t)", "return gcd, x, y"),
        family="number_theory",
        defaults={"params": {"a": 240, "b": 46}},
        tags=("number-theory", "bezout", "gcd"),
    ),
    "modular_exponentiation": _crypto(
        "Modular exponentiation",
        "O(log e)", "O(log e)", "O(log e)", "O(1)",
        "Binary square-and-multiply computing (base^exp) mod m in O(log exp) multiplications.",
        ("result = 1; base %= mod", "while exp > 0:", "    if exp & 1: result = (result * base) % mod", "    base = (base * base) % mod; exp >>= 1"),
        family="number_theory",
        defaults={"params": {"base": 7, "exp": 13, "mod": 11}},
        tags=("number-theory", "modular-arithmetic"),
    ),
    "modular_inverse": _crypto(
        "Modular multiplicative inverse",
        "O(log m)", "O(log m)", "O(log m)", "O(1)",
        "Finds x in [0, m-1] such that (a * x) mod m == 1 via Extended GCD, or null if gcd(a, m) != 1.",
        ("run Extended GCD on (a mod m, m)", "if gcd == 1: return s mod m", "else: return null (non-invertible)"),
        family="number_theory",
        defaults={"params": {"a": 17, "m": 43}},
        tags=("number-theory", "inverse"),
    ),
    "fermat_euler_totient": _crypto(
        "Euler's totient & Fermat-Euler theorem",
        "O(sqrt(n))", "O(sqrt(n))", "O(sqrt(n))", "O(1)",
        "Computes phi(n) via prime factorization and checks a^phi(n) ≡ 1 (mod n) for coprime a.",
        ("factorize n to find distinct primes p", "multiply phi by (1 - 1/p)", "verify a^phi(n) mod n == 1 when gcd(a,n) == 1"),
        family="number_theory",
        defaults={"params": {"a": 3, "n": 10}},
        tags=("number-theory", "totient", "euler"),
    ),
    "chinese_remainder": _crypto(
        "Chinese Remainder Theorem",
        "O(k log M)", "O(k log M)", "O(k log M)", "O(1)",
        "Solves simultaneous congruences x ≡ a_i (mod m_i) for pairwise coprime moduli.",
        ("verify moduli m_i are pairwise coprime; M = prod(m_i)", "for each (a_i, m_i):", "    M_i = M / m_i; y_i = M_i^-1 mod m_i", "sum a_i * M_i * y_i mod M"),
        family="number_theory",
        defaults={"params": {"remainders": [2, 3, 2], "moduli": [3, 5, 7]}},
        prerequisites=("Pairwise coprime positive moduli",),
        tags=("number-theory", "crt"),
    ),
    "sieve_eratosthenes": _crypto(
        "Sieve of Eratosthenes",
        "O(n log log n)", "O(n log log n)", "O(n log log n)", "O(n)",
        "Iteratively marks multiples of each discovered prime p starting from p^2.",
        ("mark 2..n initially prime", "for p = 2..isqrt(n):", "    if prime[p]: cross out multiples p^2, p^2+p, ...", "collect remaining primes"),
        family="number_theory",
        defaults={"params": {"n": 50}},
        tags=("primes", "sieve"),
    ),
    "sieve_atkin": _crypto(
        "Sieve of Atkin",
        "O(n)", "O(n)", "O(n)", "O(n)",
        "Modern prime sieve toggling mod-12 quadratic forms and eliminating prime squares.",
        ("init sieve[0..limit] = false", "flip candidates via 4x^2+y^2, 3x^2+y^2, 3x^2-y^2 mod 12", "include 2, 3 and clear multiples of r^2", "collect primes"),
        family="number_theory",
        defaults={"params": {"limit": 60}},
        tags=("primes", "sieve"),
    ),
    # --- 2. Computer Networks (14) ---
    "distance_vector_routing": _network(
        "Distance Vector routing (RIP / Bellman-Ford)",
        "O(VE)", "O(VE)", "O(VE)", "O(V^2)",
        "Distributed Bellman-Ford distance vector exchange converging on shortest hop/cost tables.",
        ("init DV[u][v] from direct neighbor link costs", "for each round up to |V|:", "    relax DV[u][d] via neighbor DV[nbr][d]"),
        input_mode="graph",
        view="graph",
        family="routing",
        defaults={"graph": _DEFAULT_GRAPH_ROUTING},
        tags=("routing", "bellman-ford", "rip"),
    ),
    "link_state_routing": _network(
        "Link-State routing (OSPF Dijkstra SPF)",
        "O((V+E) log V)", "O((V+E) log V)", "O((V+E) log V)", "O(V)",
        "Builds shortest-path tree from source router via Dijkstra SPF over flooded LSAs.",
        ("init dist[source]=0, others=inf", "pop minimum-cost router from priority queue", "relax neighbor costs and record next-hop"),
        input_mode="graph",
        view="graph",
        family="routing",
        defaults={"graph": _DEFAULT_GRAPH_ROUTING},
        prerequisites=("Non-negative link weights",),
        tags=("routing", "ospf", "dijkstra"),
    ),
    "path_vector_routing": _network(
        "Path Vector routing (BGP AS-path)",
        "O(VE)", "O(VE)", "O(VE)", "O(V^2)",
        "Advertises full AS-path lists and rejects routes containing the local AS to prevent loops.",
        ("originate [dest] from goal AS", "propagate path advertisements to peers", "drop advertisement if peer already in AS-path"),
        input_mode="graph",
        view="graph",
        family="routing",
        defaults={"graph": _DEFAULT_GRAPH_ROUTING},
        tags=("routing", "bgp", "loop-prevention"),
    ),
    "flooding_routing": _network(
        "Hop-limited flooding routing",
        "O(V+E)", "O(V+E)", "O(V+E)", "O(V)",
        "Forwards packets across non-incoming links while TTL > 0 and suppresses duplicates.",
        ("enqueue (source, ttl)", "pop node; if ttl > 0 forward to unseen neighbors", "suppress duplicate deliveries"),
        input_mode="graph",
        view="graph",
        family="routing",
        defaults={"graph": _DEFAULT_GRAPH_ROUTING, "params": {"ttl": 4}},
        tags=("routing", "flooding"),
    ),
    "leaky_bucket": _network(
        "Leaky Bucket traffic shaping",
        "O(n)", "O(n)", "O(n)", "O(1)",
        "Smooths bursty arrivals by capping bucket queue and draining at a constant leak rate.",
        ("accept arrivals up to bucket capacity; drop overflow", "leak min(level, leak_rate) per tick", "update bucket level"),
        family="traffic_arq",
        defaults={"params": {"capacity": 10, "leak_rate": 3, "arrivals": [4, 7, 2, 5, 0, 8, 1]}},
        tags=("qos", "traffic-shaping"),
    ),
    "token_bucket": _network(
        "Token Bucket traffic policing",
        "O(n)", "O(n)", "O(n)", "O(1)",
        "Allows bursts up to token capacity while replenishing tokens at refill_rate per tick.",
        ("refill tokens = min(capacity, tokens + refill_rate)", "if tokens >= packet: transmit and deduct tokens", "else: drop non-conformant packet"),
        family="traffic_arq",
        defaults={"params": {"capacity": 10, "refill_rate": 3, "arrivals": [2, 6, 4, 8, 1, 5]}},
        tags=("qos", "traffic-policing"),
    ),
    "stop_and_wait_arq": _network(
        "Stop-and-Wait ARQ",
        "O(n)", "O(n)", "O(n)", "O(1)",
        "Sends one frame with 1-bit alternating sequence number and waits for ACK before advancing.",
        ("for each frame with seq = id % 2:", "    retransmit on lost frame until received", "    retransmit on lost ACK (receiver deduplicates)", "    advance on valid ACK"),
        family="traffic_arq",
        defaults={"params": {"total_frames": 5, "lost_frames": [2], "lost_acks": [4]}},
        tags=("arq", "data-link"),
    ),
    "go_back_n_arq": _network(
        "Go-Back-N sliding window ARQ",
        "O(n)", "O(n)", "O(n*W)", "O(1)",
        "Pipelined ARQ discarding out-of-order frames and rewinding sender window on loss.",
        ("while base < total_frames:", "    send frames in [base, base+W)", "    deliver in-order prefix; go back to first lost frame"),
        family="traffic_arq",
        defaults={"params": {"total_frames": 7, "window_size": 4, "lost_frames": [2, 5]}},
        tags=("arq", "sliding-window"),
    ),
    "selective_repeat_arq": _network(
        "Selective Repeat ARQ",
        "O(n)", "O(n)", "O(n)", "O(W)",
        "Buffers out-of-order frames inside receiver window and retransmits only lost frames.",
        ("while base < total_frames:", "    send unacknowledged frames in window", "    buffer valid frames; advance base over contiguous ACKs"),
        family="traffic_arq",
        defaults={"params": {"total_frames": 8, "window_size": 4, "lost_frames": [2, 5]}},
        tags=("arq", "sliding-window"),
    ),
    "tcp_congestion_control": _network(
        "TCP congestion control (Slow Start & AIMD)",
        "O(n)", "O(n)", "O(n)", "O(n)",
        "Simulates Slow Start exponential growth, Congestion Avoidance AIMD, Fast Recovery, and Timeout.",
        ("init cwnd=1, ssthresh=8", "for each RTT event:", "    ACK -> double cwnd if < ssthresh else cwnd += 1", "    triple_dup_ack -> halve ssthresh, cwnd=ssthresh; timeout -> cwnd=1"),
        family="traffic_arq",
        defaults={"params": {"initial_cwnd": 1, "initial_ssthresh": 8, "events": ["ack", "ack", "ack", "ack", "ack", "triple_dup_ack", "ack", "ack", "timeout", "ack", "ack"]}},
        tags=("tcp", "aimd", "congestion"),
    ),
    "parity_check": _network(
        "Single-bit parity check",
        "O(n)", "O(n)", "O(n)", "O(n)",
        "Appends even or odd parity bit and verifies single-bit error detection.",
        ("count 1-bits to append even/odd parity bit", "simulate optional bit flip", "recount 1-bits to detect parity mismatch"),
        family="error_control",
        defaults={"params": {"bits": "1011001", "mode": "even", "flip_bit": 2}},
        tags=("error-detection", "parity"),
    ),
    "checksum_16bit": _network(
        "16-bit Internet checksum",
        "O(n)", "O(n)", "O(n)", "O(1)",
        "One's complement sum over 16-bit big-endian words with end-around carry and verification.",
        ("pad input to even byte count and split 16-bit words", "sum words with end-around carry", "invert bits for checksum", "verify ~(sum + checksum) == 0"),
        input_mode="text_pair",
        family="error_control",
        defaults={"text": "Hello World", "pattern": ""},
        tags=("error-detection", "checksum", "ip-tcp"),
    ),
    "crc_remainder": _network(
        "CRC polynomial division (GF(2))",
        "O(n*k)", "O(n*k)", "O(n*k)", "O(n)",
        "Computes modulo-2 polynomial remainder over GF(2) and verifies zero remainder on codeword.",
        ("append deg(G) zeros to data bits", "XOR generator polynomial at each 1-bit", "append remainder; verify receiver division gives all zeros"),
        input_mode="text_pair",
        family="error_control",
        defaults={"text": "11010011101100", "pattern": "1011"},
        tags=("error-detection", "crc"),
    ),
    "hamming_code_7_4": _network(
        "Hamming(7,4) SEC error correction",
        "O(1)", "O(1)", "O(1)", "O(1)",
        "Places 3 even parity bits at powers of 2 to detect and correct any single-bit error.",
        ("compute p1, p2, p4 at positions 1, 2, 4", "inject optional single-bit flip at error_pos", "compute syndrome s4s2s1 and flip bit if non-zero"),
        family="error_control",
        defaults={"params": {"data_bits": "1011", "error_pos": 5}},
        tags=("error-correction", "hamming"),
    ),
    # --- 3. String Matching (9) ---
    "naive_string_match": _string(
        "Naive string matching",
        "O(n)", "O(n*m)", "O(n*m)", "O(1)",
        "Checks every alignment i in [0, n-m] character by character.",
        ("if pattern empty or longer than text: return []", "for each shift i from 0 to n - m:", "    compare window text[i..i+m-1] with pattern", "    if all characters match: record index i"),
        defaults={"text": "ABABDABACDABABCABAB", "pattern": "ABABCABAB"},
        tags=("string-matching", "brute-force"),
    ),
    "kmp_matcher": _string(
        "Knuth-Morris-Pratt (KMP) matcher",
        "O(n+m)", "O(n+m)", "O(n+m)", "O(m)",
        "Precomputes Longest Proper Prefix-Suffix (LPS) table for zero-backtrack linear scanning.",
        ("if pattern empty: return []", "build LPS prefix-function array of length m", "scan text with index i and pattern index q:", "    on match advance both; if q == m record match", "    on mismatch fall back to LPS[q - 1]"),
        defaults={"text": "ABABDABACDABABCABAB", "pattern": "ABABCABAB"},
        tags=("string-matching", "kmp", "linear-time"),
    ),
    "rabin_karp": _string(
        "Rabin-Karp rolling hash matcher",
        "O(n+m)", "O(n+m)", "O(n*m)", "O(1)",
        "Uses base-256 mod-101 rolling hashes and verifies exact substring on hash hits.",
        ("if pattern empty or longer than text: return []", "compute initial pattern and window hashes mod 101", "for each alignment:", "    if hash matches: verify exact characters; roll hash"),
        defaults={"text": "ABABDABACDABABCABAB", "pattern": "ABABCABAB"},
        tags=("string-matching", "rolling-hash"),
    ),
    "boyer_moore_bad_char": _string(
        "Boyer-Moore (bad character rule)",
        "O(n/m)", "O(n)", "O(n*m)", "O(Sigma)",
        "Compares pattern right-to-left and jumps past mismatched characters using last-occurrence table.",
        ("if pattern empty or longer than text: return []", "build last-occurrence table for pattern", "scan pattern right-to-left at shift s", "if full match: record s and advance", "else shift by max(1, j - last_occ[bad_char])"),
        defaults={"text": "ABABDABACDABABCABAB", "pattern": "ABABCABAB"},
        tags=("string-matching", "boyer-moore"),
    ),
    "z_algorithm": _string(
        "Z-algorithm pattern matcher",
        "O(n+m)", "O(n+m)", "O(n+m)", "O(n+m)",
        "Maintains rightmost Z-box [L, R] over pattern + <SEP> + text to detect all exact matches.",
        ("if pattern empty or longer than text: return []", "concatenate pattern + unique sentinel + text", "compute Z[k] reusing Z-box [L, R] bounds", "any k > m with Z[k] == m yields match at k - m - 1"),
        defaults={"text": "ABABDABACDABABCABAB", "pattern": "ABABCABAB"},
        tags=("string-matching", "z-array", "linear-time"),
    ),
    "aho_corasick": _string(
        "Aho-Corasick multi-pattern automaton",
        "O(n + sum|P| + z)", "O(n + sum|P| + z)", "O(n + sum|P| + z)", "O(sum|P|)",
        "Constructs trie with BFS failure links and dictionary outputs for simultaneous multi-pattern matching.",
        ("insert comma-separated patterns into goto trie", "BFS to build failure links and merge outputs", "scan text following goto/fail transitions", "emit matched patterns at each state"),
        view="structure",
        defaults={"text": "ushers", "pattern": "he,she,his,hers"},
        tags=("multi-pattern", "automaton", "trie"),
    ),
    "manacher_palindrome": _string(
        "Manacher's longest palindrome",
        "O(n)", "O(n)", "O(n)", "O(n)",
        "Finds the longest palindromic substring in O(n) by mirroring palindrome radii around center C.",
        ("insert # separators around characters", "mirror radius P[i] across center C while i < R", "expand around i using character comparisons", "update C, R and track longest palindrome"),
        defaults={"text": "babad", "pattern": ""},
        tags=("palindrome", "linear-time"),
    ),
    "longest_common_prefix": _string(
        "Longest Common Prefix (LCP)",
        "O(S)", "O(S)", "O(S)", "O(1)",
        "Horizontal prefix-shrinking scan finding the longest common prefix across comma/space-separated words.",
        ("initialize prefix = first word", "for each subsequent word:", "    shrink prefix until word starts with prefix"),
        view="structure",
        defaults={"text": "flower,flow,flight", "pattern": ""},
        tags=("string", "prefix"),
    ),
    "suffix_array_build": _string(
        "Suffix array + Kasai LCP",
        "O(n log n)", "O(n log n)", "O(n log^2 n)", "O(n)",
        "Builds lexicographically sorted suffix indices by prefix doubling and computes Kasai LCP array.",
        ("rank suffixes by length 1, 2, 4, ... prefixes", "compute Kasai LCP array in O(n)", "record sorted suffix positions"),
        defaults={"text": "banana", "pattern": ""},
        tags=("suffix-array", "lcp", "indexing"),
    ),
    # --- 4. OS, Geometry & Systems (25) ---
    "gaussian_elimination": _os_geo(
        "Gaussian elimination",
        "O(n^3)", "O(n^3)", "O(n^3)", "O(n^2)",
        "Solves Ax = b via partial-pivoting forward elimination and back substitution.",
        ("augment [A | b]", "for each pivot column: swap max row and eliminate below", "back-substitute from bottom row up"),
        family="numerical",
        defaults={"params": {"matrix": [[2, 1, -1], [-3, -1, 2], [-2, 1, 2]], "rhs": [8, -11, -3]}},
        tags=("linear-algebra", "matrix"),
    ),
    "gauss_jordan": _os_geo(
        "Gauss-Jordan elimination (RREF)",
        "O(n^3)", "O(n^3)", "O(n^3)", "O(n^2)",
        "Reduces augmented matrix [A | b] to Reduced Row Echelon Form [I | x].",
        ("augment [A | b]", "scale each pivot row to 1", "eliminate both above and below pivot"),
        family="numerical",
        defaults={"params": {"matrix": [[2, 1, -1], [-3, -1, 2], [-2, 1, 2]], "rhs": [8, -11, -3]}},
        tags=("linear-algebra", "rref"),
    ),
    "graham_scan": _os_geo(
        "Graham scan convex hull",
        "O(n log n)", "O(n log n)", "O(n log n)", "O(n)",
        "Sorts points by polar angle around lowest (y, x) anchor and pops non-left turns.",
        ("pick lowest-y leftmost anchor", "sort remaining points by polar angle", "pop while orientation <= 0 (non-CCW); push point"),
        view="structure",
        family="geometry",
        defaults={"params": {"points": [[0, 3], [1, 1], [2, 2], [4, 4], [0, 0], [1, 2], [3, 1], [3, 3]]}},
        tags=("geometry", "convex-hull"),
    ),
    "jarvis_march": _os_geo(
        "Jarvis march (gift wrapping)",
        "O(nh)", "O(nh)", "O(n^2)", "O(h)",
        "Wraps convex hull starting from lowest (y, x) point by picking most clockwise/outermost next vertex.",
        ("start at lowest-y leftmost point", "select candidate making most CCW boundary turn", "repeat until returning to start"),
        view="structure",
        family="geometry",
        defaults={"params": {"points": [[0, 3], [1, 1], [2, 2], [4, 4], [0, 0], [1, 2], [3, 1], [3, 3]]}},
        tags=("geometry", "convex-hull"),
    ),
    "line_segment_intersection": _os_geo(
        "2D line segment intersection",
        "O(1)", "O(1)", "O(1)", "O(1)",
        "Tests segment intersection via triplet orientations, collinear bounding-box checks, and intersection point.",
        ("compute 4 triplet orientations (o1..o4)", "if general straddle (o1!=o2 and o3!=o4): intersect", "check collinear on-segment boundary cases"),
        view="structure",
        family="geometry",
        defaults={"params": {"segments": [[[1, 1], [6, 5]], [[1, 5], [6, 1]]]}},
        tags=("geometry", "orientation"),
    ),
    "run_length_encoding": _os_geo(
        "Run-Length Encoding (RLE)",
        "O(n)", "O(n)", "O(n)", "O(n)",
        "Compresses consecutive identical character runs and verifies exact lossless decoding.",
        ("scan input counting consecutive equal chars", "emit (char, count) token"),
        input_mode="text_pair",
        family="compression",
        defaults={"text": "AAAABBBCCDAA", "pattern": ""},
        tags=("compression", "lossless"),
    ),
    "lzw_compression": _os_geo(
        "LZW dictionary compression",
        "O(n)", "O(n)", "O(n)", "O(n)",
        "Builds dynamic phrase dictionary over 0..255 byte alphabet and verifies lossless LZW decompression.",
        ("init dictionary with 0..255 single-byte entries", "extend w while w+k in dictionary", "emit code(w), add w+k to dictionary, reset w=k", "decode stream to verify lossless roundtrip"),
        input_mode="text_pair",
        family="compression",
        defaults={"text": "TOBEORNOTTOBEORTOBEORNOT", "pattern": ""},
        tags=("compression", "lzw", "dictionary"),
    ),
    "conv_2d_filter": _os_geo(
        "2D convolution / spatial filter",
        "O(HW*kh*kw)", "O(HW*kh*kw)", "O(HW*kh*kw)", "O(HW)",
        "Slides 2D kernel over input matrix (valid or zero-padded same mode) computing dot products.",
        ("apply optional zero padding", "for each output coordinate (r, c):", "    accumulate element-wise kernel product"),
        family="numerical",
        defaults={"params": {"image": [[1, 2, 3, 0], [0, 1, 2, 3], [3, 0, 1, 2], [2, 3, 0, 1]], "kernel": [[1, 0, -1], [1, 0, -1], [1, 0, -1]], "padding": "valid"}},
        tags=("image-processing", "convolution"),
    ),
    "newton_raphson": _os_geo(
        "Newton-Raphson root finder",
        "O(k)", "O(k)", "O(k)", "O(1)",
        "Iteratively refines polynomial root via x_{k+1} = x_k - f(x_k) / f'(x_k) with zero-derivative guard.",
        ("evaluate f(x) and analytic derivative f'(x)", "if |f'(x)| < eps: stop safely", "x_next = x - f(x) / f'(x)", "stop when |dx| <= tol"),
        family="numerical",
        defaults={"params": {"coeffs": [1, 0, -2], "x0": 1.5, "tol": 1e-8}},
        tags=("optimization", "root-finding"),
    ),
    "cpu_fcfs": _os_geo(
        "CPU Scheduling · FCFS",
        "O(n log n)", "O(n log n)", "O(n log n)", "O(n)",
        "Non-preemptive First-Come First-Served CPU scheduler tracking completion, turnaround, and waiting times.",
        ("sort processes by arrival time", "dispatch next process (advance idle clock if needed)", "compute turnaround and waiting metrics"),
        family="os_scheduling",
        defaults={"params": {"processes": [{"pid": "P1", "arrival": 0, "burst": 5}, {"pid": "P2", "arrival": 1, "burst": 3}, {"pid": "P3", "arrival": 2, "burst": 8}, {"pid": "P4", "arrival": 3, "burst": 6}]}},
        tags=("os", "cpu-scheduling"),
    ),
    "cpu_sjf": _os_geo(
        "CPU Scheduling · SJF / SRTF",
        "O(n^2)", "O(n^2)", "O(n^2)", "O(n)",
        "Shortest Job First (non-preemptive default, or preemptive SRTF) minimizing average waiting time.",
        ("at current time select ready process with smallest remaining burst", "run to completion (SJF) or 1 tick (SRTF)", "compute turnaround and waiting metrics"),
        family="os_scheduling",
        defaults={"params": {"preemptive": False, "processes": [{"pid": "P1", "arrival": 0, "burst": 7}, {"pid": "P2", "arrival": 2, "burst": 4}, {"pid": "P3", "arrival": 4, "burst": 1}, {"pid": "P4", "arrival": 5, "burst": 4}]}},
        tags=("os", "cpu-scheduling", "sjf"),
    ),
    "cpu_round_robin": _os_geo(
        "CPU Scheduling · Round Robin",
        "O(n)", "O(n*B/q)", "O(n*B/q)", "O(n)",
        "Time-sliced FIFO ready queue with quantum q, enqueuing new arrivals before re-queuing preempted job.",
        ("enqueue arrivals <= t", "pop front process and run min(quantum, rem)", "enqueue arrivals up to t+slice, then re-enqueue if rem > 0"),
        family="os_scheduling",
        defaults={"params": {"quantum": 2, "processes": [{"pid": "P1", "arrival": 0, "burst": 5}, {"pid": "P2", "arrival": 1, "burst": 4}, {"pid": "P3", "arrival": 2, "burst": 2}]}},
        tags=("os", "cpu-scheduling", "round-robin"),
    ),
    "cpu_priority_sched": _os_geo(
        "CPU Scheduling · Priority",
        "O(n^2)", "O(n^2)", "O(n^2)", "O(n)",
        "Selects the highest-priority arrived process (lower numeric priority = higher urgency by default).",
        ("wait until at least one process has arrived", "pick ready process with highest priority", "run burst and record metrics"),
        family="os_scheduling",
        defaults={"params": {"higher_is_better": False, "processes": [{"pid": "P1", "arrival": 0, "burst": 4, "priority": 2}, {"pid": "P2", "arrival": 1, "burst": 3, "priority": 1}, {"pid": "P3", "arrival": 2, "burst": 5, "priority": 3}]}},
        tags=("os", "cpu-scheduling", "priority"),
    ),
    "bankers_algorithm": _os_geo(
        "Banker's deadlock avoidance algorithm",
        "O(n^2 * m)", "O(n^2 * m)", "O(n^2 * m)", "O(n * m)",
        "Checks resource safety by finding a safe execution sequence where Need[i] <= Work at every step.",
        ("compute Need = Max - Allocation", "work = Available; finish = [false]*n", "find unfinished P_i with Need[i] <= work; work += Allocation[i]", "safe iff all processes finish"),
        family="os_memory_disk",
        defaults={"params": {"allocation": [[0, 1, 0], [2, 0, 0], [3, 0, 2], [2, 1, 1], [0, 0, 2]], "max_need": [[7, 5, 3], [3, 2, 2], [9, 0, 2], [2, 2, 2], [4, 3, 3]], "available": [3, 3, 2]}},
        tags=("os", "deadlock", "bankers"),
    ),
    "page_fifo": _os_geo(
        "Page Replacement · FIFO",
        "O(n)", "O(n*f)", "O(n*f)", "O(f)",
        "Replaces the oldest resident page in memory on a page fault.",
        ("if page in frames: hit", "else if space < frames: append page", "else evict oldest loaded page (FIFO queue)"),
        family="os_memory_disk",
        defaults={"params": {"pages": [7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2, 1, 2, 0, 1, 7, 0, 1], "frames": 3}},
        tags=("os", "paging", "fifo"),
    ),
    "page_lru": _os_geo(
        "Page Replacement · LRU",
        "O(n)", "O(n*f)", "O(n*f)", "O(f)",
        "Replaces the page with the oldest last-reference timestamp on a page fault.",
        ("if page in frames: hit; update last_used", "else if space < frames: load page", "else evict frame with minimum last_used"),
        family="os_memory_disk",
        defaults={"params": {"pages": [7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2, 1, 2, 0, 1, 7, 0, 1], "frames": 3}},
        tags=("os", "paging", "lru"),
    ),
    "page_optimal": _os_geo(
        "Page Replacement · Optimal (Belady)",
        "O(n^2)", "O(n^2)", "O(n^2)", "O(f)",
        "Theoretical lower bound evicting the resident page unused for the longest time in the future.",
        ("if page in frames: hit", "else if space < frames: load page", "else evict frame with farthest next future reference"),
        family="os_memory_disk",
        defaults={"params": {"pages": [7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2, 1, 2, 0, 1, 7, 0, 1], "frames": 3}},
        tags=("os", "paging", "optimal"),
    ),
    "disk_fcfs": _os_geo(
        "Disk Scheduling · FCFS",
        "O(n)", "O(n)", "O(n)", "O(n)",
        "Services disk I/O cylinder requests strictly in arrival order.",
        ("start at initial head", "for each request r: seek |r - head|; head = r", "sum total head movement"),
        family="os_memory_disk",
        defaults={"params": {"requests": [98, 183, 37, 122, 14, 124, 65, 67], "head": 53, "disk_size": 200}},
        tags=("os", "disk-scheduling", "fcfs"),
    ),
    "disk_sstf": _os_geo(
        "Disk Scheduling · SSTF",
        "O(n^2)", "O(n^2)", "O(n^2)", "O(n)",
        "Shortest Seek Time First greedily selects the pending cylinder closest to current head.",
        ("while pending requests exist:", "    pick request minimizing |r - head|", "    move head and accumulate seek distance"),
        family="os_memory_disk",
        defaults={"params": {"requests": [98, 183, 37, 122, 14, 124, 65, 67], "head": 53, "disk_size": 200}},
        tags=("os", "disk-scheduling", "sstf"),
    ),
    "disk_scan": _os_geo(
        "Disk Scheduling · SCAN (Elevator)",
        "O(n log n)", "O(n log n)", "O(n log n)", "O(n)",
        "Sweeps head to track boundary in one direction before reversing to serve remaining cylinders.",
        ("split requests < head and >= head", "sweep in chosen direction to boundary if reversal needed", "reverse direction to serve remaining requests"),
        family="os_memory_disk",
        defaults={"params": {"requests": [98, 183, 37, 122, 14, 124, 65, 67], "head": 53, "disk_size": 200, "direction": "left"}},
        tags=("os", "disk-scheduling", "scan"),
    ),
    "disk_cscan": _os_geo(
        "Disk Scheduling · C-SCAN",
        "O(n log n)", "O(n log n)", "O(n log n)", "O(n)",
        "Circular SCAN sweeps to end boundary, wraps to opposite end, and continues in same direction.",
        ("serve requests in sweep direction up to disk boundary", "wrap from disk_size-1 to 0 (or 0 to disk_size-1)", "serve remaining requests in same sweep direction"),
        family="os_memory_disk",
        defaults={"params": {"requests": [98, 183, 37, 122, 14, 124, 65, 67], "head": 53, "disk_size": 200, "direction": "right"}},
        tags=("os", "disk-scheduling", "cscan"),
    ),
    "regex_thompson_nfa": _os_geo(
        "Thompson's Regex-to-NFA construction",
        "O(|R|)", "O(|R|)", "O(|R|)", "O(|R|)",
        "Compiles regular expression into an epsilon-NFA graph and simulates matching on test_string.",
        ("convert regex to postfix with explicit concatenation", "compose literal, union, concat, *, +, ? NFA fragments", "simulate epsilon-closures over test_string"),
        view="graph",
        family="compiler",
        defaults={"params": {"regex": "(a|b)*abb", "test_string": "aabb"}},
        tags=("compiler", "regex", "nfa"),
    ),
    "nfa_to_dfa_subset": _os_geo(
        "NFA-to-DFA Subset Construction",
        "O(|R|*2^|R|)", "O(states)", "O(2^|Q|)", "O(2^|Q|)",
        "Determinizes a Thompson epsilon-NFA via reachable epsilon-closure subset states.",
        ("start with D0 = eps_closure({q0})", "for each unmarked DFA subset S and input symbol a:", "    T = eps_closure(move(S, a))", "simulate DFA and verify agreement with NFA"),
        view="graph",
        family="compiler",
        defaults={"params": {"regex": "(a|b)*abb", "test_string": "aabb"}},
        tags=("compiler", "dfa", "subset-construction"),
    ),
    "first_follow_sets": _os_geo(
        "Compiler · FIRST & FOLLOW sets",
        "O(|G|^2)", "O(|G|^2)", "O(|G|^2)", "O(|G|)",
        "Computes fixed-point FIRST and FOLLOW sets for a context-free grammar.",
        ("init FIRST and FOLLOW[start] = {'$'}", "repeat FIRST propagation until fixed point", "repeat FOLLOW propagation across RHS tails until fixed point"),
        family="compiler",
        defaults={"params": _DEFAULT_GRAMMAR},
        tags=("compiler", "cfg", "parsing"),
    ),
    "ll1_parse_table": _os_geo(
        "Compiler · LL(1) parse table & trace",
        "O(|G|+|w|)", "O(|G|+|w|)", "O(|G|+|w|)", "O(|N|*|T|)",
        "Builds LL(1) predictive parsing table M[A, a], detects conflicts, and parses token stream.",
        ("compute FIRST and FOLLOW sets", "populate M[A, a] (and M[A, b] on eps in FIRST)", "detect multiple entries (LL(1) conflicts)", "drive stack predictive parser on input tokens"),
        family="compiler",
        defaults={"params": {**_DEFAULT_GRAMMAR, "tokens": ["id", "+", "id", "*", "id"]}},
        tags=("compiler", "ll1", "parsing"),
    ),
}

SEC_NET_CS_RUNNERS: dict[str, Callable] = {
    name: globals()[name] for name in SEC_NET_CS_CATALOG
}
