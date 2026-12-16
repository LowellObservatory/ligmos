"""Regenerate tests/api_snapshot.json from the currently installed ligmos.

Usage (from the repository root):

    python tests/generate_api_snapshot.py [--out PATH]

The snapshot is generated from whatever ``ligmos`` is importable in the
current environment.  For the checked-in baseline it must be run against
a pristine ``origin/master`` install (e.g. in a scratch venv) so that
the snapshot reflects the pre-change public API.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from apisurface import collect_api  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out",
        default=os.path.join(HERE, "api_snapshot.json"),
        help="Path of the snapshot file to write (default: tests/api_snapshot.json)",
    )
    args = parser.parse_args()

    surface = collect_api("ligmos")
    with open(args.out, "w") as fh:
        json.dump(surface, fh, indent=2, sort_keys=True)
        fh.write("\n")

    nfuncs = 0
    nclasses = 0
    for entries in surface.values():
        for entry in entries.values():
            if entry["kind"] == "function":
                nfuncs += 1
            else:
                nclasses += 1
    print("Wrote %s (%d modules, %d functions, %d classes)"
          % (args.out, len(surface), nfuncs, nclasses))


if __name__ == "__main__":
    main()
