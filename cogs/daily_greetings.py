import asyncio
import datetime
import os
import random
import re
import sqlite3
import uuid
from contextlib import contextmanager
from typing import Any, Dict, List, Optional, Tuple

import discord
from discord.ext import commands, tasks

from database import db
from emoji_utils import replace_plain_emojis

try:
    from zoneinfo import ZoneInfo
    KOLKATA_TZ = ZoneInfo("Asia/Kolkata")
except Exception:
    KOLKATA_TZ = datetime.timezone(datetime.timedelta(hours=5, minutes=30), name="IST")

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
DB_FILE = os.path.join(DATA_DIR, "activity.db")

GRACE_WINDOW_MINUTES = 15

AI_STYLE_SEEDS = [
    "warm and gentle",
    "cheerful and upbeat",
    "cozy and friendly",
    "soft and affectionate",
    "playful yet sweet",
    "calm and genuine",
    "bright and encouraging",
]


def get_default_slots() -> List[Dict[str, Any]]:
    """Returns the 3 default daily routine slots for a newly initialized guild."""
    return [
        {
            "id": "good_morning",
            "name": "Good Morning",
            "enabled": False,
            "time": "08:00",
            "channel_id": "",
            "ping_type": "none",
            "ping_role_id": "",
            "mode": "ai",
            "manual_message": "Good morning everyone! Hope you all have a lovely day ahead.",
            "ai_hint": "A fresh, cheerful, natural morning greeting like a friend saying hi.",
            "include_summary": False,
            "last_sent_date": "",
        },
        {
            "id": "good_afternoon",
            "name": "Good Afternoon",
            "enabled": False,
            "time": "13:00",
            "channel_id": "",
            "ping_type": "none",
            "ping_role_id": "",
            "mode": "ai",
            "manual_message": "Good afternoon everyone! Hope your day is going well — don't forget to grab lunch and take a quick break.",
            "ai_hint": "A warm, casual midday check-in asking how everyone's day is going.",
            "include_summary": False,
            "last_sent_date": "",
        },
        {
            "id": "good_night",
            "name": "Good Night",
            "enabled": False,
            "time": "23:00",
            "channel_id": "",
            "ping_type": "none",
            "ping_role_id": "",
            "mode": "ai",
            "manual_message": "Good night everyone! Rest well and see you all tomorrow.",
            "ai_hint": "A sweet, cozy good night message wrapping up the day naturally.",
            "include_summary": True,
            "last_sent_date": "",
        },
    ]


def normalize_time_hhmm(raw: str, fallback: str = "09:00") -> str:
    """Validates and normalizes a time string into 24-hour 'HH:MM' format."""
    if not raw or not isinstance(raw, str):
        return fallback
    cleaned = raw.strip().upper()
    if "AM" in cleaned or "PM" in cleaned:
        for fmt in ("%I:%M %p", "%I:%M%p", "%I %p"):
            try:
                dt = datetime.datetime.strptime(cleaned, fmt)
                return f"{dt.hour:02d}:{dt.minute:02d}"
            except ValueError:
                pass
    match = re.match(r"^(\d{1,2}):(\d{1,2})$", cleaned)
    if match:
        h = max(0, min(23, int(match.group(1))))
        m = max(0, min(59, int(match.group(2))))
        return f"{h:02d}:{m:02d}"
    return fallback


def parse_hhmm_to_minutes(time_str: str) -> Tuple[int, int]:
    norm = normalize_time_hhmm(time_str)
    h, m = norm.split(":")
    return int(h), int(m)


