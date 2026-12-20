#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""TickTick Plasma widget helper.

Reads the TickTick Open API personal token from
~/.config/ticktick-widget/token and exposes small JSON commands
(widget-data, complete, abandon, open-app, test, token-status) that the
KDE Plasma widget consumes.

Standard library only. Every command prints a single JSON object on stdout.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib import error, parse, request

HOME = Path(os.environ.get("TICKTICK_WIDGET_HOME") or Path.home())
CONFIG_DIR = Path(os.environ.get("TICKTICK_WIDGET_CONFIG_DIR") or (HOME / ".config" / "ticktick-widget"))
CACHE_DIR = Path(os.environ.get("TICKTICK_WIDGET_CACHE_DIR") or (HOME / ".cache" / "ticktick-widget"))
TOKEN_FILE = Path(os.environ.get("TICKTICK_WIDGET_TOKEN_FILE") or (CONFIG_DIR / "token"))
PROJECTS_CACHE = CACHE_DIR / "projects.json"
LAST_CACHE = CACHE_DIR / "last.json"
API_BASE = (os.environ.get("TICKTICK_API_BASE") or "https://api.ticktick.com/open/v1").rstrip("/")
HTTP_TIMEOUT = 15
LAST_CACHE_TTL = 25
PROJECTS_CACHE_TTL = 900

ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,96}$")
ISO_RE = re.compile(
    r"^(\d{4})-(\d{2})-(\d{2})[T ](\d{2}):(\d{2}):(\d{2})(?:\.(\d+))?\s*(Z|[+-]\d{2}:?\d{2})?$"
)

SUPPORTED_LANGUAGES = ("en", "tr")
ACTIVE_LANG = "en"

MESSAGES = {
    "en": {
        "token_missing": (
            "TickTick API token was not found. In the TickTick web app (Settings → Account → API Token), "
            "create a token and save it to ~/.config/ticktick-widget/token."
        ),
        "auth_error": (
            "The API token is invalid or unauthorized (HTTP {status}). In the TickTick web app "
            "(Settings → Account → API Token), create a new token and update "
            "~/.config/ticktick-widget/token."
        ),
        "rate_limit": "TickTick API rate limit exceeded (HTTP 429). Try again in a little while.",
        "api_error_prefix": "TickTick API error (HTTP {status})",
        "api_unreachable": "Could not reach TickTick",
        "network_error": "Network error: {reason}",
        "timeout": "Request timed out.",
        "bad_response": "Could not parse API response.",
        "task_info_missing": "Could not get task details.",
        "invalid_id": "Invalid task or project ID.",
        "app_not_found": (
            "TickTick application was not found. Install the desktop app, make sure `ticktick` is on "
            "your PATH, or install the Flatpak version, or open TickTick manually."
        ),
        "app_launch_failed": "Could not launch TickTick: {error}",
        "usage_none": "No command specified (widget-data, complete, abandon, open-app, test, token-status).",
        "usage_complete": "Usage: complete <projectId> <taskId>",
        "usage_abandon": "Usage: abandon <projectId> <taskId>",
        "unknown_command": "Unknown command: {cmd}",
        "untitled": "(untitled)",
        "inbox": "Inbox",
        "project_default": "Project",
        "group_overdue": "Overdue",
        "group_today": "Today",
        "group_tomorrow": "Tomorrow",
        "group_upcoming": "Upcoming",
        "all_day": "All day",
        "stale_warning": "Could not fetch live data; showing cache: {reason}",
        "network_short": "network error",
        "months": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
    },
    "tr": {
        "token_missing": (
            "TickTick API token'ı bulunamadı. TickTick web arayüzünde (Ayarlar → Hesap → API Token) "
            "bir token oluşturup ~/.config/ticktick-widget/token dosyasına kaydet."
        ),
        "auth_error": (
            "API token'ı geçersiz veya yetkisiz (HTTP {status}). TickTick web arayüzünden "
            "(Ayarlar → Hesap → API Token) yeni bir token oluşturup ~/.config/ticktick-widget/token "
            "dosyasını güncelle."
        ),
        "rate_limit": "TickTick API istek sınırı aşıldı (HTTP 429). Biraz sonra tekrar dene.",
        "api_error_prefix": "TickTick API hatası (HTTP {status})",
        "api_unreachable": "TickTick'e ulaşılamadı",
        "network_error": "Ağ hatası: {reason}",
        "timeout": "İstek zaman aşımına uğradı.",
        "bad_response": "API yanıtı okunamadı.",
        "task_info_missing": "Görev bilgisi alınamadı.",
        "invalid_id": "Geçersiz görev veya proje kimliği.",
        "app_not_found": (
            "TickTick uygulaması bulunamadı. PATH'te ticktick komutu yoksa Flatpak sürümünü "
            "kurabilir veya TickTick'u elle açabilirsin."
        ),
        "app_launch_failed": "TickTick başlatılamadı: {error}",
        "usage_none": "Komut belirtilmedi (widget-data, complete, abandon, open-app, test, token-status).",
        "usage_complete": "Kullanım: complete <projectId> <taskId>",
        "usage_abandon": "Kullanım: abandon <projectId> <taskId>",
        "unknown_command": "Bilinmeyen komut: {cmd}",
        "untitled": "(başlıksız)",
        "inbox": "Gelen Kutusu",
        "project_default": "Proje",
        "group_overdue": "Geciken",
        "group_today": "Bugün",
        "group_tomorrow": "Yarın",
        "group_upcoming": "Yaklaşan",
        "all_day": "Tüm gün",
        "stale_warning": "Canlı veri alınamadı, önbellek gösteriliyor: {reason}",
        "network_short": "ağ hatası",
        "months": ["Oca", "Şub", "Mar", "Nis", "May", "Haz", "Tem", "Ağu", "Eyl", "Eki", "Kas", "Ara"],
    },
}


