import re
import discord

def replace_plain_emojis(text: str, bot=None, guild_id=None, guild=None) -> str:
    """
    Scans text for plain :emoji_name: patterns and resolves them to full Discord
    custom emoji format (<:name:id> or <a:name:id>), prioritizing the current guild's emojis.
    Leaves standard unicode emojis and already-formatted <a?:name:id> untouched.
    """
    if not text:
        return text

    emojis = []
    if guild and hasattr(guild, 'emojis'):
        emojis.extend(guild.emojis)
    elif guild_id and bot:
        try:
            target_g = bot.get_guild(int(guild_id))
            if target_g:
                emojis.extend(target_g.emojis)
        except Exception:
            pass

    if bot and hasattr(bot, 'emojis'):
        for e in bot.emojis:
            if e not in emojis:
                emojis.append(e)

    emoji_dict = {e.name.lower(): str(e) for e in emojis if getattr(e, 'available', True)}
    # Also include Friday's uploaded Application Emojis as fallback (from hot-reloaded cache)
    _reload_app_emojis_if_needed()
    for _k, _v in (_APP_EMOJI_CACHE.get("app_emojis") or {}).items():
        emoji_dict.setdefault(_k.lower(), _v)
    if not emoji_dict:
        return text
    pattern = re.compile(r'(<a?:[a-zA-Z0-9_]+:\d+>)|:([a-zA-Z0-9_]+):')

    def repl(m):
        if m.group(1):
            return m.group(1)
        name = m.group(2).lower()
        if name in emoji_dict:
            return emoji_dict[name]
        return m.group(0)

    return pattern.sub(repl, text)


def resolve_single_emoji(emoji_str: str, bot=None, guild_id=None, guild=None):
    """
    Resolves an emoji string into a valid Discord emoji parameter:
    - If custom emoji string (<a?:name:id>), returns discord.PartialEmoji.from_str()
    - If :name: string, resolves from available emojis to discord.PartialEmoji
    - If unicode emoji (e.g. 💬, 🎁, 🛡️, 🔒), returns the unicode str
    - Returns None if empty or invalid
    """
    if not emoji_str:
        return None
    emoji_str = str(emoji_str).strip()
    if not emoji_str:
        return None

    # 1. Custom emoji syntax <a:name:id> or <:name:id>
    if re.match(r'^<a?:[a-zA-Z0-9_]+:[0-9]+>$', emoji_str):
        try:
            return discord.PartialEmoji.from_str(emoji_str)
        except Exception:
            return None

    # 2. Colon syntax :name:
    colon_match = re.match(r'^:([a-zA-Z0-9_]+):$', emoji_str)
    if colon_match:
        name = colon_match.group(1).lower()
        emojis = []
        if guild:
            emojis.extend(guild.emojis)
        elif guild_id and bot:
            try:
                g = bot.get_guild(int(guild_id))
                if g: emojis.extend(g.emojis)
            except Exception:
                pass
        if bot and hasattr(bot, 'emojis'):
            for e in bot.emojis:
                if e not in emojis: emojis.append(e)

        for e in emojis:
            if getattr(e, 'available', True) and e.name.lower() == name:
                return discord.PartialEmoji(name=e.name, id=e.id, animated=bool(e.animated))
        return None

    # 3. Unicode emoji
    return emoji_str


