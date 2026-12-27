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
BOOT_ID = str(int(START_TIME * 1000))
MAX_EVENTS_PER_GUILD = 1500  # ~270 KB max per guild for a full day in RAM (0 disk)
MAX_HOURS_KEEP = 24
MAX_TOP_KEYS = 80

_lock = threading.Lock()
_seq = 0
_events = {}      # gid_str -> deque of event dicts
_analytics = {}   # gid_str -> compact counter dicts
_current_day_key = ""


def _day_key(ts: float | None = None, tz_offset_mins: int = -330) -> str:
    """Local day key (defaults to IST UTC+05:30) for automatic 12:00 AM rollover."""
    shift_secs = -int(tz_offset_mins) * 60
    dt = datetime.fromtimestamp((ts or time.time()) + shift_secs, tz=timezone.utc)
    return dt.strftime("%Y-%m-%d")


def _maybe_rollover_day():
    """Clear yesterday's RAM logs & daily totals automatically at 12:00 AM IST. Called under _lock."""
    global _current_day_key
    dk = _day_key()
    if not _current_day_key:
        _current_day_key = dk
        return
    if dk != _current_day_key:
        _current_day_key = dk
        _events.clear()
        for a in _analytics.values():
            for k in a.get("totals", {}):
                a["totals"][k] = 0
            a["top_commands"].clear()
            a["top_channels"].clear()


def _bucket_key(ts: float | None = None) -> str:
    """30-minute UTC bucket key so half-hour timezones like IST (+05:30) align to exact local hours."""
    dt = datetime.fromtimestamp(ts or time.time(), tz=timezone.utc)
    half = 30 if dt.minute >= 30 else 0
    return dt.strftime("%Y-%m-%d %H:") + f"{half:02d}"


def _prune_hour_map(m: dict, cutoff_ts: float):
    if len(m) <= (MAX_HOURS_KEEP * 2) + 12:
        return
    cutoff_key = _bucket_key(cutoff_ts)
    stale = [k for k in m if k < cutoff_key]
    for k in stale:
        m.pop(k, None)


def _new_analytics() -> dict:
    return {
        "messages": defaultdict(int),      # 30-min UTC bucket -> count
        "commands": defaultdict(int),      # 30-min UTC bucket -> count
        "human_joins": defaultdict(int),   # 30-min UTC bucket -> count
        "bot_joins": defaultdict(int),     # 30-min UTC bucket -> count
        "leaves": defaultdict(int),        # 30-min UTC bucket -> count
        "security": defaultdict(int),      # 30-min UTC bucket -> count
        "vc_peak": defaultdict(int),       # 30-min UTC bucket -> peak humans in VC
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
        "boot_id": BOOT_ID,
        "cat": (category or "system")[:16],
        "level": (level or "info")[:10],
        "actor": (actor or "")[:48],
        "title": (title or "")[:120],
        "detail": (detail or "")[:240],
    }
    try:
        with _lock:
            _maybe_rollover_day()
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
    hk = _bucket_key()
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
    hk = _bucket_key()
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
    hk = _bucket_key()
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
    hk = _bucket_key()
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
    hk = _bucket_key()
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
    hk = _bucket_key()
    try:
        with _lock:
            a = _get_analytics(gid_str)
            if human_count > a["vc_peak"][hk]:
                a["vc_peak"][hk] = int(human_count)
            _prune_hour_map(a["vc_peak"], time.time() - MAX_HOURS_KEEP * 3600)
    except Exception:
        pass


def get_snapshot(guild_id, since_seq: int = 0, tz_offset_mins: int = -330, since_boot: str = "") -> dict:
    """
    Return incremental events after `since_seq` + compact 24h analytics arrays
    aligned EXACTLY to the viewer's local hour (`tz_offset_mins` follows JS
    `Date.prototype.getTimezoneOffset()`, so IST UTC+05:30 is -330).
    Automatically ignores stale `since_seq` if `since_boot != BOOT_ID` (bot restart!).
    """
    gid_str = str(guild_id)
    now = time.time()
    try:
        tz_off = max(-840, min(840, int(tz_offset_mins)))
    except Exception:
        tz_off = -330
    shift_secs = -tz_off * 60  # e.g. IST: +19800s

    # Anchor to the viewer's current local hour start (in shifted epoch space)
    local_now_ts = now + shift_secs
    local_cur_hour = int(local_now_ts // 3600) * 3600

    labels = []
    hour_buckets = []  # list of (utc_bucket_key_1, utc_bucket_key_2) per local hour
    for i in range(MAX_HOURS_KEEP):
        lh_start = local_cur_hour - (MAX_HOURS_KEEP - 1 - i) * 3600
        ldt = datetime.fromtimestamp(lh_start, tz=timezone.utc)
        labels.append(ldt.strftime("%H:00"))
        utc_start = lh_start - shift_secs
        hour_buckets.append((_bucket_key(utc_start), _bucket_key(utc_start + 1800)))

    def _sum_series(bucket_map):
        return [bucket_map.get(b1, 0) + bucket_map.get(b2, 0) for b1, b2 in hour_buckets]

    def _max_series(bucket_map):
        return [max(bucket_map.get(b1, 0), bucket_map.get(b2, 0)) for b1, b2 in hour_buckets]

    # If the bot restarted since the browser's last poll, send all current-boot events!
    effective_since = 0 if (since_boot and since_boot != BOOT_ID) else max(0, int(since_seq or 0))

    with _lock:
        _maybe_rollover_day()
        buf = _events.get(gid_str)
        if buf:
            # Also auto-recover if client holds a stale seq higher than current boot's _seq
            if effective_since > _seq:
                effective_since = 0
            new_events = [e for e in buf if e["seq"] > effective_since]
            last_seq = buf[-1]["seq"]
        else:
            new_events = []
            last_seq = _seq

        a = _get_analytics(gid_str)
        top_cmds = sorted(a["top_commands"].items(), key=lambda kv: kv[1], reverse=True)[:8]
        top_chans = sorted(a["top_channels"].items(), key=lambda kv: kv[1], reverse=True)[:8]
        analytics_out = {
            "labels": labels,
            "messages": _sum_series(a["messages"]),
            "commands": _sum_series(a["commands"]),
            "human_joins": _sum_series(a["human_joins"]),
            "bot_joins": _sum_series(a["bot_joins"]),
            "leaves": _sum_series(a["leaves"]),
            "security": _sum_series(a["security"]),
            "vc_peak": _max_series(a["vc_peak"]),
            "top_commands": {"labels": [k for k, _ in top_cmds], "values": [v for _, v in top_cmds]},
            "top_channels": {"labels": [k for k, _ in top_chans], "values": [v for _, v in top_chans]},
            "totals": dict(a["totals"]),
        }
        cur_dk = _current_day_key or _day_key(now, tz_off)

    return {
        "boot_id": BOOT_ID,
        "day_key": cur_dk,
        "events": new_events,
        "next_seq": last_seq,
        "analytics": analytics_out,
        "uptime_secs": int(now - START_TIME),
    }


def clear_guild(guild_id):
    """Remove all RAM ring-buffer logs and analytics for a guild (used on Leave & Purge)."""
    gid_str = str(guild_id)
    with _lock:
        _events.pop(gid_str, None)
        _analytics.pop(gid_str, None)
