import uuid

import pytest

from tests.auth.helpers import login


def create_org(client, auth_headers, name="BOLA Org", slug=None):
    payload = {
        "name": name,
        "slug": slug or f"bola-org-{uuid.uuid4().hex[:8]}",
        "description": "BOLA test organization",
    }

    response = client.post(
        "/api/v1/organizations/",
        json=payload,
        headers=auth_headers,
    )

    assert response.status_code == 201, response.text
    return response.json()


def create_project(client, auth_headers, organization_id, name="Protected Project"):
    payload = {
        "name": name,
        "description": "BOLA test project",
        "organization_id": organization_id,
    }

    response = client.post(
        "/api/v1/projects",
        json=payload,
        headers=auth_headers,
    )

    assert response.status_code == 201, response.text
    return response.json()


def get_other_user_id(client, other_user_headers):
    response = client.get("/api/v1/users/me", headers=other_user_headers)
    assert response.status_code == 200, response.text
    return response.json()["id"]


def test_update_project_forbidden_for_member_of_another_org(
    client, auth_headers, other_user_headers
):
    org_a = create_org(client, auth_headers)
    project_a = create_project(client, auth_headers, org_a["id"])

    org_b = create_org(client, other_user_headers)
    create_project(client, other_user_headers, org_b["id"])

    response = client.patch(
        f"/api/v1/projects/{project_a['id']}",
        json={"name": "Unauthorized Update"},
        headers=other_user_headers,
    )

    assert response.status_code == 403, response.text
    assert response.json()["detail"] == (
        "You are not a member of this organization"
    )

    owner_response = client.get(
        "/api/v1/projects",
        params={"organization_id": org_a["id"]},
        headers=auth_headers,
    )

    assert owner_response.status_code == 200, owner_response.text

    projects = owner_response.json()
    assert len(projects) == 1
    assert projects[0]["name"] == project_a["name"]


def test_delete_project_forbidden_for_member_of_another_org(
    client, auth_headers, other_user_headers
):
    org_a = create_org(client, auth_headers)
    project_a = create_project(client, auth_headers, org_a["id"])

    org_b = create_org(client, other_user_headers)
    create_project(client, other_user_headers, org_b["id"])

    response = client.delete(
        f"/api/v1/projects/{project_a['id']}",
        headers=other_user_headers,
    )

    assert response.status_code == 403, response.text
    assert response.json()["detail"] == (
        "You are not a member of this organization"
    )

    owner_response = client.get(
        "/api/v1/projects",
        params={"organization_id": org_a["id"]},
        headers=auth_headers,
    )

    assert owner_response.status_code == 200, owner_response.text
    assert len(owner_response.json()) == 1


@pytest.mark.parametrize(
    "role,expected_status",
    [
        pytest.param("owner", 204, id="owner-can-delete"),
        pytest.param("admin", 204, id="admin-can-delete"),
        pytest.param("member", 403, id="member-cannot-delete"),
        pytest.param("viewer", 403, id="viewer-cannot-delete"),
    ],
)
def test_delete_project_role_matrix(
    client,
    auth_headers,
    other_created_user,
    other_user_headers,
    membership_factory,
    role,
    expected_status,
):
    org = create_org(
        client,
        auth_headers,
        name=f"{role} Delete Org",
        slug=f"{role}-delete-org-{uuid.uuid4().hex[:8]}",
    )

    project = create_project(client, auth_headers, org["id"])

    membership_factory(
        user_id=other_created_user["id"],
        organization_id=org["id"],
        role=role,
    )

    response = client.delete(
        f"/api/v1/projects/{project['id']}",
        headers=other_user_headers,
    )

    assert response.status_code == expected_status, response.text

    if expected_status == 204:
        list_response = client.get(
            "/api/v1/projects",
            params={"organization_id": org["id"]},
            headers=auth_headers,
        )
        assert list_response.status_code == 200, list_response.text
        assert list_response.json() == []


def test_delete_project_not_found(client, auth_headers):
    response = client.delete(
        f"/api/v1/projects/{uuid.uuid4()}",
        headers=auth_headers,
    )

    assert response.status_code == 404, response.text
    assert response.json()["detail"] == "Project not found"