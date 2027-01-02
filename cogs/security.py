import discord
from discord.ext import commands
from discord import app_commands
import asyncio
import time
import datetime
import re
import copy
import difflib
from collections import deque
from typing import Optional
from database import db
import live_monitor
try:
    import case_store
except Exception as _cs_err:
    print(f"⚠️ [Security] case_store unavailable; automated cases won't be logged: {_cs_err}")
    case_store = None

CHANNELS_TO_CHECK = [
    "audit-deleted",
    "audit-edits",
    "audit-banned",
    "audit-timeouts",
    "audit-whitelisted",
    "audit-antinuke",
    "audit-abuse",
    "audit-antiraid",
    "audit-antispam",
    "audit-roles",
    "audit-channels",
    "audit-voice",
    "audit-members",
    "audit-server"
]

DEFAULT_SECURITY_CONFIG = {
    "limits": {
        "ban": {"limit": 5, "punishment": "ban", "enabled": True},
        "kick": {"limit": 3, "punishment": "kick", "enabled": True},
        "role_create": {"limit": 1, "punishment": "ban", "enabled": True},
        "role_delete": {"limit": 1, "punishment": "ban", "enabled": True},
        "channel_create": {"limit": 1, "punishment": "ban", "enabled": True},
        "channel_delete": {"limit": 1, "punishment": "ban", "enabled": True},
        "mention": {"limit": 5, "punishment": "timeout", "enabled": True}
    },
    "instant": {
        "bot_add": {"punishment": "kick", "enabled": True},
        "prune": {"punishment": "ban", "enabled": True},
        "dangerous_perms": {"punishment": "strip_roles", "enabled": True},
        "dangerous_role_add": {"punishment": "strip_roles", "enabled": True},
        "vanity_change": {"punishment": "ban", "enabled": False},
        "server_rename": {"punishment": "kick", "enabled": True},
        "server_icon": {"punishment": "kick", "enabled": True},
        "role_rename": {"punishment": "kick", "enabled": False},
        "channel_rename": {"punishment": "kick", "enabled": False},
        "emoji_delete": {"punishment": "kick", "enabled": False},
        "emoji_rename": {"punishment": "kick", "enabled": False},
        "invite_delete": {"punishment": "kick", "enabled": False}
    },
    "detect": {
        "invite_link": {"enabled": True},
        "anti_link": {"enabled": True, "allow_gifs": True},
        "anti_gif": {"enabled": False},
        "ghost_ping": {"enabled": True}
    },
    "antiraid": {
        "enabled": True,
        "join_threshold": 5,
        "time_window": 10,
        "action": "lockdown",
        "join_gate_enabled": False,
        "min_account_age_hours": 24
    },
    "antispam": {
        "enabled": True,
        "rate_limit": 5,
        "time_window": 4,
        "burst_limit": 4,
        "burst_window": 2,
        "duplicate_limit": 3,
        "newline_limit": 4,
        "action": "timeout",
        "heat_enabled": True,
        "heat_threshold": 10.0,
        "heat_decay_per_sec": 1.2
    }
}

class AntiPurgeDecisionView(discord.ui.View):
    """Persistent owner decision buttons when a verified bot or non-whitelisted member purges >= 100 messages.
    Clicks are handled dynamically in Security.on_interaction so buttons survive VM restarts forever."""
    def __init__(self, cog, guild_id: int, culprit_id: int, culprit_name: str, count: int):
        super().__init__(timeout=None)
        self.cog = cog
        self.guild_id = int(guild_id)
        self.culprit_id = int(culprit_id)
        self.culprit_name = culprit_name
        self.count = count
        self.add_item(discord.ui.Button(
            label="Ban / Take Action", style=discord.ButtonStyle.danger, emoji="🔨",
            custom_id=f"apv:ban:{self.guild_id}:{self.culprit_id}:{self.count}"
        ))
        self.add_item(discord.ui.Button(
            label="Ignore Once", style=discord.ButtonStyle.secondary, emoji="✅",
            custom_id=f"apv:ign:{self.guild_id}:{self.culprit_id}:{self.count}"
        ))
        self.add_item(discord.ui.Button(
            label="Allow Future Purges", style=discord.ButtonStyle.success, emoji="🛡️",
            custom_id=f"apv:wl:{self.guild_id}:{self.culprit_id}:{self.count}"
        ))

