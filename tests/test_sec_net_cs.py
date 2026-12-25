"""Contract, NIST/RFC vector, and mathematical correctness tests for algotrace.sec_net_cs."""

from __future__ import annotations

import hashlib
import hmac as std_hmac
import math
import random
from pathlib import Path

import pytest

from algotrace.algorithms import CATALOG, RUNNERS, register_module, run_algorithm
from algotrace.core import validate_graph, validate_params, validate_text_pair
from algotrace.sec_net_cs import (
    CRYPTO_DISCLAIMER,
    SEC_NET_CS_CATALOG,
    SEC_NET_CS_RUNNERS,
)
from tests.contract_helpers import (
    assert_algorithm_contract,
    assert_pure_stdlib,
    assert_valid_run_result,
)

ROOT = Path(__file__).resolve().parents[1]

EXPECTED_CRYPTO_KEYS = {
    "xor_with_0",
    "and_with_127",
    "xor_with_127",
    "bitwise_shift_mask",
    "caesar_cipher",
    "substitution_cipher",
    "hill_cipher",
    "vigenere_cipher",
    "playfair_cipher",
    "affine_cipher",
    "rail_fence_cipher",
    "columnar_transposition",
    "des_cipher",
    "triple_des",
    "aes_rijndael",
    "blowfish_cipher",
    "rc4_stream",
    "chacha20_quarter",
    "rsa_cipher",
    "diffie_hellman",
    "elgamal_cipher",
    "dsa_signature",
    "ecdh_toy",
    "md5_hash",
    "sha1_hash",
    "sha256_hash",
    "hmac_sha256",
    "pbkdf2_hmac",
    "euclidean_gcd",
    "extended_euclidean",
    "modular_exponentiation",
    "modular_inverse",
    "fermat_euler_totient",
    "chinese_remainder",
    "sieve_eratosthenes",
    "sieve_atkin",
}

EXPECTED_NETWORK_KEYS = {
    "distance_vector_routing",
    "link_state_routing",
    "path_vector_routing",
    "flooding_routing",
    "leaky_bucket",
    "token_bucket",
    "stop_and_wait_arq",
    "go_back_n_arq",
    "selective_repeat_arq",
    "tcp_congestion_control",
    "parity_check",
    "checksum_16bit",
    "crc_remainder",
    "hamming_code_7_4",
}

EXPECTED_STRING_KEYS = {
    "naive_string_match",
    "kmp_matcher",
    "rabin_karp",
    "boyer_moore_bad_char",
    "z_algorithm",
    "aho_corasick",
    "manacher_palindrome",
    "longest_common_prefix",
    "suffix_array_build",
}

EXPECTED_OS_GEO_KEYS = {
    "gaussian_elimination",
    "gauss_jordan",
    "graham_scan",
    "jarvis_march",
    "line_segment_intersection",
    "run_length_encoding",
    "lzw_compression",
    "conv_2d_filter",
    "newton_raphson",
    "cpu_fcfs",
    "cpu_sjf",
    "cpu_round_robin",
    "cpu_priority_sched",
    "bankers_algorithm",
    "page_fifo",
    "page_lru",
    "page_optimal",
    "disk_fcfs",
    "disk_sstf",
    "disk_scan",
    "disk_cscan",
    "regex_thompson_nfa",
    "nfa_to_dfa_subset",
    "first_follow_sets",
    "ll1_parse_table",
}

ALL_EXPECTED_KEYS = EXPECTED_CRYPTO_KEYS | EXPECTED_NETWORK_KEYS | EXPECTED_STRING_KEYS | EXPECTED_OS_GEO_KEYS


@pytest.fixture(scope="module", autouse=True)
def register_sec_net_cs_temporarily():
    """Register sec_net_cs into global CATALOG/RUNNERS if not already wired, restoring on teardown."""
    added = [k for k in SEC_NET_CS_CATALOG if k not in CATALOG]
    if added:
        sub_cat = {k: SEC_NET_CS_CATALOG[k] for k in added}
        sub_run = {k: SEC_NET_CS_RUNNERS[k] for k in added}
        register_module(sub_cat, sub_run)
    try:
        yield
    finally:
        for k in added:
            CATALOG.pop(k, None)
            RUNNERS.pop(k, None)


