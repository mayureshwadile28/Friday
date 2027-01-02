import asyncio
import discord
import io
import re
import difflib
import aiohttp
import time
from discord.ext import commands, tasks
from discord import app_commands
import datetime
from typing import Optional, List, Dict, Union, Tuple
from database import db
from response_utils import make_box_embed, reply_box, FRIDAY_SKIN_COLOR
import case_store


class PrefixBanConfirmView(discord.ui.View):
    """60-second Yes/No confirmation view before executing a prefix `.ban` command."""

    def __init__(self, author: discord.Member, target: discord.Member, reason: str, is_owner: bool):
        super().__init__(timeout=60.0)
        self.author = author
        self.target = target
        self.reason = reason
        self.is_owner = is_owner
        self.resolved = False
        self.message: Optional[discord.Message] = None

    def _disable_all(self):
        for child in self.children:
            child.disabled = True

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.author.id:
            await interaction.response.send_message(
                f"Only {self.author.mention} can confirm or cancel this ban.",
                ephemeral=True
            )
            return False
        if self.resolved:
            await interaction.response.send_message(
                "This ban confirmation has already been resolved.",
                ephemeral=True
            )
            return False
        return True

    @discord.ui.button(label="Yes, Ban", style=discord.ButtonStyle.danger, custom_id="prefix_ban_yes")
    async def confirm_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.resolved = True
        self._disable_all()
        guild = interaction.guild
        if not guild:
            return await interaction.response.edit_message(
                embed=make_box_embed(title="BAN CANCELLED", description="Guild context unavailable.", status="warning"),
                view=self
            )

        # Defer immediately so slow member fetches, ban calls, or DB writes never hit Discord's 3s timeout.
        await interaction.response.defer()

        # Re-verify hierarchy & presence in case anything changed during the 60s window
        target_member = guild.get_member(self.target.id)
        if target_member is None:
            try:
                target_member = await guild.fetch_member(self.target.id)
            except discord.NotFound:
                await interaction.edit_original_response(
                    embed=make_box_embed(
                        title="BAN CANCELLED",
                        description=f"{self.target.mention} (`{self.target.name}`) is no longer in the server.",
                        status="info"
                    ),
                    view=self
                )
                self.stop()
                return
            except Exception:
                target_member = self.target

        if target_member.id == guild.owner_id:
            await interaction.edit_original_response(
                embed=make_box_embed(title="BAN BLOCKED", description="You cannot ban the server owner.", status="warning"),
                view=self
            )
            self.stop()
            return
        if not self.is_owner and interaction.user.top_role <= target_member.top_role:
            await interaction.edit_original_response(
                embed=make_box_embed(title="BAN BLOCKED", description="You cannot ban someone with a higher or equal role hierarchy.", status="warning"),
                view=self
            )
            self.stop()
            return
        if target_member.top_role >= guild.me.top_role:
            await interaction.edit_original_response(
                embed=make_box_embed(title="BAN BLOCKED", description="Friday's role hierarchy is not high enough to ban this user.", status="warning"),
                view=self
            )
            self.stop()
            return

        try:
            await target_member.ban(reason=f"[Staff: {self.author.name} ({self.author.id})] via prefix: {self.reason}")
        except discord.Forbidden:
            embed = make_box_embed(
                title="BAN FAILED",
                description="Failed to ban: Friday lacks **Ban Members** permission.",
                status="warning"
            )
            await interaction.edit_original_response(embed=embed, view=self)
            self.stop()
            return
        except Exception as e:
            embed = make_box_embed(
                title="BAN FAILED",
                description=f"Error banning member: `{e}`",
                status="warning"
            )
            await interaction.edit_original_response(embed=embed, view=self)
            self.stop()
            return

        # Invalidate unban autocomplete cache & log case strictly AFTER ban succeeded
        mod_cog = interaction.client.get_cog("Moderation")
        if mod_cog and hasattr(mod_cog, "_unban_cache"):
            mod_cog._unban_cache.pop(str(guild.id), None)
        cid = 0
        try:
            await case_store.deactivate_active_tempbans_async(guild.id, target_member.id)
            cid = await case_store.add_case_async(
                guild_id=guild.id, action="BAN",
                target_id=target_member.id, target_name=target_member.name,
                mod_id=self.author.id, mod_name=self.author.name, reason=self.reason
            )
        except Exception as e:
            print(f"⚠️ [CaseStore] Failed recording prefix BAN case: {e}")
        case_line = f"**Case ID:** `#{cid}`\n" if cid else ""
        embed = make_box_embed(
            title="BAN EXECUTED",
            description=f"Successfully banned {target_member.mention} (`{target_member.name}`).\n\n{case_line}**Staff:** {self.author.mention}\n**Reason:** {self.reason}",
            status="danger"
        )
        await interaction.edit_original_response(embed=embed, view=self)
        self.stop()

    @discord.ui.button(label="No, Cancel", style=discord.ButtonStyle.secondary, custom_id="prefix_ban_no")
    async def cancel_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.resolved = True
        self._disable_all()
        embed = make_box_embed(
            title="BAN CANCELLED",
            description=f"Cancelled by {self.author.mention}. {self.target.mention} (`{self.target.name}`) stays in the server.",
            status="info"
        )
        await interaction.response.edit_message(embed=embed, view=self)
        self.stop()

    async def on_timeout(self):
        if self.resolved:
            return
        self.resolved = True
        self._disable_all()
        if self.message:
            try:
                embed = make_box_embed(
                    title="BAN TIMED OUT",
                    description=f"No decision was made within **1 minute** — {self.target.mention} (`{self.target.name}`) stays in the server.",
                    status="info"
                )
                await self.message.edit(embed=embed, view=self)
            except Exception:
                pass


TIMEOUT_UNITS = {
    's', 'sec', 'secs', 'second', 'seconds',
    'm', 'min', 'mins', 'minute', 'minutes', 'minutr', 'minuts', 'mintes', 'mn',
    'h', 'hr', 'hrs', 'hour', 'hours',
    'd', 'day', 'days',
    'w', 'wk', 'wks', 'week', 'weeks',
}


def extract_prefix_timeout_args(tokens: List[str]) -> Tuple[str, str]:
    """Extract duration (supporting both '10s' and '10 second') and remaining reason text."""
    if not tokens:
        return "", ""
    if len(tokens) >= 2 and tokens[0].isdigit() and tokens[1].lower() in TIMEOUT_UNITS:
        return f"{tokens[0]}{tokens[1]}", " ".join(tokens[2:]).strip()
    return tokens[0], " ".join(tokens[1:]).strip()


def parse_timeout_duration(raw_dur: str) -> Tuple[Optional[int], Optional[str], Optional[str]]:
    """
    Parses user input into duration seconds, human-readable display string, or error message.
    Max Discord timeout is 28 days (2,419,200 seconds / 40,320 minutes).
    Min timeout is 1 second.
    """
    clean = raw_dur.strip().lower()
    if not clean:
        return None, None, "Please specify a duration (e.g. `10s`, `10m`, `1h`, `1d`)."

    # 1. Plain integer check -> defaults to minutes
    if clean.isdigit():
        mins = int(clean)
        secs = mins * 60
        if secs > 2419200:
            return None, None, "Maximum timeout duration allowed by Discord is **28 days** (40,320 minutes / 672 hours)."
        if secs < 1:
            return None, None, "Minimum timeout duration is **1 second**."
        return secs, f"{mins} minute{'s' if mins != 1 else ''}", None

    # 2. Regex matching number + unit (including typos like minutr, mins, hrs, etc.)
    pattern = r'^(\d+)\s*([a-z]+)$'
    match = re.match(pattern, clean)
    if not match:
        return None, None, f"Invalid duration format: `{raw_dur}`. Use formats like `10s`, `10m`, `1h`, `1d` (max 28 days)."

    val = int(match.group(1))
    unit_str = match.group(2)

    if unit_str in ('s', 'sec', 'secs', 'second', 'seconds'):
        secs = val
        disp = f"{val} second{'s' if val != 1 else ''}"
    elif unit_str in ('m', 'min', 'mins', 'minute', 'minutes', 'minutr', 'minuts', 'mintes', 'mn'):
        secs = val * 60
        disp = f"{val} minute{'s' if val != 1 else ''}"
    elif unit_str in ('h', 'hr', 'hrs', 'hour', 'hours'):
        secs = val * 3600
        disp = f"{val} hour{'s' if val != 1 else ''}"
    elif unit_str in ('d', 'day', 'days'):
        secs = val * 86400
        disp = f"{val} day{'s' if val != 1 else ''}"
    elif unit_str in ('w', 'wk', 'wks', 'week', 'weeks'):
        secs = val * 604800
        disp = f"{val} week{'s' if val != 1 else ''}"
    else:
        return None, None, f"Unrecognized time unit in `{raw_dur}`. Use `s` (seconds), `m` (minutes), `h` (hours), or `d` (days)."

    if secs > 2419200:
        return None, None, f"Duration `{raw_dur}` ({disp}) exceeds Discord's maximum limit of **28 days** (672 hours)."
    if secs < 1:
        return None, None, "Minimum timeout duration is **1 second**."

    return secs, disp, None


def parse_ban_duration(raw_dur: str) -> Tuple[Optional[int], Optional[str], Optional[str]]:
    """Parse tempban duration (e.g. 10m, 2h, 7d, 2w; min 1m, max 365d)."""
    clean = (raw_dur or "").strip().lower()
    if not clean:
        return None, None, "Please specify a duration (e.g. `10m`, `2h`, `7d`, `2w`)."
    if clean.isdigit():
        mins = int(clean)
        secs = mins * 60
        disp = f"{mins} minute{'s' if mins != 1 else ''}"
    else:
        m = re.match(r'^(\d+)\s*([a-z]+)$', clean)
        if not m:
            return None, None, f"Invalid duration `{raw_dur}`. Use e.g. `30m`, `6h`, `7d`, `2w`."
        val = int(m.group(1))
        unit = m.group(2)
        if unit in ('m', 'min', 'mins', 'minute', 'minutes'):
            secs = val * 60
            disp = f"{val} minute{'s' if val != 1 else ''}"
        elif unit in ('h', 'hr', 'hrs', 'hour', 'hours'):
            secs = val * 3600
            disp = f"{val} hour{'s' if val != 1 else ''}"
        elif unit in ('d', 'day', 'days'):
            secs = val * 86400
            disp = f"{val} day{'s' if val != 1 else ''}"
        elif unit in ('w', 'wk', 'wks', 'week', 'weeks'):
            secs = val * 604800
            disp = f"{val} week{'s' if val != 1 else ''}"
        else:
            return None, None, f"Unrecognized unit in `{raw_dur}`. Use `m`, `h`, `d`, or `w`."
    if secs < 60:
        return None, None, "Minimum tempban duration is **1 minute**."
    if secs > 365 * 86400:
        return None, None, "Maximum tempban duration is **365 days**."
    return secs, disp, None


class PurgeConfirmView(discord.ui.View):
    """Confirmation prompt shown when a staff member requests purging more than 50 messages."""
    def __init__(self, author_id: int, channel: discord.TextChannel, count: int, target_user: discord.Member = None, gid: str = "", is_slash: bool = False):
        super().__init__(timeout=30)
        self.author_id = author_id
        self.channel = channel
        self.count = count
        self.target_user = target_user
        self.gid = gid
        self.is_slash = is_slash
        self.message = None

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.author_id:
            await interaction.response.send_message(
                "Only the staff member who ran this purge command can confirm or cancel it.",
                ephemeral=True
            )
            return False
        return True

    async def on_timeout(self):
        if self.message and not self.is_slash:
            try:
                cancel_embed = make_box_embed(
                    title="PURGE CANCELLED",
                    description="Purge confirmation timed out. No messages were deleted.",
                    status="warning"
                )
                await self.message.edit(embed=cancel_embed, view=None)
                await self.message.delete(delay=4)
            except Exception:
                pass

    @discord.ui.button(label="Yes, Delete", style=discord.ButtonStyle.danger, emoji="🗑️")
    async def confirm_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        for child in self.children:
            child.disabled = True
        await interaction.response.edit_message(
            embed=make_box_embed(title="PURGING...", description=f"Deleting up to **{self.count}** messages...", status="info"),
            view=self
        )
        # Remove the confirmation prompt message itself before purging so count is accurate
        prompt_id = interaction.message.id if interaction.message else None
        if prompt_id and not self.is_slash:
            try:
                await interaction.message.delete()
            except Exception:
                pass
        try:
            if self.target_user:
                deleted = await self.channel.purge(limit=self.count, check=lambda m: m.author.id == self.target_user.id)
            else:
                deleted = await self.channel.purge(limit=self.count)
            msg_fmt = db.custom_responses.get(self.gid, {}).get("purge_success", "Successfully purged {count} messages from this channel.")
            formatted = msg_fmt.replace("{count}", str(len(deleted)))
            if self.is_slash:
                await interaction.edit_original_response(
                    embed=make_box_embed(title="PURGE EXECUTED", description=formatted, status="info"),
                    view=None
                )
            else:
                done = await self.channel.send(f"🗑️ Purged **{len(deleted)}** message(s).")
                await done.delete(delay=3)
        except discord.Forbidden:
            err_tpl = db.custom_responses.get(self.gid, {}).get("perm_err_purge", "Friday lacks Manage Messages permission in this channel.")
            if self.is_slash:
                await interaction.edit_original_response(embed=make_box_embed(title="PERMISSION FAULT", description=err_tpl, status="danger"), view=None)
            else:
                em = await self.channel.send(f"❌ {err_tpl}")
                await em.delete(delay=5)
        except discord.HTTPException:
            if self.is_slash:
                await interaction.edit_original_response(
                    embed=make_box_embed(title="PURGE RESTRICTION", description="Discord restricts bots from bulk-deleting messages older than 14 days.", status="warning"),
                    view=None
                )
            else:
                em = await self.channel.send("⚠️ Discord restricts bots from bulk-deleting messages older than 14 days.")
                await em.delete(delay=5)
        self.stop()

    @discord.ui.button(label="Cancel", style=discord.ButtonStyle.secondary, emoji="✖️")
    async def cancel_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        cancel_embed = make_box_embed(
            title="PURGE CANCELLED",
            description="Cancelled by staff. No messages were deleted.",
            status="info"
        )
        await interaction.response.edit_message(embed=cancel_embed, view=None)
        if not self.is_slash and interaction.message:
            try:
                await interaction.message.delete(delay=4)
            except Exception:
                pass
        self.stop()


ROLE_EMOJI_TOOLS = "<:fr_tools:1585991690592976958>"
ROLE_EMOJI_OK = "<a:fr_check_ok:1585975987219341414>"
ROLE_EMOJI_CROSS = "<a:fr_cross_x:1585976026973085799>"
ROLE_EMOJI_WARN = "<a:fr_warn:1585976161035354253>"
ROLE_EMOJI_TRASH = "<a:fr_trash:1585991699325255720>"

ROLE_COLOR_PRESETS = [
    ("Default (None)", "default", None),
    ("1. Friday Peach", "F2C9B2", 0xF2C9B2),
    ("2. Crimson Red", "EF4444", 0xEF4444),
    ("3. Coral Orange", "F97316", 0xF97316),
    ("4. Warm Gold", "F59E0B", 0xF59E0B),
    ("5. Emerald Green", "10B981", 0x10B981),
    ("6. Teal Cyan", "14B8A6", 0x14B8A6),
    ("7. Sky Blue", "38BDF8", 0x38BDF8),
    ("8. Blurple", "5865F2", 0x5865F2),
    ("9. Royal Purple", "8B5CF6", 0x8B5CF6),
    ("10. Rose Pink", "EC4899", 0xEC4899),
    ("11. Slate Grey", "64748B", 0x64748B),
    ("12. Soft White", "F8FAFC", 0xF8FAFC),
]


def _render_role_palette_png(role_name: str, selected_color: Optional[int]) -> bytes:
    """Render a crisp dark-mode live preview + 12 numbered visual color swatches for /role create."""
    from PIL import Image, ImageDraw, ImageFont

    W, H = 760, 212
    img = Image.new("RGBA", (W, H), (43, 45, 49, 255))
    d = ImageDraw.Draw(img)

    # Outer subtle border
    d.rounded_rectangle((2, 2, W - 3, H - 3), radius=14, fill=(43, 45, 49, 255), outline=(66, 69, 74, 255), width=2)

    def _load_font(sz: int):
        for p in (
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "C:/Windows/Fonts/arialbd.ttf",
            "C:/Windows/Fonts/segoeuib.ttf",
        ):
            try:
                return ImageFont.truetype(p, sz)
            except Exception:
                continue
        return ImageFont.load_default()

    font_lg = _load_font(22)
    font_sm = _load_font(13)
    font_xs = _load_font(12)

    # Top live preview bar
    d.rounded_rectangle((16, 14, W - 16, 74), radius=10, fill=(30, 31, 34, 255), outline=(58, 60, 66, 255), width=1)
    preview_rgb = (
        ((selected_color >> 16) & 255, (selected_color >> 8) & 255, selected_color & 255)
        if selected_color is not None
        else (181, 186, 193)
    )
    hex_txt = f"#{selected_color:06X}" if selected_color is not None else "DEFAULT"
    d.ellipse((34, 30, 62, 58), fill=preview_rgb, outline=(255, 255, 255, 190), width=2)
    safe_name = f"@{role_name}"[:28]
    d.text((76, 30), safe_name, font=font_lg, fill=preview_rgb)
    d.rounded_rectangle((W - 146, 28, W - 30, 60), radius=8, fill=(49, 51, 56, 255), outline=preview_rgb, width=1)
    d.text((W - 128, 36), hex_txt, font=font_sm, fill=(242, 243, 245))

    # Bottom 2x6 visual swatch grid (matches presets 1..12)
    swatches = [p for p in ROLE_COLOR_PRESETS if p[2] is not None][:12]
    cols, rows = 6, 2
    pad_x, start_y = 16, 90
    gap_x, gap_y = 10, 10
    card_w = (W - pad_x * 2 - gap_x * (cols - 1)) // cols
    card_h = 48

    for idx, (lbl, _k, val) in enumerate(swatches):
        r_i = idx // cols
        c_i = idx % cols
        x0 = pad_x + c_i * (card_w + gap_x)
        y0 = start_y + r_i * (card_h + gap_y)
        rgb = ((val >> 16) & 255, (val >> 8) & 255, val & 255)
        is_sel = (selected_color is not None and selected_color == val)
        d.rounded_rectangle(
            (x0, y0, x0 + card_w, y0 + card_h),
            radius=9,
            fill=rgb,
            outline=(255, 255, 255, 255) if is_sel else (24, 25, 28, 220),
            width=3 if is_sel else 1,
        )
        # Pick crisp black or white label based on luminance
        lum = 0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]
        fg = (20, 20, 24) if lum > 150 else (248, 250, 252)
        short = lbl.split(". ", 1)[1].split()[0][:9]
        d.text((x0 + 8, y0 + 7), f"{idx + 1}. {short}", font=font_xs, fill=fg)
        d.text((x0 + 8, y0 + 25), f"#{val:06X}", font=font_xs, fill=fg)

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _build_role_positions_map(
    guild: discord.Guild,
    new_role: discord.Role,
    position_key: str,
    ceiling: int,
) -> dict:
    """Compute a complete, safe {role: position} map for guild.edit_role_positions().

    Guarantees `new_role` lands strictly BELOW `anchor` (for 'below:<id>'), at `1` (for 'bottom'),
    or at `ceiling` (for 'top') — never silently falling to position 1!
    """
    editable = sorted(
        [r for r in guild.roles if not r.is_default() and r.id != new_role.id and 1 <= int(r.position) <= ceiling],
        key=lambda r: (int(r.position), int(r.id)),
    )
    if position_key == "bottom":
        editable.insert(0, new_role)
    elif position_key.startswith("below:"):
        rid_s = position_key.split(":", 1)[1]
        inserted = False
        if rid_s.isdigit():
            target_id = int(rid_s)
            for idx, r in enumerate(editable):
                if r.id == target_id:
                    editable.insert(idx, new_role)
                    inserted = True
                    break
        if not inserted:
            editable.append(new_role)
    else:
        editable.append(new_role)

    pos_map = {}
    for i, r in enumerate(editable):
        pos_map[r] = min(ceiling, i + 1)
    return pos_map


def _compute_role_create_ceiling(guild: discord.Guild, caller: discord.Member, bot_member: discord.Member) -> int:
    """Highest legal role position for /role create (strictly below Friday, and below caller unless Server Owner)."""
    bot_max = int(bot_member.top_role.position) - 1
    if caller.id == guild.owner_id:
        return bot_max
    return min(bot_max, int(caller.top_role.position) - 1)


def _compute_role_target_position(position_key: str, ceiling: int, guild: discord.Guild) -> int:
    """Resolve dropdown anchor into a safe Discord position strictly <= ceiling and >= 1."""
    if ceiling < 1:
        return 0
    if position_key == "top":
        return ceiling
    if position_key == "bottom":
        return 1
    if position_key.startswith("below:"):
        rid_s = position_key.split(":", 1)[1]
        if rid_s.isdigit():
            anchor = guild.get_role(int(rid_s))
            if anchor and not anchor.is_default():
                # Moving a newly created role from 1 upward to (anchor.position - 1) puts it right BELOW anchor.
                return max(1, min(ceiling, int(anchor.position) - 1 if int(anchor.position) > 1 else 1))
    return ceiling


ROLE_NAMED_COLORS = {
    "red": 0xEF4444, "crimson": 0xDC2626, "darkred": 0x991B1B, "lightred": 0xFCA5A5, "maroon": 0x800000,
    "pink": 0xEC4899, "hotpink": 0xFF69B4, "babypink": 0xF9A8D4, "lightpink": 0xFBCFE8, "darkpink": 0xBE185D,
    "rose": 0xF43F5E, "magenta": 0xD946EF, "fuchsia": 0xE879F9,
    "brown": 0x964B00, "darkbrown": 0x5C3317, "lightbrown": 0xB5651D, "chocolate": 0x7B3F00,
    "coffee": 0x6F4E37, "tan": 0xD2B48C, "beige": 0xF5F5DC, "peach": 0xF2C9B2, "fridaypeach": 0xF2C9B2,
    "orange": 0xF97316, "darkorange": 0xC2410C, "lightorange": 0xFDBA74, "coral": 0xFF7F50, "amber": 0xF59E0B,
    "gold": 0xEAB308, "yellow": 0xFACC15, "lightyellow": 0xFEF08A, "lemon": 0xFFF44F, "cream": 0xFFFDD0,
    "lime": 0x84CC16, "green": 0x22C55E, "emerald": 0x10B981, "mint": 0x6EE7B7, "lightgreen": 0x86EFAC,
    "darkgreen": 0x166534, "forest": 0x228B22, "olive": 0x808000, "sage": 0x9CAF88,
    "teal": 0x14B8A6, "cyan": 0x06B6D4, "aqua": 0x00FFFF, "turquoise": 0x40E0D0,
    "sky": 0x38BDF8, "skyblue": 0x38BDF8, "babyblue": 0x93C5FD, "lightblue": 0x60A5FA,
    "blue": 0x3B82F6, "royalblue": 0x4169E1, "darkblue": 0x1E3A8A, "navy": 0x000080, "blurple": 0x5865F2,
    "indigo": 0x6366F1, "purple": 0x8B5CF6, "violet": 0x7C3AED, "darkpurple": 0x581C87,
    "lavender": 0xC4B5FD, "lilac": 0xC8A2C8, "plum": 0x8E4585,
    "white": 0xF8FAFC, "silver": 0xCBD5E1, "grey": 0x64748B, "gray": 0x64748B,
    "lightgrey": 0x94A3B8, "lightgray": 0x94A3B8, "darkgrey": 0x334155, "darkgray": 0x334155,
    "slate": 0x475569, "charcoal": 0x1F2937, "black": 0x0F172A,
}


