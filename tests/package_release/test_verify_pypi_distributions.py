from hashlib import sha256
import json

import pytest

from scripts import verify_pypi_distributions as verifier


@pytest.mark.parametrize("index, api_host, file_host", [
    ("pypi", "pypi.org", "files.pythonhosted.org"),
    ("testpypi", "test.pypi.org", "test-files.pythonhosted.org"),
])
@pytest.mark.parametrize("failure", [None, "metadata", "download", "missing", "wrong_origin"])
def test_verifies_both_artifacts_before_making_the_wheel_available(
    tmp_path, monkeypatch, failure, index, api_host, file_host,
):
    version = "0.3.8"
    reference = tmp_path / "reference"
    reference.mkdir()
    files = {
        "arancel_mx-0.3.8-py3-none-any.whl": b"a wheel",
        "arancel_mx-0.3.8.tar.gz": b"an sdist",
    }
    (reference / "SHA256SUMS.package").write_text(
        "".join(f"{sha256(content).hexdigest()}  {name}\n" for name, content in files.items()),
        encoding="ascii",
    )
    records = []
    for name, content in files.items():
        (reference / name).write_bytes(content)
        records.append({
            "filename": name,
            "digests": {"sha256": sha256(content).hexdigest()},
            "url": f"https://{file_host}/packages/{name}",
        })
    if failure == "metadata":
        records[0]["digests"]["sha256"] = "0" * 64
    elif failure == "missing":
        records.pop()
    elif failure == "wrong_origin":
        records[0]["url"] = "https://example.com/" + records[0]["filename"]
    downloads = []

    def read_url(url, *, limit):
        if url.startswith(f"https://{api_host}/"):
            return json.dumps({"urls": records}).encode()
        assert url.startswith(f"https://{file_host}/")
        name = url.rsplit("/", 1)[1]
        downloads.append(name)
        assert limit == len(files[name])
        return b"wrong" if failure == "download" and name.endswith("tar.gz") else files[name]

    monkeypatch.setattr(verifier, "_read_url", read_url)
    public = tmp_path / "public"
    if failure is None:
        verifier.verify_distributions(version, reference, public, index=index)
        assert {asset.name: asset.read_bytes() for asset in public.iterdir()} == files
    elif failure == "missing":
        with pytest.raises(verifier.PublicationPending):
            verifier.verify_distributions(version, reference, public, index=index)
    elif failure == "wrong_origin":
        with pytest.raises(ValueError, match="invalid PyPI distribution origin"):
            verifier.verify_distributions(version, reference, public, index=index)
    else:
        with pytest.raises(ValueError, match="differs from the build-once"):
            verifier.verify_distributions(version, reference, public, index=index)
    if failure is not None:
        assert not public.exists()
    if failure in {"missing", "metadata", "wrong_origin"}:
        assert downloads == []


@pytest.mark.parametrize(("failures", "status", "calls"), [
    ([verifier.PublicationPending("pending")], 0, 2),
    ([verifier.PublicationPending("pending")] * 2, 1, 2),
    ([ValueError("wrong digest")], 1, 1),
])
def test_only_retries_index_propagation(failures, status, calls, tmp_path, monkeypatch):
    index_calls = []
    delays = []
    pending = iter(failures)

    def verify(version, build, destination, *, index):
        assert version == "0.3.8"
        index_calls.append(index)
        if (failure := next(pending, None)) is not None:
            raise failure

    monkeypatch.setattr(verifier, "verify_distributions", verify)
    monkeypatch.setattr(verifier.time, "sleep", delays.append)
    assert verifier.main([
        "0.3.8", "--build", str(tmp_path), "--destination", str(tmp_path / "verified"),
        "--index", "testpypi", "--attempts", "2", "--delay-seconds", "1",
    ]) == status
    assert index_calls == ["testpypi"] * calls
    assert delays == ([1] if calls == 2 else [])


@pytest.mark.parametrize("error", [
    ConnectionResetError("reset by peer"),
    verifier.HTTPException("incomplete read"),
    TimeoutError("timed out"),
])
def test_transport_failures_mid_response_are_retryable(error, monkeypatch):
    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def geturl(self):
            return "https://pypi.org/pypi/arancel-mx/0.3.8/json"

        def read(self, limit):
            raise error

    monkeypatch.setattr(verifier, "urlopen", lambda url, timeout: Response())
    with pytest.raises(verifier.PublicationPending):
        verifier._read_url("https://pypi.org/pypi/arancel-mx/0.3.8/json", limit=10)


def test_a_redirect_to_another_origin_is_not_retried(monkeypatch):
    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def geturl(self):
            return "https://example.com/elsewhere"

    monkeypatch.setattr(verifier, "urlopen", lambda url, timeout: Response())
    with pytest.raises(ValueError, match="different origin"):
        verifier._read_url("https://pypi.org/pypi/arancel-mx/0.3.8/json", limit=10)