def test_catalog_completeness_pure_stdlib_and_disclaimers():
    assert_pure_stdlib(ROOT / "algotrace")
    assert set(SEC_NET_CS_CATALOG) == set(SEC_NET_CS_RUNNERS)
    assert set(SEC_NET_CS_CATALOG) == ALL_EXPECTED_KEYS
    assert len(SEC_NET_CS_CATALOG) == 84

    cat_counts = {
        cat: sum(1 for spec in SEC_NET_CS_CATALOG.values() if spec.category == cat)
        for cat in ("crypto_math", "network", "string", "os_geometry")
    }
    assert cat_counts == {"crypto_math": 36, "network": 14, "string": 9, "os_geometry": 25}

    for key, spec in SEC_NET_CS_CATALOG.items():
        assert_algorithm_contract(key, spec)
        if spec.category == "crypto_math":
            assert spec.educational_disclaimer == CRYPTO_DISCLAIMER
        defaults = spec.defaults or {}
        if spec.input_mode == "graph":
            validate_graph(defaults.get("graph", {"nodes": [], "edges": []}))
        elif spec.input_mode == "text_pair":
            validate_text_pair(defaults.get("text", ""), defaults.get("pattern", ""))
        if "params" in defaults:
            validate_params(defaults["params"])


@pytest.mark.parametrize("key", sorted(ALL_EXPECTED_KEYS))
def test_smoke_run_all_84_algorithms_default_and_noisy_values(key: str):
    spec = SEC_NET_CS_CATALOG[key]
    res_default = assert_valid_run_result(key, spec, trace_limit=80)
    assert res_default["events"][-1]["kind"] == "complete"
    res_noisy = assert_valid_run_result(key, spec, values=[3, -1, 2, 3, 0], target=3, trace_limit=80)
    assert res_noisy["events"][-1]["kind"] == "complete"


# ---------------------------------------------------------------------------
# 1. Cryptography & Number Theory Tests
# ---------------------------------------------------------------------------


def test_cns_bitwise_operations():
    r0 = run_algorithm("xor_with_0", text="ABC")["result"]
    assert r0["bytes"] == [65, 66, 67]
    assert r0["output"] == "ABC"

    r_and = run_algorithm("and_with_127", text="AB\u00e9")["result"]
    # UTF-8 of U+00E9 is 0xC3, 0xA9 -> & 0x7F gives 0x43 ('C'), 0x29 (')')
    assert r_and["bytes"] == [65, 66, 0xC3 & 127, 0xA9 & 127]

    r_xor1 = run_algorithm("xor_with_127", text="Hello")["result"]
    reverted = bytes(b ^ 127 for b in r_xor1["bytes"]).decode("ascii")
    assert reverted == "Hello"

    r_shift = run_algorithm("bitwise_shift_mask", text="A", pattern="<<2 & 0xFF")["result"]
    assert r_shift["bytes"] == [(65 << 2) & 0xFF]


def test_classical_ciphers_and_vectors():
    c = run_algorithm("caesar_cipher", text="Hello, World!", pattern="3")["result"]
    assert c["ciphertext"] == "Khoor, Zruog!"
    assert c["decrypted"] == "Hello, World!"

    sub = run_algorithm("substitution_cipher", text="Attack At Dawn!", pattern="ZEBRASCDFGHIJKLMNOPQTUVWXY")["result"]
    assert sub["decrypted"] == "Attack At Dawn!"

    hill = run_algorithm("hill_cipher", text="HELP", pattern="3,3,2,5")["result"]
    assert hill["ciphertext"] == "HIAT"
    assert hill["decrypted"] == "HELP"
    with pytest.raises(ValueError, match="invertible"):
        run_algorithm("hill_cipher", text="HELP", pattern="2,4,1,2")

    vig = run_algorithm("vigenere_cipher", text="ATTACKATDAWN", pattern="LEMON")["result"]
    assert vig["ciphertext"] == "LXFOPVEFRNHR"
    assert vig["decrypted"] == "ATTACKATDAWN"

    pf = run_algorithm("playfair_cipher", text="HIDETHEGOLDINTHETREESTUMP", pattern="PLAYFAIREXAMPLE")["result"]
    assert pf["ciphertext"] == "BMODZBXDNABEKUDMUIXMMOUVIF"
    assert pf["decrypted"] == "HIDETHEGOLDINTHETREXESTUMP"

    aff = run_algorithm("affine_cipher", text="AFFINECIPHER", pattern="5,8")["result"]
    assert aff["ciphertext"] == "IHHWVCSWFRCP"
    assert aff["decrypted"] == "AFFINECIPHER"
    with pytest.raises(ValueError, match="coprime"):
        run_algorithm("affine_cipher", text="TEST", pattern="2,3")

    rf = run_algorithm("rail_fence_cipher", text="WEAREDISCOVEREDFLEEATONCE", pattern="3")["result"]
    assert rf["ciphertext"] == "WECRLTEERDSOEEFEAOCAIVDEN"
    assert rf["decrypted"] == "WEAREDISCOVEREDFLEEATONCE"

    col = run_algorithm("columnar_transposition", text="WEAREDISCOVEREDFLEEATONCE", pattern="ZEBRAS")["result"]
    assert col["decrypted"] == "WEAREDISCOVEREDFLEEATONCE"


