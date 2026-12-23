"""Build the prospective commitments without training any participant."""
import argparse
import json
from concurrent.futures import ProcessPoolExecutor

from .m3_design import allocation
from .m3_run import ALLOC, BLOCKS, LOCK, publish, source_hashes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--allocations-only", action="store_true")
    args = parser.parse_args()
    if not ALLOC.exists() or args.allocations_only:
        with ProcessPoolExecutor(max_workers=4) as pool:
            rows = [f"{b},{h}\n" for b,h in enumerate(pool.map(allocation, range(BLOCKS)))]
        publish(ALLOC, ("block,sha256\n"+"".join(rows)).encode())
    if not args.allocations_only:
        publish(LOCK, (json.dumps(source_hashes(), sort_keys=True, indent=2)+"\n").encode())


if __name__ == "__main__":
    main()
