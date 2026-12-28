import discord
from discord.ext import commands
import os, sys
from dotenv import load_dotenv

# Ensure unbuffered / line-buffered output so journalctl and logs appear immediately
try:
    sys.stdout.reconfigure(line_buffering=True, encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(line_buffering=True, encoding='utf-8', errors='replace')
except Exception:
    pass

# Ensure safe UTF-8 output and 1ms high-precision timer on Windows
if sys.platform == "win32":
    try:
        import ctypes
        ctypes.windll.winmm.timeBeginPeriod(1)
    except Exception:
        pass

# Ensure user-installed site-packages and local environments are visible to systemd service environment
import glob
for site_candidate in [
    os.path.expanduser("~/.local/lib/python3.12/site-packages"),
    os.path.expanduser("~/.local/lib/python3/site-packages"),
    "/home/maywa554785/.local/lib/python3.12/site-packages",
    "/home/maywa554785/.local/lib/python3/dist-packages",
    "/usr/local/lib/python3.12/dist-packages",
    "/usr/local/lib/python3.12/site-packages",
    *glob.glob("/home/*/.local/lib/python3*/site-packages")
]:
    if os.path.exists(site_candidate) and site_candidate not in sys.path:
        sys.path.insert(0, site_candidate)

# Fast dependency presence check (find_spec takes <5ms vs importing yt_dlp/edge_tts which took 30s+)
import importlib.util
for import_name, pkg_name in [("easy_pil", "easy-pil"), ("yt_dlp", "yt-dlp"), ("PIL", "Pillow"), ("pyjokes", "pyjokes"), ("chat_exporter", "chat-exporter"), ("edge_tts", "edge-tts>=7.3.1")]:
    if importlib.util.find_spec(import_name) is None:
        import subprocess
        print(f"📦 Auto-installing missing dependency '{pkg_name}'...")
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", pkg_name, "--break-system-packages"], timeout=60)
            print(f"✅ Successfully installed '{pkg_name}'!")
        except Exception:
            try:
                subprocess.check_call([sys.executable, "-m", "pip", "install", pkg_name], timeout=60)
                print(f"✅ Successfully installed '{pkg_name}'!")
            except Exception as e:
                print(f"⚠️ Failed to auto-install {pkg_name}: {e}")

load_dotenv()
TOKEN = os.getenv('DISCORD_TOKEN')

# Optional yt-dlp upgrade (disabled by default so restarts are instant and never hang on low-RAM VMs).
# Set AUTO_UPDATE_YTDLP=1 in .env to enable, or update manually via: venv/bin/pip install -U yt-dlp
if os.environ.get("AUTO_UPDATE_YTDLP") == "1":
    try:
        import subprocess
        subprocess.run([sys.executable, "-m", "pip", "install", "-U", "yt-dlp"], check=False, timeout=45)
    except Exception as e:
        print(f"⚠️ Skipped yt-dlp auto-update: {e}")

from database import db
from emoji_utils import install_app_emoji_hook

# Automatically swap mapped Unicode emojis in outgoing Discord messages/embeds/buttons
# for Friday's uploaded Application Emojis (configured in data/app_emojis.json).
install_app_emoji_hook()

def get_prefix(bot_instance, message: discord.Message):
    """
    Dynamically resolves the server's configured command prefix.
    If a guild configured '.', Friday responds to '.', not hardcoded '!'.
    Also allows bot mention as prefix.
    """
    if not message.guild:
        return commands.when_mentioned_or("!")(bot_instance, message)
    gid = str(message.guild.id)
    custom_p = getattr(db, "custom_prefixes", {}).get(gid, "!") or "!"
    return commands.when_mentioned_or(custom_p)(bot_instance, message)

intents = discord.Intents.default()
intents.message_content = True
intents.members = True 
intents.presences = True
intents.moderation = True
intents.voice_states = True

bot = commands.Bot(command_prefix=get_prefix, intents=intents)
bot.remove_command('help')

def configure_command_dm_restrictions(tree):
    """
    Restricts all commands to guilds except /avatar and /vip.
    Setting guild_only=True sends dm_permission: False in Discord's API sync payload,
    which instructs Discord clients to completely hide them in Direct Messages.
    """
    for cmd in tree.get_commands():
        if cmd.name in ("avatar", "vip"):
            cmd.guild_only = False
        else:
            try:
                cmd.guild_only = True
            except Exception:
                pass

@bot.tree.interaction_check
async def dm_interaction_guard(interaction: discord.Interaction) -> bool:
    """Blocks any server commands from executing in Direct Messages (only avatar/vip allowed)."""
    if interaction.guild is None:
        cmd_name = interaction.command.name if interaction.command else ""
        if cmd_name not in ("avatar", "vip"):
            if not interaction.response.is_done():
                await interaction.response.send_message(
                    "🔒 This command is only available inside servers, not in Direct Messages.",
                    ephemeral=True
                )
            return False
    return True

async def setup_hook():
    """
    Runs BEFORE the bot connects to Discord. This is the correct place to load
    cogs and register persistent views — Discord guarantees that persistent view
    handlers are ready before any interaction events arrive, so buttons never
    show 'Friday didn't respond in time' after a restart.
    """
    # Auto-sync root music.py into cogs/music.py if user dropped it into root folder
    root_music = os.path.join(os.path.dirname(__file__), "music.py")
    cog_music = os.path.join(os.path.dirname(__file__), "cogs", "music.py")
    if os.path.exists(root_music) and os.path.exists(cog_music):
        try:
            import shutil
            if os.path.getmtime(root_music) > os.path.getmtime(cog_music):
                shutil.copy2(root_music, cog_music)
                print("\U0001f504 Auto-synced updated music.py from root into cogs/music.py!")
        except Exception:
            pass

    # Load all cogs BEFORE bot connects so persistent views are ready for interactions
    cogs_list = [
        "cogs.moderation",
        "cogs.prefix_router",
        "cogs.security",
        "cogs.anti_abuse",
        "cogs.leveling",
        "cogs.reaction_roles",
        "cogs.expressions",
        "cogs.privacy",
        "cogs.utility",
        "cogs.announcements",
        "cogs.tickets",
        "cogs.media",
        "cogs.music",
        "cogs.afk",
        "cogs.welcomer",
        "cogs.ai_chat",
        "cogs.temp_voice",
        "cogs.backup",
        "cogs.giveaways",
        "cogs.birthdays",
        "cogs.applications",
        "cogs.activity",
        "cogs.invite_tracker",
        "cogs.booster_perks",
        "cogs.court",
        "cogs.tictactoe",
        "cogs.ludo",
        "cogs.economy",
        "cogs.tts",
        "cogs.daily_greetings",
        "cogs.live_monitor"
    ]
    for cog in cogs_list:
        try:
            await bot.load_extension(cog)
            print(f"Loaded {cog}")
        except Exception as e:
            print(f"Failed to load {cog}: {e}")


# Wire setup_hook AFTER defining it so the assignment is valid.
# setup_hook runs before the first READY, so persistent views are always ready.
bot.setup_hook = setup_hook


import asyncio
import json
import signal
import time

RESTART_NOTICE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "restart_notice.json")
_RESTART_WARN_EMOJI = "<a:fr_warn:1585976161035354253>"
_RESTART_TOOLS_EMOJI = "<:fr_tools:1585991690592976958>"
_RESTART_OK_EMOJI = "<a:fr_check_ok:1585975987219341414>"
_RESTART_COLOR = discord.Color(0xF2C9B2)


