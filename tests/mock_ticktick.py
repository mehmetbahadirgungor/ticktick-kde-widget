#!/usr/bin/env python3
"""In-process mock of the TickTick Open API (standard library only).

Used by tests/test_widget.py so the helper can be exercised without a real
TickTick account or network access.
"""
from __future__ import annotations

import json
import re
import time
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

TOKEN = "test-token"

TASK_UPDATE_FIELDS = (
    "title",
    "content",
    "desc",
    "isAllDay",
    "startDate",
    "dueDate",
    "timeZone",
    "reminders",
    "tags",
    "repeatFlag",
    "priority",
    "sortOrder",
    "items",
)


def parse_api_dt(value) -> datetime | None:
    if not isinstance(value, str):
        return None
    for fmt in ("%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%dT%H:%M:%S.%f%z"):
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            pass
    return None


def iso_local(dt: datetime) -> str:
    return dt.astimezone().strftime("%Y-%m-%dT%H:%M:%S.000%z")


class MockState:
    """Mutable state shared by one mock server instance."""

    def __init__(self) -> None:
        self.now = datetime.now().astimezone()
        self.action_delay = 0.0
        self.fail_task_ids: set[str] = set()
        self.reset()

    def local_at(self, days: int, hour: int, minute: int = 0) -> str:
        base = self.now.replace(hour=hour, minute=minute, second=0, microsecond=0) + timedelta(days=days)
        return iso_local(base)

    def reset(self) -> None:
        self.projects = [
            {"id": "p1", "name": "İş", "color": "#F18181", "closed": False, "kind": "TASK"},
            {"id": "p2", "name": "Kişisel", "color": "#4A90E2", "closed": False, "kind": "TASK"},
        ]
        self.tasks = [
            {"id": "t_overdue1", "projectId": "p1", "title": "Dünkü rapor", "dueDate": self.local_at(-1, 10), "isAllDay": False, "priority": 5, "status": 0, "kind": "TEXT"},
            {"id": "t_overdue2", "projectId": "inbox", "title": "Fatura öde", "dueDate": self.local_at(-3, 0), "isAllDay": True, "priority": 0, "status": 0, "kind": "TEXT"},
            {"id": "t_today1", "projectId": "p1", "title": "Toplantı notları", "dueDate": self.local_at(0, 14, 30), "isAllDay": False, "priority": 3, "status": 0, "kind": "TEXT"},
            {"id": "t_today2", "projectId": "p2", "title": "Spor yap", "dueDate": self.local_at(0, 0), "isAllDay": True, "priority": 1, "status": 0, "kind": "TEXT"},
            {"id": "t_fail", "projectId": "p1", "title": "Hata testi", "dueDate": self.local_at(0, 16), "isAllDay": False, "priority": 0, "status": 0, "kind": "TEXT"},
            {"id": "t_tomorrow1", "projectId": "p1", "title": "Haftalık plan", "dueDate": self.local_at(1, 9), "isAllDay": False, "priority": 0, "status": 0, "kind": "TEXT"},
            {"id": "t_up1", "projectId": "p2", "title": "Doktor randevusu", "dueDate": self.local_at(4, 11), "isAllDay": False, "priority": 3, "status": 0, "kind": "TEXT"},
            {"id": "t_up2", "projectId": "inbox", "title": "Kitap bitir", "dueDate": self.local_at(6, 0), "isAllDay": True, "priority": 0, "status": 0, "kind": "TEXT"},
            {"id": "t_far", "projectId": "p1", "title": "Çok ileride", "dueDate": self.local_at(20, 12), "isAllDay": False, "priority": 0, "status": 0, "kind": "TEXT"},
            {"id": "t_done", "projectId": "p1", "title": "Tamamlanmış", "dueDate": self.local_at(0, 12), "isAllDay": False, "priority": 0, "status": 2, "kind": "TEXT"},
            {"id": "t_nodate", "projectId": "p1", "title": "Tarihsiz", "isAllDay": False, "priority": 0, "status": 0, "kind": "TEXT"},
        ]
        self.completed: set[str] = set()
        self.abandoned: set[str] = set()
        self.requests: list[tuple[str, str, str | None]] = []

    def find_task(self, task_id: str) -> dict | None:
        return next((task for task in self.tasks if task.get("id") == task_id), None)


class MockHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, format, *args):  # noqa: A002
        pass

    @property
    def state(self) -> MockState:
        return self.server.state  # type: ignore[attr-defined]

    def _send(self, code: int, payload: dict | list | None = None) -> None:
        body = b"" if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if body:
            self.wfile.write(body)

    def _auth_ok(self) -> bool:
        if self.headers.get("Authorization") != f"Bearer {TOKEN}":
            self._send(401, {"errorCode": "unauthorized", "errorMessage": "Invalid token"})
            return False
        return True

    def _read_json(self, raw: bytes) -> dict | None:
        try:
            body = json.loads(raw.decode("utf-8")) if raw else {}
        except Exception:
            return None
        return body if isinstance(body, dict) else None

    def do_GET(self) -> None:
        path = urlparse(self.path).path
        self.state.requests.append(("GET", path, None))
        if not self._auth_ok():
            return
        if path == "/open/v1/project":
            self._send(200, self.state.projects)
            return
        match = re.match(r"^/open/v1/project/([^/]+)/task/([^/]+)$", path)
        if match:
            pid, tid = match.group(1), match.group(2)
            task = self.state.find_task(tid)
            if not task or pid not in (task["projectId"], "inbox"):
                self._send(404, {"errorMessage": "task not found"})
                return
            self._send(200, task)
            return
        self._send(404, {"errorMessage": "not found"})

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b""
        path = urlparse(self.path).path
        self.state.requests.append(("POST", path, raw.decode("utf-8", "replace")))
        if not self._auth_ok():
            return
        if path == "/open/v1/task/undone":
            body = self._read_json(raw)
            if body is None:
                self._send(400, {"errorMessage": "bad json"})
                return
            start = parse_api_dt(body.get("startDate") or "")
            end = parse_api_dt(body.get("endDate") or "")
            if start is None or end is None:
                self._send(400, {"errorMessage": "missing dates"})
                return
            if (end - start) > timedelta(days=14):
                self._send(200, [])
                return
            result = []
            for task in self.state.tasks:
                due = parse_api_dt(task.get("dueDate"))
                if due is None:
                    continue
                tid = task["id"]
                if tid in self.state.completed or tid in self.state.abandoned or task.get("status") != 0:
                    continue
                if start <= due <= end:
                    result.append(task)
            self._send(200, result)
            return
        match = re.match(r"^/open/v1/project/([^/]+)/task/([^/]+)/complete$", path)
        if match:
            pid, tid = match.group(1), match.group(2)
            task = self.state.find_task(tid)
            if not task or pid not in (task["projectId"], "inbox"):
                self._send(404, {"errorMessage": "task not found"})
                return
            if self.state.action_delay > 0:
                time.sleep(self.state.action_delay)
            if tid in self.state.fail_task_ids:
                self._send(500, {"errorMessage": "mock failure"})
                return
            self.state.completed.add(tid)
            self._send(200)
            return
        match = re.match(r"^/open/v1/task/([^/]+)$", path)
        if match:
            tid = match.group(1)
            task = self.state.find_task(tid)
            if not task:
                self._send(404, {"errorMessage": "task not found"})
                return
            if self.state.action_delay > 0:
                time.sleep(self.state.action_delay)
            body = self._read_json(raw)
            if body is None:
                self._send(400, {"errorMessage": "bad json"})
                return
            for key in TASK_UPDATE_FIELDS:
                if key in body:
                    task[key] = body[key]
            if body.get("status") == -1:
                task["status"] = -1
                task["completedTime"] = iso_local(datetime.now().astimezone())
                self.state.abandoned.add(tid)
            elif body.get("status") == 2:
                task["status"] = 2
                self.state.completed.add(tid)
            self._send(200, task)
            return
        self._send(404, {"errorMessage": "not found"})


class MockServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, server_address, state: MockState | None = None):
        super().__init__(server_address, MockHandler)
        self.state = state or MockState()


if __name__ == "__main__":
    server = MockServer(("127.0.0.1", 8787))
    print(f"mock listening on http://127.0.0.1:{server.server_address[1]}", flush=True)
    server.serve_forever()
