"""Equal-size object cache based on S3-FIFO (Yang et al., SOSP 2023, §4.1)."""

from collections import OrderedDict
from numbers import Real


class S3FIFO:
    """Track hits and misses for a cache whose capacity is measured in objects."""

    def __init__(self, capacity: int, small_ratio: float = 0.10) -> None:
        # Check the capacity and Small queue ratio before creating the cache.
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
        # Give each queue a target of at least one object.
        # These are targets; the total resident count is limited by capacity.
        self._small_target = max(1, min(capacity - 1, int(capacity * small_ratio)))
        self._main_target = capacity - self._small_target
        # OrderedDict keeps the oldest entry at the front and the newest at the end.
        # Small and Main store object IDs and frequency counters.
        self._small: OrderedDict[int, int] = OrderedDict()
        self._main: OrderedDict[int, int] = OrderedDict()
        # Ghost stores only IDs of objects evicted from Small.
        self._ghost: OrderedDict[int, None] = OrderedDict()
        # Start the total hit and miss counts at zero.
        self.hits = 0
        self.misses = 0

    # Properties allow reading these values without calling a method.
    @property
    def capacity(self) -> int:
        return self._capacity

    @property
    def small_ratio(self) -> float:
        return self._small_ratio

    @property
    def miss_ratio(self) -> float:
        # Avoid division by zero before the first access.
        total = self.hits + self.misses
        return self.misses / total if total else 0.0

    def debug_state(self) -> dict:
        """Return a detached snapshot of queue order, frequencies, and targets."""
        # Return new lists and a new frequency map for tests and debugging.
        # The capacity fields below report targets, not current queue lengths.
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
        # Object IDs must be non-negative integers.
        if type(key) is not int:
            raise TypeError("key must be an integer")
        if key < 0:
            raise ValueError("key must be non-negative")

        # Check Small first, then Main. A frequency of zero is still a hit.
        for queue in (self._small, self._main):
            frequency = queue.get(key)
            if frequency is not None:
                # Increase the counter up to 3 without changing queue order.
                queue[key] = min(frequency + 1, 3)
                self.hits += 1
                return True

        # Save the Ghost match before eviction can change the history.
        # A Ghost match is still a cache miss.
        ghost_hit = key in self._ghost
        if ghost_hit:
            # Remove the history entry because the object will be cached again.
            del self._ghost[key]

        # Make room only when Small and Main together fill the cache.
        if len(self._small) + len(self._main) == self._capacity:
            if len(self._small) >= self._small_target:
                self._evict_small()
            else:
                self._evict_main()

        # Ghost matches enter Main; other new objects enter Small.
        # New entries start with a frequency of zero.
        destination = self._main if ghost_hit else self._small
        destination[key] = 0
        self.misses += 1
        return False

    def _evict_small(self) -> None:
        while self._small:
            # Remove the oldest Small entry and inspect its frequency.
            key, frequency = self._small.popitem(last=False)
            if frequency < 2:
                # Evict a low-frequency object and remember its ID in Ghost.
                self._ghost[key] = None
                if len(self._ghost) > self._main_target:
                    # Keep Ghost bounded by removing its oldest history entry.
                    self._ghost.popitem(last=False)
                return

            # Promote an object with at least two hits and reset its counter.
            self._main[key] = 0
            if len(self._main) > self._main_target:
                self._evict_main()
            # Continue checking Small after promotion; there is no return here.

    def _evict_main(self) -> None:
        while self._main:
            # Remove the oldest Main entry.
            key, frequency = self._main.popitem(last=False)
            if frequency == 0:
                # Evict it permanently. Main evictions do not enter Ghost.
                return
            # Give it another chance: reduce the counter and move it to the tail.
            self._main[key] = frequency - 1