def parse_btn(text: str, bot=None, guild_id=None, guild=None):
    """
    Robustly parses button configuration text into (label, emoji).
    Handles:
    - '<a:dil_flyheart:1558131409028124872> General Support'
    - '💬 General Support:dil_flyheart:' (strips default unicode emoji, places custom emoji at front)
    - ':pkd_marooo: Giveaway Claim'
    - '💬 General Support'
    - 'General Support'
    Returns:
    (clean_label: str, emoji_obj: discord.PartialEmoji | str | None)
    """
    if not text:
        return "Support", None

    raw = str(text).strip()

    custom_match = re.search(r'(<a?:[a-zA-Z0-9_]+:[0-9]+>)', raw)
    colon_match = re.search(r':([a-zA-Z0-9_]+):', raw)

    emoji_raw = None
    cleaned = raw

    if custom_match:
        emoji_raw = custom_match.group(1)
        cleaned = cleaned.replace(emoji_raw, '').strip()
    elif colon_match:
        emoji_raw = f":{colon_match.group(1)}:"
        cleaned = cleaned.replace(emoji_raw, '').strip()

    # If a custom emoji was detected, strip any leftover leading/trailing standard unicode emojis
    if emoji_raw:
        cleaned = re.sub(r'^[^\w\s\d<:]{1,4}\s*', '', cleaned).strip()
        cleaned = re.sub(r'\s*[^\w\s\d<:]{1,4}$', '', cleaned).strip()
    else:
        # Check if text starts with a unicode emoji
        leading_unicode = re.search(r'^([^\w\s\d<:]{1,4})\s*', cleaned)
        if leading_unicode:
            emoji_raw = leading_unicode.group(1).strip()
            cleaned = cleaned[leading_unicode.end():].strip()
        else:
            # Check if text ends with a unicode emoji
            trailing_unicode = re.search(r'\s*([^\w\s\d<:]{1,4})$', cleaned)
            if trailing_unicode:
                emoji_raw = trailing_unicode.group(1).strip()
                cleaned = cleaned[:trailing_unicode.start()].strip()

    # Remove any leftover colons or orphan text
    cleaned = re.sub(r':([a-zA-Z0-9_]+):', '', cleaned).strip()
    label = cleaned if cleaned else "Support"

    # Resolve the raw emoji string into a discord PartialEmoji or unicode string
    resolved_emoji = resolve_single_emoji(emoji_raw, bot=bot, guild_id=guild_id, guild=guild)

    return label, resolved_emoji


def clean_embed_title(title: str) -> str:
    """
    Strips leading markdown heading indicators (#, ##, ###, -#) from embed titles
    since Discord's embed title field does not support markdown headers and displays
    the literal character instead. Also normalizes whitespace.
    """
    if not title:
        return ""
    cleaned = re.sub(r'^\s*(?:#+|-#)\s*', '', str(title)).strip()
    return cleaned


def normalize_discord_markdown(text: str) -> str:
    """
    Ensures markdown headings and subtext have a space after the symbol
    so Discord's client parses them as actual headers/subtext rather than literal text.
    E.g. '#Heading' -> '# Heading', '-#Subtext' -> '-# Subtext'.
    """
    if not text:
        return text
    lines = str(text).replace('\r\n', '\n').replace('\r', '\n').split('\n')
    out = []
    for line in lines:
        line = re.sub(r'^(#{1,3})([^\s#].*)$', r'\1 \2', line)
        line = re.sub(r'^(-#)([^\s].*)$', r'\1 \2', line)
        out.append(line)
    return '\n'.join(out)


def format_embed_description(desc: str, target_width: int = 50) -> str:
    """
    Formats embed description so long unbroken lines are cleanly wrapped at word boundaries,
    preventing Discord desktop client from stretching the embed awkwardly wide.
    Preserves markdown headers, quotes (╰, >), bullets, and indentation.
    """
    if not desc:
        return desc
    lines = str(desc).replace('\r\n', '\n').replace('\r', '\n').split('\n')
    formatted = []
    for line in lines:
        stripped = line.strip()
        if not stripped or len(stripped) <= target_width or stripped.startswith('```'):
            formatted.append(line)
            continue

        prefix = ''
        m = re.match(r'^([╰>\-•*]\s*)', stripped)
        if m:
            prefix = m.group(1)
            stripped = stripped[len(prefix):].strip()

        words = stripped.split(' ')
        indent = '  ' if prefix else ''
        cur = prefix
        for w in words:
            if not w:
                continue
            test_line = (cur + ' ' + w) if (cur and cur.strip() and not cur.endswith(' ') and cur != indent) else (cur + w)
            if len(test_line) > target_width and cur.strip() != prefix.strip():
                formatted.append(cur)
                cur = indent + w
            else:
                cur = test_line
        if cur:
            formatted.append(cur)
    return '\n'.join(formatted)