def normalize_slot(raw: Dict[str, Any]) -> Dict[str, Any]:
    """Sanitizes and fills defaults for a single daily greeting slot."""
    slot_id = str(raw.get("id") or "").strip()
    if not slot_id:
        slot_id = f"slot_{uuid.uuid4().hex[:8]}"

    ping_type = str(raw.get("ping_type") or "none").strip().lower()
    if ping_type not in ("none", "role", "here", "everyone"):
        ping_type = "none"

    mode = str(raw.get("mode") or "ai").strip().lower()
    if mode not in ("ai", "manual"):
        mode = "ai"

    return {
        "id": slot_id[:48],
        "name": (str(raw.get("name") or "Daily Greeting").strip())[:60],
        "enabled": bool(raw.get("enabled", False)),
        "time": normalize_time_hhmm(str(raw.get("time") or "09:00")),
        "channel_id": str(raw.get("channel_id") or "").strip(),
        "ping_type": ping_type,
        "ping_role_id": str(raw.get("ping_role_id") or "").strip(),
        "mode": mode,
        "manual_message": str(raw.get("manual_message") or "").strip()[:1500],
        "ai_hint": str(raw.get("ai_hint") or "").strip()[:300],
        "include_summary": bool(raw.get("include_summary", False)),
        "last_sent_date": str(raw.get("last_sent_date") or "").strip()[:16],
    }


def ensure_guild_config(gid: str) -> Dict[str, Any]:
    """Returns the guild's daily greetings config dict, seeding 3 default slots once if missing."""
    gid_str = str(gid)
    if not hasattr(db, "daily_greetings") or not isinstance(db.daily_greetings, dict):
        db.daily_greetings = {}

    entry = db.daily_greetings.get(gid_str)
    if not isinstance(entry, dict) or not isinstance(entry.get("slots"), list):
        entry = {"slots": get_default_slots()}
        db.daily_greetings[gid_str] = entry
    return entry


def sanitize_body_mentions(text: str) -> str:
    """Prevents AI or body text from injecting accidental mass mentions."""
    if not text:
        return ""
    text = re.sub(r"@(everyone|here)", lambda m: "@\u200b" + m.group(1), text, flags=re.IGNORECASE)
    return text


def strip_markdown_headers(text: str) -> str:
    """Keeps greeting messages looking like natural plain-text human messages."""
    if not text:
        return ""
    lines = []
    for line in text.splitlines():
        cleaned = re.sub(r"^\s*#{1,6}\s+", "", line)
        lines.append(cleaned)
    result = "\n".join(lines).strip()
    result = re.sub(r"\n{3,}", "\n\n", result)
    return result


def get_mood_state(joins: int, leaves: int) -> str:
    """Computes Friday's mood strictly from human joins vs leaves."""
    if joins > leaves:
        return "happy"
    if leaves > joins:
        return "sad"
    return "neutral"


def build_summary_line(stats: Dict[str, int]) -> str:
    """Builds a concise, human-feeling 1-line summary for fallback/manual messages."""
    joins = int(stats.get("joins", 0))
    leaves = int(stats.get("leaves", 0))
    bots_joined = int(stats.get("bots_joined", 0))
    mood = get_mood_state(joins, leaves)

    if mood == "happy":
        parts = [f"Today {joins} new member{'s' if joins != 1 else ''} joined"]
        if leaves > 0:
            parts.append(f"and {leaves} left")
        line = " ".join(parts) + " — makes me really happy to see our server growing! 😊"
    elif mood == "sad":
        parts = []
        if joins > 0:
            parts.append(f"Today {joins} joined and {leaves} left")
        else:
            parts.append(f"Today {leaves} member{'s' if leaves != 1 else ''} left us")
        line = " ".join(parts) + "... feels a little sad seeing people go, hope everyone here has a cozy night."
    else:
        if joins == 0 and leaves == 0:
            line = "It was a quiet day on the member front — no joins or leaves today, just good vibes."
        else:
            line = f"Today {joins} joined and {leaves} left, keeping our cozy family steady."

    if bots_joined == 1:
        line += " Oh, and one little bot like me joined today too!"
    elif bots_joined > 1:
        line += f" Oh, and {bots_joined} bots like me joined today too!"

    return line