def _group_guilds_by_owner(bot_ref):
    grouped = {}
    for g in list(getattr(bot_ref, "guilds", []) or []):
        oid = getattr(g, "owner_id", None)
        if not oid:
            continue
        bucket = grouped.setdefault(int(oid), {"owner": getattr(g, "owner", None), "guilds": []})
        if bucket["owner"] is None and getattr(g, "owner", None) is not None:
            bucket["owner"] = g.owner
        bucket["guilds"].append(g.name)
    return grouped


async def _notify_owners_restarting(bot_ref):
    """DMs every unique server owner (once per owner) when Friday shuts down for restart."""
    if getattr(bot_ref, "_restart_notified", False):
        return
    bot_ref._restart_notified = True
    grouped = _group_guilds_by_owner(bot_ref)
    if not grouped:
        return

    now_ts = time.time()
    sent_records = []

    async def _send_one(oid: int, info: dict):
        owner = info["owner"] or bot_ref.get_user(oid)
        if owner is None:
            try:
                owner = await bot_ref.fetch_user(oid)
            except Exception:
                return
        names_list = ", ".join(f"**{n}**" for n in info["guilds"][:8])
        if len(info["guilds"]) > 8:
            names_list += f" (+{len(info['guilds']) - 8} more)"
        emb = discord.Embed(
            title=f"{_RESTART_WARN_EMOJI} Friday Is Restarting",
            description=(
                f"{_RESTART_TOOLS_EMOJI} Friday is restarting for a quick update or maintenance.\n\n"
                f"• **Affected Server(s):** {names_list}\n"
                f"• **Status:** Temporarily offline — please watch your server until she reconnects!"
            ),
            color=_RESTART_COLOR,
            timestamp=discord.utils.utcnow(),
        )
        emb.set_footer(text="Friday • Restart Notification (auto-updates when back online)")
        try:
            msg = await owner.send(embed=emb)
            sent_records.append({
                "owner_id": oid,
                "channel_id": msg.channel.id,
                "message_id": msg.id,
                "guilds": info["guilds"][:8],
                "total_guilds": len(info["guilds"]),
                "ts": now_ts,
            })
        except (discord.Forbidden, discord.HTTPException):
            pass

    try:
        await asyncio.wait_for(
            asyncio.gather(*(_send_one(oid, info) for oid, info in grouped.items()), return_exceptions=True),
            timeout=6.0,
        )
    except asyncio.TimeoutError:
        pass

    if sent_records:
        try:
            os.makedirs(os.path.dirname(RESTART_NOTICE_PATH), exist_ok=True)
            with open(RESTART_NOTICE_PATH, "w", encoding="utf-8") as f:
                json.dump(sent_records, f)
            print(f"📢 [Restart Notice] Notified {len(sent_records)} unique server owner(s) before shutdown.")
        except Exception as e:
            print(f"⚠️ [Restart Notice] Could not save state: {e}")