# ─────────────────────────────────────────────────────────────────────────────
# Centralized Application Emoji Auto-Replacer (powered by data/app_emojis.json)
# ─────────────────────────────────────────────────────────────────────────────
import json
import os

_APP_EMOJIS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "app_emojis.json")
_APP_EMOJI_CACHE = {
    "mtime_ns": -1,
    "unicode_to_tag": {},
    "regex": None,
    "hook_installed": False,
}


def _reload_app_emojis_if_needed():
    """Loads (or hot-reloads on file change) data/app_emojis.json into a single compiled regex."""
    try:
        st = os.stat(_APP_EMOJIS_PATH)
    except OSError:
        return
    if st.st_mtime_ns == _APP_EMOJI_CACHE["mtime_ns"]:
        return
    try:
        with open(_APP_EMOJIS_PATH, "r", encoding="utf-8") as f:
            raw = json.load(f)
        emojis = raw.get("emojis", {}) or {}
        unicode_map = raw.get("unicode_map", {}) or {}
        keep_unicode = {str(x).replace("\ufe0f", "") for x in (raw.get("keep_unicode") or [])}

        resolved = {}
        for uni, name in unicode_map.items():
            base = str(uni).replace("\ufe0f", "")
            if not base or base in keep_unicode:
                continue
            tag = emojis.get(name)
            if tag:
                resolved[base] = tag

        if resolved:
            # Sort longest keys first so ZWJ / multi-codepoint emojis match before single-char parts
            alts = []
            for k in sorted(resolved.keys(), key=len, reverse=True):
                alts.append(re.escape(k) + r"\ufe0f?")
            # Skip already-formatted custom emojis and inline/fenced code blocks
            pattern_str = r"(<a?:[a-zA-Z0-9_]+:\d+>|```[\s\S]*?```|`[^`\n]*`)|(" + "|".join(alts) + r")"
            _APP_EMOJI_CACHE["regex"] = re.compile(pattern_str)
        else:
            _APP_EMOJI_CACHE["regex"] = None

        _APP_EMOJI_CACHE["app_emojis"] = emojis
        _APP_EMOJI_CACHE["unicode_to_tag"] = resolved
        _APP_EMOJI_CACHE["mtime_ns"] = st.st_mtime_ns
    except Exception as e:
        print(f"[AppEmojis] Failed loading {_APP_EMOJIS_PATH}: {e}")


def apply_custom_emojis(text: str) -> str:
    """Replaces mapped Unicode emojis in outgoing Discord text with Friday's Application Emojis."""
    if not text or not isinstance(text, str):
        return text
    _reload_app_emojis_if_needed()
    rx = _APP_EMOJI_CACHE["regex"]
    mapping = _APP_EMOJI_CACHE["unicode_to_tag"]
    if not rx or not mapping:
        return text

    def _repl(m):
        if m.group(1) is not None:
            return m.group(1)
        key = m.group(2).replace("\ufe0f", "")
        return mapping.get(key, m.group(0))

    return rx.sub(_repl, text)


def _convert_partial_emoji(emoji_obj):
    """Converts a mapped Unicode emoji on a Button/SelectOption into a discord.PartialEmoji."""
    if emoji_obj is None:
        return None
    _reload_app_emojis_if_needed()
    mapping = _APP_EMOJI_CACHE["unicode_to_tag"]
    if not mapping:
        return emoji_obj
    if isinstance(emoji_obj, discord.PartialEmoji):
        if emoji_obj.id is not None:
            return emoji_obj
        raw_name = (emoji_obj.name or "").replace("\ufe0f", "")
        tag = mapping.get(raw_name)
    elif isinstance(emoji_obj, str):
        tag = mapping.get(emoji_obj.replace("\ufe0f", ""))
    else:
        return emoji_obj
    if not tag:
        return emoji_obj
    try:
        return discord.PartialEmoji.from_str(tag)
    except Exception:
        return emoji_obj


