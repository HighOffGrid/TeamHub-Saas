import uuid

import pytest


def _create_org(client, headers):
    response = client.post(
        "/api/v1/organizations/",
        json={
            "name": "Filters Org",
            "slug": f"filters-org-{uuid.uuid4().hex[:8]}",
            "description": "Filters test organization",
        },
        headers=headers,
    )
    assert response.status_code == 201, response.text
    return response.json()


def _create_project(client, headers, organization_id):
    response = client.post(
        "/api/v1/projects",
        json={
            "name": "Filters Project",
            "description": "Filters test project",
            "organization_id": organization_id,
        },
        headers=headers,
    )
    assert response.status_code == 201, response.text
    return response.json()


def _create_task(client, headers, project_id, title, priority="medium", **extra):
    response = client.post(
        "/api/v1/tasks",
        json={
            "title": title,
            "project_id": project_id,
            "priority": priority,
            **extra,
        },
        headers=headers,
    )
    assert response.status_code == 201, response.text
    return response.json()


def _set_status(client, headers, task_id, status):
    response = client.patch(
        f"/api/v1/tasks/{task_id}",
        json={"status": status},
        headers=headers,
    )
    assert response.status_code == 200, response.text


def _list(client, headers, project_id, **params):
    return client.get(
        "/api/v1/tasks",
        params={"project_id": project_id, **params},
        headers=headers,
    )


def _titles(response):
    assert response.status_code == 200, response.text
    return sorted(task["title"] for task in response.json())


@pytest.fixture
def seeded_project(client, auth_headers):
    org = _create_org(client, auth_headers)
    project = _create_project(client, auth_headers, org["id"])

    _create_task(client, auth_headers, project["id"], "Write docs", "low")
    bug = _create_task(client, auth_headers, project["id"], "Fix login bug", "high")
    deploy = _create_task(client, auth_headers, project["id"], "Deploy API", "high")

    _set_status(client, auth_headers, bug["id"], "in_progress")
    _set_status(client, auth_headers, deploy["id"], "done")

    return project


def test_filter_by_status(client, auth_headers, seeded_project):
    response = _list(client, auth_headers, seeded_project["id"], status="in_progress")
    assert _titles(response) == ["Fix login bug"]


def test_filter_by_priority(client, auth_headers, seeded_project):
    response = _list(client, auth_headers, seeded_project["id"], priority="high")
    assert _titles(response) == ["Deploy API", "Fix login bug"]


def test_filters_combine(client, auth_headers, seeded_project):
    response = _list(
        client,
        auth_headers,
        seeded_project["id"],
        priority="high",
        status="done",
    )
    assert _titles(response) == ["Deploy API"]


def test_search_is_case_insensitive(client, auth_headers, seeded_project):
    response = _list(client, auth_headers, seeded_project["id"], q="LOGIN")
    assert _titles(response) == ["Fix login bug"]


def test_search_treats_wildcards_literally(client, auth_headers, seeded_project):
    _create_task(client, auth_headers, seeded_project["id"], "100% done report")

    percent = _list(client, auth_headers, seeded_project["id"], q="%")
    underscore = _list(client, auth_headers, seeded_project["id"], q="_")

    assert _titles(percent) == ["100% done report"]
    assert _titles(underscore) == []


def test_filter_by_assignee(client, auth_headers):
    org = _create_org(client, auth_headers)
    project = _create_project(client, auth_headers, org["id"])
    me = client.get("/api/v1/users/me", headers=auth_headers).json()

    _create_task(client, auth_headers, project["id"], "Mine", assignee_id=me["id"])
    _create_task(client, auth_headers, project["id"], "Nobody's")

    response = _list(client, auth_headers, project["id"], assignee_id=me["id"])
    assert _titles(response) == ["Mine"]


def test_invalid_filter_value_returns_422(client, auth_headers, seeded_project):
    response = _list(client, auth_headers, seeded_project["id"], status="banana")
    assert response.status_code == 422, response.text


def test_filters_work_with_pagination(client, auth_headers, seeded_project):
    first = _list(
        client,
        auth_headers,
        seeded_project["id"],
        priority="high",
        limit=1,
        offset=0,
    )
    second = _list(
        client,
        auth_headers,
        seeded_project["id"],
        priority="high",
        limit=1,
        offset=1,
    )

    assert len(first.json()) == 1
    assert len(second.json()) == 1
    assert first.json()[0]["id"] != second.json()[0]["id"]
