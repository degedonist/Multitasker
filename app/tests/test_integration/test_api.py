import pytest_asyncio

from app.services.auth_service import create_access_token
from app.tests.test_integration.seed import seed_test_data


class TestAuthAPI:
    @pytest_asyncio.fixture(autouse=True)
    async def setup(self, test_session):
        self.data = await seed_test_data(test_session)

    async def _auth_header(self, user):
        token, _ = create_access_token(str(user.id))
        return {"Authorization": f"Bearer {token}"}

    async def test_register(self, client):
        resp = await client.post("/api/v1/auth/register", json={
            "username": "newuser",
            "email": "new@test.com",
            "password": "pass123456",
            "full_name": "New User",
        })
        assert resp.status_code == 201
        assert resp.json()["username"] == "newuser"

    async def test_register_duplicate(self, client):
        resp = await client.post("/api/v1/auth/register", json={
            "username": "alice",
            "email": "alice2@test.com",
            "password": "pass123456",
            "full_name": "Alice Again",
        })
        assert resp.status_code == 409

    async def test_login(self, client):
        resp = await client.post("/api/v1/auth/login", json={
            "email": "alice@test.com",
            "password": "password123",
        })
        assert resp.status_code == 200
        assert "access_token" in resp.json()
        assert "refresh_token" in resp.json()

    async def test_login_wrong_password(self, client):
        resp = await client.post("/api/v1/auth/login", json={
            "email": "alice@test.com",
            "password": "wrongpass",
        })
        assert resp.status_code == 401

    async def test_refresh(self, client):
        login = await client.post("/api/v1/auth/login", json={
            "email": "alice@test.com",
            "password": "password123",
        })
        refresh_token = login.json()["refresh_token"]
        resp = await client.post("/api/v1/auth/refresh", json={
            "refresh_token": refresh_token,
        })
        assert resp.status_code == 200
        assert "access_token" in resp.json()

    async def test_me(self, client):
        headers = await self._auth_header(self.data["owner"])
        resp = await client.get("/api/v1/users/me", headers=headers)
        assert resp.status_code == 200
        assert resp.json()["username"] == "alice"

    async def test_logout(self, client):
        headers = await self._auth_header(self.data["owner"])
        resp = await client.post("/api/v1/auth/logout", headers=headers)
        assert resp.status_code == 200

        resp2 = await client.get("/api/v1/users/me", headers=headers)
        assert resp2.status_code == 401


class TestProjectsAPI:
    @pytest_asyncio.fixture(autouse=True)
    async def setup(self, test_session):
        self.data = await seed_test_data(test_session)

    async def _auth_header(self, user):
        token, _ = create_access_token(str(user.id))
        return {"Authorization": f"Bearer {token}"}

    async def test_list_projects(self, client):
        headers = await self._auth_header(self.data["owner"])
        resp = await client.get("/api/v1/projects/", headers=headers)
        assert resp.status_code == 200
        assert len(resp.json()) >= 1

    async def test_create_project(self, client):
        headers = await self._auth_header(self.data["owner"])
        resp = await client.post("/api/v1/projects/", headers=headers, json={
            "name": "New Project",
            "description": "Brand new",
        })
        assert resp.status_code == 201
        assert resp.json()["name"] == "New Project"

    async def test_get_project(self, client):
        headers = await self._auth_header(self.data["owner"])
        pid = str(self.data["project"].id)
        resp = await client.get(f"/api/v1/projects/{pid}", headers=headers)
        assert resp.status_code == 200
        assert resp.json()["name"] == "Main Project"

    async def test_member_list(self, client):
        headers = await self._auth_header(self.data["owner"])
        pid = str(self.data["project"].id)
        resp = await client.get(f"/api/v1/projects/{pid}/members", headers=headers)
        assert resp.status_code == 200
        assert len(resp.json()) == 3

    async def test_add_member(self, client, test_session):
        headers = await self._auth_header(self.data["owner"])
        pid = str(self.data["project"].id)
        from app.services.auth_service import register_user
        newbie = await register_user(test_session, "newmember", "newmem@test.com", "pass123456", "New Member")
        resp = await client.post(f"/api/v1/projects/{pid}/members", headers=headers, json={
            "user_id": str(newbie.id),
            "role": "viewer",
        })
        assert resp.status_code == 201

    async def test_viewer_cannot_add_member(self, client):
        headers = await self._auth_header(self.data["viewer"])
        pid = str(self.data["project"].id)
        resp = await client.post(f"/api/v1/projects/{pid}/members", headers=headers, json={
            "user_id": str(self.data["member"].id),
            "role": "viewer",
        })
        assert resp.status_code == 403


