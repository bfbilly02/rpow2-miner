#!/usr/bin/env python3
import hashlib, sys

def count_trailing_zeros(hex_str):
    h = int(hex_str, 16)
    if h == 0:
        return len(hex_str) * 4
    tz = 0
    while (h & 1) == 0:
        tz += 1
        h >>= 1
    return tz

# Test with known hashes
test_cases = [
    ("5", 0),    # 5 -> binary 0101 -> 0 trailing zeros
    ("80", 7),   # 0x80 = 128 -> binary 10000000 -> 7 trailing zeros
    ("00", 8),   # 0x00 = 0 -> 8*4 = 32 trailing zeros (in hex, all zeros)
    ("f0", 4),   # 0xf0 = 240 -> binary 11110000 -> 4 trailing zeros
]

print("Testing count_trailing_zeros:")
for h, expected in test_cases:
    result = count_trailing_zeros(h)
    status = "✅" if result == expected else "❌"
    print(f"  {status} '{h}' -> {result} (expected {expected})")

# Test actual mining with low difficulty (5 bits)
print("\nTesting mining loop (5 bits):")
prefix = "test_prefix"
target_bits = 5
data = prefix.encode()

nonce = 0
found = False
for nonce in range(20_000_000):
    h = hashlib.sha256(data + str(nonce).encode()).hexdigest()
    tz = count_trailing_zeros(h)
    if tz >= target_bits:
        print(f"  Found! nonce={nonce}, hash={h[:20]}..., trailing_zeros={tz}")
        found = True
        break
    if nonce % 5_000_000 == 0 and nonce > 0:
        print(f"  ... {nonce:,} hashes checked, still searching")

if not found:
    print(f"  Not found in 20M attempts - check logic")
    sys.exit(1)
else:
    print(f"  Mining logic works! ✅")