def pick_language(value: str | None) -> str | None:
    raw = str(value or "").strip().lower().replace("-", "_")
    if raw == "tr" or raw.startswith("tr_"):
        return "tr"
    if raw == "en" or raw.startswith("en_"):
        return "en"
    return None


def detect_language() -> str:
    override = pick_language(os.environ.get("TICKTICK_WIDGET_LANG"))
    if override:
        return override
    for var in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG"):
        for part in str(os.environ.get(var) or "").split(":"):
            code = pick_language(part)
            if code:
                return code
    return "en"


def set_language(value: str | None = None) -> None:
    global ACTIVE_LANG
    if value is None:
        ACTIVE_LANG = detect_language()
    else:
        ACTIVE_LANG = pick_language(value) or "en"


def t(key: str, **kwargs):
    table = MESSAGES.get(ACTIVE_LANG, MESSAGES["en"])
    value = table.get(key, MESSAGES["en"].get(key, key))
    if kwargs and isinstance(value, str):
        return value.format(**kwargs)
    return value


def extract_language(argv: list[str]) -> tuple[str | None, list[str]]:
    lang = None
    rest: list[str] = []
    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg == "--lang" and i + 1 < len(argv):
            lang = argv[i + 1]
            i += 2
        elif arg.startswith("--lang="):
            lang = arg.split("=", 1)[1]
            i += 1
        else:
            rest.append(arg)
            i += 1
    return lang, rest


class ApiError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = int(status or 0)
        self.message = message


def emit(obj: dict) -> None:
    text = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    sys.stdout.write(text + "\n")
    sys.stdout.flush()
    raise SystemExit(0)


def token_missing_payload() -> dict:
    return {"ok": False, "error": "token_missing", "message": t("token_missing")}


def api_error_payload(exc: ApiError, extra: dict | None = None) -> dict:
    if exc.status in (401, 403):
        code = "auth"
        msg = t("auth_error", status=exc.status)
    elif exc.status == 429:
        code = "rate_limit"
        msg = t("rate_limit")
    else:
        code = "api_error"
        prefix = t("api_error_prefix", status=exc.status) if exc.status else t("api_unreachable")
        msg = f"{prefix}: {exc.message}" if exc.message else prefix
    payload = {"ok": False, "error": code, "message": msg}
    if exc.status:
        payload["status"] = exc.status
    if extra:
        payload.update(extra)
    return payload


