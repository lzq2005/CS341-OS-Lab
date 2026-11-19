"""Print and check the queue transitions used in Member 1's presentation."""

import argparse
import importlib.util
from pathlib import Path


def load_algorithm(repo):
    source = repo / "src" / "algorithms" / "s3fifo.py"
    spec = importlib.util.spec_from_file_location("member1_demo_algorithm", source)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.S3FIFO


def run_case(algorithm, ratio, keys):
    cache = algorithm(capacity=4, small_ratio=ratio)
    print(f"capacity=4, small_ratio={ratio}")
    print("step\tkey\thit\tsmall\tmain\tghost\tfrequencies")
    for step, key in enumerate(keys, 1):
        hit = cache.access(key)
        state = cache.debug_state()
        print(step, key, hit, state["small"], state["main"], state["ghost"],
              state["frequencies"], sep="\t")
    print(f"hits={cache.hits}, misses={cache.misses}")
    return cache


def main():
    folder = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, help="path to the team repository")
    args = parser.parse_args()
    candidates = (folder.parent / "CS341-OS-Lab", folder.parents[1])
    repo = args.repo or next(
        (path for path in candidates if (path / "src/algorithms/s3fifo.py").is_file()),
        None,
    )
    if repo is None or not (repo / "src/algorithms/s3fifo.py").is_file():
        parser.error("provide --repo pointing to a checkout of CS341-OS-Lab")
    algorithm = load_algorithm(repo)
    cache = run_case(algorithm, 0.25, (0, 0, 0, 1, 2, 3, 4, 1, 1))
    assert (cache.hits, cache.misses) == (3, 6)
    assert cache.debug_state()["main"] == [0, 1]
    print()
    cache = run_case(algorithm, 0.50, (0, 1, 2, 3, 4, 0, 1, 2, 0, 5))
    assert (cache.hits, cache.misses) == (1, 9)
    assert cache.debug_state()["main"] == [2, 0]
    print("Both queue demonstrations passed.")


if __name__ == "__main__":
    main()
