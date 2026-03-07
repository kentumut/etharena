from __future__ import annotations


def test_auth_me_returns_user_from_headers(app_client) -> None:
    response = app_client.get(
        "/auth/me",
        headers={"X-User-Id": "user-123", "X-User-Name": "Kent"},
    )

    assert response.status_code == 200
    assert response.json() == {"id": "user-123", "name": "Kent"}
