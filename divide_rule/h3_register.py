"""Prospective H3 metadata, without agent training or evaluation."""

import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from .h3_run import BLOCKS, LOCK, publish, source_hashes
from .h3_train import allocation_digest


def main():
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows = [f"{b},{digest}\n" for b, digest in
                enumerate(pool.map(allocation_digest, range(BLOCKS), chunksize=8))]
    publish(Path("configs/h3-allocations.csv"), ("block,sha256\n"+"".join(rows)).encode())
    publish(LOCK, (json.dumps(source_hashes(), indent=2, sort_keys=True)+"\n").encode())


if __name__ == "__main__":
    main()
