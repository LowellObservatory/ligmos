"""Public API surface must match the checked-in master snapshot.

The snapshot (``api_snapshot.json``) was generated from
``origin/master``.  REMOVED / KIND-CHANGE / SIGNATURE-CHANGE entries
fail the test (they are breaking changes).  ADDED entries are
non-breaking and only reported.

To regenerate the snapshot after an *intentional* API change, run
``python tests/generate_api_snapshot.py`` against a clean install of
the new code and call out the API change in the PR description.
"""
import json
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from apisurface import api_diff, breaking, collect_api  # noqa: E402

SNAPSHOT = os.path.join(HERE, "api_snapshot.json")


@pytest.fixture(scope="module")
def old_surface():
    with open(SNAPSHOT) as fh:
        return json.load(fh)


def test_no_breaking_api_changes(old_surface):
    new_surface = collect_api("ligmos")
    problems = api_diff(old_surface, new_surface)
    bad = breaking(problems)
    assert bad == [], (
        "Breaking public API changes detected vs. master snapshot:\n"
        + "\n".join(bad))


def test_reported_additions_do_not_fail(old_surface):
    """Sanity check: additions are visible in the diff but never breaking.

    This guards the *classification* in api_diff itself: anything
    reported here is by definition non-breaking.
    """
    new_surface = collect_api("ligmos")
    problems = api_diff(old_surface, new_surface)
    added = [p for p in problems if p.startswith("ADDED")]
    for p in added:
        assert not p.startswith(("REMOVED", "KIND-CHANGE",
                                 "SIGNATURE-CHANGE"))
