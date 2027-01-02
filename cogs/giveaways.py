import discord
from discord.ext import commands, tasks
from discord import app_commands
import asyncio
import os
import time
import random
import re
import uuid
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
from database import db
from emoji_utils import replace_plain_emojis, clean_embed_title, normalize_discord_markdown

DEFAULT_CLAIM_TITLE = "🎉 Congratulations on Winning!"
DEFAULT_CLAIM_PING = "{winner} {host}"
DEFAULT_CLAIM_MESSAGE = (
    "Congratulations {winner}! You won **{prize}** in **{server}**!\n\n"
    "{host} will help you claim your prize right here. Please share any details requested and stay patient!"
)
DEFAULT_CLAIM_COLOR = "#f59e0b"


def sanitize_claim_channel_name(member_name: str, existing_names: Optional[set] = None) -> str:
    """Builds a safe Discord text channel name: giveaway-{member-name} (collision-safe)."""
    cleaned = re.sub(r"[^a-z0-9]+", "-", str(member_name or "").lower()).strip("-")
    if not cleaned:
        cleaned = "winner"
    base = f"giveaway-{cleaned}"[:90].rstrip("-")
    if not existing_names:
        return base
    lower_existing = {str(n).lower() for n in existing_names}
    if base.lower() not in lower_existing:
        return base
    for idx in range(2, 100):
        suffix = f"-{idx}"
        cand = f"{base[:95 - len(suffix)]}{suffix}"
        if cand.lower() not in lower_existing:
            return cand
    return f"{base[:85]}-{uuid.uuid4().hex[:6]}"


def hex_str_to_color(val: str, default: int = 0xF59E0B) -> discord.Color:
    try:
        s = str(val or "").strip().lstrip("#")
        if len(s) == 6:
            return discord.Color(int(s, 16))
    except Exception:
        pass
    return discord.Color(default)


def render_claim_ticket_text(
    template: str,
    winner_mention: str,
    winner_name: str,
    host_mention: str,
    prize: str,
    guild_name: str,
    giveaway_id: str,
    jump_url: str,
    entries_count: int,
) -> str:
    """Substitutes dynamic placeholders inside claim ticket title, ping, and body templates."""
    if not template:
        return ""
    return (
        str(template)
        .replace("{winner}", winner_mention)
        .replace("{winners}", winner_mention)
        .replace("{winner_name}", winner_name)
        .replace("{host}", host_mention)
        .replace("{prize}", prize)
        .replace("{server}", guild_name)
        .replace("{giveaway_id}", giveaway_id)
        .replace("{id}", giveaway_id)
        .replace("{link}", jump_url)
        .replace("{entries}", str(entries_count))
    )


def sync_claim_channels_across_aliases(message_id, claim_channels: list, primary_gw: Optional[dict] = None):
    """Keeps claim_channels consistent across any duplicate alias keys sharing the same message_id."""
    if primary_gw is not None:
        primary_gw["claim_channels"] = claim_channels
    if message_id:
        for _k, v in list(getattr(db, "giveaways", {}).items()):
            if isinstance(v, dict) and str(v.get("message_id")) == str(message_id):
                v["claim_channels"] = claim_channels


def _find_giveaway_for_claim_channel(guild_id: int, channel_id: int):
    """Finds (key, gw_dict) owning a giveaway claim ticket channel."""
    all_gw = getattr(db, "giveaways", {}) or {}
    cid_str = str(channel_id)
    gid_str = str(guild_id)
    for k, gw in all_gw.items():
        if not isinstance(gw, dict) or k.startswith("req_"):
            continue
        if str(gw.get("guild_id") or "") not in ("", gid_str):
            continue
        for entry in (gw.get("claim_channels") or []):
            eid = entry.get("channel_id") if isinstance(entry, dict) else entry
            if str(eid) == cid_str:
                return k, gw
    return None, None