def test_symmetric_ciphers_nist_rfc_vectors():
    # DES FIPS 46-3 vectors
    des1 = run_algorithm("des_cipher", params={"plaintext_hex": "0123456789abcdef", "key_hex": "133457799bbcdff1"})["result"]
    assert des1["ciphertext_hex"] == "85e813540f0ab405"
    assert des1["decrypted_hex"] == "0123456789abcdef"

    des2 = run_algorithm("des_cipher", params={"plaintext_hex": "8787878787878787", "key_hex": "0e329232ea6d0d73"})["result"]
    assert des2["ciphertext_hex"] == "0000000000000000"
    assert des2["decrypted_hex"] == "8787878787878787"

    # Triple DES EDE roundtrip and single-DES equivalence when K1==K2==K3
    tdes_eq = run_algorithm(
        "triple_des",
        params={"plaintext_hex": "0123456789abcdef", "key_hex": "133457799bbcdff1133457799bbcdff1133457799bbcdff1"},
    )["result"]
    assert tdes_eq["ciphertext_hex"] == "85e813540f0ab405"
    assert tdes_eq["decrypted_hex"] == "0123456789abcdef"

    tdes_3k = run_algorithm("triple_des")["result"]
    assert tdes_3k["decrypted_hex"] == tdes_3k["plaintext_hex"]

    # AES-128 FIPS 197 Appendix B and Appendix C.1
    aes_b = run_algorithm(
        "aes_rijndael",
        params={"plaintext_hex": "3243f6a8885a308d313198a2e0370734", "key_hex": "2b7e151628aed2a6abf7158809cf4f3c"},
    )["result"]
    assert aes_b["ciphertext_hex"] == "3925841d02dc09fbdc118597196a0b32"
    assert aes_b["decrypted_hex"] == "3243f6a8885a308d313198a2e0370734"

    aes_c1 = run_algorithm(
        "aes_rijndael",
        params={"plaintext_hex": "00112233445566778899aabbccddeeff", "key_hex": "000102030405060708090a0b0c0d0e0f"},
    )["result"]
    assert aes_c1["ciphertext_hex"] == "69c4e0d86a7b0430d8cdb78070b4c55a"
    assert aes_c1["decrypted_hex"] == "00112233445566778899aabbccddeeff"

    # Blowfish Schneier test vectors
    bf1 = run_algorithm("blowfish_cipher", params={"plaintext_hex": "0000000000000000", "key_hex": "0000000000000000"})["result"]
    assert bf1["ciphertext_hex"] == "4ef997456198dd78"
    assert bf1["decrypted_hex"] == "0000000000000000"

    bf2 = run_algorithm("blowfish_cipher", params={"plaintext_hex": "0123456789abcdef", "key_hex": "fedcba9876543210"})["result"]
    assert bf2["ciphertext_hex"] == "0aceab0fc6a0a28d"
    assert bf2["decrypted_hex"] == "0123456789abcdef"

    # RC4 vectors
    rc4_1 = run_algorithm("rc4_stream", text="Plaintext", pattern="Key")["result"]
    assert rc4_1["ciphertext_hex"] == "BBF316E8D940AF0AD3"
    assert rc4_1["decrypted"] == "Plaintext"

    rc4_2 = run_algorithm("rc4_stream", text="pedia", pattern="Wiki")["result"]
    assert rc4_2["ciphertext_hex"] == "1021BF0420"
    assert rc4_2["decrypted"] == "pedia"

    # ChaCha20 Quarter Round RFC 8439 Section 2.1.1
    cc = run_algorithm("chacha20_quarter", params={"state": ["0x11111111", "0x01020304", "0x9b8d6f43", "0x01234567"]})["result"]
    assert cc["output"] == [0xEA2A92F4, 0xCB1CF8CE, 0x4581472E, 0x5881C4BB]


