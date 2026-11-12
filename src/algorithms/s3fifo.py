"""Equal-size object cache based on S3-FIFO (Yang et al., SOSP 2023, §4.1)."""

from collections import OrderedDict
from numbers import Real


class S3FIFO:
    """Track hits and misses for a cache whose capacity is measured in objects."""

    def __init__(self, capacity: int, small_ratio: float = 0.10) -> None:
        if type(capacity) is not int:
            raise TypeError("capacity must be an integer")
        if capacity < 2:
            raise ValueError("capacity must be at least 2")
        if isinstance(small_ratio, bool) or not isinstance(small_ratio, Real):
            raise TypeError("small_ratio must be a real number")
        if not 0 < small_ratio < 1:
            raise ValueError("small_ratio must be between 0 and 1")

        self._capacity = capacity
        self._small_ratio = small_ratio
        self._small_target = max(1, min(capacity - 1, int(capacity * small_ratio)))
        self._main_target = capacity - self._small_target
        # OrderedDict keeps the oldest entry at the front and the newest at the end.
        self._small: OrderedDict[int, int] = OrderedDict()
        self._main: OrderedDict[int, int] = OrderedDict()
        self._ghost: OrderedDict[int, None] = OrderedDict()
        self.hits = 0
        self.misses = 0

    @property
    def capacity(self) -> int:
        return self._capacity

    @property
    def small_ratio(self) -> float:
        return self._small_ratio

    @property
    def miss_ratio(self) -> float:
        total = self.hits + self.misses
        return self.misses / total if total else 0.0

    def debug_state(self) -> dict:
        """Return a detached snapshot of queue order, frequencies, and targets."""
        return {
            "small": list(self._small),
            "main": list(self._main),
            "ghost": list(self._ghost),
            "frequencies": {**self._small, **self._main},
            "small_capacity": self._small_target,
            "main_capacity": self._main_target,
        }

    def access(self, key: int) -> bool:
        """Return True for a resident hit and False for any miss, including Ghost."""
        if type(key) is not int:
            raise TypeError("key must be an integer")
        if key < 0:
            raise ValueError("key must be non-negative")

        for queue in (self._small, self._main):
            frequency = queue.get(key)
            if frequency is not None:
                queue[key] = min(frequency + 1, 3)
                self.hits += 1
                return True

        # Latch the history hit before eviction can change the ghost queue.
        ghost_hit = key in self._ghost
        if ghost_hit:
            del self._ghost[key]

        if len(self._small) + len(self._main) == self._capacity:
            if len(self._small) >= self._small_target:
                self._evict_small()
            else:
                self._evict_main()

        destination = self._main if ghost_hit else self._small
        destination[key] = 0
        self.misses += 1
        return False

    def _evict_small(self) -> None:
        while self._small:
            key, frequency = self._small.popitem(last=False)
            if frequency < 2:
                self._ghost[key] = None
                if len(self._ghost) > self._main_target:
                    self._ghost.popitem(last=False)
                return

            self._main[key] = 0
            if len(self._main) > self._main_target:
                self._evict_main()

    def _evict_main(self) -> None:
        while self._main:
            key, frequency = self._main.popitem(last=False)
            if frequency == 0:
                return
            self._main[key] = frequency - 1