def read_token() -> str | None:
    try:
        raw = TOKEN_FILE.read_text(encoding="utf-8-sig").strip()
    except (FileNotFoundError, OSError, UnicodeDecodeError):
        return None
    if not raw:
        return None
    raw = raw.splitlines()[0].strip()
    if raw.lower().startswith("bearer "):
        raw = raw[7:].strip()
    if len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in "\"'":
        raw = raw[1:-1].strip()
    return raw or None


def api_call(method: str, path: str, token: str, payload=None, query: dict | None = None):
    url = API_BASE + path
    if query:
        url += "?" + parse.urlencode(query)
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/json",
        "User-Agent": "ticktick-kde-widget/0.1",
    }
    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    elif method.upper() in ("POST", "PUT", "PATCH"):
        data = b""
    req = request.Request(url, data=data, headers=headers, method=method.upper())
    try:
        with request.urlopen(req, timeout=HTTP_TIMEOUT) as resp:
            body = resp.read()
    except error.HTTPError as exc:
        detail = ""
        try:
            raw = exc.read().decode("utf-8", "replace")
            try:
                parsed = json.loads(raw)
                if isinstance(parsed, dict):
                    detail = str(
                        parsed.get("errorMessage") or parsed.get("message") or parsed.get("error") or raw
                    )
                else:
                    detail = raw
            except Exception:
                detail = raw
        except Exception:
            detail = ""
        detail = (detail or str(exc.reason or "")).strip().replace("\n", " ")[:300]
        raise ApiError(exc.code, detail) from None
    except error.URLError as exc:
        raise ApiError(0, t("network_error", reason=exc.reason)) from None
    except TimeoutError:
        raise ApiError(0, t("timeout")) from None
    except OSError as exc:
        raise ApiError(0, str(exc)) from None
    if not body:
        return None
    try:
        return json.loads(body.decode("utf-8"))
    except Exception as exc:
        raise ApiError(0, t("bad_response")) from exc


def parse_dt(value) -> datetime | None:
    if not isinstance(value, str):
        return None
    match = ISO_RE.match(value.strip())
    if not match:
        return None
    year, month, day, hour, minute, second, _fraction, tz = match.groups()
    if tz in (None, "Z"):
        tzinfo = timezone.utc
    else:
        tz = tz.replace(":", "")
        sign = 1 if tz[0] == "+" else -1
        tzinfo = timezone(sign * timedelta(hours=int(tz[1:3]), minutes=int(tz[3:5])))
    try:
        return datetime(int(year), int(month), int(day), int(hour), int(minute), int(second), tzinfo=tzinfo)
    except ValueError:
        return None


