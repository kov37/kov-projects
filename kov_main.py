#!/usr/bin/env python3
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from kov.kov import Kov


def main():
    kov = Kov("config.yaml")
    kov.run()


if __name__ == "__main__":
    main()
