# 04 · Flatten and rebuild nested objects

**Time box: 30 min. Do this one cold, in a bare editor, after 01.** No filesystem here. It checks that the
recursion you practised on directories transfers when the data and the interface change: a container is a
directory, a leaf is a file.

## The spec, as you would hear it

> "We have nested Python structures: lists, tuples and dicts inside each other. Pull the leaf values out
> into a flat list. Then put a list of new values back into the same structure."

```python
def flatten(obj) -> list          # Part 1
def rebuild(obj, leaves)          # Part 2
```

## Part 1: `flatten(obj)`

Return the leaves of `obj` in order. Lists, tuples and dicts are containers. Everything else is a leaf.

## Part 2: `rebuild(obj, leaves)`

Return a new object with the same shape and container types as `obj`, where the first leaf is replaced by
`leaves[0]`, the second by `leaves[1]`, and so on. `rebuild(obj, flatten(obj)) == obj`.

## Part 3

Keep the type of a `namedtuple` (for example `Point(x=1, y=2)` stays a `Point`).

## Example

```python
obj = [1, (2, [3, "four"]), {"k": 5}]
flatten(obj)                    == [1, 2, 3, "four", 5]
rebuild(obj, list("abcde"))     == ["a", ("b", ["c", "d"]), {"k": "e"}]
```

## Clarify first

- Is a string a container? Bytes? A set?
- Dicts: are keys leaves, or only values? In what order?
- Empty containers: what do they add to the flat list, and do they survive the rebuild?
- What if `obj` is not a container at all?
- What if the number of new values is wrong?
- May I change `obj` in place? Is `leaves` always a list?

<details><summary><b>Decisions</b> (the checker follows these)</summary>

- Containers are exactly `list`, `tuple` and `dict`. Strings, bytes, sets, numbers and `None` are leaves.
- For a dict, only the values are visited, in insertion order. Keys stay as they are.
- Empty containers add no leaves, and `rebuild` keeps them, with their type.
- A lone leaf: `flatten(5) == [5]` and `rebuild(5, [9]) == 9`.
- Too few or too many leaves: raise `ValueError`.
- `rebuild` returns new containers and never changes `obj`. `leaves` can be any iterable, including a
  generator. A replacement value that is itself a container is placed as is: do not descend into it.

</details>

## Follow-ups to answer aloud

1. Why is one shared iterator easier than passing an index up and down the recursion?
2. How would you report *where* each leaf lives, for example `[0]`, `[1][1][0]`, `["k"]`? What does that
   make possible? (Setting one leaf by path. The same idea as a file path in a tree.)
3. The structure is 100,000 levels deep. What breaks, and how do you fix it?
4. How would you support a new container type without editing these functions? (A registry that maps a
   type to a "children" function and a "build from children" function.)
5. Can the same object appear twice, or contain itself? How would you detect a cycle? (A set of `id()`s on
   the current path.)