def build_fallback_ai_message(slot_name: str, include_summary: bool, stats: Dict[str, int]) -> str:
    """Natural English plain-text fallback when all LLM endpoints are unreachable."""
    name_low = (slot_name or "").lower()
    if "morning" in name_low:
        base = random.choice([
            "Good morning everyone! Hope you slept well and have a bright, easy day ahead. ☀️",
            "Morning folks! Wishing you all a fresh start and a really good day today. ✨",
            "Good morning! Grab some water or coffee and let's make today a good one. 😊",
        ])
    elif "afternoon" in name_low:
        base = random.choice([
            "Good afternoon everyone! Hope your day is going smoothly so far. Don't forget to take a breather!",
            "Hey, good afternoon! Just dropping by to check in — hope you've had something good to eat today. 😊",
            "Good afternoon folks! Halfway through the day, keep up the good energy. ✨",
        ])
    elif "night" in name_low:
        base = random.choice([
            "Good night everyone! Hope you had a good day — get some real rest tonight. 🌙",
            "Sweet dreams everyone! Wishing you a peaceful night and a fresh morning tomorrow. ✨",
            "Good night folks! Time to unwind and catch some sleep. See you tomorrow!",
        ])
    else:
        base = f"Hey everyone! Hope you're all doing well right now. ✨"

    if include_summary:
        return f"{base}\n{build_summary_line(stats)}"
    return base


def _init_stats_db():
    os.makedirs(DATA_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_FILE, timeout=10)
    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS daily_member_stats (
                guild_id TEXT NOT NULL,
                date TEXT NOT NULL,
                joins INTEGER NOT NULL DEFAULT 0,
                leaves INTEGER NOT NULL DEFAULT 0,
                bots_joined INTEGER NOT NULL DEFAULT 0,
                bots_left INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY (guild_id, date)
            )
        """)
        conn.commit()
    finally:
        conn.close()


@contextmanager
def _stats_conn():
    os.makedirs(DATA_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_FILE, timeout=10)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        try:
            conn.rollback()
        except Exception:
            pass
        raise
    finally:
        try:
            conn.close()
        except Exception:
            pass


def record_member_event(guild_id: int, event_type: str, is_bot: bool, date_str: Optional[str] = None):
    """Increments daily join/leave counter in SQLite (humans and bots stored separately)."""
    if date_str is None:
        date_str = datetime.datetime.now(KOLKATA_TZ).strftime("%Y-%m-%d")
    gid_str = str(guild_id)

    if event_type == "join":
        col = "bots_joined" if is_bot else "joins"
    elif event_type == "leave":
        col = "bots_left" if is_bot else "leaves"
    else:
        return

    try:
        _init_stats_db()
        with _stats_conn() as conn:
            conn.execute(
                f"""
                INSERT INTO daily_member_stats (guild_id, date, {col})
                VALUES (?, ?, 1)
                ON CONFLICT(guild_id, date)
                DO UPDATE SET {col} = {col} + 1
                """,
                (gid_str, date_str),
            )
    except Exception as e:
        print(f"[DailyGreetings] Failed to record {col} for {gid_str}: {e}")


def get_daily_member_stats(guild_id: int, date_str: Optional[str] = None) -> Dict[str, int]:
    """Returns today's {joins, leaves, bots_joined, bots_left} counts for a guild."""
    if date_str is None:
        date_str = datetime.datetime.now(KOLKATA_TZ).strftime("%Y-%m-%d")
    gid_str = str(guild_id)
    try:
        _init_stats_db()
        with _stats_conn() as conn:
            row = conn.execute(
                """
                SELECT joins, leaves, bots_joined, bots_left
                FROM daily_member_stats
                WHERE guild_id = ? AND date = ?
                """,
                (gid_str, date_str),
            ).fetchone()
            if row:
                return {
                    "joins": int(row["joins"] or 0),
                    "leaves": int(row["leaves"] or 0),
                    "bots_joined": int(row["bots_joined"] or 0),
                    "bots_left": int(row["bots_left"] or 0),
                }
    except Exception as e:
        print(f"[DailyGreetings] Failed to read daily stats for {gid_str}: {e}")
    return {"joins": 0, "leaves": 0, "bots_joined": 0, "bots_left": 0}