def test_asymmetric_and_signature_schemes():
    for msg in (0, 1, 65, 1234, 3232):
        rsa = run_algorithm("rsa_cipher", params={"p": 61, "q": 53, "e": 17, "message": msg})["result"]
        assert rsa["decrypted"] == msg

    dh = run_algorithm("diffie_hellman", params={"p": 467, "g": 2, "a": 127, "b": 213})["result"]
    assert dh["shared_alice"] == dh["shared_bob"] == pow(2, 127 * 213, 467)

    eg = run_algorithm("elgamal_cipher", params={"p": 467, "g": 2, "x": 127, "k": 213, "message": 331})["result"]
    assert eg["decrypted"] == 331

    dsa_ok = run_algorithm("dsa_signature", params={"message": "ALGOTRACE"})["result"]
    assert dsa_ok["valid"] is True
    dsa_bad = run_algorithm("dsa_signature", params={"message": "ALGOTRACE", "verify_message": "TAMPERED"})["result"]
    assert dsa_bad["valid"] is False

    ecdh = run_algorithm("ecdh_toy", params={"p": 17, "a": 2, "b": 2, "G": [5, 1], "d_a": 5, "d_b": 11})["result"]
    assert ecdh["shared_alice"] == ecdh["shared_bob"] is not None
    sx, sy = ecdh["shared_alice"]
    assert (sy * sy) % 17 == (sx**3 + 2 * sx + 2) % 17


def test_hashing_and_mac_nist_rfc_vectors():
    assert run_algorithm("md5_hash", text="abc")["result"]["digest"] == "900150983cd24fb0d6963f7d28e17f72"
    assert run_algorithm("md5_hash", text="")["result"]["digest"] == "d41d8cd98f00b204e9800998ecf8427e"

    assert run_algorithm("sha1_hash", text="abc")["result"]["digest"] == "a9993e364706816aba3e25717850c26c9cd0d89d"
    assert run_algorithm("sha1_hash", text="")["result"]["digest"] == "da39a3ee5e6b4b0d3255bfef95601890afd80709"

    assert (
        run_algorithm("sha256_hash", text="abc")["result"]["digest"]
        == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    )
    assert (
        run_algorithm("sha256_hash", text="")["result"]["digest"]
        == "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
    )

    multi = "The quick brown fox jumps over the lazy dog and generates more than one 64-byte block!"
    assert run_algorithm("md5_hash", text=multi)["result"]["digest"] == hashlib.md5(multi.encode()).hexdigest()
    assert run_algorithm("sha1_hash", text=multi)["result"]["digest"] == hashlib.sha1(multi.encode()).hexdigest()
    assert run_algorithm("sha256_hash", text=multi)["result"]["digest"] == hashlib.sha256(multi.encode()).hexdigest()

    # RFC 4231 Test Case 1 & Test Case 2
    tc1 = run_algorithm("hmac_sha256", params={"key_hex": "0b" * 20, "text_hex": "4869205468657265"})["result"]
    assert tc1["digest"] == "b0344c61d8db38535ca8afceaf0bf12b881dc200c9833da726e9376c2e32cff7"
    tc2 = run_algorithm("hmac_sha256", text="what do ya want for nothing?", pattern="Jefe")["result"]
    assert tc2["digest"] == "5bdcc146bf60754e6a042426089575c75a003f089d2739839dec58b964ec3843"
    assert tc2["digest"] == std_hmac.new(b"Jefe", b"what do ya want for nothing?", hashlib.sha256).hexdigest()

    # PBKDF2-HMAC-SHA256 RFC 6070/7914 vectors
    pb1 = run_algorithm("pbkdf2_hmac", text="password", pattern="salt", params={"iterations": 1, "dk_len": 32})["result"]
    assert pb1["derived_key"] == "120fb6cffcf8b32c43e7225256c4f837a86548c92ccc35480805987cb70be17b"
    pb2 = run_algorithm("pbkdf2_hmac", text="password", pattern="salt", params={"iterations": 2, "dk_len": 32})["result"]
    assert pb2["derived_key"] == "ae4d0c95af6b46d32d0adff928f06dd02a303f8ef3c251dfd6e2d85a95474c43"
    assert pb2["derived_key"] == hashlib.pbkdf2_hmac("sha256", b"password", b"salt", 2, 32).hex()


