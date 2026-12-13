import hashlib

import pytest

from oap import data


def test_check_accepts_the_right_bytes_and_rejects_others(tmp_path):
    f = tmp_path / "x.csv"
    f.write_bytes(b"order_id,correct\n1,1\n")
    data.check(f, hashlib.sha256(f.read_bytes()).hexdigest())
    with pytest.raises(ValueError, match="not the release"):
        data.check(f, "0" * 64)


def test_fetch_does_not_download_when_the_file_is_present(tmp_path, monkeypatch):
    f = tmp_path / "x.csv"
    f.write_bytes(b"a\n")
    monkeypatch.setattr(data.urllib.request, "urlretrieve", lambda *a: pytest.fail("downloaded"))
    monkeypatch.setattr(data, "check", lambda path: None)
    assert data.fetch(f) == f
