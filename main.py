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


@bot.event
async def on_ready():
    print(f'System online: {bot.user.name} is connected to Discord!')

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