def test_crypto_math_algorithms():
    for a, b in ((252, 105), (0, 17), (17, 0), (-48, 18)):
        assert run_algorithm("euclidean_gcd", params={"a": a, "b": b})["result"]["gcd"] == math.gcd(a, b)
        ext = run_algorithm("extended_euclidean", params={"a": a, "b": b})["result"]
        assert ext["gcd"] == math.gcd(a, b)
        assert a * ext["x"] + b * ext["y"] == ext["gcd"]

    assert run_algorithm("modular_exponentiation", params={"base": 7, "exp": 13, "mod": 11})["result"]["result"] == pow(7, 13, 11)
    inv = run_algorithm("modular_inverse", params={"a": 17, "m": 43})["result"]
    assert (17 * inv["inverse"]) % 43 == 1
    assert run_algorithm("modular_inverse", params={"a": 6, "m": 9})["result"]["inverse"] is None

    tot = run_algorithm("fermat_euler_totient", params={"a": 3, "n": 10})["result"]
    assert tot["phi"] == 4
    assert tot["a_pow_phi_mod_n"] == 1

    crt = run_algorithm("chinese_remainder", params={"remainders": [2, 3, 2], "moduli": [3, 5, 7]})["result"]
    assert crt["x"] == 23
    assert crt["verified"] is True

    for bound in (0, 1, 2, 3, 10, 50, 120):
        p1 = run_algorithm("sieve_eratosthenes", params={"n": bound})["result"]["primes"]
        p2 = run_algorithm("sieve_atkin", params={"limit": bound})["result"]["primes"]
        assert p1 == p2


# ---------------------------------------------------------------------------
# 2. Computer Networks Tests
# ---------------------------------------------------------------------------


def test_network_routing_protocols():
    graph = {
        "nodes": ["A", "B", "C", "D"],
        "edges": [["A", "B", 1], ["B", "C", 2], ["A", "C", 5], ["C", "D", 1]],
        "directed": False,
        "start": "A",
        "goal": "D",
    }
    dv = run_algorithm("distance_vector_routing", graph=graph)["result"]
    ls = run_algorithm("link_state_routing", graph=graph)["result"]
    assert dv["converged"] is True
    assert ls["distances"] == {"A": 0, "B": 1, "C": 3, "D": 4}
    for node in graph["nodes"]:
        assert dv["routing_tables"]["A"][node]["cost"] == ls["distances"][node]

    neg_graph = {
        "nodes": ["A", "B", "C"],
        "edges": [["A", "B", 1], ["B", "C", -2], ["C", "A", -2]],
        "directed": True,
        "start": "A",
        "goal": "C",
    }
    dv_neg = run_algorithm("distance_vector_routing", graph=neg_graph)["result"]
    assert dv_neg["negative_cycle"] is True

    pv = run_algorithm("path_vector_routing", graph=graph)["result"]
    assert pv["routes"]["A"]["as_path"] == ["A", "C", "D"]
    assert pv["loops_prevented"] >= 1

    fl = run_algorithm("flooding_routing", graph=graph, params={"ttl": 2})["result"]
    assert fl["min_hops_to_goal"] is None or fl["min_hops_to_goal"] <= 2
    fl_full = run_algorithm("flooding_routing", graph=graph, params={"ttl": 4})["result"]
    assert fl_full["reached_goal"] is True
    assert fl_full["min_hops_to_goal"] == 2

    empty_g = {"nodes": [], "edges": []}
    for key in ("distance_vector_routing", "link_state_routing", "path_vector_routing", "flooding_routing"):
        run_algorithm(key, graph=empty_g)


