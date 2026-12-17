"""Unit tests for ligmos.utils.hashes (file-backed, uses tmp_path)."""
import hashlib
import os

from ligmos.utils import hashes


def _make_file(tmp_path, content=b"ligmos hash test content"):
    p = tmp_path / "data.bin"
    p.write_bytes(content)
    return str(p), content


def test_hashfunc_sha256_matches_hashlib(tmp_path):
    fname, content = _make_file(tmp_path)
    hasher = hashes.hashfunc(fname, htype="sha256")
    assert hasher.hexdigest() == hashlib.sha256(content).hexdigest()


def test_hashfunc_sha3_256_matches_hashlib(tmp_path):
    # Regression: the sha3 branches assigned hashlib.sha3_256 (the
    # class) without calling it, so any sha3_256/sha3_512 request
    # raised AttributeError on the first chunk.
    fname, content = _make_file(tmp_path)
    hasher = hashes.hashfunc(fname, htype="sha3_256")
    assert hasher.hexdigest() == hashlib.sha3_256(content).hexdigest()


def test_hashfunc_sha3_512_matches_hashlib(tmp_path):
    fname, content = _make_file(tmp_path)
    hasher = hashes.hashfunc(fname, htype="sha3_512")
    assert hasher.hexdigest() == hashlib.sha3_512(content).hexdigest()


def test_hashfunc_sha1_matches_hashlib(tmp_path):
    fname, content = _make_file(tmp_path)
    hasher = hashes.hashfunc(fname, htype="sha1")
    assert hasher.hexdigest() == hashlib.sha1(content).hexdigest()


def test_hashfunc_small_block_size(tmp_path):
    fname, content = _make_file(tmp_path, b"x" * 10000)
    hasher = hashes.hashfunc(fname, bsize=777, htype="sha256")
    assert hasher.hexdigest() == hashlib.sha256(content).hexdigest()


def test_hashfunc_unknown_type_falls_back_to_sha1(tmp_path, capsys):
    fname, content = _make_file(tmp_path)
    hasher = hashes.hashfunc(fname, htype="bogus", debug=True)
    assert hasher.hexdigest() == hashlib.sha1(content).hexdigest()


def test_read_write_hash_file_roundtrip(tmp_path):
    hfile = str(tmp_path / "hashes.csv")
    md = {"/data/a.fits": "abc123", "/data/b.fits": "def456"}
    assert hashes.writeHashFile(md, hfile) is True
    back = hashes.readHashFile(hfile)
    assert back == md


def test_read_hash_file_basenamed(tmp_path):
    hfile = str(tmp_path / "hashes.csv")
    md = {"/data/deep/dir/a.fits": "abc123"}
    hashes.writeHashFile(md, hfile)
    back = hashes.readHashFile(hfile, basenamed=True)
    assert back == {"a.fits": "abc123"}


def test_read_hash_file_missing_returns_empty(tmp_path):
    assert hashes.readHashFile(str(tmp_path / "nope.csv")) == {}


def test_write_hash_file_empty_returns_false(tmp_path):
    assert hashes.writeHashFile({}, str(tmp_path / "empty.csv")) is False


def test_read_hash_file_skips_short_rows(tmp_path):
    # Regression: a blank (or truncated) CSV row raised IndexError
    # instead of being skipped.
    hfile = str(tmp_path / "hashes.csv")
    with open(hfile, "w", encoding="utf-8") as f:
        f.write("/data/a.fits,abc123\n\n/data/b.fits,def456\n")
    back = hashes.readHashFile(hfile)
    assert back == {"/data/a.fits": "abc123", "/data/b.fits": "def456"}