def transform_embed_emojis(embed):
    """Replaces mapped Unicode emojis in renderable embed fields (never footer/author text)."""
    if not isinstance(embed, discord.Embed):
        return embed
    try:
        if embed.title:
            embed.title = apply_custom_emojis(embed.title)
        if embed.description:
            embed.description = apply_custom_emojis(embed.description)
        fields = getattr(embed, "_fields", None)
        if fields:
            for field in fields:
                if field.get("name"):
                    field["name"] = apply_custom_emojis(field["name"])
                if field.get("value"):
                    field["value"] = apply_custom_emojis(field["value"])
    except Exception:
        pass
    return embed


def transform_view_emojis(view):
    """Converts mapped Unicode emojis on Button and SelectOption items inside a View."""
    if not isinstance(view, discord.ui.View):
        return view
    try:
        for item in view.children:
            if isinstance(item, discord.ui.Button) and item.emoji is not None:
                new_e = _convert_partial_emoji(item.emoji)
                if new_e is not item.emoji:
                    item.emoji = new_e
            elif isinstance(item, discord.ui.Select) and getattr(item, "options", None):
                for opt in item.options:
                    if opt.emoji is not None:
                        new_e = _convert_partial_emoji(opt.emoji)
                        if new_e is not opt.emoji:
                            opt.emoji = new_e
    except Exception:
        pass
    return view


def _transform_outgoing_payload(args, kwargs):
    """Transforms content, embed, embeds, and view inside outgoing Discord send/edit calls."""
    new_args = list(args)
    if new_args and isinstance(new_args[0], str):
        new_args[0] = apply_custom_emojis(new_args[0])
    if "content" in kwargs and isinstance(kwargs["content"], str):
        kwargs["content"] = apply_custom_emojis(kwargs["content"])
    if "embed" in kwargs and kwargs["embed"] is not None:
        transform_embed_emojis(kwargs["embed"])
    if "embeds" in kwargs and kwargs["embeds"]:
        for em in kwargs["embeds"]:
            transform_embed_emojis(em)
    if "view" in kwargs and kwargs["view"] is not None:
        transform_view_emojis(kwargs["view"])
    return tuple(new_args), kwargs


def install_app_emoji_hook():
    """
    Installs a lightweight wrapper on Discord's send/edit methods so ALL cogs automatically
    render Friday's uploaded Application Emojis without editing 28 separate cog files.
    Skips footers, author names, button labels, code blocks, and console logs safely.
    """
    if _APP_EMOJI_CACHE["hook_installed"]:
        return
    _reload_app_emojis_if_needed()

    def _wrap_async(cls, method_name: str, has_content_arg: bool = True):
        orig = getattr(cls, method_name, None)
        if orig is None or getattr(orig, "_friday_emoji_wrapped", False):
            return

        async def _wrapped(self, *args, **kwargs):
            try:
                if has_content_arg:
                    args, kwargs = _transform_outgoing_payload(args, kwargs)
                else:
                    _, kwargs = _transform_outgoing_payload((), kwargs)
            except Exception:
                pass
            return await orig(self, *args, **kwargs)

        _wrapped._friday_emoji_wrapped = True
        setattr(cls, method_name, _wrapped)

    _wrap_async(discord.abc.Messageable, "send", has_content_arg=True)
    _wrap_async(discord.Message, "reply", has_content_arg=True)
    _wrap_async(discord.Message, "edit", has_content_arg=False)
    _wrap_async(discord.PartialMessage, "edit", has_content_arg=False)
    _wrap_async(discord.InteractionResponse, "send_message", has_content_arg=True)
    _wrap_async(discord.InteractionResponse, "edit_message", has_content_arg=False)
    _wrap_async(discord.Interaction, "edit_original_response", has_content_arg=False)
    _wrap_async(discord.Webhook, "send", has_content_arg=True)
    _wrap_async(discord.Webhook, "edit_message", has_content_arg=False)

    _APP_EMOJI_CACHE["hook_installed"] = True
    print(f"[AppEmojis] Auto-replacer active with {len(_APP_EMOJI_CACHE['unicode_to_tag'])} mapped emojis.")