def _parse_hex_color(raw: str) -> Optional[int]:
    """Parse hex codes (#F2C9B2, fff) OR human color names (red, brown, pink) OR swatch numbers (1-12)."""
    parsed = _parse_role_color(raw)
    return parsed[0] if parsed is not None else None


def _parse_role_color(raw: str) -> Optional[Tuple[int, str]]:
    clean = (raw or "").strip()
    if not clean:
        return None
    # 1. Swatch number 1..12 matching the visual palette
    if clean.isdigit():
        idx = int(clean)
        swatches = [p for p in ROLE_COLOR_PRESETS if p[2] is not None]
        if 1 <= idx <= len(swatches):
            lbl, _k, val = swatches[idx - 1]
            return val, f"{lbl} (#{val:06X})"
    # 2. Named color (case-insensitive, ignores spaces/hyphens/underscores)
    norm_name = re.sub(r'[\s_\-]+', '', clean.lower())
    if norm_name in ROLE_NAMED_COLORS:
        val = ROLE_NAMED_COLORS[norm_name]
        return val, f"{clean.title()} (#{val:06X})"
    # 3. Hex code (#RRGGBB or #RGB)
    hex_clean = clean.lstrip("#")
    if len(hex_clean) == 3 and all(c in "0123456789abcdefABCDEF" for c in hex_clean):
        hex_clean = "".join(c * 2 for c in hex_clean)
    if len(hex_clean) == 6 and all(c in "0123456789abcdefABCDEF" for c in hex_clean):
        val = int(hex_clean, 16)
        return val, f"#{val:06X}"
    return None


class RoleHexColorModal(discord.ui.Modal, title="Pick Role Color (Name or Hex)"):
    hex_input = discord.ui.TextInput(
        label="Color Name, Number (1-12), or Hex",
        placeholder="e.g. red, brown, pink, sky blue, 3, or #F2C9B2",
        required=False,
        max_length=24,
    )

    def __init__(self, view: "RoleCreateView"):
        super().__init__()
        self.parent_view = view

    async def on_submit(self, interaction: discord.Interaction):
        raw = str(self.hex_input.value or "").strip()
        if not raw or raw.lower() in ("default", "none", "reset", "clear"):
            self.parent_view.color_value = None
            self.parent_view.color_label = "Default (None)"
        else:
            parsed = _parse_role_color(raw)
            if parsed is None:
                await interaction.response.send_message(
                    f"{ROLE_EMOJI_CROSS} Couldn't understand color `{raw}`.\nTry a name like `red`, `brown`, `pink`, `dark green`, `navy`, a number `1`–`12`, or a hex code like `#F2C9B2`.",
                    ephemeral=True,
                )
                return
            self.parent_view.color_value, self.parent_view.color_label = parsed
        self.parent_view._build_components()
        pf = await self.parent_view.build_palette_file()
        kwargs = {"embed": self.parent_view.build_embed(has_palette=pf is not None), "view": self.parent_view}
        if pf is not None:
            kwargs["attachments"] = [pf]
        await interaction.response.edit_message(**kwargs)


class RoleRenameModal(discord.ui.Modal, title="Rename Role"):
    name_input = discord.ui.TextInput(
        label="New Role Name",
        placeholder="e.g. VIP Member",
        required=True,
        max_length=100,
    )

    def __init__(self, view: "RoleCreateView"):
        super().__init__()
        self.parent_view = view
        self.name_input.default = view.role_name

    async def on_submit(self, interaction: discord.Interaction):
        cleaned = str(self.name_input.value or "").strip()[:100]
        if not cleaned or cleaned.lower() == "@everyone":
            await interaction.response.send_message(
                f"{ROLE_EMOJI_CROSS} Please enter a valid role name (not empty or `@everyone`).",
                ephemeral=True,
            )
            return
        self.parent_view.role_name = cleaned
        pf = await self.parent_view.build_palette_file()
        kwargs = {"embed": self.parent_view.build_embed(has_palette=pf is not None), "view": self.parent_view}
        if pf is not None:
            kwargs["attachments"] = [pf]
        await interaction.response.edit_message(**kwargs)


class RoleCreateView(discord.ui.View):
    """Interactive 3-minute panel for /role create with strict hierarchy enforcement."""

    def __init__(self, cog: "Moderation", guild: discord.Guild, author: discord.Member, role_name: str, ceiling: int):
        super().__init__(timeout=180.0)
        self.cog = cog
        self.guild = guild
        self.author_id = author.id
        self.role_name = role_name.strip()[:100]
        self.ceiling = ceiling
        self.position_key = "top"
        self.position_label = self._describe_top_option()
        self.color_value: Optional[int] = None
        self.color_label = "Default (None)"
        self.mentionable = False   # OFF by default per user spec
        self.hoist = False         # Sidebar visibility OFF by default per user spec
        self.resolved = False
        self.message: Optional[discord.Message] = None

        self._build_components()

    def _describe_top_option(self) -> str:
        # Highest role right above ceiling gives clear context in the UI
        above = [r for r in self.guild.roles if not r.is_default() and r.position == self.ceiling + 1]
        if above:
            return f"Top Allowed (Below @{above[0].name})"[:100]
        return f"Top Allowed (Position {self.ceiling})"

    def _build_components(self):
        self.clear_items()

        # Row 0: Position selector (strictly roles <= ceiling)
        pos_options = [
            discord.SelectOption(
                label=self._describe_top_option(),
                value="top",
                description="Highest position you and Friday can assign",
                default=(self.position_key == "top"),
            ),
            discord.SelectOption(
                label="Bottom (Above @everyone)",
                value="bottom",
                description="Places the new role at the very bottom",
                default=(self.position_key == "bottom"),
            ),
        ]
        eligible_roles = sorted(
            [r for r in self.guild.roles if not r.is_default() and not r.managed and 1 <= r.position <= self.ceiling],
            key=lambda r: r.position,
            reverse=True,
        )
        for r in eligible_roles[:23]:
            val = f"below:{r.id}"
            pos_options.append(discord.SelectOption(
                label=f"Below @{r.name}"[:100],
                value=val,
                description=f"Hierarchy position {r.position}",
                default=(self.position_key == val),
            ))
        pos_select = discord.ui.Select(placeholder="Select role position...", options=pos_options, row=0)
        pos_select.callback = self._on_position_select
        self.add_item(pos_select)

        # Row 1: Color preset selector
        color_options = []
        for lbl, key, val in ROLE_COLOR_PRESETS:
            is_def = (val is None and self.color_value is None) or (val is not None and self.color_value == val)
            desc = "Discord default role color" if val is None else f"#{val:06X}"
            color_options.append(discord.SelectOption(label=lbl, value=key, description=desc, default=is_def))
        color_select = discord.ui.Select(placeholder="Select role color...", options=color_options, row=1)
        color_select.callback = self._on_color_select
        self.add_item(color_select)

        # Row 2: Toggles & utilities (mentionable/hoist OFF by default)
        mention_btn = discord.ui.Button(
            label=f"Mentionable: {'ON' if self.mentionable else 'OFF'}",
            style=discord.ButtonStyle.success if self.mentionable else discord.ButtonStyle.secondary,
            row=2,
        )
        mention_btn.callback = self._on_toggle_mention
        self.add_item(mention_btn)

        hoist_btn = discord.ui.Button(
            label=f"Display Role: {'ON' if self.hoist else 'OFF'}",
            style=discord.ButtonStyle.success if self.hoist else discord.ButtonStyle.secondary,
            row=2,
        )
        hoist_btn.callback = self._on_toggle_hoist
        self.add_item(hoist_btn)

        hex_btn = discord.ui.Button(label="Type Color", style=discord.ButtonStyle.secondary, row=2)
        hex_btn.callback = self._on_custom_hex
        self.add_item(hex_btn)

        rename_btn = discord.ui.Button(label="Rename", style=discord.ButtonStyle.secondary, row=2)
        rename_btn.callback = self._on_rename
        self.add_item(rename_btn)

        # Row 3: Confirm / Cancel with Friday's custom emojis
        create_btn = discord.ui.Button(
            label="Create Role",
            style=discord.ButtonStyle.success,
            emoji=discord.PartialEmoji.from_str(ROLE_EMOJI_OK),
            row=3,
        )
        create_btn.callback = self._on_create
        self.add_item(create_btn)

        cancel_btn = discord.ui.Button(
            label="Cancel",
            style=discord.ButtonStyle.danger,
            emoji=discord.PartialEmoji.from_str(ROLE_EMOJI_CROSS),
            row=3,
        )
        cancel_btn.callback = self._on_cancel
        self.add_item(cancel_btn)

    async def build_palette_file(self, filename: str = "role_palette.png") -> Optional[discord.File]:
        try:
            png_bytes = await asyncio.to_thread(_render_role_palette_png, self.role_name, self.color_value)
            return discord.File(io.BytesIO(png_bytes), filename=filename)
        except Exception as e:
            print(f"[RoleCreate] Palette render warning: {e}")
            return None

    def build_embed(self, status_note: Optional[str] = None, color_override: Optional[discord.Color] = None, has_palette: bool = True) -> discord.Embed:
        emb_color = color_override or (discord.Color(self.color_value) if self.color_value is not None else FRIDAY_SKIN_COLOR)
        dup_exists = any(r.name.lower() == self.role_name.lower() for r in self.guild.roles)
        dup_line = f"\n\n{ROLE_EMOJI_WARN} *A role named `@{self.role_name}` already exists — creating will make a separate role.*" if dup_exists else ""
        note_line = f"\n\n{status_note}" if status_note else ""
        emb = discord.Embed(
            title=f"{ROLE_EMOJI_TOOLS} Role Creation Studio",
            description=(
                f"**Name:** `@{self.role_name}`\n"
                f"**Position:** `{self.position_label}`\n"
                f"**Color:** `{self.color_label}` *(dropdown 1–12 or Type Color name/hex)*\n"
                f"**Allow Everyone to Mention:** `{'ON' if self.mentionable else 'OFF'}`\n"
                f"**Display Role (Hoist):** `{'ON' if self.hoist else 'OFF'}`"
                f"{dup_line}{note_line}"
            ),
            color=emb_color,
            timestamp=discord.utils.utcnow(),
        )
        if has_palette:
            emb.set_image(url="attachment://role_palette.png")
        emb.set_footer(text="Panel expires after 3 minutes of inactivity • Friday Role Studio")
        return emb

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.author_id:
            await interaction.response.send_message(
                f"{ROLE_EMOJI_CROSS} Only <@{self.author_id}> can use this role creation panel.",
                ephemeral=True,
            )
            return False
        if self.resolved:
            await interaction.response.send_message(
                f"{ROLE_EMOJI_WARN} This role creation panel is already closed.",
                ephemeral=True,
            )
            return False
        if not self.cog.check_mod_permission(interaction, "manage_roles"):
            await interaction.response.send_message(
                f"{ROLE_EMOJI_CROSS} Only members with **Manage Roles**, **Administrator**, or the **Server Owner** can use this panel.",
                ephemeral=True,
            )
            return False
        return True

    async def _on_position_select(self, interaction: discord.Interaction):
        chosen = interaction.data["values"][0]
        self.position_key = chosen
        if chosen == "top":
            self.position_label = self._describe_top_option()
        elif chosen == "bottom":
            self.position_label = "Bottom (Above @everyone)"
        elif chosen.startswith("below:"):
            rid_s = chosen.split(":", 1)[1]
            r = self.guild.get_role(int(rid_s)) if rid_s.isdigit() else None
            self.position_label = f"Below @{r.name}" if r else self._describe_top_option()
        self._build_components()
        await interaction.response.edit_message(embed=self.build_embed(), view=self)

    async def _on_color_select(self, interaction: discord.Interaction):
        chosen = interaction.data["values"][0]
        for lbl, key, val in ROLE_COLOR_PRESETS:
            if key == chosen:
                self.color_value = val
                self.color_label = lbl if val is None else f"{lbl} (#{val:06X})"
                break
        self._build_components()
        pf = await self.build_palette_file()
        kwargs = {"embed": self.build_embed(has_palette=pf is not None), "view": self}
        if pf is not None:
            kwargs["attachments"] = [pf]
        await interaction.response.edit_message(**kwargs)

    async def _on_toggle_mention(self, interaction: discord.Interaction):
        self.mentionable = not self.mentionable
        self._build_components()
        await interaction.response.edit_message(embed=self.build_embed(), view=self)

    async def _on_toggle_hoist(self, interaction: discord.Interaction):
        self.hoist = not self.hoist
        self._build_components()
        await interaction.response.edit_message(embed=self.build_embed(), view=self)

    async def _on_custom_hex(self, interaction: discord.Interaction):
        await interaction.response.send_modal(RoleHexColorModal(self))

    async def _on_rename(self, interaction: discord.Interaction):
        await interaction.response.send_modal(RoleRenameModal(self))

    async def _on_create(self, interaction: discord.Interaction):
        self.resolved = True
        for child in self.children:
            child.disabled = True
        await interaction.response.defer()

        guild = interaction.guild
        bot_member = guild.me or guild.get_member(self.cog.bot.user.id)
        if not bot_member or not bot_member.guild_permissions.manage_roles:
            await interaction.edit_original_response(
                embed=self.build_embed(status_note=f"{ROLE_EMOJI_CROSS} Friday lacks **Manage Roles** permission.", color_override=discord.Color.red()),
                view=self,
            )
            self.stop()
            return

        # TOCTOU re-verify hierarchy ceiling right before creating
        ceiling = _compute_role_create_ceiling(guild, interaction.user, bot_member)
        if ceiling < 1:
            await interaction.edit_original_response(
                embed=self.build_embed(status_note=f"{ROLE_EMOJI_CROSS} No valid role position exists below your / Friday's top role.", color_override=discord.Color.red()),
                view=self,
            )
            self.stop()
            return

        target_pos = _compute_role_target_position(self.position_key, ceiling, guild)
        role_color = discord.Color(self.color_value) if self.color_value is not None else discord.Color.default()
        try:
            new_role = await guild.create_role(
                name=self.role_name,
                color=role_color,
                hoist=self.hoist,
                mentionable=self.mentionable,
                reason=f"Created by {interaction.user} ({interaction.user.id}) via /role create",
            )
        except discord.Forbidden:
            await interaction.edit_original_response(
                embed=self.build_embed(status_note=f"{ROLE_EMOJI_CROSS} Friday lacks permission to create roles.", color_override=discord.Color.red()),
                view=self,
            )
            self.stop()
            return
        except Exception as e:
            await interaction.edit_original_response(
                embed=self.build_embed(status_note=f"{ROLE_EMOJI_CROSS} Role creation failed: `{e}`", color_override=discord.Color.red()),
                view=self,
            )
            self.stop()
            return

        pos_note = ""
        if self.position_key != "bottom":
            pos_map = _build_role_positions_map(guild, new_role, self.position_key, ceiling)
            moved = False
            try:
                if pos_map:
                    await guild.edit_role_positions(
                        positions=pos_map,
                        reason=f"Positioned by {interaction.user} ({interaction.user.id}) via /role create",
                    )
                    moved = True
            except Exception as bulk_err:
                print(f"[RoleCreate] edit_role_positions fallback: {bulk_err}")
            if not moved and target_pos > 1:
                try:
                    await new_role.edit(
                        position=target_pos,
                        reason=f"Positioned by {interaction.user} ({interaction.user.id}) via /role create",
                    )
                    moved = True
                except Exception as pe:
                    pos_note = f"\n{ROLE_EMOJI_WARN} *Role created, but moving below anchor failed: `{pe}`*"

        placed_role = guild.get_role(new_role.id) or new_role
        done_emb = discord.Embed(
            title=f"{ROLE_EMOJI_OK} Role Created Successfully",
            description=(
                f"**Role:** {placed_role.mention} (`@{placed_role.name}`)\n"
                f"**Role ID:** `{placed_role.id}`\n"
                f"**Placed:** `{self.position_label}` *(pos `{placed_role.position}`)*\n"
                f"**Color:** `{self.color_label}`\n"
                f"**Mentionable:** `{'ON' if placed_role.mentionable else 'OFF'}`\n"
                f"**Display Role (Hoist):** `{'ON' if placed_role.hoist else 'OFF'}`"
                f"{pos_note}"
            ),
            color=placed_role.color if placed_role.color.value else FRIDAY_SKIN_COLOR,
            timestamp=discord.utils.utcnow(),
        )
        done_fname = f"role_created_{placed_role.id}.png"
        done_pf = await self.build_palette_file(filename=done_fname)
        if done_pf is not None:
            done_emb.set_image(url=f"attachment://{done_fname}")
        done_emb.set_footer(text=f"Created by {interaction.user.display_name} • Friday Role Studio")
        await interaction.edit_original_response(
            embed=done_emb,
            view=self,
            attachments=[done_pf] if done_pf is not None else [],
            allowed_mentions=discord.AllowedMentions.none(),
        )
        self.stop()

    async def _on_cancel(self, interaction: discord.Interaction):
        self.resolved = True
        for child in self.children:
            child.disabled = True
        cancel_emb = discord.Embed(
            title=f"{ROLE_EMOJI_CROSS} Role Creation Cancelled",
            description=f"Cancelled by <@{interaction.user.id}>. No role was created.",
            color=discord.Color.dark_grey(),
            timestamp=discord.utils.utcnow(),
        )
        await interaction.response.edit_message(embed=cancel_emb, view=self, attachments=[])
        self.stop()

    async def on_timeout(self):
        if self.resolved:
            return
        self.resolved = True
        for child in self.children:
            child.disabled = True
        if self.message:
            try:
                tm_emb = discord.Embed(
                    title=f"{ROLE_EMOJI_WARN} Role Creation Timed Out",
                    description=f"This panel stayed inactive for **3 minutes** and has expired. Run `/role create` again to start over.",
                    color=discord.Color.dark_grey(),
                    timestamp=discord.utils.utcnow(),
                )
                await self.message.edit(embed=tm_emb, view=self, attachments=[])
            except Exception:
                pass


class RoleDeleteConfirmView(discord.ui.View):
    """Interactive 3-minute confirmation panel for /role delete with strict TOCTOU checks."""

    def __init__(self, cog: "Moderation", guild: discord.Guild, author: discord.Member, role: discord.Role):
        super().__init__(timeout=180.0)
        self.cog = cog
        self.guild = guild
        self.author_id = author.id
        self.role_id = role.id
        self.role_name = role.name
        self.role_color = role.color if role.color.value else FRIDAY_SKIN_COLOR
        self.member_count = len(role.members)
        self.role_pos = role.position
        self.role_hoist = role.hoist
        self.role_mentionable = role.mentionable
        self.resolved = False
        self.message: Optional[discord.Message] = None

        confirm_btn = discord.ui.Button(
            label="Confirm Delete",
            style=discord.ButtonStyle.danger,
            emoji=discord.PartialEmoji.from_str(ROLE_EMOJI_TRASH),
        )
        confirm_btn.callback = self._on_confirm
        self.add_item(confirm_btn)

        cancel_btn = discord.ui.Button(
            label="Cancel",
            style=discord.ButtonStyle.secondary,
            emoji=discord.PartialEmoji.from_str(ROLE_EMOJI_CROSS),
        )
        cancel_btn.callback = self._on_cancel
        self.add_item(cancel_btn)

    def build_embed(self, role: discord.Role) -> discord.Embed:
        danger_flags = [
            p.replace("_", " ").title()
            for p in ("administrator", "manage_guild", "manage_roles", "manage_channels", "ban_members", "kick_members", "manage_webhooks")
            if getattr(role.permissions, p, False)
        ]
        perm_note = (
            f"\n{ROLE_EMOJI_WARN} **Sensitive Permissions:** " + ", ".join(f"`{p}`" for p in danger_flags)
            if danger_flags
            else ""
        )
        color_hex = f"#{role.color.value:06X}" if role.color.value else "Default (None)"
        emb = discord.Embed(
            title=f"{ROLE_EMOJI_TRASH} Confirm Role Deletion",
            description=(
                f"Are you sure you want to permanently delete {role.mention} (`@{role.name}`)?\n\n"
                f"**Role ID:** `{role.id}`\n"
                f"**Members Affected:** `{self.member_count}`\n"
                f"**Position:** `{role.position}`\n"
                f"**Color:** `{color_hex}`\n"
                f"**Display Role / Mentionable:** `{'ON' if role.hoist else 'OFF'}` / `{'ON' if role.mentionable else 'OFF'}`"
                f"{perm_note}\n\n"
                f"*{ROLE_EMOJI_WARN} This action cannot be undone.*"
            ),
            color=FRIDAY_SKIN_COLOR,
            timestamp=discord.utils.utcnow(),
        )
        emb.set_footer(text="Panel expires after 3 minutes of inactivity • Friday Role Studio")
        return emb

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.author_id:
            await interaction.response.send_message(
                f"{ROLE_EMOJI_CROSS} Only <@{self.author_id}> can respond to this role deletion panel.",
                ephemeral=True,
            )
            return False
        if self.resolved:
            await interaction.response.send_message(
                f"{ROLE_EMOJI_WARN} This role deletion panel is already closed.",
                ephemeral=True,
            )
            return False
        if not self.cog.check_mod_permission(interaction, "manage_roles"):
            await interaction.response.send_message(
                f"{ROLE_EMOJI_CROSS} Only members with **Manage Roles**, **Administrator**, or the **Server Owner** can delete roles.",
                ephemeral=True,
            )
            return False
        return True

    async def _on_confirm(self, interaction: discord.Interaction):
        self.resolved = True
        for c in self.children:
            c.disabled = True
        await interaction.response.defer()

        guild = interaction.guild
        role = guild.get_role(self.role_id)
        if not role:
            emb = discord.Embed(
                title=f"{ROLE_EMOJI_WARN} Role Already Deleted",
                description=f"`@{self.role_name}` (`{self.role_id}`) no longer exists.",
                color=discord.Color.dark_grey(),
                timestamp=discord.utils.utcnow(),
            )
            await interaction.edit_original_response(embed=emb, view=self)
            self.stop()
            return

        bot_member = guild.me or guild.get_member(self.cog.bot.user.id)
        if not bot_member or not bot_member.guild_permissions.manage_roles or role.position >= bot_member.top_role.position:
            emb = discord.Embed(
                title=f"{ROLE_EMOJI_CROSS} Cannot Delete Role",
                description=f"Friday cannot delete `@{role.name}` because it is at or above Friday's highest role (or missing **Manage Roles**).",
                color=discord.Color.red(),
            )
            await interaction.edit_original_response(embed=emb, view=self)
            self.stop()
            return

        if interaction.user.id != guild.owner_id and interaction.user.id != 1437092585796665477 and role.position >= interaction.user.top_role.position:
            emb = discord.Embed(
                title=f"{ROLE_EMOJI_CROSS} Hierarchy Violation",
                description=f"You can no longer delete `@{role.name}` because it is at or above your highest role.",
                color=discord.Color.red(),
            )
            await interaction.edit_original_response(embed=emb, view=self)
            self.stop()
            return

        mem_count = len(role.members)
        try:
            await role.delete(reason=f"Deleted by {interaction.user} ({interaction.user.id}) via /role delete")
        except discord.Forbidden:
            emb = discord.Embed(
                title=f"{ROLE_EMOJI_CROSS} Permission Denied",
                description=f"Friday lacks permission to delete `@{role.name}`.",
                color=discord.Color.red(),
            )
            await interaction.edit_original_response(embed=emb, view=self)
            self.stop()
            return
        except Exception as e:
            emb = discord.Embed(
                title=f"{ROLE_EMOJI_CROSS} Deletion Failed",
                description=f"Could not delete `@{role.name}`: `{e}`",
                color=discord.Color.red(),
            )
            await interaction.edit_original_response(embed=emb, view=self)
            self.stop()
            return

        done_emb = discord.Embed(
            title=f"{ROLE_EMOJI_OK} Role Deleted Successfully",
            description=(
                f"**Deleted Role:** `@{self.role_name}` (`{self.role_id}`)\n"
                f"**Members Removed From Role:** `{mem_count}`"
            ),
            color=self.role_color,
            timestamp=discord.utils.utcnow(),
        )
        done_emb.set_footer(text=f"Deleted by {interaction.user.display_name} • Friday Role Studio")
        await interaction.edit_original_response(embed=done_emb, view=self, allowed_mentions=discord.AllowedMentions.none())
        self.stop()

    async def _on_cancel(self, interaction: discord.Interaction):
        self.resolved = True
        for c in self.children:
            c.disabled = True
        cancel_emb = discord.Embed(
            title=f"{ROLE_EMOJI_CROSS} Role Deletion Cancelled",
            description=f"Cancelled by <@{interaction.user.id}>. `@{self.role_name}` was **not** deleted.",
            color=discord.Color.dark_grey(),
            timestamp=discord.utils.utcnow(),
        )
        await interaction.response.edit_message(embed=cancel_emb, view=self)
        self.stop()

    async def on_timeout(self):
        if self.resolved:
            return
        self.resolved = True
        for c in self.children:
            c.disabled = True
        if self.message:
            try:
                tm_emb = discord.Embed(
                    title=f"{ROLE_EMOJI_WARN} Role Deletion Timed Out",
                    description=f"This panel stayed inactive for **3 minutes**. `@{self.role_name}` was **not** deleted.",
                    color=discord.Color.dark_grey(),
                    timestamp=discord.utils.utcnow(),
                )
                await self.message.edit(embed=tm_emb, view=self)
            except Exception:
                pass


