"""Educational RSA signing helpers. Not suitable for production security."""
import hashlib
import json
import math
import os
import random

_SMALL_PRIMES = (3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37)

def _is_prime(n, rng):
    if n < 2:
        return False
    for p in _SMALL_PRIMES:
        if n % p == 0:
            return n == p
    d, r = n - 1, 0
    while d % 2 == 0:
        d //= 2
        r += 1
    for _ in range(16):
        a = rng.randrange(2, n - 2)
        x = pow(a, d, n)
        if x in (1, n - 1):
            continue
        for _ in range(r - 1):
            x = pow(x, 2, n)
            if x == n - 1:
                break
        else:
            return False
    return True

def _gen_prime(bits, rng):
    while True:
        candidate = rng.getrandbits(bits) | (1 << (bits - 1)) | 1
        if _is_prime(candidate, rng):
            return candidate

def generate_keypair(bits=512, seed=None):
    """Generate a demo keypair. Seed is optional and only for repeatable tests."""
    rng = random.Random(seed) if seed is not None else random.SystemRandom()
    e = 65537
    while True:
        p, q = _gen_prime(bits // 2, rng), _gen_prime(bits // 2, rng)
        if p == q:
            continue
        lam = (p - 1) * (q - 1) // math.gcd(p - 1, q - 1)
        if math.gcd(e, lam) == 1:
            break
    n = p * q
    return {"n": n, "d": pow(e, -1, lam)}, {"n": n, "e": e}

def _hash_int(message):
    return int.from_bytes(hashlib.sha256(message).digest(), "big")

def sign(private_key, message):
    return pow(_hash_int(message), private_key["d"], private_key["n"])

def verify(public_key, message, signature):
    return pow(signature, public_key["e"], public_key["n"]) == _hash_int(message)

def save_keys(path, private_key, public_key):
    path = os.fspath(path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({"private": private_key, "public": public_key}, fh, indent=2)

def load_keys(path):
    with open(path, encoding="utf-8") as fh:
        raw = json.load(fh)
    return raw["private"], raw["public"]
