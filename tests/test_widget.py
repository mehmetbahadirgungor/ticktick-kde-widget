#!/usr/bin/env python3
"""Tests for contents/scripts/ticktick_widget.py against an in-process mock API."""
from __future__ import annotations

import json
import os
import shlex
import stat
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HELPER = ROOT / "contents" / "scripts" / "ticktick_widget.py"
sys.path.insert(0, str(Path(__file__).resolve().parent))

from mock_ticktick import TOKEN, MockServer, MockState  # noqa: E402


class WidgetHelperTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home = Path(self.tmp.name)
        self.token_file = self.home / ".config" / "ticktick-widget" / "token"
        self.token_file.parent.mkdir(parents=True)
        self.token_file.write_text(TOKEN, encoding="utf-8")
        self.state = MockState()
        self.server = MockServer(("127.0.0.1", 0), self.state)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.addCleanup(self._stop_server)
        self.base_url = f"http://127.0.0.1:{self.server.server_address[1]}/open/v1"

    def _stop_server(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)

    def _run(self, *args: str, extra_env: dict[str, str] | None = None, lang: str | None = "tr") -> dict:
        env = os.environ.copy()
        env.update(
            {
                "TICKTICK_WIDGET_HOME": str(self.home),
                "TICKTICK_API_BASE": self.base_url,
            }
        )
        if extra_env:
            env.update(extra_env)
        cmd = [sys.executable, str(HELPER)]
        if lang is not None:
            cmd.extend(["--lang", lang])
        cmd.extend(map(str, args))
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            env=env,
            timeout=15,
        )
        self.assertEqual(proc.returncode, 0, msg=f"stderr: {proc.stderr!r} stdout: {proc.stdout!r}")
        lines = [line for line in proc.stdout.splitlines() if line.strip()]
        self.assertEqual(len(lines), 1, msg=f"helper tek satır JSON yazmalı: {proc.stdout!r}")
        return json.loads(lines[0])

    def test_widget_data_groups_counts_and_limits(self) -> None:
        data = self._run("widget-data", "--days-ahead", "7", "--show-overdue", "1", "--max", "2", "--force")
        self.assertTrue(data["ok"])
        self.assertEqual([g["key"] for g in data["groups"]], ["overdue", "today", "tomorrow", "upcoming"])
        self.assertEqual(data["counts"], {"overdue": 2, "today": 3, "tomorrow": 1, "upcoming": 2, "total": 8})
        groups = {g["key"]: g for g in data["groups"]}

        self.assertEqual([t["title"] for t in groups["overdue"]["tasks"]], ["Fatura öde", "Dünkü rapor"])

        self.assertEqual([t["title"] for t in groups["today"]["tasks"]], ["Spor yap", "Toplantı notları"])
        self.assertEqual(groups["today"]["total"], 3)
        self.assertEqual(groups["today"]["hidden"], 1)

        fatura = groups["overdue"]["tasks"][0]
        self.assertEqual(fatura["projectId"], "inbox")
        self.assertEqual(fatura["projectName"], "Gelen Kutusu")
        self.assertEqual(fatura["projectColor"], "#4772FA")

        spor = groups["today"]["tasks"][0]
        self.assertEqual(spor["projectId"], "p2")
        self.assertEqual(spor["projectName"], "Kişisel")
        self.assertEqual(spor["timeLabel"], "Tüm gün")
        self.assertEqual(groups["today"]["tasks"][1]["timeLabel"], "14:30")

        self.assertEqual([t["title"] for t in groups["upcoming"]["tasks"]], ["Doktor randevusu", "Kitap bitir"])
        self.assertEqual(groups["upcoming"]["tasks"][0]["projectName"], "Kişisel")
        self.assertEqual(groups["upcoming"]["tasks"][0]["projectColor"], "#4A90E2")

        all_ids = {t["id"] for g in data["groups"] for t in g["tasks"]}
        for tid in ("t_done", "t_nodate", "t_far"):
            self.assertNotIn(tid, all_ids)

    def test_language_selection_and_fallbacks(self) -> None:
        english = self._run("widget-data", "--force", lang="en")
        self.assertTrue(english["ok"])
        en_groups = {g["key"]: g for g in english["groups"]}
        self.assertEqual(
            [g["title"] for g in english["groups"]],
            ["Overdue", "Today", "Tomorrow", "Upcoming"],
        )
        self.assertEqual(en_groups["overdue"]["tasks"][0]["projectName"], "Inbox")
        self.assertEqual(en_groups["today"]["tasks"][0]["timeLabel"], "All day")

        base_env = {
            "TICKTICK_WIDGET_LANG": "",
            "LANGUAGE": "",
            "LC_ALL": "",
            "LC_MESSAGES": "",
        }
        auto_en = self._run(
            "widget-data", "--force", lang=None, extra_env={**base_env, "LANG": "en_US.UTF-8"}
        )
        self.assertEqual(
            [g["title"] for g in auto_en["groups"]],
            ["Overdue", "Today", "Tomorrow", "Upcoming"],
        )

        auto_tr = self._run(
            "widget-data", "--force", lang=None, extra_env={**base_env, "LANG": "tr_TR.UTF-8"}
        )
        tr_groups = {g["key"]: g for g in auto_tr["groups"]}
        self.assertEqual(
            [g["title"] for g in auto_tr["groups"]],
            ["Geciken", "Bugün", "Yarın", "Yaklaşan"],
        )
        self.assertEqual(tr_groups["overdue"]["tasks"][0]["projectName"], "Gelen Kutusu")
        self.assertEqual(tr_groups["today"]["tasks"][0]["timeLabel"], "Tüm gün")

        env_override = self._run(
            "widget-data",
            "--force",
            lang=None,
            extra_env={**base_env, "LANG": "tr_TR.UTF-8", "TICKTICK_WIDGET_LANG": "en"},
        )
        self.assertEqual(
            [g["title"] for g in env_override["groups"]],
            ["Overdue", "Today", "Tomorrow", "Upcoming"],
        )

        invalid_en = self._run("complete", "p1;rm", "t_today1", lang="en")
        self.assertEqual(invalid_en["error"], "invalid_id")
        self.assertEqual(invalid_en["message"], "Invalid task or project ID.")
        invalid_tr = self._run("complete", "p1;rm", "t_today1", lang="tr")
        self.assertEqual(invalid_tr["message"], "Geçersiz görev veya proje kimliği.")

        missing_en = self._run(
            "widget-data",
            "--force",
            lang="en",
            extra_env={"TICKTICK_WIDGET_TOKEN_FILE": str(self.home / "missing-token")},
        )
        self.assertEqual(missing_en["error"], "token_missing")
        self.assertIn("TickTick API token was not found", missing_en["message"])
        missing_tr = self._run(
            "widget-data",
            "--force",
            lang="tr",
            extra_env={"TICKTICK_WIDGET_TOKEN_FILE": str(self.home / "missing-token")},
        )
        self.assertIn("TickTick API token'ı bulunamadı", missing_tr["message"])

        unknown = self._run("bogus", lang="en")
        self.assertEqual(unknown["error"], "usage")
        self.assertEqual(unknown["message"], "Unknown command: bogus")

    def test_show_overdue_toggle(self) -> None:
        data = self._run("widget-data", "--days-ahead", "7", "--show-overdue", "0", "--max", "50", "--force")
        self.assertTrue(data["ok"])
        self.assertEqual([g["key"] for g in data["groups"]], ["today", "tomorrow", "upcoming"])
        self.assertEqual(data["counts"], {"overdue": 0, "today": 3, "tomorrow": 1, "upcoming": 2, "total": 6})
        self.assertEqual(data["groups"][0]["hidden"], 0)
        self.assertEqual(len(data["groups"][0]["tasks"]), 3)

    def test_cache_and_force_refresh(self) -> None:
        first = self._run("widget-data", "--force")
        self.assertTrue(first["ok"])

        def project_gets() -> int:
            return sum(1 for r in self.state.requests if r[0] == "GET" and r[1] == "/open/v1/project")

        self.assertEqual(project_gets(), 1)
        before = len(self.state.requests)

        second = self._run("widget-data")
        self.assertTrue(second["ok"])
        self.assertEqual(len(self.state.requests), before, "önbellek taze olmalı, API'ye istek gitmemeli")
        self.assertEqual(second["generatedAt"], first["generatedAt"])

        third = self._run("widget-data", "--force")
        self.assertTrue(third["ok"])
        self.assertGreater(len(self.state.requests), before)
        self.assertEqual(project_gets(), 2)

    def test_complete_action(self) -> None:
        res = self._run("complete", "p1", "t_today1")
        self.assertEqual(res, {"ok": True, "completed": "t_today1", "taskId": "t_today1"})
        self.assertIn("t_today1", self.state.completed)
        self.assertIn(("POST", "/open/v1/project/p1/task/t_today1/complete"), [(r[0], r[1]) for r in self.state.requests])

        data = self._run("widget-data", "--force")
        self.assertEqual(data["counts"]["today"], 2)
        self.assertEqual(data["counts"]["total"], 7)
        self.assertNotIn("t_today1", {t["id"] for g in data["groups"] for t in g["tasks"]})

    def test_abandon_action_sets_status_minus_one(self) -> None:
        res = self._run("abandon", "p1", "t_today1")
        self.assertEqual(res, {"ok": True, "abandoned": "t_today1", "taskId": "t_today1"})

        task = self.state.find_task("t_today1")
        self.assertIsNotNone(task)
        self.assertEqual(task["status"], -1)
        self.assertTrue(task.get("completedTime"))
        self.assertTrue(task.get("dueDate"))
        self.assertEqual(task["title"], "Toplantı notları")
        self.assertIn("t_today1", self.state.abandoned)

        updates = [
            json.loads(r[2])
            for r in self.state.requests
            if r[0] == "POST" and r[1] == "/open/v1/task/t_today1"
        ]
        self.assertEqual(len(updates), 1)
        self.assertEqual(updates[0]["status"], -1)
        self.assertEqual(updates[0]["projectId"], "p1")
        self.assertEqual(updates[0]["dueDate"], task["dueDate"])

        data = self._run("widget-data", "--force")
        self.assertEqual(data["counts"]["today"], 2)
        self.assertEqual(data["counts"]["total"], 7)
        self.assertNotIn("t_today1", {t["id"] for g in data["groups"] for t in g["tasks"]})

    def test_invalid_ids_are_rejected(self) -> None:
        for cmd in ("complete", "abandon"):
            res = self._run(cmd, "p1;rm", "t_today1")
            self.assertFalse(res["ok"])
            self.assertEqual(res["error"], "invalid_id")
        self.assertEqual(self.state.requests, [])

    def test_abandon_missing_task(self) -> None:
        res = self._run("abandon", "p1", "yok_boyle")
        self.assertFalse(res["ok"])
        self.assertEqual(res["error"], "api_error")
        self.assertEqual(res["status"], 404)
        self.assertEqual(res["taskId"], "yok_boyle")

    def test_token_missing(self) -> None:
        self.token_file.unlink()
        data = self._run("widget-data", "--force")
        self.assertFalse(data["ok"])
        self.assertEqual(data["error"], "token_missing")

        res = self._run("complete", "p1", "t_today1")
        self.assertFalse(res["ok"])
        self.assertEqual(res["error"], "token_missing")
        self.assertEqual(res["taskId"], "t_today1")
        self.assertEqual(self.state.requests, [])

    def test_auth_error(self) -> None:
        self.token_file.write_text("yanlis-token", encoding="utf-8")

        data = self._run("widget-data", "--force")
        self.assertFalse(data["ok"])
        self.assertEqual(data["error"], "auth")
        self.assertEqual(data["status"], 401)

        res = self._run("complete", "p1", "t_today1")
        self.assertFalse(res["ok"])
        self.assertEqual(res["error"], "auth")
        self.assertEqual(res["status"], 401)

    def test_complete_api_failure_returns_task_id(self) -> None:
        self.state.fail_task_ids.add("t_fail")
        res = self._run("complete", "p1", "t_fail")
        self.assertFalse(res["ok"])
        self.assertEqual(res["error"], "api_error")
        self.assertEqual(res["status"], 500)
        self.assertEqual(res["taskId"], "t_fail")
        self.assertIn("mock failure", res["message"])

    def test_test_and_token_status_commands(self) -> None:
        status = self._run("token-status")
        self.assertEqual(status, {"ok": True, "configured": True, "tokenFile": str(self.token_file)})

        res = self._run("test")
        self.assertTrue(res["ok"])
        self.assertEqual([p["id"] for p in res["projects"]], ["p1", "p2"])

    def test_open_app_uses_ticktick_from_path(self) -> None:
        bin_dir = self.home / "bin"
        bin_dir.mkdir()
        marker = self.home / "launched.txt"
        fake = bin_dir / "ticktick"
        fake.write_text(f"#!/bin/sh\necho launched > {shlex.quote(str(marker))}\n", encoding="utf-8")
        fake.chmod(fake.stat().st_mode | stat.S_IXUSR)

        res = self._run(
            "open-app",
            extra_env={"PATH": f"{bin_dir}{os.pathsep}{os.environ.get('PATH', '')}"},
        )
        self.assertTrue(res["ok"])
        self.assertEqual(res["opened"], str(fake))

        deadline = time.time() + 3
        while time.time() < deadline and not marker.exists():
            time.sleep(0.05)
        self.assertTrue(marker.exists(), "sahte ticktick betiği çalıştırılmadı")


if __name__ == "__main__":
    unittest.main()
