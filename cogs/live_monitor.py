"""
Passive Live Console & Analytics collector cog.
Runs strictly AFTER Discord events occur using O(1) RAM ring-buffer writes
(zero disk I/O, zero REST calls, zero slowdown to Anti-Nuke).
"""

import discord
from discord.ext import commands
import live_monitor


class LiveMonitorCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_ready(self):
        for g in getattr(self.bot, "guilds", []):
            live_monitor.log_event(
                g.id, "system",
                "Friday online & monitoring",
                f"Connected with {g.member_count or len(g.members)} members · Anti-Nuke ready",
                level="ok", actor="Friday"
            )
            vc_humans = sum(
                sum(1 for m in getattr(vc, "members", []) if not getattr(m, "bot", False))
                for vc in getattr(g, "voice_channels", [])
            )
            live_monitor.record_vc_count(g.id, vc_humans)

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if not message.guild or getattr(message.author, "bot", False):
            return
        ch_name = getattr(message.channel, "name", "")
        live_monitor.record_message(message.guild.id, ch_name)

    @commands.Cog.listener()
    async def on_command(self, ctx: commands.Context):
        if not ctx.guild:
            return
        cmd_name = f".{ctx.command.qualified_name}" if ctx.command else ".unknown"
        ch_name = getattr(ctx.channel, "name", "dm")
        actor = f"{ctx.author.display_name} ({ctx.author.id})"
        live_monitor.record_command(ctx.guild.id, cmd_name)
        live_monitor.log_event(
            ctx.guild.id, "command",
            f"Command used: {cmd_name}",
            f"by {ctx.author.name} in #{ch_name}",
            level="info", actor=actor
        )

    @commands.Cog.listener()
    async def on_command_error(self, ctx: commands.Context, error: Exception):
        if not getattr(ctx, "guild", None):
            return
        if isinstance(error, (commands.CommandNotFound, commands.CheckFailure)):
            return
        cmd_name = f".{ctx.command.qualified_name}" if ctx.command else ".unknown"
        live_monitor.log_event(
            ctx.guild.id, "error",
            f"Prefix error: {cmd_name}",
            f"{type(error).__name__}: {str(error)[:160]}",
            level="warn", actor=getattr(ctx.author, "name", "")
        )

    @commands.Cog.listener()
    async def on_app_command_completion(self, interaction: discord.Interaction, command):
        if not interaction.guild:
            return
        cmd_name = f"/{getattr(command, 'qualified_name', 'unknown')}"
        ch_name = getattr(interaction.channel, "name", "channel")
        actor = f"{interaction.user.name} ({interaction.user.id})"
        cat = "giveaway" if "giveaway" in cmd_name.lower() else "command"
        live_monitor.record_command(interaction.guild.id, cmd_name)
        live_monitor.log_event(
            interaction.guild.id, cat,
            f"Slash command: {cmd_name}",
            f"by {interaction.user.name} in #{ch_name}",
            level="info", actor=actor
        )

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        if not member.guild:
            return
        is_bot = bool(getattr(member, "bot", False))
        live_monitor.record_join(member.guild.id, is_bot=is_bot)
        live_monitor.log_event(
            member.guild.id, "member",
            f"{'Bot' if is_bot else 'Member'} joined: {member.name}",
            f"ID: {member.id} · Total: {member.guild.member_count}",
            level="warn" if is_bot else "ok", actor=member.name
        )

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member):
        if not member.guild:
            return
        live_monitor.record_leave(member.guild.id)
        live_monitor.log_event(
            member.guild.id, "member",
            f"{'Bot' if getattr(member, 'bot', False) else 'Member'} left/removed: {member.name}",
            f"ID: {member.id} · Total: {member.guild.member_count}",
            level="info", actor=member.name
        )

    @commands.Cog.listener()
    async def on_guild_role_create(self, role: discord.Role):
        if not role.guild:
            return
        live_monitor.log_event(
            role.guild.id, "role",
            f"Role created: @{role.name}",
            f"ID: {role.id}{' (managed)' if role.managed else ''}",
            level="info"
        )

    @commands.Cog.listener()
    async def on_guild_role_delete(self, role: discord.Role):
        if not role.guild:
            return
        live_monitor.log_event(
            role.guild.id, "role",
            f"Role deleted: @{role.name}",
            f"ID: {role.id}",
            level="warn"
        )

    @commands.Cog.listener()
    async def on_guild_channel_create(self, channel):
        if not getattr(channel, "guild", None):
            return
        live_monitor.log_event(
            channel.guild.id, "channel",
            f"Channel created: #{channel.name}",
            f"ID: {channel.id}",
            level="info"
        )

    @commands.Cog.listener()
    async def on_guild_channel_delete(self, channel):
        if not getattr(channel, "guild", None):
            return
        live_monitor.log_event(
            channel.guild.id, "channel",
            f"Channel deleted: #{channel.name}",
            f"ID: {channel.id}",
            level="warn"
        )

    @commands.Cog.listener()
    async def on_voice_state_update(self, member: discord.Member, before: discord.VoiceState, after: discord.VoiceState):
        if not member.guild or before.channel == after.channel:
            return
        vc_humans = sum(
            sum(1 for m in getattr(vc, "members", []) if not getattr(m, "bot", False))
            for vc in getattr(member.guild, "voice_channels", [])
        )
        live_monitor.record_vc_count(member.guild.id, vc_humans)


async def setup(bot):
    await bot.add_cog(LiveMonitorCog(bot))