class TestTasksAPI:
    @pytest_asyncio.fixture(autouse=True)
    async def setup(self, test_session):
        self.data = await seed_test_data(test_session)

    async def _auth_header(self, user):
        token, _ = create_access_token(str(user.id))
        return {"Authorization": f"Bearer {token}"}

    async def test_list_tasks(self, client):
        headers = await self._auth_header(self.data["owner"])
        pid = str(self.data["project"].id)
        resp = await client.get(f"/api/v1/projects/{pid}/tasks/", headers=headers)
        assert resp.status_code == 200, f"Status: {resp.status_code}, body: {resp.text[:500]}"
        body = resp.json()
        assert body["total"] == 4, f"Got total={body['total']}, items={body['items']}"
        assert len(body["items"]) == 4

    async def test_list_tasks_paginated(self, client):
        headers = await self._auth_header(self.data["owner"])
        pid = str(self.data["project"].id)
        resp = await client.get(f"/api/v1/projects/{pid}/tasks/?page=1&size=2", headers=headers)
        assert resp.status_code == 200
        body = resp.json()
        assert len(body["items"]) == 2
        assert body["total"] == 4
        assert body["pages"] == 2

    async def test_filter_by_status(self, client):
        headers = await self._auth_header(self.data["owner"])
        pid = str(self.data["project"].id)
        resp = await client.get(f"/api/v1/projects/{pid}/tasks/?status=todo", headers=headers)
        assert resp.status_code == 200
        assert resp.json()["total"] == 2

    async def test_filter_by_priority(self, client):
        headers = await self._auth_header(self.data["owner"])
        pid = str(self.data["project"].id)
        resp = await client.get(f"/api/v1/projects/{pid}/tasks/?priority=5", headers=headers)
        assert resp.status_code == 200
        assert resp.json()["total"] == 1

    async def test_create_task(self, client):
        headers = await self._auth_header(self.data["owner"])
        pid = str(self.data["project"].id)
        resp = await client.post(f"/api/v1/projects/{pid}/tasks/", headers=headers, json={
            "title": "Integration test task",
            "description": "Created from test",
            "status": "todo",
            "priority": 2,
        })
        assert resp.status_code == 201
        assert resp.json()["title"] == "Integration test task"

    async def test_get_task(self, client):
        headers = await self._auth_header(self.data["owner"])
        pid = str(self.data["project"].id)
        tid = str(self.data["tasks"][0].id)
        resp = await client.get(f"/api/v1/projects/{pid}/tasks/{tid}", headers=headers)
        assert resp.status_code == 200
        assert resp.json()["title"] == self.data["tasks"][0].title

    async def test_update_task(self, client):
        headers = await self._auth_header(self.data["owner"])
        pid = str(self.data["project"].id)
        tid = str(self.data["tasks"][0].id)
        resp = await client.put(f"/api/v1/projects/{pid}/tasks/{tid}", headers=headers, json={
            "title": "Updated title",
            "status": "done",
        })
        assert resp.status_code == 200
        assert resp.json()["title"] == "Updated title"
        assert resp.json()["status"] == "done"

    async def test_delete_task(self, client):
        headers = await self._auth_header(self.data["owner"])
        pid = str(self.data["project"].id)
        tid = str(self.data["tasks"][0].id)
        resp = await client.delete(f"/api/v1/projects/{pid}/tasks/{tid}", headers=headers)
        assert resp.status_code == 204

    async def test_viewer_cannot_delete_task(self, client):
        headers = await self._auth_header(self.data["viewer"])
        pid = str(self.data["project"].id)
        tid = str(self.data["tasks"][0].id)
        resp = await client.delete(f"/api/v1/projects/{pid}/tasks/{tid}", headers=headers)
        assert resp.status_code == 403

    async def test_search_tasks(self, client):
        headers = await self._auth_header(self.data["owner"])
        pid = str(self.data["project"].id)
        resp = await client.get(f"/api/v1/projects/{pid}/tasks/?search=login", headers=headers)
        assert resp.status_code == 200
        assert resp.json()["total"] == 1