def test_traffic_arq_and_tcp_congestion():
    lb = run_algorithm("leaky_bucket", params={"capacity": 10, "leak_rate": 3, "arrivals": [4, 7, 2, 5, 0, 8, 1]})["result"]
    assert lb["total_sent"] + lb["total_dropped"] + lb["final_level"] == lb["total_arrived"]

    tb = run_algorithm("token_bucket", params={"capacity": 10, "refill_rate": 3, "arrivals": [2, 6, 4, 8, 1, 5]})["result"]
    assert tb["total_sent"] + tb["total_dropped"] == tb["total_arrived"]

    saw = run_algorithm("stop_and_wait_arq", params={"total_frames": 5, "lost_frames": [2], "lost_acks": [4]})["result"]
    assert saw["delivered"] == [0, 1, 2, 3, 4]
    assert saw["transmissions"] == 7

    gbn = run_algorithm("go_back_n_arq", params={"total_frames": 8, "window_size": 4, "lost_frames": [2, 5]})["result"]
    sr = run_algorithm("selective_repeat_arq", params={"total_frames": 8, "window_size": 4, "lost_frames": [2, 5]})["result"]
    assert gbn["delivered"] == list(range(8))
    assert sr["delivered"] == list(range(8))
    assert sr["transmissions"] <= gbn["transmissions"]

    tcp = run_algorithm(
        "tcp_congestion_control",
        params={"initial_cwnd": 1, "initial_ssthresh": 8, "events": ["ack", "ack", "ack", "ack", "triple_dup_ack", "timeout"]},
    )["result"]
    cwnds = [h["cwnd"] for h in tcp["history"]]
    assert cwnds[:5] == [1, 2, 4, 8, 9]
    assert cwnds[5] == 4
    assert cwnds[6] == 1


def test_error_control_and_exhaustive_hamming():
    par_err = run_algorithm("parity_check", params={"bits": "1011001", "mode": "even", "flip_bit": 3})["result"]
    assert par_err["error_detected"] is True
    par_ok = run_algorithm("parity_check", params={"bits": "1011001", "mode": "even", "flip_bit": None})["result"]
    assert par_ok["error_detected"] is False

    cs = run_algorithm("checksum_16bit", text="Hello World")["result"]
    assert cs["verify_complement"] == 0

    crc = run_algorithm("crc_remainder", text="11010011101100", pattern="1011")["result"]
    assert crc["remainder"] == "100"
    assert crc["verify_remainder"] == "000"
    # Verify flipping a bit in transmitted codeword yields non-zero remainder
    corrupted = ("0" if crc["codeword"][0] == "1" else "1") + crc["codeword"][1:]
    bad_crc = run_algorithm("crc_remainder", text=corrupted, pattern="1011")["result"]
    assert bad_crc["remainder"] != "000"

    # Exhaustive Hamming(7,4) single-bit flip recovery over all 16 messages x 8 error states
    for val in range(16):
        bits = f"{val:04b}"
        for err_pos in range(8):
            h = run_algorithm("hamming_code_7_4", params={"data_bits": bits, "error_pos": err_pos}, trace_limit=5)["result"]
            assert h["syndrome"] == err_pos
            assert h["decoded_data"] == bits


# ---------------------------------------------------------------------------
# 3. String Matching Tests
# ---------------------------------------------------------------------------


def test_string_matchers_agree_on_all_edge_cases():
    matchers = ("naive_string_match", "kmp_matcher", "rabin_karp", "boyer_moore_bad_char", "z_algorithm")
    cases = [
        ("ABABDABACDABABCABAB", "ABABCABAB", [10]),
        ("AAAAAA", "AA", [0, 1, 2, 3, 4]),
        ("ABCDEF", "XYZ", []),
        ("", "A", []),
        ("ABC", "", []),
        ("AB", "ABCD", []),
        ("a$b$b$a", "$b$", [1, 3]),
        ("αβγαβγ", "βγ", [1, 4]),
    ]
    for text, pat, expected in cases:
        for algo in matchers:
            res = run_algorithm(algo, text=text, pattern=pat, trace_limit=50)["result"]
            assert res["matches"] == expected, f"{algo} failed on ({text!r}, {pat!r})"


def test_aho_manacher_lcp_and_suffix_array():
    ac = run_algorithm("aho_corasick", text="ushers", pattern="he,she,his,hers")["result"]
    assert ac["matches"] == {"he": [2], "she": [1], "his": [], "hers": [2]}

    for s in ("", "a", "babad", "cbbd", "abacaba", "forgeeksskeegfor"):
        man = run_algorithm("manacher_palindrome", text=s)["result"]
        best = ""
        for i in range(len(s)):
            for j in range(i + 1, len(s) + 1):
                sub = s[i:j]
                if sub == sub[::-1] and len(sub) > len(best):
                    best = sub
        assert man["length"] == len(best)
        assert man["longest"] == man["longest"][::-1]

    assert run_algorithm("longest_common_prefix", text="flower,flow,flight")["result"]["lcp"] == "fl"
    assert run_algorithm("longest_common_prefix", text="dog,racecar,car")["result"]["lcp"] == ""

    sa = run_algorithm("suffix_array_build", text="banana", pattern="ana")["result"]
    assert sa["suffix_array"] == [5, 3, 1, 0, 4, 2]
    assert sa["lcp_array"] == [0, 1, 3, 0, 0, 2]
    assert sa["pattern_matches"] == [1, 3]