class DailyGreetingsCog(commands.Cog, name="DailyGreetings"):
    """
    Standalone scheduled daily greetings module (Good Morning, Good Afternoon, Good Night + unlimited custom slots).
    - Plain-text English messages in Friday's warm human voice (AI-generated or manual).
    - Tracks daily human vs bot joins/leaves in data/activity.db (separate table).
    - Supports optional short join/leave summary with mood reaction inside the same message.
    - Configured strictly via the Web Dashboard (no extra slash commands).
    """

    def __init__(self, bot: commands.Bot):
        self.bot = bot
        _init_stats_db()

    async def cog_load(self):
        if not self.daily_greetings_loop.is_running():
            self.daily_greetings_loop.start()

    async def cog_unload(self):
        if self.daily_greetings_loop.is_running():
            self.daily_greetings_loop.cancel()

    # ───────────────────── Member Join / Leave Tracking ─────────────────────

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        if not member.guild:
            return
        record_member_event(member.guild.id, "join", is_bot=bool(member.bot))

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member):
        if not member.guild:
            return
        record_member_event(member.guild.id, "leave", is_bot=bool(member.bot))

    # ───────────────────── Message Generation ─────────────────────

    async def _generate_ai_text(
        self,
        guild: discord.Guild,
        slot: Dict[str, Any],
        stats: Dict[str, int],
    ) -> str:
        """Generates a short, plain-text, human-like English greeting using Friday's existing LLM engine."""
        ai_cog = self.bot.get_cog("AIChat")
        slot_name = slot.get("name") or "Daily Greeting"
        ai_hint = slot.get("ai_hint") or ""
        include_summary = bool(slot.get("include_summary", False))

        if not ai_cog or not hasattr(ai_cog, "_call_openrouter"):
            return build_fallback_ai_message(slot_name, include_summary, stats)

        now_ist = datetime.datetime.now(KOLKATA_TZ)
        date_str = now_ist.strftime("%A, %B %d, %Y")
        time_str = now_ist.strftime("%I:%M %p IST").lstrip("0")
        style_seed = random.choice(AI_STYLE_SEEDS)

        summary_rules = ""
        if include_summary:
            joins = stats.get("joins", 0)
            leaves = stats.get("leaves", 0)
            bots_joined = stats.get("bots_joined", 0)
            mood = get_mood_state(joins, leaves)

            if mood == "happy":
                mood_guide = (
                    "More humans joined than left today — sound genuinely happy, warm, and upbeat about the server growing!"
                )
            elif mood == "sad":
                mood_guide = (
                    "More humans left than joined today — sound a little bit sad, soft, and caring, like a human who misses seeing members leave while appreciating everyone who stayed."
                )
            else:
                mood_guide = (
                    "Human joins and leaves are tied (or zero) — keep a cozy, calm, content vibe."
                )

            bot_note = ""
            if bots_joined == 1:
                bot_note = "Also mention briefly in a cute, playful way that one fellow bot like you (Friday) was added today."
            elif bots_joined > 1:
                bot_note = f"Also mention briefly in a cute, playful way that {bots_joined} fellow bots like you (Friday) were added today."

            summary_rules = (
                f"\n- SHORT DAILY MEMBER SUMMARY (include naturally inside this SAME short message):\n"
                f"  • Human members joined today: {joins}\n"
                f"  • Human members left today: {leaves}\n"
                f"  • Bots joined today: {bots_joined}\n"
                f"  • Mood reaction: {mood_guide}\n"
                f"  • {bot_note if bot_note else 'Do NOT mention bots since 0 bots joined today.'}\n"
                f"  • Keep the summary SUPER brief (1–2 short lines). Do NOT add message counts, voice hours, leaderboards, or stats dumps!"
            )

        system_prompt = (
            "You are Friday, a warm, genuine, witty lady companion in a Discord server.\n"
            f"Today is {date_str}, and it is currently {time_str}.\n"
            "Write a short, natural, human-sounding message in ENGLISH only, sent as plain text.\n"
            "STRICT RULES:\n"
            "- Output ONLY the final message text. No quotes, no intro, no outro, no thinking.\n"
            "- Plain text style like a real person texting the server chat. NO markdown headers (#), NO bullet lists, NO bold walls of text.\n"
            "- Keep it short: 2 to 3 short lines (at most 4 short lines if including the member summary).\n"
            "- Do NOT include @everyone, @here, or any @role mention — pings are handled separately.\n"
            "- Use at most 1 or 2 natural standard emojis (never spam emojis).\n"
            f"- Current vibe for variety: {style_seed}."
            f"{summary_rules}"
        )

        hint_line = f" Extra vibe/note from server owner: {ai_hint}" if ai_hint else ""
        user_prompt = f"Write today's '{slot_name}' message for the server '{guild.name}'.{hint_line}"

        try:
            raw = await ai_cog._call_openrouter(
                [{"role": "user", "content": user_prompt}],
                system_prompt=system_prompt,
                max_tokens=220,
                is_research_mode=False,
            )
            if raw and "tangled in the clouds" not in raw and "not configured in `.env`" not in raw:
                cleaned = strip_markdown_headers(raw)
                cleaned = sanitize_body_mentions(cleaned)
                if cleaned.strip():
                    return cleaned.strip()
        except Exception as e:
            print(f"[DailyGreetings] AI generation failed for '{slot_name}': {e}")

        return build_fallback_ai_message(slot_name, include_summary, stats)

    def _build_manual_text(
        self,
        guild: discord.Guild,
        slot: Dict[str, Any],
        stats: Dict[str, int],
    ) -> str:
        """Builds plain-text message from manual template with optional placeholders."""
        tpl = (slot.get("manual_message") or "").strip()
        if not tpl:
            tpl = build_fallback_ai_message(slot.get("name", "Daily Greeting"), False, stats)

        has_join_leave_ph = ("{joined}" in tpl or "{left}" in tpl)
        text = (
            tpl.replace("{joined}", str(stats.get("joins", 0)))
               .replace("{left}", str(stats.get("leaves", 0)))
               .replace("{bots_joined}", str(stats.get("bots_joined", 0)))
               .replace("{bots_left}", str(stats.get("bots_left", 0)))
               .replace("{member_count}", f"{guild.member_count or 0:,}")
               .replace("{server}", guild.name)
        )
        if slot.get("include_summary") and not has_join_leave_ph:
            text = f"{text}\n{build_summary_line(stats)}"

        return sanitize_body_mentions(text.strip())

    def _build_ping_and_mentions(
        self,
        guild: discord.Guild,
        slot: Dict[str, Any],
    ) -> Tuple[str, discord.AllowedMentions]:
        """Returns (ping_prefix, strict_allowed_mentions) scoped strictly to the configured ping target."""
        ping_type = str(slot.get("ping_type") or "none").lower()
        ping_role_id = str(slot.get("ping_role_id") or "").strip()

        if ping_type == "everyone":
            return "@everyone", discord.AllowedMentions(everyone=True, roles=False, users=True)
        if ping_type == "here":
            return "@here", discord.AllowedMentions(everyone=True, roles=False, users=True)
        if ping_type == "role" and ping_role_id.isdigit():
            role = guild.get_role(int(ping_role_id))
            if role:
                return role.mention, discord.AllowedMentions(everyone=False, roles=[role], users=True)

        return "", discord.AllowedMentions(everyone=False, roles=False, users=True)

    async def dispatch_slot(
        self,
        guild_id: int,
        slot: Dict[str, Any],
        override_channel_id: Optional[str] = None,
    ) -> Tuple[bool, str, Optional[str]]:
        """
        Generates and dispatches a single greeting slot as a plain-text English message.
        Returns (success, detail_or_error, jump_url).
        """
        guild = self.bot.get_guild(int(guild_id))
        if not guild:
            return False, "Server not found in bot cache.", None

        target_cid = str(override_channel_id or slot.get("channel_id") or "").strip()
        if not target_cid.isdigit():
            return False, "No valid channel selected for this slot.", None

        channel = guild.get_channel(int(target_cid))
        if not channel or not hasattr(channel, "send"):
            return False, "Target channel not found or not sendable.", None

        stats = get_daily_member_stats(guild.id)
        mode = str(slot.get("mode") or "ai").lower()
        if mode == "manual":
            body = self._build_manual_text(guild, slot, stats)
        else:
            body = await self._generate_ai_text(guild, slot, stats)

        body = replace_plain_emojis(body, self.bot, guild=guild)
        ping_prefix, allowed_mentions = self._build_ping_and_mentions(guild, slot)

        full_message = f"{ping_prefix}\n{body}" if ping_prefix else body
        if len(full_message) > 2000:
            full_message = full_message[:1997] + "..."

        try:
            sent = await channel.send(content=full_message, allowed_mentions=allowed_mentions)
            return True, f"Sent to #{channel.name}", sent.jump_url
        except discord.Forbidden:
            return False, f"Friday lacks permission to send messages in #{channel.name}.", None
        except Exception as e:
            return False, str(e), None

    # ───────────────────── IST Daily Scheduler Loop ─────────────────────

    @tasks.loop(seconds=20)
    async def daily_greetings_loop(self):
        await self.bot.wait_until_ready()
        now_ist = datetime.datetime.now(KOLKATA_TZ)
        today_str = now_ist.strftime("%Y-%m-%d")
        now_minutes = now_ist.hour * 60 + now_ist.minute

        dirty = False
        dg_map = getattr(db, "daily_greetings", {})
        if not isinstance(dg_map, dict):
            return

        for gid_str, cfg in list(dg_map.items()):
            if not str(gid_str).isdigit() or not isinstance(cfg, dict):
                continue
            slots = cfg.get("slots")
            if not isinstance(slots, list) or not slots:
                continue

            guild = self.bot.get_guild(int(gid_str))
            if not guild:
                continue

            for slot in slots:
                if not isinstance(slot, dict):
                    continue
                if not slot.get("enabled", False):
                    continue
                if not str(slot.get("channel_id") or "").isdigit():
                    continue
                if slot.get("last_sent_date") == today_str:
                    continue

                target_h, target_m = parse_hhmm_to_minutes(slot.get("time", "09:00"))
                target_minutes = target_h * 60 + target_m
                diff = now_minutes - target_minutes

                # Fire only inside the 15-minute grace window after scheduled time
                if 0 <= diff <= GRACE_WINDOW_MINUTES:
                    slot["last_sent_date"] = today_str
                    dirty = True
                    db.save_data()
                    dirty = False

                    ok, info, _url = await self.dispatch_slot(guild.id, slot)
                    if ok:
                        print(f"[DailyGreetings] Dispatched '{slot.get('name')}' to '{guild.name}': {info}")
                    else:
                        print(f"[DailyGreetings] Failed '{slot.get('name')}' in '{guild.name}': {info}")

        if dirty:
            db.save_data()

    @daily_greetings_loop.error
    async def _daily_greetings_error(self, error: Exception):
        print(f"[DailyGreetings Loop Error] {error}")

    @daily_greetings_loop.before_loop
    async def before_daily_greetings_loop(self):
        await self.bot.wait_until_ready()


async def setup(bot: commands.Bot):
    await bot.add_cog(DailyGreetingsCog(bot))