class Security(commands.Cog):
    DANGEROUS_PERM_NAMES = (
        "administrator", "manage_guild", "ban_members", "kick_members",
        "manage_roles", "manage_channels", "manage_webhooks",
        "moderate_members", "mention_everyone",
    )

    @classmethod
    def _is_dangerous_role(cls, r) -> bool:
        p = r.permissions
        return any(bool(getattr(p, name, False)) for name in cls.DANGEROUS_PERM_NAMES)

    @classmethod
    def _newly_added_dangerous_perms(cls, before_perms, after_perms) -> list[str]:
        return [
            name for name in cls.DANGEROUS_PERM_NAMES
            if getattr(after_perms, name, False) and not getattr(before_perms, name, False)
        ]

    def __init__(self, bot):
        self.bot = bot
        self.action_tracker = {}
        self.recent_joins = {}      # guild_id -> list of (timestamp, member_id)
        self.message_tracker = {}   # guild_id -> user_id -> list of tuples
        self._counted_event_keys = deque(maxlen=1500)
        self._counted_event_set = set()
        self._raid_lockdown_until = {}  # gid -> monotonic ts
        self._raid_swept_map = {}       # gid -> {raider_id: monotonic_ts} (60s TTL)
        # Pro real-time Anti-Nuke state (Wick/Security-style zero-delay architecture)
        self._audit_locks = {}              # (gid, action) -> asyncio.Lock (coalesces REST calls during bursts)
        self._audit_cache = {}              # (gid, action) -> (monotonic_ts, [entries])
        self._gateway_audit_by_target = {}  # (gid, action, target_id) -> (monotonic_ts, entry)
        self._gateway_audit_recent = {}     # (gid, action) -> deque/list of (monotonic_ts, entry)
        self._burst_tracker = {}            # (gid, action_key) -> list of monotonic timestamps
        self._burst_alerted = {}            # (gid, action_key) -> last_alert_ts
        self._punishing_inflight = set()    # (gid, culprit_id, feature_or_action)
        self._punished_recently = {}        # (gid, culprit_id) -> last_punish_ts
        self._nuke_created_channels = {}    # (gid, culprit_id) -> set of channel_ids created by nuker
        self._nuke_created_roles = {}       # (gid, culprit_id) -> set of role_ids created by nuker
        self._nuke_created_webhooks = {}    # (gid, culprit_id) -> set of webhook_ids created by nuker
        self._recent_deleted_channels = {}  # gid -> {channel_id: (monotonic_ts, channel)}
        self._recent_deleted_roles = {}     # gid -> {role_id: (monotonic_ts, role)}
        self._restored_channel_ids = {}     # gid -> {channel_id: monotonic_ts}
        self._restored_role_ids = {}        # gid -> {role_id: monotonic_ts}
        self._pending_restore_channels = {} # gid -> {channel_id: (channel, culprit)}
        self._pending_restore_roles = {}    # gid -> {role_id: (role, culprit)}
        self._restore_queue_tasks = {}      # (gid, kind) -> asyncio.Task
        self._nuke_deleted_targets = {}     # (gid, kind, culprit_id) -> set of target_ids
        self._cleanup_tasks = {}            # (gid, culprit_id) -> asyncio.Task
        self._role_cleanup_tasks = {}       # (gid, culprit_id) -> asyncio.Task
        self._webhook_cleanup_tasks = {}    # (gid, culprit_id) -> asyncio.Task
        self._restore_log_batch = {}        # (gid, kind) -> [count, task]
        self._perm_alerted = {}             # gid -> last_perm_alert_ts
        self._webhook_alerted = {}          # (gid, culprit_id) -> last_ts
        self._webhook_spam_inflight = set() # (gid, webhook_id) -> active cleanup
        self._last_mention_msg = {}         # (gid, uid) -> (frozenset(mention_ids), norm_text, ts)
        self._purge_counts = {}             # (gid, uid) -> list of (ts, count)
        self._purge_alerted = {}            # (gid, uid) -> last_alert_ts
        self._last_punish_prune = 0.0
        self._releasing_quarantine = {}     # (gid, uid) -> monotonic_ts grace window during authorized release
        # Lightweight decaying Heat Anti-Spam state (auto-pruned, pure arithmetic)
        self._spam_heat = {}                # gid -> {uid: [heat, last_ts]}
        self._heat_panic_trips = {}         # gid -> deque of (ts, uid)
        self._heat_panic_until = {}         # gid -> monotonic_ts
        self._last_heat_prune = 0.0
        self.invite_regex = re.compile(r"(?:https?://)?(?:www\.)?(?:discord\.(?:gg|io|me|li)|discord(?:app)?\.com/invite|dsc\.gg)/[a-zA-Z0-9\-_]+", re.IGNORECASE)
        # Match http(s)/www links, high-signal bare scam TLDs, OR generic TLDs only when a /path follows
        # (prevents false positives on "backup.zip", "clip.mov", "my.work", "ok.top")
        self.link_regex = re.compile(
            r"(?:https?://|www\.)[^\s]+|"
            r"\b[a-zA-Z0-9](?:[a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?\.(?:xyz|gift|gifts|ru|su|tk|ml|ga|cf|gq|loan|pw|ws)(?:/[^\s]*)?\b|"
            r"\b[a-zA-Z0-9](?:[a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?\.(?:top|click|club|site|online|shop|store|bio|work|rest|zip|mov|cc)/[^\s]+",
            re.IGNORECASE
        )

    def get_security_config(self, gid: str):
        """Retrieve guild security config merged with defaults."""
        if gid not in db.security_settings:
            db.security_settings[gid] = copy.deepcopy(DEFAULT_SECURITY_CONFIG)
            db.save_data()
        cfg = db.security_settings[gid]
        for key in ["limits", "instant", "detect", "antiraid", "antispam"]:
            if key not in cfg:
                cfg[key] = copy.deepcopy(DEFAULT_SECURITY_CONFIG[key])
        for section in ("detect", "antiraid", "antispam"):
            if section in cfg and isinstance(cfg[section], dict):
                for sub_k, sub_v in DEFAULT_SECURITY_CONFIG[section].items():
                    if sub_k not in cfg[section]:
                        cfg[section][sub_k] = copy.deepcopy(sub_v)
        return cfg

    def is_whitelisted(self, guild: discord.Guild, member_or_user, feature: str = None) -> bool:
        if not member_or_user: return True
        if member_or_user.id == self.bot.user.id: return True
        if member_or_user.id == guild.owner_id: return True
        gid_str = str(guild.id)
        gid_int = int(guild.id) if str(guild.id).isdigit() else None
        
        # 1. Direct user whitelist (Master / Universal Immunity: covers ALL security, links, gifs, invites, antinuke)
        wl_raw = (db.whitelist.get(gid_str, []) or []) + (db.whitelist.get(gid_int, []) or [] if gid_int else [])
        wl_set = {str(x) for x in wl_raw}
        if str(member_or_user.id) in wl_set:
            return True

        # 2. Feature-specific whitelist (Granular per-action overrides)
        feat_set = set()
        if feature:
            feat_dict = db.feature_whitelists.get(gid_str, {}) or db.feature_whitelists.get(gid_int, {}) or {}
            feat_raw = feat_dict.get(feature, []) or []
            feat_set = {str(x) for x in feat_raw}
            if str(member_or_user.id) in feat_set:
                return True

        # 3. Check role-based whitelisting (if member)
        member = member_or_user if hasattr(member_or_user, "roles") else (guild.get_member(member_or_user.id) if guild else None)
        if member and hasattr(member, "roles"):
            for role in member.roles:
                rid_str = str(role.id)
                if rid_str in wl_set:
                    return True
                if feature and rid_str in feat_set:
                    return True

        # Note: Administrators and higher-role members are NOT automatically immune to anti-nuke or security rules.
        # Only the Server Owner, bot, or explicitly whitelisted users/roles have immunity.
        return False

    def is_gif_url(self, url: str) -> bool:
        """Check if a URL points to a GIF or GIF service (Tenor, Giphy, Gfycat, Discord, Imgur, RedGIFs, etc.)."""
        if not url:
            return False
        # Clean leading/trailing formatting characters like <, >, (, ), commas, dots
        clean = re.sub(r'^[<\(\[\{]+|[>,\)\]\}\.!?:;]+$', '', url.strip()).lower()
        if not clean:
            return False

        # 1. Major GIF platforms and services (including subdomains and shortlinks)
        gif_hosts = (
            "tenor.com", "tenor.co", "giphy.com", "gph.is", "gfycat.com", "redgifs.com",
            "imgur.com", "kliph.com", "wifflegif.com", "gifs.com", "makeagif.com", "gifbin.com"
        )
        if any(h in clean for h in gif_hosts):
            return True

        # 2. Discord CDN, media, and external image proxy GIF assets
        if any(h in clean for h in ("cdn.discordapp.com", "media.discordapp.net", "images-ext-1.discordapp.net", "images-ext-2.discordapp.net")):
            if any(ext in clean for ext in (".gif", ".gifv", "/emojis/", "/stickers/")):
                return True

        # 3. Direct .gif or .gifv extensions anywhere in the URL (with optional query parameters or hashes)
        if re.search(r'\.(?:gif|gifv)(?:[?&#/].*)?$', clean, re.IGNORECASE) or re.search(r'\.(?:gif|gifv)\b', clean, re.IGNORECASE):
            return True

        # 4. URL path slugs containing GIF identifiers (e.g., /gifs/, /gif/, -gif-, _gif_)
        if re.search(r'(?:/gif/|/gifs/|/gifv/|-gif-|_gif_)', clean, re.IGNORECASE):
            return True

        return False

    def is_gif_attachment(self, attachment: discord.Attachment) -> bool:
        """Check if an attachment is an animated GIF."""
        if not attachment:
            return False
        ct = (attachment.content_type or "").lower()
        fn = (attachment.filename or "").lower()
        return "image/gif" in ct or fn.endswith((".gif", ".gifv"))

    def has_gif_content(self, message: discord.Message) -> bool:
        """Return True if the message contains any GIF link, GIF attachment, or GIF embed."""
        for att in getattr(message, "attachments", []):
            if self.is_gif_attachment(att):
                return True
        for raw_link in self.link_regex.findall(getattr(message, "content", "")):
            if self.is_gif_url(raw_link):
                return True
        for emb in getattr(message, "embeds", []):
            if getattr(emb, "type", "") == "gifv":
                return True
            p_name = getattr(getattr(emb, "provider", None), "name", "")
            if p_name and p_name.lower() in ("tenor", "giphy", "imgur", "redgifs", "gfycat"):
                return True
            if emb.url and self.is_gif_url(emb.url):
                return True
            if emb.image and emb.image.url and self.is_gif_url(emb.image.url):
                return True
            if emb.video and emb.video.url and (self.is_gif_url(emb.video.url) or (p_name and p_name.lower() in ("tenor", "giphy"))):
                return True
            if emb.thumbnail and emb.thumbnail.url and self.is_gif_url(emb.thumbnail.url):
                return True
        return False

    def member_has_embed_permission(self, member, channel) -> bool:
        """Check if a member has Discord's Embed Links (embed_links) permission in the given channel.
        Evaluates Discord permission hierarchy: Server Owner -> Administrator -> Channel Overwrites / Role Overwrites.
        Note: Attach Files (attach_files) is strictly excluded so that non-embed members cannot bypass link rules."""
        if not member:
            return False

        guild = getattr(channel, "guild", None) or getattr(member, "guild", None)
        if not guild:
            return False

        # Resolve User object to full Member object from guild if necessary
        if not isinstance(member, discord.Member):
            cached_m = guild.get_member(member.id)
            if cached_m:
                member = cached_m
            elif member.id == guild.owner_id:
                return True
            else:
                if self.is_whitelisted(guild, member):
                    return True
                return False

        # 1. Server Owner always has all permissions
        if member.id == guild.owner_id:
            return True

        # 2. Administrator always has all permissions
        if getattr(member.guild_permissions, "administrator", False):
            return True

        # 3. Channel-level computed permissions (properly evaluates @everyone, roles, and channel overwrites)
        if hasattr(channel, "permissions_for"):
            try:
                cp = channel.permissions_for(member)
                return bool(cp.embed_links)
            except Exception:
                pass

        # 4. Fallback to guild-level permissions (merges all member roles)
        return bool(getattr(member.guild_permissions, "embed_links", False))

    async def safe_delete_violating_message(self, message: discord.Message, violation_label: str = "violation") -> bool:
        """Directly attempts to delete a violating message. Returns True if deleted or already gone.
        Tries message.delete() first, then channel.delete_messages() as a fallback.
        Only returns False if Discord API explicitly denies deletion with 403 Forbidden."""
        guild = message.guild
        if not guild:
            return False

        # --- Attempt 1: Standard single-message delete ---
        try:
            await message.delete()
            return True
        except discord.NotFound:
            return True  # Already deleted, that's fine
        except discord.Forbidden:
            pass  # Fall through to Attempt 2
        except Exception:
            pass

        # --- Attempt 2: Bulk-delete fallback (different API endpoint, bypasses some channel quirks) ---
        if hasattr(message.channel, "delete_messages"):
            try:
                await message.channel.delete_messages([message])
                return True
            except discord.NotFound:
                return True
            except Exception:
                pass

        # Both attempts failed or raised Forbidden. Log full diagnostic info to audit channel.
        channel = message.channel
        me = guild.me or guild.get_member(self.bot.user.id)
        if me:
            gp = me.guild_permissions
            try:
                cp = channel.permissions_for(me)
                cp_admin = cp.administrator
                cp_manage = cp.manage_messages
                cp_admin_bits = gp.administrator
            except Exception:
                cp_admin = cp_manage = cp_admin_bits = "unknown"
        else:
            cp_admin = cp_manage = cp_admin_bits = "bot member not found"

        embed = discord.Embed(
            title="⛔ Message Deletion Forbidden — Both Methods Failed",
            description=(
                f"**Culprit:** {message.author.mention} (`{message.author.id}`)\n"
                f"**Channel:** {channel.mention} (`{channel.id}`)\n"
                f"**Message ID:** `{message.id}`\n"
                f"**Violation:** {violation_label}\n"
                f"**Friday's Guild Admin Perm:** `{cp_admin_bits}`\n"
                f"**Friday's Channel Admin Override:** `{cp_admin}`\n"
                f"**Friday's Channel Manage Messages:** `{cp_manage}`\n\n"
                f"⚠️ **Action Required:** Go to **Server Settings → Roles**, ensure Friday's role has "
                f"**Administrator** checked AND is **above all other roles** in the list. "
                f"If Friday has Administrator, channel overwrites cannot block her."
            ),
            color=discord.Color.dark_red(),
            timestamp=discord.utils.utcnow()
        )
        try:
            await self.log_security_event(guild, "audit-antispam", embed)
        except Exception:
            pass
        return False

    def record_action_and_check(self, guild_id, user_id, action_type, event_key=None):
        gid = str(guild_id)
        uid = str(user_id)
        now = time.time()
        time_window = 60

        if gid not in self.action_tracker:
            self.action_tracker[gid] = {}
        if uid not in self.action_tracker[gid] or not isinstance(self.action_tracker[gid][uid], dict):
            self.action_tracker[gid][uid] = {}
        if action_type not in self.action_tracker[gid][uid]:
            self.action_tracker[gid][uid][action_type] = []

        # Deduplicate across on_audit_log_entry_create + individual Discord listeners!
        dedup_hit = False
        if event_key is not None:
            dk = (gid, action_type, str(event_key))
            if dk in self._counted_event_set:
                dedup_hit = True
            else:
                if len(self._counted_event_keys) >= self._counted_event_keys.maxlen:
                    oldest = self._counted_event_keys.popleft()
                    self._counted_event_set.discard(oldest)
                self._counted_event_keys.append(dk)
                self._counted_event_set.add(dk)

        if not dedup_hit:
            self.action_tracker[gid][uid][action_type].append(now)
        self.action_tracker[gid][uid][action_type] = [t for t in self.action_tracker[gid][uid][action_type] if now - t <= time_window]

        cfg = self.get_security_config(gid)
        limit_rule = cfg.get("limits", {}).get(action_type, {})
        limit = limit_rule.get("limit") or db.nuke_settings.get(gid, {}).get(action_type, DEFAULT_SECURITY_CONFIG["limits"].get(action_type, {}).get("limit", 1))
        enabled = limit_rule.get("enabled", True)

        if not enabled:
            return False

        return len(self.action_tracker[gid][uid][action_type]) >= limit

    @commands.Cog.listener()
    async def on_interaction(self, interaction: discord.Interaction):
        """Persistent handler for AntiPurgeDecisionView buttons so they survive VM restarts."""
        if interaction.type != discord.InteractionType.component:
            return
        cid = (interaction.data or {}).get("custom_id", "")
        if not cid.startswith("apv:"):
            return
        parts = cid.split(":")
        if len(parts) < 4:
            return
        _, verb, gid_s, uid_s = parts[0], parts[1], parts[2], parts[3]
        cnt = int(parts[4]) if len(parts) > 4 and parts[4].isdigit() else 100
        if not gid_s.isdigit() or not uid_s.isdigit():
            return
        guild = self.bot.get_guild(int(gid_s))
        if not guild:
            await interaction.response.send_message("❌ Server not found.", ephemeral=True)
            return
        is_bot_owner = bool(getattr(self.bot, "owner_id", None) and interaction.user.id == self.bot.owner_id)
        if interaction.user.id != guild.owner_id and not is_bot_owner:
            await interaction.response.send_message("⛔ Only the Server Owner can decide this.", ephemeral=True)
            return

        # Defer immediately so slow Discord API / 429 retries never trigger 404 Unknown Interaction!
        try:
            await interaction.response.defer()
        except Exception:
            pass

        culprit_id = int(uid_s)
        target = guild.get_member(culprit_id) or discord.Object(id=culprit_id)
        c_name = getattr(target, "name", str(culprit_id))

        disabled_view = discord.ui.View(timeout=None)
        if verb == "ban":
            ok = await self.execute_punishment(
                guild, target, "ban",
                f"Owner approved Anti-Purge ban ({cnt} messages purged).",
                log_channel="audit-antinuke", feature="message_bulk_delete"
            )
            msg = f"🔨 **Banned** `{c_name}` (`{culprit_id}`)." if ok else f"⚠️ Failed to ban `{c_name}` (check role hierarchy)."
        elif verb == "wl":
            if not hasattr(db, "feature_whitelists") or not isinstance(db.feature_whitelists, dict):
                db.feature_whitelists = {}
            fw = db.feature_whitelists.setdefault(gid_s, {})
            lst = fw.setdefault("message_bulk_delete", [])
            if culprit_id not in lst and str(culprit_id) not in [str(x) for x in lst]:
                lst.append(culprit_id)
                db.save_data()
            msg = f"🛡️ Whitelisted `{c_name}` (`{culprit_id}`) for future bulk purges."
        else:
            msg = f"✅ Ignored this purge by `{c_name}` (will still notify next time)."

        try:
            await interaction.edit_original_response(content=msg, view=disabled_view)
        except Exception:
            try:
                await interaction.followup.send(msg, ephemeral=True)
            except Exception:
                pass

    def format_actor(self, entry, fallback: str = "Unknown / External Integration") -> str:
        """Resolve who performed an action, attributing staff member when Friday executed a mod command."""
        if not entry or not getattr(entry, "user", None):
            return fallback
        actor = entry.user
        reason = getattr(entry, "reason", None) or ""
        if self.bot.user and actor.id == self.bot.user.id:
            m = re.search(r'\[Staff:\s*(.+?)\s*\((\d{15,20})\)\]', reason)
            if m:
                return f"<@{m.group(2)}> (via {actor.mention})"
        return actor.mention

    async def log_security_event(self, guild: discord.Guild, channel_name: str, embed: discord.Embed):
        """Send embed log to specified security channel in 'Friday Security Logs'."""
        if not guild:
            return
        gid = str(guild.id)
        chan_id = db.server_logs.get(gid, {}).get(channel_name)
        if not chan_id:
            # Smart fallbacks to existing channels if specific channel not created yet
            if channel_name == "audit-edits":
                chan_id = db.server_logs.get(gid, {}).get("audit-deleted")
            elif channel_name == "audit-voice":
                chan_id = db.server_logs.get(gid, {}).get("audit-channels")
            elif channel_name == "audit-members":
                chan_id = db.server_logs.get(gid, {}).get("audit-roles")
            elif channel_name == "audit-server":
                chan_id = db.server_logs.get(gid, {}).get("audit-antinuke")
            if not chan_id:
                chan_id = db.server_logs.get(gid, {}).get("audit-antinuke")
        if chan_id:
            try:
                chan_id_int = int(chan_id)
            except (ValueError, TypeError):
                return
            ch = guild.get_channel(chan_id_int)
            if not ch:
                try:
                    ch = self.bot.get_channel(chan_id_int)
                except Exception:
                    ch = None
            if ch:
                try:
                    await ch.send(embed=embed)
                except Exception as e:
                    print(f"⚠️ [Security Log Error] Failed sending to {channel_name} ({chan_id_int}) in {guild.name}: {e}")

    async def execute_punishment(self, guild: discord.Guild, culprit: discord.Member, punishment_type: str, reason: str, log_channel="audit-antinuke", timeout_mins=None, feature: str = None, delete_message_seconds: int = 0):
        if not culprit or self.is_whitelisted(guild, culprit, feature=feature):
            return False

        gid = str(guild.id)
        cid = str(culprit.id)
        now_m = time.monotonic()

        # Periodic prune so long-running VMs never accumulate stale timestamps
        if (now_m - self._last_punish_prune) > 120.0:
            self._last_punish_prune = now_m
            cutoff_p = now_m - 60.0
            self._punished_recently = {k: v for k, v in self._punished_recently.items() if v >= cutoff_p}

        # Deduplicate concurrent/repeat punishments (including Anti-Nuke timeout rules!)
        # so Friday never wastes its 50 req/s REST budget punishing the same actor twice!
        is_severe = punishment_type in ("ban", "kick", "strip_roles", "quarantine") or (log_channel == "audit-antinuke" and punishment_type == "timeout")
        recent_ts = self._punished_recently.get((gid, cid), 0.0)
        if is_severe and (now_m - recent_ts) < 15.0:
            return False
        inflight_key = (gid, cid)
        if is_severe:
            if inflight_key in self._punishing_inflight:
                return False
            self._punishing_inflight.add(inflight_key)

        success = False
        action_name = punishment_type.upper()

        # Resolve culprit to Member if passed as discord.User (ban works with Object/User directly too!)
        if not isinstance(culprit, discord.Member):
            mem = guild.get_member(culprit.id)
            if mem:
                culprit = mem

        if timeout_mins is None:
            timeout_mins = 10
        try:
            timeout_mins = max(1, int(timeout_mins))
        except Exception:
            timeout_mins = 10

        del_secs = max(0, min(604800, int(delete_message_seconds or 0)))
        error_detail = None
        no_op_strip = False
        try:
            for _attempt in range(2):
                try:
                    if punishment_type == "ban":
                        await guild.ban(culprit, reason=reason, delete_message_seconds=del_secs)
                        success = True
                    elif punishment_type == "kick":
                        if isinstance(culprit, discord.Member):
                            await guild.kick(culprit, reason=reason)
                            success = True
                        else:
                            await guild.ban(culprit, reason=f"{reason} (Kicked via ban as user was not in cache)", delete_message_seconds=0)
                            await guild.unban(culprit, reason="Unbanning after simulated kick")
                            success = True
                    elif punishment_type == "strip_roles":
                        if isinstance(culprit, discord.Member):
                            dangerous_roles = [r for r in culprit.roles if not r.is_default() and self._is_dangerous_role(r) and r < guild.me.top_role]
                            if dangerous_roles:
                                await culprit.remove_roles(*dangerous_roles, reason=reason)
                            else:
                                no_op_strip = True
                            success = True
                        else:
                            no_op_strip = True
                            success = True
                    elif punishment_type == "quarantine":
                        if isinstance(culprit, discord.Member):
                            q_ok, q_err = await self.quarantine_member(guild, culprit, getattr(self.bot.user, "id", 0), reason)
                            success = q_ok
                            if not q_ok:
                                error_detail = q_err or "Quarantine failed."
                        else:
                            success = False
                            error_detail = "Target is not currently a member in this server."
                    elif punishment_type == "timeout":
                        if isinstance(culprit, discord.Member):
                            # Discord strictly forbids timing out bots (HTTP 400). Escalate to ban for unwhitelisted bots!
                            if getattr(culprit, "bot", False):
                                await guild.ban(culprit, reason=f"{reason} (Escalated timeout -> ban for bot)", delete_message_seconds=del_secs)
                                action_name = "BAN (Bot Escalation)"
                                success = True
                            else:
                                # DISCORD API SPEC: Discord strictly prohibits timing out users with ADMINISTRATOR permission.
                                # If culprit has Administrator permission from roles lower than Friday, revoke those roles first!
                                if culprit.guild_permissions.administrator:
                                    admin_roles = [r for r in culprit.roles if (r.permissions.administrator or r.permissions.manage_guild or r.permissions.manage_roles) and r < guild.me.top_role]
                                    if admin_roles:
                                        try:
                                            await culprit.remove_roles(*admin_roles, reason=f"Revoking admin role before timeout: {reason}")
                                        except Exception:
                                            pass
                                await culprit.timeout(datetime.timedelta(minutes=timeout_mins), reason=reason)
                                success = True
                        else:
                            success = False
                            error_detail = "Target is not currently a member in this server."
                    else:
                        if isinstance(culprit, discord.Member):
                            await guild.kick(culprit, reason=reason)
                        else:
                            await guild.ban(culprit, reason=reason, delete_message_seconds=0)
                        success = True
                    break
                except discord.Forbidden:
                    raise
                except discord.HTTPException as http_err:
                    if getattr(http_err, "status", None) == 429 and _attempt == 0:
                        retry_after = float(getattr(http_err, "retry_after", 0.75) or 0.75)
                        await asyncio.sleep(min(max(retry_after, 0.2), 2.5))
                        continue
                    error_detail = f"Discord HTTP {getattr(http_err, 'status', '?')}: {http_err}"
                    success = False
                    break
        except discord.Forbidden:
            is_member = isinstance(culprit, discord.Member)
            if is_member and guild.me.top_role <= culprit.top_role:
                error_detail = "Friday's role is below this user in role hierarchy. Place Friday at top of Roles in Server Settings!"
                # Emergency mitigation: attempt to strip any subordinate dangerous roles below Friday
                try:
                    subordinate_dangerous_roles = [
                        r for r in culprit.roles
                        if not r.is_default() and self._is_dangerous_role(r) and r < guild.me.top_role
                    ]
                    if subordinate_dangerous_roles:
                        await culprit.remove_roles(*subordinate_dangerous_roles, reason=f"Emergency partial mitigation: {reason}")
                except Exception:
                    pass
            elif is_member and culprit.guild_permissions.administrator:
                error_detail = "Discord forbids timing out users with Administrator permission. Dangerous roles could not be removed."
            else:
                error_detail = "Discord permission error (403 Forbidden). Ensure Friday has required moderation permissions."

            if guild.owner:
                try:
                    await guild.owner.send(
                        f"🚨 **EMERGENCY: SECURITY TRIGGER IN {guild.name}!** 🚨\n"
                        f"**Culprit:** {culprit.mention} (`{culprit.name}`)\n"
                        f"**Trigger:** {reason}\n"
                        f"**Required Punishment:** {action_name}\n\n"
                        f"⚠️ **Error:** {error_detail}"
                    )
                except discord.Forbidden:
                    pass
            success = False
        finally:
            if is_severe:
                self._punishing_inflight.discard(inflight_key)
                if success:
                    self._punished_recently[(gid, cid)] = time.monotonic()

        status_text = '✅ Executed' if success else (f'❌ Blocked ({error_detail})' if error_detail else '❌ Action Blocked')
        embed = discord.Embed(
            title=f"🛡️ Security Enforcement: {action_name}",
            description=f"**Target:** {culprit.mention} (`{culprit.id}`)\n**Reason:** {reason}\n**Status:** {status_text}",
            color=discord.Color.red() if success else discord.Color.orange(),
            timestamp=discord.utils.utcnow()
        )
        await self.log_security_event(guild, log_channel, embed)
        try:
            live_monitor.record_security(guild.id)
            live_monitor.log_event(
                guild.id,
                "antinuke" if log_channel == "audit-antinuke" else "mod",
                f"{action_name} {'executed' if success else 'FAILED'}: {getattr(culprit, 'name', culprit.id)}",
                f"{reason}" + (f" ({error_detail})" if error_detail else ""),
                level="danger" if success else "warn",
                actor=f"{getattr(culprit, 'name', culprit.id)} ({culprit.id})",
            )
        except Exception:
            pass
        # Record automated punishments in the unified case ledger strictly post-action (zero hot-path latency).
        # Skip no-op strip_roles when zero dangerous roles were actually removed.
        if success and not no_op_strip and case_store is not None and punishment_type in ("ban", "kick", "timeout", "strip_roles", "quarantine"):
            try:
                bot_user = getattr(self.bot, "user", None)
                mod_id = bot_user.id if bot_user else 0
                mod_name = f"{bot_user.name} (Auto)" if bot_user else "Friday (Auto)"
                case_action = "BAN" if action_name.startswith("BAN") else punishment_type.upper()
                case_reason = f"({timeout_mins}m) {reason}" if case_action == "TIMEOUT" else reason
                if case_action == "BAN":
                    await case_store.deactivate_active_tempbans_async(guild.id, culprit.id)
                await case_store.add_case_async(
                    guild_id=guild.id,
                    action=case_action,
                    target_id=culprit.id,
                    target_name=getattr(culprit, "name", str(culprit.id)),
                    mod_id=mod_id,
                    mod_name=mod_name,
                    reason=case_reason,
                )
            except Exception:
                pass
        return success

    async def handle_nuker_punishment(self, guild, culprit, reason):
        return await self.execute_punishment(guild, culprit, "ban", reason, log_channel="audit-antinuke")

    @staticmethod
    def _quarantine_deny_overwrite() -> discord.PermissionOverwrite:
        return discord.PermissionOverwrite(
            view_channel=False,
            read_messages=False,
            send_messages=False,
            add_reactions=False,
            connect=False,
            speak=False,
            stream=False,
            create_public_threads=False,
            create_private_threads=False,
            send_messages_in_threads=False,
        )

    async def _sync_quarantine_overwrites(self, guild: discord.Guild, q_role: discord.Role, q_ch: Optional[discord.TextChannel] = None, *, only_missing: bool = False) -> int:
        """Hides every channel (text, voice, stage, forum, category) from `q_role` EXCEPT `q_ch`."""
        q_ch_id = str(q_ch.id) if q_ch else str(db.data.get("quarantine_channel_ids", {}).get(str(guild.id), ""))
        deny_ow = self._quarantine_deny_overwrite()
        updated = 0
        for ch in list(guild.channels):
            if q_ch_id and str(ch.id) == q_ch_id:
                continue
            if only_missing:
                cur_ow = ch.overwrites_for(q_role)
                if cur_ow.view_channel is False and cur_ow.send_messages is False and cur_ow.connect is False:
                    continue
            try:
                await ch.set_permissions(q_role, overwrite=deny_ow, reason="Friday Quarantine Hold: hide all channels")
                updated += 1
            except Exception:
                pass
            if updated > 0 and updated % 15 == 0:
                await asyncio.sleep(0.2)
        if q_ch:
            try:
                await q_ch.set_permissions(guild.default_role, view_channel=False, reason="Friday Quarantine room privacy")
                await q_ch.set_permissions(q_role, overwrite=self._quarantine_room_allow_overwrite(), reason="Friday Quarantine room access")
            except Exception:
                pass
        return updated

    async def _can_manage_quarantine(self, guild: discord.Guild, author) -> bool:
        """Only Server Owner, Bot Owner, or whitelisted security Administrators may quarantine/unquarantine."""
        if not guild or not author:
            return False
        if author.id == guild.owner_id:
            return True
        try:
            if await self.bot.is_owner(author):
                return True
        except Exception:
            pass
        return bool(getattr(getattr(author, "guild_permissions", None), "administrator", False) and self.is_whitelisted(guild, author))

    async def _get_or_create_quarantine_role(self, guild: discord.Guild):
        """Lazily fetch or create the locked Quarantined role (zero churn unless Quarantine is actually used)."""
        gid = str(guild.id)
        q_map = db.data.setdefault("quarantine_role_ids", {})
        rid = q_map.get(gid)
        if rid and str(rid).isdigit():
            existing = guild.get_role(int(rid))
            if existing:
                return existing
        existing = discord.utils.get(guild.roles, name="Quarantined")
        if existing and not existing.managed:
            q_map[gid] = str(existing.id)
            db.save_data()
            return existing
        q_role = await guild.create_role(
            name="Quarantined",
            permissions=discord.Permissions.none(),
            colour=discord.Color.dark_grey(),
            hoist=False,
            mentionable=False,
            reason="Friday Quarantine Hold role (auto-created)",
        )
        # Hide ALL channels except the configured #quarantine appeal room (lightly paced).
        q_ch = await self._get_or_create_quarantine_channel(guild, q_role)
        await self._sync_quarantine_overwrites(guild, q_role, q_ch, only_missing=False)
        q_map[gid] = str(q_role.id)
        db.save_data()
        return q_role

    @staticmethod
    def _quarantine_room_allow_overwrite() -> discord.PermissionOverwrite:
        return discord.PermissionOverwrite(
            view_channel=True,
            send_messages=True,
            read_message_history=True,
            embed_links=False,
            attach_files=False,
            mention_everyone=False,
            add_reactions=False,
        )

    async def _get_or_create_quarantine_channel(self, guild: discord.Guild, q_role: Optional[discord.Role] = None) -> Optional[discord.TextChannel]:
        """Fetch the configured #quarantine appeal room, or auto-create a private one visible only to Quarantined + staff."""
        gid = str(guild.id)
        qc_map = db.data.setdefault("quarantine_channel_ids", {})
        cid = qc_map.get(gid)
        if cid and str(cid).isdigit():
            ch = guild.get_channel(int(cid))
            if isinstance(ch, discord.TextChannel):
                return ch
        existing = discord.utils.get(guild.text_channels, name="quarantine")
        if not existing:
            # Match styled/symbol-decorated channels like #﹏-+-𐙚・QUARANTINE・୨୧-+-
            for ch in guild.text_channels:
                try:
                    from agent_beta import _normalize_for_match
                    ch_norm = _normalize_for_match(ch.name)
                except Exception:
                    ch_norm = re.sub(r"[^a-z0-9]+", " ", ch.name.lower()).strip()
                if "quarantine" in ch_norm:
                    existing = ch
                    break
        if existing:
            qc_map[gid] = str(existing.id)
            db.save_data()
            if q_role:
                try:
                    await existing.set_permissions(guild.default_role, view_channel=False, reason="Friday Quarantine room privacy")
                    await existing.set_permissions(q_role, overwrite=self._quarantine_room_allow_overwrite(), reason="Friday Quarantine room access")
                except Exception:
                    pass
            return existing
        if not q_role:
            return None
        try:
            ows = {
                guild.default_role: discord.PermissionOverwrite(view_channel=False),
                q_role: self._quarantine_room_allow_overwrite(),
            }
            if guild.me:
                ows[guild.me] = discord.PermissionOverwrite(
                    view_channel=True, send_messages=True, manage_channels=True,
                    embed_links=True, read_message_history=True,
                )
            new_ch = await guild.create_text_channel(
                name="quarantine",
                overwrites=ows,
                topic="Private Quarantine Hold room — only quarantined members and server owners/staff can see this channel.",
                reason="Friday Quarantine Hold room (auto-created)",
            )
            qc_map[gid] = str(new_ch.id)
            db.save_data()
            return new_ch
        except Exception as e:
            print(f"[Security] Could not auto-create #quarantine in '{guild.name}': {e}")
            return None

    async def _notify_quarantine_event(self, guild: discord.Guild, member: discord.Member, actor_id: int, reason: str, q_ch: Optional[discord.TextChannel]):
        """Notifies #quarantine room, #audit-antinuke log, and Server Owner DM whenever someone is quarantined."""
        actor_txt = f"<@{actor_id}> (`{actor_id}`)" if actor_id else "Friday Security System"
        ts = discord.utils.utcnow()

        # 1. Post notice inside #quarantine room (so the quarantined member sees why they're locked)
        if q_ch:
            try:
                room_emb = discord.Embed(
                    title="🔒 You Have Been Placed in Quarantine Hold",
                    description=(
                        f"{member.mention}, all other server channels are temporarily hidden from you.\n\n"
                        f"**Reason:** {reason}\n"
                        f"**Action By:** {actor_txt}\n\n"
                        "Please wait here for the Server Owner or security staff to review your case."
                    ),
                    color=discord.Color.orange(),
                    timestamp=ts,
                )
                await q_ch.send(content=member.mention, embed=room_emb, allowed_mentions=discord.AllowedMentions(users=True, everyone=False, roles=False))
            except Exception as e:
                print(f"[Security] Could not post in #quarantine: {e}")

        # 2. Log to #audit-antinuke
        log_emb = discord.Embed(
            title="🔒 Member Quarantined",
            description=(
                f"**Member:** {member.mention} (`{member.id}`)\n"
                f"**Action By:** {actor_txt}\n"
                f"**Reason:** {reason}\n"
                f"**Quarantine Room:** {q_ch.mention if q_ch else 'Not created (check Manage Channels perm)'}"
            ),
            color=discord.Color.orange(),
            timestamp=ts,
        )
        try:
            await self.log_security_event(guild, "audit-antinuke", log_emb)
        except Exception:
            pass

        # 3. Always notify Server Owner DM (avoid DMing owner if they personally ran !quarantine)
        if guild.owner and guild.owner.id != actor_id:
            try:
                dm_emb = discord.Embed(
                    title=f"🔒 Quarantine Alert — {guild.name}",
                    description=(
                        f"**Member:** {member} (`{member.id}`)\n"
                        f"**Action By:** {actor_txt}\n"
                        f"**Reason:** {reason}\n"
                        f"**Room:** {q_ch.mention if q_ch else '#quarantine (not created)'}"
                    ),
                    color=discord.Color.orange(),
                    timestamp=ts,
                )
                await guild.owner.send(embed=dm_emb)
            except Exception:
                pass

    async def quarantine_member(self, guild: discord.Guild, member: discord.Member, actor_id: int = 0, reason: str = "Security Quarantine Hold") -> tuple[bool, str]:
        """Saves & strips a member's removable roles and places them under a locked Quarantine Hold."""
        if not member or not guild:
            return False, "Invalid member or guild."
        if member.id == guild.owner_id:
            return False, "Cannot quarantine the Server Owner."
        if guild.me and member.top_role >= guild.me.top_role:
            return False, "Target role is above Friday's highest role."
        try:
            q_role = await self._get_or_create_quarantine_role(guild)
        except Exception as e:
            return False, f"Failed to create Quarantined role: {e}"
        if guild.me and q_role >= guild.me.top_role:
            return False, "Quarantined role is above Friday's highest role."

        gid = str(guild.id)
        uid = str(member.id)
        removable = [
            r for r in member.roles
            if not r.is_default() and not r.managed and r.id != q_role.id and (not guild.me or r < guild.me.top_role)
        ]
        keep = [
            r for r in member.roles
            if r.is_default() or r.managed or (guild.me and r >= guild.me.top_role and r.id != q_role.id)
        ]
        holds = db.data.setdefault("quarantine_holds", {}).setdefault(gid, {})
        # Ensure every channel except #quarantine hides view_channel/connect/send_messages for q_role
        q_ch = await self._get_or_create_quarantine_channel(guild, q_role)
        await self._sync_quarantine_overwrites(guild, q_role, q_ch, only_missing=True)

        # Apply temporary member-level deny on any channel where an unremovable managed/higher role explicitly allows view/connect
        member_deny_chs = []
        keep_non_default = [r for r in keep if not r.is_default()]
        if keep_non_default:
            deny_ow = self._quarantine_deny_overwrite()
            q_ch_id = str(q_ch.id) if q_ch else ""
            for ch in list(guild.channels):
                if q_ch_id and str(ch.id) == q_ch_id:
                    continue
                if any(ch.overwrites_for(kr).view_channel is True or ch.overwrites_for(kr).connect is True for kr in keep_non_default):
                    try:
                        await ch.set_permissions(member, overwrite=deny_ow, reason="Quarantine Hold: override unremovable role access")
                        member_deny_chs.append(str(ch.id))
                    except Exception:
                        pass

        # Preserve original saved roles if re-quarantining after an unauthorized tamper attempt
        is_new_hold = uid not in holds
        if is_new_hold:
            holds[uid] = {
                "roles": [str(r.id) for r in removable],
                "by": str(actor_id),
                "at": time.time(),
                "reason": str(reason)[:250],
                "q_role_id": str(q_role.id),
                "member_deny_chs": member_deny_chs,
            }
        elif member_deny_chs:
            existing_mchs = set(holds[uid].get("member_deny_chs", []))
            existing_mchs.update(member_deny_chs)
            holds[uid]["member_deny_chs"] = list(existing_mchs)

        new_roles = list({r.id: r for r in (keep + [q_role])}.values())
        try:
            await member.edit(roles=new_roles, reason=f"Quarantine Hold: {reason[:200]}")
            # Disconnect immediately if member is currently sitting in any Voice / Stage channel
            if getattr(member, "voice", None) and member.voice.channel:
                try:
                    await member.move_to(None, reason=f"Quarantine Hold: {reason[:200]}")
                except Exception:
                    pass
            if is_new_hold:
                db.save_data()
            if is_new_hold:
                await self._notify_quarantine_event(guild, member, actor_id, reason, q_ch)
            return True, ""
        except discord.Forbidden:
            if is_new_hold:
                holds.pop(uid, None)
            return False, "Missing Manage Roles permission."
        except Exception as e:
            if is_new_hold:
                holds.pop(uid, None)
            return False, str(e)

    async def release_quarantine(self, guild: discord.Guild, member: discord.Member, reason: str = "Quarantine released") -> tuple[bool, int]:
        """Releases a member from Quarantine Hold and restores their saved removable roles (immune to self-triggering on_member_update)."""
        gid = str(guild.id)
        uid = str(member.id)
        holds = db.data.get("quarantine_holds", {}).get(gid, {})
        entry = holds.get(uid)

        q_rid = (entry.get("q_role_id") if entry else None) or db.data.get("quarantine_role_ids", {}).get(gid)
        q_role = guild.get_role(int(q_rid)) if q_rid and str(q_rid).isdigit() else None
        if not q_role:
            q_role = discord.utils.get(guild.roles, name="Quarantined")

        # Fallback: if hold entry was already popped (e.g. stale state) but user still wears Quarantined role, still unlock them!
        if not entry and not (q_role and q_role in member.roles):
            return False, 0

        restore_roles = []
        if entry:
            for r_id in entry.get("roles", []):
                if str(r_id).isdigit():
                    ro = guild.get_role(int(r_id))
                    if ro and not ro.managed and (not guild.me or ro < guild.me.top_role):
                        restore_roles.append(ro)
        keep = [r for r in member.roles if r != q_role]
        final_roles = list({r.id: r for r in (keep + restore_roles)}.values())

        # Mark an 8-second authorized release window BEFORE member.edit() so Friday's own on_member_update NEVER re-quarantines them!
        now_mono = time.monotonic()
        if len(self._releasing_quarantine) > 200:
            self._releasing_quarantine = {k: v for k, v in self._releasing_quarantine.items() if v > now_mono}
        self._releasing_quarantine[(gid, uid)] = now_mono + 8.0

        try:
            await member.edit(roles=final_roles, reason=f"Quarantine Released: {reason[:200]}")
        except Exception:
            self._releasing_quarantine.pop((gid, uid), None)
            raise

        # Clean up any temporary member-level deny overwrites created for unremovable managed/higher roles
        if entry:
            for ch_id_s in entry.get("member_deny_chs", []):
                if str(ch_id_s).isdigit():
                    d_ch = guild.get_channel(int(ch_id_s))
                    if d_ch:
                        try:
                            await d_ch.set_permissions(member, overwrite=None, reason=f"Quarantine Released: {reason[:200]}")
                        except Exception:
                            pass
            holds.pop(uid, None)
            db.save_data()
        try:
            rel_emb = discord.Embed(
                title="🔓 Member Released from Quarantine",
                description=f"**Member:** {member.mention} (`{member.id}`)\n**Roles Restored:** `{len(restore_roles)}`\n**Reason:** {reason}",
                color=discord.Color.green(),
                timestamp=discord.utils.utcnow(),
            )
            await self.log_security_event(guild, "audit-antinuke", rel_emb)
        except Exception:
            pass
        return True, len(restore_roles)

    @commands.command(name="quarantine")
    async def prefix_quarantine(self, ctx: commands.Context, member: discord.Member, *, reason: str = "Quarantined by staff."):
        """Server Owner / Bot Owner / whitelisted security admin command to place a member in Quarantine Hold."""
        if not ctx.guild:
            return
        if not await self._can_manage_quarantine(ctx.guild, ctx.author):
            return await ctx.reply("Only the **Server Owner**, **Bot Owner**, or **whitelisted security Administrators** can quarantine members.", mention_author=False)
        if member.id == ctx.author.id or member.id == ctx.guild.owner_id:
            return await ctx.reply("Invalid quarantine target.", mention_author=False)
        is_top_owner = (ctx.author.id == ctx.guild.owner_id)
        if not is_top_owner:
            try:
                is_top_owner = await self.bot.is_owner(ctx.author)
            except Exception:
                pass
        if not is_top_owner and ctx.author.top_role <= member.top_role:
            return await ctx.reply("You cannot quarantine someone with a higher or equal role hierarchy.", mention_author=False)
        ok, err = await self.quarantine_member(ctx.guild, member, ctx.author.id, reason)
        if not ok:
            return await ctx.reply(f"Quarantine failed: {err}", mention_author=False)
        cid = 0
        if case_store is not None:
            try:
                cid = await case_store.add_case_async(ctx.guild.id, "QUARANTINE", member.id, member.name, ctx.author.id, ctx.author.name, reason)
            except Exception:
                pass
        case_bit = f" (Case `#{cid}`)" if cid else ""
        q_cid = db.data.get("quarantine_channel_ids", {}).get(str(ctx.guild.id))
        q_ch_txt = f" • Room: <#{q_cid}>" if q_cid and str(q_cid).isdigit() else ""
        await ctx.reply(f"Placed {member.mention} under **Quarantine Hold**{case_bit}{q_ch_txt}. Their roles are saved and protected from unauthorized tampering.", mention_author=False)

    @commands.command(name="quarantinechannel", aliases=["qchannel", "qchannal", "setquarantine"])
    async def prefix_quarantine_channel(self, ctx: commands.Context, target: str = "auto"):
        """Set or auto-create the private #quarantine room visible only to Quarantined members & staff."""
        if not ctx.guild:
            return
        if not await self._can_manage_quarantine(ctx.guild, ctx.author):
            return await ctx.reply("Only the **Server Owner**, **Bot Owner**, or **whitelisted security Administrators** can configure the Quarantine channel.", mention_author=False)
        q_role = await self._get_or_create_quarantine_role(ctx.guild)
        gid = str(ctx.guild.id)
        qc_map = db.data.setdefault("quarantine_channel_ids", {})

        if target.strip().lower() in ("auto", "create", "new"):
            q_ch = await self._get_or_create_quarantine_channel(ctx.guild, q_role)
            if not q_ch:
                return await ctx.reply("❌ Could not create `#quarantine` (check Friday's **Manage Channels** permission).", mention_author=False)
            await self._sync_quarantine_overwrites(ctx.guild, q_role, q_ch, only_missing=False)
            return await ctx.reply(f"🔒 Quarantine room is ready: {q_ch.mention} — **all other channels & VCs are now hidden** from `Quarantined` members!", mention_author=False)

        raw_cid = target.strip().replace("<#", "").replace(">", "")
        ch = ctx.guild.get_channel(int(raw_cid)) if raw_cid.isdigit() else discord.utils.get(ctx.guild.text_channels, name=target.strip().lstrip("#").lower())
        if not isinstance(ch, discord.TextChannel):
            return await ctx.reply("❌ Please mention a valid text channel (e.g. `!qchannel #quarantine`) or use `!qchannel auto`.", mention_author=False)
        try:
            await ch.set_permissions(ctx.guild.default_role, view_channel=False, reason="Friday Quarantine room privacy")
            await ch.set_permissions(q_role, overwrite=self._quarantine_room_allow_overwrite(), reason="Friday Quarantine room access")
            if ctx.guild.me:
                await ch.set_permissions(ctx.guild.me, view_channel=True, send_messages=True, embed_links=True, read_message_history=True, reason="Friday Quarantine room access")
        except Exception as e:
            return await ctx.reply(f"❌ Failed to configure permissions on {ch.mention}: `{e}`", mention_author=False)
        qc_map[gid] = str(ch.id)
        db.save_data()
        await self._sync_quarantine_overwrites(ctx.guild, q_role, ch, only_missing=False)
        await ctx.reply(f"🔒 Set {ch.mention} as the **Quarantine room**! All other channels & VCs are now hidden — only {ch.mention} is visible to `Quarantined` members (no links/files/pings).", mention_author=False)

    @commands.command(name="unquarantine")
    async def prefix_unquarantine(self, ctx: commands.Context, member: discord.Member, *, reason: str = "Released by staff."):
        """Server Owner / Bot Owner / whitelisted security admin command to release a member from Quarantine Hold."""
        if not ctx.guild:
            return
        if not await self._can_manage_quarantine(ctx.guild, ctx.author):
            return await ctx.reply("Only the **Server Owner**, **Bot Owner**, or **whitelisted security Administrators** can release quarantined members.", mention_author=False)
        try:
            ok, restored_cnt = await self.release_quarantine(ctx.guild, member, reason)
        except Exception as e:
            return await ctx.reply(f"Failed to release quarantine (hold preserved): `{e}`", mention_author=False)
        if not ok:
            return await ctx.reply(f"{member.mention} is not currently in Quarantine Hold.", mention_author=False)
        await ctx.reply(f"Released {member.mention} from **Quarantine Hold** and restored **{restored_cnt}** saved role(s).", mention_author=False)

    async def auto_sync_security_channels(self, guild):
        """Automatically scan and link all Friday security log channels."""
        if not guild: return 0
        gid = str(guild.id)
        if gid not in db.server_logs:
            db.server_logs[gid] = {}

        synced = 0
        category = discord.utils.get(guild.categories, name="Friday Security Logs")
        category_channels = category.text_channels if category else []

        for name in CHANNELS_TO_CHECK:
            ch = discord.utils.get(category_channels, name=name)
            if not ch:
                ch = discord.utils.get(guild.text_channels, name=name)
            if ch:
                db.server_logs[gid][name] = ch.id
                synced += 1

        db.save_data()
        return synced

    # ───────────────────── Slash Commands ─────────────────────

    def can_manage_antinuke(self, interaction: discord.Interaction) -> bool:
        guild = interaction.guild
        if not guild:
            return False
        # 1. Server Owner always permitted
        if interaction.user.id == guild.owner_id:
            return True
        # 2. Bot Owner always permitted
        if hasattr(self.bot, "owner_id") and self.bot.owner_id and interaction.user.id == self.bot.owner_id:
            return True
        if hasattr(self.bot, "owner_ids") and self.bot.owner_ids and interaction.user.id in self.bot.owner_ids:
            return True
        # Strictly DO NOT grant Anti-Nuke admin control to general db.whitelist members/roles!
        return False

    security_group = app_commands.Group(
        name="security",
        description="Server security, Anti-Nuke, Anti-Raid, and Anti-Spam protection",
        default_permissions=discord.Permissions(administrator=True)
    )

    @security_group.command(name="antinuke", description="Turn the Anti-Nuke system ON or OFF.")
    @app_commands.choices(status=[
        app_commands.Choice(name="Turn ON", value=1),
        app_commands.Choice(name="Turn OFF", value=0)
    ])
    @app_commands.default_permissions(administrator=True)
    async def antinuke_toggle(self, interaction: discord.Interaction, status: app_commands.Choice[int]):
        if not self.can_manage_antinuke(interaction):
            await interaction.response.send_message(
                "⛔ **Access Denied:** Only the Server Owner or whitelisted security administrators can edit or configure Anti-Nuke settings.",
                ephemeral=True
            )
            return
        gid = str(interaction.guild.id)
        is_active = bool(status.value)
        db.antinuke_active[gid] = is_active
        db.save_data()
        embed = discord.Embed(
            title="✔ System Updated" if is_active else "✖ System Disabled",
            description=f"Anti-Nuke system is now **{'Enabled' if is_active else 'Disabled'}**.",
            color=0x2b2d31
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @security_group.command(name="antiraid", description="Configure Friday's high-speed Anti-Raid join protection.")
    @app_commands.choices(status=[
        app_commands.Choice(name="Enable Anti-Raid", value=1),
        app_commands.Choice(name="Disable Anti-Raid", value=0)
    ])
    @app_commands.default_permissions(administrator=True)
    async def antiraid_command(self, interaction: discord.Interaction, status: app_commands.Choice[int]):
        if not self.can_manage_antinuke(interaction):
            await interaction.response.send_message(
                "⛔ **Access Denied:** Only the Server Owner or whitelisted security administrators can edit or configure Anti-Nuke settings.",
                ephemeral=True
            )
            return
        gid = str(interaction.guild.id)
        cfg = self.get_security_config(gid)
        cfg["antiraid"]["enabled"] = bool(status.value)
        db.save_data()
        embed = discord.Embed(
            title="✔ System Updated" if status.value else "✖ System Disabled",
            description=f"Anti-Raid mass-join protection is now **{'Enabled' if status.value else 'Disabled'}**.",
            color=0x2b2d31
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @security_group.command(name="antispam", description="Configure Friday's rapid message and flood Anti-Spam filter.")
    @app_commands.choices(status=[
        app_commands.Choice(name="Enable Anti-Spam", value=1),
        app_commands.Choice(name="Disable Anti-Spam", value=0)
    ])
    @app_commands.default_permissions(administrator=True)
    async def antispam_command(self, interaction: discord.Interaction, status: app_commands.Choice[int]):
        if not self.can_manage_antinuke(interaction):
            await interaction.response.send_message(
                "⛔ **Access Denied:** Only the Server Owner or whitelisted security administrators can edit or configure Anti-Nuke settings.",
                ephemeral=True
            )
            return
        gid = str(interaction.guild.id)
        cfg = self.get_security_config(gid)
        cfg["antispam"]["enabled"] = bool(status.value)
        db.save_data()
        embed = discord.Embed(
            title="✔ System Updated" if status.value else "✖ System Disabled",
            description=f"Anti-Spam rate flood protection is now **{'Enabled' if status.value else 'Disabled'}**.",
            color=0x2b2d31
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @security_group.command(name="status", description="Inspect all Friday Security modules, thresholds, and log links.")
    @app_commands.default_permissions(administrator=True)
    async def security_status(self, interaction: discord.Interaction):
        gid = str(interaction.guild.id)
        cfg = self.get_security_config(gid)
        is_nuke = db.antinuke_active.get(gid, True)
        is_raid = cfg.get("antiraid", {}).get("enabled", True)
        is_spam = cfg.get("antispam", {}).get("enabled", True)

        embed = discord.Embed(title="🛡️ Friday Security Matrix & Systems", color=discord.Color.blurple())
        embed.add_field(name="Anti-Nuke", value="🟢 Enabled" if is_nuke else "🔴 Disabled", inline=True)
        embed.add_field(name="Anti-Raid", value="🟢 Enabled" if is_raid else "🔴 Disabled", inline=True)
        embed.add_field(name="Anti-Spam", value="🟢 Enabled" if is_spam else "🔴 Disabled", inline=True)

        logs_count = sum(1 for ch_name in CHANNELS_TO_CHECK if db.server_logs.get(gid, {}).get(ch_name))
        embed.add_field(name="Security Log Channels", value=f"📡 **{logs_count} / {len(CHANNELS_TO_CHECK)}** Active Channels Linked", inline=False)
        embed.set_footer(text="Manage full matrix settings anytime in the web dashboard!")
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @security_group.command(name="sync", description="Instantly re-sync and link all existing Friday security audit channels.")
    @app_commands.default_permissions(administrator=True)
    async def antinuke_sync(self, interaction: discord.Interaction):
        if not self.can_manage_antinuke(interaction):
            await interaction.response.send_message(
                "⛔ **Access Denied:** Only the Server Owner or whitelisted security administrators can edit or configure Anti-Nuke settings.",
                ephemeral=True
            )
            return
        await interaction.response.defer(ephemeral=True)
        count = await self.auto_sync_security_channels(interaction.guild)
        await interaction.followup.send(f"🛡️ Security sync complete! **{count}** security audit channels are actively linked to Friday.", ephemeral=True)

    @security_group.command(name="refresh", description="Auto-create and link all missing Friday security log channels.")
    @app_commands.default_permissions(administrator=True)
    async def antinuke_refresh(self, interaction: discord.Interaction):
        if not self.can_manage_antinuke(interaction):
            await interaction.response.send_message(
                "⛔ **Access Denied:** Only the Server Owner or whitelisted security administrators can edit or configure Anti-Nuke settings.",
                ephemeral=True
            )
            return
        await interaction.response.defer(ephemeral=True)
        guild = interaction.guild
        gid = str(guild.id)
        category = discord.utils.get(guild.categories, name="Friday Security Logs")
        if not category: category = await guild.create_category("Friday Security Logs")

        overwrites = {
            guild.default_role: discord.PermissionOverwrite(read_messages=False),
            guild.me: discord.PermissionOverwrite(read_messages=True)
        }
        created_list = []
        if gid not in db.server_logs: db.server_logs[gid] = {}

        for name in CHANNELS_TO_CHECK:
            existing_channel = discord.utils.get(guild.channels, name=name)
            if not existing_channel:
                existing_channel = await guild.create_text_channel(name, category=category, overwrites=overwrites)
                created_list.append(existing_channel.mention)
            db.server_logs[gid][name] = existing_channel.id
            
        db.save_data()
        if created_list: await interaction.followup.send(f"✅ Infrastructure built! Created: {', '.join(created_list)}")
        else: await interaction.followup.send(f"✅ All {len(CHANNELS_TO_CHECK)} security log channels already exist and are fully linked to Friday's systems.")

    @security_group.command(name="limit", description="Set limits for anti-nuke protection (within a 60s window).")
    @app_commands.choices(action_type=[
        app_commands.Choice(name="Channel Deletions", value="channel_delete"),
        app_commands.Choice(name="Channel Creations", value="channel_create"),
        app_commands.Choice(name="Member Bans", value="ban"),
        app_commands.Choice(name="Member Kicks", value="kick"),
        app_commands.Choice(name="Role Deletions", value="role_delete"),
        app_commands.Choice(name="Role Creations", value="role_create"),
        app_commands.Choice(name="Mass Mentions", value="mention")
    ])
    @app_commands.default_permissions(administrator=True)
    async def antinuke_limit(self, interaction: discord.Interaction, action_type: app_commands.Choice[str], limit: int):
        if not self.can_manage_antinuke(interaction):
            await interaction.response.send_message(
                "⛔ **Access Denied:** Only the Server Owner or whitelisted security administrators can edit or configure Anti-Nuke settings.",
                ephemeral=True
            )
            return
        gid = str(interaction.guild.id)
        if gid not in db.nuke_settings: db.nuke_settings[gid] = {}
        db.nuke_settings[gid][action_type.value] = limit
        
        cfg = self.get_security_config(gid)
        if action_type.value in cfg.get("limits", {}):
            cfg["limits"][action_type.value]["limit"] = limit
            
        db.save_data()
        await interaction.response.send_message(f"🛡️ Anti-nuke updated: A user will be punished if they trigger {limit} **{action_type.name}** within 60 seconds.", ephemeral=True)

    @security_group.command(name="whitelist_add", description="Add a user to the Anti-Nuke whitelist.")
    @app_commands.default_permissions(administrator=True)
    async def whitelist_add(self, interaction: discord.Interaction, user: discord.Member):
        if not self.can_manage_antinuke(interaction):
            await interaction.response.send_message(
                "⛔ **Access Denied:** Only the Server Owner or whitelisted security administrators can edit or configure Anti-Nuke settings.",
                ephemeral=True
            )
            return
        gid = str(interaction.guild.id)
        if gid not in db.whitelist: db.whitelist[gid] = []
        if user.id not in db.whitelist[gid]:
            db.whitelist[gid].append(user.id)
            db.save_data()
            embed = discord.Embed(
                title="🛡️ Whitelist Member Added",
                description=f"{user.mention} (`{user.id}`) was added to the Security Whitelist by {interaction.user.mention}.",
                color=discord.Color.green(),
                timestamp=discord.utils.utcnow()
            )
            await self.log_security_event(interaction.guild, "audit-whitelisted", embed)
            resp_embed = discord.Embed(
                title="✔ Whitelist Updated",
                description=f"{user.mention} has been added to the Anti-Nuke whitelist.",
                color=0x2b2d31
            )
            await interaction.response.send_message(embed=resp_embed, ephemeral=True)
        else:
            resp_embed = discord.Embed(
                title="ℹ Already Whitelisted",
                description=f"{user.mention} is already whitelisted.",
                color=0x2b2d31
            )
            await interaction.response.send_message(embed=resp_embed, ephemeral=True)

    @security_group.command(name="whitelist_remove", description="Remove a user from the Anti-Nuke whitelist.")
    @app_commands.default_permissions(administrator=True)
    async def whitelist_remove(self, interaction: discord.Interaction, user: discord.Member):
        if not self.can_manage_antinuke(interaction):
            await interaction.response.send_message(
                "⛔ **Access Denied:** Only the Server Owner or whitelisted security administrators can edit or configure Anti-Nuke settings.",
                ephemeral=True
            )
            return
        gid = str(interaction.guild.id)
        if gid in db.whitelist and user.id in db.whitelist[gid]:
            db.whitelist[gid].remove(user.id)
            db.save_data()
            embed = discord.Embed(
                title="🛡️ Whitelist Member Removed",
                description=f"{user.mention} (`{user.id}`) was removed from the Security Whitelist by {interaction.user.mention}.",
                color=discord.Color.red(),
                timestamp=discord.utils.utcnow()
            )
            await self.log_security_event(interaction.guild, "audit-whitelisted", embed)
            resp_embed = discord.Embed(
                title="✔ Whitelist Updated",
                description=f"{user.mention} has been removed from the Anti-Nuke whitelist.",
                color=0x2b2d31
            )
            await interaction.response.send_message(embed=resp_embed, ephemeral=True)
        else:
            resp_embed = discord.Embed(
                title="✖ Not Whitelisted",
                description=f"{user.mention} was not on the Anti-Nuke whitelist.",
                color=0x2b2d31
            )
            await interaction.response.send_message(embed=resp_embed, ephemeral=True)

    def _record_guild_burst(self, guild_id, action_key: str, window: float = 4.0) -> int:
        """Track raw gateway event density in RAM so bursts suppress noisy logs and save REST quota."""
        gid = str(guild_id)
        key = (gid, action_key)
        now_m = time.monotonic()
        bucket = self._burst_tracker.get(key)
        if bucket is None:
            bucket = []
            self._burst_tracker[key] = bucket
        bucket.append(now_m)
        cutoff = now_m - window
        if len(bucket) > 300:
            bucket[:] = [t for t in bucket if t >= cutoff]
        else:
            while bucket and bucket[0] < cutoff:
                bucket.pop(0)
        return len(bucket)

    def _schedule_spam_channel_cleanup(self, guild: discord.Guild, culprit_id: int):
        """After banning a channel-spam nuker, delete all spam channels they created cleanly."""
        gid = str(guild.id)
        cid = str(culprit_id)
        key = (gid, cid)
        existing = self._cleanup_tasks.get(key)
        if existing and not existing.done():
            return

        async def _cleanup():
            # Wait briefly so trailing in-flight channel creates from the banned bot land in our set
            await asyncio.sleep(1.5)
            protected = set()
            for v in (db.server_logs.get(gid, {}) or {}).values():
                if v:
                    protected.add(str(v))
            for active_cid in (db.tickets.get(gid, {}) or {}).get("active_tickets", {}).keys():
                protected.add(str(active_cid))

            deleted = 0
            attempted = set()
            while True:
                pending = self._nuke_created_channels.pop(key, set()) - attempted
                if not pending:
                    break
                for ch_id in pending:
                    attempted.add(ch_id)
                    if str(ch_id) in protected:
                        continue
                    ch = guild.get_channel(int(ch_id))
                    if not ch:
                        continue
                    try:
                        await ch.delete(reason="Anti-Nuke Auto-Cleanup: Spam channel created by banned nuker.")
                        deleted += 1
                        await asyncio.sleep(0.25)
                    except discord.NotFound:
                        continue
                    except discord.HTTPException as http_err:
                        if getattr(http_err, "status", None) == 429:
                            await asyncio.sleep(1.5)
                    except Exception:
                        continue

            if deleted > 0:
                embed = discord.Embed(
                    title="🧹 Anti-Nuke Auto-Cleanup Complete",
                    description=f"Removed **{deleted}** spam channel(s) created by <@{culprit_id}> (`{culprit_id}`).",
                    color=discord.Color.green(),
                    timestamp=discord.utils.utcnow()
                )
                await self.log_security_event(guild, "audit-antinuke", embed)
                try:
                    live_monitor.log_event(guild.id, "antinuke", f"Spam cleanup: deleted {deleted} channel(s)", f"Created by {culprit_id}", level="ok", actor=str(culprit_id))
                except Exception:
                    pass

        self._cleanup_tasks[key] = asyncio.create_task(_cleanup())

    def _schedule_spam_role_cleanup(self, guild: discord.Guild, culprit_id: int):
        """After banning a role-spam nuker, delete all spam roles they created cleanly."""
        gid = str(guild.id)
        cid = str(culprit_id)
        key = (gid, cid)
        existing = self._role_cleanup_tasks.get(key)
        if existing and not existing.done():
            return

        async def _cleanup():
            await asyncio.sleep(1.5)
            deleted = 0
            attempted = set()
            while True:
                pending = self._nuke_created_roles.pop(key, set()) - attempted
                if not pending:
                    break
                for r_id in pending:
                    attempted.add(r_id)
                    r = guild.get_role(int(r_id))
                    if not r or r.is_default() or r.managed:
                        continue
                    if guild.me and r >= guild.me.top_role:
                        continue
                    try:
                        await r.delete(reason="Anti-Nuke Auto-Cleanup: Spam role created by banned nuker.")
                        deleted += 1
                        await asyncio.sleep(0.25)
                    except discord.NotFound:
                        continue
                    except discord.HTTPException as http_err:
                        if getattr(http_err, "status", None) == 429:
                            await asyncio.sleep(1.5)
                    except Exception:
                        continue
            if deleted > 0:
                await self.log_security_event(guild, "audit-antinuke", discord.Embed(
                    title="🧹 Anti-Nuke Role Cleanup Complete",
                    description=f"Removed **{deleted}** spam role(s) created by <@{culprit_id}> (`{culprit_id}`).",
                    color=discord.Color.green(),
                    timestamp=discord.utils.utcnow()
                ))

        self._role_cleanup_tasks[key] = asyncio.create_task(_cleanup())

    def _queue_restore_log(self, guild: discord.Guild, kind: str, single_embed: discord.Embed, culprit):
        """Throttle restore confirmation embeds during mass nuke bursts to save Discord's 50 req/s budget."""
        gid = str(guild.id)
        key = (gid, kind)
        entry = self._restore_log_batch.get(key)
        if entry is None:
            entry = [1, None, culprit]
            self._restore_log_batch[key] = entry

            async def _flush():
                await asyncio.sleep(2.5)
                data = self._restore_log_batch.pop(key, None)
                if not data:
                    return
                count, _, last_culprit = data
                if count == 1:
                    await self.log_security_event(guild, "audit-antinuke", single_embed)
                else:
                    label = "channel(s)" if kind == "channel" else "role(s)"
                    culprit_str = last_culprit.mention if hasattr(last_culprit, "mention") else f"<@{getattr(last_culprit, 'id', '?')}>"
                    await self.log_security_event(guild, "audit-antinuke", discord.Embed(
                        title=f"♻️ Anti-Nuke Auto-Restore Summary: {count} {label.title()} Restored",
                        description=f"Recreated **{count}** {label} with original settings & permissions after unauthorized deletion burst by {culprit_str}.",
                        color=discord.Color.green(),
                        timestamp=discord.utils.utcnow()
                    ))

            entry[1] = asyncio.create_task(_flush())
        else:
            entry[0] += 1
            entry[2] = culprit

    def _is_culprit_being_stopped(self, gid: str, culprit_id) -> bool:
        """True if culprit was recently punished OR has a ban/kick currently in-flight."""
        cid = str(culprit_id)
        if (gid, cid) in self._punishing_inflight:
            return True
        return (time.monotonic() - self._punished_recently.get((gid, cid), 0.0)) < 25.0

    def _remember_deleted_channel(self, gid: str, channel):
        now_m = time.monotonic()
        bucket = self._recent_deleted_channels.setdefault(gid, {})
        bucket[int(channel.id)] = (now_m, channel)
        if len(bucket) > 200:
            cutoff = now_m - 60.0
            self._recent_deleted_channels[gid] = {k: v for k, v in bucket.items() if v[0] >= cutoff}

    def _remember_deleted_role(self, gid: str, role):
        now_m = time.monotonic()
        bucket = self._recent_deleted_roles.setdefault(gid, {})
        bucket[int(role.id)] = (now_m, role)
        if len(bucket) > 200:
            cutoff = now_m - 60.0
            self._recent_deleted_roles[gid] = {k: v for k, v in bucket.items() if v[0] >= cutoff}

    def _enqueue_channel_restore(self, guild: discord.Guild, channel, culprit):
        """Deduplicated, category-first, 429-resilient restore queue so zero deleted channels are ever lost."""
        gid = str(guild.id)
        cid_int = int(channel.id)
        now_m = time.monotonic()
        restored = self._restored_channel_ids.setdefault(gid, {})
        if len(restored) > 300:
            cutoff = now_m - 120.0
            restored = {k: v for k, v in restored.items() if v >= cutoff}
            self._restored_channel_ids[gid] = restored
        if cid_int in restored:
            return
        pending = self._pending_restore_channels.setdefault(gid, {})
        if cid_int in pending:
            return
        pending[cid_int] = (channel, culprit)

        qkey = (gid, "channel")
        existing = self._restore_queue_tasks.get(qkey)
        if existing and not existing.done():
            return

        async def _run_restore_queue():
            # Short coalesce window so parallel deletes (and their categories!) land together
            await asyncio.sleep(0.35)
            cat_id_map = {}  # old_category_id -> new CategoryChannel
            while True:
                batch_dict = self._pending_restore_channels.pop(gid, {})
                if not batch_dict:
                    break
                # Restore categories FIRST, then child channels sorted by original position!
                items = list(batch_dict.items())
                items.sort(key=lambda kv: (
                    0 if isinstance(kv[1][0], discord.CategoryChannel) else 1,
                    getattr(kv[1][0], "position", 0) or 0
                ))
                for ch_id, (ch_obj, ch_culprit) in items:
                    if ch_id in self._restored_channel_ids.get(gid, {}):
                        continue
                    self._restored_channel_ids.setdefault(gid, {})[ch_id] = time.monotonic()
                    await self._restore_deleted_channel(guild, ch_obj, ch_culprit, cat_id_map=cat_id_map)
                    if len(items) > 1:
                        await asyncio.sleep(0.12)

        self._restore_queue_tasks[qkey] = asyncio.create_task(_run_restore_queue())

    def _enqueue_role_restore(self, guild: discord.Guild, role, culprit):
        """Deduplicated, 429-resilient restore queue so zero deleted roles are ever lost."""
        gid = str(guild.id)
        rid_int = int(role.id)
        now_m = time.monotonic()
        restored = self._restored_role_ids.setdefault(gid, {})
        if len(restored) > 300:
            cutoff = now_m - 120.0
            restored = {k: v for k, v in restored.items() if v >= cutoff}
            self._restored_role_ids[gid] = restored
        if rid_int in restored:
            return
        pending = self._pending_restore_roles.setdefault(gid, {})
        if rid_int in pending:
            return
        pending[rid_int] = (role, culprit)

        qkey = (gid, "role")
        existing = self._restore_queue_tasks.get(qkey)
        if existing and not existing.done():
            return

        async def _run_role_restore_queue():
            await asyncio.sleep(0.35)
            while True:
                batch_dict = self._pending_restore_roles.pop(gid, {})
                if not batch_dict:
                    break
                items = sorted(batch_dict.items(), key=lambda kv: getattr(kv[1][0], "position", 0) or 0, reverse=True)
                for r_id, (r_obj, r_culprit) in items:
                    if r_id in self._restored_role_ids.get(gid, {}):
                        continue
                    self._restored_role_ids.setdefault(gid, {})[r_id] = time.monotonic()
                    await self._restore_deleted_role(guild, r_obj, r_culprit)
                    if len(items) > 1:
                        await asyncio.sleep(0.12)

        self._restore_queue_tasks[qkey] = asyncio.create_task(_run_role_restore_queue())

    async def _restore_deleted_channel(self, guild: discord.Guild, channel, culprit, cat_id_map=None):
        """Immediately recreate a channel or category deleted by a non-whitelisted nuker with full settings, overwrites & 429 retry."""
        try:
            gid = str(guild.id)
            overwrites = getattr(channel, "overwrites", {}) or {}
            clean_overwrites = {}
            for target, ow in overwrites.items():
                if isinstance(target, discord.Role):
                    role_obj = guild.get_role(target.id) or (guild.default_role if target.is_default() else None)
                    if role_obj:
                        clean_overwrites[role_obj] = ow
                elif isinstance(target, (discord.Member, discord.User)):
                    mem_obj = guild.get_member(target.id)
                    if mem_obj:
                        clean_overwrites[mem_obj] = ow

            category = getattr(channel, "category", None)
            if category:
                if cat_id_map and category.id in cat_id_map:
                    category = cat_id_map[category.id]
                elif not guild.get_channel(category.id):
                    category = discord.utils.get(guild.categories, name=category.name)

            reason = f"Anti-Nuke Auto-Restore: Deleted by {culprit} ({culprit.id})"
            async def _create(use_safe_fallback: bool = False):
                pos = None if use_safe_fallback else getattr(channel, "position", None)
                ows = {} if use_safe_fallback else clean_overwrites
                cat_arg = None if use_safe_fallback and category and not guild.get_channel(getattr(category, "id", 0)) else category
                if isinstance(channel, discord.CategoryChannel):
                    return await guild.create_category(
                        name=channel.name,
                        overwrites=ows,
                        position=pos,
                        reason=reason
                    )
                elif isinstance(channel, discord.TextChannel):
                    topic = getattr(channel, "topic", None)
                    if topic and len(topic) > 1024:
                        topic = topic[:1024]
                    return await guild.create_text_channel(
                        name=channel.name,
                        category=cat_arg,
                        overwrites=ows,
                        topic=None if use_safe_fallback else topic,
                        slowmode_delay=0 if use_safe_fallback else (getattr(channel, "slowmode_delay", 0) or 0),
                        nsfw=bool(getattr(channel, "nsfw", False)),
                        position=pos,
                        reason=reason
                    )
                elif isinstance(channel, discord.VoiceChannel):
                    max_br = getattr(guild, "bitrate_limit", 96000) or 96000
                    br = min(getattr(channel, "bitrate", 64000) or 64000, int(max_br))
                    return await guild.create_voice_channel(
                        name=channel.name,
                        category=cat_arg,
                        overwrites=ows,
                        bitrate=64000 if use_safe_fallback else br,
                        user_limit=0 if use_safe_fallback else (getattr(channel, "user_limit", 0) or 0),
                        position=pos,
                        reason=reason
                    )
                elif isinstance(channel, discord.StageChannel):
                    return await guild.create_stage_channel(
                        name=channel.name,
                        category=cat_arg,
                        overwrites=ows,
                        topic=None if use_safe_fallback else getattr(channel, "topic", None),
                        position=pos,
                        reason=reason
                    )
                elif hasattr(discord, "ForumChannel") and isinstance(channel, discord.ForumChannel):
                    return await guild.create_forum(
                        name=channel.name,
                        category=cat_arg,
                        overwrites=ows,
                        topic=None if use_safe_fallback else getattr(channel, "topic", None),
                        nsfw=bool(getattr(channel, "nsfw", False)),
                        position=pos,
                        reason=reason
                    )
                return None

            new_ch = None
            last_err = None
            for attempt in range(3):
                try:
                    new_ch = await _create(use_safe_fallback=(attempt == 2))
                    break
                except discord.HTTPException as http_err:
                    last_err = http_err
                    status = getattr(http_err, "status", None)
                    if status == 429 and attempt < 2:
                        retry_after = float(getattr(http_err, "retry_after", 0.8) or 0.8)
                        await asyncio.sleep(min(max(retry_after, 0.25), 3.0))
                        continue
                    if status == 400 and attempt < 2:
                        continue
                    break
                except Exception as e:
                    last_err = e
                    break

            if new_ch:
                if isinstance(channel, discord.CategoryChannel) and cat_id_map is not None:
                    cat_id_map[channel.id] = new_ch
                # If a Friday audit log channel was deleted, re-link it immediately!
                logs = db.server_logs.get(gid, {}) or {}
                for log_name, log_cid in list(logs.items()):
                    if str(log_cid) == str(channel.id):
                        logs[log_name] = new_ch.id
                        db.save_data()
                        break
                single_embed = discord.Embed(
                    title="♻️ Anti-Nuke Auto-Restore: Channel Restored",
                    description=f"Recreated {new_ch.mention} (`{new_ch.name}`) with original settings & permissions after unauthorized deletion by {culprit.mention}.",
                    color=discord.Color.green(),
                    timestamp=discord.utils.utcnow()
                )
                self._queue_restore_log(guild, "channel", single_embed, culprit)
                try:
                    live_monitor.log_event(guild.id, "antinuke", f"Channel restored: #{new_ch.name}", f"Deleted by {getattr(culprit, 'name', culprit.id)}", level="ok", actor=str(getattr(culprit, "id", "")))
                except Exception:
                    pass
            elif last_err is not None:
                print(f"⚠️ [Anti-Nuke Restore Error] Channel '{getattr(channel, 'name', '?')}': {last_err}")
                try:
                    live_monitor.log_event(guild.id, "error", f"Channel restore FAILED: #{getattr(channel, 'name', '?')}", str(last_err)[:180], level="danger")
                except Exception:
                    pass
                await self.log_security_event(guild, "audit-antinuke", discord.Embed(
                    title="⚠️ Anti-Nuke Restore Failed",
                    description=f"Could not recreate `#{getattr(channel, 'name', '?')}` (`{getattr(channel, 'id', '?')}`).\n**Error:** `{str(last_err)[:250]}`",
                    color=discord.Color.orange(),
                    timestamp=discord.utils.utcnow()
                ))
            return new_ch
        except Exception as e:
            print(f"⚠️ [Anti-Nuke Restore Error] Channel '{getattr(channel, 'name', '?')}': {e}")
            return None

    async def _restore_deleted_role(self, guild: discord.Guild, role: discord.Role, culprit):
        """Immediately recreate a role deleted by a non-whitelisted nuker with full settings, permissions & 429 retry."""
        try:
            if role.is_default() or role.managed:
                return None
            new_role = None
            last_err = None
            for attempt in range(3):
                try:
                    new_role = await guild.create_role(
                        name=role.name,
                        permissions=role.permissions,
                        colour=role.color,
                        hoist=bool(role.hoist),
                        mentionable=bool(role.mentionable),
                        reason=f"Anti-Nuke Auto-Restore: Role deleted by {culprit} ({culprit.id})"
                    )
                    break
                except discord.HTTPException as http_err:
                    last_err = http_err
                    if getattr(http_err, "status", None) == 429 and attempt < 2:
                        retry_after = float(getattr(http_err, "retry_after", 0.8) or 0.8)
                        await asyncio.sleep(min(max(retry_after, 0.25), 3.0))
                        continue
                    break
                except Exception as e:
                    last_err = e
                    break
            if new_role:
                gid = str(guild.id)

                # 0. If the Quarantined role itself was deleted, re-point stored role ID & all active holds!
                q_map = db.data.setdefault("quarantine_role_ids", {})
                is_q_role_deleted = (str(q_map.get(gid, "")) == str(role.id))
                q_hold_member_ids = []
                if is_q_role_deleted:
                    q_map[gid] = str(new_role.id)
                    holds_g = db.data.get("quarantine_holds", {}).get(gid, {})
                    for h_uid, h_entry in holds_g.items():
                        if isinstance(h_entry, dict):
                            h_entry["q_role_id"] = str(new_role.id)
                        if str(h_uid).isdigit():
                            q_hold_member_ids.append(str(h_uid))
                    db.save_data()
                    # Re-apply deny overwrites on channels in the background
                    async def _reapply_q_ows():
                        deny_ow = self._quarantine_deny_overwrite()
                        for idx, ch in enumerate(list(guild.channels)):
                            try:
                                await ch.set_permissions(new_role, overwrite=deny_ow, reason="Quarantine Hold role restored")
                            except Exception:
                                pass
                            if (idx + 1) % 15 == 0:
                                await asyncio.sleep(0.2)
                    asyncio.create_task(_reapply_q_ows())

                # 1. Restore original hierarchy position (clamped below Friday's top role)
                orig_pos = int(getattr(role, "position", 0) or 0)
                max_pos = max(1, (guild.me.top_role.position - 1) if guild.me else 1)
                if orig_pos >= 1 and max_pos >= 1:
                    try:
                        await new_role.edit(position=min(orig_pos, max_pos), reason="Anti-Nuke Auto-Restore: Restoring role position")
                    except Exception:
                        pass

                # 2. Schedule member re-assignment in a separate paced background task so recreating roles #2-#10 never stalls!
                restore_mems = []
                seen_mids = set()
                if is_q_role_deleted and q_hold_member_ids:
                    for mid in q_hold_member_ids:
                        mm = guild.get_member(int(mid))
                        if mm and mm.id not in seen_mids:
                            seen_mids.add(mm.id)
                            restore_mems.append(mm)
                cached_mems = list(getattr(role, "members", []) or [])
                if cached_mems:
                    for m in cached_mems:
                        if not getattr(m, "bot", False) and m.id not in seen_mids and len(restore_mems) < 100:
                            seen_mids.add(m.id)
                            restore_mems.append(m)
                elif not is_q_role_deleted:
                    backups = getattr(db, "server_backups", {}).get(gid, [])
                    if backups:
                        b_roles = backups[0].get("roles", [])
                        match_b = next((br for br in b_roles if str(br.get("id")) == str(role.id) or br.get("name") == role.name), None)
                        if match_b:
                            for mid in (match_b.get("member_ids") or [])[:100]:
                                if str(mid).isdigit():
                                    mm = guild.get_member(int(mid))
                                    if mm and not getattr(mm, "bot", False) and mm.id not in seen_mids:
                                        seen_mids.add(mm.id)
                                        restore_mems.append(mm)
                if restore_mems:
                    async def _bg_reassign_members(mems_list, target_role):
                        for rm in mems_list:
                            for _att in range(2):
                                try:
                                    await rm.add_roles(target_role, reason="Anti-Nuke Auto-Restore: Restoring role assignment")
                                    break
                                except discord.HTTPException as http_err:
                                    if getattr(http_err, "status", None) == 429 and _att == 0:
                                        await asyncio.sleep(min(max(float(getattr(http_err, "retry_after", 0.8) or 0.8), 0.25), 2.5))
                                        continue
                                    break
                                except Exception:
                                    break
                            await asyncio.sleep(0.08)
                    asyncio.create_task(_bg_reassign_members(restore_mems, new_role))

                assign_note = f" (re-assigning **{len(restore_mems)}** member(s) in background)" if restore_mems else ""
                single_embed = discord.Embed(
                    title="♻️ Anti-Nuke Auto-Restore: Role Restored",
                    description=f"Recreated {new_role.mention} (`@{new_role.name}`) with original color, position & permissions{assign_note} after unauthorized deletion by {culprit.mention}.",
                    color=discord.Color.green(),
                    timestamp=discord.utils.utcnow()
                )
                self._queue_restore_log(guild, "role", single_embed, culprit)
                try:
                    live_monitor.log_event(guild.id, "antinuke", f"Role restored: @{new_role.name}", f"Deleted by {getattr(culprit, 'name', culprit.id)}", level="ok", actor=str(getattr(culprit, "id", "")))
                except Exception:
                    pass
            elif last_err is not None:
                print(f"⚠️ [Anti-Nuke Restore Error] Role '{getattr(role, 'name', '?')}': {last_err}")
            return new_role
        except Exception as e:
            print(f"⚠️ [Anti-Nuke Restore Error] Role '{getattr(role, 'name', '?')}': {e}")
            return None

    async def _handle_rogue_webhook(self, guild: discord.Guild, culprit, target_id=None):
        """Delete rogue webhook(s) created by a non-whitelisted actor via a single coalesced pass (no O(N^2) REST storm)."""
        gid = str(guild.id)
        cid = str(culprit.id)
        if self.is_whitelisted(guild, culprit, feature="webhook_create"):
            return
        key = (gid, cid)
        if target_id is not None:
            self._nuke_created_webhooks.setdefault(key, set()).add(str(target_id))
        # Punish creator FIRST! (deduplicated across concurrent webhook creates)
        await self.execute_punishment(
            guild, culprit, "ban",
            "Anti-Nuke: Unauthorized webhook creation (possible webhook @everyone raid).",
            log_channel="audit-antinuke", feature="webhook_create"
        )
        # Coalesce webhook listing & deletion into ONE background task per attacker burst
        existing = self._webhook_cleanup_tasks.get(key)
        if existing and not existing.done():
            return

        async def _cleanup_webhooks():
            await asyncio.sleep(0.35)
            deleted = 0
            deleted_ids = set()
            while True:
                target_ids = self._nuke_created_webhooks.pop(key, set())
                try:
                    webhooks = await guild.webhooks()
                except discord.HTTPException as http_err:
                    if getattr(http_err, "status", None) == 429:
                        await asyncio.sleep(1.5)
                        try:
                            webhooks = await guild.webhooks()
                        except Exception as e2:
                            print(f"⚠️ [Anti-Nuke Webhook Cleanup Retry] {e2}")
                            break
                    else:
                        print(f"⚠️ [Anti-Nuke Webhook Cleanup] {http_err}")
                        break
                except Exception as e:
                    print(f"⚠️ [Anti-Nuke Webhook Cleanup] {e}")
                    break

                to_delete = [
                    wh for wh in webhooks
                    if str(wh.id) not in deleted_ids and (
                        str(wh.id) in target_ids or
                        (getattr(wh, "user", None) and wh.user.id == culprit.id)
                    )
                ]
                for wh in to_delete:
                    deleted_ids.add(str(wh.id))
                    try:
                        await wh.delete(reason="Anti-Nuke: Unauthorized rogue webhook removed.")
                        deleted += 1
                    except discord.NotFound:
                        pass
                    except discord.HTTPException as http_err:
                        if getattr(http_err, "status", None) == 429:
                            await asyncio.sleep(1.5)
                    except Exception:
                        pass

                # Only loop again if fresh webhook IDs arrived during deletion
                if not (self._nuke_created_webhooks.get(key, set()) - deleted_ids):
                    break

            if deleted > 0:
                await self.log_security_event(guild, "audit-antinuke", discord.Embed(
                    title="🧹 Rogue Webhook(s) Removed",
                    description=f"Deleted **{deleted}** unauthorized webhook(s) created by {culprit.mention}.",
                    color=discord.Color.green(),
                    timestamp=discord.utils.utcnow()
                ))

        self._webhook_cleanup_tasks[key] = asyncio.create_task(_cleanup_webhooks())

    async def _alert_missing_audit_perm(self, guild: discord.Guild):
        gid = str(guild.id)
        now_m = time.monotonic()
        if now_m - self._perm_alerted.get(gid, 0.0) < 300.0:
            return
        self._perm_alerted[gid] = now_m
        msg = (
            f"🚨 **Anti-Nuke Blind in `{guild.name}`!**\n"
            f"Friday received **403 Forbidden** when reading **Audit Logs**.\n"
            f"Please grant Friday **View Audit Log** (or **Administrator**) and place her role at the **top** of Server Settings → Roles."
        )
        print(f"⚠️ [Anti-Nuke] Missing View Audit Log permission in '{guild.name}' ({gid})")
        try:
            await self.log_security_event(guild, "audit-antinuke", discord.Embed(
                title="🚨 Missing Audit Log Permission",
                description=msg,
                color=discord.Color.dark_red(),
                timestamp=discord.utils.utcnow()
            ))
        except Exception:
            pass
        if guild.owner:
            try:
                await guild.owner.send(msg)
            except Exception:
                pass

    @commands.Cog.listener()
    async def on_audit_log_entry_create(self, entry: discord.AuditLogEntry):
        """
        Real-time WebSocket Gateway Audit Log listener (0ms latency, 0 REST calls, 0 429 risk!).
        This is how professional Anti-Nuke bots (Wick / Security) catch millisecond nukes on action #1.
        """
        guild = getattr(entry, "guild", None)
        culprit = getattr(entry, "user", None)
        if not guild or not culprit:
            return
        gid = str(guild.id)
        action = entry.action
        target_id = getattr(entry.target, "id", None)
        now_m = time.monotonic()

        # Populate instant RAM cache for all event listeners (eliminates 100x REST storms!)
        if target_id is not None:
            self._gateway_audit_by_target[(gid, action, str(target_id))] = (now_m, entry)
            if len(self._gateway_audit_by_target) > 2000:
                cutoff = now_m - 30.0
                self._gateway_audit_by_target = {k: v for k, v in self._gateway_audit_by_target.items() if v[0] >= cutoff}

        recent_list = self._gateway_audit_recent.setdefault((gid, action), [])
        recent_list.append((now_m, entry))
        if len(recent_list) > 50:
            recent_list[:] = recent_list[-40:]

        # Skip self/owner immediately
        if not db.antinuke_active.get(gid, True):
            return
        if culprit.id == self.bot.user.id or culprit.id == guild.owner_id:
            return

        # Instant zero-delay nuke mitigation directly from the Gateway event!
        # 1. Instant-punishment vectors (member_prune, webhook_create, bot_add)
        if action == discord.AuditLogAction.member_prune:
            if not self.is_whitelisted(guild, culprit, feature="prune"):
                cfg = self.get_security_config(gid)
                rule = cfg.get("instant", {}).get("prune", {})
                if rule.get("enabled", True):
                    await self.execute_punishment(
                        guild, culprit, rule.get("punishment", "ban"),
                        "Instant Punishment: Unauthorized member prune detected (real-time gateway guard).",
                        log_channel="audit-antinuke", timeout_mins=rule.get("timeout_mins", 10), feature="prune"
                    )
            return

        if action == discord.AuditLogAction.webhook_create:
            await self._handle_rogue_webhook(guild, culprit, target_id=target_id)
            return

        if action == discord.AuditLogAction.message_bulk_delete:
            if not self.is_whitelisted(guild, culprit, feature="message_bulk_delete"):
                extra = getattr(entry, "extra", None)
                deleted_cnt = 0
                try:
                    deleted_cnt = int(getattr(extra, "count", 0) or 0)
                except Exception:
                    deleted_cnt = 0
                if deleted_cnt <= 0:
                    deleted_cnt = 1
                is_bot = bool(getattr(culprit, "bot", False))
                pub_flags = getattr(culprit, "public_flags", None)
                is_verified = bool(getattr(pub_flags, "verified_bot", False))

                # Unverified bot bulk-deleting -> instant BAN!
                if is_bot and not is_verified:
                    await self.execute_punishment(
                        guild, culprit, "ban",
                        f"Anti-Purge: Unverified bot bulk-deleted {deleted_cnt} message(s).",
                        log_channel="audit-antinuke", feature="message_bulk_delete"
                    )
                    return

                # Verified bot or non-whitelisted member: track rolling 60s purge total; alert owner at >= 100!
                p_key = (gid, str(culprit.id))
                bucket = self._purge_counts.setdefault(p_key, [])
                bucket.append((now_m, deleted_cnt))
                bucket[:] = [(ts, c) for ts, c in bucket if (now_m - ts) <= 60.0]
                total_60s = sum(c for _, c in bucket)
                if total_60s >= 100 and (now_m - self._purge_alerted.get(p_key, 0.0)) >= 30.0:
                    self._purge_alerted[p_key] = now_m
                    label = "Verified Bot" if is_verified else "Member"
                    embed = discord.Embed(
                        title="⚠️ Anti-Purge Alert — Owner Decision Required",
                        description=(
                            f"**Server:** {guild.name}\n"
                            f"**Actor ({label}):** {culprit.mention} (`{culprit.name}` • `{culprit.id}`)\n"
                            f"**Messages Purged (60s):** `{total_60s}`\n\n"
                            "Choose whether to **ban**, **ignore once**, or **whitelist future purges**."
                        ),
                        color=discord.Color.orange(),
                        timestamp=discord.utils.utcnow()
                    )
                    view = AntiPurgeDecisionView(self, guild.id, culprit.id, getattr(culprit, "name", str(culprit.id)), total_60s)
                    sent_dm = False
                    if guild.owner:
                        try:
                            await guild.owner.send(embed=embed, view=view)
                            sent_dm = True
                        except Exception:
                            sent_dm = False
                    if not sent_dm:
                        sent_in_log = False
                        log_cid = db.server_logs.get(gid, {}).get("audit-antinuke")
                        if log_cid and str(log_cid).strip().isdigit():
                            lch = guild.get_channel(int(str(log_cid).strip()))
                            if lch:
                                try:
                                    await lch.send(content=guild.owner.mention if guild.owner else None, embed=embed, view=view)
                                    sent_in_log = True
                                except Exception:
                                    pass
                        if not sent_in_log:
                            await self.log_security_event(guild, "audit-antinuke", embed)
                    try:
                        live_monitor.record_security(guild.id)
                        live_monitor.log_event(
                            guild.id, "antinuke",
                            f"Anti-Purge alert: {getattr(culprit, 'name', culprit.id)} purged {total_60s} msgs",
                            f"Type: {label} · Waiting owner decision",
                            level="warn", actor=str(culprit.id)
                        )
                    except Exception:
                        pass
            return

        if action == discord.AuditLogAction.bot_add:
            if not self.is_whitelisted(guild, culprit, feature="bot_add"):
                cfg = self.get_security_config(gid)
                rule = cfg.get("instant", {}).get("bot_add", {})
                if rule.get("enabled", True):
                    if target_id is not None:
                        bot_mem = guild.get_member(int(target_id))
                        if bot_mem and bot_mem.bot:
                            try:
                                await bot_mem.kick(reason="Anti-Bot: Unauthorized bot addition.")
                            except Exception:
                                pass
                    await self.execute_punishment(
                        guild, culprit, rule.get("punishment", "kick"),
                        f"Anti-Bot: Added unauthorized bot (`{target_id}`) without whitelist.",
                        log_channel="audit-antinuke", timeout_mins=rule.get("timeout_mins", 10), feature="bot_add"
                    )
            return

        # 2. Rate-limited vectors (channels, roles, bans, kicks)
        action_map = {
            discord.AuditLogAction.channel_create: "channel_create",
            discord.AuditLogAction.channel_delete: "channel_delete",
            discord.AuditLogAction.role_create: "role_create",
            discord.AuditLogAction.role_delete: "role_delete",
            discord.AuditLogAction.ban: "ban",
            discord.AuditLogAction.kick: "kick",
        }
        feat = action_map.get(action)
        if not feat:
            return
        if self.is_whitelisted(guild, culprit, feature=feat):
            return

        # Track spam channels/roles created or deleted by this actor
        if feat == "channel_create" and target_id is not None:
            self._nuke_created_channels.setdefault((gid, str(culprit.id)), set()).add(int(target_id))
        elif feat == "role_create" and target_id is not None:
            self._nuke_created_roles.setdefault((gid, str(culprit.id)), set()).add(int(target_id))
        elif feat == "channel_delete" and target_id is not None:
            self._nuke_deleted_targets.setdefault((gid, "channel", str(culprit.id)), set()).add(int(target_id))
        elif feat == "role_delete" and target_id is not None:
            self._nuke_deleted_targets.setdefault((gid, "role", str(culprit.id)), set()).add(int(target_id))

        ev_key = getattr(entry, "id", None) or (f"{feat}:{target_id}" if target_id is not None else None)
        triggered = self.record_action_and_check(guild.id, culprit.id, feat, event_key=ev_key)
        punished = False
        if triggered:
            cfg = self.get_security_config(gid)
            rule = cfg.get("limits", {}).get(feat, {})
            punishment = rule.get("punishment", "ban")
            tm = rule.get("timeout_mins", 10)
            reason_map = {
                "channel_create": "Anti-Nuke: Triggered channel creation limit (real-time gateway guard).",
                "channel_delete": "Anti-Nuke: Triggered channel deletion limit (real-time gateway guard).",
                "role_create": "Anti-Nuke: Triggered role creation limit (real-time gateway guard).",
                "role_delete": "Anti-Nuke: Triggered role deletion limit (real-time gateway guard).",
                "ban": "Anti-Nuke: Triggered mass-ban limit (real-time gateway guard).",
                "kick": "Anti-Nuke: Triggered mass-kick limit (real-time gateway guard).",
            }
            punished = await self.execute_punishment(
                guild, culprit, punishment, reason_map[feat],
                log_channel="audit-antinuke", timeout_mins=tm, feature=feat
            )
            if punished and feat == "channel_create":
                self._schedule_spam_channel_cleanup(guild, culprit.id)
            elif punished and feat == "role_create":
                self._schedule_spam_role_cleanup(guild, culprit.id)

        # Two-way catch-up restore: if CHANNEL_DELETE / ROLE_DELETE arrived BEFORE this audit log entry,
        # restore every deleted object captured from this nuker burst immediately!
        if feat == "channel_delete" and (triggered or self._is_culprit_being_stopped(gid, culprit.id)):
            del_bucket = self._recent_deleted_channels.get(gid, {})
            tracked_ids = self._nuke_deleted_targets.get((gid, "channel", str(culprit.id)), set())
            for tid in list(tracked_ids):
                cached = del_bucket.get(tid)
                if cached:
                    self._enqueue_channel_restore(guild, cached[1], culprit)
        elif feat == "role_delete" and (triggered or self._is_culprit_being_stopped(gid, culprit.id)):
            del_bucket = self._recent_deleted_roles.get(gid, {})
            tracked_ids = self._nuke_deleted_targets.get((gid, "role", str(culprit.id)), set())
            for tid in list(tracked_ids):
                cached = del_bucket.get(tid)
                if cached:
                    self._enqueue_role_restore(guild, cached[1], culprit)

    async def get_recent_audit_entry(
        self,
        guild: discord.Guild,
        action: discord.AuditLogAction,
        target_id=None,
        max_age_seconds: int = 25,
        wait_delay: float = 0.0,
        fallback_any_fresh: bool = False,
    ):
        """
        Zero-delay, Gateway-cache-first, lock-coalesced Audit Log resolver.
        1. Checks real-time WebSocket cache (on_audit_log_entry_create) in <0.01ms with 0 REST calls.
        2. Uses a per-(guild, action) asyncio.Lock + 0.7s snapshot cache (limit=25) so 200 simultaneous
           events only trigger ~1-2 REST calls instead of blinding Friday with 429 Too Many Requests!
        3. Explicitly reports 403 Forbidden / HTTP errors instead of swallowing them silently.
        """
        gid = str(guild.id)
        now_m = time.monotonic()

        # 1. Instant Gateway cache lookup (0ms, 0 API calls!)
        if target_id is not None:
            cached_t = self._gateway_audit_by_target.get((gid, action, str(target_id)))
            if cached_t and (now_m - cached_t[0]) <= max_age_seconds:
                return cached_t[1]

        if wait_delay > 0:
            await asyncio.sleep(wait_delay)
            now_m = time.monotonic()
            if target_id is not None:
                cached_t = self._gateway_audit_by_target.get((gid, action, str(target_id)))
                if cached_t and (now_m - cached_t[0]) <= max_age_seconds:
                    return cached_t[1]

        if fallback_any_fresh:
            rec_list = self._gateway_audit_recent.get((gid, action), [])
            for ts, entry in reversed(rec_list):
                if (now_m - ts) <= min(max_age_seconds, 15):
                    return entry

        # 2. Coalesced REST snapshot fetch (prevents 100x concurrent audit_logs 429 storms!)
        lock_key = (gid, action)
        lock = self._audit_locks.get(lock_key)
        if lock is None:
            lock = asyncio.Lock()
            self._audit_locks[lock_key] = lock

        async with lock:
            now_m = time.monotonic()
            # Re-check Gateway cache after acquiring lock
            if target_id is not None:
                cached_t = self._gateway_audit_by_target.get((gid, action, str(target_id)))
                if cached_t and (now_m - cached_t[0]) <= max_age_seconds:
                    return cached_t[1]

            entries = None
            snap = self._audit_cache.get(lock_key)
            if snap and (now_m - snap[0]) <= 0.7:
                entries = snap[1]
            else:
                try:
                    entries = [e async for e in guild.audit_logs(action=action, limit=25)]
                    self._audit_cache[lock_key] = (time.monotonic(), entries)
                except discord.Forbidden:
                    await self._alert_missing_audit_perm(guild)
                    return None
                except discord.HTTPException as http_err:
                    print(f"⚠️ [Anti-Nuke Audit Error] {guild.name} ({action}): HTTP {getattr(http_err, 'status', '?')} {http_err}")
                    return None
                except Exception as e:
                    print(f"⚠️ [Anti-Nuke Audit Error] {guild.name} ({action}): {e}")
                    return None

            now_utc = discord.utils.utcnow()
            first_fresh = None
            for entry in entries:
                age = (now_utc - entry.created_at).total_seconds()
                if age > max_age_seconds:
                    continue
                if first_fresh is None:
                    first_fresh = entry
                if target_id is not None:
                    entry_target_id = getattr(entry.target, 'id', None)
                    if str(entry_target_id) != str(target_id):
                        continue
                return entry
            if fallback_any_fresh and first_fresh is not None:
                return first_fresh
        return None

    # ───────────────────── Security Event Listeners ─────────────────────

    @commands.Cog.listener()
    async def on_guild_channel_delete(self, channel):
        guild = channel.guild
        gid = str(guild.id)
        # Always snapshot the deleted channel object immediately so late audit log entries can still restore it!
        self._remember_deleted_channel(gid, channel)
        burst_count = self._record_guild_burst(gid, "channel_delete", window=4.0)
        is_burst = burst_count >= 3

        entry = await self.get_recent_audit_entry(guild, discord.AuditLogAction.channel_delete, target_id=channel.id, fallback_any_fresh=is_burst)
        if not entry:
            # Critical: channels #1 and #2 often arrive a few ms BEFORE GUILD_AUDIT_LOG_ENTRY_CREATE!
            entry = await self.get_recent_audit_entry(guild, discord.AuditLogAction.channel_delete, target_id=channel.id, wait_delay=0.35, fallback_any_fresh=True)
        culprit = entry.user if entry else None

        # Ban / mitigate FIRST + queue guaranteed category-first auto-restore!
        if db.antinuke_active.get(gid, True) and culprit and not self.is_whitelisted(guild, culprit, feature="channel_delete"):
            ev_key = getattr(entry, "id", None) or f"channel_delete:{channel.id}"
            triggered = self.record_action_and_check(guild.id, culprit.id, 'channel_delete', event_key=ev_key)
            if triggered:
                cfg = self.get_security_config(gid)
                rule = cfg.get("limits", {}).get("channel_delete", {})
                await self.execute_punishment(guild, culprit, rule.get("punishment", "ban"), "Anti-Nuke: Triggered channel deletion limit.", log_channel="audit-antinuke", timeout_mins=rule.get("timeout_mins", 10), feature="channel_delete")
            if triggered or self._is_culprit_being_stopped(gid, culprit.id):
                self._enqueue_channel_restore(guild, channel, culprit)

        # Suppress noisy individual embeds during a burst so REST quota stays free for stopping the nuker
        if is_burst:
            now_m = time.monotonic()
            if now_m - self._burst_alerted.get((gid, "channel_delete"), 0.0) > 10.0:
                self._burst_alerted[(gid, "channel_delete")] = now_m
                await self.log_security_event(guild, "audit-antinuke", discord.Embed(
                    title="🚨 Channel Delete Burst Detected",
                    description=f"**{burst_count}** channels deleted within 4s. Per-channel logs throttled to preserve anti-nuke speed.\n**Suspect:** {culprit.mention if culprit else 'Resolving...'}",
                    color=discord.Color.red(),
                    timestamp=discord.utils.utcnow()
                ))
            return

        mod_str = self.format_actor(entry)
        embed = discord.Embed(
            title="📁 Channel Deleted",
            description=f"**Channel:** `#{channel.name}` (`{channel.id}`)\n**Deleted By:** {mod_str}",
            color=discord.Color.orange(),
            timestamp=discord.utils.utcnow()
        )
        await self.log_security_event(guild, "audit-channels", embed)

    @commands.Cog.listener()
    async def on_guild_channel_create(self, channel):
        guild = channel.guild
        gid = str(guild.id)
        burst_count = self._record_guild_burst(gid, "channel_create", window=4.0)
        is_burst = burst_count >= 3

        entry = await self.get_recent_audit_entry(guild, discord.AuditLogAction.channel_create, target_id=channel.id, fallback_any_fresh=is_burst)
        if not entry and is_burst:
            # One quick retry if audit log lags a fraction of a second behind the very first burst events
            entry = await self.get_recent_audit_entry(guild, discord.AuditLogAction.channel_create, target_id=channel.id, wait_delay=0.25, fallback_any_fresh=True)
        culprit = entry.user if entry else None

        # Track + Ban / mitigate FIRST before spending REST quota on logs!
        if db.antinuke_active.get(gid, True) and culprit and not self.is_whitelisted(guild, culprit, feature="channel_create"):
            self._nuke_created_channels.setdefault((gid, str(culprit.id)), set()).add(int(channel.id))
            ev_key = getattr(entry, "id", None) or f"channel_create:{channel.id}"
            if self.record_action_and_check(guild.id, culprit.id, 'channel_create', event_key=ev_key):
                cfg = self.get_security_config(gid)
                rule = cfg.get("limits", {}).get("channel_create", {})
                punished = await self.execute_punishment(guild, culprit, rule.get("punishment", "ban"), "Anti-Nuke: Triggered channel creation limit.", log_channel="audit-antinuke", timeout_mins=rule.get("timeout_mins", 10), feature="channel_create")
                if punished:
                    self._schedule_spam_channel_cleanup(guild, culprit.id)

        # Suppress noisy individual embeds during a burst so REST quota stays free for banning & cleanup!
        if is_burst:
            now_m = time.monotonic()
            if now_m - self._burst_alerted.get((gid, "channel_create"), 0.0) > 10.0:
                self._burst_alerted[(gid, "channel_create")] = now_m
                await self.log_security_event(guild, "audit-antinuke", discord.Embed(
                    title="🚨 Channel Creation Nuke Burst Detected",
                    description=f"**{burst_count}** channels created within 4s. Per-channel logs suppressed to maximize ban & cleanup speed.\n**Suspect:** {culprit.mention if culprit else 'Resolving...'}",
                    color=discord.Color.red(),
                    timestamp=discord.utils.utcnow()
                ))
            return

        # Keep Quarantine Hold deny overwrites synced onto newly created channels (skip the #quarantine appeal room!)
        q_rid = db.data.get("quarantine_role_ids", {}).get(gid)
        q_ch_id = str(db.data.get("quarantine_channel_ids", {}).get(gid, ""))
        if q_rid and str(q_rid).isdigit() and (not q_ch_id or str(channel.id) != q_ch_id):
            q_role = guild.get_role(int(q_rid))
            if q_role:
                try:
                    await channel.set_permissions(q_role, overwrite=self._quarantine_deny_overwrite(), reason="Quarantine Hold: auto-deny on new channel")
                except Exception:
                    pass

        mod_str = self.format_actor(entry)
        embed = discord.Embed(
            title="📁 Channel Created",
            description=f"**Channel:** {channel.mention} (`{channel.id}`)\n**Created By:** {mod_str}",
            color=discord.Color.blue(),
            timestamp=discord.utils.utcnow()
        )
        await self.log_security_event(guild, "audit-channels", embed)

    @commands.Cog.listener()
    async def on_guild_channel_update(self, before, after):
        guild = after.guild
        gid = str(guild.id)
        antinuke_on = db.antinuke_active.get(gid, True)

        # 1. Channel Rename
        if before.name != after.name:
            entry = await self.get_recent_audit_entry(guild, discord.AuditLogAction.channel_update, target_id=after.id)
            culprit = entry.user if entry else None
            mod_str = self.format_actor(entry, "Unknown / Unverified")
            embed = discord.Embed(
                title="📝 Channel Renamed",
                description=f"**Old Name:** `#{before.name}`\n**New Name:** {after.mention}\n**Updated By:** {mod_str}",
                color=discord.Color.blue(),
                timestamp=discord.utils.utcnow()
            )
            await self.log_security_event(guild, "audit-channels", embed)

            if antinuke_on and culprit and not self.is_whitelisted(guild, culprit, feature="channel_rename"):
                cfg = self.get_security_config(gid)
                rule = cfg.get("instant", {}).get("channel_rename", {})
                if rule.get("enabled", False):
                    try:
                        await after.edit(name=before.name, reason="Anti-Nuke: Reverting unauthorized channel rename.")
                    except Exception:
                        pass
                    tm = rule.get("timeout_mins", 10)
                    await self.execute_punishment(guild, culprit, rule.get("punishment", "kick"), "Instant Punishment: Channel rename violation.", log_channel="audit-antinuke", timeout_mins=tm, feature="channel_rename")

        # 2. Channel Topic Change
        old_topic = getattr(before, 'topic', None)
        new_topic = getattr(after, 'topic', None)
        if old_topic != new_topic:
            entry = await self.get_recent_audit_entry(guild, discord.AuditLogAction.channel_update, target_id=after.id)
            culprit = entry.user if entry else None
            mod_str = culprit.mention if culprit else "Unknown / Unverified"
            embed = discord.Embed(
                title="📝 Channel Topic Modified",
                description=f"**Channel:** {after.mention}\n**Updated By:** {mod_str}",
                color=discord.Color.blue(),
                timestamp=discord.utils.utcnow()
            )
            embed.add_field(name="Old Topic", value=f"`{old_topic[:1000]}`" if old_topic else "*None*", inline=False)
            embed.add_field(name="New Topic", value=f"`{new_topic[:1000]}`" if new_topic else "*None*", inline=False)
            await self.log_security_event(guild, "audit-channels", embed)

        # 3. Slowmode (Rate Limit) Change
        old_slow = getattr(before, 'slowmode_delay', 0)
        new_slow = getattr(after, 'slowmode_delay', 0)
        if old_slow != new_slow:
            entry = await self.get_recent_audit_entry(guild, discord.AuditLogAction.channel_update, target_id=after.id)
            culprit = entry.user if entry else None
            mod_str = culprit.mention if culprit else "Unknown / Unverified"
            embed = discord.Embed(
                title="⏱️ Channel Slowmode Modified",
                description=f"**Channel:** {after.mention}\n**Old Slowmode:** `{old_slow}s`\n**New Slowmode:** `{new_slow}s`\n**Updated By:** {mod_str}",
                color=discord.Color.blue(),
                timestamp=discord.utils.utcnow()
            )
            await self.log_security_event(guild, "audit-channels", embed)

        # 4. NSFW Age-Restriction Toggled
        if hasattr(before, 'is_nsfw') and hasattr(after, 'is_nsfw') and before.is_nsfw() != after.is_nsfw():
            entry = await self.get_recent_audit_entry(guild, discord.AuditLogAction.channel_update, target_id=after.id)
            culprit = entry.user if entry else None
            mod_str = culprit.mention if culprit else "Unknown / Unverified"
            embed = discord.Embed(
                title="🔞 Age-Restriction (NSFW) Toggled",
                description=f"**Channel:** {after.mention}\n**Status:** **{'Enabled' if after.is_nsfw() else 'Disabled'}**\n**Updated By:** {mod_str}",
                color=discord.Color.orange(),
                timestamp=discord.utils.utcnow()
            )
            await self.log_security_event(guild, "audit-channels", embed)

        # 5. Permission Overwrites Changes
        if hasattr(before, 'overwrites') and hasattr(after, 'overwrites') and before.overwrites != after.overwrites:
            before_targets = set(before.overwrites.keys())
            after_targets = set(after.overwrites.keys())
            
            created_targets = after_targets - before_targets
            deleted_targets = before_targets - after_targets
            common_targets = before_targets & after_targets

            entry = (
                await self.get_recent_audit_entry(guild, discord.AuditLogAction.overwrite_create, target_id=after.id) or
                await self.get_recent_audit_entry(guild, discord.AuditLogAction.overwrite_update, target_id=after.id) or
                await self.get_recent_audit_entry(guild, discord.AuditLogAction.overwrite_delete, target_id=after.id) or
                await self.get_recent_audit_entry(guild, discord.AuditLogAction.channel_update, target_id=after.id)
            )
            mod_str = entry.user.mention if entry and entry.user else "Unknown / Unverified"

            changes_desc = []
            for t in created_targets:
                changes_desc.append(f"➕ Added overwrites for {t.mention}")
            for t in deleted_targets:
                changes_desc.append(f"➖ Deleted overwrites for {t.mention}")
            for t in common_targets:
                b_ov = before.overwrites[t]
                a_ov = after.overwrites[t]
                if b_ov != a_ov:
                    b_allow, b_deny = b_ov.pair()
                    a_allow, a_deny = a_ov.pair()
                    diffs = []
                    for perm, val in a_allow:
                        if val and not getattr(b_allow, perm):
                            diffs.append(f"✅ `{perm.replace('_', ' ').title()}`")
                    for perm, val in a_deny:
                        if val and not getattr(b_deny, perm):
                            diffs.append(f"❌ `{perm.replace('_', ' ').title()}`")
                    for perm, val in b_allow:
                        if val and not getattr(a_allow, perm) and not getattr(a_deny, perm):
                            diffs.append(f"⚪ Reset `{perm.replace('_', ' ').title()}`")
                    for perm, val in b_deny:
                        if val and not getattr(a_deny, perm) and not getattr(a_allow, perm):
                            diffs.append(f"⚪ Reset `{perm.replace('_', ' ').title()}`")
                    if diffs:
                        changes_desc.append(f"✏️ **{t.mention}:** {', '.join(diffs[:6])}")

            if changes_desc:
                embed = discord.Embed(
                    title="🔒 Channel Permissions Modified",
                    description=f"**Channel:** {after.mention} (`#{after.name}`)\n**Modified By:** {mod_str}\n\n" + "\n".join(changes_desc[:8]),
                    color=discord.Color.dark_teal(),
                    timestamp=discord.utils.utcnow()
                )
                await self.log_security_event(guild, "audit-channels", embed)

    @commands.Cog.listener()
    async def on_guild_role_delete(self, role):
        guild = role.guild
        gid = str(guild.id)
        self._remember_deleted_role(gid, role)
        burst_count = self._record_guild_burst(gid, "role_delete", window=4.0)
        is_burst = burst_count >= 3

        entry = await self.get_recent_audit_entry(guild, discord.AuditLogAction.role_delete, target_id=role.id, fallback_any_fresh=is_burst)
        if not entry:
            entry = await self.get_recent_audit_entry(guild, discord.AuditLogAction.role_delete, target_id=role.id, wait_delay=0.35, fallback_any_fresh=True)
        culprit = entry.user if entry else None

        # Ban / mitigate FIRST + queue guaranteed auto-restore!
        # Deleting the active Quarantined role itself is always an instant Anti-Nuke trigger even if role_delete limit > 1.
        is_q_role_del = (str(db.data.get("quarantine_role_ids", {}).get(gid, "")) == str(role.id))
        if is_q_role_del and culprit and (culprit.id == guild.owner_id or culprit.id == self.bot.user.id or self.is_whitelisted(guild, culprit)):
            is_q_role_del = False
        if db.antinuke_active.get(gid, True) and culprit and (is_q_role_del or not self.is_whitelisted(guild, culprit, feature="role_delete")):
            ev_key = getattr(entry, "id", None) or f"role_delete:{role.id}"
            triggered = self.record_action_and_check(guild.id, culprit.id, 'role_delete', event_key=ev_key)
            if triggered or is_q_role_del:
                cfg = self.get_security_config(gid)
                rule = cfg.get("limits", {}).get("role_delete", {})
                punishment = rule.get("punishment", "ban")
                tm = rule.get("timeout_mins", 10)
                reason_txt = "Instant Punishment: Attempted to delete the active Quarantined role." if is_q_role_del else "Anti-Nuke: Triggered role deletion limit."
                await self.execute_punishment(guild, culprit, punishment, reason_txt, log_channel="audit-antinuke", timeout_mins=tm, feature=None if is_q_role_del else "role_delete")
            if triggered or is_q_role_del or self._is_culprit_being_stopped(gid, culprit.id):
                self._enqueue_role_restore(guild, role, culprit)

        # Suppress noisy individual embeds during a burst so REST quota stays free for stopping the nuker
        if is_burst:
            now_m = time.monotonic()
            if now_m - self._burst_alerted.get((gid, "role_delete"), 0.0) > 10.0:
                self._burst_alerted[(gid, "role_delete")] = now_m
                await self.log_security_event(guild, "audit-antinuke", discord.Embed(
                    title="🚨 Role Delete Burst Detected",
                    description=f"**{burst_count}** roles deleted within 4s. Per-role logs throttled to preserve anti-nuke speed.\n**Suspect:** {culprit.mention if culprit else 'Resolving...'}",
                    color=discord.Color.red(),
                    timestamp=discord.utils.utcnow()
                ))
            return

        mod_str = self.format_actor(entry)
        embed = discord.Embed(
            title="🛡️ Role Deleted",
            description=f"**Role:** `@{role.name}` (`{role.id}`)\n**Deleted By:** {mod_str}",
            color=discord.Color.orange(),
            timestamp=discord.utils.utcnow()
        )
        await self.log_security_event(guild, "audit-roles", embed)

    @commands.Cog.listener()
    async def on_guild_role_create(self, role):
        guild = role.guild
        gid = str(guild.id)

        # 1. Managed bot / integration roles (e.g. @AutoReacter created upon bot join)
        if role.managed:
            bot_str = "Managed Bot / Integration"
            if hasattr(role, 'tags') and role.tags and role.tags.bot_id:
                bot_mem = guild.get_member(role.tags.bot_id)
                bot_str = f"Managed Bot ({bot_mem.mention if bot_mem else f'<@{role.tags.bot_id}>'})"
            embed = discord.Embed(
                title="🛡️ Role Created",
                description=f"**Role:** {role.mention} (`{role.id}`)\n**Created By:** {bot_str}",
                color=discord.Color.blue(),
                timestamp=discord.utils.utcnow()
            )
            await self.log_security_event(guild, "audit-roles", embed)
            return

        burst_count = self._record_guild_burst(gid, "role_create", window=4.0)
        is_burst = burst_count >= 3

        # 2. Regular Roles: query fresh audit log matching THIS specific role ID
        entry = await self.get_recent_audit_entry(guild, discord.AuditLogAction.role_create, target_id=role.id, fallback_any_fresh=is_burst)
        culprit = entry.user if entry else None

        # Track + Ban / mitigate FIRST before spending REST quota on logs!
        if db.antinuke_active.get(gid, True) and culprit and not self.is_whitelisted(guild, culprit, feature="role_create"):
            self._nuke_created_roles.setdefault((gid, str(culprit.id)), set()).add(int(role.id))
            ev_key = getattr(entry, "id", None) or f"role_create:{role.id}"
            should_punish = self.record_action_and_check(guild.id, culprit.id, 'role_create', event_key=ev_key)
            if should_punish:
                cfg = self.get_security_config(gid)
                rule = cfg.get("limits", {}).get("role_create", {})
                punishment = rule.get("punishment", "ban")
                tm = rule.get("timeout_mins", 10)
                punished = await self.execute_punishment(guild, culprit, punishment, "Anti-Nuke: Triggered role creation limit.", log_channel="audit-antinuke", timeout_mins=tm, feature="role_create")
                if punished:
                    self._schedule_spam_role_cleanup(guild, culprit.id)

        if is_burst:
            now_m = time.monotonic()
            if now_m - self._burst_alerted.get((gid, "role_create"), 0.0) > 10.0:
                self._burst_alerted[(gid, "role_create")] = now_m
                await self.log_security_event(guild, "audit-antinuke", discord.Embed(
                    title="🚨 Role Creation Nuke Burst Detected",
                    description=f"**{burst_count}** roles created within 4s. Per-role logs suppressed to maximize ban & cleanup speed.\n**Suspect:** {culprit.mention if culprit else 'Resolving...'}",
                    color=discord.Color.red(),
                    timestamp=discord.utils.utcnow()
                ))
            return

        mod_str = self.format_actor(entry)
        embed = discord.Embed(
            title="🛡️ Role Created",
            description=f"**Role:** {role.mention} (`{role.id}`)\n**Created By:** {mod_str}",
            color=discord.Color.blue(),
            timestamp=discord.utils.utcnow()
        )
        await self.log_security_event(guild, "audit-roles", embed)

    @commands.Cog.listener()
    async def on_guild_role_update(self, before, after):
        guild = after.guild
        gid = str(guild.id)
        antinuke_on = db.antinuke_active.get(gid, True)
        
        # 1. Anti-Nuke: Check ANY newly added dangerous permission (closes bypass on roles
        # that already held mention_everyone / moderate_members!)
        newly_added_dangerous = self._newly_added_dangerous_perms(before.permissions, after.permissions)

        if newly_added_dangerous:
            entry = await self.get_recent_audit_entry(guild, discord.AuditLogAction.role_update, target_id=after.id)
            culprit = entry.user if entry else None
            is_immune = bool(culprit and self.is_whitelisted(guild, culprit, feature="dangerous_perms"))
            reverted = False

            if antinuke_on and not is_immune:
                try:
                    await after.edit(permissions=before.permissions, reason="Anti-Nuke: Reverting unauthorized dangerous role permission escalation.")
                    reverted = True
                except Exception:
                    pass

            added_label = ", ".join(f"`{p.replace('_', ' ').title()}`" for p in newly_added_dangerous)
            mod_str = self.format_actor(entry, "Unknown / Unverified")
            embed = discord.Embed(
                title="⚠️ Dangerous Role Permission Escalation" if not is_immune else "🛡️ Role Permissions Modified",
                description=f"**Role:** {after.mention}\n**Updated By:** {mod_str}\n**Added:** {added_label}{' (Reverted)' if reverted else ''}",
                color=discord.Color.red() if (antinuke_on and not is_immune) else discord.Color.blue(),
                timestamp=discord.utils.utcnow()
            )
            await self.log_security_event(guild, "audit-roles", embed)

            if antinuke_on and culprit and not is_immune:
                cfg = self.get_security_config(gid)
                rule = cfg.get("instant", {}).get("dangerous_perms", {})
                if rule.get("enabled", True):
                    tm = rule.get("timeout_mins", 10)
                    await self.execute_punishment(guild, culprit, rule.get("punishment", "strip_roles"), f"Instant Punishment: Dangerous role permission escalation ({', '.join(newly_added_dangerous)}).", log_channel="audit-antinuke", timeout_mins=tm, feature="dangerous_perms")
            return

        # 2. General Role Permission Updates Log (+ Quarantine role zero-perm lock!)
        if before.permissions.value != after.permissions.value:
            entry = await self.get_recent_audit_entry(guild, discord.AuditLogAction.role_update, target_id=after.id)
            culprit = entry.user if entry else None
            mod_str = culprit.mention if culprit else "Unknown / Unverified"

            is_q_role_upd = (str(db.data.get("quarantine_role_ids", {}).get(gid, "")) == str(after.id))
            if antinuke_on and is_q_role_upd and after.permissions.value != 0 and culprit and culprit.id != guild.owner_id and culprit.id != self.bot.user.id and not self.is_whitelisted(guild, culprit):
                try:
                    await after.edit(permissions=discord.Permissions.none(), reason="Anti-Nuke: Quarantined role must have zero permissions.")
                except Exception:
                    pass
                await self.log_security_event(guild, "audit-antinuke", discord.Embed(
                    title="🔒 Quarantined Role Permissions Reverted",
                    description=f"**Role:** {after.mention}\n**Updated By:** {mod_str}\nNon-empty permission bits added to the Quarantined role were reverted to `0`.",
                    color=discord.Color.orange(),
                    timestamp=discord.utils.utcnow()
                ))
                return

            added_perms = [p.replace('_', ' ').title() for p, val in after.permissions if val and not getattr(before.permissions, p)]
            revoked_perms = [p.replace('_', ' ').title() for p, val in before.permissions if val and not getattr(after.permissions, p)]

            embed = discord.Embed(
                title="🛡️ Role Permissions Modified",
                description=f"**Role:** {after.mention} (`@{after.name}`)\n**Updated By:** {mod_str}",
                color=discord.Color.blue(),
                timestamp=discord.utils.utcnow()
            )
            if added_perms:
                embed.add_field(name="➕ Granted Permissions", value=", ".join([f"`{p}`" for p in added_perms[:10]]), inline=False)
            if revoked_perms:
                embed.add_field(name="➖ Revoked Permissions", value=", ".join([f"`{p}`" for p in revoked_perms[:10]]), inline=False)
            await self.log_security_event(guild, "audit-roles", embed)

        # 3. Role Settings (Name, Color, Hoist, Mentionable)
        settings_diff = []
        if before.name != after.name:
            settings_diff.append(f"• **Name:** `@{before.name}` ➔ `@{after.name}`")
        if before.color != after.color:
            settings_diff.append(f"• **Color:** `{before.color}` ➔ `{after.color}`")
        if before.hoist != after.hoist:
            settings_diff.append(f"• **Display Separately:** `{'Yes' if after.hoist else 'No'}`")
        if before.mentionable != after.mentionable:
            settings_diff.append(f"• **Mentionable:** `{'Yes' if after.mentionable else 'No'}`")

        if settings_diff:
            entry = await self.get_recent_audit_entry(guild, discord.AuditLogAction.role_update, target_id=after.id)
            culprit = entry.user if entry else None
            mod_str = culprit.mention if culprit else "Unknown / Unverified"
            embed = discord.Embed(
                title="🛡️ Role Settings Updated",
                description=f"**Role:** {after.mention}\n**Updated By:** {mod_str}\n\n" + "\n".join(settings_diff),
                color=discord.Color.blurple(),
                timestamp=discord.utils.utcnow()
            )
            await self.log_security_event(guild, "audit-roles", embed)
            if before.name != after.name and antinuke_on and culprit and not self.is_whitelisted(guild, culprit, feature="role_rename"):
                cfg = self.get_security_config(gid)
                rule = cfg.get("instant", {}).get("role_rename", {})
                if rule.get("enabled", False):
                    try:
                        await after.edit(name=before.name, reason="Anti-Nuke: Reverting unauthorized role rename.")
                    except Exception:
                        pass
                    tm = rule.get("timeout_mins", 10)
                    await self.execute_punishment(guild, culprit, rule.get("punishment", "kick"), "Instant Punishment: Role rename violation.", log_channel="audit-antinuke", timeout_mins=tm, feature="role_rename")

    @commands.Cog.listener()
    async def on_member_update(self, before, after):
        guild = after.guild
        gid = str(guild.id)
        antinuke_on = db.antinuke_active.get(gid, True)

        # 1. Member Role Changes
        added_roles = [r for r in after.roles if r not in before.roles]
        removed_roles = [r for r in before.roles if r not in after.roles]

        if added_roles or removed_roles:
            entry = await self.get_recent_audit_entry(guild, discord.AuditLogAction.member_role_update, target_id=after.id)
            culprit = entry.user if entry else None

            # 1a. Quarantine Hold Bypass Protection (Wick-style):
            # If a quarantined member loses the Quarantined role or gains a dangerous role from a non-whitelisted actor,
            # re-quarantine the culprit AND quarantine the tampering actor immediately!
            hold_info = db.data.get("quarantine_holds", {}).get(gid, {}).get(str(after.id))
            is_authorized_release = self._releasing_quarantine.get((gid, str(after.id)), 0.0) > time.monotonic()
            if antinuke_on and hold_info and not is_authorized_release:
                q_rid = hold_info.get("q_role_id") or db.data.get("quarantine_role_ids", {}).get(gid)
                q_removed = bool(q_rid and any(str(r.id) == str(q_rid) for r in removed_roles))
                q_non_managed_added = any(not r.managed and not r.is_default() for r in added_roles)
                is_exempt_actor = bool(culprit and (culprit.id == self.bot.user.id or culprit.id == guild.owner_id or self.is_whitelisted(guild, culprit)))
                if (q_removed or q_non_managed_added) and not is_exempt_actor:
                    await self.quarantine_member(guild, after, getattr(self.bot.user, "id", 0), "Quarantine Hold Bypass Re-applied")
                    if culprit:
                        await self.execute_punishment(
                            guild, culprit, "quarantine",
                            f"Quarantine Hold Breach: Attempted to free/elevate quarantined user {after.name} ({after.id}).",
                            log_channel="audit-antinuke"
                        )
                    return

            # Check if dangerous roles were added to the member (synced with _is_dangerous_role!)
            dangerous_added = [r for r in added_roles if self._is_dangerous_role(r)]

            if antinuke_on and dangerous_added and culprit and not self.is_whitelisted(guild, culprit, feature="dangerous_role_add"):
                # Revert unauthorized dangerous role assignments
                revert_roles = [r for r in dangerous_added if r < guild.me.top_role]
                if revert_roles:
                    try:
                        await after.remove_roles(*revert_roles, reason="Anti-Nuke: Unauthorized dangerous role assignment revoked.")
                    except Exception:
                        pass

                embed = discord.Embed(
                    title="👑 Unauthorized Dangerous Role Added",
                    description=f"**Target:** {after.mention} (`{after.id}`)\n**Role(s):** {', '.join([r.mention for r in dangerous_added])} (Revoked)\n**Assigned By:** {culprit.mention} (`{culprit.id}`)",
                    color=discord.Color.red(),
                    timestamp=discord.utils.utcnow()
                )
                await self.log_security_event(guild, "audit-roles", embed)

                cfg = self.get_security_config(gid)
                rule = cfg.get("instant", {}).get("dangerous_role_add", {})
                if rule.get("enabled", True):
                    tm = rule.get("timeout_mins", 10)
                    await self.execute_punishment(guild, culprit, rule.get("punishment", "strip_roles"), "Instant Punishment: Unauthorized dangerous role assignment.", log_channel="audit-antinuke", timeout_mins=tm, feature="dangerous_role_add")
                return

            # Standard Member Roles Log
            mod_str = self.format_actor(entry, "Unknown / Integration")
            embed = discord.Embed(
                title="👤 Member Roles Updated",
                description=f"**Member:** {after.mention} (`{after.name}`)\n**Updated By:** {mod_str}",
                color=discord.Color.blurple(),
                timestamp=discord.utils.utcnow()
            )
            if added_roles:
                embed.add_field(name="➕ Roles Added", value=", ".join([r.mention for r in added_roles]), inline=False)
            if removed_roles:
                embed.add_field(name="➖ Roles Removed", value=", ".join([r.mention for r in removed_roles]), inline=False)
            await self.log_security_event(guild, "audit-roles", embed)

        # 2. Nickname Changes
        if before.nick != after.nick:
            entry = await self.get_recent_audit_entry(guild, discord.AuditLogAction.member_update, target_id=after.id)
            mod_str = self.format_actor(entry, after.mention)
            old_nick = before.nick or before.name
            new_nick = after.nick or after.name
            embed = discord.Embed(
                title="✏️ Member Nickname Changed",
                description=f"**Member:** {after.mention}\n**Old Nickname:** `{old_nick}`\n**New Nickname:** `{new_nick}`\n**Changed By:** {mod_str}",
                color=discord.Color.blue(),
                timestamp=discord.utils.utcnow()
            )
            await self.log_security_event(guild, "audit-members", embed)

        # 3. Timeout Applied or Cleared
        if before.timed_out_until != after.timed_out_until:
            entry = await self.get_recent_audit_entry(guild, discord.AuditLogAction.member_update, target_id=after.id)
            mod_str = self.format_actor(entry, "Unknown / System")
            now = discord.utils.utcnow()
            if after.timed_out_until and after.timed_out_until > now:
                expires_ts = int(after.timed_out_until.timestamp())
                raw_reason = entry.reason if entry and entry.reason else "No reason specified."
                clean_reason = re.sub(r'^\[Staff:[^\]]+\]\s*(?:via prefix:\s*)?', '', raw_reason).strip() or "No reason specified."
                embed = discord.Embed(
                    title="⏳ Member Timed Out",
                    description=f"**Member:** {after.mention} (`{after.name}`)\n**Timed Out By:** {mod_str}\n**Expires:** <t:{expires_ts}:R> (<t:{expires_ts}:F>)\n**Reason:** {clean_reason}",
                    color=discord.Color.orange(),
                    timestamp=discord.utils.utcnow()
                )
                await self.log_security_event(guild, "audit-timeouts", embed)
            elif before.timed_out_until and (not after.timed_out_until or after.timed_out_until <= now):
                raw_reason = entry.reason if entry and entry.reason else ""
                clean_reason = re.sub(r'^\[Staff:[^\]]+\]\s*(?:via prefix:\s*)?', '', raw_reason).strip()
                reason_line = f"\n**Reason:** {clean_reason}" if clean_reason else ""
                embed = discord.Embed(
                    title="⌛ Member Timeout Cleared",
                    description=f"**Member:** {after.mention} (`{after.name}`)\n**Cleared By:** {mod_str}{reason_line}",
                    color=discord.Color.green(),
                    timestamp=discord.utils.utcnow()
                )
                await self.log_security_event(guild, "audit-timeouts", embed)

    @commands.Cog.listener()
    async def on_member_ban(self, guild, user):
        gid = str(guild.id)
        entry = await self.get_recent_audit_entry(guild, discord.AuditLogAction.ban, target_id=user.id)
        culprit = entry.user if entry else None
        raw_reason = entry.reason if entry and entry.reason else "No reason specified."
        reason = re.sub(r'^\[Staff:[^\]]+\]\s*(?:via prefix:\s*)?', '', raw_reason).strip() or "No reason specified."
        mod_str = self.format_actor(entry, "Unknown / Integration")

        embed = discord.Embed(
            title="🔨 Member Banned",
            description=f"**User:** {user.mention} (`{user.name}` - `{user.id}`)\n**Banned By:** {mod_str}\n**Reason:** {reason}",
            color=discord.Color.red(),
            timestamp=discord.utils.utcnow()
        )
        if hasattr(user, 'display_avatar'):
            embed.set_thumbnail(url=user.display_avatar.url)
        await self.log_security_event(guild, "audit-banned", embed)

        if not db.antinuke_active.get(gid, True): return
        if not culprit: return
        if self.is_whitelisted(guild, culprit, feature="ban"): return
        ev_key = getattr(entry, "id", None) or f"ban:{user.id}"
        should_punish = self.record_action_and_check(guild.id, culprit.id, 'ban', event_key=ev_key)
        if should_punish:
            cfg = self.get_security_config(gid)
            rule = cfg.get("limits", {}).get("ban", {})
            punishment = rule.get("punishment", "ban")
            tm = rule.get("timeout_mins", 10)
            await self.execute_punishment(guild, culprit, punishment, "Anti-Nuke: Triggered mass-ban limit.", log_channel="audit-antinuke", timeout_mins=tm, feature="ban")

    @commands.Cog.listener()
    async def on_member_unban(self, guild: discord.Guild, user: discord.User):
        gid = str(guild.id)
        entry = await self.get_recent_audit_entry(guild, discord.AuditLogAction.unban, target_id=user.id)
        mod_str = self.format_actor(entry, "Unknown / Integration")
        raw_reason = entry.reason if entry and entry.reason else ""
        clean_reason = re.sub(r'^\[Staff:[^\]]+\]\s*(?:via prefix:\s*)?', '', raw_reason).strip()
        reason_line = f"\n**Reason:** {clean_reason}" if clean_reason else ""
        embed = discord.Embed(
            title="🔓 Member Unbanned",
            description=f"**User:** {user.mention} (`{user.name}` - `{user.id}`)\n**Unbanned By:** {mod_str}{reason_line}",
            color=discord.Color.green(),
            timestamp=discord.utils.utcnow()
        )
        if hasattr(user, 'display_avatar'):
            embed.set_thumbnail(url=user.display_avatar.url)
        await self.log_security_event(guild, "audit-banned", embed)

    @commands.Cog.listener()
    async def on_member_remove(self, member):
        guild = member.guild
        gid = str(guild.id)
        
        # Check if this removal was a kick
        entry = await self.get_recent_audit_entry(guild, discord.AuditLogAction.kick, target_id=member.id, max_age_seconds=10)
        culprit = entry.user if entry else None

        if culprit:
            raw_reason = entry.reason if entry.reason else "No reason provided."
            reason = re.sub(r'^\[Staff:[^\]]+\]\s*(?:via prefix:\s*)?', '', raw_reason).strip() or "No reason provided."
            mod_str = self.format_actor(entry, culprit.mention)
            embed = discord.Embed(
                title="👢 Member Kicked",
                description=f"**Member:** {member.mention} (`{member.name}` - `{member.id}`)\n**Kicked By:** {mod_str}\n**Reason:** {reason}",
                color=discord.Color.orange(),
                timestamp=discord.utils.utcnow()
            )
            embed.set_thumbnail(url=member.display_avatar.url)
            await self.log_security_event(guild, "audit-timeouts", embed)

            if db.antinuke_active.get(gid, True) and not self.is_whitelisted(guild, culprit, feature="kick"):
                ev_key = getattr(entry, "id", None) or f"kick:{member.id}"
                should_punish = self.record_action_and_check(guild.id, culprit.id, 'kick', event_key=ev_key)
                if should_punish:
                    cfg = self.get_security_config(gid)
                    rule = cfg.get("limits", {}).get("kick", {})
                    punishment = rule.get("punishment", "kick")
                    tm = rule.get("timeout_mins", 10)
                    await self.execute_punishment(guild, culprit, punishment, "Anti-Nuke: Triggered mass-kick limit.", log_channel="audit-antinuke", timeout_mins=tm, feature="kick")
        else:
            # Voluntary leave
            joined_str = f"<t:{int(member.joined_at.timestamp())}:R>" if member.joined_at else "Unknown"
            role_names = [r.name for r in member.roles if r.name != "@everyone"]
            roles_str = ", ".join(role_names[:10]) if role_names else "None"
            embed = discord.Embed(
                title="📤 Member Left Server",
                description=f"**Member:** {member.mention} (`{member.name}` - `{member.id}`)\n**Joined:** {joined_str}\n**Roles Held:** `{roles_str}`\n**Member Count:** **{guild.member_count}**",
                color=discord.Color.dark_grey(),
                timestamp=discord.utils.utcnow()
            )
            embed.set_thumbnail(url=member.display_avatar.url)
            await self.log_security_event(guild, "audit-members", embed)

    @commands.Cog.listener()
    async def on_member_join(self, member):
        guild = member.guild
        gid = str(guild.id)
        antinuke_on = db.antinuke_active.get(gid, True)
        cfg = self.get_security_config(gid)

        # 1. Anti-Bot Add Instant Protection
        if member.bot:
            if antinuke_on:
                rule = cfg.get("instant", {}).get("bot_add", {})
                if rule.get("enabled", True):
                    entry = await self.get_recent_audit_entry(guild, discord.AuditLogAction.bot_add, target_id=member.id)
                    if entry and entry.user:
                        inviter = entry.user
                        if not self.is_whitelisted(guild, inviter, feature="bot_add"):
                            try:
                                await member.kick(reason="Anti-Bot: Unauthorized bot addition.")
                            except Exception:
                                pass
                            tm = rule.get("timeout_mins", 10)
                            await self.execute_punishment(
                                guild, inviter, rule.get("punishment", "kick"),
                                f"Anti-Bot: Added unauthorized bot ({member.name}) without whitelist.",
                                log_channel="audit-antinuke",
                                timeout_mins=tm,
                                feature="bot_add"
                            )
            return

        # 1b. Quarantine Hold Leave-and-Rejoin Evasion Guard:
        # Immediately re-apply Quarantined role if an active hold exists for this joining member.
        hold_entry = db.data.get("quarantine_holds", {}).get(gid, {}).get(str(member.id))
        if antinuke_on and hold_entry:
            await self.quarantine_member(guild, member, getattr(self.bot.user, "id", 0), "Quarantine Hold persisted across leave/rejoin")
            try:
                now_qh = time.monotonic()
                if (now_qh - self._burst_alerted.get((gid, "q_rejoin"), 0.0)) >= 10.0:
                    self._burst_alerted[(gid, "q_rejoin")] = now_qh
                    await self.log_security_event(guild, "audit-antinuke", discord.Embed(
                        title="🔒 Quarantine Hold Re-Applied on Rejoin",
                        description=f"{member.mention} (`{member.id}`) left and rejoined while under Quarantine Hold. Quarantine was automatically restored.",
                        color=discord.Color.orange(),
                        timestamp=discord.utils.utcnow()
                    ))
            except Exception:
                pass
            return

        # 2. Lightweight Join-Gate (zero extra REST calls; active during raids or when explicitly opted in)
        antiraid = cfg.get("antiraid", {})
        now_m_jg = time.monotonic()
        in_raid_lockdown = now_m_jg < self._raid_lockdown_until.get(gid, 0.0)
        if antinuke_on and (antiraid.get("join_gate_enabled", False) or in_raid_lockdown):
            min_age_hrs = max(1.0, float(antiraid.get("min_account_age_hours", 24) or 24))
            acct_age_hrs = (discord.utils.utcnow() - member.created_at).total_seconds() / 3600.0
            is_default_avatar = getattr(member, "avatar", None) is None
            suspicious_name = bool(re.search(r'(discord\.gg/|nitro|free\s*robux|\d{5,}$)', (member.name or "").lower()))
            flagged = (acct_age_hrs < min_age_hrs) and (antiraid.get("join_gate_enabled", False) or is_default_avatar or suspicious_name)
            if flagged and not self.is_whitelisted(guild, member):
                try:
                    await member.kick(reason=f"Join-Gate: New account ({acct_age_hrs:.1f}h old < {min_age_hrs:g}h).")
                    if (now_m_jg - self._burst_alerted.get((gid, "joingate"), 0.0)) >= 10.0:
                        self._burst_alerted[(gid, "joingate")] = now_m_jg
                        jg_emb = discord.Embed(
                            title="🚪 Join-Gate Blocked Account",
                            description=f"**Account:** `{member.name}` (`{member.id}`)\n**Age:** `{acct_age_hrs:.1f}h` (min `{min_age_hrs:g}h`)\n**Default Avatar:** `{is_default_avatar}` • **Raid Lockdown:** `{in_raid_lockdown}`",
                            color=discord.Color.orange(),
                            timestamp=discord.utils.utcnow()
                        )
                        await self.log_security_event(guild, "audit-antiraid", jg_emb)
                    return
                except Exception:
                    pass

        # 3. Anti-Raid Join Flood Protection (runs BEFORE join logs so 100-bot raids never spam audit-members!)
        in_raid_burst = False
        if antinuke_on and antiraid.get("enabled", True):
            now = time.time()
            window = float(antiraid.get("time_window", 10) or 10)
            threshold = max(2, int(antiraid.get("join_threshold", 5) or 5))

            wave = self.recent_joins.setdefault(gid, [])
            wave.append((now, member.id))
            wave[:] = [(t, uid) for t, uid in wave if now - t <= window]
            in_raid_burst = len(wave) >= threshold

            if in_raid_burst:
                action = antiraid.get("action", "lockdown")
                tm = max(1, int(antiraid.get("timeout_mins", 10) or 10))
                lockdown_applied = False

                # Real native Discord lockdown: pauses invites & DMs server-wide for 30 min in 1 API call!
                # Only record cooldown AFTER guild.edit() succeeds so transient errors never lock out retries.
                now_m = time.monotonic()
                if action == "lockdown" and now_m >= self._raid_lockdown_until.get(gid, 0.0):
                    try:
                        until_dt = discord.utils.utcnow() + datetime.timedelta(minutes=30)
                        await guild.edit(
                            invites_disabled_until=until_dt,
                            dms_disabled_until=until_dt,
                            reason="Anti-Raid: Automated 30m server lockdown (invites & DMs paused)."
                        )
                        self._raid_lockdown_until[gid] = now_m + 1800.0
                        lockdown_applied = True
                    except Exception as e:
                        # Non-Community servers reject invites_disabled_until; raise verification level as fallback
                        try:
                            cur_ver = getattr(guild, "verification_level", None)
                            if cur_ver is not None and cur_ver < discord.VerificationLevel.high:
                                await guild.edit(
                                    verification_level=discord.VerificationLevel.high,
                                    reason="Anti-Raid fallback lockdown: Raised verification level."
                                )
                                self._raid_lockdown_until[gid] = now_m + 1800.0
                                lockdown_applied = True
                        except Exception:
                            print(f"⚠️ [Anti-Raid Lockdown] {guild.name}: {e}")

                # Retroactively sweep ALL joiners in the raid wave (60s TTL map prevents stale permanent skips!)
                swept_bucket = self._raid_swept_map.setdefault(gid, {})
                if len(swept_bucket) > 200:
                    swept_bucket = {k: v for k, v in swept_bucket.items() if (now_m - v) < 60.0}
                    self._raid_swept_map[gid] = swept_bucket

                swept_now = 0
                swept_records = []
                for _, raider_id in list(wave):
                    last_sw = swept_bucket.get(raider_id, 0.0)
                    if last_sw and (now_m - last_sw) < 60.0:
                        continue
                    swept_bucket[raider_id] = now_m
                    raider = guild.get_member(raider_id)
                    if not raider or self.is_whitelisted(guild, raider):
                        continue
                    try:
                        if action == "ban":
                            await raider.ban(reason="Anti-Raid: Mass join velocity surge.", delete_message_seconds=3600)
                            swept_records.append((raider, "BAN", "Anti-Raid: Mass join velocity surge."))
                        elif action == "timeout":
                            await raider.timeout(datetime.timedelta(minutes=tm), reason="Anti-Raid: Mass join velocity surge.")
                            swept_records.append((raider, "TIMEOUT", f"({tm}m) Anti-Raid: Mass join velocity surge."))
                        else:
                            await raider.kick(reason="Anti-Raid: Mass join velocity surge (wave swept).")
                            swept_records.append((raider, "KICK", "Anti-Raid: Mass join velocity surge (wave swept)."))
                        swept_now += 1
                    except Exception:
                        pass

                # Log swept raiders post-action so /case history includes Anti-Raid actions without slowing wave sweeps.
                if swept_records and case_store is not None:
                    try:
                        bot_user = getattr(self.bot, "user", None)
                        mod_id = bot_user.id if bot_user else 0
                        mod_name = f"{bot_user.name} (Auto)" if bot_user else "Friday (Auto)"
                        for r_member, r_act, r_reason in swept_records:
                            try:
                                if r_act == "BAN":
                                    await case_store.deactivate_active_tempbans_async(guild.id, r_member.id)
                                await case_store.add_case_async(
                                    guild_id=guild.id,
                                    action=r_act,
                                    target_id=r_member.id,
                                    target_name=getattr(r_member, "name", str(r_member.id)),
                                    mod_id=mod_id,
                                    mod_name=mod_name,
                                    reason=r_reason,
                                )
                            except Exception:
                                pass
                    except Exception:
                        pass

                # Throttle raid embeds (1 per 10s) so a 50-bot raid never floods REST quota!
                if (now_m - self._burst_alerted.get((gid, "antiraid"), 0.0)) >= 10.0:
                    self._burst_alerted[(gid, "antiraid")] = now_m
                    embed = discord.Embed(
                        title="🚨 ANTI-RAID TRIGGERED: MASS JOIN SURGE",
                        description=(
                            f"Detected **{len(wave)} joins** in {window:g} seconds!\n"
                            f"**Action:** `{action.upper()}`"
                            + (" (Lockdown active!)" if lockdown_applied else "")
                            + f"\n**Wave Members Swept:** `{swept_now}`\n"
                            f"**Latest Raider:** {member.mention} (`{member.id}`)"
                        ),
                        color=discord.Color.red(),
                        timestamp=discord.utils.utcnow()
                    )
                    await self.log_security_event(guild, "audit-antiraid", embed)
                    try:
                        live_monitor.record_security(guild.id)
                        live_monitor.log_event(
                            guild.id, "antinuke",
                            f"Anti-Raid wave stopped ({len(wave)} joins/{window:g}s)",
                            f"action={action} swept={swept_now} lockdown={lockdown_applied}",
                            level="danger", actor=str(member.id)
                        )
                    except Exception:
                        pass

        # 4. Standard Member Join Log to audit-members (throttled during active raids to save REST quota)
        if in_raid_burst or in_raid_lockdown:
            if (time.monotonic() - self._burst_alerted.get((gid, "join_log"), 0.0)) < 10.0:
                return
            self._burst_alerted[(gid, "join_log")] = time.monotonic()
        created_ts = int(member.created_at.timestamp())
        embed = discord.Embed(
            title="📥 Member Joined",
            description=f"**Member:** {member.mention} (`{member.name}` - `{member.id}`)\n**Account Created:** <t:{created_ts}:R> (<t:{created_ts}:D>)\n**Member Count:** **{guild.member_count}**",
            color=discord.Color.green(),
            timestamp=discord.utils.utcnow()
        )
        embed.set_thumbnail(url=member.display_avatar.url)
        await self.log_security_event(guild, "audit-members", embed)

    async def _record_heat_panic_trip(self, guild: discord.Guild, gid: str, uid: str, now_h: float) -> bool:
        """Records a spam trip (fast or heat) and activates 60s Panic Mode when 3+ distinct users trip within 20s."""
        panic_active = now_h < self._heat_panic_until.get(gid, 0.0)
        trips = self._heat_panic_trips.setdefault(gid, deque(maxlen=20))
        trips.append((now_h, uid))
        recent_trip_users = {u for t, u in trips if (now_h - t) <= 20.0}
        if len(recent_trip_users) >= 3 and not panic_active:
            self._heat_panic_until[gid] = now_h + 60.0
            panic_active = True
            if (now_h - self._burst_alerted.get((gid, "heat_panic"), 0.0)) >= 60.0:
                self._burst_alerted[(gid, "heat_panic")] = now_h
                try:
                    await self.log_security_event(guild, "audit-antispam", discord.Embed(
                        title="🔥 Anti-Spam Heat Panic Mode",
                        description=f"**{len(recent_trip_users)}** users tripped spam thresholds within 20s — tightening heat threshold by **30%** for **60s**.",
                        color=discord.Color.red(),
                        timestamp=discord.utils.utcnow()
                    ))
                except Exception:
                    pass
        return panic_active

    async def _handle_webhook_spam(self, guild: discord.Guild, channel, webhook_id: int, reason: str, window: float = 4.0):
        """Purge messages from a spamming rogue webhook and delete the webhook itself (deduplicated)."""
        gid = str(guild.id)
        key = (gid, str(webhook_id))
        if key in self._webhook_spam_inflight:
            return
        self._webhook_spam_inflight.add(key)
        deleted_wh = False
        purged = 0
        try:
            # 1. Delete the rogue webhook FIRST to stop further messages immediately
            try:
                webhooks = await guild.webhooks()
                for wh in webhooks:
                    if str(wh.id) == str(webhook_id):
                        await wh.delete(reason=f"Anti-Nuke: {reason}")
                        deleted_wh = True
                        break
            except Exception as e:
                print(f"⚠️ [Anti-Spam Webhook Delete] {e}")

            # 2. Purge recent spam messages from this webhook
            now_ts = time.time()
            try:
                msgs = await channel.purge(
                    limit=50,
                    check=lambda m: getattr(m, "webhook_id", None) == webhook_id and (now_ts - m.created_at.timestamp()) <= max(window + 15, 20)
                )
                purged = len(msgs)
            except Exception:
                pass

            embed = discord.Embed(
                title="🚨 Rogue Webhook Spam Stopped",
                description=(
                    f"**Webhook ID:** `{webhook_id}`\n"
                    f"**Channel:** {channel.mention}\n"
                    f"**Reason:** {reason}\n"
                    f"**Webhook Deleted:** {'✅ Yes' if deleted_wh else '⚠️ Could not delete'}\n"
                    f"**Messages Purged:** `{purged}`"
                ),
                color=discord.Color.red(),
                timestamp=discord.utils.utcnow()
            )
            await self.log_security_event(guild, "audit-antinuke", embed)
            try:
                live_monitor.record_security(guild.id)
                live_monitor.log_event(
                    guild.id, "antinuke",
                    f"Webhook spam blocked ({webhook_id})",
                    f"{reason} · deleted={deleted_wh} purged={purged}",
                    level="danger", actor=f"webhook:{webhook_id}"
                )
            except Exception:
                pass
        finally:
            self._webhook_spam_inflight.discard(key)

    @commands.Cog.listener()
    async def on_message(self, message):
        if not message.guild:
            return
        guild = message.guild
        gid = str(guild.id)
        author = message.author
        if self.bot.user and author.id == self.bot.user.id:
            return
        if not db.antinuke_active.get(gid, True):
            return
        cfg = self.get_security_config(gid)
        antispam = cfg.get("antispam", {})

        # ── Branch A: Webhook Spam Guard (webhooks always have author.bot == True!) ──
        webhook_id = getattr(message, "webhook_id", None)
        if webhook_id:
            if not antispam.get("enabled", True):
                return
            now = time.time()
            window = float(antispam.get("time_window", 2) or 2)
            rate_limit = max(2, int(antispam.get("rate_limit", 4) or 4))
            dup_limit = max(2, int(antispam.get("duplicate_limit", 3) or 3))
            wh_key = f"wh:{webhook_id}"
            bucket = self.message_tracker.setdefault(gid, {}).setdefault(wh_key, [])
            msg_id = getattr(message, "id", None)
            if not (msg_id and any(len(e) > 2 and e[2] == msg_id for e in bucket)):
                bucket.append((now, (message.content or "").strip().lower(), msg_id, bool(getattr(message, "mention_everyone", False))))
            bucket[:] = [e for e in bucket if now - e[0] <= window]

            reason = None
            if len(bucket) >= rate_limit:
                reason = f"Webhook spam flood ({len(bucket)} messages in {window}s)"
            elif sum(1 for e in bucket if len(e) > 3 and e[3]) >= 2:
                reason = "Webhook @everyone/@here ping raid"
            elif len(bucket) >= dup_limit:
                last_c = [e[1] for e in bucket[-dup_limit:] if len(e[1]) > 2]
                if len(last_c) >= dup_limit and len(set(last_c)) == 1:
                    reason = "Webhook duplicate message flood"
            if reason:
                self.message_tracker[gid][wh_key] = []
                await self._handle_webhook_spam(guild, message.channel, webhook_id, reason, window=window)
            return

        # ── Branch B: Bot Spam / Cross-Channel / Ping-Raid Guard (3-Tier Verified Bot Aware) ──
        # Verified public bots (OwO, Dank Memer, Carl-bot, Dyno, etc.) are exempt from single-channel
        # rate/duplicate game spam, but remain strictly guarded against @everyone raids, 5+ channel
        # spreads, and ALL channel/role/webhook Anti-Nuke actions. Unverified bots stay strictly guarded.
        if getattr(author, "bot", False):
            if self.is_whitelisted(guild, author) or self.is_whitelisted(guild, author, feature="antispam"):
                return
            if not antispam.get("enabled", True):
                return
            now = time.time()
            uid = str(author.id)
            window = float(antispam.get("time_window", 2) or 2)
            rate_limit = max(6, int(antispam.get("rate_limit", 4) or 4) + 2)
            dup_limit = max(4, int(antispam.get("duplicate_limit", 3) or 3) + 1)
            newline_limit = max(2, int(antispam.get("newline_limit", 4) or 4))

            pub_flags = getattr(author, "public_flags", None)
            is_verified_bot = bool(getattr(pub_flags, "verified_bot", False))
            is_command_reply = bool(
                getattr(message, "interaction", None)
                or getattr(message, "interaction_metadata", None)
                or getattr(message, "reference", None)
            )

            mention_rule = cfg.get("limits", {}).get("mention", {})
            raw_content = message.content or ""
            total_mentions = max(
                len(message.mentions) + len(message.role_mentions),
                len(re.findall(r'<@!?\d+>', raw_content)) + len(re.findall(r'<@&\d+>', raw_content))
            )
            mention_limit = int(mention_rule.get("limit", 5) or 5)
            ch_id = getattr(message.channel, "id", 0)
            is_ev = bool(getattr(message, "mention_everyone", False))

            bucket = self.message_tracker.setdefault(gid, {}).setdefault(uid, [])
            msg_id = getattr(message, "id", None)
            if not (msg_id and any(len(e) > 2 and e[2] == msg_id for e in bucket)):
                bucket.append((now, raw_content.strip().lower(), msg_id, is_ev, ch_id, is_command_reply))
            track_window = max(window, 6.0)
            bucket[:] = [e for e in bucket if now - e[0] <= track_window]

            recent = [e for e in bucket if now - e[0] <= window]
            unsolicited = [e for e in recent if not (len(e) > 5 and e[5])]
            distinct_channels = {e[4] for e in recent if len(e) > 4 and e[4]}
            ev_count = sum(1 for e in bucket if len(e) > 3 and e[3])

            reason = None
            if is_verified_bot:
                # Verified bots (OwO, Dank Memer, etc.): ONLY catch real compromised-bot raid patterns!
                recent_3s_chs = {e[4] for e in bucket if (now - e[0] <= 3.0) and len(e) > 4 and e[4]}
                if ev_count >= 2:
                    reason = f"Verified bot @everyone/@here ping raid ({ev_count} pings in 6s)"
                elif len(recent_3s_chs) >= 5:
                    reason = f"Verified bot cross-channel raid ({len(recent_3s_chs)} channels in 3s)"
            else:
                raw_lines = [ln.strip() for ln in raw_content.splitlines() if ln.strip()]
                if is_ev:
                    reason = "Unverified bot @everyone/@here ping"
                elif mention_rule.get("enabled", True) and total_mentions >= mention_limit:
                    reason = f"Bot mass-mention flood ({total_mentions} mentions in one message)"
                elif len(distinct_channels) >= 4:
                    reason = f"Bot cross-channel spam raid ({len(distinct_channels)} channels in {window}s)"
                elif len(unsolicited) >= rate_limit:
                    reason = f"Bot spam flood ({len(unsolicited)} unsolicited messages in {window}s)"
                elif len(unsolicited) >= dup_limit:
                    last_c = [e[1] for e in unsolicited[-dup_limit:] if len(e[1]) > 2]
                    if len(last_c) >= dup_limit and len(set(last_c)) == 1:
                        reason = "Bot repeated identical message flood"
                elif not is_command_reply and len(raw_lines) >= newline_limit * 2:
                    reason = f"Bot paragraph/newline flood ({len(raw_lines)} lines)"

            if reason:
                self.message_tracker[gid][uid] = []
                # Ban with delete_message_seconds=3600 so Discord wipes ALL spam across ALL channels in 1 call!
                await self.execute_punishment(
                    guild, author, "ban",
                    f"Anti-Nuke Spam Shield: {reason}",
                    log_channel="audit-antinuke", feature="antispam",
                    delete_message_seconds=3600
                )
            return

        # Resolve human author to Member if uncached
        if not isinstance(author, discord.Member) and guild:
            cached_author = guild.get_member(author.id)
            if cached_author:
                author = cached_author
            else:
                try:
                    author = await guild.fetch_member(author.id)
                except Exception:
                    pass

        # Check if author is Server Owner, Bot, or explicitly Whitelisted
        is_owner_or_bot = (author.id == guild.owner_id or author.id == self.bot.user.id)
        is_immune = is_owner_or_bot or self.is_whitelisted(guild, author)

        # 1. Detect Only: Anti Invite Link (Auto-Delete & Log)
        if cfg.get("detect", {}).get("invite_link", {}).get("enabled", True) and self.invite_regex.search(message.content):
            if not is_immune and not self.is_whitelisted(guild, author, feature="invite_link"):
                deleted = await self.safe_delete_violating_message(message, violation_label="Invite Link")
                try:
                    resp_tpl = db.custom_responses.get(gid, {}).get("security_invite_warn", "🔗 {member}, discord invite links are not allowed in this server.")
                    warn_text = resp_tpl.replace("{member}", author.mention)
                    if not deleted:
                        warn_text += " *(⚠️ Warning: Discord API rejected the deletion — check bot permissions)*"
                    warn_msg = await message.channel.send(warn_text)
                    await warn_msg.delete(delay=5)
                except Exception:
                    pass
                embed = discord.Embed(
                    title="🔗 Invite Link Removed" if deleted else "🔗 Invite Link Detected (Deletion Blocked)",
                    description=f"**User:** {author.mention}\n**Channel:** {message.channel.mention}\n**Content:** `{message.content[:200]}`",
                    color=discord.Color.orange() if deleted else discord.Color.red(),
                    timestamp=discord.utils.utcnow()
                )
                await self.log_security_event(guild, "audit-antispam", embed)
                return

        # Designated media-only channel check
        media_channels = [str(x) for x in getattr(db, "media_channels", {}).get(gid, [])]
        is_media_channel = str(message.channel.id) in media_channels

        # 2. Detect Only: Anti GIF (Auto-Delete & Log)
        # Note: When Anti-GIF is turned on, ALL non-immune members (regardless of embed/link permissions)
        # are forbidden from sending GIFs.
        anti_gif_cfg = cfg.get("detect", {}).get("anti_gif", {})
        if not is_media_channel and anti_gif_cfg.get("enabled", False) and self.has_gif_content(message):
            can_send_gif = is_immune or self.is_whitelisted(guild, author, feature="anti_gif")
            if not can_send_gif:
                deleted = await self.safe_delete_violating_message(message, violation_label="GIF Content")
                try:
                    resp_tpl = db.custom_responses.get(gid, {}).get("security_gif_warn", "🎞️ {member}, GIFs are not allowed in this server.")
                    warn_text = resp_tpl.replace("{member}", author.mention)
                    if not deleted:
                        warn_text += " *(⚠️ Warning: Discord API rejected the deletion — check bot permissions)*"
                    warn_msg = await message.channel.send(warn_text)
                    await warn_msg.delete(delay=5)
                except Exception:
                    pass
                embed = discord.Embed(
                    title="🎞️ GIF Removed" if deleted else "🎞️ GIF Detected (Deletion Blocked)",
                    description=f"**User:** {author.mention}\n**Channel:** {message.channel.mention}\n**Content:** `{message.content[:200]}`",
                    color=discord.Color.orange() if deleted else discord.Color.red(),
                    timestamp=discord.utils.utcnow()
                )
                await self.log_security_event(guild, "audit-antispam", embed)
                return

        # 3. Detect Only: Anti Link (Auto-Delete & Log)
        anti_link_cfg = cfg.get("detect", {}).get("anti_link", {})
        if anti_link_cfg.get("enabled", True):
            raw_links = self.link_regex.findall(message.content)
            if raw_links:
                cleaned_links = []
                for rl in raw_links:
                    cl = re.sub(r'^[<\(\[\{`"\']+|[>,\)\]\}\.!?:;`"\']+$', '', rl.strip())
                    if cl:
                        cleaned_links.append(cl)

                non_invite_links = [l for l in cleaned_links if not self.invite_regex.search(l)]
                if non_invite_links:
                    media_exts = ('.png', '.jpg', '.jpeg', '.gif', '.mp4', '.mov', '.webm', '.webp', '.heic', '.mkv', '.avi')
                    media_hosts = ("tenor.com", "giphy.com", "imgur.com", "cdn.discordapp.com", "media.discordapp.net", "youtube.com", "youtu.be", "tiktok.com", "streamable.com")
                    is_all_media_links = is_media_channel and all(
                        any(ext in l.lower() for ext in media_exts) or any(host in l.lower() for host in media_hosts)
                        for l in non_invite_links
                    )
                    can_send_all_links = is_immune or is_all_media_links or self.is_whitelisted(guild, author, feature="anti_link")
                    if not can_send_all_links:
                        is_gif_whitelisted = is_immune or self.is_whitelisted(guild, author, feature="anti_gif")
                        has_embed_perm = self.member_has_embed_permission(author, message.channel)

                        gif_links = [l for l in non_invite_links if self.is_gif_url(l)]
                        non_gif_links = [l for l in non_invite_links if not self.is_gif_url(l)]

                        if (self.has_gif_content(message) or len(gif_links) > 0) and not non_gif_links:
                            is_only_gif = True
                        elif self.has_gif_content(message) and len(non_invite_links) == 1:
                            gif_links = non_invite_links
                            non_gif_links = []
                            is_only_gif = True
                        else:
                            is_only_gif = False

                        # If the message contains non-GIF links, embed_links permission does NOT allow external links!
                        # Only immune or anti_link whitelisted can send external links.
                        # If the message contains ONLY GIF links:
                        # Members with embed_links permission (or anti_gif whitelisted) are ALLOWED to send GIFs!
                        # Members WITHOUT embed_links permission are DELETED and WARNED!
                        allow_gifs_in_link = bool(anti_link_cfg.get("allow_gifs", True))
                        if is_only_gif and ((allow_gifs_in_link and has_embed_perm) or is_gif_whitelisted):
                            pass  # GIF authorized by allow_gifs + role's Embed Links permission
                        else:
                            deleted = await self.safe_delete_violating_message(message, violation_label="External Link" if non_gif_links else "GIF Link")
                            try:
                                if is_only_gif:
                                    resp_tpl = (
                                        "🎞️ {member}, GIF links are not allowed in this server."
                                        if not allow_gifs_in_link
                                        else "🎞️ {member}, you need the **Embed Links** permission to send GIFs in this server."
                                    )
                                else:
                                    resp_tpl = db.custom_responses.get(gid, {}).get("security_link_warn", "🔗 {member}, external links are not allowed in this server.")
                                warn_text = resp_tpl.replace("{member}", author.mention)
                                if not deleted:
                                    warn_text += " *(⚠️ Warning: Discord API rejected the deletion — check bot permissions)*"
                                warn_msg = await message.channel.send(warn_text)
                                await warn_msg.delete(delay=5)
                            except Exception:
                                pass
                            embed = discord.Embed(
                                title=("🔗 Link Removed" if non_gif_links else "🎞️ GIF Link Removed") if deleted else ("🔗 Link Detected (Deletion Blocked)" if non_gif_links else "🎞️ GIF Link Detected (Deletion Blocked)"),
                                description=f"**User:** {author.mention}\n**Channel:** {message.channel.mention}\n**Content:** `{message.content[:200]}`",
                                color=discord.Color.orange() if deleted else discord.Color.red(),
                                timestamp=discord.utils.utcnow()
                            )
                            await self.log_security_event(guild, "audit-antispam", embed)
                            return

        # Whitelist protects administrative commands & punishments
        if is_immune or self.is_whitelisted(guild, author, feature="antispam"):
            return

        # 4. Anti-Mention Limit (count BOTH unique mentions AND repeated raw <@id> / <@&id> tags!
        # Previously, discord.py deduplicated message.mentions so pinging @user 15x counted as 1.)
        mention_rule = cfg.get("limits", {}).get("mention", {})
        if mention_rule.get("enabled", True):
            raw_content = message.content or ""
            raw_user_mentions = re.findall(r'<@!?\d+>', raw_content)
            raw_role_mentions = re.findall(r'<@&\d+>', raw_content)
            unique_mentions = len(message.mentions) + len(message.role_mentions)
            raw_mentions = len(raw_user_mentions) + len(raw_role_mentions)
            total_mentions = max(unique_mentions, raw_mentions)
            mention_limit = int(mention_rule.get("limit", 5) or 5)
            # Smart repeated-mention check: if next message within 8s pings the SAME user(s)/role(s)
            # with matching or very similar text, catch it even if spaced slower than the 2s window!
            repeated_mention_hit = False
            if raw_user_mentions or raw_role_mentions:
                m_targets = frozenset(raw_user_mentions + raw_role_mentions)
                norm_txt = re.sub(r'\s+', ' ', raw_content.strip().lower())
                mk = (gid, str(author.id))
                now_m = time.monotonic()
                prev = self._last_mention_msg.get(mk)
                if prev and (now_m - prev[2]) <= 8.0 and (m_targets & prev[0]):
                    sim = difflib.SequenceMatcher(None, norm_txt, prev[1]).ratio()
                    if norm_txt == prev[1] or sim >= 0.75:
                        repeated_mention_hit = True
                self._last_mention_msg[mk] = (m_targets, norm_txt, now_m)
            if total_mentions >= mention_limit or repeated_mention_hit:
                if self.is_whitelisted(guild, author, feature="mention"):
                    return
                try:
                    await message.delete()
                except Exception:
                    pass
                punishment = mention_rule.get("punishment", "timeout")
                tm = mention_rule.get("timeout_mins", 10)
                m_reason = (
                    "Anti-Mention: Repeated matching mention message within 8s."
                    if (repeated_mention_hit and total_mentions < mention_limit)
                    else f"Anti-Mention: Exceeded mass mention limit ({total_mentions} mentions in one message)."
                )
                await self.execute_punishment(guild, author, punishment, m_reason, log_channel="audit-antispam", timeout_mins=tm, feature="mention")
                return

        # 5. Anti-Spam Rate Flood, Duplicate Flood & Anti-Paragraph (Shift+Enter vertical wall)
        antispam = cfg.get("antispam", {})
        if antispam.get("enabled", True):
            now = time.time()
            uid = str(author.id)
            window = antispam.get("time_window", 4)
            rate_limit = antispam.get("rate_limit", 5)
            burst_window = float(antispam.get("burst_window", 2) or 2)
            burst_limit = max(2, int(antispam.get("burst_limit", 4) or 4))
            dup_limit = antispam.get("duplicate_limit", 3)
            newline_limit = max(2, int(antispam.get("newline_limit", 4) or 4))
            action = antispam.get("action", "timeout")
            tm = antispam.get("timeout_mins", 2)

            # 5a. Anti-Paragraph / Newline Flood (catches Shift+Enter walls like 4+ short/repeated lines in 1 msg)
            raw_lines = [ln.strip() for ln in (message.content or "").splitlines() if ln.strip()]
            if len(raw_lines) >= newline_limit:
                short_lines = [ln for ln in raw_lines if len(ln.split()) <= 4]
                line_counts = {}
                for ln in raw_lines:
                    low = ln.lower()
                    line_counts[low] = line_counts.get(low, 0) + 1
                max_repeat = max(line_counts.values(), default=1)
                if len(short_lines) >= newline_limit or len(raw_lines) >= (newline_limit * 2) or max_repeat >= 3:
                    try:
                        await message.delete()
                    except Exception:
                        pass
                    try:
                        resp_para = db.custom_responses.get(gid, {}).get("security_spam_warn", "⚠️ {member}, please don't spam vertical lines / paragraphs!")
                        warn_msg = await message.channel.send(resp_para.replace("{member}", author.mention))
                        await warn_msg.delete(delay=5)
                    except Exception:
                        pass
                    await self._record_heat_panic_trip(guild, gid, uid, time.monotonic())
                    await self.execute_punishment(
                        guild,
                        author,
                        action,
                        f"Anti-Spam: Paragraph/newline flood ({len(raw_lines)} lines, {len(short_lines)} short lines, max repeat {max_repeat}x).",
                        log_channel="audit-antispam",
                        timeout_mins=tm
                    )
                    return

            if gid not in self.message_tracker:
                self.message_tracker[gid] = {}
            if uid not in self.message_tracker[gid]:
                self.message_tracker[gid][uid] = []

            # Deduplicate by message ID so that re-evaluations never double-count
            msg_id = getattr(message, "id", None)
            already_tracked = False
            if msg_id:
                already_tracked = any(len(entry) > 2 and entry[2] == msg_id for entry in self.message_tracker[gid][uid])

            ch_id = getattr(message.channel, "id", 0)
            is_ev = bool(getattr(message, "mention_everyone", False))
            if not already_tracked:
                self.message_tracker[gid][uid].append((now, message.content.strip().lower(), msg_id, is_ev, ch_id))

            track_window = max(window, 6.0)
            self.message_tracker[gid][uid] = [entry for entry in self.message_tracker[gid][uid] if now - entry[0] <= track_window]

            entries_all = self.message_tracker[gid][uid]
            entries = [e for e in entries_all if now - e[0] <= window]

            # Self-bot / compromised user-token raid guards (ban + wipe ALL channels in 1 Discord call!)
            ev_count = sum(1 for e in entries_all if len(e) > 3 and e[3])
            distinct_channels = {e[4] for e in entries if len(e) > 4 and e[4]}
            if ev_count >= 2:
                self.message_tracker[gid][uid] = []
                await self.execute_punishment(
                    guild, author, "ban",
                    f"Anti-Nuke Self-Bot Shield: {ev_count} @everyone/@here pings within 6s.",
                    log_channel="audit-antinuke", feature="antispam",
                    delete_message_seconds=3600
                )
                return
            if len(distinct_channels) >= 4:
                self.message_tracker[gid][uid] = []
                await self.execute_punishment(
                    guild, author, "ban",
                    f"Anti-Nuke Self-Bot Shield: Cross-channel spam raid ({len(distinct_channels)} channels in {window}s).",
                    log_channel="audit-antinuke", feature="antispam",
                    delete_message_seconds=3600
                )
                return

            # Check dual-window rate flood: fast burst (4 in 2s) OR sustained (5 in 4s)
            burst_entries = [e for e in entries_all if now - e[0] <= burst_window]
            hit_burst = len(burst_entries) >= burst_limit
            hit_sustained = len(entries) >= rate_limit
            if hit_burst or hit_sustained:
                purge_win = burst_window if hit_burst else window
                spam_reason = (
                    f"Anti-Spam: Burst flood ({len(burst_entries)} messages in {burst_window:g}s)."
                    if hit_burst
                    else f"Anti-Spam: Sent {len(entries)} messages in {window}s."
                )
                try:
                    await message.channel.purge(limit=25, check=lambda m: m.author.id == author.id and (now - m.created_at.timestamp()) <= purge_win + 5)
                except Exception:
                    pass
                try:
                    resp_spam = db.custom_responses.get(gid, {}).get("security_spam_warn", "⚠️ {member}, please slow down! Spamming is not permitted.")
                    warn_msg = await message.channel.send(resp_spam.replace("{member}", author.mention))
                    await warn_msg.delete(delay=5)
                except Exception:
                    pass
                await self._record_heat_panic_trip(guild, gid, uid, time.monotonic())
                await self.execute_punishment(guild, author, action, spam_reason, log_channel="audit-antispam", timeout_mins=tm)
                self.message_tracker[gid][uid] = []
                return

            # Check duplicate message flood
            if len(entries) >= dup_limit:
                contents = [e[1] for e in entries[-dup_limit:] if len(e[1]) > 2]
                if len(contents) >= dup_limit and len(set(contents)) == 1:
                    try:
                        await message.channel.purge(limit=20, check=lambda m: m.author.id == author.id and (now - m.created_at.timestamp()) <= window + 10)
                    except Exception:
                        pass
                    try:
                        resp_spam = db.custom_responses.get(gid, {}).get("security_spam_warn", "⚠️ {member}, please slow down! Spamming is not permitted.")
                        warn_msg = await message.channel.send(resp_spam.replace("{member}", author.mention))
                        await warn_msg.delete(delay=5)
                    except Exception:
                        pass
                    await self._record_heat_panic_trip(guild, gid, uid, time.monotonic())
                    dup_chs = {e[4] for e in entries[-dup_limit:] if len(e) > 4 and e[4]}
                    if len(dup_chs) >= 3:
                        await self.execute_punishment(
                            guild, author, "ban",
                            f"Anti-Nuke Self-Bot Shield: Identical flood across {len(dup_chs)} channels.",
                            log_channel="audit-antinuke", feature="antispam",
                            delete_message_seconds=3600
                        )
                    else:
                        await self.execute_punishment(guild, author, action, "Anti-Spam: Repeated identical message flood.", log_channel="audit-antispam", timeout_mins=tm)
                    self.message_tracker[gid][uid] = []
                    return

            # 6. Lightweight Decaying Heat Engine (catches slow-drip heavy spam + multi-user Panic Mode)
            if antispam.get("heat_enabled", True) and not getattr(author, "bot", False):
                now_h = time.monotonic()
                if (now_h - self._last_heat_prune) > 120.0:
                    self._last_heat_prune = now_h
                    for h_gid in list(self._spam_heat.keys()):
                        self._spam_heat[h_gid] = {u: v for u, v in self._spam_heat[h_gid].items() if (now_h - v[1]) < 60.0}
                        if not self._spam_heat[h_gid]:
                            del self._spam_heat[h_gid]

                decay = max(0.3, float(antispam.get("heat_decay_per_sec", 1.2) or 1.2))
                base_thr = max(5.0, float(antispam.get("heat_threshold", 10.0) or 10.0))
                panic_active = now_h < self._heat_panic_until.get(gid, 0.0)
                eff_thr = base_thr * (0.7 if panic_active else 1.0)

                prev_heat, prev_ts = self._spam_heat.setdefault(gid, {}).get(uid, (0.0, now_h))
                decayed = max(0.0, prev_heat - decay * max(0.0, now_h - prev_ts))

                content_str = message.content or ""
                msg_heat = 1.5
                msg_heat += min(4.0, len(getattr(message, "mentions", []) or []) * 0.8)
                msg_heat += min(3.0, max(0, content_str.count("\n") - 2) * 0.6)
                msg_heat += min(2.1, len(getattr(message, "attachments", []) or []) * 0.7)
                if len(entries_all) >= 2 and entries_all[-1][1] and entries_all[-1][1] == entries_all[-2][1]:
                    msg_heat += 2.5

                new_heat = decayed + msg_heat
                self._spam_heat[gid][uid] = (new_heat, now_h)

                if new_heat >= eff_thr:
                    self._spam_heat[gid].pop(uid, None)
                    panic_now = await self._record_heat_panic_trip(guild, gid, uid, now_h)
                    try:
                        await message.channel.purge(limit=15, check=lambda m: m.author.id == author.id and (now - m.created_at.timestamp()) <= 15.0)
                    except Exception:
                        pass
                    try:
                        resp_spam = db.custom_responses.get(gid, {}).get("security_spam_warn", "⚠️ {member}, please slow down! Spamming is not permitted.")
                        warn_msg = await message.channel.send(resp_spam.replace("{member}", author.mention))
                        await warn_msg.delete(delay=5)
                    except Exception:
                        pass
                    await self.execute_punishment(
                        guild, author, action,
                        f"Anti-Spam Heat Engine: Score {new_heat:.1f}/{eff_thr:.1f}" + (" [PANIC]" if (panic_active or panic_now) else ""),
                        log_channel="audit-antispam", timeout_mins=tm
                    )
                    return

    @commands.Cog.listener()
    async def on_message_edit(self, before, after):
        """Re-run security checks when a message is edited OR when Discord appends embed metadata.
        Also logs content edits to 'audit-edits'."""
        if not after.guild or after.author.bot:
            return

        # 1. Log message text edits to audit-edits
        if before.content != after.content and before.content:
            embed = discord.Embed(
                title="✏️ Message Edited",
                description=f"**Author:** {after.author.mention} (`{after.author.name}`)\n**Channel:** {after.channel.mention} | [Jump to Message]({after.jump_url})",
                color=discord.Color.gold(),
                timestamp=discord.utils.utcnow()
            )
            embed.add_field(name="Before", value=before.content[:1024] or "*No text*", inline=False)
            embed.add_field(name="After", value=after.content[:1024] or "*No text*", inline=False)
            embed.set_footer(text=f"Author ID: {after.author.id} • Message ID: {after.id}")
            await self.log_security_event(after.guild, "audit-edits", embed)

        # 2. Re-run security checks only on real human edits (content or attachments changed)
        content_changed = before.content != after.content
        attachment_changed = len(before.attachments) != len(after.attachments)
        embed_added = len(after.embeds) > len(before.embeds)

        if content_changed or attachment_changed:
            await self.on_message(after)
        elif embed_added:
            # Automated Discord link/GIF embed unfurl:
            # Never re-run anti-spam, anti-mention, or rate limits on automated unfurls.
            cfg = self.get_security_config(str(after.guild.id))
            anti_gif_cfg = cfg.get("detect", {}).get("anti_gif", {})
            anti_link_cfg = cfg.get("detect", {}).get("anti_link", {})
            if self.has_gif_content(after):
                edit_author = after.author
                if not isinstance(edit_author, discord.Member) and after.guild:
                    edit_author = after.guild.get_member(after.author.id) or after.author
                media_channels = [str(x) for x in getattr(db, "media_channels", {}).get(str(after.guild.id), [])]
                is_media_channel = str(after.channel.id) in media_channels
                is_immune = (edit_author.id == after.guild.owner_id or edit_author.id == self.bot.user.id or self.is_whitelisted(after.guild, edit_author, feature="anti_gif"))
                is_link_whitelisted = self.is_whitelisted(after.guild, edit_author, feature="anti_link")
                has_embed_perm = self.member_has_embed_permission(edit_author, after.channel)
                # If Anti-GIF is ON: block everyone except immune / designated media channels
                if anti_gif_cfg.get("enabled", False):
                    if not is_media_channel and not is_immune:
                        await self.safe_delete_violating_message(after, violation_label="GIF Content")
                # If Anti-Link is ON (and Anti-GIF is OFF): honor allow_gifs, embed_links, media channels, and anti_link whitelist
                elif anti_link_cfg.get("enabled", True):
                    allow_gifs_in_link = bool(anti_link_cfg.get("allow_gifs", True))
                    if not is_media_channel and not is_immune and not is_link_whitelisted and not (allow_gifs_in_link and has_embed_perm):
                        await self.safe_delete_violating_message(after, violation_label="GIF Content")

    @commands.Cog.listener()
    async def on_voice_state_update(self, member: discord.Member, before: discord.VoiceState, after: discord.VoiceState):
        """Comprehensive Voice Channel audit logger: joins, leaves, moves, server mute/deafen, streaming, camera."""
        guild = member.guild
        if not guild: return

        # 1. Joined VC
        if before.channel is None and after.channel is not None:
            embed = discord.Embed(
                title="🔊 Voice Channel Joined",
                description=f"**Member:** {member.mention} (`{member.name}`)\n**Channel:** {after.channel.mention} (`{after.channel.name}`)",
                color=discord.Color.green(),
                timestamp=discord.utils.utcnow()
            )
            embed.set_thumbnail(url=member.display_avatar.url)
            await self.log_security_event(guild, "audit-voice", embed)

        # 2. Left VC
        elif before.channel is not None and after.channel is None:
            embed = discord.Embed(
                title="🔇 Voice Channel Left",
                description=f"**Member:** {member.mention} (`{member.name}`)\n**Channel:** `#{before.channel.name}`",
                color=discord.Color.dark_red(),
                timestamp=discord.utils.utcnow()
            )
            embed.set_thumbnail(url=member.display_avatar.url)
            await self.log_security_event(guild, "audit-voice", embed)

        # 3. Switched / Moved VC
        elif before.channel is not None and after.channel is not None and before.channel.id != after.channel.id:
            entry = await self.get_recent_audit_entry(guild, discord.AuditLogAction.member_move, max_age_seconds=5, wait_delay=0.5)
            mover = entry.user if entry else None
            moved_by_str = f"\n**Moved By:** {mover.mention}" if mover and mover.id != member.id else ""
            embed = discord.Embed(
                title="🔀 Voice Channel Switched",
                description=f"**Member:** {member.mention} (`{member.name}`)\n**From:** `#{before.channel.name}`\n**To:** {after.channel.mention} (`{after.channel.name}`){moved_by_str}",
                color=discord.Color.blurple(),
                timestamp=discord.utils.utcnow()
            )
            embed.set_thumbnail(url=member.display_avatar.url)
            await self.log_security_event(guild, "audit-voice", embed)

        # 4. Server Mute
        if before.mute != after.mute:
            entry = await self.get_recent_audit_entry(guild, discord.AuditLogAction.member_update, target_id=member.id)
            culprit = entry.user if entry else None
            mod_str = culprit.mention if culprit else "Unknown / Unverified"
            chan_name = f" in {after.channel.mention}" if after.channel else ""
            embed = discord.Embed(
                title="🎙️ Member Server Muted" if after.mute else "🎙️ Member Server Unmuted",
                description=f"**Member:** {member.mention} (`{member.name}`){chan_name}\n**Action:** `{'Server Muted' if after.mute else 'Server Unmuted'}`\n**Moderator:** {mod_str}",
                color=discord.Color.red() if after.mute else discord.Color.green(),
                timestamp=discord.utils.utcnow()
            )
            await self.log_security_event(guild, "audit-voice", embed)

        # 5. Server Deafen
        if before.deaf != after.deaf:
            entry = await self.get_recent_audit_entry(guild, discord.AuditLogAction.member_update, target_id=member.id)
            culprit = entry.user if entry else None
            mod_str = culprit.mention if culprit else "Unknown / Unverified"
            chan_name = f" in {after.channel.mention}" if after.channel else ""
            embed = discord.Embed(
                title="🎧 Member Server Deafened" if after.deaf else "🎧 Member Server Undeafened",
                description=f"**Member:** {member.mention} (`{member.name}`){chan_name}\n**Action:** `{'Server Deafened' if after.deaf else 'Server Undeafened'}`\n**Moderator:** {mod_str}",
                color=discord.Color.red() if after.deaf else discord.Color.green(),
                timestamp=discord.utils.utcnow()
            )
            await self.log_security_event(guild, "audit-voice", embed)

        # 6. Screen Share / Stream
        if before.self_stream != after.self_stream:
            curr_ch = after.channel or before.channel
            embed = discord.Embed(
                title="📺 Screen Share Started" if after.self_stream else "📺 Screen Share Stopped",
                description=f"**Member:** {member.mention} (`{member.name}`)\n**Channel:** {curr_ch.mention if curr_ch else 'Voice'}",
                color=discord.Color.purple(),
                timestamp=discord.utils.utcnow()
            )
            await self.log_security_event(guild, "audit-voice", embed)

        # 7. Video Camera
        if before.self_video != after.self_video:
            curr_ch = after.channel or before.channel
            embed = discord.Embed(
                title="📷 Camera Turned On" if after.self_video else "📷 Camera Turned Off",
                description=f"**Member:** {member.mention} (`{member.name}`)\n**Channel:** {curr_ch.mention if curr_ch else 'Voice'}",
                color=discord.Color.teal(),
                timestamp=discord.utils.utcnow()
            )
            await self.log_security_event(guild, "audit-voice", embed)

    @commands.Cog.listener()
    async def on_raw_message_edit(self, payload: discord.RawMessageUpdateEvent):
        """Catch message updates (e.g. Discord resolving Tenor/Giphy GIF picker embeds)
        even if the original message was not in discord.py's internal cache."""
        if not payload.guild_id:
            return
        if payload.cached_message:
            return  # Handled by on_message_edit
        channel = self.bot.get_channel(payload.channel_id)
        if not channel or not hasattr(channel, "fetch_message"):
            return
        try:
            msg = await channel.fetch_message(payload.message_id)
            if msg and not msg.author.bot:
                await self.on_message(msg)
        except Exception:
            pass

    @commands.Cog.listener()
    async def on_message_delete(self, message):
        if not message.guild or message.author.bot: return
        guild = message.guild
        gid = str(guild.id)
        cfg = self.get_security_config(gid)

        # Ghost Ping Detection (when Anti-Nuke/Security active)
        if db.antinuke_active.get(gid, True) and cfg.get("detect", {}).get("ghost_ping", {}).get("enabled", True):
            raw_del = message.content or ""
            raw_has_ping = bool(re.search(r'<@!?&?\d+>', raw_del))
            if (message.mentions or message.role_mentions or raw_has_ping) and not self.is_whitelisted(guild, message.author):
                mention_tokens = [m.mention for m in message.mentions] + [r.mention for r in message.role_mentions]
                if not mention_tokens:
                    mention_tokens = list(dict.fromkeys(re.findall(r'<@!?&?\d+>', raw_del)))
                mentions_str = ", ".join(mention_tokens)
                embed = discord.Embed(
                    title="👻 Ghost Ping Detected",
                    description=f"**Author:** {message.author.mention}\n**Channel:** {message.channel.mention}\n**Pings Mentioned:** {mentions_str}\n**Original Content:** `{message.content[:250]}`",
                    color=discord.Color.dark_purple(),
                    timestamp=discord.utils.utcnow()
                )
                await self.log_security_event(guild, "audit-antispam", embed)

        # Standard Deleted Message Log (always active)
        timestamp = discord.utils.utcnow().strftime("%B %d, %Y at %I:%M %p UTC")
        embed = discord.Embed(title="🗑️ Message Deleted", color=discord.Color.red())
        embed.add_field(name="Author", value=message.author.mention, inline=True)
        embed.add_field(name="Channel", value=message.channel.mention, inline=True)
        content_val = message.content[:1024] if message.content else "*No text*"
        if getattr(message, "attachments", None):
            att_list = ", ".join(f"`{a.filename}`" for a in message.attachments[:5])
            content_val = f"{content_val}\n**Attachments:** {att_list}" if message.content else f"**Attachments:** {att_list}"
        embed.add_field(name="Content", value=content_val[:1024], inline=False)
        embed.set_footer(text=f"Author ID: {message.author.id} • Deleted on {timestamp}")
        await self.log_security_event(guild, "audit-deleted", embed)

    @commands.Cog.listener()
    async def on_bulk_message_delete(self, messages: list):
        """Log bulk message purges (/purge, !purge) to audit-deleted."""
        if not messages:
            return
        sample = messages[0]
        guild = getattr(sample, "guild", None)
        channel = getattr(sample, "channel", None)
        if not guild or not channel:
            return

        entry = await self.get_recent_audit_entry(guild, discord.AuditLogAction.message_bulk_delete, target_id=channel.id, wait_delay=0.5)
        mod_str = self.format_actor(entry, "Staff / Purge")

        preview_lines = []
        for m in messages[-5:]:
            if m.author:
                txt = (m.content or "[Attachment/Embed]").replace("\n", " ")[:60]
                preview_lines.append(f"• **{m.author.display_name}:** {txt}")

        embed = discord.Embed(
            title="🗑️ Bulk Messages Purged",
            description=(
                f"**Channel:** {channel.mention}\n"
                f"**Messages Deleted:** `{len(messages)}`\n"
                f"**Purged By:** {mod_str}"
            ),
            color=discord.Color.red(),
            timestamp=discord.utils.utcnow()
        )
        if preview_lines:
            embed.add_field(name="Recent Sample", value="\n".join(preview_lines)[:1024], inline=False)
        await self.log_security_event(guild, "audit-deleted", embed)

    @commands.Cog.listener()
    async def on_guild_update(self, before, after):
        gid = str(after.id)
        antinuke_on = db.antinuke_active.get(gid, True)
        cfg = self.get_security_config(gid)

        entry = await self.get_recent_audit_entry(after, discord.AuditLogAction.guild_update)
        culprit = entry.user if entry else None
        mod_str = self.format_actor(entry, "Unknown / Unverified")

        # Server Rename
        if before.name != after.name:
            embed = discord.Embed(
                title="🏰 Server Renamed",
                description=f"**Old Name:** `{before.name}`\n**New Name:** `{after.name}`\n**Modified By:** {mod_str}",
                color=discord.Color.orange(),
                timestamp=discord.utils.utcnow()
            )
            await self.log_security_event(after, "audit-antinuke", embed)
            if antinuke_on and culprit and not self.is_whitelisted(after, culprit, feature="server_rename"):
                rule = cfg.get("instant", {}).get("server_rename", {})
                if rule.get("enabled", True):
                    try:
                        await after.edit(name=before.name, reason="Anti-Nuke: Reverting unauthorized server rename.")
                    except Exception:
                        pass
                    tm = rule.get("timeout_mins", 10)
                    await self.execute_punishment(after, culprit, rule.get("punishment", "kick"), "Instant Punishment: Server rename violation.", timeout_mins=tm, feature="server_rename")

        # Vanity URL Change (Anti-Vanity Theft!)
        old_vanity = getattr(before, "vanity_url_code", None)
        new_vanity = getattr(after, "vanity_url_code", None)
        if old_vanity != new_vanity:
            embed = discord.Embed(
                title="🚨 Vanity URL Modified",
                description=f"**Old Vanity:** `{old_vanity or 'None'}`\n**New Vanity:** `{new_vanity or 'None'}`\n**Modified By:** {mod_str}",
                color=discord.Color.red(),
                timestamp=discord.utils.utcnow()
            )
            await self.log_security_event(after, "audit-antinuke", embed)
            if antinuke_on and culprit and not self.is_whitelisted(after, culprit, feature="vanity_change"):
                rule = cfg.get("instant", {}).get("vanity_change", {})
                if rule.get("enabled", False):
                    tm = rule.get("timeout_mins", 10)
                    await self.execute_punishment(after, culprit, rule.get("punishment", "ban"), "Instant Punishment: Unauthorized vanity URL modification.", timeout_mins=tm, feature="vanity_change")

        # Server Icon Change
        if before.icon != after.icon:
            embed = discord.Embed(
                title="🖼️ Server Icon Modified",
                description=f"**Modified By:** {mod_str}",
                color=discord.Color.orange(),
                timestamp=discord.utils.utcnow()
            )
            await self.log_security_event(after, "audit-antinuke", embed)
            if antinuke_on and culprit and not self.is_whitelisted(after, culprit, feature="server_icon"):
                rule = cfg.get("instant", {}).get("server_icon", {})
                if rule.get("enabled", True):
                    tm = rule.get("timeout_mins", 10)
                    await self.execute_punishment(after, culprit, rule.get("punishment", "kick"), "Instant Punishment: Server icon modification.", timeout_mins=tm, feature="server_icon")

        # Server Banner Change
        if before.banner != after.banner:
            embed = discord.Embed(
                title="🖼️ Server Banner Modified",
                description=f"**Modified By:** {mod_str}",
                color=discord.Color.blue(),
                timestamp=discord.utils.utcnow()
            )
            await self.log_security_event(after, "audit-server", embed)

        # Server Setting Changes (AFK, Verification, Notifications, System Channel)
        server_diff = []
        if before.afk_channel != after.afk_channel:
            old_afk = before.afk_channel.mention if before.afk_channel else "None"
            new_afk = after.afk_channel.mention if after.afk_channel else "None"
            server_diff.append(f"• **AFK Channel:** {old_afk} ➔ {new_afk}")
        if before.afk_timeout != after.afk_timeout:
            server_diff.append(f"• **AFK Timeout:** `{before.afk_timeout}s` ➔ `{after.afk_timeout}s`")
        if before.verification_level != after.verification_level:
            server_diff.append(f"• **Verification Level:** `{str(before.verification_level).title()}` ➔ `{str(after.verification_level).title()}`")
        if before.default_notifications != after.default_notifications:
            server_diff.append(f"• **Default Notifications:** `{str(before.default_notifications).title()}` ➔ `{str(after.default_notifications).title()}`")
        if before.system_channel != after.system_channel:
            old_sys = before.system_channel.mention if before.system_channel else "None"
            new_sys = after.system_channel.mention if after.system_channel else "None"
            server_diff.append(f"• **System Channel:** {old_sys} ➔ {new_sys}")
        if getattr(before, 'description', None) != getattr(after, 'description', None):
            server_diff.append("• **Server Description Updated**")

        if server_diff:
            embed = discord.Embed(
                title="⚙️ Server Settings Modified",
                description=f"**Modified By:** {mod_str}\n\n" + "\n".join(server_diff),
                color=discord.Color.blurple(),
                timestamp=discord.utils.utcnow()
            )
            await self.log_security_event(after, "audit-server", embed)

    @commands.Cog.listener()
    async def on_guild_emojis_update(self, guild, before, after):
        gid = str(guild.id)
        antinuke_on = db.antinuke_active.get(gid, True)
        cfg = self.get_security_config(gid)

        # 1. Emoji Delete
        if len(after) < len(before):
            deleted = [e for e in before if e.id not in [a.id for a in after]]
            del_names = ", ".join([f":{e.name}:" for e in deleted])
            entry = await self.get_recent_audit_entry(guild, discord.AuditLogAction.emoji_delete)
            culprit = entry.user if entry else None
            del_str = self.format_actor(entry, "Unknown / Unverified")

            embed = discord.Embed(
                title="💔 Emoji Deleted",
                description=f"**Emojis:** {del_names}\n**Deleted By:** {del_str}",
                color=discord.Color.orange(),
                timestamp=discord.utils.utcnow()
            )
            await self.log_security_event(guild, "audit-server", embed)
            if antinuke_on and culprit and not self.is_whitelisted(guild, culprit, feature="emoji_delete"):
                rule = cfg.get("instant", {}).get("emoji_delete", {})
                if rule.get("enabled", False):
                    tm = rule.get("timeout_mins", 10)
                    await self.execute_punishment(guild, culprit, rule.get("punishment", "kick"), "Instant Punishment: Emoji deletion violation.", log_channel="audit-antinuke", timeout_mins=tm, feature="emoji_delete")

        # 2. Emoji Create
        elif len(after) > len(before):
            created = [e for e in after if e.id not in [b.id for b in before]]
            c_names = ", ".join([f":{e.name}:" for e in created])
            entry = await self.get_recent_audit_entry(guild, discord.AuditLogAction.emoji_create)
            c_str = self.format_actor(entry, "Unknown / Unverified")
            embed = discord.Embed(
                title="✨ Emoji Created",
                description=f"**Emojis:** {c_names}\n**Created By:** {c_str}",
                color=discord.Color.green(),
                timestamp=discord.utils.utcnow()
            )
            await self.log_security_event(guild, "audit-server", embed)

        # 3. Emoji Rename
        elif len(after) == len(before):
            before_map = {e.id: e.name for e in before}
            renamed = [a for a in after if a.id in before_map and before_map[a.id] != a.name]
            if renamed:
                r_details = ", ".join([f"`{before_map[e.id]}` ➔ `{e.name}`" for e in renamed])
                entry = await self.get_recent_audit_entry(guild, discord.AuditLogAction.emoji_update)
                culprit = entry.user if entry else None
                mod_str = self.format_actor(entry, "Unknown / Unverified")

                embed = discord.Embed(
                    title="✏️ Emoji Renamed",
                    description=f"**Renamed:** {r_details}\n**Modified By:** {mod_str}",
                    color=discord.Color.blue(),
                    timestamp=discord.utils.utcnow()
                )
                await self.log_security_event(guild, "audit-server", embed)
                if antinuke_on and culprit and not self.is_whitelisted(guild, culprit, feature="emoji_rename"):
                    rule = cfg.get("instant", {}).get("emoji_rename", {})
                    if rule.get("enabled", False):
                        tm = rule.get("timeout_mins", 10)
                        await self.execute_punishment(guild, culprit, rule.get("punishment", "kick"), "Instant Punishment: Emoji rename violation.", log_channel="audit-antinuke", timeout_mins=tm, feature="emoji_rename")

    @commands.Cog.listener()
    async def on_invite_create(self, invite: discord.Invite):
        guild = invite.guild
        if not guild: return
        inviter = invite.inviter.mention if invite.inviter else "Unknown"
        max_uses_str = str(invite.max_uses) if invite.max_uses else "Unlimited"
        expires_str = f"<t:{int((discord.utils.utcnow() + datetime.timedelta(seconds=invite.max_age)).timestamp())}:R>" if invite.max_age else "Never"
        embed = discord.Embed(
            title="📨 Instant Invite Created",
            description=f"**Code:** `{invite.code}`\n**Channel:** {invite.channel.mention if invite.channel else 'Unknown'}\n**Created By:** {inviter}\n**Max Uses:** `{max_uses_str}`\n**Expires:** {expires_str}",
            color=discord.Color.blue(),
            timestamp=discord.utils.utcnow()
        )
        await self.log_security_event(guild, "audit-server", embed)

    @commands.Cog.listener()
    async def on_invite_delete(self, invite):
        guild = invite.guild
        if not guild: return
        gid = str(guild.id)

        entry = await self.get_recent_audit_entry(guild, discord.AuditLogAction.invite_delete)
        culprit = entry.user if entry else None
        del_str = self.format_actor(entry, "Unknown / Unverified")

        embed = discord.Embed(
            title="🗑️ Invite Deleted",
            description=f"**Invite Code:** `{invite.code}`\n**Deleted By:** {del_str}",
            color=discord.Color.orange(),
            timestamp=discord.utils.utcnow()
        )
        await self.log_security_event(guild, "audit-server", embed)
        if db.antinuke_active.get(gid, True) and culprit and not self.is_whitelisted(guild, culprit, feature="invite_delete"):
            cfg = self.get_security_config(gid)
            rule = cfg.get("instant", {}).get("invite_delete", {})
            if rule.get("enabled", False):
                tm = rule.get("timeout_mins", 10)
                await self.execute_punishment(guild, culprit, rule.get("punishment", "kick"), "Instant Punishment: Invite deletion violation.", log_channel="audit-antinuke", timeout_mins=tm, feature="invite_delete")

    @commands.Cog.listener()
    async def on_webhooks_update(self, channel: discord.abc.GuildChannel):
        guild = channel.guild
        if not guild: return
        entries = await asyncio.gather(
            self.get_recent_audit_entry(guild, discord.AuditLogAction.webhook_create, target_id=channel.id),
            self.get_recent_audit_entry(guild, discord.AuditLogAction.webhook_update, target_id=channel.id),
            self.get_recent_audit_entry(guild, discord.AuditLogAction.webhook_delete, target_id=channel.id),
        )
        entry = entries[0] or entries[1] or entries[2]
        action_name = "Modified"
        if entry:
            if entry.action == discord.AuditLogAction.webhook_create: action_name = "Created"
            elif entry.action == discord.AuditLogAction.webhook_delete: action_name = "Deleted"
        mod_str = self.format_actor(entry, "Unknown / Integration")
        embed = discord.Embed(
            title=f"🪝 Webhook {action_name}",
            description=f"**Channel:** {channel.mention}\n**Action:** Webhook {action_name}\n**Updated By:** {mod_str}",
            color=discord.Color.dark_purple(),
            timestamp=discord.utils.utcnow()
        )
        await self.log_security_event(guild, "audit-server", embed)

async def setup(bot):
    await bot.add_cog(Security(bot))
