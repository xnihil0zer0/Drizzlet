from typing import Union, List

def fmix32(h: int) -> int:
    h ^= h >> 16
    h = h * 2246822507 & 4294967295
    h ^= h >> 13
    h = h * 3266489909 & 4294967295
    h ^= h >> 16
    return h

def murmurhash3_32(key: Union[str, bytes, bytearray, memoryview, int], seed: int=0) -> int:
    """
    Computes the 32-bit MurmurHash3 (x86_32) of the given key and seed.
    Returns the hash as a 32-bit unsigned integer.
    """
    if isinstance(key, str):
        key_bytes = key.encode('utf-8')
    elif isinstance(key, (bytes, bytearray)):
        key_bytes = bytes(key)
    elif isinstance(key, memoryview):
        key_bytes = key.tobytes()
    elif isinstance(key, int):
        if -2147483648 <= key <= 4294967295:
            key_bytes = (key & 4294967295).to_bytes(4, byteorder='little')
        elif -9223372036854775808 <= key <= 18446744073709551615:
            key_bytes = (key & 18446744073709551615).to_bytes(8, byteorder='little')
        else:
            num_bits = key.bit_length() + 1
            num_bytes = (num_bits + 7) // 8
            num_bytes = (num_bytes + 3) // 4 * 4
            key_bytes = key.to_bytes(num_bytes, byteorder='little', signed=True)
    else:
        raise TypeError('Unsupported key type')
    length = len(key_bytes)
    h1 = seed & 4294967295
    c1 = 3432918353
    c2 = 461845907
    nblocks = length // 4
    for i in range(nblocks):
        offset = i * 4
        k1 = (key_bytes[offset] | key_bytes[offset + 1] << 8 | key_bytes[offset + 2] << 16 | key_bytes[offset + 3] << 24) & 4294967295
        k1 = k1 * c1 & 4294967295
        k1 = (k1 << 15 | k1 >> 17) & 4294967295
        k1 = k1 * c2 & 4294967295
        h1 ^= k1
        h1 = (h1 << 13 | h1 >> 19) & 4294967295
        h1 = h1 * 5 + 3864292196 & 4294967295
    tail_offset = nblocks * 4
    remaining = length & 3
    k1 = 0
    if remaining >= 1:
        if remaining == 3:
            k1 ^= key_bytes[tail_offset + 2] << 16
        if remaining >= 2:
            k1 ^= key_bytes[tail_offset + 1] << 8
        k1 ^= key_bytes[tail_offset]
        k1 = k1 * c1 & 4294967295
        k1 = (k1 << 15 | k1 >> 17) & 4294967295
        k1 = k1 * c2 & 4294967295
        h1 ^= k1
    h1 ^= length
    h1 = fmix32(h1)
    return h1

class SplitMix32:

    def __init__(self, seed_val: int):
        self.state = seed_val & 4294967295

    def next_u32(self) -> int:
        self.state = self.state + 2654435769 & 4294967295
        z = self.state
        z = (z ^ z >> 16) * 2246822507 & 4294967295
        z = (z ^ z >> 13) * 3266489909 & 4294967295
        return (z ^ z >> 16) & 4294967295

def rotl(x: int, k: int) -> int:
    x &= 4294967295
    return (x << k | x >> 32 - k) & 4294967295

class Xoshiro128StarStar:

    def __init__(self, seed_val: int=1):
        self._state: List[int] = [0, 0, 0, 0]
        self.seed(seed_val)

    def seed(self, seed_val: int) -> None:
        if seed_val == 0:
            raise ValueError('Seed value cannot be zero')
        sm = SplitMix32(seed_val)
        s0 = sm.next_u32()
        s1 = sm.next_u32()
        s2 = sm.next_u32()
        s3 = sm.next_u32()
        self._state = [s0, s1, s2, s3]
        if all((x == 0 for x in self._state)):
            raise ValueError('All-zero state is illegal in Xoshiro128**')

    def next_u32(self) -> int:
        if all((x == 0 for x in self._state)):
            raise ValueError('State is all-zero, which is illegal in Xoshiro128**')
        s = self._state
        result = rotl(s[1] * 5 & 4294967295, 7) * 9 & 4294967295
        t = s[1] << 9 & 4294967295
        s[2] ^= s[0]
        s[3] ^= s[1]
        s[1] ^= s[2]
        s[0] ^= s[3]
        s[2] ^= t
        s[3] = rotl(s[3], 11)
        return result