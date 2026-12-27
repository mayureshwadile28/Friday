"""
Ultra-fast, zero-disk RAM ring buffer for Friday's Live Console & Server Analytics.
Designed specifically so Anti-Nuke hot paths never slow down:
  - O(1) deque append (~0.5 microseconds)
  - Zero disk I/O, zero async awaits, zero Discord REST calls
  - Capped at 300 events/guild (<150 KB RAM per active server)
"""

from collections import deque, defaultdict
from datetime import datetime, timezone
import threading
import time

START_TIME = time.time()
MAX_EVENTS_PER_GUILD = 300
MAX_HOURS_KEEP = 24
MAX_TOP_KEYS = 80

_lock = threading.Lock()
_seq = 0
_events = {}      # gid_str -> deque of event dicts
_analytics = {}   # gid_str -> compact counter dicts


def _hour_key(ts: float | None = None) -> str:
    dt = datetime.fromtimestamp(ts or time.time(), tz=timezone.utc)
    return dt.strftime("%Y-%m-%d %H:00")


def _new_analytics() -> dict:
    return {
        "messages": defaultdict(int),      # hour_key -> count
        "commands": defaultdict(int),      # hour_key -> count
        "human_joins": defaultdict(int),   # hour_key -> count
        "bot_joins": defaultdict(int),     # hour_key -> count
        "leaves": defaultdict(int),        # hour_key -> count
        "security": defaultdict(int),      # hour_key -> count
        "vc_peak": defaultdict(int),       # hour_key -> peak humans in VC
        "top_commands": defaultdict(int),  # cmd_name -> count
        "top_channels": defaultdict(int),  # channel_name -> count
        "totals": {
            "messages": 0,
            "commands": 0,
            "human_joins": 0,
            "bot_joins": 0,
            "leaves": 0,
            "security": 0,
            "errors": 0,
        },
    }


def _get_analytics(gid_str: str) -> dict:
    a = _analytics.get(gid_str)
    if a is None:
        a = _new_analytics()
        _analytics[gid_str] = a
    return a


def _prune_hour_map(m: dict, cutoff_ts: float):
    if len(m) <= MAX_HOURS_KEEP + 6:
        return
    cutoff_key = _hour_key(cutoff_ts)
    stale = [k for k in m if k < cutoff_key]
    for k in stale:
        m.pop(k, None)


def _prune_top_map(m: dict):
    if len(m) <= MAX_TOP_KEYS:
        return
    # Keep top 40 entries
    top = sorted(m.items(), key=lambda kv: kv[1], reverse=True)[:40]
    m.clear()
    m.update(top)