# ---------------------------------------------------------------------------
# 4. OS, Geometry & Systems Tests
# ---------------------------------------------------------------------------


def test_linear_algebra_geometry_and_compression():
    for algo in ("gaussian_elimination", "gauss_jordan"):
        res = run_algorithm(algo, params={"matrix": [[2, 1, -1], [-3, -1, 2], [-2, 1, 2]], "rhs": [8, -11, -3]})["result"]
        assert res["status"] == "unique"
        assert res["solution"] == pytest.approx([2.0, 3.0, -1.0], abs=1e-6)
        sing = run_algorithm(algo, params={"matrix": [[1, 2], [2, 4]], "rhs": [3, 5]})["result"]
        assert sing["status"] == "inconsistent"

    rng = random.Random(2026)
    point_sets = [
        [[0, 3], [1, 1], [2, 2], [4, 4], [0, 0], [1, 2], [3, 1], [3, 3]],
        [[0, 0], [2, 0], [4, 0], [4, 4], [2, 4], [0, 4], [0, 2], [4, 2], [2, 2]],
        [[0, 0], [1, 1], [2, 2], [3, 3]],
        [[rng.randint(-10, 10), rng.randint(-10, 10)] for _ in range(18)],
        [[5, 5]],
        [],
    ]
    for pts in point_sets:
        gs_run = run_algorithm("graham_scan", params={"points": pts})
        jm_run = run_algorithm("jarvis_march", params={"points": pts})
        assert gs_run["result"]["hull"] == jm_run["result"]["hull"]
        last_state = gs_run["events"][-2]["state"]
        assert last_state["struct_type"] == "points"
        assert "bounds" in last_state and "hull" in last_state

    inter1 = run_algorithm("line_segment_intersection", params={"segments": [[[1, 1], [6, 5]], [[1, 5], [6, 1]]]})["result"]
    assert inter1["intersect"] is True
    assert inter1["point"] == pytest.approx([3.5, 3.0], abs=1e-6)
    inter2 = run_algorithm("line_segment_intersection", params={"segments": [[[1, 1], [10, 1]], [[1, 2], [10, 2]]]})["result"]
    assert inter2["intersect"] is False
    inter3 = run_algorithm("line_segment_intersection", params={"segments": [[[0, 0], [4, 0]], [[2, 0], [6, 0]]]})["result"]
    assert inter3["intersect"] is True

    for s in ("", "AAAABBBCCDAA", "TOBEORNOTTOBEORTOBEORNOT", "ABABABA"):
        rle = run_algorithm("run_length_encoding", text=s)["result"]
        assert rle["decoded"] == s
        lzw = run_algorithm("lzw_compression", text=s)["result"]
        assert lzw["decoded"] == s


def test_conv2d_and_newton_raphson():
    conv = run_algorithm(
        "conv_2d_filter",
        params={"image": [[1, 2, 3], [4, 5, 6], [7, 8, 9]], "kernel": [[1, 0], [0, -1]], "padding": "valid"},
    )["result"]
    assert conv["output"] == [[-4.0, -4.0], [-4.0, -4.0]]

    nr = run_algorithm("newton_raphson", params={"coeffs": [1, 0, -2], "x0": 1.5, "tol": 1e-9})["result"]
    assert nr["converged"] is True
    assert nr["root"] == pytest.approx(math.sqrt(2), abs=1e-7)
    nr_zero = run_algorithm("newton_raphson", params={"coeffs": [1, 0, 0], "x0": 0.0})["result"]
    assert nr_zero["converged"] is False


