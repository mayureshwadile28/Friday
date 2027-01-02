import asyncio
import discord
from discord.ext import commands
from discord import app_commands
import re
import time
from database import db
from response_utils import make_box_embed, reply_box

_AFK_PREFIX_RE = re.compile(r"^(?:\[AFK\]\s*)+", re.IGNORECASE)


def _strip_afk_prefix(nick: str | None) -> str | None:
    if not nick:
        return None
    cleaned = _AFK_PREFIX_RE.sub("", nick).strip()
    return cleaned or None

def format_duration(seconds: float) -> str:
    """Formats seconds into human-readable duration like '1h 15m' or '45m'."""
    seconds = max(0, int(seconds))
    if seconds < 60:
        return f"{seconds}s"
    minutes = seconds // 60
    if minutes < 60:
        return f"{minutes}m {seconds % 60}s"
    hours = minutes // 60
    rem_min = minutes % 60
    if hours < 24:
        return f"{hours}h {rem_min}m"
    days = hours // 24
    rem_hours = hours % 24
    return f"{days}d {rem_hours}h"

class AFKCog(commands.Cog, name="AFK"):
    """Handles member AFK status, nickname prefixing, mention tracking, and welcome back notifications."""
    def __init__(self, bot):
        self.bot = bot

    async def set_afk_status(self, guild: discord.Guild, member: discord.Member, reason: str = "AFK") -> discord.Embed:
        """Sets a member's AFK status, updates their nickname, and returns the confirmation embed."""
        gid = str(guild.id)
        uid = str(member.id)

        if not hasattr(db, "afk_data") or not isinstance(db.afk_data, dict):
            db.afk_data = {}

        if gid not in db.afk_data:
            db.afk_data[gid] = {}

        now = time.time()
        existing = db.afk_data[gid].get(uid)
        if existing and isinstance(existing, dict):
            # Preserve the TRUE pre-AFK nickname state if the user runs !afk / /afk again while already AFK
            original_nick = existing.get("original_nick")
            if isinstance(original_nick, str) and _AFK_PREFIX_RE.match(original_nick):
                original_nick = _strip_afk_prefix(original_nick)
            nick_changed = bool(existing.get("nick_changed", False))
            preserved_mentions = list(existing.get("mentions", []))
        else:
            original_nick = member.nick  # None if no custom guild nickname
            if isinstance(original_nick, str) and _AFK_PREFIX_RE.match(original_nick):
                original_nick = _strip_afk_prefix(original_nick)
            nick_changed = False
            preserved_mentions = []

        display_base = _strip_afk_prefix(original_nick if original_nick else member.display_name) or member.name
        new_nick = f"[AFK] {display_base}"[:32]

        # Attempt to change nickname safely if not already prefixed
        current_nick = member.nick or ""
        if not _AFK_PREFIX_RE.match(current_nick):
            try:
                await member.edit(nick=new_nick, reason="Member entered AFK mode")
                nick_changed = True
            except (discord.Forbidden, discord.HTTPException) as e:
                print(f"[AFK] Could not add [AFK] nick for {member} ({member.id}) in {guild.id}: {e}")
                nick_changed = False
        elif not nick_changed:
            # Nickname already starts with [AFK] (e.g. stale cache or repeated /afk) — still revert it on return
            nick_changed = True

        db.afk_data[gid][uid] = {
            "reason": reason,
            "time": now,
            "original_nick": original_nick,
            "nick_changed": nick_changed,
            "mentions": preserved_mentions,
        }
        db.save_data()

        status_desc = (
            f"**{member.mention} is now away.** 🌸\n\n"
            f"• **Reason:** {reason}\n"
            f"• I'll save your pings while you're away. Just send a message when you return!"
        )

        embed = make_box_embed(
            title="SEE YOU SOON",
            description=status_desc,
            status="info",
            footer="Friday 🌸"
        )
        # Use dedicated fr_afk icon only for the "set AFK" confirmation embed
        embed.title = "<:fr_afk:1586274031487819806>  SEE YOU SOON"
        if member.display_avatar:
            embed.set_thumbnail(url=member.display_avatar.url)

        return embed

    @app_commands.command(name="afk", description="Set your AFK status with an optional reason.")
    @app_commands.describe(reason="Why are you stepping away? (e.g. Studying, Lunch, Sleeping)")
    async def afk(self, interaction: discord.Interaction, reason: str = "AFK"):
        if not interaction.guild or not isinstance(interaction.user, discord.Member):
            await interaction.response.send_message("This command can only be used in a server.", ephemeral=True)
            return

        embed = await self.set_afk_status(interaction.guild, interaction.user, reason=reason)
        await interaction.response.send_message(embed=embed)

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot or not message.guild or not isinstance(message.author, discord.Member):
            return

        gid = str(message.guild.id)
        author_id = str(message.author.id)

        # ───────── 0. PREFIX COMMAND: !afk [reason] (EVERYONE CAN USE) ─────────
        prefix = getattr(db, "custom_prefixes", {}).get(gid, "!")
        content = message.content.strip()

        triggered_prefix = None
        if prefix and content.startswith(prefix):
            triggered_prefix = prefix
        elif content.startswith("!"):
            triggered_prefix = "!"

        if triggered_prefix:
            cmd_body = content[len(triggered_prefix):].strip()
            if cmd_body.lower() == "afk" or cmd_body.lower().startswith("afk "):
                parts = cmd_body.split(None, 1)
                reason = parts[1].strip() if len(parts) > 1 and parts[1].strip() else "AFK"
                embed = await self.set_afk_status(message.guild, message.author, reason=reason)
                try:
                    await message.reply(embed=embed, mention_author=False)
                except Exception:
                    try:
                        await message.channel.send(embed=embed)
                    except Exception as e:
                        print(f"[AFK] Error sending prefix response: {e}")
                return
        afk_dict = getattr(db, "afk_data", {}).get(gid, {})

        # ───────── 1. RETURN DETECTION (Author was AFK) ─────────
        if author_id in afk_dict:
            afk_info = afk_dict.pop(author_id, None)
            db.save_data()

            if afk_info:
                start_time = afk_info.get("time", time.time())
                elapsed = time.time() - start_time
                duration_str = format_duration(elapsed)
                reason = afk_info.get("reason", "AFK")
                original_nick = afk_info.get("original_nick")
                nick_changed = afk_info.get("nick_changed", False)

                # Revert nickname if we altered it OR if current nick still carries [AFK]
                current_nick = message.author.nick
                has_afk_prefix = bool(isinstance(current_nick, str) and _AFK_PREFIX_RE.match(current_nick))
                if nick_changed or has_afk_prefix:
                    restore_nick = original_nick
                    if isinstance(restore_nick, str) and _AFK_PREFIX_RE.match(restore_nick):
                        restore_nick = _strip_afk_prefix(restore_nick)
                    elif restore_nick is None and has_afk_prefix and not nick_changed:
                        stripped = _strip_afk_prefix(current_nick)
                        base_name = getattr(message.author, "global_name", None) or message.author.name
                        restore_nick = None if (not stripped or stripped == base_name or stripped == message.author.name) else stripped
                    # Try once immediately, and retry once on transient HTTP 429/5xx errors
                    for attempt in range(2):
                        try:
                            await message.author.edit(nick=restore_nick, reason="Member returned from AFK")
                            break
                        except discord.Forbidden:
                            print(f"[AFK] Forbidden reverting nick for {message.author} ({message.author.id}) in {gid}")
                            break
                        except discord.HTTPException as e:
                            if attempt == 0 and (e.status == 429 or e.status >= 500):
                                retry_wait = min(float(getattr(e, "retry_after", 0.6) or 0.6), 2.0)
                                await asyncio.sleep(retry_wait)
                                continue
                            print(f"[AFK] HTTPException reverting nick for {message.author} ({message.author.id}) in {gid}: {e}")
                            break

                # Compile missed mentions (clean & compact, no message snippets)
                missed_mentions = afk_info.get("mentions", [])
                
                lines = [
                    f"Welcome back {message.author.mention}! Glad to see you again 🌸"
                ]

                if reason and reason.strip().lower() != "afk":
                    lines.append(f"• **Away for:** `{duration_str}` • **Reason:** {reason}")
                else:
                    lines.append(f"• **Away for:** `{duration_str}`")

                if missed_mentions:
                    lines.append(f"\n📬 **Missed Pings ({len(missed_mentions)}):**")
                    current_chan_name = message.channel.name if hasattr(message.channel, "name") else ""
                    # Keep at most last 6 pings for a neat, compact layout
                    for m in missed_mentions[-6:]:
                        m_author = m.get("author_name", "Someone")
                        m_chan = m.get("channel_name", "")
                        m_url = m.get("jump_url", "")
                        jump_part = f" — [Jump to Message]({m_url})" if m_url else ""
                        
                        if m_chan and m_chan != current_chan_name:
                            lines.append(f"• **{m_author}** in #{m_chan}{jump_part}")
                        else:
                            lines.append(f"• **{m_author}**{jump_part}")

                    overflow = len(missed_mentions) - 6
                    if overflow > 0:
                        lines.append(f"*...and {overflow} more*")

                return_desc = "\n".join(lines)

                embed = make_box_embed(
                    title="WELCOME BACK",
                    description=return_desc,
                    status="success",
                    footer="Friday 🌸"
                )
                if message.author.display_avatar:
                    embed.set_thumbnail(url=message.author.display_avatar.url)

                try:
                    await message.reply(embed=embed, mention_author=False)
                except Exception:
                    try:
                        await message.channel.send(embed=embed)
                    except Exception as e:
                        print(f"[AFK] Error sending return message: {e}")

        # ───────── 2. MENTION DETECTION (Checking if mentioned members are AFK) ─────────
        # Extract all mentioned members (excluding the author himself)
        target_members = []
        for user in message.mentions:
            if user.id != message.author.id and not user.bot:
                target_members.append(user)

        # Also check reply author if someone replied to a message without @tagging
        if message.reference and hasattr(message.reference, "resolved") and isinstance(message.reference.resolved, discord.Message):
            ref_author = message.reference.resolved.author
            if ref_author.id != message.author.id and not ref_author.bot:
                if ref_author not in target_members:
                    target_members.append(ref_author)

        if not target_members:
            return

        notified_users = set()
        for target in target_members:
            t_id = str(target.id)
            if t_id in afk_dict and t_id not in notified_users:
                notified_users.add(t_id)
                t_info = afk_dict[t_id]
                afk_time = t_info.get("time", time.time())
                elapsed = time.time() - afk_time
                duration_str = format_duration(elapsed)
                t_reason = t_info.get("reason", "AFK")

                # Record this ping in the target's missed mentions (no message snippet needed)
                mention_entry = {
                    "author_name": message.author.display_name,
                    "author_id": message.author.id,
                    "jump_url": message.jump_url,
                    "channel_name": message.channel.name if hasattr(message.channel, "name") else "chat",
                    "time": time.time()
                }
                t_mentions = t_info.setdefault("mentions", [])
                t_mentions.append(mention_entry)
                if len(t_mentions) > 20:
                    t_info["mentions"] = t_mentions[-20:]
                db.save_data()

                # Dispatch AFK notification embed
                desc = (
                    f"**{target.display_name}** is currently away.\n\n"
                    f"• **Reason:** {t_reason}\n"
                    f"• **Away since:** <t:{int(afk_time)}:R> (`{duration_str}` ago)\n\n"
                    f"I've saved your ping and will let them know when they're back! ✨"
                )
                embed = make_box_embed(
                    title="CURRENTLY AWAY",
                    description=desc,
                    status="warning",
                    footer="Friday 🌸"
                )
                if target.display_avatar:
                    embed.set_thumbnail(url=target.display_avatar.url)

                try:
                    await message.reply(embed=embed, mention_author=False)
                except Exception:
                    try:
                        await message.channel.send(embed=embed)
                    except Exception as e:
                        print(f"[AFK] Error notifying mention: {e}")

async def setup(bot):
    await bot.add_cog(AFKCog(bot))