def log_event(
    guild_id,
    category: str,
    title: str,
    detail: str = "",
    level: str = "info",
    actor: str = "",
):
    """
    Append one lightweight event to a guild's RAM ring buffer.
    Safe to call from hot paths — NEVER awaits, NEVER hits disk or network.
    category: antinuke | command | mod | role | channel | giveaway | member | voice | error | system
    level:    info | ok | warn | danger
    """
    global _seq
    if not guild_id:
        return
    gid_str = str(guild_id)
    now = time.time()
    entry = {
        "ts": now,
        "iso": datetime.fromtimestamp(now, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "cat": (category or "system")[:16],
        "level": (level or "info")[:10],
        "actor": (actor or "")[:48],
        "title": (title or "")[:120],
        "detail": (detail or "")[:240],
    }
    try:
        with _lock:
            _seq += 1
            entry["seq"] = _seq
            buf = _events.get(gid_str)
            if buf is None:
                buf = deque(maxlen=MAX_EVENTS_PER_GUILD)
                _events[gid_str] = buf
            buf.append(entry)
            if category == "error":
                _get_analytics(gid_str)["totals"]["errors"] += 1
    except Exception:
        pass


def record_message(guild_id, channel_name: str = ""):
    if not guild_id:
        return
    gid_str = str(guild_id)
    hk = _hour_key()
    try:
        with _lock:
            a = _get_analytics(gid_str)
            a["messages"][hk] += 1
            a["totals"]["messages"] += 1
            if channel_name:
                cname = f"#{channel_name[:32]}"
                a["top_channels"][cname] += 1
                _prune_top_map(a["top_channels"])
            _prune_hour_map(a["messages"], time.time() - MAX_HOURS_KEEP * 3600)
    except Exception:
        pass


def record_command(guild_id, command_name: str):
    if not guild_id:
        return
    gid_str = str(guild_id)
    hk = _hour_key()
    try:
        with _lock:
            a = _get_analytics(gid_str)
            a["commands"][hk] += 1
            a["totals"]["commands"] += 1
            if command_name:
                a["top_commands"][command_name[:40]] += 1
                _prune_top_map(a["top_commands"])
            _prune_hour_map(a["commands"], time.time() - MAX_HOURS_KEEP * 3600)
    except Exception:
        pass


def record_join(guild_id, is_bot: bool = False):
    if not guild_id:
        return
    gid_str = str(guild_id)
    hk = _hour_key()
    key = "bot_joins" if is_bot else "human_joins"
    try:
        with _lock:
            a = _get_analytics(gid_str)
            a[key][hk] += 1
            a["totals"][key] += 1
            _prune_hour_map(a[key], time.time() - MAX_HOURS_KEEP * 3600)
    except Exception:
        pass


def record_leave(guild_id):
    if not guild_id:
        return
    gid_str = str(guild_id)
    hk = _hour_key()
    try:
        with _lock:
            a = _get_analytics(gid_str)
            a["leaves"][hk] += 1
            a["totals"]["leaves"] += 1
            _prune_hour_map(a["leaves"], time.time() - MAX_HOURS_KEEP * 3600)
    except Exception:
        pass


def record_security(guild_id):
    if not guild_id:
        return
    gid_str = str(guild_id)
    hk = _hour_key()
    try:
        with _lock:
            a = _get_analytics(gid_str)
            a["security"][hk] += 1
            a["totals"]["security"] += 1
            _prune_hour_map(a["security"], time.time() - MAX_HOURS_KEEP * 3600)
    except Exception:
        pass


def record_vc_count(guild_id, human_count: int):
    if not guild_id:
        return
    gid_str = str(guild_id)
    hk = _hour_key()
    try:
        with _lock:
            a = _get_analytics(gid_str)
            if human_count > a["vc_peak"][hk]:
                a["vc_peak"][hk] = int(human_count)
            _prune_hour_map(a["vc_peak"], time.time() - MAX_HOURS_KEEP * 3600)
    except Exception:
        pass


def get_snapshot(guild_id, since_seq: int = 0) -> dict:
    """Return incremental events after `since_seq` + compact 24h analytics arrays."""
    gid_str = str(guild_id)
    now = time.time()
    hours = [_hour_key(now - (MAX_HOURS_KEEP - 1 - i) * 3600) for i in range(MAX_HOURS_KEEP)]
    labels = [h[-5:] for h in hours]  # "HH:00" UTC

    with _lock:
        buf = _events.get(gid_str)
        if buf:
            new_events = [e for e in buf if e["seq"] > since_seq]
            last_seq = buf[-1]["seq"]
        else:
            new_events = []
            last_seq = _seq

        a = _get_analytics(gid_str)
        top_cmds = sorted(a["top_commands"].items(), key=lambda kv: kv[1], reverse=True)[:8]
        top_chans = sorted(a["top_channels"].items(), key=lambda kv: kv[1], reverse=True)[:8]
        analytics_out = {
            "labels": labels,
            "messages": [a["messages"].get(h, 0) for h in hours],
            "commands": [a["commands"].get(h, 0) for h in hours],
            "human_joins": [a["human_joins"].get(h, 0) for h in hours],
            "bot_joins": [a["bot_joins"].get(h, 0) for h in hours],
            "leaves": [a["leaves"].get(h, 0) for h in hours],
            "security": [a["security"].get(h, 0) for h in hours],
            "vc_peak": [a["vc_peak"].get(h, 0) for h in hours],
            "top_commands": {"labels": [k for k, _ in top_cmds], "values": [v for _, v in top_cmds]},
            "top_channels": {"labels": [k for k, _ in top_chans], "values": [v for _, v in top_chans]},
            "totals": dict(a["totals"]),
        }

    return {
        "events": new_events,
        "next_seq": max(since_seq, last_seq),
        "analytics": analytics_out,
        "uptime_secs": int(now - START_TIME),
    }
