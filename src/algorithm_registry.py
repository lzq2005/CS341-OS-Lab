"""Discover only member-owned implementation modules; fail closed on missing code."""

import hashlib
import importlib
from dataclasses import dataclass, field
from pathlib import Path

from src import algorithm_adapters

ALGORITHMS = {
    "FIFO": ("src.algorithms.fifo", "FIFO", "Member 3"),
    "LRU": ("src.algorithms.lru", "LRU", "Member 3"),
    "S3FIFO": ("src.algorithms.s3fifo", "S3FIFO", "Member 1"),
}
PROJECT_ROOT = Path(__file__).resolve().parents[1]


class AlgorithmUnavailableError(RuntimeError):
    pass


@dataclass
class Registration:
    name: str
    module: str
    class_name: str
    owner: str
    status: str = "PENDING"
    reason: str = "implementation file not provided"
    source_sha256: str | None = None
    implementation: object = field(default=None, repr=False)
    checks: list = field(default_factory=list)

    def create(self, capacity, small_ratio=0.10):
        if self.implementation is None:
            raise AlgorithmUnavailableError(f"{self.name}: {self.reason}")
        builder = algorithm_adapters.BUILDERS.get(self.name)
        if builder:
            cache = builder(self.implementation, capacity, small_ratio)
        else:
            kwargs = {"capacity": capacity}
            if self.name == "S3FIFO":
                kwargs["small_ratio"] = small_ratio
            cache = self.implementation(**kwargs)
        if isinstance(cache, type) or not callable(getattr(cache, "access", None)):
            raise TypeError("implementation must expose cache.access(key)")
        if getattr(cache, "capacity", capacity) != capacity:
            raise ValueError("implementation capacity differs from requested capacity")
        if self.name == "S3FIFO" and getattr(cache, "small_ratio", small_ratio) != small_ratio:
            raise ValueError("implementation small_ratio differs from requested ratio")
        return cache

    def factory(self, capacity, small_ratio=0.10):
        if self.status != "READY":
            raise AlgorithmUnavailableError(f"{self.name}: {self.status}: {self.reason}")
        return lambda: self.create(capacity, small_ratio)

    def record(self):
        return {key: value for key, value in vars(self).items() if key != "implementation"}


def discover_algorithms():
    registrations = {}
    importlib.invalidate_caches()
    for name, (module, class_name, owner) in ALGORITHMS.items():
        registration = Registration(name, module, class_name, owner)
        registrations[name] = registration
        path = PROJECT_ROOT / Path(*module.split(".")).with_suffix(".py")
        if not path.is_file():
            continue
        registration.source_sha256 = hashlib.sha256(path.read_bytes()).hexdigest()
        try:
            implementation = getattr(importlib.import_module(module), class_name)
            if not isinstance(implementation, type) or implementation.__module__ != module:
                raise TypeError("register the member implementation class, not a test/import alias")
            registration.implementation = implementation
            registration.status = "UNVALIDATED"
            registration.reason = "implementation found; validation has not run"
        except Exception as error:
            registration.status = "ERROR"
            registration.reason = f"{type(error).__name__}: {error}"
    return registrations