def test_os_scheduling_bankers_paging_and_disk():
    fcfs = run_algorithm("cpu_fcfs")["result"]
    assert fcfs["avg_waiting"] >= 0
    sjf = run_algorithm("cpu_sjf")["result"]
    srtf = run_algorithm("cpu_sjf", params={"preemptive": True})["result"]
    assert srtf["avg_waiting"] <= sjf["avg_waiting"]
    rr = run_algorithm("cpu_round_robin")["result"]
    assert all(p["completion"] >= p["arrival"] + p["burst"] for p in rr["processes"])
    prio = run_algorithm("cpu_priority_sched")["result"]
    assert prio["gantt"][0]["pid"] == "P1"

    # Banker's safe state & sequence verification
    bank = run_algorithm("bankers_algorithm")["result"]
    assert bank["safe"] is True
    assert set(bank["safe_sequence"]) == {"P0", "P1", "P2", "P3", "P4"}
    alloc = [[0, 1, 0], [2, 0, 0], [3, 0, 2], [2, 1, 1], [0, 0, 2]]
    max_need = [[7, 5, 3], [3, 2, 2], [9, 0, 2], [2, 2, 2], [4, 3, 3]]
    work = [3, 3, 2]
    for pid in bank["safe_sequence"]:
        i = int(pid[1:])
        need_i = [max_need[i][j] - alloc[i][j] for j in range(3)]
        assert all(need_i[j] <= work[j] for j in range(3))
        work = [work[j] + alloc[i][j] for j in range(3)]

    unsafe = run_algorithm(
        "bankers_algorithm",
        params={"allocation": [[1, 0], [0, 1]], "max_need": [[3, 1], [1, 3]], "available": [0, 0]},
    )["result"]
    assert unsafe["safe"] is False

    # Silberschatz paging reference string
    pages = [7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2, 1, 2, 0, 1, 7, 0, 1]
    f_res = run_algorithm("page_fifo", params={"pages": pages, "frames": 3})["result"]
    l_res = run_algorithm("page_lru", params={"pages": pages, "frames": 3})["result"]
    o_res = run_algorithm("page_optimal", params={"pages": pages, "frames": 3})["result"]
    assert f_res["faults"] == 15
    assert l_res["faults"] == 12
    assert o_res["faults"] == 9
    assert o_res["faults"] <= l_res["faults"] <= f_res["faults"]

    # Random paging traces: Optimal <= FIFO and Optimal <= LRU
    rng = random.Random(99)
    for _ in range(15):
        rand_pages = [rng.randint(0, 6) for _ in range(25)]
        pf = run_algorithm("page_fifo", params={"pages": rand_pages, "frames": 3}, trace_limit=5)["result"]["faults"]
        pl = run_algorithm("page_lru", params={"pages": rand_pages, "frames": 3}, trace_limit=5)["result"]["faults"]
        po = run_algorithm("page_optimal", params={"pages": rand_pages, "frames": 3}, trace_limit=5)["result"]["faults"]
        assert po <= pf and po <= pl

    # Disk scheduling Silberschatz classic queue
    reqs = [98, 183, 37, 122, 14, 124, 65, 67]
    assert run_algorithm("disk_fcfs", params={"requests": reqs, "head": 53, "disk_size": 200})["result"]["total_movement"] == 640
    assert run_algorithm("disk_sstf", params={"requests": reqs, "head": 53, "disk_size": 200})["result"]["total_movement"] == 236
    assert run_algorithm("disk_scan", params={"requests": reqs, "head": 53, "disk_size": 200, "direction": "left"})["result"]["total_movement"] == 236
    assert run_algorithm("disk_cscan", params={"requests": reqs, "head": 53, "disk_size": 200, "direction": "right"})["result"]["total_movement"] == 382


def test_compiler_design_nfa_dfa_first_follow_ll1():
    for regex, cases in (
        ("(a|b)*abb", [("abb", True), ("aabb", True), ("bababb", True), ("aba", False), ("", False)]),
        ("a+b?", [("a", True), ("aaab", True), ("b", False), ("ab", True)]),
    ):
        for test_str, expected in cases:
            nfa = run_algorithm("regex_thompson_nfa", params={"regex": regex, "test_string": test_str})["result"]
            dfa = run_algorithm("nfa_to_dfa_subset", params={"regex": regex, "test_string": test_str})["result"]
            assert nfa["accepted"] is expected
            assert dfa["accepted"] is expected
            assert dfa["nfa_agrees"] is True

    ff = run_algorithm("first_follow_sets")["result"]
    assert ff["first"]["E"] == ["(", "id"]
    assert ff["first"]["E'"] == ["+", "ε"]
    assert ff["follow"]["E"] == ["$", ")"]
    assert ff["follow"]["T"] == ["$", ")", "+"]
    assert ff["follow"]["F"] == ["$", ")", "*", "+"]

    ll1_ok = run_algorithm("ll1_parse_table")["result"]
    assert ll1_ok["is_ll1"] is True
    assert ll1_ok["accepted"] is True

    ll1_bad = run_algorithm("ll1_parse_table", params={"tokens": ["id", "+", "*"]})["result"]
    assert ll1_bad["accepted"] is False
