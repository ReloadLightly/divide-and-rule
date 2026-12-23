"""Prepare M3b prospective metadata without instantiating any experimental learner."""
import argparse
from .m3b_run import BLOCKS, ALLOC, LOCK, allocation, jsonline, publish, sources


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--allocations-only", action="store_true")
    args=parser.parse_args()
    rows=[f"{i},{allocation(i)}\n" for i in range(BLOCKS)]
    publish(ALLOC, ("block,sha256\n"+"".join(rows)).encode())
    if not args.allocations_only:
        publish(LOCK,jsonline(sources()))
