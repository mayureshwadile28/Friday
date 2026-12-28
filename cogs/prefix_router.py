"""
Dedicated Member Prefix Router (decoupled from cogs/moderation.py).
Routes channel-restricted member card & leaderboard prefix commands
(!rank, !lb, !m, !stats, !server, !invites, !vc, etc.) to their owning cogs.
Zero extra RAM or polling; preserves exact dashboard channel restrictions.
"""

import discord
from discord.ext import commands
from database import db

MEMBER_CMDS = {
    "rank", "level", "lvl",
    "lb", "leaderboard",
    "m", "stats", "mystats", "act", "activity",
    "server", "serverchat", "chart", "graph",
    "invites", "inv",
    "vc", "voice", "voiceactivity", "vcs",
}


class PrefixRouter(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if not message.guild or message.author.bot:
            return

        gid = str(message.guild.id)
        prefix = db.custom_prefixes.get(gid, "!")
        raw_content = message.content.strip()
        if not raw_content.startswith(prefix):
            return

        cmd_raw = raw_content[len(prefix):].strip()
        if not cmd_raw:
            return

        parts = cmd_raw.split()
        cmd_name = parts[0].lower()
        if cmd_name not in MEMBER_CMDS:
            return

        allowed_chan = getattr(db, "bot_command_channels", {}).get(gid)
        if allowed_chan and str(message.channel.id) != str(allowed_chan):
            return

        if cmd_name in ("server", "serverchat") or (
            cmd_name in ("act", "activity", "chart", "graph")
            and len(parts) > 1
            and parts[1].lower() in ("server", "chat")
        ):
            act_cog = self.bot.get_cog("Activity")
            if act_cog:
                try:
                    async with message.channel.typing():
                        card_file = await act_cog.generate_server_card_file(message.guild, viewer=message.author)
                        await message.reply(file=card_file, mention_author=False)
                except Exception as e:
                    print(f"Error rendering server activity chart: {e}")
            return

        if cmd_name in ("rank", "level", "lvl"):
            if len(parts) > 1 and parts[1].lower() in ("rich", "richest", "baltop", "eco", "economy", "money", "coins", "wealth"):
                eco_cog = self.bot.get_cog("Economy")
                if eco_cog:
                    try:
                        ctx = await self.bot.get_context(message)
                        await eco_cog.prefix_ecolb(ctx)
                    except Exception as e:
                        print(f"Error rendering economy lb from lvl rich: {e}")
                return

            target_user = await self._resolve_target_member(message, parts)
            leveling_cog = self.bot.get_cog("Leveling")
            if leveling_cog:
                try:
                    async with message.channel.typing():
                        card_file, err_msg = await leveling_cog.get_rank_card_file(message.guild, target_user)
                        if card_file:
                            await message.reply(file=card_file, mention_author=False)
                        elif err_msg:
                            await message.reply(err_msg, mention_author=False)
                except Exception as e:
                    print(f"Error rendering rank prefix card: {e}")
            return

        if cmd_name in ("invites", "inv"):
            target_user = await self._resolve_target_member(message, parts)
            inv_cog = self.bot.get_cog("InviteTracker")
            if inv_cog:
                try:
                    async with message.channel.typing():
                        card_file = await inv_cog.generate_invite_card(target_user, message.author, message.guild)
                        await message.reply(file=card_file, mention_author=False)
                except Exception as e:
                    print(f"Error rendering invite card: {e}")
            return

        if cmd_name in ("lb", "leaderboard"):
            sub = parts[1].lower() if len(parts) > 1 else "msg"
            if sub in ("invite", "invites", "inv"):
                inv_cog = self.bot.get_cog("InviteTracker")
                if inv_cog:
                    try:
                        async with message.channel.typing():
                            card_file, view, err_msg = await inv_cog.get_leaderboard_file_and_view(message.guild)
                            if card_file:
                                await message.reply(file=card_file, view=view, mention_author=False)
                            else:
                                await message.reply(err_msg or "No invite statistics recorded yet!", mention_author=False)
                    except Exception as e:
                        print(f"Error rendering invite lb prefix card: {e}")
                return
            elif sub in ("xp", "level", "lvl", "levels"):
                lvl_cog = self.bot.get_cog("Leveling")
                if lvl_cog:
                    try:
                        from cogs.leveling import XPLeaderboardView
                        async with message.channel.typing():
                            view = XPLeaderboardView(lvl_cog, message.guild, current_page=1)
                            card_file = await lvl_cog.generate_xp_leaderboard_file(message.guild, page=1)
                            await message.reply(file=card_file, view=view, mention_author=False)
                    except Exception as e:
                        print(f"Error rendering xp lb prefix card: {e}")
                return
            elif sub in ("vc", "voice"):
                act_cog = self.bot.get_cog("Activity")
                if act_cog:
                    try:
                        from cogs.activity import VCAnalyticsView
                        async with message.channel.typing():
                            card_file = await act_cog.generate_vc_card_file(message.guild)
                            view = VCAnalyticsView(act_cog, message.guild)
                            await message.reply(file=card_file, view=view, mention_author=False)
                    except Exception as e:
                        print(f"Error rendering vc lb prefix card: {e}")
                return
            elif sub in ("rich", "eco", "economy", "money", "coins", "bal", "bank", "wealth"):
                eco_cog = self.bot.get_cog("Economy")
                if eco_cog:
                    try:
                        ctx = await self.bot.get_context(message)
                        await eco_cog.prefix_ecolb(ctx)
                    except Exception as e:
                        print(f"Error rendering economy lb: {e}")
                return
            else:
                act_cog = self.bot.get_cog("Activity")
                if act_cog:
                    try:
                        from cogs.activity import ActivityLeaderboardView
                        async with message.channel.typing():
                            view = ActivityLeaderboardView(act_cog, message.guild, current_tf="lifetime", current_page=1)
                            card_file = await act_cog.generate_leaderboard_card_file(message.guild, "lifetime", page=1)
                            await message.reply(file=card_file, view=view, mention_author=False)
                    except Exception as e:
                        print(f"Error rendering activity lb prefix card: {e}")
                return

        if cmd_name in ("m", "stats", "mystats", "act", "activity", "chart", "graph"):
            target_user = await self._resolve_target_member(message, parts)
            act_cog = self.bot.get_cog("Activity")
            if act_cog:
                try:
                    async with message.channel.typing():
                        card_file = await act_cog.generate_member_card_file(message.guild, target_user, viewer=message.author)
                        await message.reply(file=card_file, mention_author=False)
                except Exception as e:
                    print(f"Error rendering member activity chart: {e}")
            return

        if cmd_name in ("vc", "voice", "voiceactivity", "vcs"):
            act_cog = self.bot.get_cog("Activity")
            if act_cog:
                try:
                    async with message.channel.typing():
                        target_vc = None
                        if message.channel_mentions:
                            for ch in message.channel_mentions:
                                if isinstance(ch, discord.VoiceChannel):
                                    target_vc = ch
                                    break
                        if not target_vc and len(parts) > 1:
                            arg = parts[1].strip("#")
                            if arg.isdigit():
                                target_vc = message.guild.get_channel(int(arg))
                            if not target_vc:
                                target_vc = discord.utils.find(
                                    lambda c: isinstance(c, discord.VoiceChannel) and c.name.lower() == arg.lower(),
                                    message.guild.voice_channels,
                                )

                        from cogs.activity import VCAnalyticsView
                        card_file = await act_cog.generate_vc_card_file(message.guild, target_channel=target_vc)
                        view = VCAnalyticsView(act_cog, message.guild, target_channel_id=target_vc.id if target_vc else None)
                        await message.reply(file=card_file, view=view, mention_author=False)
                except Exception as e:
                    print(f"Error rendering vc prefix card: {e}")

    async def _resolve_target_member(self, message: discord.Message, parts: list):
        target_user = None
        if message.mentions:
            for m in message.mentions:
                if not m.bot:
                    target_user = m
                    break
        if not target_user and len(parts) > 1 and parts[1].isdigit():
            uid = int(parts[1])
            target_user = message.guild.get_member(uid)
            if not target_user:
                try:
                    target_user = await message.guild.fetch_member(uid)
                except Exception:
                    target_user = None
        return target_user or message.author


async def setup(bot):
    await bot.add_cog(PrefixRouter(bot))
