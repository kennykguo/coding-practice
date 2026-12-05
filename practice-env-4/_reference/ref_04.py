"""Reference for 04-flatten-rebuild."""
BUG = None
BUGS = ["tuples_become_lists", "strings_split", "keys_flattened", "extra_leaves_ok", "short_wrong_error",
        "mutates_input", "drops_empty", "dict_sorted", "shallow_only", "none_skipped"]


def _is_namedtuple(obj):
    return isinstance(obj, tuple) and hasattr(obj, "_fields")


def flatten(obj):
    out = []

    def visit(x, depth):
        if BUG == "strings_split" and isinstance(x, str) and len(x) > 1:
            out.extend(x)
        elif BUG == "shallow_only" and depth > 1:
            out.append(x)
        elif isinstance(x, (list, tuple)):
            for item in x:
                visit(item, depth + 1)
        elif isinstance(x, dict):
            for key in (sorted(x, key=repr) if BUG == "dict_sorted" else x):
                if BUG == "keys_flattened":
                    out.append(key)
                visit(x[key], depth + 1)
        elif BUG == "none_skipped" and x is None:
            pass
        else:
            out.append(x)

    visit(obj, 0)
    return out


def rebuild(obj, leaves):
    it = iter(leaves)

    def visit(x):
        if isinstance(x, list):
            if BUG == "mutates_input":
                x[:] = [visit(i) for i in x]
                return x
            return [visit(i) for i in x]
        if isinstance(x, tuple):
            items = [visit(i) for i in x]
            if BUG == "tuples_become_lists":
                return items
            return type(x)(*items) if _is_namedtuple(x) else tuple(items)
        if isinstance(x, dict):
            return {k: visit(v) for k, v in x.items()}
        try:
            return next(it)
        except StopIteration:
            if BUG == "short_wrong_error":
                raise IndexError("ran out") from None
            raise ValueError("not enough leaves") from None

    result = visit(obj)
    if BUG == "drops_empty":
        result = _strip(result)
    if BUG != "extra_leaves_ok" and next(it, _END) is not _END:
        raise ValueError("too many leaves")
    return result


_END = object()


def _strip(x):
    if isinstance(x, list):
        return [_strip(i) for i in x if i != [] and i != () and i != {}]
    return x