def _normalize_role_text(text: str) -> str:
    """Normalizes fancy Unicode fonts, decorative symbols, and zero-width chars to plain ASCII tokens."""
    if not text:
        return ""
    try:
        from agent_beta import _normalize_for_match
        return _normalize_for_match(text)
    except Exception:
        s = re.sub(r"[^a-zA-Z0-9\s\-]+", " ", str(text).lower())
        return re.sub(r"\s+", " ", s).strip()


def _fuzzy_match_roles(roles: list, query: str) -> tuple:
    """
    Matches a role query against `roles` handling:
      - Exact raw / normalized font-stripped matches
      - Whole-word boundary matches (so 'male' strictly beats 'female')
      - Typos, missing/swapped symbols, missing spaces, and extra letters via SequenceMatcher
    Returns (exact_role_or_None, sorted_candidates[(score, role), ...]).
    """
    q_raw = (query or "").strip().lstrip("@")
    q_low = q_raw.lower()
    q_norm = _normalize_role_text(q_raw)
    q_compact = q_norm.replace(" ", "").replace("-", "")
    if not q_low:
        return None, []

    exact_hits = [r for r in roles if r.name.lower() == q_low or (q_norm and _normalize_role_text(r.name) == q_norm)]
    if len(exact_hits) == 1:
        return exact_hits[0], [(1.0, exact_hits[0])]
    if len(exact_hits) > 1:
        return None, [(1.0, r) for r in exact_hits]

    candidates = []
    seen_ids = set()
    if q_norm:
        wb_pat = re.compile(rf"(?<![a-z0-9]){re.escape(q_norm)}(?![a-z0-9])")
        for r in roles:
            rn = _normalize_role_text(r.name)
            if rn and wb_pat.search(rn):
                sc = 0.94 if len(rn.split()) == len(q_norm.split()) else 0.89
                candidates.append((sc, r))
                seen_ids.add(r.id)

    for r in roles:
        if r.id in seen_ids:
            continue
        rl = r.name.lower()
        rn = _normalize_role_text(r.name)
        rn_compact = rn.replace(" ", "").replace("-", "")
        best = max(
            difflib.SequenceMatcher(None, q_low, rl).ratio(),
            difflib.SequenceMatcher(None, q_norm, rn).ratio() if (q_norm and rn) else 0.0,
            difflib.SequenceMatcher(None, q_compact, rn_compact).ratio() if (q_compact and rn_compact) else 0.0,
        )
        if q_norm and rn:
            r_tokens = [t for t in rn.replace("-", " ").split() if t]
            for tok in r_tokens:
                best = max(best, difflib.SequenceMatcher(None, q_norm, tok).ratio())
                if q_compact:
                    best = max(best, difflib.SequenceMatcher(None, q_compact, tok).ratio())
            if q_norm in rn:
                best = max(best, 0.82 if rn.startswith(q_norm) else 0.72)
            elif q_compact and len(q_compact) >= 3 and q_compact in rn_compact:
                best = max(best, 0.80)
        elif q_low in rl:
            best = max(best, 0.82 if rl.startswith(q_low) else 0.72)

        if best >= 0.45:
            candidates.append((best, r))

    candidates.sort(key=lambda x: x[0], reverse=True)
    return None, candidates


async def resolve_role_icon_input(guild: discord.Guild, bot, http_session, raw_emoji: str) -> tuple:
    """
    Resolves a role icon input into `(icon_val_or_None, display_label, error_or_None)`.
    Supports removal keywords, `<:name:id>` / `<a:name:id>` custom emojis (4 MB cap),
    `:name:` shorthand, and standard Unicode emojis.
    """
    clean = (raw_emoji or "").strip()
    if not clean:
        return None, "", "Please provide an emoji (or `remove` to clear the role icon)."
    if clean.lower() in ("none", "remove", "clear", "0", "delete", "off", "reset"):
        return None, "removed", None

    custom_m = re.match(r'^<a?:([a-zA-Z0-9_]+):([0-9]+)>$', clean)
    icon_val = None
    if custom_m:
        emoji_id = int(custom_m.group(2))
        custom_emoji = guild.get_emoji(emoji_id) or (bot.get_emoji(emoji_id) if bot else None)
        if not custom_emoji and bot:
            try:
                custom_emoji = await bot.fetch_emoji(emoji_id)
            except Exception:
                custom_emoji = None
        if custom_emoji:
            try:
                icon_val = await custom_emoji.read()
            except Exception as e:
                return None, clean, f"Failed to load custom emoji bytes: {e}"
        elif http_session is not None:
            try:
                async with http_session.get(f"https://cdn.discordapp.com/emojis/{emoji_id}.png") as resp:
                    if resp.status == 200:
                        data = await resp.content.read(4 * 1024 * 1024 + 1)
                        if len(data) <= 4 * 1024 * 1024:
                            icon_val = data
            except Exception:
                pass
        if not icon_val:
            return None, clean, f"Could not find or load custom emoji `{clean}`."
        return icon_val, clean, None

    if re.match(r'^:[a-zA-Z0-9_]{2,32}:$', clean):
        ename = clean.strip(":").lower()
        found = next((e for e in guild.emojis if e.name.lower() == ename), None)
        if not found and bot:
            found = next((e for e in bot.emojis if e.name.lower() == ename), None)
        if found:
            try:
                return await found.read(), str(found), None
            except Exception as e:
                return None, clean, f"Failed to load emoji `:{ename}:`: {e}"
        return None, clean, f"Could not find custom emoji `{clean}` on this server."

    return clean, clean, None


