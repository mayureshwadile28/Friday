import discord
from discord.ext import commands
from discord import app_commands
import re
from database import db

class AntiAbuse(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    anti_abuse_group = app_commands.Group(name="anti_abuse", description="Manage server word filter and whitelists", default_permissions=discord.Permissions(manage_messages=True))

    def _can_manage_abuse(self, interaction: discord.Interaction) -> bool:
        if not interaction.guild:
            return False
        return bool(
            interaction.user.id == interaction.guild.owner_id
            or interaction.user.guild_permissions.manage_messages
            or interaction.user.guild_permissions.administrator
        )

    @anti_abuse_group.command(name="add", description="Add bad words to the filter, separated by commas.")
    async def anti_abuse_add(self, interaction: discord.Interaction, words: str):
        if not self._can_manage_abuse(interaction):
            return await interaction.response.send_message("❌ You need **Manage Messages** inside a server to manage the word filter.", ephemeral=True)
        gid = str(interaction.guild.id)
        if gid not in db.banned_words:
            db.banned_words[gid] = []
            
        new_words = [w.strip().lower() for w in words.split(',') if w.strip()]
        db.banned_words[gid].extend(new_words)
        db.banned_words[gid] = list(set(db.banned_words[gid])) 
        db.save_data()
        
        embed = discord.Embed(
            title="✔ Filter Updated",
            description=f"Successfully added `{', '.join(new_words)}` to the word filter.",
            color=0x2b2d31
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @anti_abuse_group.command(name="remove", description="Remove a specific word from the filter.")
    async def anti_abuse_remove(self, interaction: discord.Interaction, word: str):
        if not self._can_manage_abuse(interaction):
            return await interaction.response.send_message("❌ You need **Manage Messages** inside a server to manage the word filter.", ephemeral=True)
        gid = str(interaction.guild.id)
        if gid not in db.banned_words or not db.banned_words[gid]:
            embed = discord.Embed(
                title="ℹ Filter Empty",
                description="The word filter is currently empty.",
                color=0x2b2d31
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        target_word = word.strip().lower()
        
        if target_word in db.banned_words[gid]:
            db.banned_words[gid].remove(target_word)
            db.save_data()
            embed = discord.Embed(
                title="✔ Filter Updated",
                description=f"Successfully removed `{target_word}` from the word filter.",
                color=0x2b2d31
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
        else:
            embed = discord.Embed(
                title="✖ Word Not Found",
                description=f"The word `{target_word}` is not currently in the filter.",
                color=0x2b2d31
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)

    @anti_abuse_group.command(name="list", description="View all currently banned words in the server's filter.")
    async def anti_abuse_list(self, interaction: discord.Interaction):
        if not self._can_manage_abuse(interaction):
            return await interaction.response.send_message("❌ You need **Manage Messages** inside a server to view the word filter.", ephemeral=True)
        gid = str(interaction.guild.id)
        word_list = db.banned_words.get(gid, [])
        
        if not word_list:
            embed = discord.Embed(
                title="ℹ Filter Empty",
                description="The anti-abuse filter is currently empty.",
                color=0x2b2d31
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
            
        words_formatted = ", ".join(f"`{w}`" for w in word_list)
        if len(words_formatted) > 4090:
            words_formatted = words_formatted[:4087] + "..."
        embed = discord.Embed(title="✔ Anti-Abuse Word List", description=words_formatted, color=0x2b2d31)
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @anti_abuse_group.command(name="whitelist_add", description="Make a user IMMUNE to the word filter.")
    async def anti_abuse_whitelist_add(self, interaction: discord.Interaction, user: discord.Member):
        if not self._can_manage_abuse(interaction):
            return await interaction.response.send_message("❌ You need **Manage Messages** inside a server to update the whitelist.", ephemeral=True)
        gid = str(interaction.guild.id)
        if gid not in db.abuse_whitelist:
            db.abuse_whitelist[gid] = []
            
        if user.id not in db.abuse_whitelist[gid]:
            db.abuse_whitelist[gid].append(user.id)
            db.save_data()
            embed = discord.Embed(
                title="✔ Whitelist Updated",
                description=f"{user.mention} is now immune to the Anti-Abuse word filter.",
                color=0x2b2d31
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
        else:
            embed = discord.Embed(
                title="ℹ Already Immune",
                description=f"{user.mention} is already immune.",
                color=0x2b2d31
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)

    @anti_abuse_group.command(name="whitelist_remove", description="Remove a user's immunity to the word filter.")
    async def anti_abuse_whitelist_remove(self, interaction: discord.Interaction, user: discord.Member):
        if not self._can_manage_abuse(interaction):
            return await interaction.response.send_message("❌ You need **Manage Messages** inside a server to update the whitelist.", ephemeral=True)
        gid = str(interaction.guild.id)
        wl_list = db.abuse_whitelist.get(gid, [])
        matches = [x for x in wl_list if str(x) == str(user.id)]
        if matches:
            db.abuse_whitelist[gid] = [x for x in wl_list if str(x) != str(user.id)]
            db.save_data()
            embed = discord.Embed(
                title="✔ Whitelist Updated",
                description=f"{user.mention} is no longer immune to the word filter.",
                color=0x2b2d31
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
        else:
            embed = discord.Embed(
                title="✖ Not Whitelisted",
                description=f"{user.mention} was not on the whitelist.",
                color=0x2b2d31
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)

    def is_immune(self, message: discord.Message) -> bool:
        """Determines if the message author is immune to anti-abuse message deletion and warnings."""
        if not message.guild or not message.author:
            return True
        if message.author.bot:
            return True

        # 1. Server Owner & Bot are ALWAYS immune
        if message.author.id == message.guild.owner_id or message.author.id == self.bot.user.id:
            return True

        gid = str(message.guild.id)
        uid_str = str(message.author.id)

        # Anti-Abuse Dedicated Whitelist & Main Whitelist
        abuse_wl = db.abuse_whitelist.get(gid, []) or db.abuse_whitelist.get(int(gid) if gid.isdigit() else 0, [])
        main_wl = db.whitelist.get(gid, []) or db.whitelist.get(int(gid) if gid.isdigit() else 0, [])
        wl_set = {str(x) for x in abuse_wl} | {str(x) for x in main_wl}

        if uid_str in wl_set:
            return True

        # Check role whitelist
        if isinstance(message.author, discord.Member):
            for role in message.author.roles:
                if str(role.id) in wl_set:
                    return True

        # Note: Administrators and higher roles are NOT automatically immune to anti-abuse word filters.
        return False

    @commands.Cog.listener()
    async def on_message(self, message):
        if self.is_immune(message):
            return

        gid = str(message.guild.id)
        word_list = db.banned_words.get(gid, [])
        content_lower = re.sub(r"[\u200b-\u200f\u2060\ufeff]", "", (message.content or "")).lower()
        
        triggered_word = None
        for word in word_list:
            w = str(word or "").strip().lower()
            if not w:
                continue
            lb = r"\b" if w[0].isalnum() else ""
            rb = r"\b" if w[-1].isalnum() else ""
            if re.search(f"{lb}{re.escape(w)}{rb}", content_lower):
                triggered_word = w
                break
        
        if triggered_word:
            deleted = False
            try:
                await message.delete()
                deleted = True
            except (discord.NotFound, discord.Forbidden):
                pass
            except Exception:
                pass
            
            try:
                resp_tpl = db.custom_responses.get(gid, {}).get("abuse_warning_msg", "⚠️ {member}, that word is not allowed here.")
                warn_text = resp_tpl.replace("{member}", message.author.mention)
                if not deleted:
                    warn_text += " *(⚠️ Warning: Could not delete message due to channel permissions)*"
                warning = await message.channel.send(warn_text)
                await warning.delete(delay=5)
            except Exception:
                pass
                
            try:
                log_id = db.server_logs.get(gid, {}).get("audit-abuse")
                if log_id:
                    log_channel = self.bot.get_channel(log_id)
                    if log_channel:
                        embed = discord.Embed(title="🤬 Abuse Word Detected", color=discord.Color.orange() if deleted else discord.Color.red())
                        embed.add_field(name="Author", value=message.author.mention, inline=True)
                        embed.add_field(name="Channel", value=message.channel.mention, inline=True)
                        embed.add_field(name="Status", value="✅ Deleted" if deleted else "⚠️ Not Deleted (Permission Denied)", inline=True)
                        embed.add_field(name="Trigger Word", value=f"`{triggered_word}`", inline=False)
                        embed.add_field(name="Full Message", value=(message.content[:1021] + "...") if len(message.content) > 1024 else (message.content or "*No text*"), inline=False)
                        embed.set_footer(text=f"Detected on {discord.utils.utcnow().strftime('%B %d, %Y at %I:%M %p UTC')}")
                        await log_channel.send(embed=embed)
            except Exception:
                pass

    @commands.Cog.listener()
    async def on_message_edit(self, before, after):
        if self.is_immune(after):
            return

        gid = str(after.guild.id)
        word_list = db.banned_words.get(gid, [])
        content_lower = re.sub(r"[\u200b-\u200f\u2060\ufeff]", "", (after.content or "")).lower()
        
        triggered_word = None
        for word in word_list:
            w = str(word or "").strip().lower()
            if not w:
                continue
            lb = r"\b" if w[0].isalnum() else ""
            rb = r"\b" if w[-1].isalnum() else ""
            if re.search(f"{lb}{re.escape(w)}{rb}", content_lower):
                triggered_word = w
                break
        
        if triggered_word:
            deleted = False
            try:
                await after.delete()
                deleted = True
            except (discord.NotFound, discord.Forbidden):
                pass
            except Exception:
                pass
            
            try:
                resp_tpl = db.custom_responses.get(gid, {}).get("abuse_edit_warning_msg", "⚠️ {member}, you cannot edit your message to include a banned word.")
                warn_text = resp_tpl.replace("{member}", after.author.mention)
                if not deleted:
                    warn_text += " *(⚠️ Warning: Could not delete message due to channel permissions)*"
                warning = await after.channel.send(warn_text)
                await warning.delete(delay=5)
            except Exception:
                pass
                
            try:
                log_id = db.server_logs.get(gid, {}).get("audit-abuse")
                if log_id:
                    log_channel = self.bot.get_channel(log_id)
                    if log_channel:
                        embed = discord.Embed(title="🤬 Edited Abuse Word Detected", color=discord.Color.orange() if deleted else discord.Color.red())
                        embed.add_field(name="Author", value=after.author.mention, inline=True)
                        embed.add_field(name="Channel", value=after.channel.mention, inline=True)
                        embed.add_field(name="Status", value="✅ Deleted" if deleted else "⚠️ Not Deleted (Permission Denied)", inline=True)
                        embed.add_field(name="Trigger Word", value=f"`{triggered_word}`", inline=False)
                        embed.add_field(name="Old Message", value=((before.content[:1021] + "...") if len(before.content) > 1024 else before.content) if before.content else "*No text*", inline=False)
                        embed.add_field(name="New Message", value=(after.content[:1021] + "...") if len(after.content) > 1024 else (after.content or "*No text*"), inline=False)
                        embed.set_footer(text=f"Detected on {discord.utils.utcnow().strftime('%B %d, %Y at %I:%M %p UTC')}")
                        await log_channel.send(embed=embed)
            except Exception:
                pass

async def setup(bot):
    await bot.add_cog(AntiAbuse(bot))
