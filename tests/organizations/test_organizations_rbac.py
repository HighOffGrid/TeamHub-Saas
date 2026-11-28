import uuid

import pytest

from tests.auth.helpers import login


def unique_slug(prefix):
    return f"{prefix}-{uuid.uuid4().hex[:8]}"


def create_org(client, auth_headers, name="RBAC Org", slug=None):
    payload = {
        "name": name,
        "slug": slug or unique_slug("rbac-org"),
        "description": "RBAC organization",
    }

    response = client.post(
        "/api/v1/organizations/",
        json=payload,
        headers=auth_headers,
    )

    assert response.status_code == 201, response.text
    return response.json()


def get_other_user_id(client, other_user_headers):
    response = client.get("/api/v1/users/me", headers=other_user_headers)
    assert response.status_code == 200, response.text
    return response.json()["id"]


def test_get_organization_success(client, auth_headers):
    org = create_org(client, auth_headers)

    response = client.get(
        f"/api/v1/organizations/{org['id']}",
        headers=auth_headers,
    )

    assert response.status_code == 200, response.text

    data = response.json()
    assert data["id"] == org["id"]
    assert data["name"] == org["name"]
    assert data["slug"] == org["slug"]


def test_get_organization_not_found(client, auth_headers):
    response = client.get(
        f"/api/v1/organizations/{uuid.uuid4()}",
        headers=auth_headers,
    )

    assert response.status_code == 404, response.text
    assert response.json()["detail"] == "Organization not found"


def test_get_organization_forbidden_for_non_member(
    client, auth_headers, other_user_headers
):
    org = create_org(client, auth_headers)

    response = client.get(
        f"/api/v1/organizations/{org['id']}",
        headers=other_user_headers,
    )

    assert response.status_code == 404, response.text
    assert response.json()["detail"] == "Organization not found"


def test_update_organization_success(client, auth_headers):
    org = create_org(client, auth_headers)

    response = client.patch(
        f"/api/v1/organizations/{org['id']}",
        json={
            "name": "Updated Organization",
            "description": "Updated description",
        },
        headers=auth_headers,
    )

    assert response.status_code == 200, response.text

    data = response.json()
    assert data["name"] == "Updated Organization"
    assert data["description"] == "Updated description"


def test_update_organization_forbidden_for_member(
    client,
    auth_headers,
    other_created_user,
    other_user_headers,
    membership_factory,
):
    org = create_org(client, auth_headers)

    membership_factory(
        user_id=other_created_user["id"],
        organization_id=org["id"],
        role="member",
    )

    response = client.patch(
        f"/api/v1/organizations/{org['id']}",
        json={"name": "Unauthorized Update"},
        headers=other_user_headers,
    )

    assert response.status_code == 403, response.text
    assert response.json()["detail"] == (
        "You do not have permission for this action"
    )


def test_update_organization_forbidden_for_viewer(
    client,
    auth_headers,
    other_created_user,
    other_user_headers,
    membership_factory,
):
    org = create_org(client, auth_headers)

    membership_factory(
        user_id=other_created_user["id"],
        organization_id=org["id"],
        role="viewer",
    )

    response = client.patch(
        f"/api/v1/organizations/{org['id']}",
        json={"name": "Unauthorized Update"},
        headers=other_user_headers,
    )

    assert response.status_code == 403, response.text
    assert response.json()["detail"] == (
        "You do not have permission for this action"
    )


def test_update_organization_forbidden_for_non_member(
    client, auth_headers, other_user_headers
):
    org = create_org(client, auth_headers)

    response = client.patch(
        f"/api/v1/organizations/{org['id']}",
        json={"name": "Unauthorized Update"},
        headers=other_user_headers,
    )

    assert response.status_code == 403, response.text
    assert response.json()["detail"] == (
        "You are not a member of this organization"
    )


def test_update_organization_not_found(client, auth_headers):
    response = client.patch(
        f"/api/v1/organizations/{uuid.uuid4()}",
        json={"name": "Does not exist"},
        headers=auth_headers,
    )

    assert response.status_code == 404, response.text
    assert response.json()["detail"] == "Organization not found"


def test_delete_organization_forbidden_for_admin(
    client,
    auth_headers,
    other_created_user,
    other_user_headers,
    membership_factory,
):
    org = create_org(client, auth_headers)

    membership_factory(
        user_id=other_created_user["id"],
        organization_id=org["id"],
        role="admin",
    )

    response = client.delete(
        f"/api/v1/organizations/{org['id']}",
        headers=other_user_headers,
    )

    assert response.status_code == 403, response.text
    assert response.json()["detail"] == (
        "You do not have permission for this action"
    )


def test_delete_organization_forbidden_for_member(
    client,
    auth_headers,
    other_created_user,
    other_user_headers,
    membership_factory,
):
    org = create_org(client, auth_headers)

    membership_factory(
        user_id=other_created_user["id"],
        organization_id=org["id"],
        role="member",
    )

    response = client.delete(
        f"/api/v1/organizations/{org['id']}",
        headers=other_user_headers,
    )

    assert response.status_code == 403, response.text
    assert response.json()["detail"] == (
        "You do not have permission for this action"
    )


def test_delete_organization_forbidden_for_viewer(
    client,
    auth_headers,
    other_created_user,
    other_user_headers,
    membership_factory,
):
    org = create_org(client, auth_headers)

    membership_factory(
        user_id=other_created_user["id"],
        organization_id=org["id"],
        role="viewer",
    )

    response = client.delete(
        f"/api/v1/organizations/{org['id']}",
        headers=other_user_headers,
    )

    assert response.status_code == 403, response.text
    assert response.json()["detail"] == (
        "You do not have permission for this action"
    )


def test_delete_organization_forbidden_for_non_member(
    client, auth_headers, other_user_headers
):
    org = create_org(client, auth_headers)

    response = client.delete(
        f"/api/v1/organizations/{org['id']}",
        headers=other_user_headers,
    )

    assert response.status_code == 403, response.text
    assert response.json()["detail"] == (
        "You are not a member of this organization"
    )


def test_delete_organization_not_found(client, auth_headers):
    response = client.delete(
        f"/api/v1/organizations/{uuid.uuid4()}",
        headers=auth_headers,
    )

    assert response.status_code == 404, response.text
    assert response.json()["detail"] == "Organization not found"


def test_delete_organization_success(
    client, auth_headers, other_created_user, membership_factory
):
    org = create_org(client, auth_headers)

    membership_factory(
        user_id=other_created_user["id"],
        organization_id=org["id"],
        role="member",
    )

    response = client.delete(
        f"/api/v1/organizations/{org['id']}",
        headers=auth_headers,
    )

    assert response.status_code == 204, response.text

    get_response = client.get(
        f"/api/v1/organizations/{org['id']}",
        headers=auth_headers,
    )

    assert get_response.status_code == 404, get_response.text