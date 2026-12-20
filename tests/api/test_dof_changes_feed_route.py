from fastapi.testclient import TestClient

from arancel_mx.api.app import create_app


def test_self_hosted_app_serves_the_dof_changes_feed_like_vercel(valid_settings, fake_dataset) -> None:
    app = create_app(settings=valid_settings, dataset_loader=lambda settings: fake_dataset)

    with TestClient(app) as client:
        response = client.get("/feeds/dof-changes.xml")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/atom+xml")
    assert response.text.startswith('<?xml version="1.0" encoding="utf-8"?>')