def fmt_api(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%dT%H:%M:%S%z")


def load_projects(token: str, force: bool = False) -> list[dict]:
    cached = None
    try:
        cached = json.loads(PROJECTS_CACHE.read_text(encoding="utf-8"))
    except Exception:
        cached = None
    if not force and isinstance(cached, dict) and isinstance(cached.get("projects"), list):
        try:
            if time.time() - float(cached.get("fetchedAt") or 0) < PROJECTS_CACHE_TTL:
                return cached["projects"]
        except (TypeError, ValueError):
            pass
    try:
        data = api_call("GET", "/project", token)
    except ApiError as exc:
        if exc.status in (401, 403):
            raise
        if isinstance(cached, dict) and isinstance(cached.get("projects"), list):
            return cached["projects"]
        raise
    if isinstance(data, dict):
        data = data.get("projects") or []
    projects: list[dict] = []
    if isinstance(data, list):
        for item in data:
            if not isinstance(item, dict):
                continue
            pid = item.get("id")
            if not pid:
                continue
            projects.append(
                {
                    "id": str(pid),
                    "name": str(item.get("name") or t("project_default")),
                    "color": str(item.get("color") or "#888888"),
                    "kind": str(item.get("kind") or "TASK"),
                }
            )
    try:
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        tmp = PROJECTS_CACHE.with_suffix(".tmp")
        tmp.write_text(
            json.dumps({"fetchedAt": time.time(), "projects": projects}, ensure_ascii=False),
            encoding="utf-8",
        )
        tmp.replace(PROJECTS_CACHE)
    except OSError:
        pass
    return projects


def fetch_undone(token: str, start: datetime, end: datetime) -> list[dict]:
    payload = {"startDate": fmt_api(start), "endDate": fmt_api(end)}
    data = api_call("POST", "/task/undone", token, payload=payload)
    tasks: list[dict] = []

    def collect(node):
        if isinstance(node, list):
            for entry in node:
                if isinstance(entry, dict):
                    if "id" in entry and ("title" in entry or "projectId" in entry):
                        tasks.append(entry)
                    else:
                        collect(entry)
        elif isinstance(node, dict):
            for value in node.values():
                collect(value)

    collect(data)
    return tasks


def read_last_cache(sig: dict) -> dict | None:
    try:
        cached = json.loads(LAST_CACHE.read_text(encoding="utf-8"))
    except Exception:
        return None
    if not isinstance(cached, dict):
        return None
    if cached.get("sig") != sig:
        return None
    payload = cached.get("payload")
    if not isinstance(payload, dict) or not payload.get("ok"):
        return None
    try:
        age = time.time() - float(cached.get("ts") or 0)
    except (TypeError, ValueError):
        age = 10**9
    return {"payload": payload, "age": age}


def write_last_cache(sig: dict, payload: dict) -> None:
    try:
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        tmp = LAST_CACHE.with_suffix(".tmp")
        tmp.write_text(json.dumps({"ts": time.time(), "sig": sig, "payload": payload}, ensure_ascii=False), encoding="utf-8")
        tmp.replace(LAST_CACHE)
    except OSError:
        pass


def format_time_label(bucket: str, due_local: datetime, is_all_day: bool) -> str:
    if bucket == "today":
        return t("all_day") if is_all_day else due_local.strftime("%H:%M")
    if bucket == "tomorrow":
        return t("all_day") if is_all_day else due_local.strftime("%H:%M")
    months = t("months")
    day_label = f"{due_local.day} {months[due_local.month - 1]}"
    return day_label if is_all_day else f"{day_label} {due_local.strftime('%H:%M')}"


def build_widget_data(days_ahead: int, show_overdue: bool, max_per_group: int, force: bool) -> dict:
    token = read_token()
    if not token:
        return token_missing_payload()

    days_ahead = max(1, min(13, int(days_ahead)))
    max_per_group = max(1, min(50, int(max_per_group)))
    show_overdue = bool(show_overdue)
    sig = {"d": days_ahead, "o": show_overdue, "m": max_per_group, "l": ACTIVE_LANG}

    if not force:
        cached = read_last_cache(sig)
        if cached and cached["age"] < LAST_CACHE_TTL:
            return cached["payload"]

    try:
        projects = load_projects(token, force=force)
        project_map: dict[str, dict] = {p["id"]: p for p in projects}
        project_map.setdefault("inbox", {"id": "inbox", "name": t("inbox"), "color": "#4772FA"})

        now = datetime.now().astimezone()
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        today_end = today_start + timedelta(days=1) - timedelta(seconds=1)
        today_date = today_start.date()

        windows: list[tuple[datetime, datetime]] = []
        if show_overdue:
            # Undone endpoint accepts ranges of at most 14 days.
            windows.append((today_start - timedelta(days=13), today_end))
        windows.append(
            (today_start, today_start + timedelta(days=days_ahead + 1) - timedelta(seconds=1))
        )

        tasks_by_id: dict[str, dict] = {}
        seen_windows: set[tuple[str, str]] = set()
        for win_start, win_end in windows:
            key = (win_start.isoformat(), win_end.isoformat())
            if key in seen_windows:
                continue
            seen_windows.add(key)
            for task in fetch_undone(token, win_start, win_end):
                tid = task.get("id")
                if tid and str(tid) not in tasks_by_id:
                    tasks_by_id[str(tid)] = task

        buckets: dict[str, list[dict]] = {"overdue": [], "today": [], "tomorrow": [], "upcoming": []}
        for task in tasks_by_id.values():
            try:
                if int(task.get("status") or 0) != 0:
                    continue
            except (TypeError, ValueError):
                pass
            raw_due = task.get("dueDate") or task.get("startDate")
            due_utc = parse_dt(raw_due)
            if due_utc is None:
                continue
            due_local = due_utc.astimezone()
            due_date = due_local.date()
            if due_date < today_date:
                bucket = "overdue"
            elif due_date == today_date:
                bucket = "today"
            elif due_date == today_date + timedelta(days=1):
                bucket = "tomorrow"
            elif due_date <= today_date + timedelta(days=days_ahead):
                bucket = "upcoming"
            else:
                continue

            pid = str(task.get("projectId") or "inbox")
            proj = project_map.get(pid)
            if not proj:
                if pid == "inbox" or pid.startswith("inbox"):
                    proj = {"id": pid, "name": t("inbox"), "color": "#4772FA"}
                else:
                    proj = {"id": pid, "name": "TickTick", "color": "#888888"}
            is_all_day = bool(task.get("isAllDay"))
            try:
                priority = int(task.get("priority") or 0)
            except (TypeError, ValueError):
                priority = 0
            title = str(task.get("title") or "").strip() or t("untitled")
            buckets[bucket].append(
                {
                    "id": str(task.get("id")),
                    "projectId": pid,
                    "title": title,
                    "priority": priority,
                    "isAllDay": is_all_day,
                    "projectName": str(proj.get("name") or "TickTick"),
                    "projectColor": str(proj.get("color") or "#888888"),
                    "timeLabel": format_time_label(bucket, due_local, is_all_day),
                    "_sort": (due_local, -priority, title.lower()),
                }
            )

        group_defs = [
            ("overdue", t("group_overdue")),
            ("today", t("group_today")),
            ("tomorrow", t("group_tomorrow")),
            ("upcoming", t("group_upcoming")),
        ]
        groups: list[dict] = []
        counts = {"overdue": 0, "today": 0, "tomorrow": 0, "upcoming": 0, "total": 0}
        for key, title in group_defs:
            if key == "overdue" and not show_overdue:
                continue
            items = sorted(buckets[key], key=lambda entry: entry["_sort"])
            total = len(items)
            counts[key] = total
            if total == 0:
                continue
            shown = [{k: v for k, v in entry.items() if not k.startswith("_")} for entry in items[:max_per_group]]
            groups.append(
                {
                    "key": key,
                    "title": title,
                    "total": total,
                    "hidden": max(0, total - len(shown)),
                    "tasks": shown,
                }
            )
        counts["total"] = counts["overdue"] + counts["today"] + counts["tomorrow"] + counts["upcoming"]

        payload = {
            "ok": True,
            "generatedAt": now.strftime("%Y-%m-%dT%H:%M:%S"),
            "generatedAtTime": now.strftime("%H:%M"),
            "groups": groups,
            "counts": counts,
        }
        write_last_cache(sig, payload)
        return payload
    except ApiError as exc:
        if exc.status not in (401, 403):
            cached = read_last_cache(sig)
            if cached:
                payload = dict(cached["payload"])
                payload["warning"] = t("stale_warning", reason=exc.message or t("network_short"))
                payload["stale"] = True
                return payload
        return api_error_payload(exc)


def run_complete(project_id: str, task_id: str) -> dict:
    if not ID_RE.match(project_id) or not ID_RE.match(task_id):
        return {"ok": False, "error": "invalid_id", "message": t("invalid_id"), "taskId": task_id}
    token = read_token()
    if not token:
        payload = token_missing_payload()
        payload["taskId"] = task_id
        return payload
    try:
        api_call(
            "POST",
            f"/project/{parse.quote(project_id, safe='')}/task/{parse.quote(task_id, safe='')}/complete",
            token,
        )
    except ApiError as exc:
        payload = api_error_payload(exc)
        payload["taskId"] = task_id
        return payload
    try:
        LAST_CACHE.unlink()
    except OSError:
        pass
    return {"ok": True, "completed": task_id, "taskId": task_id}


def run_abandon(project_id: str, task_id: str) -> dict:
    if not ID_RE.match(project_id) or not ID_RE.match(task_id):
        return {"ok": False, "error": "invalid_id", "message": t("invalid_id"), "taskId": task_id}
    token = read_token()
    if not token:
        payload = token_missing_payload()
        payload["taskId"] = task_id
        return payload
    try:
        task = api_call(
            "GET",
            f"/project/{parse.quote(project_id, safe='')}/task/{parse.quote(task_id, safe='')}",
            token,
        )
        if not isinstance(task, dict):
            raise ApiError(0, t("task_info_missing"))
        fields = (
            "id",
            "projectId",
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
        payload = {key: task[key] for key in fields if key in task and task[key] is not None}
        payload.setdefault("id", task_id)
        payload.setdefault("projectId", project_id)
        payload.setdefault("title", str(task.get("title") or ""))
        payload["status"] = -1
        api_call("POST", f"/task/{parse.quote(task_id, safe='')}", token, payload=payload)
    except ApiError as exc:
        payload = api_error_payload(exc)
        payload["taskId"] = task_id
        return payload
    try:
        LAST_CACHE.unlink()
    except OSError:
        pass
    return {"ok": True, "abandoned": task_id, "taskId": task_id}


TICKTICK_FLATPAK_ID = "com.ticktick.TickTick"


def find_ticktick_command() -> list[str] | None:
    which = shutil.which("ticktick")
    if which:
        return [which]
    candidates = [
        HOME / ".local" / "bin" / "ticktick",
        Path("/usr/bin/ticktick"),
        Path("/usr/local/bin/ticktick"),
        Path("/var/lib/flatpak/exports/bin") / TICKTICK_FLATPAK_ID,
        HOME / ".local" / "share" / "flatpak" / "exports" / "bin" / TICKTICK_FLATPAK_ID,
    ]
    for candidate in candidates:
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return [str(candidate)]
    flatpak = shutil.which("flatpak")
    if flatpak:
        try:
            check = subprocess.run(
                [flatpak, "info", TICKTICK_FLATPAK_ID],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=3,
            )
        except (OSError, subprocess.SubprocessError):
            check = None
        if check is not None and check.returncode == 0:
            return [flatpak, "run", TICKTICK_FLATPAK_ID]
    return None


def run_open_app() -> dict:
    cmd = find_ticktick_command()
    if cmd is None:
        return {
            "ok": False,
            "error": "app_not_found",
            "message": t("app_not_found"),
        }
    try:
        subprocess.Popen(
            cmd,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
    except OSError as exc:
        return {"ok": False, "error": "app_launch_failed", "message": t("app_launch_failed", error=exc)}
    return {"ok": True, "opened": cmd[0]}


def run_test() -> dict:
    token = read_token()
    if not token:
        return token_missing_payload()
    try:
        projects = load_projects(token, force=True)
    except ApiError as exc:
        return api_error_payload(exc)
    return {
        "ok": True,
        "projects": [{"id": p["id"], "name": p["name"]} for p in projects],
    }


def main(argv: list[str]) -> None:
    lang_option, argv = extract_language(argv)
    set_language(lang_option)
    if not argv:
        emit({"ok": False, "error": "usage", "message": t("usage_none")})
    cmd = argv[0]
    if cmd == "widget-data":
        days_ahead = 7
        show_overdue = 1
        max_per_group = 10
        force = False
        i = 1
        while i < len(argv):
            arg = argv[i]
            nxt = argv[i + 1] if i + 1 < len(argv) else None
            if arg == "--days-ahead" and nxt is not None:
                try:
                    days_ahead = int(nxt)
                except ValueError:
                    pass
                i += 2
            elif arg == "--show-overdue" and nxt is not None:
                try:
                    show_overdue = int(nxt)
                except ValueError:
                    pass
                i += 2
            elif arg == "--max" and nxt is not None:
                try:
                    max_per_group = int(nxt)
                except ValueError:
                    pass
                i += 2
            elif arg == "--force":
                force = True
                i += 1
            else:
                i += 1
        emit(build_widget_data(days_ahead, bool(show_overdue), max_per_group, force))
    elif cmd == "complete":
        if len(argv) < 3:
            emit({"ok": False, "error": "usage", "message": t("usage_complete")})
        emit(run_complete(argv[1], argv[2]))
    elif cmd == "abandon":
        if len(argv) < 3:
            emit({"ok": False, "error": "usage", "message": t("usage_abandon")})
        emit(run_abandon(argv[1], argv[2]))
    elif cmd == "open-app":
        emit(run_open_app())
    elif cmd == "test":
        emit(run_test())
    elif cmd == "token-status":
        token = read_token()
        emit({"ok": True, "configured": bool(token), "tokenFile": str(TOKEN_FILE)})
    else:
        emit({"ok": False, "error": "usage", "message": t("unknown_command", cmd=cmd)})


if __name__ == "__main__":
    main(sys.argv[1:])
