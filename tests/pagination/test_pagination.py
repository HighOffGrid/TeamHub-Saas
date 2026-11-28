import uuid

import pytest


def create_org(client, auth_headers, name="Pagination Org", slug=None):
    payload = {
        "name": name,
        "slug": slug or f"pagination-org-{uuid.uuid4().hex[:8]}",
        "description": "Pagination test organization",
    }

    response = client.post(
        "/api/v1/organizations/",
        json=payload,
        headers=auth_headers,
    )

    assert response.status_code == 201, response.text
    return response.json()


def create_project(client, auth_headers, organization_id, name="Pagination Project"):
    payload = {
        "name": name,
        "description": "Pagination test project",
        "organization_id": organization_id,
    }

    response = client.post(
        "/api/v1/projects",
        json=payload,
        headers=auth_headers,
    )

    assert response.status_code == 201, response.text
    return response.json()


def create_task(client, auth_headers, project_id, title="Pagination Task"):
    payload = {
        "title": title,
        "description": "Pagination test task",
        "project_id": project_id,
        "priority": "medium",
    }

    response = client.post(
        "/api/v1/tasks",
        json=payload,
        headers=auth_headers,
    )

    assert response.status_code == 201, response.text
    return response.json()


def test_list_organizations_pagination(
    client, auth_headers
):
    for index in range(5):
        create_org(
            client,
            auth_headers,
            name=f"Pagination Org {index + 1}",
            slug=f"pagination-org-{index + 1}-{uuid.uuid4().hex[:8]}",
        )

    first_page = client.get(
        "/api/v1/organizations",
        params={"limit": 2, "offset": 0},
        headers=auth_headers,
    )

    assert first_page.status_code == 200, first_page.text
    assert len(first_page.json()) == 2

    second_page = client.get(
        "/api/v1/organizations",
        params={"limit": 2, "offset": 2},
        headers=auth_headers,
    )

    assert second_page.status_code == 200, second_page.text
    assert len(second_page.json()) == 2

    first_ids = {org["id"] for org in first_page.json()}
    second_ids = {org["id"] for org in second_page.json()}

    assert first_ids.isdisjoint(second_ids)


def test_list_organizations_limit_validation(
    client, auth_headers
):
    response = client.get(
        "/api/v1/organizations",
        params={"limit": 0},
        headers=auth_headers,
    )

    assert response.status_code == 422, response.text

    response = client.get(
        "/api/v1/organizations",
        params={"limit": 201},
        headers=auth_headers,
    )

    assert response.status_code == 422, response.text

    response = client.get(
        "/api/v1/organizations",
        params={"offset": -1},
        headers=auth_headers,
    )

    assert response.status_code == 422, response.text


def test_list_projects_pagination(
    client, auth_headers
):
    org = create_org(client, auth_headers)

    for index in range(5):
        create_project(
            client,
            auth_headers,
            org["id"],
            name=f"Pagination Project {index + 1}",
        )

    first_page = client.get(
        "/api/v1/projects",
        params={
            "organization_id": org["id"],
            "limit": 2,
            "offset": 0,
        },
        headers=auth_headers,
    )

    assert first_page.status_code == 200, first_page.text
    assert len(first_page.json()) == 2

    second_page = client.get(
        "/api/v1/projects",
        params={
            "organization_id": org["id"],
            "limit": 2,
            "offset": 2,
        },
        headers=auth_headers,
    )

    assert second_page.status_code == 200, second_page.text
    assert len(second_page.json()) == 2

    first_ids = {project["id"] for project in first_page.json()}
    second_ids = {project["id"] for project in second_page.json()}

    assert first_ids.isdisjoint(second_ids)


def test_list_projects_limit_validation(
    client, auth_headers
):
    org = create_org(client, auth_headers)

    response = client.get(
        "/api/v1/projects",
        params={
            "organization_id": org["id"],
            "limit": 0,
        },
        headers=auth_headers,
    )

    assert response.status_code == 422, response.text

    response = client.get(
        "/api/v1/projects",
        params={
            "organization_id": org["id"],
            "limit": 201,
        },
        headers=auth_headers,
    )

    assert response.status_code == 422, response.text

    response = client.get(
        "/api/v1/projects",
        params={
            "organization_id": org["id"],
            "offset": -1,
        },
        headers=auth_headers,
    )

    assert response.status_code == 422, response.text


def test_list_tasks_pagination(
    client, auth_headers
):
    org = create_org(client, auth_headers)
    project = create_project(client, auth_headers, org["id"])

    for index in range(5):
        create_task(
            client,
            auth_headers,
            project["id"],
            title=f"Pagination Task {index + 1}",
        )

    first_page = client.get(
        "/api/v1/tasks",
        params={
            "project_id": project["id"],
            "limit": 2,
            "offset": 0,
        },
        headers=auth_headers,
    )

    assert first_page.status_code == 200, first_page.text
    assert len(first_page.json()) == 2

    second_page = client.get(
        "/api/v1/tasks",
        params={
            "project_id": project["id"],
            "limit": 2,
            "offset": 2,
        },
        headers=auth_headers,
    )

    assert second_page.status_code == 200, second_page.text
    assert len(second_page.json()) == 2

    first_ids = {task["id"] for task in first_page.json()}
    second_ids = {task["id"] for task in second_page.json()}

    assert first_ids.isdisjoint(second_ids)


def test_list_tasks_limit_validation(
    client, auth_headers
):
    org = create_org(client, auth_headers)
    project = create_project(client, auth_headers, org["id"])

    response = client.get(
        "/api/v1/tasks",
        params={
            "project_id": project["id"],
            "limit": 0,
        },
        headers=auth_headers,
    )

    assert response.status_code == 422, response.text

    response = client.get(
        "/api/v1/tasks",
        params={
            "project_id": project["id"],
            "limit": 201,
        },
        headers=auth_headers,
    )

    assert response.status_code == 422, response.text

    response = client.get(
        "/api/v1/tasks",
        params={
            "project_id": project["id"],
            "offset": -1,
        },
        headers=auth_headers,
    )

    assert response.status_code == 422, response.text