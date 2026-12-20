import pytest


def test_list_resources(client):
    response = client.get("/resources")

    assert response.status_code == 200
    assert response.json() == [] 


def test_create_resource(client):
    response = client.post(
        "/resources",
        json={
            "name": "Finance Database",
            "description": "Database containing financial records.",
        }
    )

    assert response.status_code == 201

    data = response.json()
    assert data["id"] is not None
    assert data["name"] == "Finance Database"
    assert data["is_active"] is True


def test_create_resource_invalid_data(client):
    response = client.post(
        "/resources",
        json={
            "name": "F",
            "description": "Short",
        },
    )

    assert response.status_code == 422 # Unprocessable Entity


def test_get_resource(client):
    create_response = client.post(
        "/resources",
        json={
            "name": "HR Database",
            "description": "Internal employee information system.",
        },
    )

    resource_id = create_response.json()["id"]

    response = client.get(f"/resources/{resource_id}")

    assert response.status_code == 200
    assert response.json()["name"] == "HR Database"


def test_update_resource(client):
    create_response = client.post(
        "/resources",
        json={
            "name": "HR Database",
            "description": "Internal employee information system.",
        },
    )

    resource_id = create_response.json()["id"]

    update_response = client.patch(
        f"/resources/{resource_id}",
        json={"name": "Updated HR Database"},
    )

    assert update_response.status_code == 200
    assert update_response.json()["name"] == "Updated HR Database"


def test_resource_name_length_boundary(client):
    response = client.post(
        "/resources",
        json={"name": "A" * 150, "description": "A test resource."},
    )
    assert response.status_code == 201
    assert response.json()["name"] == "A" * 150

    url = f"/resources/{response.json()['id']}"
    assert client.patch(url, json={"name": "B" * 150}).status_code == 200
    assert client.patch(url, json={"name": "B" * 151}).status_code == 422
    assert client.post(
        "/resources",
        json={"name": "A" * 151, "description": "A test resource."},
    ).status_code == 422


@pytest.mark.parametrize("field", ["name", "description"])
def test_patch_rejects_explicit_null(client, field):
    response = client.post(
        "/resources",
        json={"name": "Test Resource", "description": "A test resource."},
    )
    assert response.status_code == 201
    original = response.json()
    url = f"/resources/{original['id']}"

    assert client.patch(url, json={field: None}).status_code == 422
    assert client.patch(url, json={}).json() == original
    assert client.get(url).json() == original


def test_delete_resource(client):
    create_response = client.post(
        "/resources",
        json={
            "name": "HR Database",
            "description": "Internal employee information system.",
        },
    )

    resource_id = create_response.json()["id"]
    response = client.delete(f"/resources/{resource_id}")
    assert response.status_code == 204

    get_response = client.get(f"/resources/{resource_id}")
    assert get_response.status_code == 404