async def _mark_restart_complete(bot_ref):
    """Edits the restart DM in-place to confirm Friday is back online (zero double-DM spam)."""
    if not os.path.exists(RESTART_NOTICE_PATH):
        return
    try:
        with open(RESTART_NOTICE_PATH, "r", encoding="utf-8") as f:
            records = json.load(f)
    except Exception:
        records = []
    try:
        os.remove(RESTART_NOTICE_PATH)
    except Exception:
        pass

    now_ts = time.time()
    async def _edit_one(rec: dict):
        if now_ts - float(rec.get("ts", 0)) > 600:
            return
        ch_id = rec.get("channel_id")
        msg_id = rec.get("message_id")
        if not ch_id or not msg_id:
            return
        downtime = max(1, int(now_ts - float(rec.get("ts", now_ts))))
        guilds_list = rec.get("guilds") or []
        names_list = ", ".join(f"**{n}**" for n in guilds_list) or "your server"
        total = int(rec.get("total_guilds", len(guilds_list)))
        if total > len(guilds_list):
            names_list += f" (+{total - len(guilds_list)} more)"
        emb = discord.Embed(
            title=f"{_RESTART_OK_EMOJI} Friday Is Back Online",
            description=(
                f"All security protections and commands are active again!\n\n"
                f"• **Server(s):** {names_list}\n"
                f"• **Downtime:** `~{downtime}s`"
            ),
            color=discord.Color.from_rgb(16, 185, 129),
            timestamp=discord.utils.utcnow(),
        )
        emb.set_footer(text="Friday • Online & Protecting")
        try:
            ch = bot_ref.get_channel(int(ch_id)) or await bot_ref.fetch_channel(int(ch_id))
            msg = await ch.fetch_message(int(msg_id))
            await msg.edit(embed=emb)
        except Exception:
            pass

    if records:
        try:
            await asyncio.wait_for(
                asyncio.gather(*(_edit_one(r) for r in records), return_exceptions=True),
                timeout=8.0,
            )
            print(f"✅ [Restart Notice] Updated {len(records)} owner DM(s) to Back Online.")
        except Exception:
            pass


def _install_restart_signal_handlers(bot_ref):
    """Installs SIGTERM/SIGINT handlers (Linux systemd) to notify owners before bot.close()."""
    if getattr(bot_ref, "_restart_hooks_installed", False):
        return
    bot_ref._restart_hooks_installed = True
    loop = asyncio.get_running_loop()

    async def _graceful_shutdown(sig_name: str):
        print(f"🛑 Received {sig_name} — notifying server owners before restart...")
        try:
            await _notify_owners_restarting(bot_ref)
        except Exception as e:
            print(f"⚠️ [Restart Notice] Shutdown notify error: {e}")
        await bot_ref.close()

    for sig in (signal.SIGTERM, signal.SIGINT):
        try:
            loop.add_signal_handler(sig, lambda s=sig: asyncio.create_task(_graceful_shutdown(s.name)))
        except (NotImplementedError, RuntimeError):
            pass


