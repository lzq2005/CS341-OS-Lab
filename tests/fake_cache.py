"""Test doubles only: these are NOT cache eviction algorithms."""


class FakeCache:
    """Alternate scripted Miss/Hit responses, regardless of request IDs.

    capacity is metadata only. There is no storage, admission or eviction.
    Ratios from this fake must never be used as replication evidence.
    """

    def __init__(self, capacity=100):
        self.capacity = capacity
        self.requests = []

    def access(self, key):
        self.requests.append(key)
        return len(self.requests) % 2 == 0
