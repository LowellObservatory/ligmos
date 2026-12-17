"""Unit tests for ligmos.utils.files directory helpers (tmp_path based)."""
import pytest

from ligmos.utils import files


def test_check_dir_existing(tmp_path):
    ok, fqloc = files.checkDir(str(tmp_path))
    assert ok is True
    assert fqloc == str(tmp_path)


def test_check_dir_missing(tmp_path):
    ok, fqloc = files.checkDir(str(tmp_path / "no_such_dir"))
    assert ok is False


def test_check_out_dir_creates_and_lists(tmp_path):
    out = tmp_path / "out" / "nested"
    out.mkdir(parents=True)
    (out / "b.fits").write_bytes(b"x")
    (out / "a.fits").write_bytes(b"x")

    listing = files.checkOutDir(str(out), getList=True)
    assert listing == ["a.fits", "b.fits"]  # sorted basenames


def test_check_out_dir_no_list(tmp_path):
    out = str(tmp_path / "out2")
    assert files.checkOutDir(out, getList=False) is None
    assert (tmp_path / "out2").is_dir()


def test_get_dir_listing_bad_comptype_raises(tmp_path):
    # Regression: an unknown comptype used to fall off the if/elif and
    # crash with UnboundLocalError on `return recentmod`.
    with pytest.raises(ValueError, match="comptype"):
        files.getDirListing(str(tmp_path), comptype="bogus")
