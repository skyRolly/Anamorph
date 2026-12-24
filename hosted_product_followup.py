#!/usr/bin/env python3
"""Recheck only the corrected candidate staging prefix on native Windows."""

import argparse
from hashlib import sha256
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from hosted_probe import load


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workflow", type=Path)
    parser.add_argument("selector", type=Path)
    parser.add_argument("product_fixture", type=Path)
    parser.add_argument("launch_fixture", type=Path)
    args = parser.parse_args()
    common = load(args.launch_fixture)
    test = load(args.product_fixture, "windows_product_discovery_tests")
    common.require(sys.platform == "win32", "A native Windows runner is required")
    for path in vars(args).values():
        print(f"{path.name}: {sha256(path.read_bytes()).hexdigest()}")
    with TemporaryDirectory(prefix="anamorph-product-followup-") as directory:
        root = Path(directory) / "checkout with [spaces] & punctuation"
        test.verify_staging(root, args.workflow.read_text(encoding="utf-8"), args.selector.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
