"""FIFO baseline cache. Capacity is measured in number of objects.

Follows docs/algorithm_interface.md: ``FIFO(capacity=100)``, ``access(key) -> bool``.
A hit never changes the order; the earliest inserted object is evicted.
"""

from collections import deque


class FIFO:
    def __init__(self, capacity: int = 100) -> None:
        if type(capacity) is not int:
            raise TypeError("capacity must be an integer")
        if capacity < 1:
            raise ValueError("capacity must be at least 1")
        self._capacity = capacity
        self._queue = deque()   # oldest on the left, newest on the right
        self._members = set()   # O(1) membership test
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
        """Detached snapshot: resident keys from oldest to newest."""
        return {"queue": list(self._queue)}

    def __contains__(self, key) -> bool:
        return key in self._members

    def __len__(self) -> int:
        return len(self._queue)

    def access(self, key: int) -> bool:
        """Return True for a hit, False for a miss."""
        if type(key) is not int:
            raise TypeError("key must be an integer")
        if key < 0:
            raise ValueError("key must be non-negative")

        if key in self._members:
            self.hits += 1
            return True

        self.misses += 1
        if len(self._queue) >= self._capacity:
            self._members.discard(self._queue.popleft())
        self._queue.append(key)
        self._members.add(key)
        return False