class Moderation(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self._unlocking_channels = set()
        self._unban_cache = {}   # gid -> (monotonic_ts, [(id, name, global_name, str_name)])
        self._http_session: Optional[aiohttp.ClientSession] = None

    async def cog_load(self):
        if not self.tempban_expiry_loop.is_running():
            self.tempban_expiry_loop.start()

    async def cog_unload(self):
        if self.tempban_expiry_loop.is_running():
            self.tempban_expiry_loop.cancel()
        if self._http_session and not self._http_session.closed:
            try:
                await self._http_session.close()
            except Exception:
                pass

    async def _get_http_session(self) -> aiohttp.ClientSession:
        if self._http_session is None or self._http_session.closed:
            self._http_session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=10))
        return self._http_session

    async def _log_case(self, guild_id, action: str, target, mod, reason: str, expires_at: Optional[float] = None) -> int:
        try:
            return await case_store.add_case_async(
                guild_id=guild_id,
                action=action,
                target_id=getattr(target, "id", target),
                target_name=getattr(target, "name", str(getattr(target, "id", target))),
                mod_id=getattr(mod, "id", mod),
                mod_name=getattr(mod, "name", str(getattr(mod, "id", mod))),
                reason=reason,
                expires_at=expires_at,
            )
        except Exception as e:
            print(f"⚠️ [CaseStore] Failed recording {action} case: {e}")
            return 0

    async def _deactivate_tempbans(self, guild_id, target_id):
        try:
            await case_store.deactivate_active_tempbans_async(guild_id, target_id)
        except Exception as e:
            print(f"⚠️ [CaseStore] Failed deactivating old tempbans for {target_id} in {guild_id}: {e}")

    async def _maybe_escalate_warn(self, guild: discord.Guild, member: discord.Member, total_warns: int, mod) -> Optional[str]:
        """Auto-escalate repeated warnings (3->10m timeout, 5->1h timeout, 7->kick) safely."""
        if not member or member.bot or member.id == guild.owner_id:
            return None
        if getattr(member.guild_permissions, "administrator", False):
            return None
        bot_m = guild.me or guild.get_member(self.bot.user.id)
        if bot_m and member.top_role >= bot_m.top_role:
            return None

        esc_reason = f"Auto-escalation: reached {total_warns} warnings."
        try:
            if total_warns == 3:
                await member.timeout(datetime.timedelta(minutes=10), reason=esc_reason)
                cid = await self._log_case(guild.id, "TIMEOUT", member, self.bot.user, esc_reason)
                return f"Auto-escalated: **10m timeout**" + (f" (Case `#{cid}`)" if cid else "")
            elif total_warns == 5:
                await member.timeout(datetime.timedelta(hours=1), reason=esc_reason)
                cid = await self._log_case(guild.id, "TIMEOUT", member, self.bot.user, esc_reason)
                return f"Auto-escalated: **1h timeout**" + (f" (Case `#{cid}`)" if cid else "")
            elif total_warns >= 7:
                await member.kick(reason=esc_reason)
                cid = await self._log_case(guild.id, "KICK", member, self.bot.user, esc_reason)
                return f"Auto-escalated: **kicked**" + (f" (Case `#{cid}`)" if cid else "")
        except Exception:
            return None
        return None

    @tasks.loop(seconds=60)
    async def tempban_expiry_loop(self):
        """Automatically unbans users whose /tempban duration has expired (survives VM restarts)."""
        try:
            expired = await case_store.get_expired_tempbans_async()
        except Exception as e:
            print(f"⚠️ [TempBan Loop] {e}")
            return
        for row in expired:
            gid_s = str(row["guild_id"])
            uid_s = str(row["target_id"])
            case_id = int(row["case_id"])
            if not gid_s.isdigit() or not uid_s.isdigit():
                await case_store.mark_case_inactive_async(gid_s, case_id)
                continue
            guild = self.bot.get_guild(int(gid_s))
            if not guild:
                continue
            try:
                await guild.unban(discord.Object(id=int(uid_s)), reason=f"Tempban expired (Case #{case_id})")
                await self._log_case(guild.id, "UNBAN", discord.Object(id=int(uid_s)), self.bot.user, f"Tempban expired (Case #{case_id})")
            except discord.NotFound:
                pass
            except Exception as e:
                print(f"⚠️ [TempBan Unban] Case #{case_id} in {gid_s}: {e}")
                continue
            await case_store.mark_case_inactive_async(gid_s, case_id)

        # Agent Beta v3: expire timed auto-revert roles (piggybacks existing 60s loop — zero extra tasks!)
        temp_roles = db.data.get("temp_roles") if isinstance(getattr(db, "data", None), dict) else None
        if isinstance(temp_roles, list) and temp_roles:
            now_ts = time.time()
            remaining = []
            changed = False
            for entry in temp_roles:
                try:
                    exp = float(entry.get("expires_at", 0))
                    if exp > now_ts:
                        remaining.append(entry)
                        continue
                    changed = True
                    gid_s = str(entry.get("guild_id", ""))
                    uid_s = str(entry.get("user_id", ""))
                    rid_s = str(entry.get("role_id", ""))
                    if not (gid_s.isdigit() and uid_s.isdigit() and rid_s.isdigit()):
                        continue
                    guild = self.bot.get_guild(int(gid_s))
                    if not guild:
                        continue
                    member = guild.get_member(int(uid_s))
                    role = guild.get_role(int(rid_s))
                    if member and role and role in member.roles:
                        await member.remove_roles(role, reason="Agent Beta timed role expired")
                except Exception as tr_err:
                    print(f"⚠️ [TempRole Loop] {tr_err}")
            if changed:
                db.data["temp_roles"] = remaining
                db.save_data()

        # Friday Pilot v4: restart-safe, zero-duplicate scheduled tasks (piggybacks existing 60s loop)
        try:
            from agent_beta import execute_due_pilot_schedules
            await execute_due_pilot_schedules(self.bot)
        except Exception as ps_err:
            print(f"⚠️ [PilotScheduler Loop] {ps_err}")

    @tempban_expiry_loop.before_loop
    async def _before_tempban_loop(self):
        await self.bot.wait_until_ready()

    def check_mod_permission(self, interaction: discord.Interaction, perm_name: str) -> bool:
        """Strict runtime check verifying Administrator, Server Owner, or the explicit moderation permission."""
        if not interaction.guild:
            return False
        if interaction.user.id == interaction.guild.owner_id:
            return True
        perms = getattr(interaction.user, "guild_permissions", None)
        if not perms:
            return False
        if perms.administrator:
            return True
        return getattr(perms, perm_name, False)

    async def require_mod_permission(self, interaction: discord.Interaction, perm_name: str, friendly_name: str) -> bool:
        """Enforces runtime permission; sends an authentic error box if unauthorized."""
        if not interaction.guild:
            await reply_box(interaction, "This command can only be used inside a server.", title="SERVER ONLY", status="warning", ephemeral=True)
            return False
        if self.check_mod_permission(interaction, perm_name):
            return True
        gid = str(interaction.guild.id)
        err_tpl = db.custom_responses.get(gid, {}).get(
            f"perm_err_{perm_name}",
            f"You do not possess the required **{friendly_name}** permission to execute this moderation action."
        )
        await reply_box(interaction, err_tpl, title="PERMISSION DENIED", status="danger", ephemeral=True)
        return False

    async def require_any_mod_permission(self, interaction: discord.Interaction, perm_names: tuple, friendly_name: str) -> bool:
        """Enforces runtime permission when any of the supplied moderation permissions grants access."""
        if any(self.check_mod_permission(interaction, p) for p in perm_names):
            return True
        await reply_box(
            interaction,
            f"You need at least one of **{friendly_name}** permissions to access moderation cases.",
            title="PERMISSION DENIED",
            status="danger",
            ephemeral=True,
        )
        return False

    @app_commands.command(name="ban", description="Ban a member or User ID (hackban works even if they already left).")
    @app_commands.describe(
        user="Member or User ID to ban",
        delete_days="Days of messages to wipe (0-7)",
        reason="Reason for the ban"
    )
    @app_commands.default_permissions(ban_members=True)
    async def ban(
        self,
        interaction: discord.Interaction,
        user: discord.User,
        delete_days: app_commands.Range[int, 0, 7] = 0,
        reason: str = "Rule violation."
    ):
        if not await self.require_mod_permission(interaction, "ban_members", "Ban Members"):
            return
        gid = str(interaction.guild.id)
        if user.id == interaction.user.id:
            await reply_box(interaction, "You cannot ban yourself.", title="INVALID TARGET", status="warning", ephemeral=True)
            return
        if user.id == interaction.guild.owner_id:
            await reply_box(interaction, "You cannot ban the server owner.", title="INVALID TARGET", status="danger", ephemeral=True)
            return
        member = interaction.guild.get_member(user.id)
        if member:
            if interaction.user.top_role <= member.top_role and interaction.user != interaction.guild.owner:
                err_tpl = db.custom_responses.get(gid, {}).get("hierarchy_err", "You cannot moderate someone with a higher or equal role hierarchy.")
                await reply_box(interaction, err_tpl.replace("{member}", member.mention), title="HIERARCHY CONFLICT", status="danger", ephemeral=True)
                return
            bot_member = interaction.guild.me or interaction.guild.get_member(self.bot.user.id)
            if bot_member and member.top_role >= bot_member.top_role:
                err_tpl = db.custom_responses.get(gid, {}).get("perm_err_ban", "Friday's role hierarchy is not high enough to ban this user.")
                await reply_box(interaction, err_tpl.replace("{member}", member.mention), title="PERMISSION FAULT", status="danger", ephemeral=True)
                return
        bot_member = interaction.guild.me or interaction.guild.get_member(self.bot.user.id)
        if bot_member and not bot_member.guild_permissions.ban_members:
            await reply_box(interaction, "Friday lacks the **Ban Members** permission in this server.", title="PERMISSION FAULT", status="danger", ephemeral=True)
            return
        await interaction.response.defer(ephemeral=False)
        try:
            await interaction.guild.ban(
                user,
                reason=f"[Staff: {interaction.user.name} ({interaction.user.id})] {reason}",
                delete_message_seconds=int(delete_days) * 86400
            )
            self._unban_cache.pop(gid, None)
            await self._deactivate_tempbans(interaction.guild.id, user.id)
            case_id = await self._log_case(interaction.guild.id, "BAN", user, interaction.user, reason)
            mode_lbl = "Hackban" if member is None else "Ban"
            msg_fmt = db.custom_responses.get(gid, {}).get("ban_success", "Successfully banned {member}.\nReason: {reason}")
            formatted = msg_fmt.replace("{member}", f"<@{user.id}> (`{user.id}`)").replace("{reason}", reason)
            case_part = f"**Case ID:** `#{case_id}` • " if case_id else ""
            await reply_box(interaction, f"{formatted}\n{case_part}**Type:** `{mode_lbl}`", title="BAN EXECUTED", status="danger")
        except discord.Forbidden:
            err_tpl = db.custom_responses.get(gid, {}).get("perm_err_ban", "Friday lacks permission or role hierarchy to ban this user.")
            await reply_box(interaction, err_tpl.replace("{member}", f"<@{user.id}>"), title="PERMISSION FAULT", status="danger", ephemeral=True)

    @app_commands.command(name="tempban", description="Temporarily ban a user and auto-unban them when the timer expires.")
    @app_commands.describe(
        user="Member or User ID to tempban",
        duration="Duration e.g. 30m, 6h, 7d, 2w (max 365d)",
        delete_days="Days of messages to wipe (0-7)",
        reason="Reason for the tempban"
    )
    @app_commands.default_permissions(ban_members=True)
    async def tempban(
        self,
        interaction: discord.Interaction,
        user: discord.User,
        duration: str,
        delete_days: app_commands.Range[int, 0, 7] = 0,
        reason: str = "Temporary ban."
    ):
        if not await self.require_mod_permission(interaction, "ban_members", "Ban Members"):
            return
        secs, disp, err = parse_ban_duration(duration)
        if err:
            await reply_box(interaction, err, title="INVALID DURATION", status="warning", ephemeral=True)
            return
        if user.id == interaction.user.id or user.id == interaction.guild.owner_id:
            await reply_box(interaction, "You cannot tempban yourself or the server owner.", title="INVALID TARGET", status="warning", ephemeral=True)
            return
        member = interaction.guild.get_member(user.id)
        if member:
            if interaction.user.top_role <= member.top_role and interaction.user != interaction.guild.owner:
                await reply_box(interaction, "You cannot moderate someone with a higher or equal role.", title="HIERARCHY CONFLICT", status="danger", ephemeral=True)
                return
            bot_member = interaction.guild.me or interaction.guild.get_member(self.bot.user.id)
            if bot_member and member.top_role >= bot_member.top_role:
                await reply_box(interaction, "Friday's role hierarchy is not high enough to ban this user.", title="PERMISSION FAULT", status="danger", ephemeral=True)
                return
        bot_member = interaction.guild.me or interaction.guild.get_member(self.bot.user.id)
        if bot_member and not bot_member.guild_permissions.ban_members:
            await reply_box(interaction, "Friday lacks the **Ban Members** permission in this server.", title="PERMISSION FAULT", status="danger", ephemeral=True)
            return
        await interaction.response.defer(ephemeral=False)
        expires_at = time.time() + secs
        try:
            await interaction.guild.ban(
                user,
                reason=f"[Staff: {interaction.user.name} ({interaction.user.id})] Tempban ({disp}): {reason}",
                delete_message_seconds=int(delete_days) * 86400
            )
            self._unban_cache.pop(str(interaction.guild.id), None)
            await self._deactivate_tempbans(interaction.guild.id, user.id)
            case_id = await self._log_case(interaction.guild.id, "TEMPBAN", user, interaction.user, reason, expires_at=expires_at)
            exp_ts = int(expires_at)
            case_line = f"\n**Case ID:** `#{case_id}`" if case_id else ""
            await reply_box(
                interaction,
                f"Temporarily banned <@{user.id}> (`{user.id}`) for **{disp}**.\n**Expires:** <t:{exp_ts}:R> (<t:{exp_ts}:f>)\n**Reason:** {reason}{case_line}",
                title="TEMPBAN EXECUTED",
                status="danger"
            )
        except discord.Forbidden:
            await reply_box(interaction, "Friday lacks permission to ban this user.", title="PERMISSION FAULT", status="danger", ephemeral=True)

    @app_commands.command(name="softban", description="Kick a member and wipe their recent messages (ban + instant unban).")
    @app_commands.describe(
        member="Member to softban",
        delete_days="Days of messages to wipe (1-7)",
        reason="Reason for the softban"
    )
    @app_commands.default_permissions(ban_members=True)
    async def softban(
        self,
        interaction: discord.Interaction,
        member: discord.Member,
        delete_days: app_commands.Range[int, 1, 7] = 1,
        reason: str = "Softban (kick + message wipe)."
    ):
        if not await self.require_mod_permission(interaction, "ban_members", "Ban Members"):
            return
        if member.id == interaction.user.id or member.id == interaction.guild.owner_id:
            await reply_box(interaction, "You cannot softban yourself or the server owner.", title="INVALID TARGET", status="warning", ephemeral=True)
            return
        if interaction.user.top_role <= member.top_role and interaction.user != interaction.guild.owner:
            await reply_box(interaction, "You cannot moderate someone with a higher or equal role.", title="HIERARCHY CONFLICT", status="danger", ephemeral=True)
            return
        bot_member = interaction.guild.me or interaction.guild.get_member(self.bot.user.id)
        if bot_member and not bot_member.guild_permissions.ban_members:
            await reply_box(interaction, "Friday lacks the **Ban Members** permission in this server.", title="PERMISSION FAULT", status="danger", ephemeral=True)
            return
        if bot_member and member.top_role >= bot_member.top_role:
            await reply_box(interaction, "Friday's role hierarchy is not high enough to softban this user.", title="PERMISSION FAULT", status="danger", ephemeral=True)
            return
        await interaction.response.defer(ephemeral=False)
        try:
            await interaction.guild.ban(
                member,
                reason=f"[Staff: {interaction.user.name} ({interaction.user.id})] Softban: {reason}",
                delete_message_seconds=int(delete_days) * 86400
            )
        except discord.Forbidden:
            await reply_box(interaction, "Friday lacks permission to softban this user.", title="PERMISSION FAULT", status="danger", ephemeral=True)
            return

        # Ban succeeded; attempt immediate unban separately so partial failures stay accurately logged.
        try:
            await interaction.guild.unban(
                member,
                reason=f"[Staff: {interaction.user.name} ({interaction.user.id})] Softban auto-unban"
            )
        except Exception as unban_err:
            self._unban_cache.pop(str(interaction.guild.id), None)
            await self._deactivate_tempbans(interaction.guild.id, member.id)
            cid = await self._log_case(interaction.guild.id, "BAN", member, interaction.user, f"[Softban unban failed] {reason}")
            case_line = f"\n**Case ID:** `#{cid}`" if cid else ""
            await reply_box(
                interaction,
                f"⚠️ Banned {member.mention} (`{member.id}`) and wiped **{delete_days}d** of messages, but the automatic unban failed (`{unban_err}`).\nThey remain **banned** — run `/unban {member.id}` to complete the softban.{case_line}",
                title="SOFTBAN PARTIAL FAILURE",
                status="warning"
            )
            return

        case_id = await self._log_case(interaction.guild.id, "SOFTBAN", member, interaction.user, reason)
        case_line = f"\n**Case ID:** `#{case_id}`" if case_id else ""
        await reply_box(
            interaction,
            f"Softbanned {member.mention} (`{member.id}`) and wiped **{delete_days}d** of messages.\n**Reason:** {reason}{case_line}",
            title="SOFTBAN EXECUTED",
            status="warning"
        )

    case_group = app_commands.Group(
        name="case",
        description="Inspect moderation Case IDs, user history, and update case reasons",
        default_permissions=None
    )

    @case_group.command(name="view", description="Inspect a single moderation case by its #CaseID.")
    async def case_view(self, interaction: discord.Interaction, case_id: int):
        if not await self.require_any_mod_permission(interaction, ("moderate_members", "kick_members", "ban_members"), "Moderate Members, Kick Members, or Ban Members"):
            return
        row = await case_store.get_case_async(interaction.guild.id, case_id)
        if not row:
            await reply_box(interaction, f"Case `#{case_id}` was not found in this server.", title="CASE NOT FOUND", status="warning", ephemeral=True)
            return
        created_ts = int(row["created_at"])
        lines = [
            f"**Action:** `{row['action']}`" + (" *(Expired/Closed)*" if not row.get("active", 1) else ""),
            f"**Target:** <@{row['target_id']}> (`{row['target_name']}` • `{row['target_id']}`)",
            f"**Moderator:** <@{row['mod_id']}> (`{row['mod_name']}`)",
            f"**Reason:** {row['reason']}",
            f"**Created:** <t:{created_ts}:f> (<t:{created_ts}:R>)",
        ]
        if row.get("updated_by"):
            lines.append(f"**Updated By:** `{row['updated_by']}`")
        if row.get("expires_at"):
            exp_ts = int(row["expires_at"])
            lines.append(f"**Expires:** <t:{exp_ts}:f> (<t:{exp_ts}:R>)")
        emb = discord.Embed(title=f"Moderation Case #{row['case_id']}", description="\n".join(lines), color=FRIDAY_SKIN_COLOR, timestamp=discord.utils.utcnow())
        await interaction.response.send_message(embed=emb, allowed_mentions=discord.AllowedMentions.none())

    @case_group.command(name="history", description="View the moderation case history for a user.")
    @app_commands.describe(user="User to inspect", page="History page (10 cases per page)")
    async def case_history(self, interaction: discord.Interaction, user: discord.User, page: app_commands.Range[int, 1, 50] = 1):
        if not await self.require_any_mod_permission(interaction, ("moderate_members", "kick_members", "ban_members"), "Moderate Members, Kick Members, or Ban Members"):
            return
        offset = (int(page) - 1) * 10
        rows, counts = await case_store.get_user_history_async(interaction.guild.id, user.id, limit=10, offset=offset)
        if not rows:
            if int(page) > 1 and counts:
                await reply_box(interaction, f"No cases on **page {page}** for <@{user.id}>.", title="END OF HISTORY", status="info", ephemeral=True)
            else:
                await reply_box(interaction, f"<@{user.id}> has a clean record — no moderation cases found.", title="CLEAN RECORD", status="success", ephemeral=True)
            return
        total_cases = sum(counts.values())
        total_pages = max(1, (total_cases + 9) // 10)
        summary = " • ".join(f"`{k}`: **{v}**" for k, v in sorted(counts.items()))
        lines = []
        for r in rows:
            ts = int(r["created_at"])
            lines.append(f"**`#{r['case_id']}`** `{r['action']}` — {r['reason'][:90]} *(by {r['mod_name']}, <t:{ts}:R>)*")
        emb = discord.Embed(
            title=f"Case History • {user.name}",
            description=f"{summary}\n\n" + "\n".join(lines),
            color=FRIDAY_SKIN_COLOR,
            timestamp=discord.utils.utcnow()
        )
        emb.set_footer(text=f"User ID: {user.id} • Page {page}/{total_pages} • Total {total_cases} case(s)")
        await interaction.response.send_message(embed=emb, allowed_mentions=discord.AllowedMentions.none())

    @case_group.command(name="reason", description="Update the reason for an existing moderation #CaseID.")
    async def case_reason(self, interaction: discord.Interaction, case_id: int, new_reason: str):
        if not await self.require_any_mod_permission(interaction, ("moderate_members", "kick_members", "ban_members"), "Moderate Members, Kick Members, or Ban Members"):
            return
        clean_reason = (new_reason or "").strip()[:500]
        if not clean_reason:
            await reply_box(interaction, "Reason cannot be empty.", title="INVALID REASON", status="warning", ephemeral=True)
            return
        existing = await case_store.get_case_async(interaction.guild.id, case_id)
        if not existing:
            await reply_box(interaction, f"Case `#{case_id}` was not found in this server.", title="CASE NOT FOUND", status="warning", ephemeral=True)
            return
        is_owner_or_admin = (
            interaction.user.id == interaction.guild.owner_id
            or getattr(interaction.user.guild_permissions, "administrator", False)
        )
        if not is_owner_or_admin:
            orig_mod_s = str(existing.get("mod_id", ""))
            if orig_mod_s == str(interaction.guild.owner_id):
                await reply_box(
                    interaction,
                    f"You cannot edit Case `#{case_id}` because it was issued by the **Server Owner**.",
                    title="HIERARCHY CONFLICT",
                    status="danger",
                    ephemeral=True,
                )
                return
            if orig_mod_s != str(interaction.user.id):
                orig_mod = interaction.guild.get_member(int(orig_mod_s)) if orig_mod_s.isdigit() else None
                if orig_mod is None:
                    await reply_box(
                        interaction,
                        f"You cannot edit Case `#{case_id}` because the original moderator is no longer in this server (or it was created automatically). Ask an **Administrator** or the **Server Owner**.",
                        title="HIERARCHY CONFLICT",
                        status="danger",
                        ephemeral=True,
                    )
                    return
                if orig_mod.top_role >= interaction.user.top_role:
                    await reply_box(
                        interaction,
                        f"You cannot edit Case `#{case_id}` because it was issued by a moderator with an equal or higher role ({orig_mod.mention}).",
                        title="HIERARCHY CONFLICT",
                        status="danger",
                        ephemeral=True,
                    )
                    return
        old_reason = str(existing.get("reason", ""))
        updated_by = f"{interaction.user.name} ({interaction.user.id})"
        updated = await case_store.update_reason_async(interaction.guild.id, case_id, clean_reason, updated_by=updated_by)
        if not updated:
            await reply_box(interaction, f"Case `#{case_id}` was not found in this server.", title="CASE NOT FOUND", status="warning", ephemeral=True)
            return
        await reply_box(interaction, f"Updated **Case `#{case_id}`** (`{updated['action']}`) reason to:\n> {updated['reason']}", title="CASE UPDATED", status="success")

        # Log old -> new reason diff to the relevant audit channel
        try:
            gid = str(interaction.guild.id)
            logs_map = db.server_logs.get(gid, {})
            act = str(updated.get("action", "")).upper()
            if act in ("BAN", "TEMPBAN", "SOFTBAN", "UNBAN"):
                ch_id = logs_map.get("audit-banned") or logs_map.get("audit-abuse")
            elif act in ("TIMEOUT", "UNTIMEOUT"):
                ch_id = logs_map.get("audit-timeouts") or logs_map.get("audit-abuse")
            elif act == "STRIP_ROLES":
                ch_id = logs_map.get("audit-antinuke") or logs_map.get("audit-abuse")
            else:
                ch_id = logs_map.get("audit-warns") or logs_map.get("audit-abuse")
            if ch_id and str(ch_id).isdigit():
                log_ch = self.bot.get_channel(int(ch_id))
                if log_ch:
                    diff_emb = make_box_embed(
                        title=f"AUDIT: CASE #{case_id} REASON EDITED",
                        description=(
                            f"• **Action:** `{act}`\n"
                            f"• **Target:** <@{updated['target_id']}> (`{updated['target_id']}`)\n"
                            f"• **Edited By:** {interaction.user.mention} (`{updated_by}`)\n"
                            f"• **Old Reason:** {old_reason[:400] or '*None*'}\n"
                            f"• **New Reason:** {updated['reason'][:400]}"
                        ),
                        status="info",
                    )
                    await log_ch.send(embed=diff_emb, allowed_mentions=discord.AllowedMentions.none())
        except Exception:
            pass

    async def unban_autocomplete(self, interaction: discord.Interaction, current: str):
        choices = []
        if not interaction.guild:
            return choices
        gid = str(interaction.guild.id)
        now_m = time.monotonic()
        cached = self._unban_cache.get(gid)
        if cached and (now_m - cached[0]) <= 15.0:
            entries = cached[1]
        else:
            entries = []
            try:
                async for ban_entry in interaction.guild.bans(limit=100):
                    u = ban_entry.user
                    entries.append((str(u.id), u.name))
                self._unban_cache[gid] = (now_m, entries)
            except Exception:
                entries = []
        q = (current or "").lower()
        for uid_s, uname in entries:
            label = f"{uname} ({uid_s})"
            if not q or q in label.lower():
                choices.append(app_commands.Choice(name=label[:100], value=uid_s))
            if len(choices) >= 25:
                break
        return choices

    @app_commands.command(name="unban", description="Unban a user by their username, tag, or User ID.")
    @app_commands.autocomplete(user=unban_autocomplete)
    @app_commands.default_permissions(ban_members=True)
    async def unban(self, interaction: discord.Interaction, user: str, reason: str = "Pardoned."):
        if not await self.require_mod_permission(interaction, "ban_members", "Ban Members"):
            return
        await interaction.response.defer(ephemeral=True)
        guild = interaction.guild
        gid = str(interaction.guild.id)
        target_user = None

        if user.isdigit():
            user_id = int(user)
            try:
                ban_entry = await guild.fetch_ban(discord.Object(id=user_id))
                target_user = ban_entry.user
            except Exception:
                target_user = discord.Object(id=user_id)

        if not target_user or isinstance(target_user, discord.Object):
            search_str = user.lower().strip()
            try:
                async for ban_entry in guild.bans(limit=1000):
                    b_user = ban_entry.user
                    if (b_user.name.lower() == search_str or
                        (b_user.global_name and b_user.global_name.lower() == search_str) or
                        str(b_user).lower() == search_str or
                        str(b_user.id) == search_str):
                        target_user = b_user
                        break
            except Exception:
                pass

        if not target_user:
            err_tpl = db.custom_responses.get(gid, {}).get("unban_not_found", "Could not locate any banned user record matching **{user}**.")
            await reply_box(interaction, err_tpl.replace("{user}", user), title="LOOKUP ERROR", status="warning", ephemeral=True)
            return

        try:
            await guild.unban(target_user, reason=f"[Staff: {interaction.user.name} ({interaction.user.id})] {reason}")
            self._unban_cache.pop(gid, None)
            await self._deactivate_tempbans(guild.id, getattr(target_user, "id", target_user))
            case_id = await self._log_case(guild.id, "UNBAN", target_user, interaction.user, reason)
            display_name = target_user.name if hasattr(target_user, 'name') else f"ID {user}"
            msg_fmt = db.custom_responses.get(gid, {}).get("unban_success", "Successfully pardoned and unbanned **{member}**.")
            formatted = msg_fmt.replace("{member}", display_name)
            case_line = f"\n**Case ID:** `#{case_id}`" if case_id else ""
            await reply_box(interaction, f"{formatted}{case_line}", title="UNBAN EXECUTED", status="success")

            if not self.bot.get_cog("Security"):
                log_id = db.server_logs.get(gid, {}).get("audit-banned")
                if log_id and str(log_id).strip().isdigit():
                    log_channel = self.bot.get_channel(int(str(log_id).strip()))
                    if log_channel:
                        audit_embed = make_box_embed(
                            title="AUDIT: USER UNBANNED",
                            description=f"• Target: **{display_name}**\n• Staff: {interaction.user.mention}\n• Reason: {reason}",
                            status="info"
                        )
                        await log_channel.send(embed=audit_embed)
        except discord.NotFound:
            await reply_box(interaction, "That user is not currently recorded on the server ban list.", title="NOT BANNED", status="warning", ephemeral=True)
        except discord.Forbidden:
            err_tpl = db.custom_responses.get(gid, {}).get("perm_err_unban", "Friday lacks permission to unban users in this server.")
            await reply_box(interaction, err_tpl.replace("{user}", user), title="PERMISSION FAULT", status="danger", ephemeral=True)
        except Exception as e:
            await reply_box(interaction, f"Error processing unban: {e}", title="EXECUTION ERROR", status="danger", ephemeral=True)

    @app_commands.command(name="timeout", description="Timeout a member for a set number of minutes.")
    @app_commands.default_permissions(moderate_members=True)
    async def timeout(self, interaction: discord.Interaction, member: discord.Member, minutes: int, reason: str = "Rule violation."):
        if not await self.require_mod_permission(interaction, "moderate_members", "Moderate Members (Timeout)"):
            return
        try:
            gid = str(interaction.guild.id)
            if member.id == interaction.user.id:
                return await reply_box(interaction, "You cannot timeout yourself.", title="INVALID TARGET", status="warning", ephemeral=True)
            if member.id == interaction.guild.owner_id:
                return await reply_box(interaction, "You cannot timeout the server owner.", title="IMMUNITY RESTRICTION", status="warning", ephemeral=True)
            if minutes > 40320:
                return await reply_box(interaction, "Maximum timeout duration allowed by Discord is **28 days** (40,320 minutes).", title="INVALID DURATION", status="warning", ephemeral=True)
            if minutes < 1:
                return await reply_box(interaction, "Timeout duration must be at least **1 minute**.", title="INVALID DURATION", status="warning", ephemeral=True)

            if interaction.user.top_role <= member.top_role and interaction.user != interaction.guild.owner:
                err_tpl = db.custom_responses.get(gid, {}).get("hierarchy_err", "You cannot moderate someone with a higher or equal role hierarchy.")
                return await reply_box(interaction, err_tpl.replace("{member}", member.mention), title="HIERARCHY CONFLICT", status="danger", ephemeral=True)
            if member.guild_permissions.administrator:
                err_tpl = db.custom_responses.get(gid, {}).get("admin_timeout_err", "Cannot apply timeout to a server Administrator.")
                return await reply_box(interaction, err_tpl.replace("{member}", member.mention), title="IMMUNITY RESTRICTION", status="warning", ephemeral=True)
            bot_member = interaction.guild.me or interaction.guild.get_member(self.bot.user.id)
            if bot_member and not bot_member.guild_permissions.moderate_members:
                return await reply_box(interaction, "Friday lacks the **Moderate Members** permission in this server.", title="PERMISSION FAULT", status="danger", ephemeral=True)
            if bot_member and member.top_role >= bot_member.top_role:
                err_tpl = db.custom_responses.get(gid, {}).get("perm_err_timeout", "Friday's role hierarchy is not high enough to timeout this user.")
                return await reply_box(interaction, err_tpl.replace("{member}", member.mention), title="PERMISSION FAULT", status="danger", ephemeral=True)

            # Defer publicly ONLY after all validation checks pass so errors stay cleanly ephemeral!
            await interaction.response.defer(ephemeral=False)

            try:
                duration = datetime.timedelta(minutes=minutes)
                await member.timeout(duration, reason=f"[Staff: {interaction.user.name} ({interaction.user.id})] {reason}")
                case_id = await self._log_case(interaction.guild.id, "TIMEOUT", member, interaction.user, f"({minutes}m) {reason}")
                resp_tpl = db.custom_responses.get(gid, {}).get("timeout_success", "{member} timed out for **{minutes}** minutes.\nReason: {reason}")
                formatted = resp_tpl.replace("{member}", member.mention).replace("{minutes}", str(minutes)).replace("{reason}", reason)
                case_line = f"\n**Case ID:** `#{case_id}`" if case_id else ""
                await reply_box(interaction, f"{formatted}{case_line}", title="TIMEOUT APPLIED", status="warning")

                if not self.bot.get_cog("Security"):
                    log_id = db.server_logs.get(gid, {}).get("audit-timeouts")
                    if log_id:
                        log_channel = self.bot.get_channel(int(log_id))
                        if log_channel:
                            audit_embed = make_box_embed(
                                title="AUDIT: TIMEOUT ENFORCED",
                                description=f"• Target: {member.mention}\n• Duration: `{minutes}m`\n• Staff: {interaction.user.mention}\n• Reason: {reason}",
                                status="warning"
                            )
                            await log_channel.send(embed=audit_embed)
            except discord.Forbidden:
                err_tpl = db.custom_responses.get(gid, {}).get("perm_err_timeout", "Friday lacks permission to modify this user's timeout status.")
                await reply_box(interaction, err_tpl.replace("{member}", member.mention), title="PERMISSION FAULT", status="danger", ephemeral=True)
        except Exception as e:
            await reply_box(interaction, f"Error processing timeout: {e}", title="EXECUTION ERROR", status="danger", ephemeral=True)

    @app_commands.command(name="untimeout", description="Remove a timeout from a member.")
    @app_commands.default_permissions(moderate_members=True)
    async def untimeout(self, interaction: discord.Interaction, member: discord.Member, reason: str = "Timeout lifted."):
        if not await self.require_mod_permission(interaction, "moderate_members", "Moderate Members (Timeout)"):
            return
        try:
            gid = str(interaction.guild.id)
            if member.id == interaction.guild.owner_id:
                return await reply_box(interaction, "The server owner cannot be timed out.", title="IMMUNITY RESTRICTION", status="warning", ephemeral=True)
            if interaction.user.top_role <= member.top_role and interaction.user != interaction.guild.owner:
                err_tpl = db.custom_responses.get(gid, {}).get("hierarchy_err", "You cannot remove a timeout from someone with a higher or equal role.")
                return await reply_box(interaction, err_tpl.replace("{member}", member.mention), title="HIERARCHY CONFLICT", status="danger", ephemeral=True)

            if not member.is_timed_out():
                err_tpl = db.custom_responses.get(gid, {}).get("not_timed_out", "{member} does not currently have an active timeout.")
                return await reply_box(interaction, err_tpl.replace("{member}", member.mention), title="NO TIMEOUT ACTIVE", status="info", ephemeral=True)

            if member.guild_permissions.administrator:
                err_tpl = db.custom_responses.get(gid, {}).get("admin_timeout_err", "Discord restricts timeout modifications on server Administrators.")
                return await reply_box(interaction, err_tpl.replace("{member}", member.mention), title="IMMUNITY RESTRICTION", status="warning", ephemeral=True)

            bot_member = interaction.guild.me or interaction.guild.get_member(self.bot.user.id)
            if bot_member and not bot_member.guild_permissions.moderate_members:
                return await reply_box(interaction, "Friday lacks the **Moderate Members** permission in this server.", title="PERMISSION FAULT", status="danger", ephemeral=True)
            if bot_member and member.top_role >= bot_member.top_role:
                err_tpl = db.custom_responses.get(gid, {}).get("perm_err_timeout", "Friday's role hierarchy is not high enough to modify {member}'s timeout status.")
                return await reply_box(interaction, err_tpl.replace("{member}", member.mention), title="PERMISSION FAULT", status="danger", ephemeral=True)

            # Defer publicly ONLY after all validation checks pass so errors stay cleanly ephemeral!
            await interaction.response.defer(ephemeral=False)

            try:
                await member.timeout(None, reason=f"[Staff: {interaction.user.name} ({interaction.user.id})] {reason}")
                case_id = await self._log_case(interaction.guild.id, "UNTIMEOUT", member, interaction.user, reason)
                resp_tpl = db.custom_responses.get(gid, {}).get("untimeout_success", "Timeout lifted for {member}.\nReason: {reason}")
                formatted = resp_tpl.replace("{member}", member.mention).replace("{reason}", reason)
                case_line = f"\n**Case ID:** `#{case_id}`" if case_id else ""
                await reply_box(interaction, f"{formatted}{case_line}", title="TIMEOUT RESCINDED", status="success")
            except discord.Forbidden:
                err_tpl = db.custom_responses.get(gid, {}).get("perm_err_timeout", "Friday lacks permission to modify this user's timeout status.")
                await reply_box(interaction, err_tpl.replace("{member}", member.mention), title="PERMISSION FAULT", status="danger", ephemeral=True)
        except Exception as e:
            await reply_box(interaction, f"Error processing untimeout: {e}", title="EXECUTION ERROR", status="danger", ephemeral=True)

    @app_commands.command(name="purge", description="Delete a specific number of recent messages in this channel.")
    @app_commands.default_permissions(manage_messages=True)
    async def purge(self, interaction: discord.Interaction, amount: int):
        if not await self.require_mod_permission(interaction, "manage_messages", "Manage Messages"):
            return
        await interaction.response.defer(ephemeral=True)
        is_admin_or_owner = (interaction.user.id == interaction.guild.owner_id or interaction.user.guild_permissions.administrator)
        max_purge = 1000 if is_admin_or_owner else 100
        if not is_admin_or_owner and amount > 100:
            await reply_box(
                interaction,
                "Non-administrator staff with **Manage Messages** can purge up to **100** messages at a time.",
                title="PURGE LIMIT",
                status="warning",
                ephemeral=True
            )
            return
        raw_amount = max(1, min(amount, max_purge))
        gid = str(interaction.guild.id)

        if raw_amount > 50:
            note = f"Are you sure you want to delete **{raw_amount}** messages in {interaction.channel.mention}?"
            if raw_amount > 100:
                note += "\n*(Note: Discord bulk-deletes in batches and skips messages older than 14 days.)*"
            view = PurgeConfirmView(interaction.user.id, interaction.channel, raw_amount, gid=gid, is_slash=True)
            await interaction.followup.send(
                embed=make_box_embed(title="CONFIRM PURGE", description=note, status="warning"),
                view=view,
                ephemeral=True
            )
            return

        try:
            deleted = await interaction.channel.purge(limit=raw_amount)
            msg_fmt = db.custom_responses.get(gid, {}).get("purge_success", "Successfully purged {count} messages from this channel.")
            formatted = msg_fmt.replace("{count}", str(len(deleted)))
            await reply_box(interaction, formatted, title="PURGE EXECUTED", status="info", ephemeral=True)
        except discord.Forbidden:
            err_tpl = db.custom_responses.get(gid, {}).get("perm_err_purge", "Friday lacks Manage Messages permission in this channel.")
            await reply_box(interaction, err_tpl, title="PERMISSION FAULT", status="danger", ephemeral=True)
        except discord.HTTPException:
            await reply_box(interaction, "Discord restricts bots from bulk-deleting messages older than 14 days.", title="PURGE RESTRICTION", status="warning", ephemeral=True)

    async def execute_channel_lock(self, target, user, reason: str = "Channel locked by staff.") -> tuple[bool, str, list[int]]:
        """Ironclad persistent channel lock: locks @everyone and all member roles that have send_messages=True."""
        if isinstance(target, discord.Thread):
            if target.locked:
                return False, "This thread is already locked.", []
            try:
                await target.edit(locked=True, reason=f"Thread locked by {user}: {reason}")
                db.data.setdefault("locked_channels", {})[str(target.id)] = {
                    "is_thread": True,
                    "guild_id": str(target.guild.id),
                    "locked_by": user.id,
                    "timestamp": time.time(),
                    "roles": []
                }
                db.save_data()
                return True, "Thread locked.", []
            except discord.Forbidden:
                return False, "Friday lacks permission to lock this thread.", []

        default_role = target.guild.default_role
        current_ow = target.overwrites_for(default_role)
        current_ow.send_messages = False
        current_ow.add_reactions = False
        if hasattr(current_ow, "send_messages_in_threads"):
            current_ow.send_messages_in_threads = False
        if hasattr(current_ow, "create_public_threads"):
            current_ow.create_public_threads = False
        if hasattr(current_ow, "create_private_threads"):
            current_ow.create_private_threads = False

        try:
            await target.set_permissions(default_role, overwrite=current_ow, reason=f"Channel locked by {user}: {reason}")
        except discord.Forbidden:
            return False, "Friday lacks Manage Channels permission to modify channel overwrites.", []

        affected_roles = []
        for target_obj, ow in list(target.overwrites.items()):
            if isinstance(target_obj, discord.Role) and target_obj != default_role:
                if not (target_obj.permissions.administrator or target_obj.permissions.manage_guild or target_obj.permissions.manage_channels):
                    if ow.send_messages is True:
                        ow.send_messages = False
                        if hasattr(ow, "send_messages_in_threads") and ow.send_messages_in_threads is True:
                            ow.send_messages_in_threads = False
                        if hasattr(ow, "create_public_threads") and ow.create_public_threads is True:
                            ow.create_public_threads = False
                        if hasattr(ow, "create_private_threads") and ow.create_private_threads is True:
                            ow.create_private_threads = False
                        try:
                            await target.set_permissions(target_obj, overwrite=ow, reason=f"Channel locked by {user}: {reason}")
                            affected_roles.append(target_obj.id)
                        except Exception:
                            pass

        db.data.setdefault("locked_channels", {})[str(target.id)] = {
            "is_thread": False,
            "guild_id": str(target.guild.id),
            "locked_by": user.id,
            "timestamp": time.time(),
            "roles": affected_roles
        }
        db.save_data()
        return True, "Channel locked.", affected_roles

    async def execute_channel_unlock(self, target, user, reason: str = "Channel unlocked by staff.") -> tuple[bool, str, int]:
        """Unlocks channel and restores permissions for @everyone and previously denied member roles."""
        if isinstance(target, discord.Thread):
            if not target.locked:
                return False, "This thread is already unlocked.", 0
            try:
                await target.edit(locked=False, reason=f"Thread unlocked by {user}: {reason}")
                db.data.setdefault("locked_channels", {}).pop(str(target.id), None)
                db.save_data()
                return True, "Thread unlocked.", 0
            except discord.Forbidden:
                return False, "Friday lacks permission to unlock this thread.", 0

        stored_info = db.data.setdefault("locked_channels", {}).pop(str(target.id), None)
        db.save_data()

        self._unlocking_channels.add(target.id)
        try:
            default_role = target.guild.default_role
            current_ow = target.overwrites_for(default_role)
            current_ow.send_messages = None
            current_ow.add_reactions = None
            if hasattr(current_ow, "send_messages_in_threads"):
                current_ow.send_messages_in_threads = None
            if hasattr(current_ow, "create_public_threads"):
                current_ow.create_public_threads = None
            if hasattr(current_ow, "create_private_threads"):
                current_ow.create_private_threads = None

            try:
                await target.set_permissions(default_role, overwrite=current_ow, reason=f"Channel unlocked by {user}: {reason}")
            except Exception as unlock_err:
                if stored_info:
                    db.data.setdefault("locked_channels", {})[str(target.id)] = stored_info
                    db.save_data()
                if isinstance(unlock_err, discord.Forbidden):
                    return False, "Friday lacks Manage Channels permission to modify channel overwrites.", 0
                return False, f"Failed to unlock channel due to a temporary Discord error: {unlock_err}", 0

            restored_count = 0
            if stored_info and isinstance(stored_info, dict):
                for r_id in stored_info.get("roles", []):
                    if not str(r_id).strip().isdigit():
                        continue
                    role_obj = target.guild.get_role(int(str(r_id).strip()))
                    if role_obj:
                        ow = target.overwrites_for(role_obj)
                        ow.send_messages = True
                        if hasattr(ow, "send_messages_in_threads"):
                            ow.send_messages_in_threads = None
                        if hasattr(ow, "create_public_threads"):
                            ow.create_public_threads = None
                        if hasattr(ow, "create_private_threads"):
                            ow.create_private_threads = None
                        try:
                            await target.set_permissions(role_obj, overwrite=ow, reason=f"Channel unlocked by {user}: {reason}")
                            restored_count += 1
                        except Exception:
                            pass

            return True, "Channel unlocked.", restored_count
        finally:
            self._unlocking_channels.discard(target.id)

    @app_commands.command(name="lock", description="Lock a text or voice channel chat to prevent regular members from chatting.")
    @app_commands.describe(
        channel="The text or voice channel to lock (leave empty for current channel)",
        reason="Reason for locking the channel"
    )
    @app_commands.default_permissions(manage_channels=True)
    async def lock(
        self,
        interaction: discord.Interaction,
        channel: Optional[Union[discord.TextChannel, discord.VoiceChannel, discord.StageChannel, discord.Thread]] = None,
        reason: str = "Channel locked by staff."
    ):
        if not await self.require_mod_permission(interaction, "manage_channels", "Manage Channels"):
            return
        target = channel or interaction.channel
        if not isinstance(target, (discord.TextChannel, discord.VoiceChannel, discord.StageChannel, discord.Thread)):
            await reply_box(interaction, "Only text, voice, or stage channels (and threads) can be locked.", title="INVALID TARGET", status="error", ephemeral=True)
            return

        bot_member = interaction.guild.me or interaction.guild.get_member(self.bot.user.id)
        if bot_member and not target.permissions_for(bot_member).manage_channels:
            await reply_box(interaction, "Friday lacks the **Manage Channels** permission in that channel.", title="PERMISSION FAULT", status="error", ephemeral=True)
            return

        channel_type_name = "Voice Chat" if isinstance(target, discord.VoiceChannel) else ("Stage Chat" if isinstance(target, discord.StageChannel) else ("Thread" if isinstance(target, discord.Thread) else "Channel"))

        if isinstance(target, discord.Thread):
            if target.locked:
                await reply_box(interaction, f"This thread ({target.mention}) is already locked.", title="ALREADY LOCKED", status="info", ephemeral=True)
                return
        else:
            default_role = interaction.guild.default_role
            current_ow = target.overwrites_for(default_role)
            if current_ow.send_messages is False and str(target.id) in db.data.get("locked_channels", {}):
                await reply_box(interaction, f"This {channel_type_name.lower()} ({target.mention}) is already locked.", title="ALREADY LOCKED", status="info", ephemeral=True)
                return

        is_same_channel = (target.id == interaction.channel_id)
        await interaction.response.defer(ephemeral=not is_same_channel)

        success, err_msg, affected = await self.execute_channel_lock(target, interaction.user, reason=reason)
        if not success:
            await reply_box(interaction, err_msg, title="LOCK FAILED", status="error", ephemeral=True)
            return

        lock_embed = make_box_embed(
            title=f"{channel_type_name.upper()} LOCKED",
            description=f"🔒 This {channel_type_name.lower()} has been locked by {interaction.user.mention}.\n\n**Reason:** {reason}\n*Regular members cannot send messages until unlocked by staff.*",
            status="error"
        )
        if is_same_channel:
            await interaction.followup.send(embed=lock_embed)
        else:
            await target.send(embed=lock_embed)
            await reply_box(interaction, f"Successfully locked {target.mention}.", title=f"{channel_type_name.upper()} LOCKED", status="error", ephemeral=True)

    @app_commands.command(name="unlock", description="Unlock a previously locked text or voice channel chat.")
    @app_commands.describe(
        channel="The text or voice channel to unlock (leave empty for current channel)",
        reason="Reason for unlocking the channel"
    )
    @app_commands.default_permissions(manage_channels=True)
    async def unlock(
        self,
        interaction: discord.Interaction,
        channel: Optional[Union[discord.TextChannel, discord.VoiceChannel, discord.StageChannel, discord.Thread]] = None,
        reason: str = "Channel unlocked by staff."
    ):
        if not await self.require_mod_permission(interaction, "manage_channels", "Manage Channels"):
            return
        target = channel or interaction.channel
        if not isinstance(target, (discord.TextChannel, discord.VoiceChannel, discord.StageChannel, discord.Thread)):
            await reply_box(interaction, "Only text, voice, or stage channels (and threads) can be unlocked.", title="INVALID TARGET", status="error", ephemeral=True)
            return

        bot_member = interaction.guild.me or interaction.guild.get_member(self.bot.user.id)
        if bot_member and not target.permissions_for(bot_member).manage_channels:
            await reply_box(interaction, "Friday lacks the **Manage Channels** permission in that channel.", title="PERMISSION FAULT", status="error", ephemeral=True)
            return

        channel_type_name = "Voice Chat" if isinstance(target, discord.VoiceChannel) else ("Stage Chat" if isinstance(target, discord.StageChannel) else ("Thread" if isinstance(target, discord.Thread) else "Channel"))

        if isinstance(target, discord.Thread):
            if not target.locked:
                await reply_box(interaction, f"This thread ({target.mention}) is already unlocked.", title="ALREADY UNLOCKED", status="info", ephemeral=True)
                return
        else:
            default_role = interaction.guild.default_role
            current_ow = target.overwrites_for(default_role)
            if current_ow.send_messages is not False and str(target.id) not in db.data.get("locked_channels", {}):
                await reply_box(interaction, f"This {channel_type_name.lower()} ({target.mention}) is already unlocked.", title="ALREADY UNLOCKED", status="info", ephemeral=True)
                return

        is_same_channel = (target.id == interaction.channel_id)
        await interaction.response.defer(ephemeral=not is_same_channel)

        success, err_msg, restored = await self.execute_channel_unlock(target, interaction.user, reason=reason)
        if not success:
            await reply_box(interaction, err_msg, title="UNLOCK FAILED", status="error", ephemeral=True)
            return

        unlock_embed = make_box_embed(
            title=f"{channel_type_name.upper()} UNLOCKED",
            description=f"🔓 This {channel_type_name.lower()} has been unlocked by {interaction.user.mention}.\n\n**Reason:** {reason}\n*Members may now send messages and participate in chat.*",
            status="success"
        )
        if is_same_channel:
            await interaction.followup.send(embed=unlock_embed)
        else:
            await target.send(embed=unlock_embed)
            await reply_box(interaction, f"Successfully unlocked {target.mention}.", title=f"{channel_type_name.upper()} UNLOCKED", status="success", ephemeral=True)

    @app_commands.command(name="slowmode", description="Set or disable the slowmode chat cooldown for a text or voice channel.")
    @app_commands.describe(
        seconds="Cooldown in seconds (0 to disable slowmode, max 21600 / 6h)",
        channel="The channel to modify (leave empty for current channel)"
    )
    @app_commands.default_permissions(manage_channels=True)
    async def slowmode(
        self,
        interaction: discord.Interaction,
        seconds: app_commands.Range[int, 0, 21600],
        channel: Optional[Union[discord.TextChannel, discord.VoiceChannel, discord.StageChannel, discord.Thread]] = None
    ):
        if not await self.require_mod_permission(interaction, "manage_channels", "Manage Channels"):
            return
        target = channel or interaction.channel
        if not isinstance(target, (discord.TextChannel, discord.VoiceChannel, discord.StageChannel, discord.Thread)):
            await reply_box(interaction, "Only text, voice, or stage channels (and threads) support slowmode.", title="INVALID TARGET", status="error", ephemeral=True)
            return

        try:
            await target.edit(slowmode_delay=seconds, reason=f"Slowmode adjusted by {interaction.user}")
            if seconds == 0:
                await reply_box(interaction, f"Slowmode cooldown has been disabled for {target.mention}.", title="SLOWMODE DISABLED", status="success")
            else:
                await reply_box(interaction, f"Slowmode cooldown for {target.mention} has been set to **{seconds} seconds**.", title="SLOWMODE UPDATED", status="info")
        except discord.Forbidden:
            await reply_box(interaction, "Friday lacks permission to edit channel settings.", title="PERMISSION FAULT", status="error", ephemeral=True)

    @app_commands.command(name="kick", description="Kick a member from the server.")
    @app_commands.describe(
        member="The member to kick",
        reason="Reason for kicking the member"
    )
    @app_commands.default_permissions(kick_members=True)
    async def kick(
        self,
        interaction: discord.Interaction,
        member: discord.Member,
        reason: str = "No reason provided."
    ):
        if not await self.require_mod_permission(interaction, "kick_members", "Kick Members"):
            return
        if member.id == interaction.user.id:
            await reply_box(interaction, "You cannot kick yourself.", title="INVALID TARGET", status="warning", ephemeral=True)
            return

        if member.id == interaction.guild.owner_id:
            await reply_box(interaction, "You cannot kick the server owner.", title="INVALID TARGET", status="error", ephemeral=True)
            return

        if member.top_role >= interaction.user.top_role and interaction.user.id != interaction.guild.owner_id:
            await reply_box(interaction, f"You cannot kick {member.mention} because their highest role is equal to or higher than yours.", title="HIERARCHY ERROR", status="error", ephemeral=True)
            return

        bot_member = interaction.guild.me or interaction.guild.get_member(self.bot.user.id)
        if bot_member and not bot_member.guild_permissions.kick_members:
            await reply_box(interaction, "Friday lacks the **Kick Members** permission in this server.", title="PERMISSION FAULT", status="danger", ephemeral=True)
            return
        if bot_member and member.top_role >= bot_member.top_role:
            await reply_box(interaction, f"Friday cannot kick {member.mention} because their highest role is higher than Friday's top role.", title="HIERARCHY ERROR", status="error", ephemeral=True)
            return

        await interaction.response.defer(ephemeral=False)
        try:
            try:
                dm_embed = make_box_embed(
                    title="YOU WERE KICKED",
                    description=f"You have been kicked from **{interaction.guild.name}**.\n\n**Reason:** {reason}",
                    status="error"
                )
                await member.send(embed=dm_embed)
            except Exception:
                pass

            await member.kick(reason=f"[Staff: {interaction.user.name} ({interaction.user.id})] {reason}")
            case_id = await self._log_case(interaction.guild.id, "KICK", member, interaction.user, reason)
            case_line = f"\n**Case ID:** `#{case_id}`" if case_id else ""
            await reply_box(interaction, f"👢 **{member}** has been kicked from the server.\n**Reason:** {reason}{case_line}", title="MEMBER KICKED", status="error")
        except discord.Forbidden:
            await reply_box(interaction, "Friday lacks permission to kick this member.", title="PERMISSION FAULT", status="error", ephemeral=True)

    warn_group = app_commands.Group(
        name="warn",
        description="Member warning and infraction management",
        default_permissions=discord.Permissions(moderate_members=True)
    )

    @warn_group.command(name="issue", description="Issue a formal warning to a server member (via DM, Chat, or Both).")
    @app_commands.describe(
        member="The server member to warn",
        reason="Reason for issuing the warning",
        delivery="Where to send the warning notice: Both, DM Only, or Channel Chat Only"
    )
    @app_commands.choices(delivery=[
        app_commands.Choice(name="Both (DM + Channel Chat)", value="both"),
        app_commands.Choice(name="DM Only (Private Warning)", value="dm"),
        app_commands.Choice(name="Channel Chat Only (Public)", value="chat"),
    ])
    @app_commands.default_permissions(moderate_members=True)
    async def warn(
        self,
        interaction: discord.Interaction,
        member: discord.Member,
        reason: str = "Rule violation.",
        delivery: str = "both"
    ):
        if not await self.require_mod_permission(interaction, "moderate_members", "Moderate Members"):
            return
        gid = str(interaction.guild.id)
        uid = str(member.id)

        if member.bot:
            await reply_box(interaction, "Bot accounts cannot be warned.", title="INVALID TARGET", status="warning", ephemeral=True)
            return

        if member.id == interaction.user.id:
            await reply_box(interaction, "You cannot issue a warning to yourself.", title="INVALID TARGET", status="warning", ephemeral=True)
            return

        if interaction.user.top_role <= member.top_role and interaction.user != interaction.guild.owner:
            err_tpl = db.custom_responses.get(gid, {}).get("hierarchy_err", "You cannot moderate someone with a higher or equal role hierarchy.")
            await reply_box(interaction, err_tpl.replace("{member}", member.mention), title="HIERARCHY CONFLICT", status="danger", ephemeral=True)
            return

        if member.guild_permissions.administrator or member == interaction.guild.owner:
            await reply_box(interaction, "Cannot issue warnings to a server Administrator or Server Owner.", title="IMMUNITY RESTRICTION", status="warning", ephemeral=True)
            return

        if member.top_role >= interaction.guild.me.top_role and member != interaction.guild.owner:
            await reply_box(interaction, "Friday's role hierarchy is not high enough to moderate this user.", title="PERMISSION FAULT", status="danger", ephemeral=True)
            return

        await interaction.response.defer(ephemeral=(delivery == "dm"))

        if not hasattr(db, "warnings") or not isinstance(db.warnings, dict):
            db.warnings = {}
        if gid not in db.warnings:
            db.warnings[gid] = {}
        if uid not in db.warnings[gid]:
            db.warnings[gid][uid] = []

        # Monotonic warning ID so deleting earlier warnings never creates duplicate IDs
        warn_id = max((w.get("warn_id", 0) for w in db.warnings[gid][uid]), default=0) + 1
        now_ts = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        warn_entry = {
            "warn_id": warn_id,
            "moderator_id": interaction.user.id,
            "moderator_name": interaction.user.display_name,
            "reason": reason,
            "delivery": delivery,
            "timestamp": now_ts
        }
        db.warnings[gid][uid].append(warn_entry)
        total_warns = len(db.warnings[gid][uid])
        case_id = await self._log_case(interaction.guild.id, "WARN", member, interaction.user, reason)
        if case_id:
            warn_entry["case_id"] = case_id
        db.save_data()
        case_line = f"\n• **Case ID:** `#{case_id}`" if case_id else ""

        # Send DM BEFORE escalating (at 7 warns a kick removes the mutual guild, which would block DMs!)
        dm_delivered = False
        if delivery in ("both", "dm"):
            dm_esc_hint = ""
            if total_warns == 3:
                dm_esc_hint = "\n• **Action:** ⚡ Automatic **10m timeout** may be applied."
            elif total_warns == 5:
                dm_esc_hint = "\n• **Action:** ⚡ Automatic **1h timeout** may be applied."
            elif total_warns >= 7:
                dm_esc_hint = "\n• **Action:** ⚡ Automatic **kick** may be applied."
            dm_embed = make_box_embed(
                title="▲ OFFICIAL WARNING",
                description=(
                    f"You have received a formal warning in **{interaction.guild.name}**.\n\n"
                    f"• **Reason:** {reason}{case_line}\n"
                    f"• **Moderator:** {interaction.user.display_name}\n"
                    f"• **Warning Count:** `{total_warns}`{dm_esc_hint}\n\n"
                    f"Please respect the server rules to avoid timeouts or permanent removal."
                ),
                status="warning"
            )
            try:
                await member.send(embed=dm_embed)
                dm_delivered = True
            except (discord.Forbidden, discord.HTTPException):
                dm_delivered = False

        esc_note = await self._maybe_escalate_warn(interaction.guild, member, total_warns, interaction.user)
        esc_line = f"\n• **Escalation:** ⚡ {esc_note}" if esc_note else ""

        if delivery == "dm":
            status_text = "Delivered to member's DM ✓" if dm_delivered else "DM delivery failed (User's DMs are closed/blocked) ✕"
            desc = (
                f"• **Target:** {member.mention}\n"
                f"• **Reason:** {reason}{case_line}{esc_line}\n"
                f"• **Mode:** `DM Only`\n"
                f"• **Status:** {status_text}\n"
                f"• **Total Warnings:** `{total_warns}`"
            )
            await reply_box(interaction, desc, title="WARNING ISSUED", status="warning", ephemeral=True)
        else:
            dm_note = ""
            if delivery == "both":
                dm_note = f"\n• **DM Delivery:** {'Delivered to DM ✓' if dm_delivered else 'DM Closed / Blocked ✕'}"
            desc = (
                f"• **Target:** {member.mention}\n"
                f"• **Reason:** {reason}{case_line}{esc_line}\n"
                f"• **Moderator:** {interaction.user.mention}\n"
                f"• **Total Warnings:** `{total_warns}`"
                f"{dm_note}"
            )
            await reply_box(interaction, desc, title="WARNING ISSUED", status="warning", ephemeral=False)

        log_id = db.server_logs.get(gid, {}).get("audit-warns") or db.server_logs.get(gid, {}).get("audit-abuse")
        if log_id:
            try:
                log_channel = self.bot.get_channel(int(log_id))
                if log_channel:
                    audit_embed = make_box_embed(
                        title="AUDIT: MEMBER WARNED",
                        description=(
                            f"• Target: {member.mention} (`{member.id}`)\n"
                            f"• Staff: {interaction.user.mention}\n"
                            f"• Reason: {reason}{case_line}{esc_line}\n"
                            f"• Mode: `{delivery.upper()}`\n"
                            f"• Total Warnings: `{total_warns}`"
                        ),
                        status="warning"
                    )
                    await log_channel.send(embed=audit_embed)
            except Exception:
                pass

    @warn_group.command(name="list", description="View all recorded warnings for a member.")
    @app_commands.describe(member="The member whose warnings you want to review")
    @app_commands.default_permissions(moderate_members=True)
    async def warnings(self, interaction: discord.Interaction, member: discord.Member):
        if not await self.require_mod_permission(interaction, "moderate_members", "Moderate Members"):
            return
        gid = str(interaction.guild.id)
        uid = str(member.id)
        warn_list = db.warnings.get(gid, {}).get(uid, [])

        if not warn_list:
            await reply_box(interaction, f"**{member.display_name}** has a clean record with **0** active warnings.", title="NO WARNINGS", status="success", ephemeral=True)
            return

        desc_lines = [f"**Total Active Warnings:** `{len(warn_list)}` for {member.mention}\n"]
        for w in warn_list[-10:]:
            desc_lines.append(
                f"• **[#{w.get('warn_id')}]** {w.get('reason')}\n"
                f"  └ *By:* `{w.get('moderator_name', 'Staff')}` • *Date:* `{w.get('timestamp', 'Unknown')}`"
            )

        if len(warn_list) > 10:
            desc_lines.append(f"\n*(Showing 10 most recent warnings out of {len(warn_list)})*")

        await reply_box(interaction, "\n".join(desc_lines), title="MEMBER WARNING HISTORY", status="warning", ephemeral=True)

    @warn_group.command(name="clear", description="Clear all warnings or a specific warning for a member.")
    @app_commands.describe(
        member="The member whose warnings should be cleared",
        warn_id="Optional: Specific Warning ID to remove (Leave empty to clear all)"
    )
    @app_commands.default_permissions(moderate_members=True)
    async def clearwarns(self, interaction: discord.Interaction, member: discord.Member, warn_id: int = None):
        if not await self.require_mod_permission(interaction, "moderate_members", "Moderate Members"):
            return
        gid = str(interaction.guild.id)
        uid = str(member.id)
        warn_list = db.warnings.get(gid, {}).get(uid, [])

        if not warn_list:
            await reply_box(interaction, f"**{member.display_name}** has no active warnings to clear.", title="NO WARNINGS FOUND", status="info", ephemeral=True)
            return

        if warn_id is not None:
            initial_count = len(warn_list)
            removed = [w for w in warn_list if w.get("warn_id") == warn_id]
            warn_list = [w for w in warn_list if w.get("warn_id") != warn_id]
            if len(warn_list) == initial_count:
                await reply_box(interaction, f"Warning ID `#{warn_id}` was not found for {member.mention}.", title="WARNING NOT FOUND", status="warning", ephemeral=True)
                return
            db.warnings[gid][uid] = warn_list
            db.save_data()
            for r_warn in removed:
                r_cid = r_warn.get("case_id")
                if r_cid:
                    try:
                        await case_store.mark_case_inactive_async(gid, int(r_cid))
                    except Exception:
                        pass
            await reply_box(interaction, f"Successfully removed warning `#{warn_id}` from {member.mention}. Remaining warnings: `{len(warn_list)}`.", title="WARNING REMOVED", status="success")
        else:
            count = len(warn_list)
            db.warnings[gid][uid] = []
            db.save_data()
            try:
                await case_store.mark_user_warns_inactive_async(gid, uid)
            except Exception:
                pass
            await reply_box(interaction, f"Successfully cleared all **{count}** warning(s) for {member.mention}.", title="WARNINGS CLEARED", status="success")

    # ───────────────────── Voice Move Commands ─────────────────────

    def _check_voice_perms(self, member: discord.Member, guild: discord.Guild) -> bool:
        """Verify user is Server Owner, Administrator, or possesses Manage Channels / Move Members."""
        if not member or not guild:
            return False
        if member.id == guild.owner_id:
            return True
        perms = member.guild_permissions
        return bool(perms.administrator or perms.manage_channels or perms.move_members or perms.manage_guild)

    def _resolve_members_from_input(
        self,
        guild: discord.Guild,
        text: Optional[str],
        single_member: Optional[discord.Member] = None,
        direct_mentions: Optional[List[discord.Member]] = None
    ) -> List[discord.Member]:
        """Resolves Discord members from mentions, IDs, and names without duplicates."""
        results = []
        seen_ids = set()

        if single_member:
            results.append(single_member)
            seen_ids.add(single_member.id)

        if direct_mentions:
            for m in direct_mentions:
                if isinstance(m, discord.Member) and m.id not in seen_ids:
                    results.append(m)
                    seen_ids.add(m.id)

        if not text:
            return results

        for match in re.finditer(r'<@!?(\d+)>', text):
            uid = int(match.group(1))
            if uid not in seen_ids:
                m = guild.get_member(uid)
                if m:
                    results.append(m)
                    seen_ids.add(uid)

        cleaned_text = re.sub(r'<@!?\d+>', ' ', text)
        tokens = [t.strip() for t in re.split(r'[,;\s]+', cleaned_text) if t.strip()]

        for token in tokens:
            if token.isdigit():
                uid = int(token)
                if uid not in seen_ids:
                    m = guild.get_member(uid)
                    if m:
                        results.append(m)
                        seen_ids.add(uid)
                continue

            t_lower = token.lstrip("@").lower()
            if len(t_lower) >= 2:
                for m in guild.members:
                    if m.id in seen_ids:
                        continue
                    d_name = m.display_name.lower()
                    u_name = m.name.lower()
                    if d_name == t_lower or u_name == t_lower:
                        results.append(m)
                        seen_ids.add(m.id)
                        break

        return results

    async def _resolve_voice_channel(self, guild: discord.Guild, text: str) -> Optional[discord.VoiceChannel]:
        """Resolve a voice channel from a mention, ID, or name."""
        if not text or not guild:
            return None
        text_str = str(text).strip()
        m = re.search(r'<#(\d+)>', text_str)
        if m:
            ch = guild.get_channel(int(m.group(1)))
            if isinstance(ch, discord.VoiceChannel):
                return ch
        if text_str.isdigit():
            ch = guild.get_channel(int(text_str))
            if isinstance(ch, discord.VoiceChannel):
                return ch
        clean = text_str.lstrip("#").lower()
        for ch in guild.voice_channels:
            if ch.name.lower() == clean:
                return ch
        for ch in guild.voice_channels:
            if clean in ch.name.lower():
                return ch
        return None

    @app_commands.command(name="move", description="Move specific member(s) to a voice channel.")
    @app_commands.describe(
        target_channel="The destination voice channel to move member(s) to",
        members="Mention members, enter IDs, or names separated by spaces (e.g. @Alex @Bob @Charlie)",
        member="Or pick a single member from the list"
    )
    @app_commands.default_permissions(move_members=True)
    async def move(
        self,
        interaction: discord.Interaction,
        target_channel: discord.VoiceChannel,
        members: Optional[str] = None,
        member: Optional[discord.Member] = None
    ):
        if not self._check_voice_perms(interaction.user, interaction.guild):
            embed = make_box_embed(
                title="ACCESS DENIED",
                description="Only Server Owners, Administrators, and staff with **Manage Channels** or **Move Members** permissions can shift voice members.",
                status="danger"
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        if not interaction.guild.me.guild_permissions.move_members:
            embed = make_box_embed(
                title="PERMISSION FAULT",
                description="Friday lacks the **Move Members** permission in this server to transfer members between voice channels.",
                status="danger"
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        members_to_process = self._resolve_members_from_input(interaction.guild, members, member)
        if not members_to_process:
            embed = make_box_embed(
                title="NO MEMBERS SPECIFIED",
                description="Please mention or specify at least one member to move (e.g. `/move target_channel: #Voice members: @user1 @user2`).",
                status="warning"
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        await interaction.response.defer()

        moved, not_in_vc, already_there, failed = [], [], [], []
        for m in members_to_process:
            if not m.voice or not m.voice.channel:
                not_in_vc.append(m)
            elif m.voice.channel.id == target_channel.id:
                already_there.append(m)
            else:
                try:
                    await m.move_to(target_channel, reason=f"Moved by {interaction.user.name} ({interaction.user.id})")
                    moved.append(m)
                except Exception as e:
                    failed.append((m, str(e)))

        lines = []
        if moved:
            lines.append(f"✓ **Transferred ({len(moved)}):** " + ", ".join(m.mention for m in moved) + f" ➔ {target_channel.mention}")
        if already_there:
            lines.append(f"• **Already in {target_channel.mention} ({len(already_there)}):** " + ", ".join(m.mention for m in already_there))
        if not_in_vc:
            lines.append(f"▲ **Not in any voice channel ({len(not_in_vc)}):** " + ", ".join(m.mention for m in not_in_vc))
        if failed:
            lines.append(f"✕ **Failed to move ({len(failed)}):** " + ", ".join(f"{m.mention} ({err})" for m, err in failed))

        status = "success" if moved else ("warning" if already_there or not_in_vc else "danger")
        embed = make_box_embed(title="VOICE MEMBERS SHIFT", description="\n\n".join(lines) or "No members were moved.", status=status)
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="moveall", description="Move all members from one voice channel to another.")
    @app_commands.describe(
        target_channel="The destination voice channel to move all members to",
        source_channel="The source voice channel (defaults to your current voice channel)"
    )
    @app_commands.default_permissions(move_members=True)
    async def moveall(
        self,
        interaction: discord.Interaction,
        target_channel: discord.VoiceChannel,
        source_channel: Optional[discord.VoiceChannel] = None
    ):
        if not self._check_voice_perms(interaction.user, interaction.guild):
            embed = make_box_embed(
                title="ACCESS DENIED",
                description="Only Server Owners, Administrators, and staff with **Manage Channels** or **Move Members** permissions can shift voice members.",
                status="danger"
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        if not interaction.guild.me.guild_permissions.move_members:
            embed = make_box_embed(
                title="PERMISSION FAULT",
                description="Friday lacks the **Move Members** permission in this server to transfer members between voice channels.",
                status="danger"
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        if source_channel is None:
            if interaction.user.voice and interaction.user.voice.channel:
                source_channel = interaction.user.voice.channel
            else:
                embed = make_box_embed(
                    title="SOURCE CHANNEL REQUIRED",
                    description="You are not currently in any voice channel! Please join a voice channel or specify the `source_channel` parameter.",
                    status="warning"
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return

        if source_channel.id == target_channel.id:
            embed = make_box_embed(
                title="IDENTICAL CHANNELS",
                description=f"Source and destination voice channels are identical ({target_channel.mention})!",
                status="warning"
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        members_to_move = list(source_channel.members)
        if not members_to_move:
            embed = make_box_embed(
                title="CHANNEL EMPTY",
                description=f"There are no members currently connected to {source_channel.mention}!",
                status="warning"
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        await interaction.response.defer()

        moved, failed = [], []
        for m in members_to_move:
            try:
                await m.move_to(target_channel, reason=f"Mass voice shift commanded by {interaction.user.name} ({interaction.user.id})")
                moved.append(m)
            except Exception as e:
                failed.append((m, str(e)))

        desc = f"Successfully shifted **{len(moved)}** member(s) from {source_channel.mention} to {target_channel.mention}!"
        if moved:
            desc += f"\n\n**Transferred Members ({len(moved)}):**\n> " + ", ".join(m.mention for m in moved)
        if failed:
            desc += f"\n\n✕ **Failed ({len(failed)}):** " + ", ".join(f"{m.mention} ({err})" for m, err in failed)

        embed = make_box_embed(title="MASS VOICE MIGRATION", description=desc, status="success" if moved else "danger")
        await interaction.followup.send(embed=embed)

    @commands.command(name="move")
    async def prefix_move(self, ctx: commands.Context, *args):
        if not self._check_voice_perms(ctx.author, ctx.guild):
            embed = make_box_embed(
                title="ACCESS DENIED",
                description="Only Server Owners, Administrators, and staff with **Manage Channels** or **Move Members** permissions can shift voice members.",
                status="danger"
            )
            await ctx.reply(embed=embed, mention_author=False)
            return

        if not ctx.guild.me.guild_permissions.move_members:
            embed = make_box_embed(
                title="PERMISSION FAULT",
                description="Friday lacks the **Move Members** permission in this server to transfer members between voice channels.",
                status="danger"
            )
            await ctx.reply(embed=embed, mention_author=False)
            return

        if not args:
            embed = make_box_embed(
                title="COMMAND USAGE: MOVE",
                description=(
                    "**Move specific members:**\n"
                    f"`{ctx.prefix}move <#destination> @member1 @member2...`\n\n"
                    "**Move all members:**\n"
                    f"`{ctx.prefix}move all <#destination> [#source]`\n\n"
                    "*(Or use the slash commands `/move` and `/moveall`)*"
                ),
                status="info"
            )
            await ctx.reply(embed=embed, mention_author=False)
            return

        if args[0].lower() == "all":
            remaining = args[1:]
            if not remaining:
                embed = make_box_embed(title="USAGE ERROR", description=f"Usage: `{ctx.prefix}move all <#destination_channel> [#source_channel]`", status="warning")
                await ctx.reply(embed=embed, mention_author=False)
                return

            target_ch = await self._resolve_voice_channel(ctx.guild, remaining[0])
            if not target_ch:
                embed = make_box_embed(title="INVALID CHANNEL", description=f"Could not find destination voice channel `{remaining[0]}`.", status="warning")
                await ctx.reply(embed=embed, mention_author=False)
                return

            source_ch = None
            if len(remaining) > 1:
                source_ch = await self._resolve_voice_channel(ctx.guild, remaining[1])
            elif ctx.author.voice and ctx.author.voice.channel:
                source_ch = ctx.author.voice.channel

            if not source_ch:
                embed = make_box_embed(title="SOURCE CHANNEL REQUIRED", description="You are not in a voice channel! Please join one or specify: `!move all <#dest> <#source>`", status="warning")
                await ctx.reply(embed=embed, mention_author=False)
                return

            await self._run_mass_move(ctx, target_ch, source_ch)
            return

        target_ch = await self._resolve_voice_channel(ctx.guild, args[0])
        if not target_ch:
            embed = make_box_embed(title="INVALID CHANNEL", description=f"First argument must be the destination voice channel. Could not find `{args[0]}`.", status="warning")
            await ctx.reply(embed=embed, mention_author=False)
            return

        raw_members_text = " ".join(args[1:])
        members_list = self._resolve_members_from_input(ctx.guild, raw_members_text, direct_mentions=ctx.message.mentions)
        if not members_list:
            embed = make_box_embed(title="NO MEMBERS SPECIFIED", description=f"Please specify members to move! E.g. `{ctx.prefix}move #{target_ch.name} @user1 @user2`", status="warning")
            await ctx.reply(embed=embed, mention_author=False)
            return

        await self._run_members_move(ctx, target_ch, members_list)

    @commands.command(name="moveall")
    async def prefix_moveall(self, ctx: commands.Context, target: str = None, source: str = None):
        if not self._check_voice_perms(ctx.author, ctx.guild):
            embed = make_box_embed(
                title="ACCESS DENIED",
                description="Only Server Owners, Administrators, and staff with **Manage Channels** or **Move Members** permissions can shift voice members.",
                status="danger"
            )
            await ctx.reply(embed=embed, mention_author=False)
            return

        if not ctx.guild.me.guild_permissions.move_members:
            embed = make_box_embed(
                title="PERMISSION FAULT",
                description="Friday lacks the **Move Members** permission in this server to transfer members between voice channels.",
                status="danger"
            )
            await ctx.reply(embed=embed, mention_author=False)
            return

        if not target:
            embed = make_box_embed(title="USAGE ERROR", description=f"Usage: `{ctx.prefix}moveall <#destination_channel> [#source_channel]`", status="info")
            await ctx.reply(embed=embed, mention_author=False)
            return

        target_ch = await self._resolve_voice_channel(ctx.guild, target)
        if not target_ch:
            embed = make_box_embed(title="INVALID CHANNEL", description=f"Could not find voice channel `{target}`.", status="warning")
            await ctx.reply(embed=embed, mention_author=False)
            return

        source_ch = None
        if source:
            source_ch = await self._resolve_voice_channel(ctx.guild, source)
        elif ctx.author.voice and ctx.author.voice.channel:
            source_ch = ctx.author.voice.channel

        if not source_ch:
            embed = make_box_embed(title="SOURCE CHANNEL REQUIRED", description="You are not in a voice channel! Please join one or specify: `!moveall <#dest> <#source>`", status="warning")
            await ctx.reply(embed=embed, mention_author=False)
            return

        await self._run_mass_move(ctx, target_ch, source_ch)

    async def _run_members_move(self, ctx: commands.Context, target_channel: discord.VoiceChannel, members: List[discord.Member]):
        moved, not_in_vc, already_there, failed = [], [], [], []
        for m in members:
            if not m.voice or not m.voice.channel:
                not_in_vc.append(m)
            elif m.voice.channel.id == target_channel.id:
                already_there.append(m)
            else:
                try:
                    await m.move_to(target_channel, reason=f"Moved by {ctx.author.name} ({ctx.author.id})")
                    moved.append(m)
                except Exception as e:
                    failed.append((m, str(e)))

        lines = []
        if moved:
            lines.append(f"✓ **Transferred ({len(moved)}):** " + ", ".join(m.mention for m in moved) + f" ➔ {target_channel.mention}")
        if already_there:
            lines.append(f"• **Already in {target_channel.mention} ({len(already_there)}):** " + ", ".join(m.mention for m in already_there))
        if not_in_vc:
            lines.append(f"▲ **Not in any voice channel ({len(not_in_vc)}):** " + ", ".join(m.mention for m in not_in_vc))
        if failed:
            lines.append(f"✕ **Failed to move ({len(failed)}):** " + ", ".join(f"{m.mention} ({err})" for m, err in failed))

        status = "success" if moved else ("warning" if already_there or not_in_vc else "danger")
        embed = make_box_embed(title="VOICE MEMBERS SHIFT", description="\n\n".join(lines) or "No members were moved.", status=status)
        await ctx.reply(embed=embed, mention_author=False)

    async def _run_mass_move(self, ctx: commands.Context, target_channel: discord.VoiceChannel, source_channel: discord.VoiceChannel):
        if source_channel.id == target_channel.id:
            embed = make_box_embed(
                title="IDENTICAL CHANNELS",
                description=f"Source and destination voice channels are identical ({target_channel.mention})!",
                status="warning"
            )
            await ctx.reply(embed=embed, mention_author=False)
            return

        members_to_move = list(source_channel.members)
        if not members_to_move:
            embed = make_box_embed(
                title="CHANNEL EMPTY",
                description=f"There are no members currently connected to {source_channel.mention}!",
                status="warning"
            )
            await ctx.reply(embed=embed, mention_author=False)
            return

        moved, failed = [], []
        for m in members_to_move:
            try:
                await m.move_to(target_channel, reason=f"Mass voice shift commanded by {ctx.author.name} ({ctx.author.id})")
                moved.append(m)
            except Exception as e:
                failed.append((m, str(e)))

        desc = f"Successfully shifted **{len(moved)}** member(s) from {source_channel.mention} to {target_channel.mention}!"
        if moved:
            desc += f"\n\n**Transferred Members ({len(moved)}):**\n> " + ", ".join(m.mention for m in moved)
        if failed:
            desc += f"\n\n✕ **Failed ({len(failed)}):** " + ", ".join(f"{m.mention} ({err})" for m, err in failed)

        embed = make_box_embed(title="MASS VOICE MIGRATION", description=desc, status="success" if moved else "danger")
        await ctx.reply(embed=embed, mention_author=False)

    # ─────────────────────────────────────────────────────────────
    # Role Management Slash Commands
    # ─────────────────────────────────────────────────────────────
    role_group = app_commands.Group(
        name="role",
        description="Assign, remove, and inspect roles with hierarchy security.",
        default_permissions=discord.Permissions(manage_roles=True)
    )

    @role_group.command(name="add", description="Assign a role to a server member.")
    @app_commands.describe(member="The member to receive the role", role="The role to assign")
    @app_commands.default_permissions(manage_roles=True)
    async def role_add(self, interaction: discord.Interaction, member: discord.Member, role: discord.Role):
        if not await self.require_mod_permission(interaction, "manage_roles", "Manage Roles"):
            return
        if role.is_default():
            await reply_box(interaction, "Cannot assign the default @everyone role.", title="INVALID ROLE", status="error", ephemeral=True)
            return
        if role.managed:
            await reply_box(interaction, f"The role {role.mention} is managed by an integration or bot and cannot be assigned manually.", title="INTEGRATION ROLE", status="error", ephemeral=True)
            return
        if role in member.roles:
            await reply_box(interaction, f"{member.mention} already has the {role.mention} role.", title="ALREADY ASSIGNED", status="error", ephemeral=True)
            return
        if interaction.user.id != interaction.guild.owner_id and role >= interaction.user.top_role:
            await reply_box(
                interaction,
                f"You cannot assign {role.mention} because it is higher than or equal to your highest role ({interaction.user.top_role.mention}).",
                title="HIERARCHY ERROR", status="error", ephemeral=True
            )
            return
        if interaction.user.id != interaction.guild.owner_id and member.top_role >= interaction.user.top_role and member.id != interaction.user.id:
            await reply_box(
                interaction,
                f"You cannot modify roles for {member.mention} because their highest role ({member.top_role.mention}) is equal to or higher than yours.",
                title="HIERARCHY ERROR", status="error", ephemeral=True
            )
            return
        if role >= interaction.guild.me.top_role:
            await reply_box(
                interaction,
                f"Friday cannot assign {role.mention} because it is higher than or equal to Friday's highest role ({interaction.guild.me.top_role.mention}).\n"
                "Please drag Friday's role higher in Server Settings > Roles.",
                title="BOT HIERARCHY LIMIT", status="error", ephemeral=True
            )
            return

        try:
            await member.add_roles(role, reason=f"Role added by {interaction.user} ({interaction.user.id})")
            await reply_box(interaction, f"Successfully added {role.mention} to {member.mention}.", title="ROLE ASSIGNED", status="success")
        except discord.Forbidden:
            await reply_box(interaction, f"Friday lacks permission to assign {role.mention}.", title="PERMISSION DENIED", status="error", ephemeral=True)
        except Exception as e:
            await reply_box(interaction, f"Failed to add role: {e}", title="EXECUTION ERROR", status="error", ephemeral=True)

    @role_group.command(name="remove", description="Remove a role from a server member.")
    @app_commands.describe(member="The member to remove the role from", role="The role to remove")
    @app_commands.default_permissions(manage_roles=True)
    async def role_remove(self, interaction: discord.Interaction, member: discord.Member, role: discord.Role):
        if not await self.require_mod_permission(interaction, "manage_roles", "Manage Roles"):
            return
        if role not in member.roles:
            await reply_box(interaction, f"{member.mention} does not have the {role.mention} role.", title="ROLE NOT FOUND", status="error", ephemeral=True)
            return
        if role.is_default() or role.managed:
            await reply_box(interaction, f"The role {role.mention} cannot be modified manually.", title="INVALID ROLE", status="error", ephemeral=True)
            return
        if interaction.user.id != interaction.guild.owner_id and role >= interaction.user.top_role:
            await reply_box(
                interaction,
                f"You cannot remove {role.mention} because it is higher than or equal to your highest role ({interaction.user.top_role.mention}).",
                title="HIERARCHY ERROR", status="error", ephemeral=True
            )
            return
        if interaction.user.id != interaction.guild.owner_id and member.top_role >= interaction.user.top_role and member.id != interaction.user.id:
            await reply_box(
                interaction,
                f"You cannot modify roles for {member.mention} because their highest role ({member.top_role.mention}) is equal to or higher than yours.",
                title="HIERARCHY ERROR", status="error", ephemeral=True
            )
            return
        if role >= interaction.guild.me.top_role:
            await reply_box(
                interaction,
                f"Friday cannot remove {role.mention} because it is higher than or equal to Friday's highest role ({interaction.guild.me.top_role.mention}).\n"
                "Please drag Friday's role higher in Server Settings > Roles.",
                title="BOT HIERARCHY LIMIT", status="error", ephemeral=True
            )
            return

        try:
            await member.remove_roles(role, reason=f"Role removed by {interaction.user} ({interaction.user.id})")
            await reply_box(interaction, f"Successfully removed {role.mention} from {member.mention}.", title="ROLE REMOVED", status="success")
        except discord.Forbidden:
            await reply_box(interaction, f"Friday lacks permission to remove {role.mention}.", title="PERMISSION DENIED", status="error", ephemeral=True)
        except Exception as e:
            await reply_box(interaction, f"Failed to remove role: {e}", title="EXECUTION ERROR", status="error", ephemeral=True)

    @role_group.command(name="info", description="Display detailed information about a role.")
    @app_commands.describe(role="The role to inspect")
    async def role_info(self, interaction: discord.Interaction, role: discord.Role):
        created_ts = int(role.created_at.timestamp())
        member_count = len(role.members)
        hex_color = str(role.color).upper()

        desc = (
            f"> **Name:** {role.mention} (`{role.name}`)\n"
            f"> **Role ID:** `{role.id}`\n"
            f"> **Color:** `{hex_color}`\n"
            f"> **Position:** `{role.position}` (from bottom)\n"
            f"> **Hoisted (Separated):** {'Yes' if role.hoist else 'No'}\n"
            f"> **Mentionable:** {'Yes' if role.mentionable else 'No'}\n"
            f"> **Managed (Bot/Integration):** {'Yes' if role.managed else 'No'}\n"
            f"> **Members Assigned:** `{member_count}`\n"
            f"> **Created At:** <t:{created_ts}:R> (<t:{created_ts}:F>)"
        )
        await reply_box(interaction, desc, title=f"ROLE INFO: {role.name}", status="info")

    @role_group.command(name="list", description="List all roles assigned to a member.")
    @app_commands.describe(member="The member whose roles to view")
    async def role_list(self, interaction: discord.Interaction, member: discord.Member):
        roles = [r.mention for r in reversed(member.roles) if not r.is_default()]
        count = len(roles)
        desc = f"{member.mention} has no special roles assigned." if not roles else f"**Total Roles ({count}):**\n" + ", ".join(roles)
        await reply_box(interaction, desc, title=f"ROLES: {member.display_name}", status="info")

    @role_group.command(name="emoji", description="Set, update, or remove the emoji / icon for a server role.")
    @app_commands.describe(role="The role to update", emoji="The emoji or custom emoji to assign (type 'none' to remove)")
    @app_commands.default_permissions(manage_roles=True)
    async def role_emoji(self, interaction: discord.Interaction, role: discord.Role, emoji: str):
        if not await self.require_mod_permission(interaction, "manage_roles", "Manage Roles"):
            return
        if role.is_default():
            await reply_box(interaction, "Cannot modify the default @everyone role.", title="INVALID ROLE", status="error", ephemeral=True)
            return
        if role.managed:
            await reply_box(interaction, f"The role {role.mention} is managed by an integration or bot and cannot be modified manually.", title="INTEGRATION ROLE", status="error", ephemeral=True)
            return
        if interaction.user.id != interaction.guild.owner_id and role >= interaction.user.top_role:
            await reply_box(
                interaction,
                f"You cannot modify {role.mention} because it is higher than or equal to your highest role ({interaction.user.top_role.mention}).",
                title="HIERARCHY ERROR", status="error", ephemeral=True
            )
            return
        if role >= interaction.guild.me.top_role:
            await reply_box(
                interaction,
                f"Friday cannot modify {role.mention} because it is higher than or equal to Friday's highest role ({interaction.guild.me.top_role.mention}).\n"
                "Please drag Friday's role higher in Server Settings > Roles.",
                title="BOT HIERARCHY LIMIT", status="error", ephemeral=True
            )
            return

        clean = emoji.strip()
        session = await self._get_http_session()
        icon_val, icon_disp, icon_err = await resolve_role_icon_input(interaction.guild, self.bot, session, clean)
        if icon_err:
            await reply_box(interaction, icon_err, title="EMOJI NOT FOUND", status="error", ephemeral=True)
            return

        if icon_disp == "removed":
            try:
                await role.edit(display_icon=None, reason=f"Role icon removed by {interaction.user} ({interaction.user.id})")
                await reply_box(interaction, f"Successfully removed the emoji / icon from {role.mention}.", title="ROLE EMOJI REMOVED", status="success")
                return
            except discord.Forbidden:
                await reply_box(interaction, f"Friday lacks permission to edit {role.mention}.", title="PERMISSION DENIED", status="error", ephemeral=True)
                return
            except Exception as e:
                await reply_box(interaction, f"Failed to clear role icon: {e}", title="EXECUTION ERROR", status="error", ephemeral=True)
                return

        try:
            await role.edit(display_icon=icon_val, reason=f"Role icon updated by {interaction.user} ({interaction.user.id})")
            await reply_box(interaction, f"Successfully set the emoji for {role.mention} to {icon_disp}!", title="ROLE EMOJI UPDATED", status="success")
        except discord.Forbidden:
            await reply_box(interaction, f"Friday lacks permission to update {role.mention}.", title="PERMISSION DENIED", status="error", ephemeral=True)
        except discord.HTTPException as e:
            if "ROLE_ICONS" in str(e) or "feature" in str(e).lower():
                await reply_box(
                    interaction,
                    "⚠️ This server has not unlocked the **Role Icons** perk yet (Discord requires Server Boost Level 2).\n\n"
                    "Once your server reaches Level 2 Boost, Friday will be able to display role emojis!",
                    title="SERVER BOOST REQUIRED", status="warning", ephemeral=True
                )
            else:
                await reply_box(interaction, f"Discord error while setting role emoji: {e}", title="DISCORD API ERROR", status="error", ephemeral=True)
        except Exception as e:
            await reply_box(interaction, f"Failed to set role emoji: {e}", title="EXECUTION ERROR", status="error", ephemeral=True)

    @role_group.command(name="create", description="Open an interactive panel to create and position a new server role.")
    @app_commands.describe(name="Name for the new role")
    @app_commands.default_permissions(manage_roles=True)
    async def role_create(self, interaction: discord.Interaction, name: str):
        if not await self.require_mod_permission(interaction, "manage_roles", "Manage Roles"):
            return
        clean_name = (name or "").strip()[:100]
        if not clean_name or clean_name.lower() == "@everyone":
            await reply_box(interaction, "Please provide a valid role name (not empty or `@everyone`).", title="INVALID ROLE NAME", status="warning", ephemeral=True)
            return
        bot_member = interaction.guild.me or interaction.guild.get_member(self.bot.user.id)
        if not bot_member or not bot_member.guild_permissions.manage_roles:
            await reply_box(interaction, "Friday lacks the **Manage Roles** permission in this server.", title="PERMISSION FAULT", status="danger", ephemeral=True)
            return
        ceiling = _compute_role_create_ceiling(interaction.guild, interaction.user, bot_member)
        if ceiling < 1:
            await reply_box(
                interaction,
                "There is no valid role position available strictly below your highest role (or Friday's highest role).\nPlease drag Friday's role higher in **Server Settings → Roles**.",
                title="HIERARCHY LIMIT",
                status="warning",
                ephemeral=True,
            )
            return
        view = RoleCreateView(self, interaction.guild, interaction.user, clean_name, ceiling)
        pf = await view.build_palette_file()
        send_kwargs = {"embed": view.build_embed(has_palette=pf is not None), "view": view}
        if pf is not None:
            send_kwargs["file"] = pf
        await interaction.response.send_message(**send_kwargs)
        try:
            view.message = await interaction.original_response()
        except Exception:
            pass

    @role_group.command(name="delete", description="Delete a server role with a confirmation panel.")
    @app_commands.describe(role="The role to delete")
    @app_commands.default_permissions(manage_roles=True)
    async def role_delete(self, interaction: discord.Interaction, role: discord.Role):
        if not await self.require_mod_permission(interaction, "manage_roles", "Manage Roles"):
            return
        guild = interaction.guild
        if role.is_default():
            await reply_box(interaction, "You cannot delete the `@everyone` role.", title="PROTECTED ROLE", status="warning", ephemeral=True)
            return
        if role.managed:
            await reply_box(interaction, f"{role.mention} is managed by an integration/bot/booster and cannot be deleted manually.", title="MANAGED ROLE", status="warning", ephemeral=True)
            return
        q_role_id = str(db.data.get("quarantine_role_ids", {}).get(str(guild.id), ""))
        if q_role_id and str(role.id) == q_role_id and interaction.user.id != guild.owner_id and interaction.user.id != 1437092585796665477:
            await reply_box(interaction, "Only the **Server Owner** can delete Friday's **Quarantined** security role.", title="SECURITY PROTECTED", status="danger", ephemeral=True)
            return
        bot_member = guild.me or guild.get_member(self.bot.user.id)
        if not bot_member or not bot_member.guild_permissions.manage_roles:
            await reply_box(interaction, "Friday lacks the **Manage Roles** permission in this server.", title="PERMISSION FAULT", status="danger", ephemeral=True)
            return
        if role.position >= bot_member.top_role.position:
            await reply_box(interaction, f"Friday cannot delete {role.mention} because it is at or above Friday's highest role.", title="HIERARCHY LIMIT", status="warning", ephemeral=True)
            return
        if interaction.user.id != guild.owner_id and interaction.user.id != 1437092585796665477 and role.position >= interaction.user.top_role.position:
            await reply_box(interaction, f"You cannot delete {role.mention} because it is at or above your highest role.", title="HIERARCHY VIOLATION", status="warning", ephemeral=True)
            return
        view = RoleDeleteConfirmView(self, guild, interaction.user, role)
        await interaction.response.send_message(embed=view.build_embed(role), view=view)
        try:
            view.message = await interaction.original_response()
        except Exception:
            pass

    @commands.Cog.listener()
    async def on_guild_channel_update(self, before: discord.abc.GuildChannel, after: discord.abc.GuildChannel):
        """Reinforce channel lock if permissions are altered by category sync or external bots."""
        if not hasattr(after, "id") or not hasattr(after, "guild"):
            return
        if getattr(self, "_unlocking_channels", None) and after.id in self._unlocking_channels:
            return
        chan_id_str = str(after.id)
        locked_channels = db.data.get("locked_channels", {})
        if chan_id_str not in locked_channels:
            return
        try:
            default_role = after.guild.default_role
            ow = after.overwrites_for(default_role)
            if ow.send_messages is not False:
                ow.send_messages = False
                await after.set_permissions(default_role, overwrite=ow, reason="Friday Lock Reinforcement: Locked channel permission restored.")
        except Exception:
            pass

    async def _execute_nickname_change(self, message: discord.Message, target_user_input, new_nickname: Optional[str]):
        """Robust handler for changing/resetting member nicknames via mention or !nick command."""
        gid = str(message.guild.id)
        author = message.author
        guild = message.guild

        target_member = None
        if isinstance(target_user_input, discord.Member):
            target_member = target_user_input
        elif isinstance(target_user_input, str):
            m = re.match(r'^<@!?(\d+)>$', target_user_input.strip())
            uid = int(m.group(1)) if m else (int(target_user_input) if target_user_input.isdigit() else None)
            if uid:
                target_member = guild.get_member(uid)
                if not target_member:
                    try:
                        target_member = await guild.fetch_member(uid)
                    except Exception:
                        target_member = None

        if not target_member:
            embed = make_box_embed(title="MEMBER NOT FOUND", description="Could not find or fetch the specified member in this server.", status="danger")
            await message.reply(embed=embed, mention_author=False)
            return

        perms = author.guild_permissions
        is_staff = bool(perms.administrator or perms.manage_nicknames or author.id == guild.owner_id)
        if not is_staff:
            err_tpl = db.custom_responses.get(gid, {}).get("nick_perm_err", "Only staff with Manage Nicknames or Administrator permissions can change nicknames.")
            embed = make_box_embed(title="ACCESS DENIED", description=err_tpl, status="danger")
            await message.reply(embed=embed, mention_author=False)
            return

        if target_member.id == guild.owner_id and author.id != guild.owner_id:
            embed = make_box_embed(title="HIERARCHY RESTRICTION", description="You cannot change the nickname of the Server Owner.", status="danger")
            await message.reply(embed=embed, mention_author=False)
            return

        if target_member.top_role >= author.top_role and author.id != guild.owner_id:
            embed = make_box_embed(
                title="HIERARCHY RESTRICTION",
                description=f"You cannot modify {target_member.mention}'s nickname because their role is higher than or equal to yours.",
                status="danger"
            )
            await message.reply(embed=embed, mention_author=False)
            return

        me = guild.me
        if not me.guild_permissions.manage_nicknames:
            embed = make_box_embed(title="PERMISSION FAULT", description="Friday lacks the **Manage Nicknames** permission in this server.", status="danger")
            await message.reply(embed=embed, mention_author=False)
            return

        if target_member.top_role >= me.top_role or target_member.id == guild.owner_id:
            err_tpl = db.custom_responses.get(gid, {}).get("nick_bot_err", "Friday does not have sufficient role hierarchy to modify this user's nickname. Please drag Friday's role higher than the member's role.")
            embed = make_box_embed(title="PERMISSION FAULT", description=err_tpl, status="danger")
            await message.reply(embed=embed, mention_author=False)
            return

        if new_nickname:
            new_nickname = new_nickname.strip()
            if len(new_nickname) > 32:
                embed = make_box_embed(title="INVALID NICKNAME", description="Discord nicknames must be 32 characters or fewer.", status="danger")
                await message.reply(embed=embed, mention_author=False)
                return
            if not new_nickname:
                new_nickname = None

        try:
            await target_member.edit(nick=new_nickname, reason=f"Nickname update commanded by {author.name} ({author.id})")
            if new_nickname:
                resp_tpl = db.custom_responses.get(gid, {}).get("nick_success", "Nickname of {member} changed to **{nick}**.")
                desc = resp_tpl.replace("{member}", target_member.mention).replace("{nick}", new_nickname)
                embed = make_box_embed(title="NICKNAME UPDATED", description=desc, status="success")
                await message.reply(embed=embed, mention_author=False)
            else:
                resp_tpl = db.custom_responses.get(gid, {}).get("nick_reset", "Nickname of {member} has been successfully reset.")
                desc = resp_tpl.replace("{member}", target_member.mention)
                embed = make_box_embed(title="NICKNAME RESET", description=desc, status="success")
                await message.reply(embed=embed, mention_author=False)
        except discord.Forbidden:
            err_tpl = db.custom_responses.get(gid, {}).get("nick_bot_err", "Friday does not have permission or role hierarchy to modify this user's nickname.")
            embed = make_box_embed(title="PERMISSION FAULT", description=err_tpl, status="danger")
            await message.reply(embed=embed, mention_author=False)
        except Exception as e:
            embed = make_box_embed(title="EXECUTION ERROR", description=f"Error changing nickname: {e}", status="danger")
            await message.reply(embed=embed, mention_author=False)

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        """Unified message processor handling:
        1. Nickname Changes via Bot Mention: @Friday @User [New Nickname] or @Friday nick @User [New Nickname]
        2. Prefix Commands:
           - Staff Moderation: purge, lock, unlock, ban, tm, untm, untimeout, nick, role
           (Member commands like rank, lb, stats, invites, vc live in cogs/prefix_router.py)
        """
        if not message.guild or message.author.bot:
            return

        gid = str(message.guild.id)
        raw_content = message.content.strip()

        # ─── Trigger 1: Nickname Change via Bot Mention ───
        bot_id = self.bot.user.id if self.bot.user else 0
        if bot_id and (raw_content.startswith(f"<@{bot_id}>") or raw_content.startswith(f"<@!{bot_id}>")):
            parts = raw_content.split()
            if len(parts) >= 2:
                if parts[1].lower() in ("nick", "setnick", "nickname", "resetnick") and len(parts) >= 3:
                    new_nick = " ".join(parts[3:]).strip() if len(parts) > 3 and parts[1].lower() != "resetnick" else None
                    await self._execute_nickname_change(message, parts[2], new_nick)
                    return
                elif re.match(r'^<@!?\d+>$', parts[1]):
                    target_match = re.match(r'^<@!?(\d+)>$', parts[1])
                    if target_match and int(target_match.group(1)) != bot_id:
                        remainder = " ".join(parts[2:]).strip() if len(parts) > 2 else None
                        if remainder and ("?" in remainder):
                            return
                        await self._execute_nickname_change(message, parts[1], remainder)
                        return

        # ─── Trigger 2: Prefix Engine ───
        prefix = db.custom_prefixes.get(gid, "!")
        if not raw_content.startswith(prefix):
            return

        cmd_raw = raw_content[len(prefix):].strip()
        if not cmd_raw:
            return

        parts = cmd_raw.split()
        cmd_name = parts[0].lower()

        # A. Nickname Command via Prefix: !nick @user [New Nickname]
        if cmd_name in ("nick", "setnick", "nickname", "resetnick"):
            if len(parts) < 2:
                embed = make_box_embed(title="USAGE", description=f"Usage: `{prefix}nick @user <new nickname>` or `{prefix}nick @user` (to reset)", status="warning")
                await message.reply(embed=embed, mention_author=False)
                return
            new_nick = " ".join(parts[2:]).strip() if len(parts) > 2 and cmd_name != "resetnick" else None
            await self._execute_nickname_change(message, parts[1], new_nick)
            return

        # B. Member commands & charts (rank, lb, stats, invites, vc) are handled by cogs/prefix_router.py

        # C. Strict set of essential staff prefix commands
        allowed_prefix_cmds = {"purge", "lock", "unlock", "ban", "tm", "untm", "untimeout", "role"}
        if cmd_name not in allowed_prefix_cmds:
            return

        author = message.author
        guild = message.guild
        channel = message.channel

        is_owner = (author.id == guild.owner_id)
        is_bot_owner = False
        try:
            is_bot_owner = await self.bot.is_owner(author)
        except Exception:
            pass

        perms = getattr(author, "guild_permissions", None)
        is_admin = bool(perms and perms.administrator)

        wl = db.prefix_whitelist.get(gid, {})
        wl_users = [int(u) for u in wl.get("members", []) if str(u).isdigit()]
        wl_roles = [int(r) for r in wl.get("roles", []) if str(r).isdigit()]
        author_roles = getattr(author, "roles", [])
        has_role = any(r.id in wl_roles for r in author_roles)
        is_user_whitelisted = author.id in wl_users

        chan_perms = channel.permissions_for(author) if hasattr(channel, "permissions_for") else perms
        has_native_perm = False

        if is_admin:
            has_native_perm = True
        elif cmd_name == "purge":
            has_native_perm = bool((chan_perms and chan_perms.manage_messages) or (perms and perms.manage_messages))
        elif cmd_name in ("lock", "unlock"):
            has_native_perm = bool((chan_perms and chan_perms.manage_channels) or (perms and perms.manage_channels))
        elif cmd_name == "ban":
            has_native_perm = bool(perms and perms.ban_members)
        elif cmd_name in ("tm", "untm", "untimeout"):
            has_native_perm = bool(perms and perms.moderate_members)
        elif cmd_name == "role":
            has_native_perm = bool(perms and perms.manage_roles)

        if not (is_owner or is_bot_owner or is_admin or is_user_whitelisted or has_role or has_native_perm):
            return

        cmd_toggles = wl.get("commands", {"purge": True, "lock": True, "unlock": True, "ban": True, "tm": True, "untm": True, "untimeout": True, "role": True})
        toggle_key = "tm" if cmd_name in ("untm", "untimeout") and cmd_name not in cmd_toggles else cmd_name
        if not cmd_toggles.get(toggle_key, True):
            return

        args = parts[1:]

        # ── 1. PURGE: !purge [count] or !purge @user [count] (defaults to 1) ──
        if cmd_name == "purge":
            if not channel.permissions_for(guild.me).manage_messages:
                m = await channel.send("❌ Friday lacks **Manage Messages** permission in this channel.")
                await m.delete(delay=4)
                return

            count = 1
            target_user = None
            if message.mentions:
                target_user = message.mentions[0]
                for a in args:
                    if a.isdigit():
                        count = int(a)
                        break
            elif args and args[0].isdigit():
                count = int(args[0])

            max_purge = 1000 if (is_owner or is_bot_owner or is_admin) else 100
            if not (is_owner or is_bot_owner or is_admin) and count > 100:
                lim_msg = await channel.send("⚠️ Non-admin staff with **Manage Messages** can purge up to **100** messages at a time.")
                await lim_msg.delete(delay=5)
                return
            count = max(1, min(count, max_purge))
            try:
                await message.delete()
            except Exception:
                pass

            if count > 50:
                target_note = f" from {target_user.mention}" if target_user else ""
                desc = f"{message.author.mention}, are you sure you want to delete **{count}** message(s){target_note} in {channel.mention}?"
                if count > 100:
                    desc += "\n*(Note: Discord skips messages older than 14 days.)*"
                view = PurgeConfirmView(message.author.id, channel, count, target_user=target_user, gid=gid, is_slash=False)
                prompt_msg = await channel.send(
                    embed=make_box_embed(title="CONFIRM PURGE", description=desc, status="warning"),
                    view=view
                )
                view.message = prompt_msg
                return

            try:
                if target_user:
                    deleted = await channel.purge(limit=count, check=lambda m: m.author.id == target_user.id)
                else:
                    deleted = await channel.purge(limit=count)
                confirm = await channel.send(f"🗑️ Purged **{len(deleted)}** message(s).")
                await confirm.delete(delay=3)
            except Exception as e:
                err_m = await channel.send(f"❌ Purge error: {e}")
                await err_m.delete(delay=5)

        # ── 2. LOCK: !lock [reason] or !lock #channel [reason] ──
        elif cmd_name == "lock":
            target_chan = channel
            reason_words = list(args)
            if message.channel_mentions:
                target_chan = message.channel_mentions[0]
                reason_words = [w for w in reason_words if not (w.startswith("<#") and w.endswith(">"))]
            elif args and args[0].isdigit():
                found_ch = guild.get_channel(int(args[0]))
                if found_ch:
                    target_chan = found_ch
                    reason_words = args[1:]

            reason = " ".join(reason_words).strip() or "Channel locked by staff."
            success, msg_text, _ = await self.execute_channel_lock(target_chan, author, reason=reason)
            if success:
                lock_embed = make_box_embed(
                    title="CHANNEL LOCKED",
                    description=f"🔒 {target_chan.mention} has been locked by {author.mention}.\n\n**Reason:** {reason}\n*Regular members cannot send messages until unlocked by staff.*",
                    status="error"
                )
                if target_chan.id == channel.id:
                    await channel.send(embed=lock_embed)
                else:
                    await target_chan.send(embed=lock_embed)
                    await channel.send(f"🔒 Successfully locked {target_chan.mention}.")
            else:
                await channel.send(f"ℹ️ {msg_text}")

        # ── 3. UNLOCK: !unlock or !unlock #channel [reason] ──
        elif cmd_name == "unlock":
            target_chan = channel
            reason_words = list(args)
            if message.channel_mentions:
                target_chan = message.channel_mentions[0]
                reason_words = [w for w in reason_words if not (w.startswith("<#") and w.endswith(">"))]
            elif args and args[0].isdigit():
                found_ch = guild.get_channel(int(args[0]))
                if found_ch:
                    target_chan = found_ch
                    reason_words = args[1:]

            reason = " ".join(reason_words).strip() or "Channel unlocked by staff."
            success, msg_text, _ = await self.execute_channel_unlock(target_chan, author, reason=reason)
            if success:
                unlock_embed = make_box_embed(
                    title="CHANNEL UNLOCKED",
                    description=f"🔓 {target_chan.mention} has been unlocked by {author.mention}.\n\n**Reason:** {reason}\n*Members may now resume chatting.*",
                    status="success"
                )
                if target_chan.id == channel.id:
                    await channel.send(embed=unlock_embed)
                else:
                    await target_chan.send(embed=unlock_embed)
                    await channel.send(f"🔓 Successfully unlocked {target_chan.mention}.")
            else:
                await channel.send(f"ℹ️ {msg_text}")

        # ── 4. BAN: !ban @user / <id> / <nickname> / reply [reason] (with 60s Yes/No confirmation) ──
        elif cmd_name == "ban":
            target_member = None
            reason_words = list(args)
            if message.mentions:
                target_member = message.mentions[0]
                mention_tokens = {f"<@{target_member.id}>", f"<@!{target_member.id}>"}
                removed_mention = False
                filtered_words = []
                for w in reason_words:
                    if not removed_mention and w in mention_tokens:
                        removed_mention = True
                        continue
                    filtered_words.append(w)
                reason_words = filtered_words
            elif args and args[0].isdigit() and len(args[0]) >= 15:
                target_member = guild.get_member(int(args[0]))
                if not target_member:
                    try:
                        target_member = await guild.fetch_member(int(args[0]))
                    except Exception:
                        pass
                reason_words = args[1:]
            elif message.reference and message.reference.resolved:
                ref_author = getattr(message.reference.resolved, "author", None)
                if isinstance(ref_author, discord.Member):
                    target_member = ref_author
            elif args:
                # Resolve by nickname / username / display name (exact match first, then unique partial)
                matched = None
                for k in range(len(args), 0, -1):
                    cand = " ".join(args[:k]).strip().lower()
                    exact = [
                        m for m in guild.members
                        if cand in {
                            (m.display_name or "").lower(),
                            (m.name or "").lower(),
                            (getattr(m, "global_name", None) or "").lower(),
                        }
                    ]
                    if len(exact) == 1:
                        matched = exact[0]
                        reason_words = args[k:]
                        break
                    elif len(exact) > 1:
                        await channel.send(f"Multiple members match **`{cand}`**. Please `@mention` or use their user ID.")
                        return
                if not matched:
                    cand = args[0].strip().lower()
                    partial = [
                        m for m in guild.members
                        if cand in (m.display_name or "").lower() or cand in (m.name or "").lower()
                    ]
                    if len(partial) == 1:
                        matched = partial[0]
                        reason_words = args[1:]
                    elif len(partial) > 1:
                        await channel.send(f"Multiple members match **`{cand}`**. Please `@mention` or use their user ID.")
                        return
                target_member = matched

            if not target_member:
                await channel.send(f"Usage: `{prefix}ban @user | <nickname> | <id> [reason]` (or reply to their message with `{prefix}ban`).")
                return

            if target_member.id == author.id:
                await channel.send("You cannot ban yourself.")
                return
            if target_member.id == guild.owner_id:
                await channel.send("You cannot ban the server owner.")
                return

            reason = " ".join(reason_words).strip() or "Banned by staff via prefix command."
            if not is_owner and author.top_role <= target_member.top_role:
                await channel.send("You cannot ban someone with a higher or equal role hierarchy.")
                return
            if target_member.top_role >= guild.me.top_role:
                await channel.send("Friday's role hierarchy is not high enough to ban this user.")
                return

            confirm_view = PrefixBanConfirmView(author=author, target=target_member, reason=reason, is_owner=is_owner)
            confirm_embed = make_box_embed(
                title="CONFIRM BAN",
                description=(
                    f"Are you sure you want to ban {target_member.mention} (`{target_member.name}`)?\n\n"
                    f"**Requested by:** {author.mention}\n"
                    f"**Reason:** {reason}\n\n"
                    f"*Choose **Yes, Ban** or **No, Cancel** within **1 minute** — otherwise they stay in the server.*"
                ),
                status="warning"
            )
            sent_msg = await channel.send(embed=confirm_embed, view=confirm_view)
            confirm_view.message = sent_msg

        # ── 5. TM: !tm @user <duration> [reason] (supports '10s', '2 second', '10m', reply) ──
        elif cmd_name == "tm":
            target_member = None
            reason_words = list(args)
            if message.mentions:
                target_member = message.mentions[0]
                mention_tokens = {f"<@{target_member.id}>", f"<@!{target_member.id}>"}
                removed_mention = False
                filtered_words = []
                for w in reason_words:
                    if not removed_mention and w in mention_tokens:
                        removed_mention = True
                        continue
                    filtered_words.append(w)
                reason_words = filtered_words
            elif args and args[0].isdigit():
                uid_cand = int(args[0])
                if uid_cand > 10000000000000:  # Discord snowflake ID, not a duration
                    target_member = guild.get_member(uid_cand)
                    if not target_member:
                        try:
                            target_member = await guild.fetch_member(uid_cand)
                        except Exception:
                            pass
                    if target_member:
                        reason_words = args[1:]
            if not target_member and message.reference and message.reference.resolved:
                ref_author = getattr(message.reference.resolved, "author", None)
                if isinstance(ref_author, discord.Member):
                    target_member = ref_author

            if not target_member or not reason_words:
                await channel.send(f"❌ Usage: `{prefix}tm @user <duration> [reason]` (e.g. `{prefix}tm @user 10s`, `{prefix}tm @user 2 second`, or `{prefix}tm @user 10m spamming`)")
                return

            if target_member.id == author.id:
                await channel.send("❌ You cannot timeout yourself.")
                return
            if target_member.id == guild.owner_id:
                await channel.send("❌ You cannot timeout the server owner.")
                return

            raw_dur, dur_reason_text = extract_prefix_timeout_args(reason_words)
            dur_reason = dur_reason_text or "Timed out by staff via prefix command."

            seconds, disp, err = parse_timeout_duration(raw_dur)
            if err:
                await channel.send(f"❌ {err}")
                return

            duration = datetime.timedelta(seconds=seconds)

            if not is_owner and author.top_role <= target_member.top_role:
                await channel.send("❌ You cannot timeout someone with a higher or equal role hierarchy.")
                return
            if target_member.guild_permissions.administrator:
                await channel.send("❌ Cannot timeout a server Administrator.")
                return
            if target_member.top_role >= guild.me.top_role:
                await channel.send("❌ Friday's role hierarchy is not high enough to timeout this user.")
                return

            try:
                await target_member.timeout(duration, reason=f"[Staff: {author.name} ({author.id})] via prefix: {dur_reason}")
                cid = await self._log_case(guild.id, "TIMEOUT", target_member, author, f"({disp}) {dur_reason}")
                case_line = f"**Case ID:** `#{cid}`\n" if cid else ""
                tm_embed = make_box_embed(
                    title="TIMEOUT APPLIED",
                    description=f"⏳ Successfully timed out {target_member.mention}.\n\n{case_line}**Duration:** `{disp}`\n**Staff:** {author.mention}\n**Reason:** {dur_reason}",
                    status="warning"
                )
                await channel.send(embed=tm_embed)
            except discord.Forbidden:
                await channel.send("❌ Failed to timeout: Friday lacks Moderate Members permission.")
            except Exception as e:
                await channel.send(f"❌ Error applying timeout: {e}")

        # ── 6. UNTM: !untm @user [reason] or !untimeout @user [reason] ──
        elif cmd_name in ("untm", "untimeout"):
            target_member = None
            reason_words = list(args)
            if message.mentions:
                target_member = message.mentions[0]
                mention_tokens = {f"<@{target_member.id}>", f"<@!{target_member.id}>"}
                removed_mention = False
                filtered_words = []
                for w in reason_words:
                    if not removed_mention and w in mention_tokens:
                        removed_mention = True
                        continue
                    filtered_words.append(w)
                reason_words = filtered_words
            elif args and args[0].isdigit():
                target_member = guild.get_member(int(args[0]))
                if not target_member:
                    try:
                        target_member = await guild.fetch_member(int(args[0]))
                    except Exception:
                        pass
                reason_words = args[1:]
            elif message.reference and message.reference.resolved:
                ref_author = getattr(message.reference.resolved, "author", None)
                if isinstance(ref_author, discord.Member):
                    target_member = ref_author

            if not target_member:
                await channel.send(f"❌ Usage: `{prefix}untm @user [reason]`")
                return

            if target_member.id == guild.owner_id:
                await channel.send("❌ The server owner cannot be timed out.")
                return

            untm_reason = " ".join(reason_words).strip() or "Timeout lifted by staff via prefix command."

            if not is_owner and author.top_role <= target_member.top_role:
                await channel.send("❌ You cannot remove a timeout from someone with a higher or equal role hierarchy.")
                return
            if target_member.top_role >= guild.me.top_role:
                await channel.send("❌ Friday's role hierarchy is not high enough to modify this user's timeout status.")
                return

            if not target_member.is_timed_out():
                await channel.send(f"ℹ️ {target_member.mention} does not currently have an active timeout.")
                return

            try:
                await target_member.timeout(None, reason=f"[Staff: {author.name} ({author.id})] via prefix: {untm_reason}")
                cid = await self._log_case(guild.id, "UNTIMEOUT", target_member, author, untm_reason)
                case_line = f"**Case ID:** `#{cid}`\n" if cid else ""
                untm_embed = make_box_embed(
                    title="TIMEOUT RESCINDED",
                    description=f"✅ Successfully removed timeout from {target_member.mention}.\n\n{case_line}**Staff:** {author.mention}\n**Reason:** {untm_reason}",
                    status="success"
                )
                await channel.send(embed=untm_embed)
            except discord.Forbidden:
                await channel.send("❌ Failed to untimeout: Friday lacks Moderate Members permission.")
            except Exception as e:
                await channel.send(f"❌ Error lifting timeout: {e}")

        # ── 7. ROLE: !role emoji <emoji> <role> OR !role @user <role name | role id | partial> (zero accidental role pings!) ──
        elif cmd_name == "role":
            # ── 7a. Subcommand: !role emoji <emoji|remove> <role name / id / typo> (supports icon alias & swapped order!) ──
            if args and args[0].lower() in ("emoji", "icon", "e"):
                sub_args = list(args[1:])
                if len(sub_args) < 2:
                    await channel.send(
                        f"❌ Usage: `{prefix}role emoji <emoji|remove> <role name / id / typo>`\n"
                        f"Example: `{prefix}role emoji 👑 Admin` or `{prefix}role emoji remove archon`",
                        allowed_mentions=discord.AllowedMentions.none(),
                    )
                    return

                _rem_kw = {"none", "remove", "clear", "0", "delete", "off", "reset"}
                _custom_e_re = re.compile(r'^(?:<a?:[a-zA-Z0-9_]+:\d+>|:[a-zA-Z0-9_]{2,32}:)$')

                def _looks_like_emoji_tok(tok: str) -> bool:
                    t = (tok or "").strip()
                    if not t:
                        return False
                    if t.lower() in _rem_kw or _custom_e_re.match(t):
                        return True
                    return any(ord(c) > 0x2000 for c in t) and len(t) <= 12

                if _looks_like_emoji_tok(sub_args[0]):
                    emoji_arg = sub_args[0]
                    role_query = " ".join(sub_args[1:]).strip()
                elif _looks_like_emoji_tok(sub_args[-1]):
                    emoji_arg = sub_args[-1]
                    role_query = " ".join(sub_args[:-1]).strip()
                else:
                    emoji_arg = sub_args[0]
                    role_query = " ".join(sub_args[1:]).strip()

                session = await self._get_http_session()
                icon_val, icon_disp, icon_err = await resolve_role_icon_input(guild, self.bot, session, emoji_arg)
                if icon_err:
                    await channel.send(f"❌ {icon_err}", allowed_mentions=discord.AllowedMentions.none())
                    return

                editable = [r for r in guild.roles if not r.is_default() and not r.managed]
                q_id_m = re.match(r'^<@&(\d+)>$|^(\d{15,20})$', role_query.strip())
                exact_role = None
                candidates = []
                if q_id_m:
                    rid = int(q_id_m.group(1) or q_id_m.group(2))
                    exact_role = guild.get_role(rid)
                    if exact_role and (exact_role.is_default() or exact_role.managed):
                        await channel.send("❌ Cannot modify `@everyone` or a managed bot role.", allowed_mentions=discord.AllowedMentions.none())
                        return
                else:
                    exact_role, candidates = _fuzzy_match_roles(editable, role_query)

                async def _apply_role_emoji(target_role: discord.Role, resp_fn):
                    if target_role >= guild.me.top_role:
                        await resp_fn(f"❌ Friday's role is below **{discord.utils.escape_markdown(target_role.name)}**.")
                        return
                    if not is_owner and not is_bot_owner and target_role >= author.top_role:
                        await resp_fn(f"❌ You cannot modify **{discord.utils.escape_markdown(target_role.name)}** (equal/above your highest role).")
                        return
                    try:
                        await target_role.edit(
                            display_icon=None if icon_disp == "removed" else icon_val,
                            reason=f"[Staff: {author.name} ({author.id})] via prefix {prefix}role emoji",
                        )
                        if icon_disp == "removed":
                            emb = make_box_embed(
                                title="ROLE EMOJI REMOVED",
                                description=f"Removed the emoji / icon from **{discord.utils.escape_markdown(target_role.name)}** (`{target_role.id}`).",
                                status="success",
                            )
                        else:
                            emb = make_box_embed(
                                title="ROLE EMOJI UPDATED",
                                description=f"Set the emoji for **{discord.utils.escape_markdown(target_role.name)}** (`{target_role.id}`) to {icon_disp}!",
                                status="success",
                            )
                        await resp_fn(embed=emb)
                    except discord.Forbidden:
                        await resp_fn(f"❌ Friday lacks permission to edit **{discord.utils.escape_markdown(target_role.name)}**.")
                    except discord.HTTPException as e:
                        if "ROLE_ICONS" in str(e) or "feature" in str(e).lower():
                            await resp_fn("⚠️ This server needs **Server Boost Level 2** to unlock **Role Icons**.")
                        else:
                            await resp_fn(f"❌ Discord error while setting role emoji: {e}")
                    except Exception as ex:
                        await resp_fn(f"❌ Failed to update role emoji: {ex}")

                async def _send_emoji_no_ping(content=None, embed=None):
                    await channel.send(content=content, embed=embed, allowed_mentions=discord.AllowedMentions.none())

                if exact_role:
                    await _apply_role_emoji(exact_role, _send_emoji_no_ping)
                    return
                if not candidates:
                    await _send_emoji_no_ping(content=f"❌ No role matched `{discord.utils.escape_markdown(role_query)}`.")
                    return

                best_score, best_role = candidates[0]
                second_score = candidates[1][0] if len(candidates) > 1 else 0.0
                if best_score >= 0.85 and (best_score - second_score) >= 0.12:
                    await _apply_role_emoji(best_role, _send_emoji_no_ping)
                    return

                top_matches = [r for _, r in candidates[:5]]

                class RoleEmojiConfirmView(discord.ui.View):
                    def __init__(self):
                        super().__init__(timeout=45)
                        self.resolved = False
                        if len(top_matches) == 1:
                            b = discord.ui.Button(label=f"Apply: {top_matches[0].name[:60]}", style=discord.ButtonStyle.success)
                            b.callback = self._make_cb(top_matches[0])
                            self.add_item(b)
                        else:
                            opts = [
                                discord.SelectOption(label=r.name[:100], value=str(r.id), description=f"ID: {r.id}"[:100])
                                for r in top_matches
                            ]
                            sel = discord.ui.Select(placeholder="Select the matching role...", options=opts)
                            sel.callback = self._select_cb
                            self.add_item(sel)
                        bc = discord.ui.Button(label="Cancel", style=discord.ButtonStyle.secondary)
                        bc.callback = self._cancel_cb
                        self.add_item(bc)

                    def _make_cb(self, role_obj):
                        async def _cb(inter: discord.Interaction):
                            if inter.user.id != author.id:
                                return await inter.response.send_message("Only the command author can confirm.", ephemeral=True)
                            if self.resolved:
                                return
                            self.resolved = True
                            await inter.response.defer()
                            for child in self.children:
                                child.disabled = True
                            async def _edit_fn(content=None, embed=None):
                                await inter.edit_original_response(content=content, embed=embed, view=self, allowed_mentions=discord.AllowedMentions.none())
                            await _apply_role_emoji(role_obj, _edit_fn)
                        return _cb

                    async def _select_cb(self, inter: discord.Interaction):
                        if inter.user.id != author.id:
                            return await inter.response.send_message("Only the command author can confirm.", ephemeral=True)
                        if self.resolved:
                            return
                        picked = guild.get_role(int(inter.data["values"][0]))
                        if not picked:
                            return await inter.response.edit_message(content="❌ Role no longer exists.", view=None)
                        self.resolved = True
                        await inter.response.defer()
                        for child in self.children:
                            child.disabled = True
                        async def _edit_fn(content=None, embed=None):
                            await inter.edit_original_response(content=content, embed=embed, view=self, allowed_mentions=discord.AllowedMentions.none())
                        await _apply_role_emoji(picked, _edit_fn)

                    async def _cancel_cb(self, inter: discord.Interaction):
                        if inter.user.id != author.id:
                            return await inter.response.send_message("Only the command author can cancel.", ephemeral=True)
                        self.resolved = True
                        for child in self.children:
                            child.disabled = True
                        await inter.response.edit_message(content="❌ Role emoji update cancelled.", embed=None, view=self)

                match_list = "\n".join(f"• **{discord.utils.escape_markdown(r.name)}** (`{r.id}`)" for r in top_matches)
                verb_txt = "remove the emoji from" if icon_disp == "removed" else f"set {icon_disp} on"
                prompt_emb = make_box_embed(
                    title="CONFIRM ROLE MATCH",
                    description=(
                        f"No exact match for `{discord.utils.escape_markdown(role_query)}`.\n"
                        f"Closest match(es):\n{match_list}\n\n"
                        f"Pick the role to **{verb_txt}** (zero pings)."
                    ),
                    status="warning",
                )
                await channel.send(embed=prompt_emb, view=RoleEmojiConfirmView(), allowed_mentions=discord.AllowedMentions.none())
                return

            target_member = None
            rem_args = list(args)
            if message.mentions:
                target_member = message.mentions[0]
                mention_tokens = {f"<@{target_member.id}>", f"<@!{target_member.id}>"}
                removed_m = False
                new_rem = []
                for w in rem_args:
                    if not removed_m and w in mention_tokens:
                        removed_m = True
                        continue
                    new_rem.append(w)
                rem_args = new_rem
            elif args and args[0].isdigit():
                target_member = guild.get_member(int(args[0]))
                if not target_member:
                    try:
                        target_member = await guild.fetch_member(int(args[0]))
                    except Exception:
                        pass
                rem_args = args[1:]

            role_query = " ".join(rem_args).strip()
            if not target_member or not role_query:
                await channel.send(f"❌ Usage: `{prefix}role @user <role name / id / keyword>`", allowed_mentions=discord.AllowedMentions.none())
                return

            assignable = [r for r in guild.roles if not r.is_default() and not r.managed]
            q_clean = role_query.strip()
            q_id_m = re.match(r'^<@&(\d+)>$|^(\d{15,20})$', q_clean)
            q_low = q_clean.lower()

            exact_role = None
            candidates = []
            if q_id_m:
                rid = int(q_id_m.group(1) or q_id_m.group(2))
                exact_role = guild.get_role(rid)
                if exact_role and (exact_role.is_default() or exact_role.managed):
                    await channel.send("❌ Cannot assign `@everyone` or a managed bot role.", allowed_mentions=discord.AllowedMentions.none())
                    return
            else:
                exact_role, candidates = _fuzzy_match_roles(assignable, q_clean)

            async def _apply_role_toggle(target_role: discord.Role, resp_fn):
                if target_role >= guild.me.top_role:
                    await resp_fn(f"❌ Friday's role is below **{discord.utils.escape_markdown(target_role.name)}**.")
                    return
                if not is_owner and not is_bot_owner:
                    if target_member.id != author.id and target_member.top_role >= author.top_role:
                        await resp_fn(f"❌ You cannot modify roles on {target_member.mention} (equal/above your highest role).")
                        return
                    if target_role >= author.top_role:
                        await resp_fn(f"❌ You cannot manage **{discord.utils.escape_markdown(target_role.name)}** (equal/above your highest role).")
                        return
                try:
                    if target_role in target_member.roles:
                        await target_member.remove_roles(target_role, reason=f"[Staff: {author.name} ({author.id})] via prefix {prefix}role")
                        emb = make_box_embed(
                            title="ROLE REMOVED",
                            description=f"➖ Removed **{discord.utils.escape_markdown(target_role.name)}** (`{target_role.id}`) from {target_member.mention}.",
                            status="warning"
                        )
                    else:
                        await target_member.add_roles(target_role, reason=f"[Staff: {author.name} ({author.id})] via prefix {prefix}role")
                        emb = make_box_embed(
                            title="ROLE ASSIGNED",
                            description=f"➕ Added **{discord.utils.escape_markdown(target_role.name)}** (`{target_role.id}`) to {target_member.mention}.",
                            status="success"
                        )
                    await resp_fn(embed=emb)
                except discord.Forbidden:
                    await resp_fn("❌ Friday lacks `Manage Roles` permission for this role.")
                except Exception as ex:
                    await resp_fn(f"❌ Role update failed: {ex}")

            async def _send_no_ping(content=None, embed=None):
                await channel.send(content=content, embed=embed, allowed_mentions=discord.AllowedMentions.none())

            if exact_role:
                await _apply_role_toggle(exact_role, _send_no_ping)
                return

            if not candidates:
                await _send_no_ping(content=f"❌ No role matched `{discord.utils.escape_markdown(role_query)}`.")
                return

            best_score, best_role = candidates[0]
            second_score = candidates[1][0] if len(candidates) > 1 else 0.0
            if best_score >= 0.85 and (best_score - second_score) >= 0.12:
                await _apply_role_toggle(best_role, _send_no_ping)
                return

            top_matches = [r for _, r in candidates[:5]]

            class RoleMatchConfirmView(discord.ui.View):
                def __init__(self):
                    super().__init__(timeout=45)
                    if len(top_matches) == 1:
                        btn_yes = discord.ui.Button(label=f"Apply: {top_matches[0].name[:60]}", style=discord.ButtonStyle.success)
                        btn_yes.callback = self._make_cb(top_matches[0])
                        self.add_item(btn_yes)
                    else:
                        opts = [
                            discord.SelectOption(label=r.name[:100], value=str(r.id), description=f"ID: {r.id}"[:100])
                            for r in top_matches
                        ]
                        sel = discord.ui.Select(placeholder="Select the matching role...", options=opts)
                        sel.callback = self._select_cb
                        self.add_item(sel)
                    btn_cancel = discord.ui.Button(label="Cancel", style=discord.ButtonStyle.secondary)
                    btn_cancel.callback = self._cancel_cb
                    self.add_item(btn_cancel)

                def _make_cb(self, role_obj):
                    async def _cb(inter: discord.Interaction):
                        if inter.user.id != author.id:
                            await inter.response.send_message("Only the command author can confirm.", ephemeral=True)
                            return
                        for child in self.children: child.disabled = True
                        async def _edit_fn(content=None, embed=None):
                            await inter.response.edit_message(content=content, embed=embed, view=self, allowed_mentions=discord.AllowedMentions.none())
                        await _apply_role_toggle(role_obj, _edit_fn)
                    return _cb

                async def _select_cb(self, inter: discord.Interaction):
                    if inter.user.id != author.id:
                        await inter.response.send_message("Only the command author can confirm.", ephemeral=True)
                        return
                    picked = guild.get_role(int(inter.data["values"][0]))
                    if not picked:
                        await inter.response.edit_message(content="❌ Role no longer exists.", view=None)
                        return
                    for child in self.children: child.disabled = True
                    async def _edit_fn(content=None, embed=None):
                        await inter.response.edit_message(content=content, embed=embed, view=self, allowed_mentions=discord.AllowedMentions.none())
                    await _apply_role_toggle(picked, _edit_fn)

                async def _cancel_cb(self, inter: discord.Interaction):
                    if inter.user.id != author.id:
                        await inter.response.send_message("Only the command author can cancel.", ephemeral=True)
                        return
                    for child in self.children: child.disabled = True
                    await inter.response.edit_message(content="❌ Role update cancelled.", embed=None, view=self)

            action_word = "Remove" if best_role in target_member.roles else "Add"
            match_list = "\n".join(f"• **{discord.utils.escape_markdown(r.name)}** (`{r.id}`)" for r in top_matches)
            prompt_emb = make_box_embed(
                title="CONFIRM ROLE MATCH",
                description=(
                    f"No exact match for `{discord.utils.escape_markdown(role_query)}`.\n"
                    f"Closest match(es) for {target_member.mention}:\n{match_list}\n\n"
                    f"Confirm to **{action_word.lower()}** the selected role (zero pings)."
                ),
                status="warning"
            )
            await channel.send(embed=prompt_emb, view=RoleMatchConfirmView(), allowed_mentions=discord.AllowedMentions.none())


async def setup(bot):
    await bot.add_cog(Moderation(bot))