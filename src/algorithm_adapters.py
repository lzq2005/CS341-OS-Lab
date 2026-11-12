"""Compatibility hooks only; no eviction algorithms or inferred hit semantics.

Members may add a builder/snapshot callback here without changing their code.
Builders: (implementation_class, capacity, small_ratio) -> compatible cache.
Snapshots: (compatible_cache) -> the read-only state described in the docs.
"""

BUILDERS = {}
SNAPSHOTS = {}


class AccessAdapter:
    """Explicitly adapt another method returning a bool (optionally inverted).

    Never infer hits from counters, truthiness or Ghost membership. A snapshot
    hook can inspect adapter.backend when validation needs resident state.
    """

    def __init__(self, backend, *, capacity, method="access", true_means_hit=True,
                 small_ratio=None):
        if type(true_means_hit) is not bool:
            raise TypeError("true_means_hit must be bool")
        if not callable(getattr(backend, method, None)):
            raise TypeError("backend method must be callable")
        self.backend = backend
        self.capacity = capacity
        self._method = method
        self._true_means_hit = true_means_hit
        if small_ratio is not None:
            self.small_ratio = small_ratio

    def access(self, key):
        result = getattr(self.backend, self._method)(key)
        if type(result) is not bool:
            raise TypeError("adapted method must return bool")
        return result if self._true_means_hit else not result
