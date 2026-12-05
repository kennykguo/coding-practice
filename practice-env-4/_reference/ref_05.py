"""Reference for 05-kv-transactions. Undo logs: begin() is O(1), no copy of the store."""
BUG = None
BUGS = ["commit_all", "rollback_all", "delete_not_undone", "no_tx_returns_true", "commit_loses_undo",
        "get_missing_raises", "delete_returns_none", "rollback_keeps_new_keys", "undo_latest_value",
        "delete_missing_true"]

_MISSING = object()


class KV:
    def __init__(self):
        self._data = {}
        self._undo = []          # one dict per open transaction: key -> value before its first write

    def _remember(self, key):
        if self._undo:
            log = self._undo[-1]
            if BUG == "undo_latest_value":
                log[key] = self._data.get(key, _MISSING)
            else:
                log.setdefault(key, self._data.get(key, _MISSING))

    def get(self, key):
        if BUG == "get_missing_raises":
            return self._data[key]
        return self._data.get(key)

    def set(self, key, value):
        self._remember(key)
        self._data[key] = value

    def delete(self, key):
        if key not in self._data:
            return BUG == "delete_missing_true"
        if BUG != "delete_not_undone":
            self._remember(key)
        del self._data[key]
        return None if BUG == "delete_returns_none" else True

    def begin(self):
        self._undo.append({})

    def commit(self):
        if not self._undo:
            return BUG == "no_tx_returns_true"
        log = self._undo.pop()
        if BUG == "commit_all":
            self._undo.clear()
        elif self._undo and BUG != "commit_loses_undo":
            parent = self._undo[-1]
            for key, old in log.items():
                parent.setdefault(key, old)      # the parent keeps its own, older value
        return True

    def rollback(self):
        if not self._undo:
            return BUG == "no_tx_returns_true"
        while self._undo:
            log = self._undo.pop()
            for key, old in log.items():
                if old is _MISSING:
                    if BUG != "rollback_keeps_new_keys":
                        self._data.pop(key, None)
                else:
                    self._data[key] = old
            if BUG != "rollback_all":
                break
        return True
