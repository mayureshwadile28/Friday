import atexit
import json
import os
import tempfile
import threading
import time

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "friday_memory.json")


class Database:
    def __init__(self):
        self._lock = threading.RLock()
        self._last_mtime_ns = 0
        self._last_size = -1
        self._dirty = False
        self._flush_timer = None
        self._flush_delay = 0.25  # Coalesce rapid bursts into a single disk write
        self.reload(force=True)
        atexit.register(self.flush)

    def _default_schema(self):
        return {
            "nuke_settings": {},
            "whitelist": {},
            "antinuke_active": {},
            "server_logs": {},
            "banned_words": {},
            "abuse_whitelist": {},
            "xp_data": {},
            "level_channels": {},
            "level_messages": {},
            "reaction_roles": {},
            "reaction_roles_meta": {},
            "ignored_private": {},
            "lockdown_active": {},
            "announcement_channels": {},
            "tickets": {},
            "level_modes": {},
            "security_settings": {},
            "custom_responses": {},
            "feature_whitelists": {},
            "autoreact": {},
            "autoresponder": {},
            "media_channels": {},
            "media_whitelist": {},
            "media_announcements": {},
            "liked_songs": {},
            "playlists": {},
            "active_playlists": {},
            "ludo_games": {},
            "warnings": {},
            "first_welcome": {},
            "first_chat_welcomes": {},
            "first_welcome_allow_test": {},
            "welcome": {},
            "farewell": {},
            "join_announce": {},
            "afk_data": {},
            "user_memories": {},
            "server_instructions": {},
            "temp_voice": {},
            "server_backups": {},
            "special_invites": {},
            "giveaways": {},
            "giveaways_config": {},
            "birthdays": {},
            "birthdays_restricted": {},
            "birthdays_config": {},
            "scheduled_announcements": {},
            "applications": {},
            "rank_card_backgrounds": {},
            "levelup_card_backgrounds": {},
            "invite_card_backgrounds": {},
            "activity_card_backgrounds": {},
            "leaderboard_card_backgrounds": {},
            "vc_card_backgrounds": {},
            "music_card_backgrounds": {},
            "invite_tracker": {},
            "invite_counts": {},
            "invite_history": {},
            "booster_perks": {},
            "booster_backgrounds": {},
            "locked_channels": {},
            "custom_prefixes": {},
            "music_prefixes": {},
            "prefix_whitelist": {},
            "saved_reaction_roles": {},
            "bot_command_channels": {},
            "music_command_channels": {},
            "court_config": {},
            "court_cases": {},
            "court_records": {},
            "economy_config": {},
            "economy_channels": {},
            "economy_log_channels": {},
            "tts_config": {},
            "daily_greetings": {},
        }

    def load_data(self):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except FileNotFoundError:
            return self._default_schema()

    def reload(self, force: bool = False):
        """Reload data from disk only if the file actually changed (mtime/size check)."""
        lock = getattr(self, "_lock", None)
        if lock is not None:
            with lock:
                self._do_reload(force=force)
        else:
            self._do_reload(force=force)

    def _do_reload(self, force: bool = False):
        try:
            if not os.path.exists(DATA_FILE):
                if force or "data" not in self.__dict__:
                    data = self._default_schema()
                    self.data = data
                    for k, v in data.items():
                        self.__dict__[k] = v
                return

            # If we have unsaved in-memory edits, don't clobber them unless forced
            if self._dirty and not force:
                return

            st = os.stat(DATA_FILE)
            if not force and st.st_mtime_ns == self._last_mtime_ns and st.st_size == self._last_size:
                return

            with open(DATA_FILE, "r", encoding="utf-8") as f:
                disk = json.load(f)
            if isinstance(disk, dict):
                merged = self._default_schema()
                merged.update(disk)
                self.data = merged
                for k, v in merged.items():
                    self.__dict__[k] = v
                self._last_mtime_ns = st.st_mtime_ns
                self._last_size = st.st_size
        except Exception as e:
            print(f"Error reloading database: {e}")

    def __getattr__(self, name):
        """Dynamic fallback to ensure no missing attribute ever raises AttributeError."""
        if name.startswith("_"):
            raise AttributeError(name)
        if "data" in self.__dict__ and isinstance(self.data, dict) and name in self.data:
            val = self.data[name]
            self.__dict__[name] = val
            return val
        default_val = {}
        if "data" in self.__dict__ and isinstance(self.data, dict):
            self.data[name] = default_val
        self.__dict__[name] = default_val
        return default_val

    def _build_payload_locked(self) -> dict:
        payload = {}
        if hasattr(self, "data") and isinstance(self.data, dict):
            payload.update(self.data)
        for k, v in self.__dict__.items():
            if k != "data" and not k.startswith("_"):
                payload[k] = v
        self.data = payload
        return payload

    def _write_snapshot(self, serialized: bytes):
        dir_name = os.path.dirname(DATA_FILE) or "."
        tmp_fd, tmp_path = tempfile.mkstemp(dir=dir_name, prefix="friday_mem_", suffix=".tmp")
        try:
            with os.fdopen(tmp_fd, "wb") as f:
                f.write(serialized)
            os.replace(tmp_path, DATA_FILE)
            try:
                st = os.stat(DATA_FILE)
                self._last_mtime_ns = st.st_mtime_ns
                self._last_size = st.st_size
            except OSError:
                pass
        except Exception:
            if os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except Exception:
                    pass
            with open(DATA_FILE, "wb") as f:
                f.write(serialized)

    def flush(self):
        """Immediately writes any pending changes to disk atomically."""
        with self._lock:
            timer = self._flush_timer
            self._flush_timer = None
            if timer is not None:
                try:
                    timer.cancel()
                except Exception:
                    pass
            if not self._dirty and os.path.exists(DATA_FILE):
                return
            payload = self._build_payload_locked()
            self._dirty = False
            try:
                serialized = json.dumps(payload, indent=2, ensure_ascii=False).encode("utf-8")
            except Exception:
                serialized = json.dumps(payload, indent=2).encode("utf-8")
        self._write_snapshot(serialized)

    def save_data(self, force: bool = False):
        """
        Non-blocking debounced save by default so Discord event handlers (especially Anti-Nuke)
        never stall on synchronous JSON file I/O. Pass force=True to flush immediately.
        """
        if force:
            with self._lock:
                self._dirty = True
            self.flush()
            return

        with self._lock:
            self._dirty = True
            if self._flush_timer is None:
                t = threading.Timer(self._flush_delay, self.flush)
                t.daemon = True
                self._flush_timer = t
                t.start()


db = Database()
