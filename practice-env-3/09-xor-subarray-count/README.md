# 09 · Count Subarrays With XOR k

**Optional. Time box: 25 min.** "XOR" is a listed phone-screen topic. The exact prompt is not public.
This drills the most transferable XOR pattern: prefix XOR with a hash map.

```python
def count_xor_subarrays(nums: list[int], k: int) -> int
```

Return the number of contiguous, non-empty subarrays whose XOR equals `k`.

## Examples

```
nums = [4,2,2,6,4], k = 6  -> 4     [4,2]  [4,2,2,6,4]  [2,2,6]  [6]
nums = [5,6,7,8,9], k = 5  -> 2     [5]  [5,6,7,8,9]
nums = [0,0,0],     k = 0  -> 6     every subarray
```

## Constraints

- `0 <= len(nums) <= 10^5`, `0 <= nums[i], k < 2^20`.
- O(n²) is too slow on the large tests.

## XOR facts to know cold

- `x ^ x == 0`, `x ^ 0 == x`. XOR is commutative and associative.
- If `P[j]` is the XOR of the first `j` numbers, then `XOR(nums[i:j]) == P[j] ^ P[i]`.
- `a ^ b == k` is the same as `a == b ^ k`.
- `x & (x - 1)` clears the lowest set bit. `x & -x` keeps only the lowest set bit.

## Clarify first

- Contiguous subarrays only? Non-empty? Can values be negative? (In Python, negative ints have infinite
  sign bits. Ask.)

## Follow-ups to answer aloud

1. The length of the **longest** subarray with XOR `k`. (Store the first index of each prefix.)
2. Every number appears twice except one. Find it in O(1) memory. Then: two numbers appear once.
3. RAID-style parity: you have the parity block (XOR of all data blocks) and every data block except one.
   Rebuild the missing block.
4. The maximum XOR of any two numbers in the array. (A binary trie over the bits, high bit first.)
