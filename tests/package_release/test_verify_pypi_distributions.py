from hashlib import sha256
import json

import pytest

from scripts import verify_pypi_distributions as verifier


@pytest.mark.parametrize("failure", [None, "metadata", "download", "missing"])
def test_verifies_both_artifacts_before_making_the_wheel_available(tmp_path, monkeypatch, failure):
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
            "url": f"https://files.pythonhosted.org/packages/{name}",
        })
    if failure == "metadata":
        records[0]["digests"]["sha256"] = "0" * 64
    elif failure == "missing":
        records.pop()
    downloads = []

    def read_url(url, *, limit):
        if url.startswith("https://pypi.org/"):
            return json.dumps({"urls": records}).encode()
        name = url.rsplit("/", 1)[1]
        downloads.append(name)
        assert limit == len(files[name])
        return b"wrong" if failure == "download" and name.endswith("tar.gz") else files[name]

    monkeypatch.setattr(verifier, "_read_url", read_url)
    public = tmp_path / "public"
    if failure is None:
        verifier.verify_distributions(version, reference, public)
        assert {asset.name: asset.read_bytes() for asset in public.iterdir()} == files
    elif failure == "missing":
        with pytest.raises(verifier.PublicationPending):
            verifier.verify_distributions(version, reference, public)
    else:
        with pytest.raises(ValueError, match="differs from the build-once"):
            verifier.verify_distributions(version, reference, public)
    if failure is not None:
        assert not public.exists()
    if failure in {"missing", "metadata"}:
        assert downloads == []
