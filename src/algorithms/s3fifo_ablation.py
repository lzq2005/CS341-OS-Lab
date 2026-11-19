"""Week 3 research variants of the accepted Python S3-FIFO implementation."""

from src.algorithms.s3fifo import S3FIFO


class WithoutGhost(S3FIFO):
    """Discard unpromoted Small evictees and admit every miss through Small."""

    def _evict_small(self) -> None:
        while self._small:
            key, frequency = self._small.popitem(last=False)
            if frequency < 2:
                # Ghost stays empty, so inherited access always admits to Small.
                return

            self._main[key] = 0
            if len(self._main) > self._main_target:
                self._evict_main()


class WithoutPromotion(S3FIFO):
    """Send every Small evictee to Ghost, regardless of its hit count."""

    def _evict_small(self) -> None:
        key, _ = self._small.popitem(last=False)
        self._ghost[key] = None
        if len(self._ghost) > self._main_target:
            self._ghost.popitem(last=False)


class WithoutMainFrequencyProtection(S3FIFO):
    """Evict the oldest Main resident even when its frequency is positive."""

    def _evict_main(self) -> None:
        self._main.popitem(last=False)
