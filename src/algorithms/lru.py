"""LRU baseline cache. Capacity is measured in number of objects.

Follows docs/algorithm_interface.md: ``LRU(capacity=100)``, ``access(key) -> bool``.
A hit moves the object to the most-recently-used end; the least recently used
object is evicted.
"""

from collections import OrderedDict


class LRU:
    def __init__(self, capacity: int = 100) -> None:
        if type(capacity) is not int:
            raise TypeError("capacity must be an integer")
        if capacity < 1:
            raise ValueError("capacity must be at least 1")
        self._capacity = capacity
        self._cache = OrderedDict()   # least recently used at the front
        self.hits = 0
        self.misses = 0

    @property
    def capacity(self) -> int:
        return self._capacity

    @property
    def miss_ratio(self) -> float:
        total = self.hits + self.misses
        return self.misses / total if total else 0.0

    def debug_state(self) -> dict:
        """Detached snapshot: resident keys from least to most recently used."""
        return {"queue": list(self._cache)}

    def __contains__(self, key) -> bool:
        return key in self._cache

    def __len__(self) -> int:
        return len(self._cache)

    def access(self, key: int) -> bool:
        """Return True for a hit, False for a miss."""
        if type(key) is not int:
            raise TypeError("key must be an integer")
        if key < 0:
            raise ValueError("key must be non-negative")

        if key in self._cache:
            self._cache.move_to_end(key)
            self.hits += 1
            return True

        self.misses += 1
        if len(self._cache) >= self._capacity:
            self._cache.popitem(last=False)
        self._cache[key] = True
        return False