@bot.event
async def on_ready():
    print(f'System online: {bot.user.name} is connected to Discord!')

    # Install systemd SIGTERM/SIGINT restart DM hooks and update any previous restart DMs to Online
    _install_restart_signal_handlers(bot)
    asyncio.create_task(_mark_restart_complete(bot))

    # Clean online presence (removes streaming card from profile)
    try:
        await bot.change_presence(status=discord.Status.online, activity=None)
    except Exception as e:
        print(f"Presence warning: {e}")

    # Auto-sync security audit channels across all connected guilds on startup/restart
    sec_cog = bot.get_cog("Security")
    if sec_cog:
        for g in bot.guilds:
            try:
                cnt = await sec_cog.auto_sync_security_channels(g)
                print(f"\U0001f6e1\ufe0f Auto-synced {cnt} security channels in '{g.name}'")
            except Exception as e:
                print(f"\u26a0\ufe0f Security sync warning for '{g.name}': {e}")

    # Sync commands globally and clear any duplicate guild-scoped overrides
    if not getattr(bot, "_commands_synced", False):
        try:
            configure_command_dm_restrictions(bot.tree)
            for g in bot.guilds:
                try:
                    bot.tree.clear_commands(guild=g)
                    await bot.tree.sync(guild=g)
                except Exception as ge:
                    print(f"\u26a0\ufe0f Guild cleanup note for '{g.name}': {ge}")
            synced_global = await bot.tree.sync()
            bot._commands_synced = True
            print(f"\u2705 One clean list: {len(synced_global)} global slash commands registered across {len(bot.guilds)} guilds (guild duplicates cleared).")
        except Exception as e:
            print(f"Global sync warning: {e}")

@bot.command(name="sync")
async def force_sync_commands(ctx: commands.Context):
    """Admin command to force-sync slash commands cleanly without duplicates."""
    # Check permissions with clear error response instead of silent drop
    is_admin = False
    if ctx.guild and ctx.author.id == ctx.guild.owner_id:
        is_admin = True
    elif await bot.is_owner(ctx.author):
        is_admin = True
    elif getattr(ctx.author, "guild_permissions", None) and (ctx.author.guild_permissions.administrator or ctx.author.guild_permissions.manage_guild):
        is_admin = True

    if not is_admin:
        return await ctx.send("❌ You need **Administrator** or **Server Owner** permissions to sync slash commands.")

    msg = await ctx.send("⏳ Registering and syncing all slash commands cleanly without duplicates...")
    try:
        # If cogs.economy somehow wasn't loaded, dynamically load it now
        if not bot.get_cog("Economy"):
            try:
                await bot.load_extension("cogs.economy")
                print("⚡ Dynamically loaded cogs.economy during sync command.")
            except Exception as ce:
                print(f"⚠️ Error loading cogs.economy: {ce}")
                await ctx.send(f"⚠️ Note on `cogs.economy`: `{ce}`")

        if not bot.get_cog("TTS"):
            try:
                await bot.load_extension("cogs.tts")
                print("⚡ Dynamically loaded cogs.tts during sync command.")
            except Exception as te:
                print(f"⚠️ Error loading cogs.tts: {te}")
                await ctx.send(f"⚠️ Note on `cogs.tts`: `{te}`")

        configure_command_dm_restrictions(bot.tree)
        bot.tree.clear_commands(guild=ctx.guild)
        await bot.tree.sync(guild=ctx.guild)
        synced = await bot.tree.sync()
        
        eco_cmds = [c.name for c in synced if c.name in ("balance", "wallet", "work", "daily", "shop", "buy", "rob", "pay", "deposit", "withdraw", "coinflip")]
        tts_synced = any(c.name == "tts" for c in synced)
        tts_line = f"🔊 **TTS commands online:** `/tts` (enable, disable, join, leave, voice, skip, status)\n" if tts_synced else "⚠️ **TTS command not loaded** (check edge-tts dependency)\n"
        await msg.edit(content=(
            f"✅ **{len(synced)} slash commands** synced cleanly without duplicates!\n"
            f"🪙 **Economy commands online ({len(eco_cmds)}):** `/{'`, `/'.join(eco_cmds[:8])}`...\n"
            f"{tts_line}"
            f"⚡ *All commands are live! If not visible in your slash menu, press `Ctrl + R` in Discord to refresh your client.*"
        ))
    except Exception as e:
        await msg.edit(content=f"❌ Failed to sync slash commands: `{e}`")

@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.CommandNotFound):
        return
    print(f"⚠️ Command error on '{getattr(ctx.message, 'content', '')}': {error}")

import threading

def run_dashboard(bot_instance_ref):
    import sys
    sys.path.append(os.path.join(os.path.dirname(__file__), 'dashboard'))
    try:
        from dashboard.app import app, set_bot_instance
        set_bot_instance(bot_instance_ref)
        port = int(os.environ.get("PORT") or os.environ.get("SERVER_PORT") or 5000)
        print(f"\n🤖 Friday Dashboard running on port {port} (http://0.0.0.0:{port})\n")
        import logging
        app.run(host="0.0.0.0", port=port, use_reloader=False)
    except Exception as e:
        import traceback
        print(f"\n❌ [Dashboard Error] Failed to start web dashboard: {e}\n")
        traceback.print_exc()

if __name__ == "__main__":
    if TOKEN:
        dashboard_thread = threading.Thread(target=run_dashboard, args=(bot,), daemon=True)
        dashboard_thread.start()
        bot.run(TOKEN)
    else:
        print("ERROR: DISCORD_TOKEN missing in .env")
