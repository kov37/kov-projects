#!/usr/bin/env python3
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from kov.kov_cached import CachedKov


def main():
    kov = CachedKov("config.yaml")
    kov.run()


if __name__ == "__main__":
    main()