class GiveawayClaimCloseConfirmView(discord.ui.View):
    """Ephemeral confirmation before permanently deleting a giveaway winner claim channel."""
    def __init__(self, channel_id: int, gw_key: Optional[str] = None):
        super().__init__(timeout=45)
        self.channel_id = channel_id
        self.gw_key = gw_key

    @discord.ui.button(label="Confirm Close & Delete", style=discord.ButtonStyle.danger, emoji="🗑️")
    async def confirm_close(self, interaction: discord.Interaction, button: discord.ui.Button):
        channel = interaction.guild.get_channel(self.channel_id) if interaction.guild else None
        if not channel:
            await interaction.response.edit_message(content="This ticket channel has already been closed.", view=None)
            return

        await interaction.response.edit_message(content="Closing and deleting this prize claim channel in 3 seconds...", view=None)
        try:
            key, gw = _find_giveaway_for_claim_channel(interaction.guild.id, self.channel_id)
            if gw:
                remaining = [
                    e for e in (gw.get("claim_channels") or [])
                    if str(e.get("channel_id") if isinstance(e, dict) else e) != str(self.channel_id)
                ]
                sync_claim_channels_across_aliases(gw.get("message_id"), remaining, gw)
                db.save_data()

                cfg = get_giveaway_config(interaction.guild.id)
                log_ch = await resolve_giveaway_log_channel(interaction.client, interaction.guild, cfg)
                if log_ch:
                    gw_id = str(gw.get("giveaway_id") or f"GW-{str(gw.get('message_id', ''))[-4:]}")
                    log_embed = discord.Embed(
                        title="🔒 Giveaway Claim Ticket Closed",
                        description=(
                            f"**Channel:** `#{channel.name}`\n"
                            f"**Giveaway ID:** `{gw_id}`\n"
                            f"**Prize:** {gw.get('prize', 'Unknown')}\n"
                            f"**Closed By:** {interaction.user.mention}"
                        ),
                        color=discord.Color.greyple(),
                        timestamp=datetime.now(timezone.utc),
                    )
                    await log_ch.send(embed=log_embed)
        except Exception as e:
            print(f"[Giveaways] Error logging claim ticket close: {e}")

        await asyncio.sleep(3)
        try:
            await channel.delete(reason=f"Giveaway claim ticket closed by {interaction.user}")
        except Exception:
            pass

    @discord.ui.button(label="Cancel", style=discord.ButtonStyle.secondary)
    async def cancel_close(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.edit_message(content="Ticket close cancelled.", view=None)


class GiveawayClaimCloseView(discord.ui.View):
    """Persistent Close Ticket button posted inside every private giveaway winner claim channel."""
    def __init__(self, jump_url: Optional[str] = None):
        super().__init__(timeout=None)
        if jump_url:
            self.add_item(discord.ui.Button(
                label="View Giveaway",
                url=jump_url,
                emoji="🔗",
                style=discord.ButtonStyle.link,
            ))

    @discord.ui.button(
        label="Close Ticket",
        style=discord.ButtonStyle.danger,
        emoji="🔒",
        custom_id="gw_claim_close_ticket",
    )
    async def close_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        guild = interaction.guild
        channel = interaction.channel
        if not guild or not channel:
            await interaction.response.send_message("This button only works inside a server channel.", ephemeral=True)
            return

        cfg = get_giveaway_config(guild.id)
        staff_role_id = str(cfg.get("claim_staff_role_id") or "").strip()
        key, gw = _find_giveaway_for_claim_channel(guild.id, channel.id)

        host_id = None
        if gw:
            sponsor = gw.get("sponsor_id") or gw.get("host_id")
            if sponsor and str(sponsor).isdigit():
                host_id = int(sponsor)
        if host_id is None and getattr(channel, "topic", None):
            m = re.search(r"Host ID:\s*(\d+)", channel.topic)
            if m:
                host_id = int(m.group(1))

        perms = interaction.user.guild_permissions
        is_staff = (
            interaction.user.id == guild.owner_id
            or perms.administrator
            or perms.manage_guild
            or (host_id is not None and interaction.user.id == host_id)
            or (staff_role_id.isdigit() and any(r.id == int(staff_role_id) for r in interaction.user.roles))
        )
        if not is_staff:
            await interaction.response.send_message(
                "Only the giveaway host, staff, or server administrators can close this claim ticket.",
                ephemeral=True,
            )
            return

        await interaction.response.send_message(
            "Are you sure you want to close and delete this winner claim channel?",
            view=GiveawayClaimCloseConfirmView(channel.id, key),
            ephemeral=True,
        )

# ─────────────────────────────────────────────────────────────
# Helper Utilities
# ─────────────────────────────────────────────────────────────

def parse_duration(duration_str: str) -> Optional[int]:
    """
    Parse a human duration string (e.g. '30s', '10m', '1h', '2d', '1w', '1h 30m') into total seconds.
    Returns total seconds as an integer, or None if invalid.
    """
    if not duration_str:
        return None
    raw = duration_str.strip().lower()
    
    # Check compound patterns like "1h 30m", "2d 4h"
    compound_pattern = r'(\d+)\s*(s|sec|secs|second|seconds|m|min|mins|minute|minutes|h|hr|hrs|hour|hours|d|day|days|w|wk|wks|week|weeks)'
    matches = re.findall(compound_pattern, raw)
    if not matches:
        return None

    multipliers = {
        's': 1, 'sec': 1, 'secs': 1, 'second': 1, 'seconds': 1,
        'm': 60, 'min': 60, 'mins': 60, 'minute': 60, 'minutes': 60,
        'h': 3600, 'hr': 3600, 'hrs': 3600, 'hour': 3600, 'hours': 3600,
        'd': 86400, 'day': 86400, 'days': 86400,
        'w': 604800, 'wk': 604800, 'wks': 604800, 'week': 604800, 'weeks': 604800
    }

    total_seconds = 0
    for value_str, unit in matches:
        try:
            total_seconds += int(value_str) * multipliers.get(unit, 1)
        except ValueError:
            return None

    return total_seconds if total_seconds > 0 else None


def format_duration(seconds: int) -> str:
    """Formats seconds into a readable string (e.g. '1 day, 2 hours')."""
    if seconds <= 0:
        return "0s"
    days, rem = divmod(seconds, 86400)
    hours, rem = divmod(rem, 3600)
    minutes, secs = divmod(rem, 60)
    parts = []
    if days > 0:
        parts.append(f"{days}d")
    if hours > 0:
        parts.append(f"{hours}h")
    if minutes > 0:
        parts.append(f"{minutes}m")
    if secs > 0 and not parts:
        parts.append(f"{secs}s")
    return " ".join(parts) if parts else "0s"


def generate_giveaway_id() -> str:
    """Generate a clean, memorable 4-digit giveaway ID like GW-4829."""
    import random
    all_gw = getattr(db, "giveaways", {})
    existing_ids = set()
    for gw in all_gw.values():
        if isinstance(gw, dict) and gw.get("giveaway_id"):
            existing_ids.add(str(gw.get("giveaway_id")).upper())
    for _ in range(200):
        cand = f"GW-{random.randint(1000, 9999)}"
        if cand not in existing_ids:
            return cand
    import uuid
    return f"GW-{uuid.uuid4().hex[:4].upper()}"


def resolve_giveaway(guild_id: int, query: str) -> tuple[Optional[str], Optional[dict]]:
    """
    Robustly resolves a giveaway by:
    - Custom Giveaway ID (e.g. GW-4829, 4829)
    - Discord Message ID (e.g. 1234567890123456789)
    - Canonical Key (e.g. 112233_1234567890)
    - Prize name substring match
    Returns (canonical_key, giveaway_dict) or (None, None).
    """
    if not query:
        return None, None
    clean = str(query).strip()
    clean_upper = clean.upper()
    all_gw = getattr(db, "giveaways", {})
    gid_str = str(guild_id)

    # 1. Exact key match (strictly scoped to caller's guild, never req_ records)
    if not clean.startswith("req_") and clean in all_gw and isinstance(all_gw[clean], dict):
        g_obj = all_gw[clean]
        g_id = str(g_obj.get("guild_id") or "")
        if not g_id and "_" in clean:
            g_id = clean.split("_")[0]
        if g_id == gid_str:
            return clean, g_obj

    # 2. Canonical key: {gid}_{query}
    key_cand = f"{gid_str}_{clean}"
    if key_cand in all_gw and isinstance(all_gw[key_cand], dict) and not key_cand.startswith("req_"):
        return key_cand, all_gw[key_cand]

    # 3. Match by giveaway_id (e.g. GW-4829 or 4829) or message_id
    for k, gw in all_gw.items():
        if not isinstance(gw, dict) or k.startswith("req_"):
            continue
        g_id = str(gw.get("guild_id") or "")
        if not g_id and "_" in k:
            g_id = k.split("_")[0]
        if g_id and g_id != gid_str:
            continue

        gw_id = str(gw.get("giveaway_id") or f"GW-{str(gw.get('message_id', ''))[-4:]}").upper()
        raw_msg_id = str(gw.get("message_id") or "")

        if clean_upper == gw_id or clean_upper == gw_id.replace("GW-", "") or clean == raw_msg_id:
            return k, gw

    # 4. Fallback: match by prize name substring
    for k, gw in all_gw.items():
        if not isinstance(gw, dict) or k.startswith("req_"):
            continue
        g_id = str(gw.get("guild_id") or "")
        if not g_id and "_" in k:
            g_id = k.split("_")[0]
        if g_id and g_id != gid_str:
            continue
        prize = str(gw.get("prize") or "").upper()
        if clean_upper in prize or prize in clean_upper:
            return k, gw

    return None, None


async def active_giveaway_autocomplete(interaction: discord.Interaction, current: str) -> List[app_commands.Choice[str]]:
    """Autocomplete helper offering all active giveaways in the server as choices."""
    gid_str = str(interaction.guild_id)
    all_gw = getattr(db, "giveaways", {})
    choices = []
    current_lower = current.strip().lower()

    for k, gw in all_gw.items():
        if not isinstance(gw, dict) or k.startswith("req_"):
            continue
        g_id = str(gw.get("guild_id") or "")
        if not g_id and "_" in k:
            g_id = k.split("_")[0]
        if g_id and g_id != gid_str:
            continue
        if gw.get("status") != "active":
            continue

        clean_id = str(gw.get("message_id") or k.split("_")[-1])
        gw_id = str(gw.get("giveaway_id") or f"GW-{clean_id[-4:]}")
        prize = str(gw.get("prize") or "Giveaway")
        now = time.time()
        time_left = max(0, int(gw.get("end_time", now) - now))
        time_str = format_duration(time_left) if time_left > 0 else "ending soon"

        label = f"[{gw_id}] {prize} ({time_str} left)"
        if len(label) > 100:
            label = label[:97] + "..."

        if not current_lower or current_lower in label.lower() or current_lower in gw_id.lower() or current_lower in prize.lower():
            choices.append(app_commands.Choice(name=label, value=gw_id))
            if len(choices) >= 25:
                break

    return choices


async def ended_giveaway_autocomplete(interaction: discord.Interaction, current: str) -> List[app_commands.Choice[str]]:
    """Autocomplete helper offering all ended giveaways in the server as choices."""
    gid_str = str(interaction.guild_id)
    all_gw = getattr(db, "giveaways", {})
    choices = []
    current_lower = current.strip().lower()

    sorted_items = sorted(
        all_gw.items(),
        key=lambda x: x[1].get("ended_at", x[1].get("end_time", 0)) if isinstance(x[1], dict) else 0,
        reverse=True
    )

    for k, gw in sorted_items:
        if not isinstance(gw, dict) or k.startswith("req_"):
            continue
        g_id = str(gw.get("guild_id") or "")
        if not g_id and "_" in k:
            g_id = k.split("_")[0]
        if g_id and g_id != gid_str:
            continue
        if gw.get("status") not in ("ended", "concluded"):
            continue

        clean_id = str(gw.get("message_id") or k.split("_")[-1])
        gw_id = str(gw.get("giveaway_id") or f"GW-{clean_id[-4:]}")
        prize = str(gw.get("prize") or "Giveaway")
        winners_count = len(gw.get("winners") or [])

        label = f"[{gw_id}] {prize} ({winners_count} winners)"
        if len(label) > 100:
            label = label[:97] + "..."

        if not current_lower or current_lower in label.lower() or current_lower in gw_id.lower() or current_lower in prize.lower():
            choices.append(app_commands.Choice(name=label, value=gw_id))
            if len(choices) >= 25:
                break

    return choices


def get_giveaway_config(guild_id: int) -> dict:
    """Fetches giveaway configuration for a guild with multi-type, db.data, and disk-reload fallbacks."""
    gid_str = str(guild_id)
    if not isinstance(getattr(db, "giveaways_config", None), dict):
        db.giveaways_config = {}
    cfg = db.giveaways_config.get(gid_str)
    if not isinstance(cfg, dict):
        cfg = db.giveaways_config.get(int(guild_id))
    if not isinstance(cfg, dict) and hasattr(db, "data") and isinstance(db.data, dict):
        gw_cfg_data = db.data.get("giveaways_config", {})
        if isinstance(gw_cfg_data, dict):
            cfg = gw_cfg_data.get(gid_str) or gw_cfg_data.get(int(guild_id))
    if not isinstance(cfg, dict):
        try:
            db.reload()
            if isinstance(getattr(db, "giveaways_config", None), dict):
                cfg = db.giveaways_config.get(gid_str) or db.giveaways_config.get(int(guild_id))
        except Exception:
            pass
    if not isinstance(cfg, dict):
        cfg = {}
    db.giveaways_config[gid_str] = cfg
    return cfg


def is_giveaway_configured(guild_id: int, guild: Optional[discord.Guild] = None) -> bool:
    """Checks whether giveaway channels are set up.
    Broad channel detection supports broadcast channel config and auto-discovery."""
    cfg = get_giveaway_config(guild_id)
    if cfg.get("giveaway_channel"):
        return True
    if guild and hasattr(guild, "channels"):
        for ch in guild.channels:
            if isinstance(ch, (discord.TextChannel, discord.NewsChannel)):
                if ch.name.lower() in ("giveaways", "giveaway", "gw", "announcements", "gw-announcements", "giveaway-announcements"):
                    return True
    return False


async def resolve_channel(guild: Optional[discord.Guild], bot: Optional[discord.Client], ch_id_or_str: Any, name_keywords: tuple = ()) -> Optional[discord.abc.GuildChannel]:
    """Robustly resolves a Discord channel across IDs, strings, cache, bot fetch, and keyword fallback.
    Supports TextChannel, NewsChannel (announcements), StageChannel, and Threads."""
    if not guild and not bot:
        return None
    ch = None
    if ch_id_or_str is not None:
        try:
            cid = int(str(ch_id_or_str).strip())
            if guild:
                ch = guild.get_channel(cid) or (getattr(guild, "get_thread", lambda x: None)(cid))
            if not ch and bot:
                ch = bot.get_channel(cid)
            if not ch and bot:
                try:
                    ch = await bot.fetch_channel(cid)
                except Exception:
                    ch = None
        except (ValueError, TypeError):
            ch = None

    if ch:
        return ch

    # Keyword fallback across guild channels (text, news/announcement, threads)
    if guild and name_keywords:
        all_channels = []
        if hasattr(guild, "channels"):
            all_channels.extend(guild.channels)
        if hasattr(guild, "threads"):
            all_channels.extend(guild.threads)

        for kw in name_keywords:
            kw_clean = str(kw).strip().lower()
            for c in all_channels:
                if isinstance(c, (discord.TextChannel, discord.NewsChannel, discord.Thread)):
                    c_name = c.name.lower()
                    if c_name == kw_clean or kw_clean in c_name:
                        return c
    return None


async def resolve_giveaway_log_channel(bot, guild, cfg: dict = None) -> Optional[discord.TextChannel]:
    """Resolves the Discord log channel for giveaways with safe integer conversion, cache lookup, fetch, and auto-discovery."""
    if not guild:
        return None
    if cfg is None:
        cfg = get_giveaway_config(guild.id)
    log_ch_id = cfg.get("log_channel") if isinstance(cfg, dict) else None
    return await resolve_channel(
        guild, bot, log_ch_id,
        ("giveaway-logs", "giveaways-log", "gw-logs", "giveaway-log", "gw_logs", "giveaways_log")
    )


from urllib.parse import urlparse

def resolve_giveaway_banner_file(image_url: Optional[str]) -> tuple[Optional[str], Optional[discord.File]]:
    """Resolves whether image_url is a remote URL or a locally uploaded file in dashboard/static/uploads/giveaway_banners."""
    if not image_url:
        return None, None
    url = str(image_url).strip()
    if not url or url.lower() in ("none", "null", "undefined"):
        return None, None

    # Unwrap attachment:// and giveaway_banner_ prefixes if previously wrapped
    clean_target = url
    if clean_target.startswith("attachment://"):
        clean_target = clean_target[len("attachment://"):]
    if clean_target.startswith("giveaway_banner_"):
        clean_target = clean_target[len("giveaway_banner_"):]

    clean_url = clean_target.split("?")[0].split("#")[0].replace("\\", "/")
    banner_name = os.path.basename(clean_url)
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    candidate_names = [banner_name]
    if banner_name.startswith("giveaway_banner_"):
        candidate_names.append(banner_name[len("giveaway_banner_"):])
    else:
        candidate_names.append(f"giveaway_banner_{banner_name}")

    allowed_roots = [
        os.path.realpath(os.path.join(base_dir, "dashboard", "static", "uploads", "giveaway_banners")),
        os.path.realpath(os.path.join(os.getcwd(), "dashboard", "static", "uploads", "giveaway_banners")),
        os.path.realpath(os.path.join(base_dir, "dashboard", "static", "uploads")),
        os.path.realpath(os.path.join(os.getcwd(), "dashboard", "static", "uploads")),
    ]
    candidate_paths = []
    for b_name in candidate_names:
        safe_b = os.path.basename(b_name)
        if not safe_b:
            continue
        candidate_paths.extend([
            os.path.join(base_dir, "dashboard", "static", "uploads", "giveaway_banners", safe_b),
            os.path.join(os.getcwd(), "dashboard", "static", "uploads", "giveaway_banners", safe_b),
            os.path.join(base_dir, "dashboard", "static", "uploads", safe_b),
            os.path.join(os.getcwd(), "dashboard", "static", "uploads", safe_b),
        ])

    for p in candidate_paths:
        if p and os.path.isfile(p):
            rp = os.path.realpath(p)
            if not any(rp.startswith(root + os.sep) for root in allowed_roots):
                continue
            actual_basename = os.path.basename(rp)
            safe_filename = actual_basename if actual_basename.startswith("giveaway_banner_") else f"giveaway_banner_{actual_basename}"
            return f"attachment://{safe_filename}", discord.File(rp, filename=safe_filename)

    valid_url = validate_image_url(url)
    if valid_url and not valid_url.startswith("attachment://"):
        return valid_url, None

    return None, None

def validate_image_url(url: Optional[str]) -> Optional[str]:
    if not url:
        return None
    url = str(url).strip()
    if not url:
        return None
    if url.startswith("attachment://"):
        return url
    if url.startswith("//"):
        url = "https:" + url
    elif not url.startswith(("http://", "https://")):
        if "." in url and not url.startswith(("/", "\\")):
            url = "https://" + url
        else:
            return None
    try:
        parsed = urlparse(url)
        if parsed.scheme in ("http", "https") and parsed.netloc and "." in parsed.netloc:
            return url
    except Exception:
        pass
    return None

def parse_hex_color(hex_str: Optional[str], default: int = 0x5865F2) -> discord.Color:
    if not hex_str:
        return discord.Color(default)
    clean = str(hex_str).strip().lstrip("#")
    try:
        if len(clean) == 6:
            return discord.Color(int(clean, 16))
        elif len(clean) == 3:
            expanded = "".join(c * 2 for c in clean)
            return discord.Color(int(expanded, 16))
    except Exception:
        pass
    return discord.Color(default)

def resolve_safe_emoji(bot, emoji_str: Optional[str], fallback: str = "🎁") -> str:
    if not emoji_str:
        return fallback
    emoji_str = str(emoji_str).strip()
    if not emoji_str:
        return fallback
    if emoji_str.startswith("<") and emoji_str.endswith(">"):
        match = re.search(r":(\d+)>$", emoji_str)
        if match:
            eid = int(match.group(1))
            if bot and bot.get_emoji(eid):
                return emoji_str
            return fallback
    return emoji_str

def parse_discord_button_emoji(emoji_str: Optional[str]):
    if not emoji_str:
        return "🎁"
    emoji_str = str(emoji_str).strip()
    try:
        if emoji_str.startswith("<") and emoji_str.endswith(">"):
            return discord.PartialEmoji.from_str(emoji_str)
        return emoji_str
    except Exception:
        return "🎁"

# ─────────────────────────────────────────────────────────────
# Persistent Giveaway Views
# ─────────────────────────────────────────────────────────────

class GiveawayEnterView(discord.ui.View):
    """
    Persistent button view for giveaway messages.
    Allows members to enter or leave the giveaway, or view participants list with real-time updates.
    """
    def __init__(self, giveaway_key: str, entry_count: int = 0, disabled: bool = False, emoji: str = "🎁", emoji_participants: str = "👥"):
        super().__init__(timeout=None)
        self.giveaway_key = giveaway_key
        self.emoji = emoji or "🎁"
        self.emoji_participants = emoji_participants or "👥"
        parsed_emoji = parse_discord_button_emoji(self.emoji) if not disabled else "🔒"
        button_label = f"Enter Giveaway ({entry_count})" if not disabled else f"Giveaway Ended ({entry_count})"
        self.enter_btn = discord.ui.Button(
            style=discord.ButtonStyle.secondary,
            label=button_label,
            emoji=parsed_emoji,
            custom_id=f"gw_enter:{giveaway_key}",
            disabled=disabled,
            row=0
        )
        self.enter_btn.callback = self.enter_callback
        self.add_item(self.enter_btn)

        # Participants Button (same secondary curved gray style, ephemeral visibility)
        parsed_part_emoji = parse_discord_button_emoji(self.emoji_participants)
        self.participants_btn = discord.ui.Button(
            style=discord.ButtonStyle.secondary,
            label="Participants",
            emoji=parsed_part_emoji,
            custom_id=f"gw_parts:{giveaway_key}",
            disabled=False,
            row=0
        )
        self.participants_btn.callback = self.participants_callback
        self.add_item(self.participants_btn)

    def _resolve_gw(self, interaction: discord.Interaction):
        """Resolves the giveaway record safely across interaction message ID, giveaway_key, and stored aliases."""
        msg_id = interaction.message.id if interaction.message else None
        guild_id = interaction.guild_id

        # 1. Primary Infallible Strategy: Direct match by message ID and guild ID
        if guild_id and msg_id:
            real_key = f"{guild_id}_{msg_id}"
            if real_key in getattr(db, "giveaways", {}):
                return real_key, db.giveaways[real_key]

        # 2. Secondary Strategy: Direct match by self.giveaway_key
        if self.giveaway_key and self.giveaway_key in getattr(db, "giveaways", {}):
            return self.giveaway_key, db.giveaways[self.giveaway_key]

        # 3. Tertiary Fallback Strategy: Search all records by message_id or key suffix
        for k, v in list(getattr(db, "giveaways", {}).items()):
            if isinstance(v, dict):
                v_mid = v.get("message_id")
                if msg_id and (v_mid == msg_id or str(v_mid) == str(msg_id)):
                    return k, v
                if self.giveaway_key:
                    clean_part = self.giveaway_key.split("_")[-1]
                    if clean_part and (str(v_mid) == clean_part or str(k).endswith(clean_part)):
                        return k, v

        return None, None

    async def participants_callback(self, interaction: discord.Interaction):
        real_key, gw = self._resolve_gw(interaction)
        if not gw:
            await interaction.response.send_message("⚠️ Giveaway data could not be found or has expired.", ephemeral=True)
            return

        guild_id = interaction.guild_id or gw.get("guild_id")
        cfg = get_giveaway_config(guild_id) if guild_id else {}
        entries = gw.get("entries", [])
        total = len(entries)
        prize = gw.get("prize", "the prize")

        # Resolve customized participants emoji (supports server custom static & animated emojis)
        raw_part_emoji = cfg.get("emoji_participants_response") or cfg.get("emoji_participants") or self.emoji_participants or "👥"
        safe_part_emoji = resolve_safe_emoji(interaction.client, raw_part_emoji, fallback="👥")

        if total == 0:
            empty_tpl = cfg.get("participants_empty") or "{emoji} **Participants for {prize} (0):**\nNo members have entered this giveaway yet. Be the first to enter!"
            empty_msg = (
                empty_tpl
                .replace("{emoji}", safe_part_emoji)
                .replace("{prize}", prize)
                .replace("{count}", "0")
                .replace("{total}", "0")
                .replace("{server}", interaction.guild.name if interaction.guild else "this server")
            )
            await interaction.response.send_message(empty_msg, ephemeral=True)
            return

        gid_str = str(guild_id)
        cr = getattr(db, "custom_responses", {}).get(gid_str, {})
        header_tpl = cr.get("gw_participants_response") or cfg.get("participants_header") or "{emoji} **Participants for {prize} ({count}):**\n"
        header = (
            header_tpl
            .replace("{emoji}", safe_part_emoji)
            .replace("{prize}", prize)
            .replace("{count}", str(total))
            .replace("{total}", str(total))
            .replace("{server}", interaction.guild.name if interaction.guild else "this server")
        )
        if not header.endswith("\n"):
            header += "\n"

        p_lines = []
        for idx, uid in enumerate(entries[:60], 1):
            p_lines.append(f"{idx}. <@{uid}>")
        
        body = "\n".join(p_lines)
        if total > 60:
            body += f"\n\n*... and {total - 60} more participants.*"

        full_msg = header + body
        if len(full_msg) > 1950:
            full_msg = full_msg[:1900] + f"\n\n*... and {total - len(p_lines)} more participants.*"

        await interaction.response.send_message(full_msg, ephemeral=True)

    async def enter_callback(self, interaction: discord.Interaction):
        real_key, gw = self._resolve_gw(interaction)
        if not gw:
            # Under NO circumstances should missing cache or a sync delay permanently disable an active giveaway card!
            await interaction.response.send_message("⚠️ Giveaway data is currently syncing with Friday Engine. Please try clicking again in a few seconds.", ephemeral=True)
            return

        if gw.get("status") != "active":
            await interaction.response.send_message("⚠️ This giveaway has already ended.", ephemeral=True)
            self.enter_btn.disabled = True
            self.enter_btn.label = f"Giveaway Ended ({len(gw.get('entries', []))})"
            self.enter_btn.emoji = "🔒"
            try:
                await interaction.message.edit(view=self)
            except Exception:
                pass
            return

        entries = gw.setdefault("entries", [])
        uid = interaction.user.id
        prize = gw.get("prize", "the prize")

        if uid in entries:
            entries.remove(uid)
            action_msg = f"👋 You left the giveaway for **{prize}**."
        else:
            entries.append(uid)
            action_msg = f"🎉 You have entered the giveaway for **{prize}**! Good luck! 🍀"

        # Sync entries across all alias keys sharing message_id
        msg_id = gw.get("message_id")
        if msg_id:
            for k, v in getattr(db, "giveaways", {}).items():
                if isinstance(v, dict) and v.get("message_id") == msg_id:
                    v["entries"] = list(entries)

        db.save_data()

        # Update button label with the new entry count
        count = len(entries)
        self.enter_btn.label = f"Enter Giveaway ({count})"
        self.enter_btn.emoji = parse_discord_button_emoji(self.emoji)

        try:
            # ONLY edit view (the button label). Never re-edit the embed upon entry click!
            await interaction.message.edit(view=self)
        except Exception:
            pass

        await interaction.response.send_message(action_msg, ephemeral=True)


class GiveawayApprovalView(discord.ui.View):
    """
    Approval view sent to the staff `#giveaway-approvals` channel
    when regular members submit a giveaway proposal.
    """
    def __init__(self, request_id: str):
        super().__init__(timeout=None)
        self.request_id = request_id

        self.approve_btn = discord.ui.Button(
            style=discord.ButtonStyle.success,
            label="Approve & Publish",
            emoji="✅",
            custom_id=f"gw_app:{request_id}"
        )
        self.approve_btn.callback = self.approve_callback
        self.add_item(self.approve_btn)

        self.reject_btn = discord.ui.Button(
            style=discord.ButtonStyle.danger,
            label="Reject",
            emoji="❌",
            custom_id=f"gw_rej:{request_id}"
        )
        self.reject_btn.callback = self.reject_callback
        self.add_item(self.reject_btn)

    async def approve_callback(self, interaction: discord.Interaction):
        # Only administrators or staff with Manage Server can approve
        if not interaction.user.guild_permissions.manage_guild and not interaction.user.guild_permissions.administrator and interaction.user.id != interaction.guild.owner_id:
            await interaction.response.send_message("🛡️ Only server administrators or staff can approve giveaways.", ephemeral=True)
            return

        req = db.giveaways.get(f"req_{self.request_id}")
        if not req or req.get("status") != "pending":
            await interaction.response.send_message("⚠️ This giveaway request has already been processed.", ephemeral=True)
            return
        # Mark processing synchronously BEFORE any await to prevent double-launch races
        req["status"] = "processing"

        if not interaction.response.is_done():
            try:
                await interaction.response.defer(ephemeral=True)
            except Exception:
                pass

        guild = interaction.guild
        bot = interaction.client
        cfg = get_giveaway_config(guild.id)
        gw_channel_id = cfg.get("giveaway_channel")
        gw_channel = await resolve_channel(guild, bot, gw_channel_id, ("giveaways", "giveaway", "gw", "announcements", "gw-announcements", "giveaway-announcements"))

        if not gw_channel:
            req["status"] = "pending"
            await interaction.followup.send("❌ Configured giveaway channel not found. Please re-run `/gsetup` or configure it in the dashboard.", ephemeral=True)
            return

        # Launch the giveaway
        now = time.time()
        duration_sec = req["duration_seconds"]
        end_time = now + duration_sec
        sponsor_id = req["sponsor_id"]
        prize = req["prize"]
        winners_count = req["winners_count"]
        description = req.get("description", "")

        cfg = get_giveaway_config(guild.id)
        emoji_prize = cfg.get("emoji_prize", "🎁")
        emoji_host = cfg.get("emoji_host", "👑")
        emoji_winners = cfg.get("emoji_winners", "🏆")
        emoji_entries = cfg.get("emoji_entries", "🎟️")
        emoji_ends = cfg.get("emoji_ends", "⏳")

        end_timestamp = int(end_time)
        raw_img = req.get("image_url")
        if not raw_img or str(raw_img).startswith("attachment://"):
            raw_img = cfg.get("default_banner")
        image_url = raw_img or cfg.get("default_banner")
        final_banner_url, banner_file = resolve_giveaway_banner_file(image_url)

        dot = resolve_safe_emoji(bot, cfg.get("emoji_bullet"), fallback="•")
        desc_body = (
            f"{dot} **Winners:** {winners_count}\n"
            f"{dot} **Ends In:** <t:{end_timestamp}:R> (<t:{end_timestamp}:f>)\n"
            f"{dot} **Hosted By:** <@{sponsor_id}>\n\n"
            f"{dot} {description or 'Click the button below to participate!'}"
        )

        embed_color_hex = cfg.get("embed_color", "#5865F2")
        embed_color = parse_hex_color(embed_color_hex, default=0x5865F2)

        custom_id = generate_giveaway_id()
        embed = discord.Embed(
            title=f"{emoji_prize} {prize} {emoji_prize}",
            description=desc_body,
            color=embed_color,
            timestamp=datetime.fromtimestamp(end_time, timezone.utc)
        )
        if guild.icon:
            embed.set_thumbnail(url=guild.icon.url)
        if final_banner_url:
            embed.set_image(url=final_banner_url)

        ends_date_str = datetime.fromtimestamp(end_time, timezone.utc).strftime("%m/%d/%y")
        embed.set_footer(text=f"🆔 ID: {custom_id} • Ends • {ends_date_str}", icon_url=guild.icon.url if guild.icon else None)

        cfg = get_giveaway_config(guild.id)
        emoji_parts = cfg.get("emoji_participants", "👥")
        entry_method = str(cfg.get("entry_method", "button")).lower()
        if entry_method != "reaction":
            entry_method = "button"

        gw_key = f"{guild.id}_{self.request_id}"
        view = GiveawayEnterView(giveaway_key=gw_key, entry_count=0, emoji=emoji_prize, emoji_participants=emoji_parts) if entry_method == "button" else None

        emoji_header = resolve_safe_emoji(bot, req.get("header_emoji") or req.get("emoji_header") or cfg.get("emoji_header"), fallback="🎉")
        send_kwargs = {"content": f"{emoji_header} **New Giveaway** {emoji_header}", "embed": embed}
        if banner_file:
            send_kwargs["file"] = banner_file
        if view:
            send_kwargs["view"] = view
        gw_msg = await gw_channel.send(**send_kwargs)

        if entry_method == "reaction":
            try:
                if emoji_prize.startswith("<") and emoji_prize.endswith(">"):
                    m = re.search(r":(\d+)>$", emoji_prize)
                    if m:
                        rx = bot.get_emoji(int(m.group(1)))
                        if rx:
                            await gw_msg.add_reaction(rx)
                        else:
                            await gw_msg.add_reaction("🎁")
                    else:
                        await gw_msg.add_reaction("🎁")
                else:
                    await gw_msg.add_reaction(emoji_prize)
            except Exception:
                try:
                    await gw_msg.add_reaction("🎁")
                except Exception:
                    pass

        # Re-key with the real message id
        real_key = f"{guild.id}_{gw_msg.id}"
        if entry_method == "button":
            real_view = GiveawayEnterView(giveaway_key=real_key, entry_count=0, emoji=emoji_prize, emoji_participants=emoji_parts)
            try:
                await gw_msg.edit(view=real_view)
            except Exception:
                pass

        gw_data = {
            "message_id": gw_msg.id,
            "giveaway_id": custom_id,
            "custom_id": custom_id,
            "channel_id": gw_channel.id,
            "guild_id": guild.id,
            "prize": prize,
            "host_id": interaction.user.id,
            "sponsor_id": sponsor_id,
            "entry_method": entry_method,
            "winners_count": winners_count,
            "created_at": now,
            "end_time": end_time,
            "status": "active",
            "entries": [],
            "winners": [],
            "description": description,
            "image_url": gw_msg.attachments[0].url if gw_msg.attachments else (final_banner_url or image_url or ""),
            "header_emoji": emoji_header
        }
        db.giveaways[real_key] = gw_data
        req["status"] = "approved"
        req["approved_by"] = interaction.user.id
        req["giveaway_message_id"] = gw_msg.id
        db.save_data()

        # Update original approval message in #giveaway-approvals
        for item in self.children:
            item.disabled = True
        try:
            app_embed = interaction.message.embeds[0]
            app_embed.color = discord.Color.green()
            app_embed.add_field(name="Status", value=f"✅ Approved by {interaction.user.mention}\nPublished in {gw_channel.mention}", inline=False)
            await interaction.message.edit(embed=app_embed, view=self)
        except Exception:
            pass

        # Notify sponsor in DM
        try:
            sponsor_member = guild.get_member(sponsor_id) or await guild.fetch_member(sponsor_id)
            if sponsor_member:
                raw_approved = cfg.get("req_approved_message") or "✅ Your giveaway request for **{prize}** has been approved by staff and is now live in {channel}!"
                app_desc = (
                    raw_approved
                    .replace("{prize}", prize)
                    .replace("{channel}", gw_channel.mention)
                    .replace("{server}", guild.name)
                    .replace("{user}", sponsor_member.mention)
                )
                dm_embed = discord.Embed(
                    title="🎉 Giveaway Approved & Published!",
                    description=app_desc,
                    color=discord.Color.green()
                )
                await sponsor_member.send(embed=dm_embed)
        except Exception:
            pass

        # Log to #giveaway-logs
        try:
            log_channel = await resolve_giveaway_log_channel(bot, guild, cfg)
            if log_channel:
                log_embed = discord.Embed(
                    title="📜 Giveaway Approved & Launched",
                    description=f"**Giveaway ID:** `{custom_id}`\n**Prize:** {prize}\n**Sponsor:** <@{sponsor_id}>\n**Approved By:** {interaction.user.mention}\n**Channel:** {gw_channel.mention}\n**Duration:** {format_duration(duration_sec)}",
                    color=discord.Color.blue(),
                    timestamp=datetime.now(timezone.utc)
                )
                if guild.icon:
                    log_embed.set_footer(text="Friday Giveaway Engine • Audit Log", icon_url=guild.icon.url)
                await log_channel.send(embed=log_embed)
        except Exception as e:
            print(f"[Giveaways] Failed to send approval log: {e}")

        await interaction.followup.send(f"✅ Successfully approved and published the giveaway in {gw_channel.mention}!", ephemeral=True)

    async def reject_callback(self, interaction: discord.Interaction):
        if not interaction.user.guild_permissions.manage_guild and not interaction.user.guild_permissions.administrator and interaction.user.id != interaction.guild.owner_id:
            await interaction.response.send_message("🛡️ Only server administrators or staff can reject giveaways.", ephemeral=True)
            return

        req = db.giveaways.get(f"req_{self.request_id}")
        if not req or req.get("status") != "pending":
            await interaction.response.send_message("⚠️ This giveaway request has already been processed.", ephemeral=True)
            return

        if not interaction.response.is_done():
            try:
                await interaction.response.defer(ephemeral=True)
            except Exception:
                pass

        req["status"] = "rejected"
        req["rejected_by"] = interaction.user.id
        db.save_data()

        for item in self.children:
            item.disabled = True

        try:
            app_embed = interaction.message.embeds[0]
            app_embed.color = discord.Color.red()
            app_embed.add_field(name="Status", value=f"❌ Rejected by {interaction.user.mention}", inline=False)
            await interaction.message.edit(embed=app_embed, view=self)
        except Exception:
            pass

        # Notify sponsor in DM
        try:
            cfg = get_giveaway_config(interaction.guild_id)
            sponsor_id = req["sponsor_id"]
            sponsor_member = interaction.guild.get_member(sponsor_id) or await interaction.guild.fetch_member(sponsor_id)
            if sponsor_member:
                raw_rejected = cfg.get("req_rejected_message") or "❌ Your giveaway request for **{prize}** was declined by the staff team in **{server}**."
                rej_desc = (
                    raw_rejected
                    .replace("{prize}", req.get("prize", "the prize"))
                    .replace("{server}", interaction.guild.name)
                    .replace("{user}", sponsor_member.mention)
                )
                dm_embed = discord.Embed(
                    title="❌ Giveaway Request Declined",
                    description=rej_desc,
                    color=discord.Color.red()
                )
                await sponsor_member.send(embed=dm_embed)
        except Exception:
            pass

        # Log rejection to #giveaway-logs
        try:
            cfg = get_giveaway_config(interaction.guild_id)
            log_channel = await resolve_giveaway_log_channel(interaction.client, interaction.guild, cfg)
            if log_channel:
                rej_log = discord.Embed(
                    title="❌ Member Giveaway Request Rejected",
                    description=f"**Prize:** {req.get('prize')}\n**Sponsor:** <@{req.get('sponsor_id')}>\n**Rejected by:** {interaction.user.mention}",
                    color=discord.Color.red(),
                    timestamp=datetime.now(timezone.utc)
                )
                if interaction.guild.icon:
                    rej_log.set_footer(text="Friday Giveaway Engine • Audit Log", icon_url=interaction.guild.icon.url)
                await log_channel.send(embed=rej_log)
        except Exception as e:
            print(f"[Giveaways] Failed to send rejection log: {e}")

        if interaction.response.is_done():
            await interaction.followup.send(f"❌ Giveaway request for **{req['prize']}** was rejected.", ephemeral=True)
        else:
            await interaction.response.send_message(f"❌ Giveaway request for **{req['prize']}** was rejected.", ephemeral=True)


# ─────────────────────────────────────────────────────────────
# Setup Wizard Components  (Slash-command-only, no prefix commands)
# ─────────────────────────────────────────────────────────────

class SetupWizardView(discord.ui.View):
    """
    Root setup view shown by /gsetup.
    Two buttons — no dynamic dropdown that can silently fail.
    """
    def __init__(self):
        super().__init__(timeout=300)

    async def on_error(self, interaction: discord.Interaction, error: Exception, item: discord.ui.Item):
        import traceback
        traceback.print_exc()
        try:
            if not interaction.response.is_done():
                await interaction.response.send_message(f"⚠️ Setup error: `{error}`", ephemeral=True)
            else:
                await interaction.followup.send(f"⚠️ Setup error: `{error}`", ephemeral=True)
        except Exception:
            pass

    @discord.ui.button(label="🪄  Auto-Create All Channels", style=discord.ButtonStyle.success, row=0)
    async def auto_create(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer()
        guild = interaction.guild
        bot_member = guild.me
        everyone = guild.default_role

        public_ow = {
            everyone: discord.PermissionOverwrite(view_channel=True, send_messages=False, add_reactions=False),
            bot_member: discord.PermissionOverwrite(view_channel=True, send_messages=True, embed_links=True, manage_messages=True)
        }
        private_ow = {
            everyone: discord.PermissionOverwrite(view_channel=False),
            bot_member: discord.PermissionOverwrite(view_channel=True, send_messages=True, embed_links=True, manage_messages=True)
        }

        try:
            gw_ch = await guild.create_text_channel(
                name="giveaways", overwrites=public_ow,
                topic="Official Friday giveaways 🎁", reason="Friday /gsetup auto-create"
            )
            app_ch = await guild.create_text_channel(
                name="giveaway-approvals", overwrites=private_ow,
                topic="Private staff approval queue 🛡️", reason="Friday /gsetup auto-create"
            )
            log_ch = await guild.create_text_channel(
                name="giveaway-logs", overwrites=private_ow,
                topic="Audit log of winners & rerolls 📜", reason="Friday /gsetup auto-create"
            )
        except discord.Forbidden:
            await interaction.followup.send(
                "❌ I need **Manage Channels** permission to create channels. Please grant it, then run `/gsetup` again.",
                ephemeral=True
            )
            return
        except Exception as e:
            await interaction.followup.send(f"❌ Channel creation failed: `{e}`", ephemeral=True)
            return

        cfg = get_giveaway_config(guild.id)
        cfg["giveaway_channel"] = str(gw_ch.id)
        cfg["approval_channel"] = str(app_ch.id)
        cfg["log_channel"] = str(log_ch.id)
        db.giveaways_config[str(guild.id)] = cfg
        db.save_data()

        embed = discord.Embed(
            title="✅ Giveaway Channels Created!",
            description=(
                "All 3 channels have been provisioned:\n\n"
                f"📢 **Broadcast:** {gw_ch.mention}\n"
                f"🛡️ **Staff Approvals:** {app_ch.mention} *(private)*\n"
                f"📜 **Audit Logs:** {log_ch.mention} *(private)*\n\n"
                "> You're all set! Use `/gcreate` to launch your first giveaway."
            ),
            color=discord.Color.green()
        )
        await interaction.edit_original_response(embed=embed, view=None)

    @discord.ui.button(label="🔗  Link Existing Channels", style=discord.ButtonStyle.secondary, row=0)
    async def link_existing(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer()
        view = CategorySelectStepView(role_type="giveaway_channel")
        embed = view.get_embed()
        await interaction.edit_original_response(embed=embed, view=view)


GW_ROLE_METADATA = {
    "giveaway_channel": {
        "step_num": "1 of 3",
        "title": "📢 Public Giveaway Broadcast Channel",
        "desc": "Where all giveaway cards will be posted for server members to enter.",
        "next": "approval_channel"
    },
    "approval_channel": {
        "step_num": "2 of 3",
        "title": "🛡️ Staff Approvals Channel (Private)",
        "desc": "Private staff queue where member-submitted giveaway requests are reviewed.",
        "next": "log_channel"
    },
    "log_channel": {
        "step_num": "3 of 3",
        "title": "📜 Giveaway Audit Logs Channel (Private)",
        "desc": "Private audit trail recording all winner selections, rerolls, and early endings.",
        "next": None
    }
}


class CategorySelectStepView(discord.ui.View):
    """Step A: Category selector to prevent channel overflow in servers with 50+ channels."""
    def __init__(self, role_type: str):
        super().__init__(timeout=300)
        self.role_type = role_type
        self.meta = GW_ROLE_METADATA.get(role_type, GW_ROLE_METADATA["giveaway_channel"])

        self.cat_select = discord.ui.ChannelSelect(
            placeholder=f"📁 Step {self.meta['step_num']}: Pick Category…"[:100],
            min_values=1,
            max_values=1,
            channel_types=[discord.ChannelType.category],
            row=0
        )
        self.cat_select.callback = self.cat_callback
        self.add_item(self.cat_select)

    def get_embed(self) -> discord.Embed:
        desc = (
            f"**Target:** {self.meta['title']}\n"
            f"> {self.meta['desc']}\n\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "📁 **First, choose the Category where this channel is located:**\n"
            "*(Friday will show only the text channels inside your selected category)*"
        )
        return discord.Embed(
            title=f"◈ Friday Giveaway Engine • Step {self.meta['step_num']}",
            description=desc,
            color=discord.Color.blurple()
        )

    async def cat_callback(self, interaction: discord.Interaction):
        await interaction.response.defer()
        cat = self.cat_select.values[0]
        cat_id = int(cat.id if hasattr(cat, "id") else cat)
        category = interaction.guild.get_channel(cat_id)
        if not category:
            await interaction.followup.send("❌ Category not found. Please try again.", ephemeral=True)
            return

        text_channels = [c for c in category.channels if isinstance(c, (discord.TextChannel, discord.NewsChannel))]
        if not text_channels:
            embed = self.get_embed()
            embed.description += f"\n\n⚠️ **Notice:** No text or announcement channels found in **{category.name}**. Please choose another category."
            await interaction.edit_original_response(embed=embed, view=self)
            return

        view = ChannelInCatStepView(role_type=self.role_type, category=category, channels=text_channels)
        embed = view.get_embed()
        await interaction.edit_original_response(embed=embed, view=view)

    @discord.ui.button(label="🌐  Uncategorized Channels", style=discord.ButtonStyle.secondary, row=1)
    async def uncat_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer()
        uncat_channels = [c for c in interaction.guild.channels if c.category is None and isinstance(c, (discord.TextChannel, discord.NewsChannel))]
        if not uncat_channels:
            embed = self.get_embed()
            embed.description += "\n\n⚠️ **Notice:** No uncategorized text or announcement channels found on this server."
            await interaction.edit_original_response(embed=embed, view=self)
            return

        view = ChannelInCatStepView(role_type=self.role_type, category=None, channels=uncat_channels)
        embed = view.get_embed()
        await interaction.edit_original_response(embed=embed, view=view)

    @discord.ui.button(label="⚡  Direct Channel Pick (All)", style=discord.ButtonStyle.secondary, row=1)
    async def direct_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer()
        view = DirectChannelPickView(role_type=self.role_type)
        desc = (
            f"**Target:** {self.meta['title']}\n"
            f"> {self.meta['desc']}\n\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "⚡ **Select the channel directly from the dropdown below:**"
        )
        embed = discord.Embed(
            title=f"◈ Friday Giveaway Engine • Step {self.meta['step_num']}",
            description=desc,
            color=discord.Color.blurple()
        )
        await interaction.edit_original_response(embed=embed, view=view)


class ChannelInCatStepView(discord.ui.View):
    """Step B: Prompts user to pick a text channel from within the chosen Category."""
    def __init__(self, role_type: str, category: Optional[discord.CategoryChannel], channels: list):
        super().__init__(timeout=300)
        self.role_type = role_type
        self.category = category
        self.channels = channels
        self.meta = GW_ROLE_METADATA.get(role_type, GW_ROLE_METADATA["giveaway_channel"])

        cat_name = category.name if category else "Uncategorized"
        options = [
            discord.SelectOption(
                label=f"#{c.name}"[:100],
                value=str(c.id),
                description=f"ID: {c.id}"
            )
            for c in channels[:25]
        ]

        self.ch_select = discord.ui.Select(
            placeholder=f"Select channel inside {cat_name}…"[:100],
            min_values=1,
            max_values=1,
            options=options,
            row=0
        )
        self.ch_select.callback = self.channel_callback
        self.add_item(self.ch_select)

    def get_embed(self) -> discord.Embed:
        cat_name = self.category.name if self.category else "Uncategorized"
        desc = (
            f"**Target:** {self.meta['title']}\n"
            f"📁 **Selected Category:** `{cat_name}`\n\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"**Now pick the channel from `{cat_name}`:**"
        )
        return discord.Embed(
            title=f"◈ Friday Giveaway Engine • Step {self.meta['step_num']}",
            description=desc,
            color=discord.Color.blurple()
        )

    async def channel_callback(self, interaction: discord.Interaction):
        await interaction.response.defer()
        ch_id = int(self.ch_select.values[0])
        cfg = get_giveaway_config(interaction.guild.id)
        cfg[self.role_type] = str(ch_id)
        db.giveaways_config[str(interaction.guild.id)] = cfg
        if hasattr(db, "data") and isinstance(db.data, dict):
            db.data.setdefault("giveaways_config", {})[str(interaction.guild.id)] = cfg
        db.save_data()

        next_role = self.meta.get("next")
        if next_role:
            view = CategorySelectStepView(role_type=next_role)
            embed = view.get_embed()
            await interaction.edit_original_response(embed=embed, view=view)
        else:
            # Final Step Completed!
            desc = (
                f"All giveaway channels have been linked successfully:\n\n"
                f"📢 **Broadcast:** <#{cfg.get('giveaway_channel')}>\n"
                f"🛡️ **Staff Approvals:** <#{cfg.get('approval_channel')}>\n"
                f"📜 **Audit Logs:** <#{cfg.get('log_channel')}>\n\n"
                "> You're all set! Use `/gcreate` or the Web Dashboard to launch your first giveaway."
            )
            embed = discord.Embed(
                title="✅ Giveaway Channels Linked!",
                description=desc,
                color=discord.Color.green()
            )
            await interaction.edit_original_response(embed=embed, view=None)

    @discord.ui.button(label="🔙  Change Category", style=discord.ButtonStyle.secondary, row=1)
    async def back_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer()
        view = CategorySelectStepView(role_type=self.role_type)
        embed = view.get_embed()
        await interaction.edit_original_response(embed=embed, view=view)


class DirectChannelPickView(discord.ui.View):
    """Direct ChannelSelect fallback."""
    def __init__(self, role_type: str):
        super().__init__(timeout=300)
        self.role_type = role_type
        self.meta = GW_ROLE_METADATA.get(role_type, GW_ROLE_METADATA["giveaway_channel"])
        self.ch_select = discord.ui.ChannelSelect(
            placeholder="Select a text or announcement channel…",
            min_values=1,
            max_values=1,
            channel_types=[discord.ChannelType.text, discord.ChannelType.news],
            row=0
        )
        self.ch_select.callback = self.ch_callback
        self.add_item(self.ch_select)

    async def ch_callback(self, interaction: discord.Interaction):
        await interaction.response.defer()
        ch = self.ch_select.values[0]
        ch_id = int(ch.id if hasattr(ch, "id") else ch)
        cfg = get_giveaway_config(interaction.guild.id)
        cfg[self.role_type] = str(ch_id)
        db.giveaways_config[str(interaction.guild.id)] = cfg
        if hasattr(db, "data") and isinstance(db.data, dict):
            db.data.setdefault("giveaways_config", {})[str(interaction.guild.id)] = cfg
        db.save_data()

        next_role = self.meta.get("next")
        if next_role:
            view = CategorySelectStepView(role_type=next_role)
            embed = view.get_embed()
            await interaction.edit_original_response(embed=embed, view=view)
        else:
            desc = (
                f"📢 **Broadcast:** <#{cfg.get('giveaway_channel')}>\n"
                f"🛡️ **Staff Approvals:** <#{cfg.get('approval_channel')}>\n"
                f"📜 **Audit Logs:** <#{cfg.get('log_channel')}>\n\n"
                "> You're all set! Use `/gcreate` or the Web Dashboard to launch your first giveaway."
            )
            embed = discord.Embed(
                title="✅ Giveaway Channels Linked!",
                description=desc,
                color=discord.Color.green()
            )
            await interaction.edit_original_response(embed=embed, view=None)

    @discord.ui.button(label="🔙  Filter by Category Instead", style=discord.ButtonStyle.secondary, row=1)
    async def back_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer()
        view = CategorySelectStepView(role_type=self.role_type)
        embed = view.get_embed()
        await interaction.edit_original_response(embed=embed, view=view)


class LaunchSetupButtonView(discord.ui.View):
    """Persistent button shown by /gcreate when setup has never been done."""
    def __init__(self):
        super().__init__(timeout=None)

    async def on_error(self, interaction: discord.Interaction, error: Exception, item: discord.ui.Item):
        import traceback
        traceback.print_exc()
        try:
            if not interaction.response.is_done():
                await interaction.response.send_message(f"⚠️ Error: `{error}`", ephemeral=True)
            else:
                await interaction.followup.send(f"⚠️ Error: `{error}`", ephemeral=True)
        except Exception:
            pass

    @discord.ui.button(label="⚙️  Launch Setup Wizard", style=discord.ButtonStyle.primary, custom_id="gsetup_launch_btn")
    async def launch_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not interaction.user.guild_permissions.manage_guild and not interaction.user.guild_permissions.administrator and interaction.user.id != interaction.guild.owner_id:
            await interaction.response.send_message("🛡️ Only administrators can configure the giveaway system.", ephemeral=True)
            return
        embed = discord.Embed(
            title="◈ Friday Giveaway Engine • Setup Wizard ◈",
            description=(
                "Friday needs **3 channels** to run giveaways:\n\n"
                "📢 **Broadcast** — public, members enter giveaways here\n"
                "🛡️ **Approvals** — private, staff review member requests\n"
                "📜 **Logs** — private, records all winners & rerolls\n\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "Choose below — Friday can create them automatically, or link ones you already have."
            ),
            color=discord.Color.from_rgb(99, 102, 241)
        )
        await interaction.response.send_message(embed=embed, view=SetupWizardView(), ephemeral=True)

    async def launch_callback(self, interaction: discord.Interaction):
        if not interaction.user.guild_permissions.manage_guild and not interaction.user.guild_permissions.administrator and interaction.user.id != interaction.guild.owner_id:
            await interaction.response.send_message("🛡️ Only server administrators can configure the giveaway system.", ephemeral=True)
            return
        embed = discord.Embed(
            title="◈ Friday Giveaway Engine • Setup Wizard ◈",
            description=(
                "Friday needs **3 channels** to run giveaways:\n\n"
                "📢 **Broadcast** — public, members enter giveaways here\n"
                "🛡️ **Approvals** — private, staff review member requests\n"
                "📜 **Logs** — private, records all winners & rerolls\n\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "Choose below — Friday can create them automatically, or link ones you already have."
            ),
            color=discord.Color.from_rgb(99, 102, 241)
        )
        await interaction.response.send_message(embed=embed, view=SetupWizardView(), ephemeral=True)


# ─────────────────────────────────────────────────────────────
# Cog: Giveaways
# ─────────────────────────────────────────────────────────────

class Giveaways(commands.Cog):
    """Full-featured Discord Giveaway System with approval queues, random winner RNG, and persistent views."""
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.giveaway_checker.start()

    def cog_unload(self):
        self.giveaway_checker.cancel()

    async def cog_load(self):
        """Restore persistent views for active giveaways and pending requests across restarts."""
        try:
            # Register persistent launch button & winner claim ticket close button
            self.bot.add_view(LaunchSetupButtonView())
            self.bot.add_view(GiveawayClaimCloseView())

            # Register entry buttons for active giveaways
            giveaways_dict = getattr(db, "giveaways", {})
            for key, data in list(giveaways_dict.items()):
                if isinstance(data, dict):
                    if data.get("status") == "active":
                        entries = data.get("entries", [])
                        cfg = get_giveaway_config(data.get("guild_id", 0))
                        emoji_prize = cfg.get("emoji_prize", "🎁")
                        emoji_parts = cfg.get("emoji_participants", "👥")
                        self.bot.add_view(GiveawayEnterView(giveaway_key=key, entry_count=len(entries), emoji=emoji_prize, emoji_participants=emoji_parts))
                    elif data.get("status") == "pending" and key.startswith("req_"):
                        req_id = key.replace("req_", "")
                        self.bot.add_view(GiveawayApprovalView(request_id=req_id))
        except Exception as e:
            print(f"[Giveaways] Error restoring persistent views: {e}")

    # ─────────────────────────────────────────────────────────────
    # Background Worker: Check Expired Giveaways
    # ─────────────────────────────────────────────────────────────
        # ─────────────────────────────────────────────────────────────
    # Reaction Listeners: React with emoji to enter / unenter
    # ─────────────────────────────────────────────────────────────
    def _matches_gw_reaction(self, payload: discord.RawReactionActionEvent, gw: dict) -> bool:
        """Strictly verify reaction mode and matching configured emoji (ignoring bots)."""
        if str(gw.get("entry_method", "button")).lower() != "reaction":
            return False
        if payload.member and payload.member.bot:
            return False
        cfg = get_giveaway_config(payload.guild_id)
        target_emoji = str(cfg.get("emoji_prize", "🎁")).strip()
        p_id = str(getattr(payload.emoji, "id", "") or "")
        p_str = str(payload.emoji)
        if target_emoji.startswith("<") and target_emoji.endswith(">"):
            m = re.search(r":(\d+)>$", target_emoji)
            if m:
                return p_id == m.group(1) or p_str == "🎁"
        return p_str == target_emoji or p_str == "🎁"

    @commands.Cog.listener()
    async def on_raw_reaction_add(self, payload: discord.RawReactionActionEvent):
        """Allow members to enter reaction-mode giveaways by reacting with the prize emoji."""
        if payload.user_id == self.bot.user.id or not payload.guild_id:
            return

        key = f"{payload.guild_id}_{payload.message_id}"
        gw = db.giveaways.get(key)
        if not gw or gw.get("status") != "active":
            return
        if not self._matches_gw_reaction(payload, gw):
            return
        if payload.member is None:
            guild = self.bot.get_guild(payload.guild_id)
            mem = guild.get_member(payload.user_id) if guild else None
            if mem and mem.bot:
                return

        entries = gw.setdefault("entries", [])
        if payload.user_id not in entries:
            entries.append(payload.user_id)
            db.save_data()

    @commands.Cog.listener()
    async def on_raw_reaction_remove(self, payload: discord.RawReactionActionEvent):
        """Allow members to leave reaction-mode giveaways by removing their reaction."""
        if payload.user_id == self.bot.user.id or not payload.guild_id:
            return

        key = f"{payload.guild_id}_{payload.message_id}"
        gw = db.giveaways.get(key)
        if not gw or gw.get("status") != "active":
            return
        if not self._matches_gw_reaction(payload, gw):
            return

        entries = gw.setdefault("entries", [])
        if payload.user_id in entries:
            entries.remove(payload.user_id)
            db.save_data()

    @tasks.loop(seconds=10)
    async def giveaway_checker(self):
        """Monitors active giveaways every 10 seconds and automatically draws winners upon expiration."""
        now = time.time()
        giveaways_dict = getattr(db, "giveaways", {})
        processed_msg_ids = set()

        for key, gw in list(giveaways_dict.items()):
            if not isinstance(gw, dict) or gw.get("status") != "active":
                continue

            msg_id = gw.get("message_id")
            if msg_id and msg_id in processed_msg_ids:
                gw["status"] = "ended"
                continue

            end_time = gw.get("end_time", 0)
            if now < end_time:
                continue

            if msg_id:
                processed_msg_ids.add(msg_id)

            # Giveaway has expired: draw winners!
            await self.conclude_giveaway(key, gw)

    async def conclude_giveaway(self, key: str, gw: dict):
        """Concludes an active giveaway, picks random winners, edits the card, and logs the result."""
        message_id = gw.get("message_id")
        
        # Guard against duplicate conclusions across alias keys
        if gw.get("status") == "ended" and gw.get("winners") is not None:
            return
        if message_id:
            for k, v in list(getattr(db, "giveaways", {}).items()):
                if isinstance(v, dict) and v.get("message_id") == message_id:
                    if v.get("status") == "ended" and v.get("winners") is not None:
                        gw["status"] = "ended"
                        gw["winners"] = v.get("winners", [])
                        gw["ended_at"] = v.get("ended_at", time.time())
                        db.save_data()
                        return

        guild_id = gw.get("guild_id")
        channel_id = gw.get("channel_id")
        prize = gw.get("prize", "Unknown Prize")
        host_id = gw.get("host_id")
        sponsor_id = gw.get("sponsor_id", host_id)
        host_name = gw.get("host_name")
        if sponsor_id and str(sponsor_id).isdigit() and str(sponsor_id) != "0":
            host_display = f"<@{sponsor_id}>"
        elif host_name and host_name != "Server Staff":
            host_display = f"@{host_name.lstrip('@')}"
        else:
            host_display = "Server Staff"
        winners_count = gw.get("winners_count", 1)

        # Consolidate entries across any duplicate alias keys
        all_entries = list(gw.get("entries", []))
        if message_id:
            for k, v in getattr(db, "giveaways", {}).items():
                if isinstance(v, dict) and v.get("message_id") == message_id:
                    for uid in v.get("entries", []):
                        if uid not in all_entries:
                            all_entries.append(uid)
        entries = all_entries
        gw["entries"] = entries

        # Pick random winners without duplicates
        if entries:
            chosen = random.sample(entries, k=min(len(entries), winners_count))
        else:
            chosen = []

        ended_timestamp = time.time()
        # Mark ALL alias keys sharing message_id as ended at once
        if message_id:
            for k, v in getattr(db, "giveaways", {}).items():
                if isinstance(v, dict) and v.get("message_id") == message_id:
                    v["status"] = "ended"
                    v["winners"] = chosen
                    v["ended_at"] = ended_timestamp
                    v["entries"] = entries
        gw["status"] = "ended"
        gw["winners"] = chosen
        gw["ended_at"] = ended_timestamp
        db.save_data()

        guild = self.bot.get_guild(guild_id) if guild_id else None
        channel = await resolve_channel(guild, self.bot, channel_id, ("giveaways", "giveaway", "gw", "announcements"))
        if not channel:
            return

        # Fetch original message and update card
        try:
            msg = await channel.fetch_message(message_id)
            if msg and msg.embeds:
                old_embed = msg.embeds[0]
                winners_text = ", ".join(f"<@{w}>" for w in chosen) if chosen else "No valid entries received."

                cfg = get_giveaway_config(guild_id)
                dot = resolve_safe_emoji(self.bot, cfg.get("emoji_bullet"), fallback="•")
                ended_desc = (
                    f"{dot} **Winners:** {winners_text}\n"
                    f"{dot} **Hosted By:** {host_display}\n"
                    f"{dot} **Total Entries:** **{len(entries)}**\n\n"
                    f"{dot} {gw.get('description') or 'Giveaway has ended.'}"
                )
                emoji_ended = cfg.get("emoji_ended", "🔒")

                ended_embed = discord.Embed(
                    title=f"{emoji_ended} GIVEAWAY ENDED: {prize}",
                    description=ended_desc,
                    color=discord.Color.from_rgb(47, 49, 54), # Sleek dark
                    timestamp=datetime.now(timezone.utc)
                )
                if guild.icon:
                    ended_embed.set_thumbnail(url=guild.icon.url)
                if gw.get("image_url"):
                    valid_ended_img = validate_image_url(gw.get("image_url"))
                    if valid_ended_img:
                        ended_embed.set_image(url=valid_ended_img)
                gw_id = str(gw.get("giveaway_id") or gw.get("custom_id") or f"GW-{str(message_id)[-4:]}")
                ended_embed.set_footer(text=f"🆔 ID: {gw_id} • Ended • Friday Engine", icon_url=guild.icon.url if guild.icon else None)

                disabled_view = GiveawayEnterView(giveaway_key=key, entry_count=len(entries), disabled=True, emoji=emoji_ended)
                try:
                    # Pass attachments=[] to explicitly clear any loose file attachments in Discord, preventing duplicate GIF/image glitches
                    await msg.edit(embed=ended_embed, view=disabled_view, attachments=[])
                except Exception:
                    await msg.edit(embed=ended_embed, view=disabled_view)
        except Exception as e:
            print(f"[Giveaways] Failed to edit ended message {message_id}: {e}")

        # Send public winner announcement in the giveaway channel
        try:
            cfg = get_giveaway_config(guild_id)
            jump_url = f"https://discord.com/channels/{guild_id}/{channel_id}/{message_id}"
            emoji_prize = cfg.get("emoji_prize", "🎁")
            emoji_host = cfg.get("emoji_host", "👑")
            emoji_entries = cfg.get("emoji_entries", "🎟️")
            
            if chosen:
                mentions_str = " ".join(f"<@{w}>" for w in chosen)
                winner_title = cfg.get("winner_title") or "🎉 GIVEAWAY CONCLUDED! 🎉"
                default_msg = (
                    f"> 🎊 Congratulations {{winners}}! You won **{{prize}}**! {emoji_prize}\n\n"
                    f"{emoji_host} **Hosted by:** {{host}}\n"
                    f"{emoji_entries} **Entries:** {{entries}}\n"
                    "🔗 **Jump to Giveaway:** {link}"
                )
                raw_template = cfg.get("winner_message") or default_msg
                
                formatted_desc = raw_template.replace("{winners}", mentions_str)\
                                             .replace("{winner}", mentions_str)\
                                             .replace("{prize}", prize)\
                                             .replace("{host}", host_display)\
                                             .replace("{link}", jump_url)\
                                             .replace("{entries}", str(len(entries)))
                
                embed = discord.Embed(
                    title=winner_title,
                    description=formatted_desc,
                    color=discord.Color.from_rgb(245, 158, 11),  # Celebratory Amber / Gold
                    timestamp=datetime.now(timezone.utc)
                )
                embed.add_field(name=f"{emoji_prize} Prize", value=f"**{prize}**", inline=True)
                embed.add_field(name=f"{emoji_host} Hosted By", value=host_display, inline=True)
                embed.add_field(name=f"{emoji_entries} Total Entries", value=f"**{len(entries)}**", inline=True)
                gw_id = str(gw.get("giveaway_id") or gw.get("custom_id") or f"GW-{str(message_id)[-4:]}")
                embed.set_footer(text=f"🆔 ID: {gw_id} • Friday Giveaway Engine • Concluded", icon_url=guild.icon.url if guild.icon else None)
                
                view = discord.ui.View()
                view.add_item(discord.ui.Button(label="View Giveaway Message", url=jump_url, emoji="🔗", style=discord.ButtonStyle.link))
                
                default_ping = f"🎉 **Congratulations** {mentions_str}! You won **{prize}**! {emoji_prize}"
                raw_ping = cfg.get("winner_ping") or default_ping
                ping_content = raw_ping.replace("{winners}", mentions_str)\
                                       .replace("{winner}", mentions_str)\
                                       .replace("{prize}", prize)\
                                       .replace("{emoji_prize}", emoji_prize)\
                                       .replace("{host}", host_display)
                await channel.send(content=ping_content, embed=embed, view=view)
            else:
                gid_str = str(guild_id)
                cr = getattr(db, "custom_responses", {}).get(gid_str, {})
                raw_no_entries = cfg.get("no_entries_message") or cr.get("gw_no_entries_response") or "The giveaway for **{prize}** has ended with **0 entries**.\nNo winners could be selected."
                desc_text = (
                    raw_no_entries
                    .replace("{prize}", prize)
                    .replace("{host}", host_display)
                    .replace("{link}", jump_url)
                    .replace("{server}", guild.name)
                )
                raw_title = cfg.get("no_entries_title") or "⚠️ Giveaway Concluded • No Entries"
                embed = discord.Embed(
                    title=raw_title.replace("{prize}", prize),
                    description=desc_text,
                    color=discord.Color.from_rgb(107, 114, 128),
                    timestamp=datetime.now(timezone.utc)
                )
                gw_id = str(gw.get("giveaway_id") or gw.get("custom_id") or f"GW-{str(message_id)[-4:]}")
                embed.set_footer(text=f"🆔 ID: {gw_id} • Friday Giveaway Engine • Concluded", icon_url=guild.icon.url if guild.icon else None)
                view = discord.ui.View()
                view.add_item(discord.ui.Button(label="View Giveaway Message", url=jump_url, emoji="🔗", style=discord.ButtonStyle.link))
                await channel.send(embed=embed, view=view)
        except Exception as e:
            print(f"[Giveaways] Failed to send winner announcement: {e}")

        # Log conclusion to #giveaway-logs
        created_claim_channels = []
        if chosen:
            try:
                created_claim_channels = await self.create_winner_claim_tickets(guild, key, gw, chosen, is_reroll=False)
            except Exception as e:
                print(f"[Giveaways] Failed creating winner claim tickets: {e}")

        try:
            cfg = get_giveaway_config(guild_id)
            log_channel = await resolve_giveaway_log_channel(self.bot, guild, cfg)
            if log_channel:
                gw_id = str(gw.get("giveaway_id") or gw.get("custom_id") or f"GW-{str(message_id)[-4:]}")
                winners_str = ", ".join(f"<@{w}>" for w in chosen) if chosen else "None (0 entries)"
                default_log_title = "📜 Giveaway Concluded"
                default_log_desc = (
                    f"**Giveaway ID:** `{gw_id}`\n"
                    f"**Prize:** {prize}\n"
                    f"**Winners ({len(chosen)}):** {winners_str}\n"
                    f"**Total Entries:** {len(entries)}\n"
                    f"**Channel:** <#{channel_id}>\n"
                    f"**Sponsored by:** {host_display}"
                )
                raw_log_title = cfg.get("log_concluded_title") or default_log_title
                raw_log_desc = cfg.get("log_concluded_message") or default_log_desc
                formatted_log_desc = (
                    raw_log_desc
                    .replace("{giveaway_id}", gw_id)
                    .replace("{id}", gw_id)
                    .replace("{prize}", prize)
                    .replace("{winners}", winners_str)
                    .replace("{winner_count}", str(len(chosen)))
                    .replace("{entries}", str(len(entries)))
                    .replace("{channel}", f"<#{channel_id}>")
                    .replace("{host}", host_display)
                    .replace("{server}", guild.name)
                    .replace("{link}", jump_url)
                )
                if gw_id not in formatted_log_desc:
                    formatted_log_desc = f"**Giveaway ID:** `{gw_id}`\n" + formatted_log_desc
                if created_claim_channels:
                    formatted_log_desc += "\n**Claim Ticket(s):** " + ", ".join(ch.mention for ch in created_claim_channels)
                log_embed = discord.Embed(
                    title=raw_log_title.replace("{prize}", prize),
                    description=formatted_log_desc,
                    color=discord.Color.gold() if chosen else discord.Color.greyple(),
                    timestamp=datetime.now(timezone.utc)
                )
                if guild.icon:
                    log_embed.set_footer(text="Friday Giveaway Engine • Audit Log", icon_url=guild.icon.url)
                await log_channel.send(embed=log_embed)
        except Exception as e:
            print(f"[Giveaways] Failed to send conclusion log: {e}")

    # ─────────────────────────────────────────────────────────────
    # Winner Private Claim Ticket Channels
    # ─────────────────────────────────────────────────────────────

    async def create_winner_claim_tickets(
        self,
        guild: discord.Guild,
        key: str,
        gw: dict,
        winner_ids: list,
        is_reroll: bool = False,
    ) -> List[discord.TextChannel]:
        """Creates one private claim ticket channel per winner, pinging winner & host with editable embed."""
        if not guild or not winner_ids:
            return []

        try:
            db.reload()
        except Exception:
            pass
        cfg = get_giveaway_config(guild.id)
        if not cfg.get("claim_enabled", True):
            return []

        # Resolve category (configured claim category, else giveaway channel's category)
        category = None
        cat_id = str(cfg.get("claim_category_id") or "").strip()
        if cat_id.isdigit():
            cand = guild.get_channel(int(cat_id))
            if isinstance(cand, discord.CategoryChannel):
                category = cand
        if not category and gw.get("channel_id"):
            gw_ch = guild.get_channel(int(gw["channel_id"])) if str(gw.get("channel_id")).isdigit() else None
            if gw_ch and getattr(gw_ch, "category", None):
                category = gw_ch.category

        # Resolve host / sponsor member
        sponsor_raw = gw.get("sponsor_id") or gw.get("host_id")
        host_member = None
        host_id_int = None
        if sponsor_raw and str(sponsor_raw).isdigit() and str(sponsor_raw) != "0":
            host_id_int = int(sponsor_raw)
            host_member = guild.get_member(host_id_int)
            if not host_member:
                try:
                    host_member = await guild.fetch_member(host_id_int)
                except Exception:
                    host_member = None
        host_mention = host_member.mention if host_member else (f"<@{host_id_int}>" if host_id_int else (gw.get("host_name") or "Server Staff"))

        # Resolve optional staff role
        staff_role = None
        staff_role_id = str(cfg.get("claim_staff_role_id") or "").strip()
        if staff_role_id.isdigit():
            staff_role = guild.get_role(int(staff_role_id))

        prize = str(gw.get("prize") or "Prize")
        message_id = gw.get("message_id") or key.split("_")[-1]
        gw_channel_id = gw.get("channel_id")
        gw_id = str(gw.get("giveaway_id") or gw.get("custom_id") or f"GW-{str(message_id)[-4:]}")
        jump_url = f"https://discord.com/channels/{guild.id}/{gw_channel_id}/{message_id}" if gw_channel_id else ""
        entries_count = len(gw.get("entries") or [])

        raw_title = cfg.get("claim_title") or DEFAULT_CLAIM_TITLE
        raw_desc = cfg.get("claim_message") or DEFAULT_CLAIM_MESSAGE
        raw_ping = cfg.get("claim_ping") or DEFAULT_CLAIM_PING
        embed_color = hex_str_to_color(cfg.get("claim_color") or cfg.get("embed_color") or DEFAULT_CLAIM_COLOR)

        existing_names = {ch.name.lower() for ch in guild.text_channels}
        claim_records = list(gw.get("claim_channels") or []) if not is_reroll else []
        created_channels: List[discord.TextChannel] = []

        for w_id in winner_ids:
            try:
                w_id_int = int(w_id)
            except (TypeError, ValueError):
                continue

            winner_member = guild.get_member(w_id_int)
            if not winner_member:
                try:
                    winner_member = await guild.fetch_member(w_id_int)
                except Exception:
                    print(f"[Giveaways] Winner {w_id_int} is no longer in '{guild.name}' — skipping claim ticket.")
                    continue

            ch_name = sanitize_claim_channel_name(winner_member.name or winner_member.display_name, existing_names)
            existing_names.add(ch_name.lower())

            overwrites = {
                guild.default_role: discord.PermissionOverwrite(view_channel=False, read_messages=False),
                winner_member: discord.PermissionOverwrite(
                    view_channel=True,
                    read_messages=True,
                    send_messages=True,
                    attach_files=True,
                    embed_links=True,
                    read_message_history=True,
                ),
                guild.me: discord.PermissionOverwrite(
                    view_channel=True,
                    read_messages=True,
                    send_messages=True,
                    manage_channels=True,
                    manage_messages=True,
                    embed_links=True,
                    attach_files=True,
                    read_message_history=True,
                ),
            }
            if host_member and host_member.id != winner_member.id:
                overwrites[host_member] = discord.PermissionOverwrite(
                    view_channel=True,
                    read_messages=True,
                    send_messages=True,
                    attach_files=True,
                    embed_links=True,
                    read_message_history=True,
                )
            if staff_role:
                overwrites[staff_role] = discord.PermissionOverwrite(
                    view_channel=True,
                    read_messages=True,
                    send_messages=True,
                    manage_messages=True,
                    attach_files=True,
                    embed_links=True,
                    read_message_history=True,
                )

            topic = f"Giveaway ID: {gw_id} | Winner ID: {w_id_int} | Host ID: {host_id_int or 0} | Key: {key}"
            try:
                claim_ch = await guild.create_text_channel(
                    name=ch_name,
                    category=category,
                    overwrites=overwrites,
                    topic=topic[:1024],
                    reason=f"Giveaway winner claim ticket for {winner_member} ({gw_id})",
                )
            except Exception as e:
                print(f"[Giveaways] Failed creating claim channel '{ch_name}' for {winner_member}: {e}")
                continue

            rendered_title = clean_embed_title(replace_plain_emojis(
                render_claim_ticket_text(raw_title, winner_member.mention, winner_member.display_name, host_mention, prize, guild.name, gw_id, jump_url, entries_count),
                bot=self.bot, guild=guild, guild_id=str(guild.id),
            ))
            rendered_desc = normalize_discord_markdown(replace_plain_emojis(
                render_claim_ticket_text(raw_desc, winner_member.mention, winner_member.display_name, host_mention, prize, guild.name, gw_id, jump_url, entries_count),
                bot=self.bot, guild=guild, guild_id=str(guild.id),
            ))
            rendered_ping = replace_plain_emojis(
                render_claim_ticket_text(raw_ping, winner_member.mention, winner_member.display_name, host_mention, prize, guild.name, gw_id, jump_url, entries_count),
                bot=self.bot, guild=guild, guild_id=str(guild.id),
            )
            if winner_member.mention not in rendered_ping:
                rendered_ping = f"{winner_member.mention} {rendered_ping}".strip()
            if host_member and host_member.mention not in rendered_ping:
                rendered_ping = f"{rendered_ping} {host_member.mention}".strip()

            embed = discord.Embed(
                title=rendered_title or "🎉 Congratulations on Winning!",
                description=rendered_desc,
                color=embed_color,
                timestamp=datetime.now(timezone.utc),
            )
            if winner_member.display_avatar:
                embed.set_thumbnail(url=winner_member.display_avatar.url)
            embed.add_field(name="🎁 Prize", value=f"**{prize}**", inline=True)
            embed.add_field(name="👑 Host", value=host_mention, inline=True)
            embed.add_field(name="🆔 Giveaway ID", value=f"`{gw_id}`", inline=True)
            footer_label = "Rerolled Winner • Prize Claim Ticket" if is_reroll else "Friday Giveaway Engine • Prize Claim Ticket"
            embed.set_footer(text=footer_label, icon_url=guild.icon.url if guild.icon else None)

            try:
                view = GiveawayClaimCloseView(jump_url=jump_url or None)
                await claim_ch.send(
                    content=rendered_ping,
                    embed=embed,
                    view=view,
                    allowed_mentions=discord.AllowedMentions(users=True, roles=bool(staff_role), everyone=False),
                )
            except Exception as e:
                print(f"[Giveaways] Failed sending claim embed in #{claim_ch.name}: {e}")

            created_channels.append(claim_ch)
            claim_records.append({
                "channel_id": claim_ch.id,
                "channel_name": claim_ch.name,
                "winner_id": w_id_int,
                "winner_name": winner_member.display_name,
                "created_at": time.time(),
                "is_reroll": is_reroll,
            })

        sync_claim_channels_across_aliases(message_id, claim_records, gw)
        db.save_data()
        return created_channels

    async def delete_winner_claim_tickets(
        self,
        guild: discord.Guild,
        key: str,
        gw: dict,
        reason: str = "Giveaway rerolled",
    ) -> int:
        """Deletes all existing private winner claim channels tracked for this giveaway."""
        if not guild:
            return 0
        existing = list(gw.get("claim_channels") or [])
        deleted = 0
        for entry in existing:
            cid = entry.get("channel_id") if isinstance(entry, dict) else entry
            if not cid or not str(cid).isdigit():
                continue
            ch = guild.get_channel(int(cid))
            if not ch:
                try:
                    ch = await guild.fetch_channel(int(cid))
                except discord.NotFound:
                    continue
                except Exception:
                    continue
            try:
                await ch.delete(reason=reason)
                deleted += 1
            except discord.NotFound:
                pass
            except Exception as e:
                print(f"[Giveaways] Failed deleting old claim channel {cid}: {e}")

        sync_claim_channels_across_aliases(gw.get("message_id") or key.split("_")[-1], [], gw)
        db.save_data()
        return deleted

    async def handle_reroll_claim_tickets(
        self,
        guild: discord.Guild,
        key: str,
        gw: dict,
        new_winners: list,
    ):
        """Deletes old winner claim tickets and creates fresh ones for rerolled winners."""
        deleted_count = await self.delete_winner_claim_tickets(
            guild,
            key,
            gw,
            reason="Giveaway rerolled — replacing previous winner claim channels",
        )
        created_channels = await self.create_winner_claim_tickets(
            guild,
            key,
            gw,
            new_winners,
            is_reroll=True,
        )
        return deleted_count, created_channels

    # ─────────────────────────────────────────────────────────────
    # Slash Commands Group (/giveaway ...)
    # ─────────────────────────────────────────────────────────────

    giveaway_group = app_commands.Group(name="giveaway", description="Friday Giveaway system commands")

    @giveaway_group.command(name="setup", description="Configure Friday Giveaway channels (Broadcast, Approvals, Logs)")
    @app_commands.default_permissions(manage_guild=True)
    async def setup_cmd(self, interaction: discord.Interaction):
        """Interactive setup wizard for giveaway channels — slash command only, no prefix."""
        if not interaction.user.guild_permissions.manage_guild and not interaction.user.guild_permissions.administrator and interaction.user.id != interaction.guild.owner_id:
            await interaction.response.send_message("🛡️ Only server administrators can configure the giveaway system.", ephemeral=True)
            return

        embed = discord.Embed(
            title="◈ Friday Giveaway Engine • Setup Wizard ◈",
            description=(
                "Friday needs **3 channels** to run giveaways:\n\n"
                "📢 **Broadcast** — public, members enter giveaways here\n"
                "🛡️ **Approvals** — private, staff review member requests\n"
                "📜 **Logs** — private, records all winners & rerolls\n\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "Choose below — Friday can **auto-create** them, or you can **link** existing ones."
            ),
            color=discord.Color.from_rgb(99, 102, 241)
        )
        await interaction.response.send_message(embed=embed, view=SetupWizardView(), ephemeral=True)

    @giveaway_group.command(name="create", description="Create a new giveaway (Instant for Staff, Approval Queue for Members)")
    @app_commands.describe(
        prize="The item, role, or gift to give away",
        duration="Duration of the giveaway (e.g. 10m, 1h, 2d, 1w)",
        winners="Number of winners to pick (default: 1)",
        description="Optional detailed description or rules"
    )
    async def create(
        self,
        interaction: discord.Interaction,
        prize: str,
        duration: str,
        winners: Optional[int] = 1,
        description: Optional[str] = None
    ):
        """Creates a giveaway. Admins launch instantly; regular members submit for staff approval."""
        guild = interaction.guild
        if not guild:
            await interaction.response.send_message("This command can only be used inside a server.", ephemeral=True)
            return

        # Immediate acknowledgment so Discord NEVER times out ("The application did not respond")
        if not interaction.response.is_done():
            try:
                await interaction.response.defer(ephemeral=True)
            except Exception as e:
                print(f"[Giveaways] Defer warning in gcreate: {e}", flush=True)

        async def reply(**kwargs):
            kwargs.setdefault("ephemeral", True)
            try:
                if interaction.response.is_done():
                    return await interaction.followup.send(**kwargs)
                else:
                    return await interaction.response.send_message(**kwargs)
            except Exception as e:
                print(f"[Giveaways] Failed to send interaction reply in gcreate: {e}", flush=True)

        try:
            # ── 1. First-Time Setup Guard ──
            if not is_giveaway_configured(guild.id, guild):
                is_admin = interaction.user.guild_permissions.manage_guild or interaction.user.guild_permissions.administrator or interaction.user.id == guild.owner_id
                if is_admin:
                    embed = discord.Embed(
                        title="⚠️ Giveaway System Not Configured Yet!",
                        description=(
                            "Before launching giveaways, Friday needs to know where to:\n"
                            "1. 📢 **Broadcast** public giveaways\n"
                            "2. 🛡️ **Approve** member-submitted giveaways\n"
                            "3. 📜 **Log** winner draws and rerolls\n\n"
                            "Please click the button below or run `/gsetup` to start the quick interactive setup wizard!"
                        ),
                        color=discord.Color.gold()
                    )
                    await reply(embed=embed, view=LaunchSetupButtonView())
                else:
                    await reply(
                        content="⚠️ The giveaway system has not been configured by server administrators yet. Please ask a server admin to run `/gsetup`!"
                    )
                return

            # ── 2. Validate Duration & Winners ──
            duration_sec = parse_duration(duration)
            if not duration_sec or duration_sec < 10:
                await reply(
                    content="❌ Invalid duration format! Please use formats like `10m`, `1h`, `2d`, `1w`, or `1h 30m` (minimum 10 seconds)."
                )
                return

            winners_count = max(1, min(winners or 1, 25))
            cfg = get_giveaway_config(guild.id)
            gw_cid = cfg.get("giveaway_channel")
            target_channel = await resolve_channel(
                guild, self.bot, gw_cid,
                ("giveaways", "giveaway", "gw", "announcements", "gw-announcements", "giveaway-announcements")
            )

            if not target_channel:
                await reply(
                    content="❌ Giveaway broadcast channel is not configured or not found. An administrator must run `/gsetup` or configure it in the dashboard!"
                )
                return

            if not gw_cid:
                cfg["giveaway_channel"] = str(target_channel.id)
                db.giveaways_config[str(guild.id)] = cfg
                if hasattr(db, "data") and isinstance(db.data, dict):
                    db.data.setdefault("giveaways_config", {})[str(guild.id)] = cfg
                db.save_data()

            user = interaction.user
            member = user if isinstance(user, discord.Member) else (guild.get_member(user.id) or user)
            is_admin_or_owner = False
            if isinstance(member, discord.Member):
                is_admin_or_owner = (
                    member.guild_permissions.manage_guild or
                    member.guild_permissions.administrator or
                    member.id == guild.owner_id
                )
            elif user.id == guild.owner_id:
                is_admin_or_owner = True

            # ── 3. Branch: Regular Member Submission (Approval Queue) ──
            if not is_admin_or_owner:
                app_ch_id = cfg.get("approval_channel")
                app_ch = await resolve_channel(
                    guild, self.bot, app_ch_id,
                    ("giveaway-approvals", "giveaways-approvals", "giveaway-approval", "gw-approvals", "approvals", "staff", "staff-chat")
                )
                if not app_ch:
                    log_ch_id = cfg.get("log_channel")
                    app_ch = await resolve_channel(guild, self.bot, log_ch_id) or guild.system_channel or target_channel

                if not app_ch:
                    await reply(
                        content="❌ Staff approval channel is not configured. Please notify a server administrator."
                    )
                    return

                request_id = str(uuid.uuid4())[:8]
                banner_url = str(cfg.get("default_banner") or "").strip()

                req_data = {
                    "request_id": request_id,
                    "sponsor_id": interaction.user.id,
                    "guild_id": guild.id,
                    "prize": prize,
                    "duration_seconds": duration_sec,
                    "duration_str": duration,
                    "winners_count": winners_count,
                    "description": description or "",
                    "image_url": banner_url,
                    "header_emoji": cfg.get("emoji_header") or "🎉",
                    "status": "pending",
                    "submitted_at": time.time()
                }
                db.giveaways[f"req_{request_id}"] = req_data
                db.save_data()

                # Post approval card in #giveaway-approvals (staff-only review embed, no standalone banner file attachment)
                default_app_title = "📝 New Member Giveaway Request"
                default_app_desc = (
                    f"A member has requested to host a giveaway!\n\n"
                    f"**Prize:** {prize}\n"
                    f"**Sponsor:** {interaction.user.mention} (`{interaction.user.name}`)\n"
                    f"**Duration:** `{format_duration(duration_sec)}`\n"
                    f"**Winners:** `{winners_count}`\n"
                    f"**Description:** {description or '*None provided*'}"
                )
                raw_app_title = cfg.get("req_approval_title") or default_app_title
                raw_app_desc = cfg.get("req_approval_message") or default_app_desc
                formatted_app_desc = (
                    str(raw_app_desc)
                    .replace("{prize}", prize)
                    .replace("{user}", interaction.user.mention)
                    .replace("{sponsor}", interaction.user.mention)
                    .replace("{duration}", format_duration(duration_sec))
                    .replace("{winners}", str(winners_count))
                    .replace("{description}", description or "None")
                    .replace("{server}", guild.name)
                )
                app_embed = discord.Embed(
                    title=str(raw_app_title).replace("{prize}", prize),
                    description=formatted_app_desc,
                    color=discord.Color.from_rgb(245, 158, 11), # Amber
                    timestamp=datetime.now(timezone.utc)
                )
                if guild.icon:
                    app_embed.set_thumbnail(url=guild.icon.url)
                app_embed.set_footer(text=f"Request ID: {request_id}")
                view = GiveawayApprovalView(request_id=request_id)

                send_kwargs = {"embed": app_embed, "view": view}

                app_posted = False
                try:
                    await app_ch.send(**send_kwargs)
                    app_posted = True
                except discord.Forbidden as e:
                    print(f"[Giveaways] Missing permissions in approval channel {getattr(app_ch, 'name', app_ch)}: {e}", flush=True)
                    if target_channel and getattr(target_channel, "id", None) != getattr(app_ch, "id", None):
                        try:
                            await target_channel.send(**send_kwargs)
                            app_posted = True
                            app_ch = target_channel
                        except Exception as e2:
                            print(f"[Giveaways] Fallback send to target_channel failed: {e2}", flush=True)
                except Exception as e:
                    print(f"[Giveaways] Error posting approval card: {e}", flush=True)

                if not app_posted:
                    await reply(
                        content="❌ Could not submit giveaway request: Friday lacks permissions to post in the staff approval channel. Please ask staff to grant Friday **Send Messages** and **Embed Links** permissions."
                    )
                    return

                default_sub = f"✅ Your giveaway request for **{prize}** has been submitted for staff approval in {app_ch.mention}! You'll be notified once reviewed."
                raw_sub = cfg.get("req_submitted_message") or default_sub
                sub_msg = (
                    str(raw_sub)
                    .replace("{prize}", prize)
                    .replace("{user}", interaction.user.mention)
                    .replace("{channel}", app_ch.mention)
                    .replace("{server}", guild.name)
                )
                await reply(content=sub_msg)
                return

            # ── 4. Branch: Administrator Direct Launch ──
            cfg = get_giveaway_config(guild.id)
            emoji_prize = cfg.get("emoji_prize", "🎁")
            emoji_host = cfg.get("emoji_host", "👑")
            emoji_winners = cfg.get("emoji_winners", "🏆")
            emoji_entries = cfg.get("emoji_entries", "🎟️")
            emoji_ends = cfg.get("emoji_ends", "⏳")

            now = time.time()
            end_time = now + duration_sec
            end_timestamp = int(end_time)
            image_url = cfg.get("default_banner")
            final_banner_url, banner_file = resolve_giveaway_banner_file(image_url)

            dot = resolve_safe_emoji(self.bot, cfg.get("emoji_bullet"), fallback="•")
            desc_body = (
                f"{dot} **Winners:** {winners_count}\n"
                f"{dot} **Ends In:** <t:{end_timestamp}:R> (<t:{end_timestamp}:f>)\n"
                f"{dot} **Hosted By:** {interaction.user.mention}\n\n"
                f"{dot} {description or 'Click the button below to participate!'}"
            )

            embed_color_hex = cfg.get("embed_color", "#5865F2")
            embed_color = parse_hex_color(embed_color_hex, default=0x5865F2)

            embed = discord.Embed(
                title=f"{emoji_prize} {prize} {emoji_prize}",
                description=desc_body,
                color=embed_color,
                timestamp=datetime.fromtimestamp(end_time, timezone.utc)
            )
            if guild.icon:
                embed.set_thumbnail(url=guild.icon.url)
            if final_banner_url:
                embed.set_image(url=final_banner_url)

            custom_id = generate_giveaway_id()
            ends_date_str = datetime.fromtimestamp(end_time, timezone.utc).strftime("%m/%d/%y")
            embed.set_footer(text=f"🆔 ID: {custom_id} • Ends • {ends_date_str}", icon_url=guild.icon.url if guild.icon else None)

            # Temporary key before message is sent
            temp_id = str(uuid.uuid4())[:8]
            temp_key = f"{guild.id}_{temp_id}"
            entry_method = str(cfg.get("entry_method", "button")).lower()
            if entry_method != "reaction":
                entry_method = "button"
            emoji_parts = cfg.get("emoji_participants", "👥")
            view = GiveawayEnterView(giveaway_key=temp_key, entry_count=0, emoji=emoji_prize, emoji_participants=emoji_parts) if entry_method == "button" else None

            emoji_header = resolve_safe_emoji(self.bot, cfg.get("emoji_header"), fallback="🎉")
            send_kwargs = {"content": f"{emoji_header} **New Giveaway** {emoji_header}", "embed": embed}
            if banner_file:
                send_kwargs["file"] = banner_file
            if view:
                send_kwargs["view"] = view
            gw_msg = await target_channel.send(**send_kwargs)

            # Only add reaction if entry_method is 'reaction'
            if entry_method == "reaction":
                try:
                    if emoji_prize.startswith("<") and emoji_prize.endswith(">"):
                        m = re.search(r":(\d+)>$", emoji_prize)
                        if m:
                            rx = self.bot.get_emoji(int(m.group(1)))
                            if rx:
                                await gw_msg.add_reaction(rx)
                            else:
                                await gw_msg.add_reaction("🎁")
                        else:
                            await gw_msg.add_reaction("🎁")
                    else:
                        await gw_msg.add_reaction(emoji_prize)
                except Exception:
                    try:
                        await gw_msg.add_reaction("🎁")
                    except Exception:
                        pass

            real_key = f"{guild.id}_{gw_msg.id}"
            if entry_method == "button":
                real_view = GiveawayEnterView(giveaway_key=real_key, entry_count=0, emoji=emoji_prize, emoji_participants=emoji_parts)
                await gw_msg.edit(view=real_view)

            # Save giveaway
            gw_data = {
                "message_id": gw_msg.id,
                "giveaway_id": custom_id,
                "custom_id": custom_id,
                "channel_id": target_channel.id,
                "guild_id": guild.id,
                "prize": prize,
                "host_id": interaction.user.id,
                "sponsor_id": interaction.user.id,
                "winners_count": winners_count,
                "created_at": now,
                "end_time": end_time,
                "status": "active",
                "entries": [],
                "winners": [],
                "description": description or "",
                "image_url": gw_msg.attachments[0].url if gw_msg.attachments else (final_banner_url or image_url or ""),
                "embed_color": embed_color_hex
            }
            db.giveaways[real_key] = gw_data
            db.save_data()

            # Log event in #giveaway-logs
            try:
                log_channel = await resolve_giveaway_log_channel(self.bot, guild, cfg)
                if log_channel:
                    default_log_title = "📜 Giveaway Created"
                    default_log_desc = (
                        f"**Giveaway ID:** `{custom_id}`\n"
                        f"**Prize:** {prize}\n"
                        f"**Channel:** {target_channel.mention}\n"
                        f"**Sponsored by:** {interaction.user.mention}\n"
                        f"**Winners Count:** {winners_count}\n"
                        f"**Duration:** {format_duration(duration_sec)}\n"
                        f"**Entry Method:** {entry_method.title()}\n"
                        f"**Message Link:** [Jump to Giveaway]({gw_msg.jump_url})"
                    )
                    raw_log_title = cfg.get("log_created_title") or default_log_title
                    raw_log_desc = cfg.get("log_created_message") or default_log_desc
                    formatted_log_desc = (
                        raw_log_desc
                        .replace("{giveaway_id}", custom_id)
                        .replace("{id}", custom_id)
                        .replace("{prize}", prize)
                        .replace("{channel}", target_channel.mention)
                        .replace("{host}", interaction.user.mention)
                        .replace("{winners}", str(winners_count))
                        .replace("{duration}", format_duration(duration_sec))
                        .replace("{entry_method}", entry_method.title())
                        .replace("{server}", guild.name)
                        .replace("{link}", gw_msg.jump_url)
                    )
                    if custom_id not in formatted_log_desc:
                        formatted_log_desc = f"**Giveaway ID:** `{custom_id}`\n" + formatted_log_desc
                    log_embed = discord.Embed(
                        title=raw_log_title.replace("{prize}", prize),
                        description=formatted_log_desc,
                        color=discord.Color.blue(),
                        timestamp=datetime.now(timezone.utc)
                    )
                    thumb_url = final_banner_url if (final_banner_url and not final_banner_url.startswith("attachment://")) else (guild.icon.url if guild.icon else None)
                    if thumb_url:
                        log_embed.set_thumbnail(url=thumb_url)
                    if guild.icon:
                        log_embed.set_footer(text="Friday Giveaway Engine • Audit Log", icon_url=guild.icon.url)
                    await log_channel.send(embed=log_embed)
            except Exception as e:
                print(f"[Giveaways] Error logging giveaway creation: {e}")

            await reply(
                content=f"🎉 Giveaway `[{custom_id}]` for **{prize}** created successfully in {target_channel.mention}!\n[Click here to view]({gw_msg.jump_url})"
            )
        except Exception as e:
            import traceback
            print(f"[Giveaways] Unexpected error in gcreate: {e}", flush=True)
            traceback.print_exc()
            await reply(content=f"❌ Failed to process giveaway: `{e}`")

    @giveaway_group.command(name="end", description="End an active giveaway early and pick winners immediately")
    @app_commands.describe(giveaway="Select or enter the Giveaway ID, Message ID, or prize")
    @app_commands.default_permissions(manage_guild=True)
    async def end_giveaway(self, interaction: discord.Interaction, giveaway: str):
        """Immediately ends an active giveaway and draws winners."""
        if not interaction.user.guild_permissions.manage_guild and not interaction.user.guild_permissions.administrator and interaction.user.id != interaction.guild.owner_id:
            await interaction.response.send_message("🛡️ Only server staff can end giveaways.", ephemeral=True)
            return

        key, gw = resolve_giveaway(interaction.guild_id, giveaway)
        if not gw or gw.get("status") != "active":
            await interaction.response.send_message(f"❌ Active giveaway `{giveaway}` was not found.", ephemeral=True)
            return

        if not interaction.response.is_done():
            try:
                await interaction.response.defer(ephemeral=True)
            except Exception:
                pass

        await self.conclude_giveaway(key, gw)
        gw_id = str(gw.get("giveaway_id") or gw.get("custom_id") or f"GW-{str(gw.get('message_id', ''))[-4:]}")
        await interaction.followup.send(f"✅ Successfully ended giveaway `[{gw_id}]` for **{gw.get('prize')}** early!", ephemeral=True)

    @end_giveaway.autocomplete("giveaway")
    async def end_autocomplete(self, interaction: discord.Interaction, current: str) -> List[app_commands.Choice[str]]:
        return await active_giveaway_autocomplete(interaction, current)

    @giveaway_group.command(name="reroll", description="Reroll new winner(s) for an ended giveaway")
    @app_commands.describe(
        giveaway="Select or enter the Giveaway ID, Message ID, or prize",
        winners="Number of new winners to pick (default: 1)"
    )
    @app_commands.default_permissions(manage_guild=True)
    async def reroll_giveaway(self, interaction: discord.Interaction, giveaway: str, winners: Optional[int] = 1):
        """Rerolls winners from the entry pool of an ended giveaway."""
        if not interaction.user.guild_permissions.manage_guild and not interaction.user.guild_permissions.administrator and interaction.user.id != interaction.guild.owner_id:
            await interaction.response.send_message("🛡️ Only server staff can reroll giveaways.", ephemeral=True)
            return

        key, gw = resolve_giveaway(interaction.guild_id, giveaway)
        if not gw:
            await interaction.response.send_message(f"❌ Giveaway `{giveaway}` was not found.", ephemeral=True)
            return

        entries = gw.get("entries", [])
        if not entries:
            await interaction.response.send_message("❌ This giveaway has 0 entries, so it cannot be rerolled.", ephemeral=True)
            return

        if not interaction.response.is_done():
            try:
                await interaction.response.defer(ephemeral=True)
            except Exception:
                pass

        clean_id = str(gw.get("message_id") or key.split("_")[-1])
        gw_id = str(gw.get("giveaway_id") or gw.get("custom_id") or f"GW-{clean_id[-4:]}")
        count = max(1, min(winners or 1, len(entries)))
        new_winners = random.sample(entries, k=count)
        gw["winners"] = new_winners
        db.save_data()

        channel = await resolve_channel(interaction.guild, self.bot, gw.get("channel_id"), ("giveaways", "giveaway", "gw", "announcements"))
        prize = gw.get("prize", "the prize")

        if channel:
            mentions_str = " ".join(f"<@{w}>" for w in new_winners)
            jump_url = f"https://discord.com/channels/{interaction.guild_id}/{channel.id}/{clean_id}"
            
            cfg = get_giveaway_config(interaction.guild_id)
            reroll_title = cfg.get("reroll_title") or "🎲 GIVEAWAY REROLLED! 🎲"
            emoji_prize = cfg.get("emoji_prize", "🎁")
            emoji_winners = cfg.get("emoji_winners", "🏆")
            default_reroll_msg = (
                f"> 🥳 New winner selected! Congratulations {{winners}}! You won **{{prize}}**! {emoji_prize}\n\n"
                "🔗 **Jump to Giveaway:** {link}"
            )
            raw_reroll_msg = cfg.get("reroll_message") or default_reroll_msg
            
            formatted_reroll = raw_reroll_msg.replace("{winners}", mentions_str)\
                                             .replace("{winner}", mentions_str)\
                                             .replace("{prize}", prize)\
                                             .replace("{host}", interaction.user.mention)\
                                             .replace("{link}", jump_url)\
                                             .replace("{entries}", str(len(entries)))
            
            embed = discord.Embed(
                title=reroll_title,
                description=formatted_reroll,
                color=discord.Color.from_rgb(245, 158, 11),
                timestamp=datetime.now(timezone.utc)
            )
            embed.add_field(name=f"{emoji_prize} Prize", value=f"**{prize}**", inline=True)
            embed.add_field(name="🎲 Rerolled By", value=interaction.user.mention, inline=True)
            embed.add_field(name=f"{emoji_winners} New Winner(s)", value=mentions_str, inline=True)
            embed.set_footer(text=f"🆔 ID: {gw_id} • Friday Giveaway Engine • Reroll", icon_url=interaction.guild.icon.url if interaction.guild.icon else None)
            
            view = discord.ui.View()
            view.add_item(discord.ui.Button(label="View Giveaway Message", url=jump_url, emoji="🔗", style=discord.ButtonStyle.link))
            
            default_reroll_ping = f"🎲 **Giveaway Rerolled!** Congratulations {mentions_str}!"
            raw_reroll_ping = cfg.get("reroll_ping") or default_reroll_ping
            ping_content = raw_reroll_ping.replace("{winners}", mentions_str)\
                                          .replace("{winner}", mentions_str)\
                                          .replace("{prize}", prize)\
                                          .replace("{emoji_prize}", emoji_prize)
            await channel.send(content=ping_content, embed=embed, view=view)

        # Delete previous winner claim ticket channels & create fresh ones for rerolled winners
        deleted_tickets = 0
        created_tickets = []
        try:
            deleted_tickets, created_tickets = await self.handle_reroll_claim_tickets(interaction.guild, key, gw, new_winners)
        except Exception as e:
            print(f"[Giveaways] Error replacing claim tickets on reroll: {e}")

        # Log reroll to #giveaway-logs
        try:
            cfg = get_giveaway_config(interaction.guild_id)
            log_channel = await resolve_giveaway_log_channel(self.bot, interaction.guild, cfg)
            if log_channel:
                default_reroll_log_title = "🎲 Giveaway Rerolled"
                default_reroll_log_desc = (
                    f"**Giveaway ID:** `{gw_id}`\n"
                    f"**Prize:** {prize}\n"
                    f"**New Winner(s):** {mentions_str}\n"
                    f"**Channel:** {channel.mention if channel else 'Unknown'}\n"
                    f"**Rerolled by:** {interaction.user.mention}"
                )
                raw_reroll_log_title = cfg.get("log_reroll_title") or default_reroll_log_title
                raw_reroll_log_desc = cfg.get("log_reroll_message") or default_reroll_log_desc
                formatted_log = (
                    raw_reroll_log_desc
                    .replace("{giveaway_id}", gw_id)
                    .replace("{id}", gw_id)
                    .replace("{prize}", prize)
                    .replace("{winners}", mentions_str)
                    .replace("{channel}", channel.mention if channel else 'Unknown')
                    .replace("{staff}", interaction.user.mention)
                    .replace("{server}", interaction.guild.name)
                    .replace("{link}", jump_url if channel else "")
                )
                if gw_id not in formatted_log:
                    formatted_log = f"**Giveaway ID:** `{gw_id}`\n" + formatted_log
                if created_tickets or deleted_tickets:
                    t_note = f"\n**Claim Tickets:** Deleted `{deleted_tickets}` old ticket(s)"
                    if created_tickets:
                        t_note += f" • Created: " + ", ".join(ch.mention for ch in created_tickets)
                    formatted_log += t_note
                log_embed = discord.Embed(
                    title=raw_reroll_log_title.replace("{prize}", prize),
                    description=formatted_log,
                    color=discord.Color.from_rgb(245, 158, 11),
                    timestamp=datetime.now(timezone.utc)
                )
                if interaction.guild.icon:
                    log_embed.set_footer(text="Friday Giveaway Engine • Audit Log", icon_url=interaction.guild.icon.url)
                await log_channel.send(embed=log_embed)
        except Exception as e:
            print(f"[Giveaways] Failed to send reroll log: {e}")

        ticket_summary = ""
        if created_tickets:
            ticket_summary = f"\n🎟️ Created {len(created_tickets)} new claim ticket(s) (deleted {deleted_tickets} old)."
        elif deleted_tickets:
            ticket_summary = f"\n🗑️ Deleted {deleted_tickets} previous claim ticket(s)."

        if interaction.response.is_done():
            await interaction.followup.send(f"✅ Rerolled {count} new winner(s) for giveaway `[{gw_id}]` (**{prize}**)!{ticket_summary}", ephemeral=True)
        else:
            await interaction.response.send_message(f"✅ Rerolled {count} new winner(s) for giveaway `[{gw_id}]` (**{prize}**)!{ticket_summary}", ephemeral=True)

    @reroll_giveaway.autocomplete("giveaway")
    async def reroll_autocomplete(self, interaction: discord.Interaction, current: str) -> List[app_commands.Choice[str]]:
        return await ended_giveaway_autocomplete(interaction, current)

    @giveaway_group.command(name="cancel", description="Cancel an active giveaway without picking winners")
    @app_commands.describe(giveaway="Select or enter the Giveaway ID, Message ID, or prize")
    @app_commands.default_permissions(manage_guild=True)
    async def cancel_giveaway(self, interaction: discord.Interaction, giveaway: str):
        """Cancels an active giveaway without drawing any winners."""
        if not interaction.user.guild_permissions.manage_guild and not interaction.user.guild_permissions.administrator and interaction.user.id != interaction.guild.owner_id:
            await interaction.response.send_message("🛡️ Only server staff can cancel giveaways.", ephemeral=True)
            return

        key, gw = resolve_giveaway(interaction.guild_id, giveaway)
        if not gw or gw.get("status") != "active":
            await interaction.response.send_message(f"❌ Active giveaway `{giveaway}` was not found.", ephemeral=True)
            return

        if not interaction.response.is_done():
            try:
                await interaction.response.defer(ephemeral=True)
            except Exception:
                pass

        clean_id = str(gw.get("message_id") or key.split("_")[-1])
        gw_id = str(gw.get("giveaway_id") or gw.get("custom_id") or f"GW-{clean_id[-4:]}")
        gw["status"] = "cancelled"
        gw["cancelled"] = True
        db.save_data()

        channel = await resolve_channel(interaction.guild, self.bot, gw.get("channel_id"), ("giveaways", "giveaway", "gw", "announcements"))
        if channel:
            try:
                msg = await channel.fetch_message(int(clean_id))
                if msg:
                    embed = msg.embeds[0]
                    embed.title = f"❌ GIVEAWAY CANCELLED: {gw.get('prize')} ❌"
                    embed.color = discord.Color.red()
                    embed.set_footer(text=f"🆔 ID: {gw_id} • Cancelled by {interaction.user.display_name}")
                    disabled_view = GiveawayEnterView(giveaway_key=key, entry_count=len(gw.get("entries", [])), disabled=True)
                    await msg.edit(embed=embed, view=disabled_view)
            except Exception:
                pass

        # Log cancellation to #giveaway-logs
        try:
            cfg = get_giveaway_config(interaction.guild_id)
            log_channel = await resolve_giveaway_log_channel(self.bot, interaction.guild, cfg)
            if log_channel:
                log_embed = discord.Embed(
                    title="🛑 Giveaway Cancelled",
                    description=(
                        f"**Giveaway ID:** `{gw_id}`\n"
                        f"**Prize:** {gw.get('prize')}\n"
                        f"**Channel:** {channel.mention if channel else 'Unknown'}\n"
                        f"**Cancelled by:** {interaction.user.mention}"
                    ),
                    color=discord.Color.red(),
                    timestamp=datetime.now(timezone.utc)
                )
                if interaction.guild.icon:
                    log_embed.set_footer(text="Friday Giveaway Engine • Audit Log", icon_url=interaction.guild.icon.url)
                await log_channel.send(embed=log_embed)
        except Exception as e:
            print(f"[Giveaways] Failed to send cancel log: {e}")

        if interaction.response.is_done():
            await interaction.followup.send(f"❌ Successfully cancelled giveaway `[{gw_id}]` for **{gw.get('prize')}**.", ephemeral=True)
        else:
            await interaction.response.send_message(f"❌ Successfully cancelled giveaway `[{gw_id}]` for **{gw.get('prize')}**.", ephemeral=True)

    @cancel_giveaway.autocomplete("giveaway")
    async def cancel_autocomplete(self, interaction: discord.Interaction, current: str) -> List[app_commands.Choice[str]]:
        return await active_giveaway_autocomplete(interaction, current)

    @giveaway_group.command(name="list", description="List all active giveaways running in this server")
    async def list_giveaways(self, interaction: discord.Interaction):
        """Displays all running giveaways in the guild."""
        gid = interaction.guild_id
        active = []
        giveaways_dict = getattr(db, "giveaways", {})

        for key, gw in giveaways_dict.items():
            if isinstance(gw, dict) and gw.get("guild_id") == gid and gw.get("status") == "active":
                active.append(gw)

        if not active:
            await interaction.response.send_message("🎁 No active giveaways are currently running in this server.", ephemeral=True)
            return

        embed = discord.Embed(
            title=f"🎁 Active Giveaways in {interaction.guild.name}",
            color=discord.Color.from_rgb(88, 101, 242),
            timestamp=datetime.now(timezone.utc)
        )

        cfg = get_giveaway_config(interaction.guild_id)
        dot = resolve_safe_emoji(self.bot, cfg.get("emoji_bullet"), fallback="•")

        for gw in active[:15]:
            end_ts = int(gw.get("end_time", time.time()))
            entries_count = len(gw.get("entries", []))
            ch_id = gw.get("channel_id")
            msg_id = gw.get("message_id")
            gw_id = str(gw.get("giveaway_id") or gw.get("custom_id") or f"GW-{str(msg_id)[-4:]}")
            link = f"https://discord.com/channels/{gid}/{ch_id}/{msg_id}"
            embed.add_field(
                name=f"🎉 {gw.get('prize')} [{gw_id}]",
                value=(
                    f"{dot} **ID:** `{gw_id}`\n"
                    f"{dot} **Channel:** <#{ch_id}>\n"
                    f"{dot} **Winners:** {gw.get('winners_count', 1)}\n"
                    f"{dot} **Entries:** {entries_count}\n"
                    f"{dot} **Ends:** <t:{end_ts}:R>\n"
                    f"{dot} [Jump to Giveaway]({link})"
                ),
                inline=False
            )

        embed.set_footer(text=f"Total Active Giveaways: {len(active)}")
        await interaction.response.send_message(embed=embed, ephemeral=True)


async def setup(bot: commands.Bot):
    await bot.add_cog(Giveaways(bot))