class TestCategoriesAPI:
    @pytest_asyncio.fixture(autouse=True)
    async def setup(self, test_session):
        self.data = await seed_test_data(test_session)

    async def _auth_header(self, user):
        token, _ = create_access_token(str(user.id))
        return {"Authorization": f"Bearer {token}"}

    async def test_list_categories(self, client):
        headers = await self._auth_header(self.data["owner"])
        pid = str(self.data["project"].id)
        resp = await client.get(f"/api/v1/projects/{pid}/categories/", headers=headers)
        assert resp.status_code == 200
        assert len(resp.json()) == 2

    async def test_create_category(self, client):
        headers = await self._auth_header(self.data["owner"])
        pid = str(self.data["project"].id)
        resp = await client.post(f"/api/v1/projects/{pid}/categories/", headers=headers, json={
            "name": "Chore",
            "color": "#10B981",
        })
        assert resp.status_code == 201
        assert resp.json()["name"] == "Chore"

    async def test_viewer_cannot_create_category(self, client):
        headers = await self._auth_header(self.data["viewer"])
        pid = str(self.data["project"].id)
        resp = await client.post(f"/api/v1/projects/{pid}/categories/", headers=headers, json={
            "name": "NoPerm",
        })
        assert resp.status_code == 403


class TestSubtasksAPI:
    @pytest_asyncio.fixture(autouse=True)
    async def setup(self, test_session):
        self.data = await seed_test_data(test_session)

    async def _auth_header(self, user):
        token, _ = create_access_token(str(user.id))
        return {"Authorization": f"Bearer {token}"}

    async def test_list_subtasks(self, client):
        headers = await self._auth_header(self.data["owner"])
        tid = str(self.data["tasks"][1].id)
        resp = await client.get(f"/api/v1/tasks/{tid}/subtasks/", headers=headers)
        assert resp.status_code == 200
        assert len(resp.json()) == 2

    async def test_create_subtask(self, client):
        headers = await self._auth_header(self.data["owner"])
        tid = str(self.data["tasks"][0].id)
        resp = await client.post(f"/api/v1/tasks/{tid}/subtasks/", headers=headers, json={
            "title": "New subtask",
        })
        assert resp.status_code == 201
        assert resp.json()["title"] == "New subtask"

    async def test_toggle_subtask(self, client):
        headers = await self._auth_header(self.data["owner"])
        tid = str(self.data["tasks"][1].id)
        sid = str(self.data["subtasks"][0].id)
        resp = await client.patch(f"/api/v1/tasks/{tid}/subtasks/{sid}", headers=headers, json={
            "done": True,
        })
        assert resp.status_code == 200
        assert resp.json()["done"] is True

    async def test_delete_subtask(self, client):
        headers = await self._auth_header(self.data["owner"])
        tid = str(self.data["tasks"][1].id)
        sid = str(self.data["subtasks"][0].id)
        resp = await client.delete(f"/api/v1/tasks/{tid}/subtasks/{sid}", headers=headers)
        assert resp.status_code == 204


class TestIdempotency:
    @pytest_asyncio.fixture(autouse=True)
    async def setup(self, test_session):
        self.data = await seed_test_data(test_session)

    async def _auth_header(self, user):
        token, _ = create_access_token(str(user.id))
        return {"Authorization": f"Bearer {token}"}

    async def test_idempotency_create_task(self, client):
        headers = await self._auth_header(self.data["owner"])
        pid = str(self.data["project"].id)
        headers["Idempotency-Key"] = "unique-key-123"

        resp1 = await client.post(f"/api/v1/projects/{pid}/tasks/", headers=headers, json={
            "title": "Idempotent task",
            "status": "todo",
        })
        assert resp1.status_code == 201

        resp2 = await client.post(f"/api/v1/projects/{pid}/tasks/", headers=headers, json={
            "title": "Idempotent task",
            "status": "todo",
        })
        assert resp2.status_code == 201, f"Second request status: {resp2.status_code}, body: {resp2.text[:300]}"
        assert resp2.json()["title"] == resp1.json()["title"], f"First: {resp1.json()}, Second: {resp2.json()}"
