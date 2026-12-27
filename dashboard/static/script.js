// Friday Dashboard Client Script







let currentGuildId = null;







let currentGuildIcon = null;







let cachedGiveawayConfig = null;















function populateChannelDropdown(selectEl, channels, selectedVal, defaultLabel) {







    if (!selectEl) return;







    const curVal = String(selectedVal !== undefined && selectedVal !== null && selectedVal !== "" ? selectedVal : (selectEl.value || "")).trim();







    let html = `<option value="">${defaultLabel}</option>`;







    let matchedId = null;















    if (curVal) {







        // 1. Exact ID match







        const exact = (channels || []).find(c => String(c.id) === curVal);







        if (exact) {







            matchedId = String(exact.id);







        } else if (curVal.length >= 14) {







            // 2. Fuzzy prefix match (first 14 digits) to auto-heal precision-loss rounded IDs







            const prefix = curVal.slice(0, 14);







            const fuzzy = (channels || []).find(c => String(c.id).startsWith(prefix));







            if (fuzzy) {







                matchedId = String(fuzzy.id);







            }







        }







    }















    (channels || []).forEach(c => {







        const isSel = matchedId ? (String(c.id) === matchedId) : (curVal && String(c.id) === curVal);







        html += `<option value="${c.id}" ${isSel ? 'selected' : ''}># ${escapeHtml(c.name)}</option>`;







    });















    if (curVal && !matchedId && !(channels || []).some(c => String(c.id) === curVal)) {







        html += `<option value="${curVal}" selected># channel (${curVal})</option>`;







    }







    selectEl.innerHTML = html;







    if (matchedId) {







        selectEl.value = matchedId;







    } else if (curVal) {







        selectEl.value = curVal;







    }







}







let currentGuildMembers = [];







let currentGuildChannels = [];







let currentGuildRoles = [];







let currentGuildCategories = [];







let currentServerEmojis = [];







let currentEmojiTab = 'all';







let emojiSearchQuery = '';







let emojiSelectCallback = null;







let rrMappings = []; // Array of { id, emoji, roleId }







let rrMappingCounter = 0;







let currentBotAvatar = null;







let currentBotName = "Friday";







let currentRrColor = "#2dd4bf";







let currentRrShowThumbnail = false;
let currentRrThumbnailMode = 'none';







let currentRrFooterText = "React below to claim your roles!";















// Announcement state







let currentAnnColor = "#2dd4bf";







let currentAnnShowThumbnail = true;
let currentAnnAvatarMode = "friday";







let currentAnnFooterText = "Friday Broadcast System • Official Notification";







let currentAnnPing = "none";







let currentAnnFormat = "embed";







let configuredAnnChannelId = null;















const STANDARD_EMOJI_LIBRARY = [







    // Support, Tickets, Help & Server Infrastructure (Ticket King style)







    { char: '🍵', name: 'tea green matcha drink cafe support' },







    { char: '🎫', name: 'ticket pass entry support help' },







    { char: '🎟️', name: 'tickets admission cinema pass' },







    { char: '🎪', name: 'circus tent event carnival festival' },







    { char: '🐰', name: 'rabbit bunny animal cute giveaway' },







    { char: '🌺', name: 'flower hibiscus promo partnership beauty' },







    { char: '🎴', name: 'cards flower support game hanafuda' },







    { char: '📜', name: 'scroll report rule rules paper document' },







    { char: '📌', name: 'pin notice pushpin bookmark' },







    { char: '📍', name: 'pin location round point' },







    { char: '🔔', name: 'bell notification alert chime' },







    { char: '🔕', name: 'bell muted silence quiet off' },







    { char: '📢', name: 'megaphone announcement broadcast speaker' },







    { char: '📣', name: 'cheering megaphone alert shout news' },







    { char: '💬', name: 'chat comment speech message discussion' },







    { char: '💭', name: 'thought bubble think idea' },







    { char: '📩', name: 'envelope incoming mail ticket inbox' },







    { char: '✉️', name: 'envelope mail letter email direct' },







    { char: '📦', name: 'package box delivery parcel claim' },







    { char: '🎁', name: 'gift present giveaway reward win bonus' },







    { char: '🏷️', name: 'label tag promo discount sale' },







    { char: '💡', name: 'lightbulb idea tip advice guide' },







    { char: '🛠️', name: 'tools hammer wrench config admin setup' },







    { char: '🔧', name: 'wrench repair fix settings support' },







    { char: '⚙️', name: 'gear settings cog control engine' },







    { char: '⚖️', name: 'scales justice rules law report balance' },







    { char: '🚨', name: 'police siren emergency alert report warning' },







    { char: '👮', name: 'officer mod staff police admin' },







    { char: '🤝', name: 'handshake partnership deal promo affiliate' },







    { char: '💼', name: 'briefcase work corporate promo business job' },







    { char: '💰', name: 'money bag cash coin claim prize reward' },







    { char: '💎', name: 'gem diamond premium boost vip luxury' },







    { char: '👑', name: 'crown king vip owner royal gold' },







    { char: '🛡️', name: 'shield security protect antinuke guard' },







    { char: '🔒', name: 'lock private secure closed secret' },







    { char: '🔓', name: 'unlock public unprivate open access' },







    { char: '🔑', name: 'key access login password code' },







    { char: '⭐', name: 'star favorite rank level gold top' },







    { char: '🌟', name: 'glowing star sparkle bright shine' },







    { char: '✨', name: 'sparkles magic beauty aesthetic shine' },







    { char: '🏆', name: 'trophy champion win level top winner first' },







    { char: '🥇', name: 'first medal gold winner champion' },







    { char: '🥈', name: 'second medal silver rank runner' },







    { char: '🥉', name: 'third medal bronze rank' },







    { char: '🎉', name: 'party popper celebrate celebration cheer' },







    { char: '🎊', name: 'confetti ball celebration party fiesta' },







    { char: '🔥', name: 'fire hot trending lit flame' },







    { char: '⚡', name: 'lightning bolt zap energy fast power' },







    { char: '🚀', name: 'rocket boost fast launch speed ship' },







    { char: '🎯', name: 'target bullseye goal objective aim' },







    { char: '💯', name: 'hundred percent perfect score stamp' },







    { char: '✅', name: 'check mark tick success verified approve' },







    { char: '✔️', name: 'check mark light approve ok done' },







    { char: '❌', name: 'cross mark red no cancel decline error' },







    { char: '⛔', name: 'no entry stop denied forbidden reject' },







    { char: '🚫', name: 'prohibited ban block stop disallowed' },







    { char: '⚠️', name: 'warning danger caution notice alert' },







    { char: 'ℹ️', name: 'info information guide manual details' },







    { char: '❓', name: 'question mark help faq inquiry ask' },







    { char: '❗', name: 'exclamation mark alert urgent attention' },















    // Cute Animals & Aesthetics







    { char: '🐶', name: 'dog puppy animal cute pet doggo shiba' },







    { char: '🐕', name: 'dog shiba inu pet animal' },







    { char: '🐱', name: 'cat kitten animal cute pet meow' },







    { char: '🦊', name: 'fox animal cute orange kit' },







    { char: '🐻', name: 'bear teddy animal cute fluffy' },







    { char: '🐼', name: 'panda animal cute bamboo bear' },







    { char: '🐨', name: 'koala animal cute bear' },







    { char: '🐯', name: 'tiger animal cute rawr' },







    { char: '🦁', name: 'lion animal king mane' },







    { char: '🦄', name: 'unicorn magic fantasy aesthetic horn' },







    { char: '🦋', name: 'butterfly beauty wings aesthetic blue' },







    { char: '🌸', name: 'cherry blossom flower aesthetic pink sakura' },







    { char: '🌹', name: 'rose red flower love aesthetic' },







    { char: '🌻', name: 'sunflower happy summer yellow flower' },







    { char: '🍀', name: 'four leaf clover luck lucky green' },







    { char: '🐾', name: 'paw prints pet animal cat dog paws' },















    // Gaming, Media & Fun







    { char: '🎮', name: 'gamepad gaming play game console controller' },







    { char: '👾', name: 'alien monster retro arcade space invader' },







    { char: '🕹️', name: 'joystick arcade gaming retro stick' },







    { char: '🎲', name: 'dice random chance game roll' },







    { char: '🎵', name: 'musical note music song sound tune' },







    { char: '🎶', name: 'notes musical music audio melodic' },







    { char: '🎧', name: 'headphones listen audio sound track' },















    // Hearts & Expressions







    { char: '❤️', name: 'heart red love passion' },







    { char: '💖', name: 'sparkling heart love cute shine' },







    { char: '💜', name: 'purple heart love aesthetic violet' },







    { char: '💙', name: 'blue heart love trust ocean' },







    { char: '🖤', name: 'black heart dark aesthetic emo' },







    { char: '🤍', name: 'white heart pure aesthetic angel' },







    { char: '💕', name: 'two hearts love cute floating' },







    { char: '🥰', name: 'smiling face with hearts love cute adore' },







    { char: '😍', name: 'heart eyes love enamored romantic' },







    { char: '😎', name: 'cool sunglasses chill rad awesome' },







    { char: '🫡', name: 'salute respect yes sir captain roger' },







    { char: '🥳', name: 'party face celebrate happy blow horn' },







    { char: '🤩', name: 'star eyes excited amazed wow' },







    { char: '😊', name: 'smiling happy blush gentle warm' },







    { char: '🥺', name: 'pleading face puppy eyes cute please' },







    { char: '😭', name: 'loudly crying tears sobbing sad bawling' },







    { char: '😂', name: 'joy tears laughing lol rofl funny haha' },







    { char: '🤣', name: 'rofl rolling on the floor laughing hilarious' },







    { char: '💀', name: 'skull dead lol dying rip' },







    { char: '👀', name: 'eyes looking watching inspect observe see' },







    { char: '💪', name: 'flex bicep strong power workout gym' },







    { char: '👏', name: 'clapping hands applause bravo praise' },







    { char: '🙌', name: 'raising hands praise celebration hooray' },







    { char: '👍', name: 'thumbs up like agree ok positive' },







    { char: '👎', name: 'thumbs down dislike disagree negative' },







    { char: '☕', name: 'coffee hot drink morning relax cup' },







    { char: '🧋', name: 'boba bubble tea drink cute straw milk' },







    { char: '🍰', name: 'cake sweet dessert birthday treat' }







];















const POPULAR_STANDARD_EMOJIS = STANDARD_EMOJI_LIBRARY.map(e => e.char);















// DOM References







const guildDropdown = document.getElementById('guildDropdown');







const guildHeader = document.getElementById('guildHeader');







const guildList = document.getElementById('guildList');







const guildNameDisplay = document.getElementById('guildNameDisplay');







const guildIconSmall = document.getElementById('guildIconSmall');







const emptyState = document.getElementById('emptyState');







const tabs = document.querySelectorAll('.nav-item');







const tabContents = document.querySelectorAll('.tab-content, .content-section');







const breadcrumbCurrent = document.getElementById('breadcrumbCurrent');







const toast = document.getElementById('toast');







const toastMessage = document.getElementById('toastMessage');















// Emoji Picker Elements







const emojiPickerBtn = document.getElementById('emojiPickerBtn');







const emojiPopover = document.getElementById('emojiPopover');







const emojiSearchInput = document.getElementById('emojiSearchInput');







const serverEmojiGrid = document.getElementById('serverEmojiGrid');







const emojiCountBadge = document.getElementById('emojiCountBadge');







const emojiFilterSummary = document.getElementById('emojiFilterSummary');















// Tab Titles Map for Breadcrumb







const tabTitles = {







    'liveConsoleSection': 'Live Console & Analytics',
    'antinukeSection': 'Anti-Nuke Protection',







    'privacySection': 'Channel & Category Privacy',







    'antiabuseSection': 'Anti-Abuse Filter',







    'levelingSection': 'Leveling System',







    'reactionRolesSection': 'Reaction Roles',







    'announcementsSection': 'Announcements Dispatcher',
    'dailyGreetingsSection': 'Daily Greetings & Summary',
    'mediaChannelsSection': 'Media Channels & Upload Alerts',







    'ticketsSection': 'Ticket System Setup',
    'applicationsSection': 'Staff Applications Studio',







    'responsesSection': 'Custom Bot Responses',







    'automationsSection': 'Auto-React & Auto-Responder',







    'welcomeSection': 'Welcome & Farewell',
    'firstWelcomeSection': 'Welcome & Farewell',







    'afkSection': 'AFK System & Pings',







    'tempVoiceSection': 'Temporary Voice Channels (Join-to-Create)',
    'ttsSection': 'Voice Text-to-Speech (TTS)',







    'backupSection': 'Server Backups & Disaster Recovery',







    'specialInvitesSection': 'Special VIP Invites & DM Persona',







    'giveawaysSection': 'Giveaways Studio & Hub',
    'birthdaysSection': 'Birthday Studio & Tracker',
    'inviteTrackerSection': 'Invite Tracker & Analytics',
    'boosterSection': 'Server Booster Perks & Celebration Cards',
    'economySection': 'Economy & Marketplace'







};















// ───────────────────── Bot Profile & Avatar Sync ─────────────────────







async function loadBotProfile() {







    try {







        const resp = await fetch('/api/bot/profile');







        const data = await resp.json();







        if (data.avatar) {







            currentBotAvatar = data.avatar;







            updateBotAvatars(data.avatar);







        }







        if (data.name) {







            currentBotName = data.name;







            document.querySelectorAll('.bot-name, .discord-bot-name').forEach(el => {







                el.textContent = data.name;







            });







        }







    } catch (e) { }







}















function updateBotAvatars(avatarUrl) {







    if (!avatarUrl) return;







    const sidebarAvatars = document.querySelectorAll('.bot-avatar');







    sidebarAvatars.forEach(el => {







        el.innerHTML = `<img src="${avatarUrl}" alt="${currentBotName}">`;







    });







    const discordAvatars = document.querySelectorAll('.discord-avatar');







    discordAvatars.forEach(el => {







        el.innerHTML = `<img src="${avatarUrl}" alt="${currentBotName}">`;







    });







}















// ───────────────────── Initialization ─────────────────────







document.addEventListener('DOMContentLoaded', () => {







    loadBotProfile();







    loadGuilds();







    setupEventListeners();







    initCustomSelects();







    initAllRichEmojiEditors();







    setupBackupEvents();







    setupSpecialInvitesEvents();







    setupGiveawayEvents();
    setupBirthdayEvents();
    setupAnnouncementScheduling();







});















function setupEventListeners() {























    







    // Dropdown toggle







    guildHeader.addEventListener('click', () => guildDropdown.classList.toggle('open'));







    document.addEventListener('click', (e) => {







        if (!guildDropdown.contains(e.target)) guildDropdown.classList.remove('open');







    });















    // Tab Navigation







    tabs.forEach(tab => {







        tab.addEventListener('click', (e) => {







            e.preventDefault();







            if (!currentGuildId) return showToast('⚠️ Select a server first!');















            tabs.forEach(t => t.classList.remove('active'));







            tabContents.forEach(c => c.style.display = 'none');















            tab.classList.add('active');







            const targetId = tab.dataset.tab;







            try { localStorage.setItem('friday_active_tab', targetId); } catch (e) {}







            const target = document.getElementById(targetId);







            if (target) {







                target.style.display = 'block';







                if (breadcrumbCurrent && tabTitles[targetId]) {







                    breadcrumbCurrent.textContent = tabTitles[targetId];







                }







            }







            const topSaveBtn = document.getElementById('topSaveSecurityBtn');







            if (topSaveBtn) {







                topSaveBtn.style.display = targetId === 'antinukeSection' ? 'inline-flex' : 'none';







            }







            loadDataForActiveTab();







        });







    });















    // Sync Button







    document.querySelectorAll('.syncBtn').forEach(btn => {







        btn.addEventListener('click', () => {







            const icon = btn.querySelector('svg');







            if (icon) {







                icon.style.transform = 'rotate(180deg)';







                icon.style.transition = 'transform 0.4s ease';







            }







            Promise.all([loadBotProfile(), loadCoreData()]).then(() => {







                loadDataForActiveTab();







                showToast("🔄 State & Profile synchronized with Friday!");







                setTimeout(() => {







                    if (icon) {







                        icon.style.transform = 'rotate(0deg)';







                        icon.style.transition = 'none';







                    }







                }, 400);







            });







        });







    });















    // Anti-Nuke Handlers







    const antinukeTgl = document.getElementById('antinukeToggle');







    if (antinukeTgl) antinukeTgl.addEventListener('change', toggleAntinuke);







    







    const saveLimitsBtn = document.getElementById('saveLimitsBtn');







    if (saveLimitsBtn) saveLimitsBtn.addEventListener('click', saveLimits);















    // Capture active selection on any editor before button clicks cause blur







    document.addEventListener('mousedown', (e) => {







        const btn = e.target.closest('.resp-emoji-btn, .emoji-picker-btn, .resp-var-badge, .btn-emoji-trigger, .rr-emoji-preview-btn, .var-chip, .resp-channel-picker-btn, [id$="EmojiBtn"], [id$="ChannelPickerBtn"]');







        if (!btn) return;







        let targetId = btn.getAttribute('data-target');







        if (!targetId && btn.id) {







            if (btn.id === 'rrTitleEmojiBtn') targetId = 'rrTitleInput';







            else if (btn.id === 'rrDescEmojiBtn') targetId = 'rrDescInput';







            else if (btn.id === 'rrFooterEmojiBtn') targetId = 'rrFooterInput';







            else if (btn.id === 'annTitleEmojiBtn') targetId = 'annTitleInput';







            else if (btn.id === 'annContentEmojiBtn') targetId = 'annContentInput';







            else if (btn.id === 'annFooterEmojiBtn') targetId = 'annFooterInput';







            else if (btn.id === 'ticketTitleEmojiBtn') targetId = 'ticketTitleInput';







            else if (btn.id === 'ticketDescEmojiBtn') targetId = 'ticketDescInput';







            else if (btn.id === 'emojiPickerBtn') targetId = 'levelMessageInput';







                        else if (btn.id === 'welcomeTitleEmojiBtn') targetId = 'welcomeTitleInput';
            else if (btn.id === 'welcomeMsgEmojiBtn' || btn.id === 'welcomeChannelPickerBtn') targetId = 'welcomeMsgInput';
            else if (btn.id === 'farewellTitleEmojiBtn') targetId = 'farewellTitleInput';
            else if (btn.id === 'farewellMsgEmojiBtn' || btn.id === 'farewellChannelPickerBtn') targetId = 'farewellMsgInput';
            else if (btn.id === 'firstWelcomeTitleEmojiBtn') targetId = 'firstWelcomeTitleInput';







            else if (btn.id === 'firstWelcomeMsgEmojiBtn' || btn.id === 'firstWelcomeChannelPickerBtn') targetId = 'firstWelcomeMsgInput';







            else if (btn.id === 'autoRespEmojiBtn') targetId = 'autoRespEmojiInput';







            else if (btn.id === 'autoReactEmojiBtn') targetId = 'autoReactEmojiInput';







            else if (btn.id === 'vipDirectDmEmojiBtn') targetId = 'vipDirectDmContent';







            else if (btn.id === 'vipInviteEmojiBtn') targetId = 'vipInviteMsgContent';







            else if (btn.id === 'gwPrizeEmojiBtn') targetId = 'gwPrizeInput';







            else if (btn.id === 'gwDescEmojiBtn') targetId = 'gwDescInput';







            else if (btn.id.startsWith('ticketBtn') && btn.id.endsWith('EmojiBtn')) {







                const num = btn.id.replace('ticketBtn', '').replace('EmojiBtn', '');







                targetId = 'ticketBtn' + num;







            } else if (btn.id.startsWith('rrEmojiBtn_')) {







                const rowId = btn.id.replace('rrEmojiBtn_', '');







                targetId = 'rrEmojiInput_' + rowId;







            }







        }







        if (!targetId && btn.closest('#announcementsSection')) {







            targetId = 'annContentInput';







        }







        if (targetId) {







            const richEl = document.getElementById(targetId + '_rich');







            if (richEl) {







                const sel = window.getSelection();







                if (sel && sel.rangeCount && richEl.contains(sel.anchorNode)) {







                    richEl._savedRange = sel.getRangeAt(0).cloneRange();







                    const off = getCaretCharacterOffset(richEl);







                    if (off !== null) richEl._savedOffset = off;







                }







            }







            const input = document.getElementById(targetId);







            if (input && typeof input.selectionStart === 'number') {







                input._savedCaret = { start: input.selectionStart, end: input.selectionEnd };







            }







        }







    }, true);















    document.addEventListener('selectionchange', () => {







        const active = document.activeElement;







        if (active && (active.tagName === 'INPUT' || active.tagName === 'TEXTAREA') && typeof active.selectionStart === 'number') {







            active._savedCaret = { start: active.selectionStart, end: active.selectionEnd };







        }







    });















    // Custom Responses Event Listeners (Emoji picker & variable inserters)







    document.querySelectorAll('.resp-var-badge').forEach(badge => {







        badge.addEventListener('click', (e) => {







            e.preventDefault();







            e.stopPropagation();







            const targetId = badge.getAttribute('data-target');







            const varText = badge.getAttribute('data-var') || badge.textContent;







            const richEl = document.getElementById(targetId + '_rich');







            if (richEl) {







                insertEmojiOrTextIntoRichEditor(richEl, varText);







                return;







            }







            const input = document.getElementById(targetId);







            if (!input) return;







            const start = (input._savedCaret && typeof input._savedCaret.start === 'number') ? input._savedCaret.start : (input.selectionStart ?? input.value.length);







            const end = (input._savedCaret && typeof input._savedCaret.end === 'number') ? input._savedCaret.end : (input.selectionEnd ?? input.value.length);







            input.value = input.value.substring(0, start) + varText + input.value.substring(end);







            input.focus();







            const newPos = start + varText.length;







            input.selectionStart = input.selectionEnd = newPos;







            input._savedCaret = { start: newPos, end: newPos };







            input.dispatchEvent(new Event('input', { bubbles: true }));







        });







    });















    document.querySelectorAll('.resp-emoji-btn, .emoji-picker-btn[data-target]').forEach(btn => {







        btn.addEventListener('click', (e) => {







            e.preventDefault();







            e.stopPropagation();







            const targetId = btn.getAttribute('data-target');







            const richEl = document.getElementById(targetId + '_rich');







            if (richEl) {







                // Ensure range is saved before opening popover







                const sel = window.getSelection();







                if (sel && sel.rangeCount && richEl.contains(sel.anchorNode)) {







                    richEl._savedRange = sel.getRangeAt(0).cloneRange();







                }







                openEmojiPicker(btn, (emojiVal) => {







                    if (!emojiVal) return;







                    insertEmojiOrTextIntoRichEditor(richEl, emojiVal);







                });







                return;







            }







            const input = document.getElementById(targetId);







            if (!input) return;







            // Record caret before focus moves to emoji popover







            if (typeof input.selectionStart === 'number') {







                input._savedCaret = { start: input.selectionStart, end: input.selectionEnd };







            }







            openEmojiPicker(btn, (emojiVal) => {







                if (!emojiVal) return;







                const start = (input._savedCaret && typeof input._savedCaret.start === 'number') ? input._savedCaret.start : (input.selectionStart ?? input.value.length);







                const end = (input._savedCaret && typeof input._savedCaret.end === 'number') ? input._savedCaret.end : (input.selectionEnd ?? input.value.length);







                input.value = input.value.substring(0, start) + emojiVal + ' ' + input.value.substring(end);







                input.focus();







                const newPos = start + emojiVal.length + 1;







                input.selectionStart = input.selectionEnd = newPos;







                input._savedCaret = { start: newPos, end: newPos };







                input.dispatchEvent(new Event('input', { bubbles: true }));







            });







        });







    });















    const saveRespBtn = document.getElementById('saveResponsesBtn') || document.getElementById('saveCustomResponsesBtn');







    if (saveRespBtn) {







        saveRespBtn.addEventListener('click', saveResponsesSettings);







    }















    const topSaveBtn = document.getElementById('topSaveSecurityBtn');







    if (topSaveBtn) {







        topSaveBtn.addEventListener('click', saveLimits);







    }







    







    const wlAddBtn = document.getElementById('whitelistAddBtn');







    if (wlAddBtn) wlAddBtn.addEventListener('click', () => addWhitelistUser('antinuke'));















    const raidTgl = document.getElementById('antiRaidToggle');







    if (raidTgl) {







        raidTgl.addEventListener('change', async (e) => {







            try {







                await fetch(`/api/guild/${currentGuildId}/security/antiraid`, {







                    method: 'POST',







                    headers: { 'Content-Type': 'application/json' },







                    body: JSON.stringify({ enabled: e.target.checked })







                });







                showToast(e.target.checked ? "🚨 Anti-Raid System Activated" : "⚠️ Anti-Raid System Paused");







            } catch (err) {}







        });







    }















    const spamTgl = document.getElementById('antiSpamToggle');







    if (spamTgl) {







        spamTgl.addEventListener('change', async (e) => {







            try {







                await fetch(`/api/guild/${currentGuildId}/security/antispam`, {







                    method: 'POST',







                    headers: { 'Content-Type': 'application/json' },







                    body: JSON.stringify({ enabled: e.target.checked })







                });







                showToast(e.target.checked ? "💬 Anti-Spam System Activated" : "⚠️ Anti-Spam System Paused");







            } catch (err) {}







        });







    }















    







    // Wire all 21 punishment select dropdowns to show/hide TM input dynamically







    const limitKeys = ['ban', 'kick', 'role_create', 'role_delete', 'channel_create', 'channel_delete', 'mention'];







    limitKeys.forEach(k => {







        const sel = document.getElementById(`sec_lim_${k}_pun`);







        const wrap = document.getElementById(`sec_lim_${k}_tm_wrap`);







        if (sel && wrap) {







            sel.addEventListener('change', () => {







                wrap.style.display = sel.value === 'timeout' ? 'flex' : 'none';







            });







        }







    });















    const instantKeys = [







        'bot_add', 'prune', 'dangerous_perms', 'dangerous_role_add',







        'vanity_change', 'server_rename', 'server_icon', 'role_rename',







        'channel_rename', 'emoji_delete', 'emoji_rename', 'invite_delete'







    ];







    instantKeys.forEach(k => {







        const sel = document.getElementById(`sec_inst_${k}_pun`);







        const wrap = document.getElementById(`sec_inst_${k}_tm_wrap`);







        if (sel && wrap) {







            sel.addEventListener('change', () => {







                wrap.style.display = sel.value === 'timeout' ? 'flex' : 'none';







            });







        }







    });















    const raidSel = document.getElementById('secRaidAction');







    const raidWrap = document.getElementById('sec_raid_tm_wrap');







    if (raidSel && raidWrap) {







        raidSel.addEventListener('change', () => {







            raidWrap.style.display = raidSel.value === 'timeout' ? 'flex' : 'none';







        });







    }















    const spamSel = document.getElementById('secSpamAction');







    const spamWrap = document.getElementById('sec_spam_tm_wrap');







    if (spamSel && spamWrap) {







        spamSel.addEventListener('change', () => {







            spamWrap.style.display = spamSel.value === 'timeout' ? 'flex' : 'none';







        });







    }















    // Initialize Custom Responses Emoji Buttons & Variable Badges







    initCustomResponsesControls();















    const refreshSecBtn = document.getElementById('secCreateChannelsBtn') || document.getElementById('refreshSecurityChannelsBtn');







    if (refreshSecBtn) {







        refreshSecBtn.addEventListener('click', async () => {







            if (!currentGuildId) { if (!silent) showToast("⚠️ Select a server first!"); return; }







            refreshSecBtn.disabled = true;







            const origText = refreshSecBtn.innerHTML;







            refreshSecBtn.innerHTML = `<span>⏳</span> Creating Channels...`;







            try {







                const resp = await fetch(`/api/guild/${currentGuildId}/antinuke/refresh`, { method: 'POST' });







                const data = await resp.json();







                if (data.success) {







                    showToast(`🛡️ Created ${data.created || 0} missing log channels!`);







                    await loadAntinukeSettings();







                } else {







                    showToast(`❌ Error: ${data.error || 'Failed to create channels'}`);







                }







            } catch (e) {







                showToast("❌ Network error creating security channels");







            } finally {







                refreshSecBtn.disabled = false;







                refreshSecBtn.innerHTML = origText;







            }







        });







    }















    const syncSecBtn = document.getElementById('secSyncChannelsBtn') || document.getElementById('syncSecurityChannelsBtn');







    if (syncSecBtn) {







        syncSecBtn.addEventListener('click', async () => {







            if (!currentGuildId) return showToast("⚠️ Select a server first!");







            syncSecBtn.disabled = true;







            const origText = syncSecBtn.innerHTML;







            syncSecBtn.innerHTML = `<span>⏳</span> Scanning & Linking...`;







            try {







                const resp = await fetch(`/api/guild/${currentGuildId}/antinuke/sync`, { method: 'POST' });







                const data = await resp.json();







                if (data.success) {







                    showToast(`🛡️ Security sync complete! Linked ${data.count} channels.`);







                    await loadAntinukeSettings();







                } else {







                    showToast(`❌ Error: ${data.error || 'Failed to sync'}`);







                }







            } catch (e) {







                showToast("❌ Network error syncing security channels");







            } finally {







                syncSecBtn.disabled = false;







                syncSecBtn.innerHTML = origText;







            }







        });







    }















    // Feature Whitelist Popover & Drawer Interactions







    setupFeatureWhitelistEvents();















    // Leveling Mode Segment Buttons







    document.querySelectorAll('#levelModeGroup .mode-segment-btn').forEach(btn => {







        btn.addEventListener('click', () => {







            document.querySelectorAll('#levelModeGroup .mode-segment-btn').forEach(b => b.classList.remove('active'));







            btn.classList.add('active');







            const mode = btn.dataset.mode || 'both';







            const input = document.getElementById('levelModeInput');







            if (input) input.value = mode;







            updateLevelPreview();







        });







    });















    // Leveling Handlers







    const slBtn = document.getElementById('saveLevelingBtn'); if (slBtn) slBtn.addEventListener('click', saveLeveling);







    const levelMsgInput = document.getElementById('levelMessageInput');







    if (levelMsgInput) {







        levelMsgInput.addEventListener('input', updateLevelPreview);







    }















    const levelChanSelect = document.getElementById('levelChannelSelect');







    if (levelChanSelect) {







        levelChanSelect.addEventListener('change', () => {







            const testChanSelect = document.getElementById('testChannelSelect');







            if (testChanSelect && !testChanSelect.value && levelChanSelect.value) {







                testChanSelect.value = levelChanSelect.value;







            }







        });







    }















    const sendTestMsgBtn = document.getElementById('sendTestMsgBtn');







    if (sendTestMsgBtn) {







        sendTestMsgBtn.addEventListener('click', async () => {







            const targetChannelId = document.getElementById('testChannelSelect').value || document.getElementById('levelChannelSelect').value;







            if (!targetChannelId) {







                return showToast('⚠️ Select a channel to send the test message to!');







            }







            const message = document.getElementById('levelMessageInput').value;







            if (!message.trim()) {







                return showToast('⚠️ Message template is empty!');







            }















            sendTestMsgBtn.disabled = true;







            sendTestMsgBtn.innerHTML = `<span>⏳</span> Dispatching...`;















            try {







                const resp = await fetch(`/api/guild/${currentGuildId}/leveling/test`, {







                    method: 'POST',







                    headers: { 'Content-Type': 'application/json' },







                    body: JSON.stringify({ channel: targetChannelId, message: message })







                });







                const data = await resp.json();







                if (data.success) {







                    showToast(`🚀 Test message posted in #${data.channel_name}!`);







                    const status = document.getElementById('testMsgStatus');







                    if (status) {







                        status.style.opacity = '1';







                        setTimeout(() => status.style.opacity = '0', 2500);







                    }







                } else {







                    showToast(`❌ Error: ${data.error || 'Failed to dispatch test message'}`);







                }







            } catch (err) {







                showToast(`❌ Network error dispatching test message`);







            } finally {







                sendTestMsgBtn.disabled = false;







                sendTestMsgBtn.innerHTML = `







                    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/></svg>







                    Send Test to Server







                `;







            }







        });







    }















    // Global Emoji Picker Event Listeners







    if (emojiPickerBtn && emojiPopover) {







        emojiPickerBtn.addEventListener('click', (e) => {







            e.stopPropagation();







            openEmojiPicker(emojiPickerBtn, (val) => insertVariable(val));







        });















        document.addEventListener('click', (e) => {







            if (!emojiPopover.contains(e.target) && 







                !e.target.closest('.emoji-picker-btn') && 







                !e.target.closest('.rr-emoji-preview-btn') && 







                !e.target.closest('.resp-emoji-btn') && 







                !e.target.closest('.gw-emoji-tile-btn') && 







                !e.target.closest('.btn-emoji-trigger') &&







                !e.target.closest('[id^="gwEmoji"]')) {







                closeEmojiPicker();







            }







        });















        if (emojiSearchInput) {







            emojiSearchInput.addEventListener('input', (e) => {







                emojiSearchQuery = e.target.value.toLowerCase().trim();







                renderEmojiGrid();







            });







        }















        document.querySelectorAll('.emoji-tab').forEach(tab => {







            tab.addEventListener('click', (e) => {







                document.querySelectorAll('.emoji-tab').forEach(t => t.classList.remove('active'));







                tab.classList.add('active');







                currentEmojiTab = tab.dataset.tab;







                renderEmojiGrid();







            });







        });







    }















    // Reaction Roles Event Listeners







    const rrTitleEmojiBtn = document.getElementById('rrTitleEmojiBtn');







    if (rrTitleEmojiBtn) {







        rrTitleEmojiBtn.addEventListener('click', (e) => {







            e.stopPropagation();







            openEmojiPicker(rrTitleEmojiBtn, (val) => {







                const richEl = document.getElementById('rrTitleInput_rich');







                if (richEl) {







                    insertEmojiOrTextIntoRichEditor(richEl, val);







                    return;







                }







                const titleInput = document.getElementById('rrTitleInput');







                if (titleInput) {







                    const start = titleInput.selectionStart || titleInput.value.length;







                    const end = titleInput.selectionEnd || titleInput.value.length;







                    titleInput.value = titleInput.value.substring(0, start) + val + ' ' + titleInput.value.substring(end);







                    titleInput.focus();







                    titleInput.selectionStart = titleInput.selectionEnd = start + val.length + 1;







                    updateRrEmbedPreview();







                }







            });







        });







    }















    const rrDescEmojiBtn = document.getElementById('rrDescEmojiBtn');







    if (rrDescEmojiBtn) {







        rrDescEmojiBtn.addEventListener('click', (e) => {







            e.stopPropagation();







            openEmojiPicker(rrDescEmojiBtn, (val) => insertRrVar(val));







        });







    }















    const rrFooterEmojiBtn = document.getElementById('rrFooterEmojiBtn');







    if (rrFooterEmojiBtn) {







        rrFooterEmojiBtn.addEventListener('click', (e) => {







            e.stopPropagation();







            openEmojiPicker(rrFooterEmojiBtn, (val) => {







                const richEl = document.getElementById('rrFooterInput_rich');







                if (richEl) {







                    insertEmojiOrTextIntoRichEditor(richEl, val);







                    return;







                }







                const input = document.getElementById('rrFooterInput');







                if (input) {







                    const start = input.selectionStart || input.value.length;







                    const end = input.selectionEnd || input.value.length;







                    input.value = input.value.substring(0, start) + val + ' ' + input.value.substring(end);







                    input.focus();







                    input.selectionStart = input.selectionEnd = start + val.length + 1;







                    currentRrFooterText = input.value;







                    updateRrEmbedPreview();







                }







            });







        });







    }















    // Reaction Theme Presets & Custom Colors







    document.querySelectorAll('.rr-theme-chip').forEach(chip => {







        chip.addEventListener('click', () => {







            document.querySelectorAll('.rr-theme-chip').forEach(c => c.classList.remove('active'));







            chip.classList.add('active');







            currentRrColor = chip.dataset.color;







            const customCol = document.getElementById('rrCustomColorInput');







            const hexCode = document.getElementById('rrColorHexCode');







            if (customCol) customCol.value = currentRrColor;







            if (hexCode) hexCode.textContent = currentRrColor;







            updateRrEmbedPreview();







        });







    });















    const customColorInput = document.getElementById('rrCustomColorInput');







    if (customColorInput) {







        customColorInput.addEventListener('input', (e) => {







            currentRrColor = e.target.value;







            const hexCode = document.getElementById('rrColorHexCode');







            if (hexCode) hexCode.textContent = currentRrColor;







            document.querySelectorAll('.rr-theme-chip').forEach(c => {







                c.classList.toggle('active', c.dataset.color.toLowerCase() === currentRrColor.toLowerCase());







            });







            updateRrEmbedPreview();







        });







    }















    document.querySelectorAll('.rr-thumb-opt').forEach(btn => {
        btn.addEventListener('click', () => {
            const mode = btn.dataset.mode;
            currentRrThumbnailMode = mode;
            currentRrShowThumbnail = (mode !== 'none');
            document.querySelectorAll('.rr-thumb-opt').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            const hidden = document.getElementById('rrThumbnailMode');
            if (hidden) hidden.value = mode;
            updateRrEmbedPreview();
        });
    });















    const footerInput = document.getElementById('rrFooterInput');







    if (footerInput) {







        footerInput.addEventListener('input', (e) => {







            currentRrFooterText = e.target.value;







            updateRrEmbedPreview();







        });







    }















    const addRrMappingBtn = document.getElementById('addRrMappingBtn');
    if (addRrMappingBtn) {
        addRrMappingBtn.addEventListener('click', () => {
            addRrMappingRow();
            if (typeof saveReactionRolesDraft === 'function') saveReactionRolesDraft(false);
        });
    }

    const saveRrDraftBtn = document.getElementById('saveRrDraftBtn');
    if (saveRrDraftBtn) {
        saveRrDraftBtn.addEventListener('click', () => {
            if (typeof saveReactionRolesDraft === 'function') saveReactionRolesDraft(true);
        });
    }

    const clearRrDraftBtn = document.getElementById('clearRrDraftBtn');
    if (clearRrDraftBtn) {
        clearRrDraftBtn.addEventListener('click', () => {
            if (typeof clearReactionRolesDraft === 'function') clearReactionRolesDraft();
        });
    }

    document.querySelectorAll('.rr-type-opt').forEach(btn => {
        btn.addEventListener('click', () => {
            if (typeof selectRrPanelType === 'function') selectRrPanelType(btn.dataset.type);
            if (typeof saveReactionRolesDraft === 'function') saveReactionRolesDraft(false);
        });
    });

    const savePrefixSettingsBtn = document.getElementById('savePrefixSettingsBtn');
    if (savePrefixSettingsBtn) {
        savePrefixSettingsBtn.addEventListener('click', () => {
            if (typeof savePrefixSettings === 'function') savePrefixSettings();
        });
    }

    const syncPrefixPreviews = () => {
        const mainP = (document.getElementById('customPrefixInput')?.value || '!').trim() || '!';
        const musicP = (document.getElementById('musicPrefixInput')?.value || '').trim() || mainP;
        document.querySelectorAll('.prefixRefDisplay').forEach(el => el.textContent = mainP);
        document.querySelectorAll('.musicPrefixRefDisplay').forEach(el => el.textContent = musicP);
    };
    document.getElementById('customPrefixInput')?.addEventListener('input', syncPrefixPreviews);
    document.getElementById('musicPrefixInput')?.addEventListener('input', syncPrefixPreviews);

    const addPrefixRoleBtn = document.getElementById('addPrefixRoleBtn');
    if (addPrefixRoleBtn) {
        addPrefixRoleBtn.addEventListener('click', () => {
            const rSelect = document.getElementById('prefixRoleSelect');
            if (rSelect && rSelect.value) {
                const val = rSelect.value;
                if (!prefixWhitelistedRoles.includes(val)) {
                    prefixWhitelistedRoles.push(val);
                    renderPrefixRoles();
                }
                rSelect.value = '';
            }
        });
    }

    const addPrefixMemberBtn = document.getElementById('addPrefixMemberBtn');
    if (addPrefixMemberBtn) {
        addPrefixMemberBtn.addEventListener('click', () => {
            const mSelect = document.getElementById('prefixMemberSelect');
            if (mSelect && mSelect.value) {
                const val = mSelect.value;
                if (!prefixWhitelistedMembers.includes(val)) {
                    prefixWhitelistedMembers.push(val);
                    renderPrefixMembers();
                }
                mSelect.value = '';
            }
        });
    }

    const addMusicCmdChannelBtn = document.getElementById('addMusicCmdChannelBtn');
    if (addMusicCmdChannelBtn) {
        addMusicCmdChannelBtn.addEventListener('click', () => {
            const cSelect = document.getElementById('musicCmdChannelSelect');
            if (cSelect && cSelect.value) {
                const val = String(cSelect.value);
                if (!musicCmdChannels.includes(val)) {
                    musicCmdChannels.push(val);
                    renderMusicCmdChannels();
                }
                cSelect.value = '';
            }
        });
    }

    const customPrefixInput = document.getElementById('customPrefixInput');
    if (customPrefixInput) {
        customPrefixInput.addEventListener('input', () => {
            const val = customPrefixInput.value.trim() || '!';
            document.querySelectorAll('.prefixRefDisplay').forEach(el => el.textContent = val);
        });
    }















    const deployReactionPanelBtn = document.getElementById('deployReactionPanelBtn');







    if (deployReactionPanelBtn) {







        deployReactionPanelBtn.addEventListener('click', deployReactionPanel);







    }







    







    const deployTicketPanelBtn = document.getElementById('deployTicketPanelBtn');







    if (deployTicketPanelBtn) {







        deployTicketPanelBtn.addEventListener('click', deployTicketPanel);







    }















    const saveTicketConfigBtn = document.getElementById('saveTicketConfigBtn');







    if (saveTicketConfigBtn) {







        saveTicketConfigBtn.addEventListener('click', saveTicketConfig);







    }















    // Ticket Real-Time Simulator Listeners







    ['ticketTitleInput', 'ticketDescInput', 'ticketBtn1', 'ticketBtn2', 'ticketBtn3', 'ticketBtn4', 'ticketDmTitleInput', 'ticketDmDescInput', 'ticketDmColorInput'].forEach(id => {
        const el = document.getElementById(id);
        if (el) el.addEventListener('input', updateTicketPreview);
    });

    const dmToggleEl = document.getElementById('ticketDmNotifyToggle');
    if (dmToggleEl) dmToggleEl.addEventListener('change', updateTicketPreview);

    ['ticketTitleInput', 'ticketDescInput', 'ticketBtn1', 'ticketBtn2', 'ticketBtn3', 'ticketBtn4'].forEach(id => {







        const el = document.getElementById(id);







        if (el) el.addEventListener('input', updateTicketPreview);







    });















    const ticketTitleEmojiBtn = document.getElementById('ticketTitleEmojiBtn');







    if (ticketTitleEmojiBtn) {







        ticketTitleEmojiBtn.addEventListener('click', (e) => {







            e.stopPropagation();







            openEmojiPicker(ticketTitleEmojiBtn, (val) => {







                const richEl = document.getElementById('ticketTitleInput_rich');







                if (richEl) {







                    insertEmojiOrTextIntoRichEditor(richEl, val);







                    return;







                }







                const titleInput = document.getElementById('ticketTitleInput');







                if (titleInput) {







                    const start = titleInput.selectionStart || titleInput.value.length;







                    const end = titleInput.selectionEnd || titleInput.value.length;







                    titleInput.value = titleInput.value.substring(0, start) + val + ' ' + titleInput.value.substring(end);







                    titleInput.focus();







                    titleInput.selectionStart = titleInput.selectionEnd = start + val.length + 1;







                    updateTicketPreview();







                }







            });







        });







    }















    const ticketDescEmojiBtn = document.getElementById('ticketDescEmojiBtn');







    if (ticketDescEmojiBtn) {







        ticketDescEmojiBtn.addEventListener('click', (e) => {







            e.stopPropagation();







            openEmojiPicker(ticketDescEmojiBtn, (val) => insertTicketVar(val));







        });







    }















    const ticketBtns = [1, 2, 3, 4];







    ticketBtns.forEach(num => {







        const btn = document.getElementById(`ticketBtn${num}EmojiBtn`);







        if (btn) {







            btn.addEventListener('click', (e) => {







                e.stopPropagation();







                openEmojiPicker(btn, (val) => {







                    setTicketButtonEmoji(num, val);







                });







            });







        }







    });















    // Ticket Theme chips







    document.querySelectorAll('.ticket-theme-chip').forEach(chip => {







        chip.addEventListener('click', () => {







            document.querySelectorAll('.ticket-theme-chip').forEach(c => c.classList.remove('active'));







            chip.classList.add('active');







            currentTicketColor = chip.dataset.color;







            const customCol = document.getElementById('ticketCustomColorInput');







            const hexCode = document.getElementById('ticketColorHexCode');







            if (customCol) customCol.value = currentTicketColor;







            if (hexCode) hexCode.textContent = currentTicketColor;







            updateTicketPreview();







        });







    });















    const ticketCustomColorInput = document.getElementById('ticketCustomColorInput');







    if (ticketCustomColorInput) {







        ticketCustomColorInput.addEventListener('input', (e) => {







            currentTicketColor = e.target.value;







            const hexCode = document.getElementById('ticketColorHexCode');







            if (hexCode) hexCode.textContent = currentTicketColor;







            document.querySelectorAll('.ticket-theme-chip').forEach(c => {







                c.classList.toggle('active', c.dataset.color.toLowerCase() === currentTicketColor.toLowerCase());







            });







            updateTicketPreview();







        });







    }

    document.querySelectorAll('.ticket-thumb-opt').forEach(btn => {
        btn.addEventListener('click', () => {
            const mode = btn.dataset.mode || 'bot';
            currentTicketThumbnailMode = mode;
            document.querySelectorAll('.ticket-thumb-opt').forEach(b => b.classList.toggle('active', b === btn));
            const hidden = document.getElementById('ticketThumbnailMode');
            if (hidden) hidden.value = mode;
            updateTicketPreview();
        });
    });















    const ticketTranscriptToggle = document.getElementById('ticketTranscriptToggle');







    if (ticketTranscriptToggle) {







        ticketTranscriptToggle.addEventListener('change', (e) => {







            const wrapper = document.getElementById('ticketTranscriptCategoryWrapper');







            if (wrapper) {







                wrapper.style.opacity = e.target.checked ? '1' : '0.4';







                wrapper.style.pointerEvents = e.target.checked ? 'auto' : 'none';







            }







        });







    }















    const rrTitleInput = document.getElementById('rrTitleInput');







    if (rrTitleInput) {







        rrTitleInput.addEventListener('input', updateRrEmbedPreview);







    }















    const rrDescInput = document.getElementById('rrDescInput');







    if (rrDescInput) {







        rrDescInput.addEventListener('input', updateRrEmbedPreview);







    }















    // Announcements Event Listeners







    const saveAnnChannelBtn = document.getElementById('saveAnnChannelBtn');







    if (saveAnnChannelBtn) {







        saveAnnChannelBtn.addEventListener('click', saveAnnouncementChannel);







    }















    const annTitleEmojiBtn = document.getElementById('annTitleEmojiBtn');







    if (annTitleEmojiBtn) {







        annTitleEmojiBtn.addEventListener('click', (e) => {







            e.stopPropagation();







            openEmojiPicker(annTitleEmojiBtn, (val) => {







                const richEl = document.getElementById('annTitleInput_rich');







                if (richEl) {







                    insertEmojiOrTextIntoRichEditor(richEl, val);







                    return;







                }







                const titleInput = document.getElementById('annTitleInput');







                if (titleInput) {







                    let start = titleInput.value.length;







                    let end = titleInput.value.length;







                    if (titleInput._savedCaret && typeof titleInput._savedCaret.start === 'number') {







                        start = titleInput._savedCaret.start;







                        end = titleInput._savedCaret.end;







                    } else if (typeof titleInput.selectionStart === 'number') {







                        start = titleInput.selectionStart;







                        end = titleInput.selectionEnd;







                    }







                    titleInput.value = titleInput.value.substring(0, start) + val + ' ' + titleInput.value.substring(end);







                    titleInput.focus();







                    titleInput.selectionStart = titleInput.selectionEnd = start + val.length + 1;







                    titleInput._savedCaret = { start: titleInput.selectionStart, end: titleInput.selectionEnd };







                    updateAnnPreview();







                }







            });







        });







    }















    const annContentEmojiBtn = document.getElementById('annContentEmojiBtn');







    if (annContentEmojiBtn) {







        annContentEmojiBtn.addEventListener('click', (e) => {







            e.stopPropagation();







            openEmojiPicker(annContentEmojiBtn, (val) => insertAnnVar(val));







        });







    }















    const annFooterEmojiBtn = document.getElementById('annFooterEmojiBtn');







    if (annFooterEmojiBtn) {







        annFooterEmojiBtn.addEventListener('click', (e) => {







            e.stopPropagation();







            openEmojiPicker(annFooterEmojiBtn, (val) => {







                const richEl = document.getElementById('annFooterInput_rich');







                if (richEl) {







                    insertEmojiOrTextIntoRichEditor(richEl, val);







                    return;







                }







                const input = document.getElementById('annFooterInput');







                if (input) {







                    let start = input.value.length;







                    let end = input.value.length;







                    if (input._savedCaret && typeof input._savedCaret.start === 'number') {







                        start = input._savedCaret.start;







                        end = input._savedCaret.end;







                    } else if (typeof input.selectionStart === 'number') {







                        start = input.selectionStart;







                        end = input.selectionEnd;







                    }







                    input.value = input.value.substring(0, start) + val + ' ' + input.value.substring(end);







                    input.focus();







                    input.selectionStart = input.selectionEnd = start + val.length + 1;







                    input._savedCaret = { start: input.selectionStart, end: input.selectionEnd };







                    currentAnnFooterText = input.value;







                    updateAnnPreview();







                }







            });







        });







    }















    // Format pills selection (Rich Embed vs Normal Message)







    document.querySelectorAll('.ann-format-pill').forEach(pill => {







        pill.addEventListener('click', () => {







            document.querySelectorAll('.ann-format-pill').forEach(p => {







                p.classList.remove('active');







                p.style.background = 'rgba(255,255,255,0.05)';







                p.style.borderColor = 'rgba(255,255,255,0.1)';







                p.style.color = '#dbdee1';







                p.style.fontWeight = 'normal';







            });







            pill.classList.add('active');







            pill.style.background = 'rgba(45, 212, 191, 0.15)';







            pill.style.borderColor = 'rgba(45, 212, 191, 0.4)';







            pill.style.color = '#2dd4bf';







            pill.style.fontWeight = '600';















            currentAnnFormat = pill.dataset.format || 'embed';







            const radio = pill.querySelector('input[type="radio"]');







            if (radio) radio.checked = true;















            const stylingCard = document.getElementById('annEmbedStylingCard');







            if (stylingCard) {







                if (currentAnnFormat === 'normal') {







                    stylingCard.style.opacity = '0.35';







                    stylingCard.style.pointerEvents = 'none';







                } else {







                    stylingCard.style.opacity = '1';







                    stylingCard.style.pointerEvents = 'auto';







                }







            }















            updateAnnPreview();







        });







    });















    // Ping pills selection







    document.querySelectorAll('.ann-ping-pill').forEach(pill => {







        pill.addEventListener('click', () => {







            document.querySelectorAll('.ann-ping-pill').forEach(p => p.classList.remove('active'));







            pill.classList.add('active');







            currentAnnPing = pill.dataset.ping || 'none';







            const radio = pill.querySelector('input[type="radio"]');







            if (radio) radio.checked = true;







            updateAnnPreview();







        });







    });















    // Announcement theme presets & color picker







    document.querySelectorAll('.ann-theme-chip').forEach(chip => {







        chip.addEventListener('click', () => {







            document.querySelectorAll('.ann-theme-chip').forEach(c => c.classList.remove('active'));







            chip.classList.add('active');







            currentAnnColor = chip.dataset.color;







            const customCol = document.getElementById('annCustomColorInput');







            const hexCode = document.getElementById('annColorHexCode');







            if (customCol) customCol.value = currentAnnColor;







            if (hexCode) hexCode.textContent = currentAnnColor;







            updateAnnPreview();







        });







    });















    const annCustomColorInput = document.getElementById('annCustomColorInput');







    if (annCustomColorInput) {







        annCustomColorInput.addEventListener('input', (e) => {







            currentAnnColor = e.target.value;







            const hexCode = document.getElementById('annColorHexCode');







            if (hexCode) hexCode.textContent = currentAnnColor;







            document.querySelectorAll('.ann-theme-chip').forEach(c => {







                c.classList.toggle('active', c.dataset.color.toLowerCase() === currentAnnColor.toLowerCase());







            });







            updateAnnPreview();







        });







    }















    const annThumbnailCheckbox = document.getElementById('annThumbnailCheckbox');
    if (annThumbnailCheckbox) {
        annThumbnailCheckbox.addEventListener('change', (e) => {
            currentAnnShowThumbnail = e.target.checked;
            currentAnnAvatarMode = e.target.checked ? 'friday' : 'none';
            syncAnnAvatarPillUI();
            updateAnnPreview();
        });
    }

    function syncAnnAvatarPillUI() {
        ['friday', 'server', 'none'].forEach(m => {
            const btn = document.getElementById('annAvatar' + m.charAt(0).toUpperCase() + m.slice(1) + 'Btn');
            if (btn) {
                if (m === currentAnnAvatarMode) {
                    btn.classList.add('active');
                    btn.style.border = '1px solid rgba(88, 101, 242, 0.4)';
                    btn.style.background = 'rgba(88, 101, 242, 0.2)';
                    btn.style.color = '#fff';
                } else {
                    btn.classList.remove('active');
                    btn.style.border = '1px solid rgba(255, 255, 255, 0.1)';
                    btn.style.background = 'rgba(255, 255, 255, 0.05)';
                    btn.style.color = 'var(--text-secondary)';
                }
            }
        });
        const hiddenMode = document.getElementById('annAvatarMode');
        if (hiddenMode) hiddenMode.value = currentAnnAvatarMode;
    }

    window.setAnnAvatarMode = function(mode) {
        currentAnnAvatarMode = mode;
        currentAnnShowThumbnail = (mode !== 'none');
        if (annThumbnailCheckbox) annThumbnailCheckbox.checked = currentAnnShowThumbnail;
        syncAnnAvatarPillUI();
        updateAnnPreview();
    };

    ['friday', 'server', 'none'].forEach(m => {
        const btn = document.getElementById('annAvatar' + m.charAt(0).toUpperCase() + m.slice(1) + 'Btn');
        if (btn) {
            btn.addEventListener('click', (e) => {
                e.preventDefault();
                window.setAnnAvatarMode(m);
            });
        }
    });















    const annFooterInput = document.getElementById('annFooterInput');







    if (annFooterInput) {







        annFooterInput.addEventListener('input', (e) => {







            currentAnnFooterText = e.target.value;







            updateAnnPreview();







        });







    }















    const annTitleInput = document.getElementById('annTitleInput');







    if (annTitleInput) {







        annTitleInput.addEventListener('input', updateAnnPreview);







    }















    const annContentInput = document.getElementById('annContentInput');







    if (annContentInput) {







        annContentInput.addEventListener('input', updateAnnPreview);







    }

    // ── Announcement Image / GIF Attachment (URL or Local File Upload) ──
    const annMediaUrlInput = document.getElementById('annMediaUrlInput');
    const annMediaFileInput = document.getElementById('annMediaFileInput');
    const annMediaUploadBtn = document.getElementById('annMediaUploadBtn');
    const annMediaClearBtn = document.getElementById('annMediaClearBtn');

    if (annMediaUrlInput) {
        annMediaUrlInput.addEventListener('input', () => {
            const val = annMediaUrlInput.value.trim();
            window.currentAnnMediaUrl = val;
            window.currentAnnMediaLocalFile = '';
            window.currentAnnMediaFilename = '';
            updateAnnMediaUI();
            updateAnnPreview();
        });
    }

    if (annMediaUploadBtn && annMediaFileInput) {
        annMediaUploadBtn.addEventListener('click', () => annMediaFileInput.click());
        annMediaFileInput.addEventListener('change', async () => {
            const file = annMediaFileInput.files && annMediaFileInput.files[0];
            if (!file) return;
            if (!currentGuildId) {
                showToast('⚠️ Select a server first before uploading an image or GIF.');
                annMediaFileInput.value = '';
                return;
            }
            if (file.size > 8 * 1024 * 1024) {
                showToast('⚠️ File is too large (max 8 MB for Discord attachments).');
                annMediaFileInput.value = '';
                return;
            }
            const origText = annMediaUploadBtn.textContent;
            annMediaUploadBtn.disabled = true;
            annMediaUploadBtn.textContent = 'Uploading...';
            try {
                const fd = new FormData();
                fd.append('file', file);
                const resp = await fetch('/api/guild/' + currentGuildId + '/announcements/upload-media', {
                    method: 'POST',
                    body: fd
                });
                const data = await resp.json();
                if (data.success) {
                    window.currentAnnMediaUrl = data.url || '';
                    window.currentAnnMediaLocalFile = data.local_file || '';
                    window.currentAnnMediaFilename = data.filename || file.name;
                    if (annMediaUrlInput) annMediaUrlInput.value = '';
                    updateAnnMediaUI();
                    updateAnnPreview();
                    showToast('✅ Attached ' + window.currentAnnMediaFilename);
                } else {
                    showToast('❌ Upload failed: ' + (data.error || 'Unknown error'));
                }
            } catch (err) {
                console.error('Announcement media upload error:', err);
                showToast('❌ Network error uploading image/GIF.');
            } finally {
                annMediaUploadBtn.disabled = false;
                annMediaUploadBtn.textContent = origText;
                annMediaFileInput.value = '';
            }
        });
    }

    if (annMediaClearBtn) {
        annMediaClearBtn.addEventListener('click', () => {
            clearAnnMedia();
            updateAnnPreview();
        });
    }















    const broadcastAnnouncementBtn = document.getElementById('broadcastAnnouncementBtn');







    if (broadcastAnnouncementBtn) {







        broadcastAnnouncementBtn.addEventListener('click', broadcastAnnouncement);







    }















    // Anti-Abuse Handlers







    const wordInput = document.getElementById('bannedWordInput');







    if (wordInput) {







        wordInput.addEventListener('keydown', (e) => {







            if (e.key === 'Enter') {







                e.preventDefault();







                addBannedWord(e.target.value);







            }







        });







    }







    document.getElementById('abuseWhitelistAddBtn').addEventListener('click', () => addWhitelistUser('antiabuse'));















    // Privacy Handlers







    const initLockBtn = document.getElementById('initiateLockdownBtn');







    if (initLockBtn) initLockBtn.addEventListener('click', handleGlobalLockdown);















    const unlockAllBtn = document.getElementById('unlockAllChannelsBtn');







    if (unlockAllBtn) unlockAllBtn.addEventListener('click', handleUnlockAllChannels);















    const privChanBtn = document.getElementById('privChanBtn');







    if (privChanBtn) privChanBtn.addEventListener('click', handlePrivChan);















    const unprivChanBtn = document.getElementById('unprivChanBtn');







    if (unprivChanBtn) unprivChanBtn.addEventListener('click', handleUnprivChan);















    const privCatBtn = document.getElementById('privCatBtn');







    if (privCatBtn) privCatBtn.addEventListener('click', handlePrivCat);















    const unprivCatBtn = document.getElementById('unprivCatBtn');







    if (unprivCatBtn) unprivCatBtn.addEventListener('click', handleUnprivCat);















    const piBtn = document.getElementById('privacyIgnoreAddBtn'); if (piBtn) piBtn.addEventListener('click', addPrivacyIgnored);















    // Stop Bot Handler







    const stopBotBtn = document.getElementById('stopBotBtn');







    if (stopBotBtn) {







        stopBotBtn.addEventListener('click', async () => {







            if (confirm("Are you sure you want to shut down Friday and close the Dashboard?")) {







                try {







                    await fetch('/api/bot/stop', { method: 'POST' });







                    showToast("🔴 Shutting down Friday...");







                    setTimeout(() => {







                        document.body.innerHTML = `







                            <div style="display:flex; height:100vh; align-items:center; justify-content:center; flex-direction:column; color:white; font-family:'Plus Jakarta Sans',sans-serif; text-align:center;">







                                <div style="width:60px; height:60px; border-radius:50%; background:rgba(239,68,68,0.15); display:flex; align-items:center; justify-content:center; margin-bottom:16px;">







                                    <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="#ef4444" stroke-width="2"><circle cx="12" cy="12" r="10"/><rect x="9" y="9" width="6" height="6"/></svg>







                                </div>







                                <h1 style="font-size:24px; margin-bottom:8px;">Friday Has Stopped</h1>







                                <p style="color:#94a3b8; font-size:14px;">The process has terminated. You can safely close this browser tab.</p>







                            </div>







                        `;







                    }, 1000);







                } catch (e) { }







            }







        });







    }















    // Initialize Mention Autocomplete







    setupMentionAutocomplete();







    setupTempVoiceEvents();







    setupBackupEvents();







}















// ───────────────────── Stepper Control ─────────────────────







window.adjustLimit = function (id, delta) {







    const input = document.getElementById(id);







    if (!input) return;







    let val = parseInt(input.value || 3) + delta;







    if (val < 1) val = 1;







    if (val > 100) val = 100;







    input.value = val;







};















// ───────────────────── Guild Management ─────────────────────







async function loadGuilds() {







    try {







        const resp = await fetch('/api/guilds');







        const guilds = await resp.json();







        guildList.innerHTML = '';







        guilds.forEach(g => {







            const item = document.createElement('div');







            item.className = 'dropdown-item';







            const iconHtml = g.icon ? `<img src="${g.icon}" alt="">` : g.name.charAt(0).toUpperCase();







            item.innerHTML = `<div class="guild-icon">${iconHtml}</div><span>${g.name}</span>`;







            item.addEventListener('click', () => selectGuild(g));







            guildList.appendChild(item);







        });















        // Automatically restore previously selected guild or default to first







        if (guilds.length > 0) {







            let targetGuild = guilds[0];







            try {







                const savedGuildId = localStorage.getItem('friday_selected_guild');







                if (savedGuildId) {







                    const match = guilds.find(g => String(g.id) === String(savedGuildId));







                    if (match) targetGuild = match;







                }







            } catch (e) {}







            if (!currentGuildId || String(currentGuildId) !== String(targetGuild.id)) {







                await selectGuild(targetGuild);







            }







        }







    } catch (e) { }







}















async function selectGuild(guild) {







    if (!guild) return;







    currentGuildId = String(guild.id);







    currentGuildIcon = guild.icon || null;







    try { localStorage.setItem('friday_selected_guild', currentGuildId); } catch (e) {}







    guildNameDisplay.textContent = guild.name;







    guildIconSmall.innerHTML = guild.icon ? `<img src="${guild.icon}" alt="">` : guild.name.charAt(0).toUpperCase();







    guildDropdown.classList.remove('open');















    emptyState.style.display = 'none';















    // Restore saved active tab or default







    // Always default to Anti-Nuke module first when opening or restarting the UI
    try {
        localStorage.removeItem('friday_active_tab');
    } catch (e) {}
    const defaultTab = 'liveConsoleSection';
    const defaultTabEl = document.querySelector(`.nav-item[data-tab="${defaultTab}"]`);
    if (defaultTabEl) {
        tabs.forEach(t => t.classList.remove('active'));
        defaultTabEl.classList.add('active');
    }















    const activeTabEl = document.querySelector('.nav-item.active');







    const activeTab = activeTabEl ? activeTabEl.dataset.tab : 'liveConsoleSection';







    tabContents.forEach(c => c.style.display = 'none');







    const target = document.getElementById(activeTab);







    if (target) target.style.display = 'block';















    if (breadcrumbCurrent && tabTitles[activeTab]) {







        breadcrumbCurrent.textContent = tabTitles[activeTab];







    }















    const topSaveBtn = document.getElementById('topSaveSecurityBtn');







    if (topSaveBtn) {







        topSaveBtn.style.display = activeTab === 'antinukeSection' ? 'inline-flex' : 'none';







    }















    await loadBotProfile();







    await loadCoreData();







    await loadDataForActiveTab();







}















async function loadCoreData() {







    try {







        const [mResp, cResp, eResp, rResp, catResp] = await Promise.all([







            fetch(`/api/guild/${currentGuildId}/members`),







            fetch(`/api/guild/${currentGuildId}/channels`),







            fetch(`/api/guild/${currentGuildId}/emojis`),







            fetch(`/api/guild/${currentGuildId}/roles`),







            fetch(`/api/guild/${currentGuildId}/categories`)







        ]);







        currentGuildMembers = await mResp.json();







        currentGuildChannels = await cResp.json();







        currentServerEmojis = await eResp.json();







        currentGuildRoles = await rResp.json();







        currentGuildCategories = await catResp.json();















        currentGuildMembers.sort((a, b) => a.username.localeCompare(b.username));







        currentGuildChannels.sort((a, b) => a.name.localeCompare(b.name));















        // Update Emoji Counter Badge & Grid







        if (emojiCountBadge) {







            emojiCountBadge.textContent = currentServerEmojis.length;







        }







        renderEmojiGrid();







        syncAllRichEmojiEditors();















        // Populate Members Selects







        const prevWhitelist = document.getElementById('whitelistSelect') ? document.getElementById('whitelistSelect').value : '';







        const prevAbuseWhitelist = document.getElementById('abuseWhitelistSelect') ? document.getElementById('abuseWhitelistSelect').value : '';







        const memHtml = '<option value="">Select a member...</option>' +







            currentGuildMembers.map(m => `<option value="${m.id}">${escapeHtml(m.username)} (${m.id})</option>`).join('');







        document.getElementById('whitelistSelect').innerHTML = memHtml;







        document.getElementById('abuseWhitelistSelect').innerHTML = memHtml;







        setTimeout(initCustomSelects, 100);







        if (prevWhitelist) document.getElementById('whitelistSelect').value = prevWhitelist;







        if (prevAbuseWhitelist) document.getElementById('abuseWhitelistSelect').value = prevAbuseWhitelist;















        // Populate Channels Selects







        const chanHtml = '<option value="">Select a channel...</option>' +







            currentGuildChannels.map(c => `<option value="${c.id}"># ${escapeHtml(c.name)}</option>`).join('');







        const prevLevelChan = document.getElementById('levelChannelSelect') ? document.getElementById('levelChannelSelect').value : '';







        const prevAnnDest = document.getElementById('annDestChannelSelect') ? document.getElementById('annDestChannelSelect').value : '';







        const prevAnnCompose = document.getElementById('annComposeChannelSelect') ? document.getElementById('annComposeChannelSelect').value : '';







        const chanHtml2 = '<option value="">Disabled (Silent Leveling)</option>' +







            currentGuildChannels.map(c => `<option value="${c.id}"># ${escapeHtml(c.name)}</option>`).join('');















        document.getElementById('privacyChannelSelect').innerHTML = chanHtml;







        document.getElementById('levelChannelSelect').innerHTML = chanHtml2;
        populateInviteChannelsDropdown();







        if (prevLevelChan) {







            document.getElementById('levelChannelSelect').value = prevLevelChan;







        }















        const testChanSelect = document.getElementById('testChannelSelect');







        const prevTestChan = testChanSelect ? testChanSelect.value : '';







        if (testChanSelect) {







            testChanSelect.innerHTML = '<option value="">Select test destination channel...</option>' +







                currentGuildChannels.map(c => `<option value="${c.id}"># ${escapeHtml(c.name)}</option>`).join('');







            if (prevTestChan) testChanSelect.value = prevTestChan;







        }















        const rrChanSelect = document.getElementById('rrChannelSelect');







        const prevRrChan = rrChanSelect ? rrChanSelect.value : '';







        if (rrChanSelect) {







            rrChanSelect.innerHTML = '<option value="">Select a channel to post panel...</option>' +







                currentGuildChannels.map(c => `<option value="${c.id}"># ${escapeHtml(c.name)}</option>`).join('');







            if (prevRrChan) rrChanSelect.value = prevRrChan;







        }















        const annDestSelect = document.getElementById('annDestChannelSelect');







        if (annDestSelect) {







            const categories = {};







            currentGuildChannels.forEach(c => {







                const cat = c.category || 'General / Uncategorized';







                if (!categories[cat]) categories[cat] = [];







                categories[cat].push(c);







            });















            let optsHtml = '<option value="">Select official announcement channel...</option>';







            for (const [catName, chList] of Object.entries(categories)) {







                optsHtml += `<optgroup label="📁 ${escapeHtml(catName)}">`;







                chList.forEach(c => {







                    optsHtml += `<option value="${c.id}"># ${escapeHtml(c.name)}</option>`;







                });







                optsHtml += '</optgroup>';







            }







            annDestSelect.innerHTML = optsHtml;







            if (configuredAnnChannelId) {







                annDestSelect.value = configuredAnnChannelId;







            } else if (prevAnnDest) {







                annDestSelect.value = prevAnnDest;







            }







        }







        







        // Ticket dropdowns







        const catHtml = '<option value="">Select a Category...</option>' + 







            currentGuildCategories.map(c => `<option value="${c.id}">${escapeHtml(c.name)}</option>`).join('');







            







        const roleHtml = '<option value="">No specific role</option>' + 







            currentGuildRoles.map(r => `<option value="${r.id}">${escapeHtml(r.name)}</option>`).join('');















        const ticketPanelChanSelect = document.getElementById('ticketPanelChannelSelect');







        const prevTicketPanelChan = ticketPanelChanSelect ? ticketPanelChanSelect.value : '';







        if (ticketPanelChanSelect) {







            ticketPanelChanSelect.innerHTML = chanHtml;







            if (prevTicketPanelChan) ticketPanelChanSelect.value = prevTicketPanelChan;







        }

        if (typeof populateAppSelects === 'function') {
            try { populateAppSelects(); } catch (e) {}
        }
        if (typeof populateBoosterChannelsAndRoles === 'function') {
            try { populateBoosterChannelsAndRoles(); } catch (e) {}
        }















        const ticketCatSelect = document.getElementById('ticketCategorySelect');







        const prevTicketCat = ticketCatSelect ? ticketCatSelect.value : '';







        if (ticketCatSelect) {







            ticketCatSelect.innerHTML = catHtml;







            if (prevTicketCat) ticketCatSelect.value = prevTicketCat;







        }















        const ticketTransChanSelect = document.getElementById('ticketTranscriptChannelSelect');







        const prevTicketTransChan = ticketTransChanSelect ? ticketTransChanSelect.value : '';







        if (ticketTransChanSelect) {







            ticketTransChanSelect.innerHTML = '<option value="">No specific channel (use category or audit logs)</option>' + 







                currentGuildChannels.map(c => `<option value="${c.id}"># ${escapeHtml(c.name)}</option>`).join('');







            if (prevTicketTransChan) ticketTransChanSelect.value = prevTicketTransChan;







        }















        const ticketTransCatSelect = document.getElementById('ticketTranscriptCategorySelect');







        const prevTicketTransCat = ticketTransCatSelect ? ticketTransCatSelect.value : '';







        if (ticketTransCatSelect) {







            ticketTransCatSelect.innerHTML = '<option value="">No specific category (default logs)</option>' + 







                currentGuildCategories.map(c => `<option value="${c.id}">${escapeHtml(c.name)}</option>`).join('');







            if (prevTicketTransCat) ticketTransCatSelect.value = prevTicketTransCat;







        }















        const ticketRoleSelect = document.getElementById('ticketRoleSelect');







        const prevTicketRole = ticketRoleSelect ? ticketRoleSelect.value : '';







        if (ticketRoleSelect) {







            ticketRoleSelect.innerHTML = roleHtml;







            if (prevTicketRole) ticketRoleSelect.value = prevTicketRole;







        }















        const annComposeSelect = document.getElementById('annComposeChannelSelect');







        if (annComposeSelect) {







            const categories = {};







            currentGuildChannels.forEach(c => {







                const cat = c.category || 'General / Uncategorized';







                if (!categories[cat]) categories[cat] = [];







                categories[cat].push(c);







            });















            let optsHtml = '<option value="">Use Configured Channel (Default)</option>';







            for (const [catName, chList] of Object.entries(categories)) {







                optsHtml += `<optgroup label="📁 ${escapeHtml(catName)}">`;







                chList.forEach(c => {







                    optsHtml += `<option value="${c.id}"># ${escapeHtml(c.name)}</option>`;







                });







                optsHtml += '</optgroup>';







            }







            annComposeSelect.innerHTML = optsHtml;







            if (prevAnnCompose) {







                annComposeSelect.value = prevAnnCompose;







            }







        }















        // Initialize default Reaction Role rows if empty







        if (rrMappings.length === 0) {







            addRrMappingRow('🎉', '');







            addRrMappingRow('🔔', '');







        } else {







            refreshAllRrRoleSelects();







        }















        updateRrEmbedPreview();







        updateAnnPreview();







        updateTicketPreview();







        loadPrivacySettings();















        // Populate Auto Mentions selects







        const arMemSelect = document.getElementById('autoReactMemberSelect');







        const autoRespMemSelect = document.getElementById('autoRespMemberSelect');







        const memOpts = '<option value="">Select a member...</option>' + 







            currentGuildMembers.map(m => `<option value="${m.id}">${escapeHtml(m.username)} (${m.id})</option>`).join('');







        if (arMemSelect) arMemSelect.innerHTML = memOpts;







        if (autoRespMemSelect) autoRespMemSelect.innerHTML = memOpts;















        const vipDirectSelect = document.getElementById('vipDirectDmMemberSelect');







        const vipInviteSelect = document.getElementById('vipInviteMemberSelect');







        if (vipDirectSelect) vipDirectSelect.innerHTML = memOpts;







        if (vipInviteSelect) vipInviteSelect.innerHTML = memOpts;















        const autoRespIgnChanSelect = document.getElementById('autoRespIgnoreChannelSelect');







        if (autoRespIgnChanSelect) {







            autoRespIgnChanSelect.innerHTML = '<option value="">Select a channel to ignore...</option>' +







                currentGuildChannels.map(c => `<option value="${c.id}"># ${escapeHtml(c.name)}</option>`).join('');







        }
        const autoRespChanSelect = document.getElementById('autoRespChannelSelect');
        if (autoRespChanSelect) {
            autoRespChanSelect.innerHTML = currentGuildChannels.map(c => `<option value="${c.id}"># ${escapeHtml(c.name)}</option>`).join('');
        }















        const gwCfg = cachedGiveawayConfig || {};







        populateChannelDropdown(







            document.getElementById('gwChannelSelect'),







            currentGuildChannels,







            gwCfg.giveaway_channel || document.getElementById('gwChannelSelect')?.value,







            'Select a channel...'







        );







        populateChannelDropdown(







            document.getElementById('gwApprovalChannelSelect'),







            currentGuildChannels,







            gwCfg.approval_channel || document.getElementById('gwApprovalChannelSelect')?.value,







            'Select a private staff channel...'







        );







        populateChannelDropdown(







            document.getElementById('gwLogChannelSelect'),







            currentGuildChannels,







            gwCfg.log_channel || document.getElementById('gwLogChannelSelect')?.value,







            'Select a private log channel...'







        );







        populateChannelDropdown(







            document.getElementById('gwTargetChannelSelect'),







            currentGuildChannels,







            document.getElementById('gwTargetChannelSelect')?.value,







            'Default to configured giveaway channel'







        );















                const welcomeChanSelect = document.getElementById('welcomeChannelSelect');
        if (welcomeChanSelect) {
            const prevWcVal = welcomeChanSelect.value;
            welcomeChanSelect.innerHTML = '<option value="">Select a channel...</option>' +
                currentGuildChannels.map(c => `<option value="${c.id}"># ${escapeHtml(c.name)}</option>`).join('');
            if (prevWcVal) welcomeChanSelect.value = prevWcVal;
        }

        const farewellChanSelect = document.getElementById('farewellChannelSelect');
        if (farewellChanSelect) {
            const prevFwVal2 = farewellChanSelect.value;
            farewellChanSelect.innerHTML = '<option value="">Select a channel...</option>' +
                currentGuildChannels.map(c => `<option value="${c.id}"># ${escapeHtml(c.name)}</option>`).join('');
            if (prevFwVal2) farewellChanSelect.value = prevFwVal2;
        }

        const jaChanSelect = document.getElementById('joinAnnounceChannelSelect');
        if (jaChanSelect) {
            const prevJaVal = jaChanSelect.value;
            jaChanSelect.innerHTML = '<option value="">Select a chat channel...</option>' +
                currentGuildChannels.map(c => `<option value="${c.id}"># ${escapeHtml(c.name)}</option>`).join('');
            if (prevJaVal) jaChanSelect.value = prevJaVal;
        }

        const fwChanSelect = document.getElementById('firstWelcomeChannelSelect');







        if (fwChanSelect) {







            const prevFwVal = fwChanSelect.value;







            fwChanSelect.innerHTML = '<option value="">Any Chat Channel (Anywhere they type first)</option>' +







                currentGuildChannels.map(c => `<option value="${c.id}"># ${escapeHtml(c.name)}</option>`).join('');







            if (prevFwVal) fwChanSelect.value = prevFwVal;







        }















        initCustomSelects();







    } catch (e) { }







}















async function loadDataForActiveTab() {







    const activeTabEl = document.querySelector('.nav-item.active');







    if (!activeTabEl) return;







    const activeTab = activeTabEl.dataset.tab;







    if (activeTab === 'liveConsoleSection') {
        await startLiveConsole();
        return;
    }
    stopLiveConsole();
    if (activeTab === 'antinukeSection') await loadAntinukeSettings();







    else if (activeTab === 'levelingSection') {
        await loadLevelingSettings();
        await loadInviteTrackerSettings();
    }







    else if (activeTab === 'antiabuseSection') await loadAntiabuseSettings();







    else if (activeTab === 'privacySection') await loadPrivacySettings();







    else if (activeTab === 'reactionRolesSection') await loadReactionRolesSettings();
    else if (activeTab === 'customPrefixSection') await loadPrefixSettings();







    else if (activeTab === 'announcementsSection') await loadAnnouncementsSettings();
    else if (activeTab === 'dailyGreetingsSection') await loadDailyGreetingsSettings();
    else if (activeTab === 'mediaChannelsSection') await loadMediaAnnouncementsSettings();







    else if (activeTab === 'ticketsSection') await loadTicketsSettings();
    else if (activeTab === 'applicationsSection') await loadApplicationsSettings();







    else if (activeTab === 'responsesSection') await loadResponsesSettings();







    else if (activeTab === 'automationsSection') await loadAutomationsSettings();







        else if (activeTab === 'welcomeSection' || activeTab === 'firstWelcomeSection') {
        await loadWelcomeSettings();
        await loadFarewellSettings();
        await loadFirstWelcomeSettings();
        await loadJoinAnnounceSettings();
    }







    else if (activeTab === 'afkSection') await loadAfkSettings();







    else if (activeTab === 'tempVoiceSection') await loadTempVoiceSettings();







    else if (activeTab === 'backupSection') await loadBackups();







    else if (activeTab === 'specialInvitesSection') await loadSpecialInvitesData();







    else if (activeTab === 'giveawaysSection') await loadGiveawaysData();
    else if (activeTab === 'courtSection') await loadCourtSettings();
    else if (activeTab === 'birthdaysSection') await loadBirthdayData();
    else if (activeTab === 'inviteTrackerSection') await loadInviteTrackerSettings();
    else if (activeTab === 'boosterSection') await loadBoosterSettings();
    else if (activeTab === 'announcementsSection') await loadScheduledAnnouncements();
    else if (activeTab === 'economySection') await loadEconomySettings();
    else if (activeTab === 'ttsSection') await loadTtsSettings();







}















// ───────────────────── Emoji Picker Logic ─────────────────────







function openEmojiPicker(triggerEl, callback) {







    emojiSelectCallback = callback;







    if (!emojiPopover) return;















    const rect = triggerEl.getBoundingClientRect();







    const popoverWidth = 360;







    const popoverHeight = 320;















    let left = rect.left;







    if (left + popoverWidth > window.innerWidth - 20) {







        left = window.innerWidth - popoverWidth - 20;







    }















    let top = rect.bottom + 8;







    if (top + popoverHeight > window.innerHeight - 20) {







        top = rect.top - popoverHeight - 8;







    }















    emojiPopover.style.position = 'fixed';







    emojiPopover.style.left = `${Math.max(10, Math.round(left))}px`;







    emojiPopover.style.top = `${Math.max(10, Math.round(top))}px`;







    emojiPopover.style.bottom = 'auto';







    emojiPopover.style.right = 'auto';







    emojiPopover.classList.add('open');















    if (emojiSearchInput) {







        emojiSearchInput.value = '';







        emojiSearchQuery = '';







        renderEmojiGrid();







        emojiSearchInput.focus();







    }







}















function closeEmojiPicker() {







    if (emojiPopover) emojiPopover.classList.remove('open');







}















function renderEmojiGrid() {







    if (!serverEmojiGrid) return;







    serverEmojiGrid.innerHTML = '';















    let itemsToDisplay = [];







    const query = (emojiSearchQuery || '').trim().toLowerCase();















    if (currentEmojiTab === 'standard') {







        let std = STANDARD_EMOJI_LIBRARY;







        if (query) {







            std = std.filter(e => e.name.toLowerCase().includes(query) || e.char.includes(query));







        }







        itemsToDisplay = std.map(em => ({ type: 'standard', char: em.char, title: em.name }));







    } else {







        // Filter Server Custom Emojis







        let filtered = currentServerEmojis || [];







        if (currentEmojiTab === 'animated') {







            filtered = filtered.filter(e => e.animated);







        } else if (currentEmojiTab === 'static') {







            filtered = filtered.filter(e => !e.animated);







        }















        if (query) {







            filtered = filtered.filter(e => e.name.toLowerCase().includes(query));







        }















        itemsToDisplay = filtered.map(e => ({ type: 'custom', ...e }));















        // Include matching standard emojis if on 'all' tab







        if (currentEmojiTab === 'all') {







            let std = STANDARD_EMOJI_LIBRARY;







            if (query) {







                std = std.filter(e => e.name.toLowerCase().includes(query) || e.char.includes(query));







            }







            std.forEach(em => {







                itemsToDisplay.push({ type: 'standard', char: em.char, title: em.name });







            });







        }







    }















    if (itemsToDisplay.length === 0) {







        serverEmojiGrid.innerHTML = `<div class="emoji-empty-msg">No matching emojis found.</div>`;







        return;







    }















    itemsToDisplay.forEach(item => {







        const btn = document.createElement('button');







        btn.type = 'button';







        btn.className = 'emoji-item';















        if (item.type === 'custom') {







            btn.title = `:${item.name}: (${item.server ? item.server + ' • ' : ''}${item.animated ? 'Animated GIF' : 'Static'})`;







            btn.innerHTML = `<img src="${item.url}" alt="${item.name}">`;







            btn.addEventListener('click', () => {







                if (emojiSelectCallback) {







                    const code = item.code || (item.animated ? `<a:${item.name}:${item.id}>` : `<:${item.name}:${item.id}>`);







                    emojiSelectCallback(code);







                }







                closeEmojiPicker();







            });







        } else {







            btn.title = `${item.char} ${item.title || ''}`.trim();







            btn.textContent = item.char;







            btn.addEventListener('click', () => {







                if (emojiSelectCallback) {







                    emojiSelectCallback(item.char);







                }







                closeEmojiPicker();







            });







        }















        serverEmojiGrid.appendChild(btn);







    });







}















// ───────────────────── Channel Link Picker Logic (Category -> Channel) ─────────────────────







let channelPickerCallback = null;







let channelPickerActiveCategory = null;















function openChannelLinkPicker(triggerEl, callback) {







    channelPickerCallback = callback;







    channelPickerActiveCategory = null;







    const clPopover = document.getElementById('channelLinkPopover');







    const clSearchInput = document.getElementById('channelLinkSearchInput');







    if (!clPopover) return;















    const rect = triggerEl.getBoundingClientRect();







    const popoverWidth = 370;







    const popoverHeight = 380;















    let left = rect.left;







    if (left + popoverWidth > window.innerWidth - 20) {







        left = window.innerWidth - popoverWidth - 20;







    }















    let top = rect.bottom + 8;







    if (top + popoverHeight > window.innerHeight - 20) {







        top = rect.top - popoverHeight - 8;







    }















    clPopover.style.position = 'fixed';







    clPopover.style.left = `${Math.max(10, Math.round(left))}px`;







    clPopover.style.top = `${Math.max(10, Math.round(top))}px`;







    clPopover.style.bottom = 'auto';







    clPopover.style.right = 'auto';







    clPopover.classList.add('open');















    if (clSearchInput) {







        clSearchInput.value = '';







        clSearchInput.focus();







    }







    renderChannelPickerContent();







}















function closeChannelLinkPicker() {







    const clPopover = document.getElementById('channelLinkPopover');







    if (clPopover) clPopover.classList.remove('open');







    channelPickerActiveCategory = null;







}















function renderChannelPickerContent() {







    const clBody = document.getElementById('channelLinkBody');







    const clSearchInput = document.getElementById('channelLinkSearchInput');







    if (!clBody) return;















    if (!currentGuildChannels || currentGuildChannels.length === 0) {







        clBody.innerHTML = `







            <div class="cl-empty-state">







                <div style="font-size: 20px; margin-bottom: 6px;">📁</div>







                <div style="font-weight: 600; color: #e2e8f0; margin-bottom: 4px;">No channels loaded</div>







                <div>Please select a Discord server first to browse channels.</div>







            </div>`;







        return;







    }















    const query = (clSearchInput ? clSearchInput.value : '').trim().toLowerCase();















    // 1. If searching, filter all channels across all categories







    if (query) {







        const matches = currentGuildChannels.filter(c => 







            c.name.toLowerCase().includes(query) || 







            (c.category && c.category.toLowerCase().includes(query)) ||







            String(c.id).includes(query)







        );















        if (matches.length === 0) {







            clBody.innerHTML = `







                <div class="cl-empty-state">







                    <div>No channels matching "<b>${escapeHtml(query)}</b>"</div>







                </div>`;







            return;







        }















        let html = '';







        matches.forEach(c => {







            html += `







                <div class="cl-channel-item" data-chan-id="${c.id}" title="Click to insert #${escapeHtml(c.name)}">







                    <div class="cl-channel-left">







                        <span class="cl-channel-hash">#</span>







                        <span>${escapeHtml(c.name)}</span>







                    </div>







                    <span class="cl-channel-badge">${escapeHtml(c.category || 'General')}</span>







                </div>`;







        });







        clBody.innerHTML = html;







        attachChannelClickEvents();







        return;







    }















    // 2. If category is selected, show channels in that category







    if (channelPickerActiveCategory !== null) {







        const catChannels = currentGuildChannels.filter(c => 







            (c.category || 'General / Uncategorized') === channelPickerActiveCategory







        );















        let html = `







            <div class="cl-header-nav">







                <button type="button" class="cl-back-btn" id="clBackToCatsBtn">







                    <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><polyline points="15 18 9 12 15 6"></polyline></svg>







                    Categories







                </button>







                <span class="cl-active-cat-name" title="${escapeHtml(channelPickerActiveCategory)}">







                    📁 ${escapeHtml(channelPickerActiveCategory)}







                </span>







            </div>`;















        if (catChannels.length === 0) {







            html += `<div class="cl-empty-state">No text channels in this category.</div>`;







        } else {







            catChannels.forEach(c => {







                html += `







                    <div class="cl-channel-item" data-chan-id="${c.id}" title="Click to insert #${escapeHtml(c.name)}">







                        <div class="cl-channel-left">







                            <span class="cl-channel-hash">#</span>







                            <span>${escapeHtml(c.name)}</span>







                        </div>







                        <span class="cl-channel-badge">Select</span>







                    </div>`;







            });







        }















        clBody.innerHTML = html;















        const backBtn = document.getElementById('clBackToCatsBtn');







        if (backBtn) {







            backBtn.addEventListener('click', (e) => {







                e.preventDefault();







                e.stopPropagation();







                channelPickerActiveCategory = null;







                renderChannelPickerContent();







            });







        }







        attachChannelClickEvents();







        return;







    }















    // 3. Otherwise show Category List







    const categoriesMap = {};







    currentGuildChannels.forEach(c => {







        const cat = c.category || 'General / Uncategorized';







        if (!categoriesMap[cat]) categoriesMap[cat] = [];







        categoriesMap[cat].push(c);







    });















    let catHtml = '';







    for (const [catName, chList] of Object.entries(categoriesMap)) {







        catHtml += `







            <div class="cl-category-item" data-cat-name="${escapeHtml(catName)}">







                <div class="cl-category-left">







                    <span>📁</span>







                    <span>${escapeHtml(catName)}</span>







                </div>







                <div style="display: flex; align-items: center; gap: 8px;">







                    <span class="cl-category-count">${chList.length} channel${chList.length === 1 ? '' : 's'}</span>







                    <span class="cl-category-arrow">›</span>







                </div>







            </div>`;







    }















    clBody.innerHTML = catHtml;















    // Attach category clicks







    clBody.querySelectorAll('.cl-category-item').forEach(item => {







        item.addEventListener('click', (e) => {







            e.preventDefault();







            e.stopPropagation();







            channelPickerActiveCategory = item.getAttribute('data-cat-name');







            renderChannelPickerContent();







        });







    });







}















function attachChannelClickEvents() {







    const clBody = document.getElementById('channelLinkBody');







    if (!clBody) return;















    clBody.querySelectorAll('.cl-channel-item').forEach(item => {







        item.addEventListener('click', (e) => {







            e.preventDefault();







            e.stopPropagation();







            const cid = item.getAttribute('data-chan-id');







            const chObj = currentGuildChannels.find(c => String(c.id) === String(cid));







            if (chObj && channelPickerCallback) {







                channelPickerCallback(chObj);







            }







            closeChannelLinkPicker();







        });







    });







}















// Global popover close & search listeners







document.addEventListener('DOMContentLoaded', () => {







    const clCloseBtn = document.getElementById('channelLinkCloseBtn');







    if (clCloseBtn) clCloseBtn.addEventListener('click', closeChannelLinkPicker);















    const clSearchInput = document.getElementById('channelLinkSearchInput');







    if (clSearchInput) {







        clSearchInput.addEventListener('input', () => {







            renderChannelPickerContent();







        });







    }















    document.addEventListener('click', (e) => {







        const popover = document.getElementById('channelLinkPopover');







        if (popover && popover.classList.contains('open')) {







            if (!popover.contains(e.target) && !e.target.closest('.resp-channel-picker-btn, [id$="ChannelPickerBtn"]')) {







                closeChannelLinkPicker();







            }







        }







    });















    document.addEventListener('keydown', (e) => {







        if (e.key === 'Escape') {







            closeChannelLinkPicker();







        }







    });







});























// ───────────────────── Rich Visual Emoji Editor Engine (Ticket King Style) ─────────────────────















function sanitizeRawMarkdown(raw) {







    if (!raw) return '';







    let s = String(raw);







    s = s.replace(/<img[^>]*data-emoji="([^"]+)"[^>]*>/gi, '$1');







    s = s.replace(/<img[^>]*src="https:\/\/cdn\.discordapp\.com\/emojis\/([0-9]+)\.(png|gif)[^"]*"[^>]*>/gi, '<:emoji:$1>');







    s = s.replace(/\s*[0-9]+>"\s*src="https:\/\/cdn\.discordapp\.com\/emojis\/[0-9]+\.(png|gif)[^"]*"\s*alt="[^"]*"\s*title="[^"]*"\s*contenteditable="false">\s*/gi, ' ');







    return s;







}















function rawMarkdownToRichHtml(raw) {







    if (!raw) return '';







    let s = sanitizeRawMarkdown(raw);







    s = s.replace(/&/g, '&amp;')







        .replace(/</g, '&lt;')







        .replace(/>/g, '&gt;');















    // Single unified regex matching:







    // 1. &lt;a:name:id&gt;







    // 2. &lt;:name:id&gt;







    // 3. :name:







    // 4. Standalone snowflake IDs [0-9]{15,22}







    const emojiRegex = /(&lt;a:([a-zA-Z0-9_]+):([0-9]{15,22})&gt;|&lt;:([a-zA-Z0-9_]+):([0-9]{15,22})&gt;|:([a-zA-Z0-9_]+):|(?<!\w)([0-9]{15,22})(?!\w))/g;















    s = s.replace(emojiRegex, (match, full, animName, animId, staticName, staticId, colonName, pureId) => {







        if (animName && animId) {







            const code = `<a:${animName}:${animId}>`;







            const url = `https://cdn.discordapp.com/emojis/${animId}.gif?size=48&quality=lossless`;







            return `<img class="editor-inline-emoji animated" data-emoji="${code}" src="${url}" alt="${animName}" title=":${animName}:" contenteditable="false">`;







        }







        if (staticName && staticId) {







            let isAnim = false;







            let finalName = staticName;







            if (typeof currentServerEmojis !== 'undefined' && Array.isArray(currentServerEmojis)) {







                const found = currentServerEmojis.find(e => String(e.id) === staticId);







                if (found) {







                    isAnim = !!found.animated;







                    finalName = found.name;







                }







            }







            const code = isAnim ? `<a:${finalName}:${staticId}>` : `<:${finalName}:${staticId}>`;







            const ext = isAnim ? 'gif?size=48&quality=lossless' : 'png?size=48';







            const clazz = isAnim ? 'editor-inline-emoji animated' : 'editor-inline-emoji';







            const url = `https://cdn.discordapp.com/emojis/${staticId}.${ext}`;







            return `<img class="${clazz}" data-emoji="${code}" src="${url}" alt="${finalName}" title=":${finalName}:" contenteditable="false">`;







        }







        if (colonName && typeof currentServerEmojis !== 'undefined' && Array.isArray(currentServerEmojis) && currentServerEmojis.length) {







            const found = currentServerEmojis.find(e => e.name && e.name.toLowerCase() === colonName.toLowerCase());







            if (found) {







                const isAnim = !!found.animated;







                const code = found.code || (isAnim ? `<a:${found.name}:${found.id}>` : `<:${found.name}:${found.id}>`);







                const clazz = isAnim ? 'editor-inline-emoji animated' : 'editor-inline-emoji';







                const ext = isAnim ? 'gif?size=48&quality=lossless' : 'png?size=48';







                const url = found.url || `https://cdn.discordapp.com/emojis/${found.id}.${ext}`;







                return `<img class="${clazz}" data-emoji="${code}" src="${url}" alt="${found.name}" title=":${found.name}:" contenteditable="false">`;







            }







        }







        if (pureId) {







            let isAnim = false;







            let emName = 'custom_emoji';







            let url = `https://cdn.discordapp.com/emojis/${pureId}.png?size=48`;







            if (typeof currentServerEmojis !== 'undefined' && Array.isArray(currentServerEmojis)) {







                const found = currentServerEmojis.find(e => String(e.id) === pureId);







                if (found) {







                    isAnim = !!found.animated;







                    emName = found.name;







                    const ext = isAnim ? 'gif?size=48&quality=lossless' : 'png?size=48';







                    url = found.url || `https://cdn.discordapp.com/emojis/${pureId}.${ext}`;







                }







            }







            const code = isAnim ? `<a:${emName}:${pureId}>` : `<:${emName}:${pureId}>`;







            const clazz = isAnim ? 'editor-inline-emoji animated' : 'editor-inline-emoji';







            return `<img class="${clazz}" data-emoji="${code}" src="${url}" alt="${emName}" title=":${emName}:" contenteditable="false">`;







        }







        return match;







    });















    // Line breaks to <br>







    return s.replace(/\n/g, '<br>');







}















function richHtmlToRawMarkdown(el) {
    if (!el) return '';
    let target = el;
    if (typeof el === 'string') {
        const div = document.createElement('div');
        div.innerHTML = el;
        target = div;
    }
    let result = '';
    function traverse(node) {
        if (!node) return;
        if (node.nodeType === 3) { // Node.TEXT_NODE
            result += node.nodeValue;
        } else if (node.nodeType === 1) { // Node.ELEMENT_NODE
            if (node.tagName === 'IMG') {
                const dataEmoji = node.getAttribute('data-emoji') || node.getAttribute('data-char');
                if (dataEmoji) {
                    result += dataEmoji;
                } else if (node.getAttribute('alt')) {
                    result += node.getAttribute('alt');
                } else {
                    const src = node.getAttribute('src') || '';
                    const m = src.match(/cdn\.discordapp\.com\/emojis\/([0-9]+)\.(png|gif)/);
                    if (m) {
                        result += `<:emoji:${m[1]}>`;
                    }
                }
            } else if (node.tagName === 'SVG' || (node.classList && (node.classList.contains('discord-custom-emoji') || node.classList.contains('editor-inline-emoji')))) {
                const emojiVal = node.getAttribute('data-emoji') || node.getAttribute('data-char') || node.getAttribute('alt') || node.getAttribute('title');
                if (emojiVal) {
                    result += emojiVal;
                }
            } else if (node.tagName === 'BR') {
                result += '\n';
            } else if (node.tagName === 'DIV' || node.tagName === 'P') {
                if (result.length > 0 && !result.endsWith('\n')) {
                    result += '\n';
                }
                if (node.childNodes) {
                    for (const child of node.childNodes) traverse(child);
                }
                return;
            } else {
                if (node.childNodes) {
                    for (const child of node.childNodes) traverse(child);
                }
                return;
            }
        }
    }
    if (target.childNodes) {
        for (const child of target.childNodes) traverse(child);
    }
    return (typeof sanitizeRawMarkdown === 'function') ? sanitizeRawMarkdown(result) : result;
}

function getCaretCharacterOffset(root) {







    if (!root) return null;







    const sel = window.getSelection();







    if (!sel || !sel.rangeCount) return null;







    const range = sel.getRangeAt(0);







    if (!root.contains(range.startContainer)) return null;















    let offset = 0;







    let found = false;















    function walk(node) {







        if (found) return;















        if (node === range.startContainer) {







            if (node.nodeType === Node.TEXT_NODE) {







                offset += range.startOffset;







            } else if (node.nodeType === Node.ELEMENT_NODE) {







                for (let i = 0; i < range.startOffset && i < node.childNodes.length; i++) {







                    const child = node.childNodes[i];







                    if (child.nodeType === Node.TEXT_NODE) {







                        offset += child.nodeValue.length;







                    } else if (child.tagName === 'IMG' || child.tagName === 'BR') {







                        offset += 1;







                    } else {







                        offset += getNodeLength(child);







                    }







                }







            }







            found = true;







            return;







        }















        if (node.nodeType === Node.TEXT_NODE) {







            offset += node.nodeValue.length;







        } else if (node.nodeType === Node.ELEMENT_NODE) {







            if (node.tagName === 'IMG' || node.tagName === 'BR') {







                offset += 1;







            } else {







                for (let i = 0; i < node.childNodes.length; i++) {







                    walk(node.childNodes[i]);







                    if (found) return;







                }







            }







        }







    }















    function getNodeLength(node) {







        if (node.nodeType === Node.TEXT_NODE) return node.nodeValue.length;







        if (node.tagName === 'IMG' || node.tagName === 'BR') return 1;







        let len = 0;







        for (let i = 0; i < node.childNodes.length; i++) len += getNodeLength(node.childNodes[i]);







        return len;







    }















    walk(root);







    return found ? offset : null;







}















function setCaretCharacterOffset(root, targetOffset) {







    if (!root) return null;







    if (typeof targetOffset !== 'number' || targetOffset < 0) return null;







    const range = document.createRange();







    let currentOffset = 0;







    let found = false;















    function walk(node) {







        if (found) return;















        if (node.nodeType === Node.TEXT_NODE) {







            const len = node.nodeValue.length;







            if (currentOffset + len >= targetOffset) {







                const subOffset = Math.max(0, Math.min(targetOffset - currentOffset, len));







                range.setStart(node, subOffset);







                range.setEnd(node, subOffset);







                found = true;







                return;







            }







            currentOffset += len;







        } else if (node.nodeType === Node.ELEMENT_NODE) {







            if (node.tagName === 'IMG' || node.tagName === 'BR') {







                if (currentOffset + 1 >= targetOffset) {







                    if (targetOffset === currentOffset) {







                        range.setStartBefore(node);







                    } else {







                        range.setStartAfter(node);







                    }







                    range.collapse(true);







                    found = true;







                    return;







                }







                currentOffset += 1;







            } else {







                for (let i = 0; i < node.childNodes.length; i++) {







                    walk(node.childNodes[i]);







                    if (found) return;







                }







            }







        }







    }















    walk(root);















    if (!found) {







        range.selectNodeContents(root);







        range.collapse(false);







    }















    return range;







}















function insertEmojiOrTextIntoRichEditor(richEl, val) {







    if (!richEl) return;















    let range = null;















    // 1. Try saved range if it's still attached to DOM and inside richEl







    if (richEl._savedRange && richEl.contains(richEl._savedRange.startContainer)) {







        range = richEl._savedRange.cloneRange();







    } else if (typeof richEl._savedOffset === 'number') {







        // 2. Restore using saved character offset







        range = setCaretCharacterOffset(richEl, richEl._savedOffset);







    } else {







        // 3. Fallback to current selection if inside richEl







        const sel = window.getSelection();







        if (sel && sel.rangeCount && richEl.contains(sel.anchorNode)) {







            range = sel.getRangeAt(0).cloneRange();







        }







    }















    // 4. Fallback to end of editor (NEVER to the start at 0!)







    if (!range || !richEl.contains(range.startContainer)) {







        range = document.createRange();







        range.selectNodeContents(richEl);







        range.collapse(false);







    }















    // Capture the editor's scroll position before focus







    const savedScrollTop = (typeof richEl._savedScrollTop === 'number') ? richEl._savedScrollTop : richEl.scrollTop;















    try {







        richEl.focus({ preventScroll: true });







    } catch (e) {







        richEl.focus();







    }















    const sel = window.getSelection();







    if (sel) {







        sel.removeAllRanges();







        sel.addRange(range);







    }















    range.deleteContents();















    val = String(val).trim();







    let animMatch = val.match(/^<a:([a-zA-Z0-9_]+):([0-9]{15,22})>$/);







    let staticMatch = val.match(/^<:([a-zA-Z0-9_]+):([0-9]{15,22})>$/);















    if (!animMatch && !staticMatch) {







        const colonMatch = val.match(/^:([a-zA-Z0-9_]+):$/);







        if (colonMatch && typeof currentServerEmojis !== 'undefined' && currentServerEmojis) {







            const found = currentServerEmojis.find(e => e.name && e.name.toLowerCase() === colonMatch[1].toLowerCase());







            if (found) {







                if (found.animated) {







                    animMatch = [val, found.name, found.id];







                } else {







                    staticMatch = [val, found.name, found.id];







                }







            }







        }







    }















    if (!animMatch && !staticMatch && /^[0-9]{15,22}$/.test(val)) {







        let isAnim = false;







        let emName = 'custom_emoji';







        if (typeof currentServerEmojis !== 'undefined' && Array.isArray(currentServerEmojis)) {







            const found = currentServerEmojis.find(e => String(e.id) === val);







            if (found) {







                isAnim = !!found.animated;







                emName = found.name;







            }







        }







        if (isAnim) {







            animMatch = [val, emName, val];







        } else {







            staticMatch = [val, emName, val];







        }







    }















    let nodeToInsertAfter = null;







    let createdImg = null;















    if (animMatch || staticMatch) {







        const isAnim = Boolean(animMatch);







        const name = isAnim ? animMatch[1] : staticMatch[1];







        const id = isAnim ? animMatch[2] : staticMatch[2];







        const emojiCode = isAnim ? `<a:${name}:${id}>` : `<:${name}:${id}>`;







        const url = `https://cdn.discordapp.com/emojis/${id}.${isAnim ? 'gif' : 'png'}?size=48&quality=lossless`;







        







        const img = document.createElement('img');







        img.className = `editor-inline-emoji${isAnim ? ' animated' : ''}`;







        img.setAttribute('data-emoji', emojiCode);







        img.src = url;







        img.alt = emojiCode;







        img.title = `:${name}:`;







        img.contentEditable = 'false';







        







        range.insertNode(img);















        const space = document.createTextNode(' ');







        if (img.nextSibling) {







            img.parentNode.insertBefore(space, img.nextSibling);







        } else {







            img.parentNode.appendChild(space);







        }







        nodeToInsertAfter = space;







        createdImg = img;







    } else {







        const textNode = document.createTextNode(val + ' ');







        range.insertNode(textNode);







        nodeToInsertAfter = textNode;







    }















    if (nodeToInsertAfter) {







        range.setStartAfter(nodeToInsertAfter);







        range.setEndAfter(nodeToInsertAfter);







        if (sel) {







            sel.removeAllRanges();







            sel.addRange(range);







        }















        // Keep scroll and smoothly bring inserted emoji into view without jumping to line 1







        if (createdImg && typeof createdImg.scrollIntoView === 'function') {







            createdImg.scrollIntoView({ block: 'nearest', inline: 'nearest' });







        } else if (nodeToInsertAfter.parentElement && typeof nodeToInsertAfter.parentElement.scrollIntoView === 'function') {







            nodeToInsertAfter.parentElement.scrollIntoView({ block: 'nearest', inline: 'nearest' });







        } else {







            richEl.scrollTop = savedScrollTop;







        }







    }















    richEl._savedScrollTop = richEl.scrollTop;







    richEl._savedRange = range.cloneRange();







    const newOff = getCaretCharacterOffset(richEl);







    if (newOff !== null) {







        richEl._savedOffset = newOff;







    }







    richEl.dispatchEvent(new Event('input', { bubbles: true }));







}















function attachRichEmojiEditor(targetId, isSingleLine = false) {







    const targetEl = (typeof targetId === 'string') ? document.getElementById(targetId) : targetId;







    const actualId = targetEl ? (targetEl.id || (typeof targetId === 'string' ? targetId : '')) : '';







    if (!targetEl) return null;







    if (targetEl.dataset.richEditorReady) {







        return document.getElementById(actualId + '_rich');







    }







    targetEl.dataset.richEditorReady = "true";







    targetEl.style.display = 'none';















    const richEl = document.createElement('div');







    richEl.id = actualId + '_rich';







    richEl.className = 'rich-emoji-editor' + (isSingleLine ? ' single-line' : '');







    richEl.contentEditable = 'true';







    richEl.spellcheck = false;







    richEl.setAttribute('autocorrect', 'off');







    richEl.setAttribute('autocapitalize', 'off');















    if (targetEl.placeholder) {







        richEl.setAttribute('data-placeholder', targetEl.placeholder);







    }















    targetEl.parentNode.insertBefore(richEl, targetEl.nextSibling);















    // Initial render







    richEl.innerHTML = rawMarkdownToRichHtml(targetEl.value || '');















    function saveRichRange() {







        richEl._savedScrollTop = richEl.scrollTop;







        const sel = window.getSelection();







        if (sel && sel.rangeCount && richEl.contains(sel.anchorNode)) {







            richEl._savedRange = sel.getRangeAt(0).cloneRange();







            const off = getCaretCharacterOffset(richEl);







            if (off !== null) {







                richEl._savedOffset = off;







            }







        }







    }















    richEl.addEventListener('keyup', saveRichRange);







    richEl.addEventListener('mouseup', saveRichRange);







    richEl.addEventListener('touchend', saveRichRange);







    richEl.addEventListener('input', saveRichRange);







    richEl.addEventListener('focus', saveRichRange);







    richEl.addEventListener('scroll', () => {







        richEl._savedScrollTop = richEl.scrollTop;







    });















    document.addEventListener('selectionchange', () => {







        if (document.activeElement === richEl) {







            saveRichRange();







        }







    });















    if (isSingleLine) {







        richEl.addEventListener('keydown', (e) => {







            if (e.key === 'Enter') {







                e.preventDefault();







                richEl.blur();







            }







        });







    }















    richEl.addEventListener('input', () => {







        saveRichRange();







        const raw = richHtmlToRawMarkdown(richEl);







        targetEl.value = raw;







        targetEl.dispatchEvent(new Event('input', { bubbles: true }));







    });















    richEl.addEventListener('paste', (e) => {







        e.preventDefault();







        const text = (e.clipboardData || window.clipboardData).getData('text');







        if (!text) return;







        const html = rawMarkdownToRichHtml(text);







        document.execCommand('insertHTML', false, html);







        saveRichRange();







        const raw = richHtmlToRawMarkdown(richEl);







        targetEl.value = raw;







        targetEl.dispatchEvent(new Event('input', { bubbles: true }));







    });















    richEl.addEventListener('blur', () => {







        saveRichRange();







        const raw = richHtmlToRawMarkdown(richEl);







        targetEl.value = raw;







    });















    targetEl._syncToRich = function() {







        richEl.innerHTML = rawMarkdownToRichHtml(targetEl.value || '');







    };















    return richEl;







}















function initAllRichEmojiEditors() {







    attachRichEmojiEditor('ticketDescInput');







    attachRichEmojiEditor('ticketTitleInput', true);







    [1, 2, 3, 4].forEach(n => attachRichEmojiEditor('ticketBtn' + n, true));
    attachRichEmojiEditor('ticketDmTitleInput', true);
    attachRichEmojiEditor('ticketDmDescInput');







    attachRichEmojiEditor('levelMessageInput');







    attachRichEmojiEditor('rrDescInput');







    attachRichEmojiEditor('rrTitleInput', true);







    attachRichEmojiEditor('rrFooterInput', true);







    attachRichEmojiEditor('annContentInput');







    attachRichEmojiEditor('annTitleInput', true);







    attachRichEmojiEditor('annFooterInput', true);







    attachRichEmojiEditor('autoReactEmojiInput', true);







    attachRichEmojiEditor('autoRespEmojiInput', true);







    attachRichEmojiEditor('autoRespTextInput', true);







    attachRichEmojiEditor('resp_ai_thinking', true);







        attachRichEmojiEditor('welcomeHeaderText', true);
        attachRichEmojiEditor('welcomeTitleInput', true);
    attachRichEmojiEditor('welcomeMsgInput');
    attachRichEmojiEditor('farewellHeaderText', true);
    attachRichEmojiEditor('farewellTitleInput', true);
    attachRichEmojiEditor('farewellMsgInput');
    attachRichEmojiEditor('firstWelcomeTitleInput', true);







    attachRichEmojiEditor('firstWelcomeMsgInput');
    attachRichEmojiEditor('joinAnnounceMsgInput');







    attachRichEmojiEditor('vipDirectDmContent');







    attachRichEmojiEditor('vipInviteMsgContent');







    attachRichEmojiEditor('gwPrizeInput', true);







    attachRichEmojiEditor('gwDescInput');







    attachRichEmojiEditor('gwWinnerTitle', true);
    attachRichEmojiEditor('gwWinnerMessage');
    attachRichEmojiEditor('gwWinnerPing', true);
    attachRichEmojiEditor('gwClaimPing', true);
    attachRichEmojiEditor('gwClaimTitle', true);
    attachRichEmojiEditor('gwClaimMessage');







    attachRichEmojiEditor('gwRerollTitle', true);







    attachRichEmojiEditor('gwRerollMessage');







    attachRichEmojiEditor('gwRerollPing', true);
    attachRichEmojiEditor('gwNoEntriesMessage');
    attachRichEmojiEditor('gwParticipantsHeader', true);
    attachRichEmojiEditor('gwParticipantsEmpty');
    attachRichEmojiEditor('gwLogCreatedTitle', true);
    attachRichEmojiEditor('gwLogCreatedMessage');
    attachRichEmojiEditor('gwLogConcludedTitle', true);
    attachRichEmojiEditor('gwLogConcludedMessage');
    attachRichEmojiEditor('gwLogRerollTitle', true);
    attachRichEmojiEditor('gwLogRerollMessage');
    attachRichEmojiEditor('gwReqSubmittedMessage', true);
    attachRichEmojiEditor('gwReqApprovalTitle', true);
    attachRichEmojiEditor('gwReqApprovalMessage');
    attachRichEmojiEditor('gwReqApprovedMessage', true);
    attachRichEmojiEditor('gwReqRejectedMessage', true);

    // Applications Studio Rich Emoji Editors
    attachRichEmojiEditor('appPanelTitleInput', true);
    attachRichEmojiEditor('appPanelDescInput');
    attachRichEmojiEditor('appPanelFooterInput', true);
    attachRichEmojiEditor('appButtonLabelInput', true);
    attachRichEmojiEditor('appIntroTitleInput', true);
    attachRichEmojiEditor('appIntroDescInput');
    attachRichEmojiEditor('appApprovedTitleInput', true);
    attachRichEmojiEditor('appApprovedDescInput');
    attachRichEmojiEditor('appRejectedTitleInput', true);
    attachRichEmojiEditor('appRejectedDescInput');















    document.querySelectorAll('input[id^="resp_"]').forEach(inp => {







        attachRichEmojiEditor(inp.id, true);







    });







    document.querySelectorAll('.rr-emoji-input').forEach(inp => {







        attachRichEmojiEditor(inp.id, true);







    });







}















function syncAllRichEmojiEditors() {







    document.querySelectorAll('[data-rich-editor-ready="true"]').forEach(el => {







        if (typeof el._syncToRich === 'function') {







            el._syncToRich();







        }







    });







}















// ───────────────────── Anti-Nuke Logic ─────────────────────







function updateAntinukeBadge(isActive) {







    const badge = document.getElementById('antinukeStatusBadge');







    const banner = document.getElementById('masterPausedBanner');







    const protectedContainer = document.getElementById('secProtectedControls');







    if (badge) {







        if (isActive) {







            badge.className = 'status-pill active';







            badge.innerHTML = '<span class="status-pulse"></span> Active Protection';







        } else {







            badge.className = 'status-pill inactive';







            badge.innerHTML = '<span class="status-pulse-off"></span> Paused';







        }







    }







    if (banner) {







        banner.style.display = isActive ? 'none' : 'flex';







    }







    if (protectedContainer) {







        protectedContainer.classList.toggle('sec-master-paused', !isActive);







    }







}























async function toggleAntinuke(e) {







    const isActive = e.target.checked;







    updateAntinukeBadge(isActive);







    try {







        await fetch(`/api/guild/${currentGuildId}/antinuke/toggle`, {







            method: 'POST',







            headers: { 'Content-Type': 'application/json' },







            body: JSON.stringify({ active: isActive })







        });







        showToast(isActive ? "🛡️ Master Anti-Nuke Engine Activated" : "⚠️ Master Anti-Nuke Engine Paused (All defenses halted)");







    } catch (err) {







        showToast("❌ Failed to toggle Anti-Nuke state");







    }







}























// ───────────────────── Leveling Logic & Real-Time Discord Simulation ─────────────────────







async function loadLevelingSettings() {







    try {







        const resp = await fetch(`/api/guild/${currentGuildId}/leveling`);







        const data = await resp.json();







        const chanSelect = document.getElementById('levelChannelSelect');







        const targetVal = (data.channel !== undefined && data.channel !== null) ? String(data.channel) : "";







        if (chanSelect) {







            chanSelect.value = targetVal;







        }







        const msgInput = document.getElementById('levelMessageInput');







        if (msgInput) {







            msgInput.value = data.message || "";







        }







        const testChan = document.getElementById('testChannelSelect');







        if (testChan && !testChan.value && targetVal) {







            testChan.value = targetVal;







        }















        // Mode restoration







        const mode = data.mode || "both";







        const modeInput = document.getElementById('levelModeInput');







        if (modeInput) modeInput.value = mode;







        document.querySelectorAll('#levelModeGroup .mode-segment-btn').forEach(btn => {







            btn.classList.toggle('active', btn.dataset.mode === mode);







        });















        syncAllRichEmojiEditors();

        // Level-Up Milestone Card Wallpaper
        const luStatus = document.getElementById('levelupBgStatus');
        const luPreviewWrap = document.getElementById('levelupBgPreviewWrap');
        const luPreviewImg = document.getElementById('levelupBgPreviewImg');
        const luBg = data.levelup_background || "";
        if (luBg) {
            if (luStatus) luStatus.textContent = "Custom Wallpaper Active";
            if (luPreviewWrap && luPreviewImg) {
                luPreviewWrap.style.display = 'block';
                luPreviewImg.src = luBg;
            }
        } else {
            if (luStatus) luStatus.textContent = "Default Theme Active";
            if (luPreviewWrap) luPreviewWrap.style.display = 'none';
        }

        // Rank Progression Card Wallpaper (/rank)
        const bgStatus = document.getElementById('rankBgStatus');
        const bgPreviewWrap = document.getElementById('rankBgPreviewWrap');
        const bgPreviewImg = document.getElementById('rankBgPreviewImg');
        const rkBg = data.rank_background || data.background || "";
        if (rkBg) {
            if (bgStatus) bgStatus.textContent = "Custom Wallpaper Active";
            if (bgPreviewWrap && bgPreviewImg) {
                bgPreviewWrap.style.display = 'block';
                bgPreviewImg.src = rkBg.startsWith('/') || rkBg.startsWith('http') ? rkBg : `/static/uploads/rank_backgrounds/${rkBg.split(/[\/\\]/).pop()}`;
            }
        } else {
            if (bgStatus) bgStatus.textContent = "Default Theme Active";
            if (bgPreviewWrap) bgPreviewWrap.style.display = 'none';
        }

        // Live preview of level card with active background wallpaper
        const lvlSimCard = document.getElementById('levelCardPreview');
        const activeCardBg = luBg || rkBg;
        if (lvlSimCard) {
            if (activeCardBg) {
                lvlSimCard.style.backgroundImage = `linear-gradient(rgba(12, 16, 26, 0.65), rgba(12, 16, 26, 0.75)), url("${activeCardBg}")`;
                lvlSimCard.style.backgroundSize = 'cover';
                lvlSimCard.style.backgroundPosition = 'center';
            } else {
                lvlSimCard.style.backgroundImage = '';
                lvlSimCard.style.backgroundSize = '';
                lvlSimCard.style.backgroundPosition = '';
            }
        }

        // Activity & Leaderboard Matrix Wallpapers
        try {
            const actResp = await fetch(`/api/guild/${currentGuildId}/activity-cards`);
            const actData = await actResp.json();
            if (actData.success) {
                const lbStatus = document.getElementById('leaderboardBgStatus');
                const lbWrap = document.getElementById('leaderboardBgPreviewWrap');
                const lbImg = document.getElementById('leaderboardBgPreviewImg');
                const lbBg = actData.leaderboard_card_background || "";
                if (lbBg) {
                    if (lbStatus) lbStatus.textContent = "Custom Wallpaper Active";
                    if (lbWrap && lbImg) {
                        lbWrap.style.display = 'block';
                        lbImg.src = lbBg;
                    }
                } else {
                    if (lbStatus) lbStatus.textContent = "Default Theme Active";
                    if (lbWrap) lbWrap.style.display = 'none';
                }

                const actStatus = document.getElementById('activityBgStatus');
                const actWrap = document.getElementById('activityBgPreviewWrap');
                const actImg = document.getElementById('activityBgPreviewImg');
                const aBg = actData.activity_card_background || "";
                if (aBg) {
                    if (actStatus) actStatus.textContent = "Custom Wallpaper Active";
                    if (actWrap && actImg) {
                        actWrap.style.display = 'block';
                        actImg.src = aBg;
                    }
                } else {
                    if (actStatus) actStatus.textContent = "Default Theme Active";
                    if (actWrap) actWrap.style.display = 'none';
                }

                const vcStatus = document.getElementById('vcBgStatus');
                const vcWrap = document.getElementById('vcBgPreviewWrap');
                const vcImg = document.getElementById('vcBgPreviewImg');
                const vcBg = actData.vc_card_background || "";
                if (vcBg) {
                    if (vcStatus) vcStatus.textContent = "Custom Wallpaper Active";
                    if (vcWrap && vcImg) {
                        vcWrap.style.display = 'block';
                        vcImg.src = vcBg;
                    }
                } else {
                    if (vcStatus) vcStatus.textContent = "Default Theme Active";
                    if (vcWrap) vcWrap.style.display = 'none';
                }

                // Invite Card Wallpaper in Leveling Module
                const invLvlStatus = document.getElementById('inviteLvlBgStatus');
                const invLvlWrap = document.getElementById('inviteLvlBgPreviewWrap');
                const invLvlImg = document.getElementById('inviteLvlBgPreviewImg');
                const invBg = actData.invite_card_background || "";
                if (invBg) {
                    if (invLvlStatus) invLvlStatus.textContent = "Custom Wallpaper Active";
                    if (invLvlWrap && invLvlImg) {
                        invLvlWrap.style.display = 'block';
                        invLvlImg.src = invBg;
                    }
                } else {
                    if (invLvlStatus) invLvlStatus.textContent = "Default Theme Active";
                    if (invLvlWrap) invLvlWrap.style.display = 'none';
                }

                // Music Player Card Wallpaper in Leveling Module
                const musicStatus = document.getElementById('musicBgStatus');
                const musicWrap = document.getElementById('musicBgPreviewWrap');
                const musicImg = document.getElementById('musicBgPreviewImg');
                const musicBg = actData.music_card_background || "";
                if (musicBg) {
                    if (musicStatus) musicStatus.textContent = "Custom Wallpaper Active";
                    if (musicWrap && musicImg) {
                        musicWrap.style.display = 'block';
                        musicImg.src = musicBg;
                    }
                } else {
                    if (musicStatus) musicStatus.textContent = "Default Theme Active";
                    if (musicWrap) musicWrap.style.display = 'none';
                }
            }
        } catch (ae) {
            console.warn("Could not load activity card wallpapers:", ae);
        }

        updateLevelPreview();







    } catch (err) {







        console.error("Error loading leveling settings:", err);







    }







}















async function saveLeveling() {







    const sel = document.getElementById('levelChannelSelect');







    const chanVal = sel ? sel.value : "";







    const msgVal = document.getElementById('levelMessageInput').value;







    const modeVal = document.getElementById('levelModeInput') ? document.getElementById('levelModeInput').value : "both";







    const body = {







        channel: chanVal,







        message: msgVal,







        mode: modeVal







    };







    try {







        const resp = await fetch(`/api/guild/${currentGuildId}/leveling/update`, {







            method: 'POST',







            headers: { 'Content-Type': 'application/json' },







            body: JSON.stringify(body)







        });







        const res = await resp.json();







        if (res.success) {







            showToast("✅ Leveling settings saved!");







        } else {







            showToast(`❌ ${res.error || 'Failed to save leveling settings'}`);







        }







    } catch (e) {







        showToast("❌ Network error saving leveling settings");







    }







}















/**







 * Robust line-by-line Discord Markdown Parser.







 * Ensures headers (#, ##, ###) and subtext (-#) strictly apply to their specific line







 * without cascading or bleeding into subsequent lines!







 */







function renderDiscordMarkdown(rawText) {







    if (!rawText) return "";















    // Normalize newlines to \n and split strictly by line







    const lines = rawText.replace(/\r\n/g, '\n').replace(/\r/g, '\n').split('\n');







    let inMultiQuote = false;







    let htmlOutput = [];















    for (let i = 0; i < lines.length; i++) {







        let line = lines[i];















        // Multi-line quote >>> detection







        if (line.startsWith('>>>') || line.startsWith('&gt;&gt;&gt;')) {







            inMultiQuote = true;







            line = line.replace(/^(&gt;&gt;&gt;|>>>)\s*/, '');







        }















        // Clean HTML escape for security







        let processed = escapeHtml(line);















        // 1. Dynamic Variables







        processed = processed.replace(/\{user\}/gi, '<span class="discord-mention">@Alex</span>');
        processed = processed.replace(/\{mention\}/gi, '<span class="discord-mention">@Member</span>');
        processed = processed.replace(/\{server\}/gi, 'Server');
        processed = processed.replace(/\{level\}/g, '<span class="discord-level-badge">5</span>');
        processed = processed.replace(/\{user\}/g, '<span class="discord-mention">@Alex</span>');
        processed = processed.replace(/\{username\}/g, 'Alex');
        processed = processed.replace(/\{winners?\}/g, '<span class="discord-mention">@Tony Daddy</span>');
        processed = processed.replace(/\{prize\}/g, '<strong style="color: #facc15;">1M OWO</strong>');
        processed = processed.replace(/\{host\}/g, '<span class="discord-mention">@Tony Daddy</span>');
        processed = processed.replace(/\{rules(?:_link|_box)?\}/gi, '<span class="discord-channel-mention">#rules</span>');
        processed = processed.replace(/\{channel(?:_link|_box)?\}/gi, '<span class="discord-channel-mention">#welcome</span>');
        processed = processed.replace(/\{link:#?([^\}]+)\}/gi, '<span class="discord-channel-mention">#$1</span>');
        processed = processed.replace(/\{link\}/g, '<span style="color:#5865F2; text-decoration:underline;"># giveaways › 💬</span>');
        processed = processed.replace(/(?:&lt;|<)#([^>&]+)(?:&gt;|>)/g, '<span class="discord-channel-mention">#$1</span>');
        processed = processed.replace(/(?:&lt;|<)@!?([a-zA-Z0-9_.\-]+)(?:&gt;|>)/g, '<span class="discord-mention">@$1</span>');
        processed = processed.replace(/(?:^|[\s(])#([a-zA-Z0-9_\-]{2,32})(?=[\s).,!?]|$)/g, ' <span class="discord-channel-mention">#$1</span>');
        processed = processed.replace(/(?:^|[\s(])@([a-zA-Z0-9_.\-]{2,32})(?=[\s).,!?]|$)/g, ' <span class="discord-mention">@$1</span>');







        processed = processed.replace(/\{entries\}/g, '<strong>42</strong>');















        // 2. Custom & Server Discord Emojis (Unified single pass to prevent nested attribute corruption)







        const emojiUnifiedRegex = /(?:&lt;|<)a:([a-zA-Z0-9_]+):([0-9]+)(?:&gt;|>)|(?:&lt;|<):([a-zA-Z0-9_]+):([0-9]+)(?:&gt;|>)|:([a-zA-Z0-9_]+):/g;







        processed = processed.replace(emojiUnifiedRegex, (match, animName, animId, staticName, staticId, colonName) => {







            if (animName && animId) {







                return `<img class="discord-custom-emoji animated" src="https://cdn.discordapp.com/emojis/${animId}.gif?size=48&quality=lossless" alt="${animName}" title="${animName}">`;







            }







            if (staticName && staticId) {







                return `<img class="discord-custom-emoji" src="https://cdn.discordapp.com/emojis/${staticId}.png?size=48" alt="${staticName}" title="${staticName}">`;







            }







            if (colonName && typeof currentServerEmojis !== 'undefined' && Array.isArray(currentServerEmojis) && currentServerEmojis.length) {







                const found = currentServerEmojis.find(e => e.name && e.name.toLowerCase() === colonName.toLowerCase());







                if (found) {







                    const clazz = found.animated ? 'discord-custom-emoji animated' : 'discord-custom-emoji';







                    const ext = found.animated ? 'gif?size=48&quality=lossless' : 'png?size=48';







                    const url = found.url || `https://cdn.discordapp.com/emojis/${found.id}.${ext}`;







                    return `<img class="${clazz}" src="${url}" alt="${found.name}" title="${found.name}">`;







                }







            }







            return match;







        });















        // 3. Mentions







        processed = processed.replace(/&lt;@!?([0-9]+)&gt;/g, (match, uid) => {







            let name = 'User';







            if (typeof currentGuildMembers !== 'undefined' && currentGuildMembers.length) {







                const found = currentGuildMembers.find(m => m.id === uid);







                if (found) name = found.username;







            }







            return `<span class="discord-mention">@${escapeHtml(name)}</span>`;







        });







        // Numeric channel mentions: <#123456789>
        processed = processed.replace(/&lt;#([0-9]+)&gt;/g, (match, cid) => {
            let name = 'channel';
            if (typeof currentGuildChannels !== 'undefined' && currentGuildChannels.length) {
                const found = currentGuildChannels.find(c => c.id === cid);
                if (found) name = found.name;
            }
            return `<span class="discord-channel-mention">#${escapeHtml(name)}</span>`;
        });

        // Named channel mentions: <#announcements>, <#general>, <#rules>, <#♡.˚RULES˚.♡>
        processed = processed.replace(/&lt;#([^&>]+)&gt;/g, (match, chName) => {
            const cleanName = chName.replace(/^#+/, '').trim();
            return `<span class="discord-channel-mention">#${escapeHtml(cleanName)}</span>`;
        });

        // Named user mentions: <@Alex> or <@!Alex>
        processed = processed.replace(/&lt;@!?([^&>0-9][^&>]*)&gt;/g, (match, uName) => {
            const cleanName = uName.replace(/^@+/, '').trim();
            return `<span class="discord-mention">@${escapeHtml(cleanName)}</span>`;
        });

        // Standalone @mentions in text: @Alex or @User
        processed = processed.replace(/(^|[\s>(])@([a-zA-Z0-9_\-\.\u0080-\uFFFF]+)(?=[\s<).,!?;:]|$)/g, '$1<span class="discord-mention">@$2</span>');







        processed = processed.replace(/&lt;@&amp;([0-9]+)&gt;/g, (match, rid) => {







            let name = 'Role';







            if (typeof currentGuildRoles !== 'undefined' && currentGuildRoles.length) {







                const found = currentGuildRoles.find(r => r.id === rid);







                if (found) name = found.name;







            }







            return `<span class="discord-mention">@${escapeHtml(name)}</span>`;







        });







        processed = processed.replace(/@everyone/g, '<span class="discord-mention">@everyone</span>');







        processed = processed.replace(/@here/g, '<span class="discord-mention">@here</span>');















        // 4. Inline Code: `code`







        processed = processed.replace(/`([^`]+)`/g, '<code class="discord-inline-code">$1</code>');















        // 5. In-line text formatting







        // Bold Italic: ***text***







        processed = processed.replace(/\*\*\*(.*?)\*\*\*/g, '<strong><em>$1</em></strong>');







        // Bold: **text**







        processed = processed.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');







        // Underline: __text__







        processed = processed.replace(/__(.*?)__/g, '<u>$1</u>');







        // Italic: *text* or _text_







        processed = processed.replace(/(?<!\*)\*(?!\s)(.*?)(?<!\s)\*(?!\*)/g, '<em>$1</em>');







        processed = processed.replace(/(?<!\w)_(.*?)_(?!\w)/g, '<em>$1</em>');







        // Strikethrough: ~~text~~







        processed = processed.replace(/~~(.*?)~~/g, '<s>$1</s>');







        // Spoiler: ||text||







        processed = processed.replace(/\|\|(.*?)\|\|/g, '<span class="discord-spoiler" onclick="this.classList.toggle(\'revealed\')">$1</span>');















        // Markdown Hyperlinks: [label](url) -> bright-blue clickable text without hashtag box







        processed = processed.replace(/\[([^\]]+)\]\((https?:\/\/[^\s\)]+)\)/g, '<a href="$2" target="_blank" rel="noopener noreferrer" class="text-blue-400 hover:underline font-medium">$1</a>');















        // 6. Block-Level Line Rendering (Strictly line-by-line)







        const quoteMatch = line.match(/^\s*(?:&gt;|>)+\s*(.*)$/);







        const h3Match = line.match(/^\s*(?:([•\-\*]|\S+)\s+)?###\s+(.*)$/);







        const h2Match = line.match(/^\s*(?:([•\-\*]|\S+)\s+)?##\s+(.*)$/);







        const h1Match = line.match(/^\s*(?:([•\-\*]|\S+)\s+)?#\s+(.*)$/);







        const subtextLineMatch = line.match(/^\s*-#\s+(.*)$/);















        if (inMultiQuote) {







            htmlOutput.push(`<div class="discord-quote-line">${processed || '&nbsp;'}</div>`);







        } else if (quoteMatch) {







            let quoteContent = processed.replace(/^\s*(&gt;|>)+\s*/, '');







            htmlOutput.push(`<div class="discord-quote-line">${quoteContent || '&nbsp;'}</div>`);







        } else if (subtextLineMatch) {







            let content = processed.replace(/^\s*-#\s+/, '');







            htmlOutput.push(`<div class="discord-subtext">${content || '&nbsp;'}</div>`);







        } else if (h3Match) {







            let content = processed.replace(/^.*?(?:###\s+)/, '');







            let prefix = h3Match[1] ? escapeHtml(h3Match[1]) + ' ' : '';







            htmlOutput.push(`<div class="discord-h3">${prefix}${content || '&nbsp;'}</div>`);







        } else if (h2Match) {







            let content = processed.replace(/^.*?(?:##\s+)/, '');







            let prefix = h2Match[1] ? escapeHtml(h2Match[1]) + ' ' : '';







            htmlOutput.push(`<div class="discord-h2">${prefix}${content || '&nbsp;'}</div>`);







        } else if (h1Match) {







            let content = processed.replace(/^.*?(?:#\s+)/, '');







            let prefix = h1Match[1] ? escapeHtml(h1Match[1]) + ' ' : '';







            htmlOutput.push(`<div class="discord-h1">${prefix}${content || '&nbsp;'}</div>`);







        } else {







            // Apply inline subtext if line has bullet or prefix like • -# 1. General Rules or 🟡 -#







            let lineContent = processed.replace(/(?:^|([\s•\-*]|&gt;|>))\s*-#\s+(.*)$/, '$1<span class="discord-subtext">$2</span>');







            htmlOutput.push(`<div class="discord-line">${lineContent || '&nbsp;'}</div>`);







        }







    }















    return htmlOutput.join('');







}















function updateLevelPreview() {







    const input = document.getElementById('levelMessageInput');







    const preview = document.getElementById('levelPreviewBody');







    const mode = document.getElementById('levelModeInput') ? document.getElementById('levelModeInput').value : 'both';







    const textInputWrap = document.getElementById('levelTextInputWrapper');







    const cardPreview = document.getElementById('levelCardPreview');















    if (textInputWrap) textInputWrap.style.display = (mode === 'image') ? 'none' : 'block';







    if (preview) preview.style.display = (mode === 'image') ? 'none' : 'block';







    if (cardPreview) cardPreview.style.display = (mode === 'text') ? 'none' : 'block';















    if (!input || !preview) return;















    const raw = input.value || "🎉 LEVEL UP!\n**{user}** just advanced to **Level {level}**!";







    preview.innerHTML = renderDiscordMarkdown(raw);







    if (currentBotAvatar) {







        updateBotAvatars(currentBotAvatar);







    }







}















window.insertVariable = function (text) {







    const richEl = document.getElementById('levelMessageInput_rich');







    if (richEl) {







        insertEmojiOrTextIntoRichEditor(richEl, text);







        return;







    }







    const input = document.getElementById('levelMessageInput');







    if (!input) return;







    const start = input.selectionStart || input.value.length;







    const end = input.selectionEnd || input.value.length;







    input.value = input.value.substring(0, start) + text + input.value.substring(end);







    input.focus();







    input.selectionStart = input.selectionEnd = start + text.length;







    updateLevelPreview();







};















function escapeHtml(text) {







    if (!text) return '';







    return text







        .replace(/&/g, '&amp;')







        .replace(/</g, '&lt;')







        .replace(/>/g, '&gt;')







        .replace(/"/g, '&quot;')







        .replace(/'/g, '&#039;');







}















// ───────────────────── Anti-Abuse Logic ─────────────────────







let bannedWords = [];







async function loadAntiabuseSettings() {







    const resp = await fetch(`/api/guild/${currentGuildId}/antiabuse`);







    const data = await resp.json();







    bannedWords = data.words || [];







    renderTags('bannedWordsList', bannedWords, (w) => removeBannedWord(w));







    renderWhitelist('abuseWhitelistList', data.whitelist, 'antiabuse');







}















async function addBannedWord(word) {







    word = word.trim().toLowerCase();







    if (!word || bannedWords.includes(word)) return;







    bannedWords.push(word);







    document.getElementById('bannedWordInput').value = '';







    await fetch(`/api/guild/${currentGuildId}/antiabuse/words`, {







        method: 'POST',







        headers: { 'Content-Type': 'application/json' },







        body: JSON.stringify({ words: bannedWords })







    });







    renderTags('bannedWordsList', bannedWords, (w) => removeBannedWord(w));







    showToast("🚫 Word added to blacklist");







}















async function removeBannedWord(word) {







    bannedWords = bannedWords.filter(w => w !== word);







    await fetch(`/api/guild/${currentGuildId}/antiabuse/words`, {







        method: 'POST',







        headers: { 'Content-Type': 'application/json' },







        body: JSON.stringify({ words: bannedWords })







    });







    renderTags('bannedWordsList', bannedWords, (w) => removeBannedWord(w));







}















// ───────────────────── Privacy Logic ─────────────────────







let ignoredChannels = [];







let privacyChannelsList = [];







let privacyCategoriesList = [];















async function loadPrivacySettings() {







    try {







        const resp = await fetch(`/api/guild/${currentGuildId}/privacy`);







        const data = await resp.json();







        ignoredChannels = data.ignored || [];







        privacyChannelsList = data.channels || [];







        privacyCategoriesList = data.categories || [];















        // Update Lockdown Phase UI







        updateLockdownPhaseUI(Boolean(data.lockdown_active));















        // 1. Render tags for exempt channels







        renderTags('privacyIgnoredList', ignoredChannels.map(id => {







            const c = currentGuildChannels.find(ch => ch.id == id);







            return c ? `#${escapeHtml(c.name)}` : id;







        }), (name) => removePrivacyIgnored(name));















        // 2. Populate privacyChannelSelect (for exempting)







        const exemptSelect = document.getElementById('privacyChannelSelect');







        if (exemptSelect) {







            exemptSelect.innerHTML = '<option value="">Select a channel to exempt...</option>' +







                currentGuildChannels.filter(c => !ignoredChannels.includes(c.id)).map(c => `<option value="${c.id}"># ${escapeHtml(c.name)}</option>`).join('');







        }















        // 3. Populate Individual Channel Privacy Selects







        let publicChans = privacyChannelsList.filter(c => !c.is_private);







        let privateChans = privacyChannelsList.filter(c => c.is_private);















        if (publicChans.length === 0 && privateChans.length === 0 && currentGuildChannels.length > 0) {







            publicChans = currentGuildChannels.map(c => ({







                id: c.id,







                name: c.name,







                category: "Text Channels",







                is_private: false







            }));







        }















        const privChanSelect = document.getElementById('privChanSelect');







        if (privChanSelect) {







            if (publicChans.length > 0) {







                privChanSelect.innerHTML = '<option value="">Select public channel to lock...</option>' +







                    publicChans.map(c => `<option value="${c.id}"># ${escapeHtml(c.name)} (${escapeHtml(c.category || 'Text')})</option>`).join('');







            } else {







                privChanSelect.innerHTML = '<option value="" disabled>All channels are already private</option>';







            }







        }















        const unprivChanSelect = document.getElementById('unprivChanSelect');







        if (unprivChanSelect) {







            if (privateChans.length > 0) {







                unprivChanSelect.innerHTML = '<option value="">Select private channel to unlock...</option>' +







                    privateChans.map(c => `<option value="${c.id}">🔒 # ${escapeHtml(c.name)} (${escapeHtml(c.category || 'Text')})</option>`).join('');







            } else {







                unprivChanSelect.innerHTML = '<option value="" disabled>No private channels currently</option>';







            }







        }















        // 4. Populate Category Privacy Selects







        let publicCats = privacyCategoriesList.filter(c => !c.is_private);







        let privateCats = privacyCategoriesList.filter(c => c.is_private);















        if (publicCats.length === 0 && privateCats.length === 0 && currentGuildCategories.length > 0) {







            publicCats = currentGuildCategories.filter(c => !c.is_private);







            privateCats = currentGuildCategories.filter(c => c.is_private);







        }















        const privCatSelect = document.getElementById('privCatSelect');







        if (privCatSelect) {







            if (publicCats.length > 0) {







                privCatSelect.innerHTML = '<option value="">Select public category to lock...</option>' +







                    publicCats.map(c => `<option value="${c.id}">${escapeHtml(c.name)} (${c.channel_count || 0} channels)</option>`).join('');







            } else {







                privCatSelect.innerHTML = '<option value="" disabled>No public categories</option>';







            }







        }















        const unprivCatSelect = document.getElementById('unprivCatSelect');







        if (unprivCatSelect) {







            if (privateCats.length > 0) {







                unprivCatSelect.innerHTML = '<option value="">Select private category to unlock...</option>' +







                    privateCats.map(c => `<option value="${c.id}">🔒 ${escapeHtml(c.name)} (${c.channel_count || 0} channels)</option>`).join('');







            } else {







                unprivCatSelect.innerHTML = '<option value="" disabled>No private categories currently</option>';







            }







        }







    } catch (err) {







        console.error("Error loading privacy settings:", err);







    }







}















function updateLockdownPhaseUI(isActive) {







    const badge = document.getElementById('lockdownPhaseBadge');







    const banner = document.getElementById('lockdownAlertBanner');







    const card = document.getElementById('lockdownHeroCard');







    const unlockBtn = document.getElementById('unlockAllChannelsBtn');















    if (isActive) {







        if (badge) {







            badge.textContent = '🚨 LOCKDOWN PHASE ACTIVE';







            badge.style.background = 'rgba(239, 68, 68, 0.25)';







            badge.style.color = '#f87171';







            badge.style.borderColor = 'rgba(239, 68, 68, 0.5)';







            badge.classList.add('lockdown-active-pulse');







        }







        if (banner) banner.style.display = 'flex';







        if (card) {







            card.style.borderColor = 'rgba(239, 68, 68, 0.6)';







            card.style.boxShadow = '0 0 25px rgba(239, 68, 68, 0.2), inset 0 1px 0 rgba(255, 255, 255, 0.1)';







        }







        if (unlockBtn) {







            unlockBtn.style.boxShadow = '0 0 15px rgba(52, 211, 153, 0.35)';







            unlockBtn.style.borderColor = 'rgba(52, 211, 153, 0.6)';







            unlockBtn.style.color = '#34d399';







        }







    } else {







        if (badge) {







            badge.textContent = '🛡️ SERVER UNLOCKED (NORMAL)';







            badge.style.background = 'rgba(16, 185, 129, 0.15)';







            badge.style.color = '#34d399';







            badge.style.borderColor = 'rgba(16, 185, 129, 0.3)';







            badge.classList.remove('lockdown-active-pulse');







        }







        if (banner) banner.style.display = 'none';







        if (card) {







            card.style.borderColor = 'rgba(239, 68, 68, 0.3)';







            card.style.boxShadow = 'none';







        }







        if (unlockBtn) {







            unlockBtn.style.boxShadow = 'none';







            unlockBtn.style.borderColor = '';







            unlockBtn.style.color = '';







        }







    }







}















async function handleGlobalLockdown() {







    if (!ignoredChannels || ignoredChannels.length === 0) {







        return showToast('⚠️ You must set at least 1 Lockdown Exempt channel before locking down!');







    }







    if (!confirm("🚨 Are you sure you want to lock down the server?\n\nAll text channels will be hidden from @everyone except your exempt channels (which will become Read-Only).")) {







        return;







    }







    const btn = document.getElementById('initiateLockdownBtn');







    btn.disabled = true;







    const origHtml = btn.innerHTML;







    btn.innerHTML = `<span>⏳</span> Locking down...`;







    try {







        const resp = await fetch(`/api/guild/${currentGuildId}/privacy/lockdown`, { method: 'POST' });







        const data = await resp.json();







        if (data.success) {







            showToast(`🚨 Lockdown complete! ${data.privated} channels hidden, ${data.ignored} protected.`);







            updateLockdownPhaseUI(true);







            await loadPrivacySettings();







        } else {







            showToast(`❌ Error: ${data.error || 'Failed to initiate lockdown'}`);







        }







    } catch (e) {







        showToast("❌ Network error during lockdown");







    } finally {







        btn.disabled = false;







        btn.innerHTML = origHtml;







    }







}















async function handleUnlockAllChannels() {







    if (!confirm("🔓 Are you sure you want to unlock all channels across the entire server?")) {







        return;







    }







    const btn = document.getElementById('unlockAllChannelsBtn');







    btn.disabled = true;







    const origHtml = btn.innerHTML;







    btn.innerHTML = `<span>⏳</span> Unlocking...`;







    try {







        const resp = await fetch(`/api/guild/${currentGuildId}/privacy/unlock_all`, { method: 'POST' });







        const data = await resp.json();







        if (data.success) {







            showToast(`🔓 Server unlocked! Restored permissions for ${data.unlocked} channels.`);







            updateLockdownPhaseUI(false);







            await loadPrivacySettings();







        } else {







            showToast(`❌ Error: ${data.error || 'Failed to unlock channels'}`);







        }







    } catch (e) {







        showToast("❌ Network error during unlock all");







    } finally {







        btn.disabled = false;







        btn.innerHTML = origHtml;







    }







}















async function handlePrivChan() {







    const sel = document.getElementById('privChanSelect');







    const id = sel.value;







    if (!id) return showToast('⚠️ Select a public channel to lock');







    try {







        const resp = await fetch(`/api/guild/${currentGuildId}/privacy/channel`, {







            method: 'POST',







            headers: { 'Content-Type': 'application/json' },







            body: JSON.stringify({ channel_id: id, action: 'private' })







        });







        const data = await resp.json();







        if (data.success) {







            showToast(`🔒 #${data.channel_name} is now hidden/private`);







            await loadPrivacySettings();







        } else {







            showToast(`❌ Error: ${data.error}`);







        }







    } catch (e) {







        showToast("❌ Network error updating channel privacy");







    }







}















async function handleUnprivChan() {







    const sel = document.getElementById('unprivChanSelect');







    const id = sel.value;







    if (!id) return showToast('⚠️ Select a private channel to unlock');







    try {







        const resp = await fetch(`/api/guild/${currentGuildId}/privacy/channel`, {







            method: 'POST',







            headers: { 'Content-Type': 'application/json' },







            body: JSON.stringify({ channel_id: id, action: 'unprivate' })







        });







        const data = await resp.json();







        if (data.success) {







            showToast(`🔓 #${data.channel_name} is now public`);







            await loadPrivacySettings();







        } else {







            showToast(`❌ Error: ${data.error}`);







        }







    } catch (e) {







        showToast("❌ Network error updating channel privacy");







    }







}















async function handlePrivCat() {







    const sel = document.getElementById('privCatSelect');







    const id = sel.value;







    if (!id) return showToast('⚠️ Select a public category to lock');







    try {







        const resp = await fetch(`/api/guild/${currentGuildId}/privacy/category`, {







            method: 'POST',







            headers: { 'Content-Type': 'application/json' },







            body: JSON.stringify({ category_id: id, action: 'private' })







        });







        const data = await resp.json();







        if (data.success) {







            showToast(`🔒 Locked category "${data.category_name}" (${data.count} channels)`);







            await loadPrivacySettings();







        } else {







            showToast(`❌ Error: ${data.error}`);







        }







    } catch (e) {







        showToast("❌ Network error updating category privacy");







    }







}















async function handleUnprivCat() {







    const sel = document.getElementById('unprivCatSelect');







    const id = sel.value;







    if (!id) return showToast('⚠️ Select a private category to unlock');







    try {







        const resp = await fetch(`/api/guild/${currentGuildId}/privacy/category`, {







            method: 'POST',







            headers: { 'Content-Type': 'application/json' },







            body: JSON.stringify({ category_id: id, action: 'unprivate' })







        });







        const data = await resp.json();







        if (data.success) {







            showToast(`🔓 Unlocked category "${data.category_name}" (${data.count} channels)`);







            await loadPrivacySettings();







        } else {







            showToast(`❌ Error: ${data.error}`);







        }







    } catch (e) {







        showToast("❌ Network error updating category privacy");







    }







}















async function addPrivacyIgnored() {







    const id = document.getElementById('privacyChannelSelect').value;







    if (!id || ignoredChannels.includes(id)) return;







    ignoredChannels.push(id);







    document.getElementById('privacyChannelSelect').value = '';







    await updatePrivacy();







    showToast("🔒 Channel exempted from lockdown");







}















async function removePrivacyIgnored(nameDisplay) {







    const c = currentGuildChannels.find(ch => `#${ch.name}` === nameDisplay);







    const idToRemove = c ? c.id : nameDisplay;







    ignoredChannels = ignoredChannels.filter(id => id != idToRemove);







    await updatePrivacy();







}















async function updatePrivacy() {







    await fetch(`/api/guild/${currentGuildId}/privacy/ignored`, {







        method: 'POST',







        headers: { 'Content-Type': 'application/json' },







        body: JSON.stringify({ ignored: ignoredChannels })







    });







    loadPrivacySettings();







}















// ───────────────────── Universal Emoji Rendering ─────────────────────







function renderEmojiHtmlOrChar(val, size = 22) {







    if (!val) return '❓';







    val = String(val).trim();















    // 1. Unescape HTML entities if previously escaped







    val = val.replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&');















    // 2. Custom animated Discord emoji: <a:name:id> or a:name:id







    const animMatch = val.match(/<?a:([a-zA-Z0-9_]+):([0-9]{15,22})>?/);







    if (animMatch) {







        const name = animMatch[1];







        const id = animMatch[2];







        return `<img class="discord-custom-emoji animated" src="https://cdn.discordapp.com/emojis/${id}.gif?size=48&quality=lossless" alt="${name}" title="${name}" style="width:${size}px; height:${size}px; vertical-align:middle; object-fit:contain; border-radius:3px;">`;







    }















    // 3. Custom static Discord emoji: <:name:id> or :name:id or name:id







    const staticMatch = val.match(/<?:?([a-zA-Z0-9_]+):([0-9]{15,22})>?/);







    if (staticMatch) {







        const name = staticMatch[1];







        const id = staticMatch[2];







        return `<img class="discord-custom-emoji" src="https://cdn.discordapp.com/emojis/${id}.png?size=48" alt="${name}" title="${name}" style="width:${size}px; height:${size}px; vertical-align:middle; object-fit:contain; border-radius:3px;">`;







    }















    // 4. Pure Snowflake ID (15-22 digits)







    if (/^[0-9]{15,22}$/.test(val)) {







        let isAnimated = false;







        let emName = 'custom_emoji';







        if (typeof currentServerEmojis !== 'undefined' && Array.isArray(currentServerEmojis)) {







            const found = currentServerEmojis.find(e => String(e.id) === val);







            if (found) {







                isAnimated = !!found.animated;







                emName = found.name;







            }







        }







        const ext = isAnimated ? 'gif?size=48&quality=lossless' : 'png?size=48';







        return `<img class="discord-custom-emoji${isAnimated ? ' animated' : ''}" src="https://cdn.discordapp.com/emojis/${val}.${ext}" alt="${emName}" title="${emName}" style="width:${size}px; height:${size}px; vertical-align:middle; object-fit:contain; border-radius:3px;">`;







    }















    // 5. Server emoji by colon name or plain name (:name: or name)







    const clean = val.replace(/^:+|:+$/g, '').toLowerCase();







    if (typeof currentServerEmojis !== 'undefined' && Array.isArray(currentServerEmojis)) {







        const found = currentServerEmojis.find(e => e.name && e.name.toLowerCase() === clean);







        if (found) {







            const ext = found.animated ? 'gif?size=48&quality=lossless' : 'png?size=48';







            const url = found.url || `https://cdn.discordapp.com/emojis/${found.id}.${ext}`;







            return `<img class="discord-custom-emoji${found.animated ? ' animated' : ''}" src="${url}" alt="${found.name}" title="${found.name}" style="width:${size}px; height:${size}px; vertical-align:middle; object-fit:contain; border-radius:3px;">`;







        }







    }















    // 6. Contains any custom emoji inside a string or markdown







    if (val.includes('<a:') || val.includes('<:') || val.includes('&lt;a:') || val.includes('&lt;:')) {







        return renderDiscordMarkdown(val);







    }















    return escapeHtml(val);







}







window.renderEmojiHtmlOrChar = renderEmojiHtmlOrChar;















function addRrMappingRow(initialEmoji = '🎉', initialRoleId = '') {







    const container = document.getElementById('rrMappingsContainer');







    if (!container) return;







    const rowId = ++rrMappingCounter;







    const mappingObj = { id: rowId, emoji: initialEmoji, roleId: initialRoleId };







    rrMappings.push(mappingObj);















    const row = document.createElement('div');







    row.className = 'rr-mapping-row';







    row.id = `rrMappingRow_${rowId}`;















    const rolesOptions = '<option value="">Select a role to assign...</option>' +







        currentGuildRoles.map(r => `<option value="${r.id}" ${r.id === initialRoleId ? 'selected' : ''}>${r.name}</option>`).join('');















    row.innerHTML = `







        <div class="rr-emoji-picker-container">







            <button type="button" class="rr-emoji-preview-btn" id="rrEmojiBtn_${rowId}" title="Click to pick server or standard emoji">







                ${renderEmojiHtmlOrChar(initialEmoji)}







            </button>







            <input type="text" class="text-input rr-emoji-input" id="rrEmojiInput_${rowId}" value="${escapeHtml(initialEmoji)}" placeholder="Emoji e.g. 🎮" title="Type or paste emoji">







        </div>







        <select class="text-input rr-role-select" id="rrRoleSelect_${rowId}">







            ${rolesOptions}







        </select>







        <button type="button" class="btn btn-danger rr-remove-btn" id="rrRemoveBtn_${rowId}" title="Remove pairing">







            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg>







        </button>







    `;

    container.appendChild(row);

    const emojiBtn = row.querySelector(`#rrEmojiBtn_${rowId}`);







    const emojiInput = row.querySelector(`#rrEmojiInput_${rowId}`);







    const roleSelect = row.querySelector(`#rrRoleSelect_${rowId}`);







    const removeBtn = row.querySelector(`#rrRemoveBtn_${rowId}`);















    attachRichEmojiEditor(`rrEmojiInput_${rowId}`, true);















    emojiBtn.addEventListener('click', (e) => {







        e.stopPropagation();







        openEmojiPicker(emojiBtn, (chosenEmoji) => {







            emojiInput.dataset.rawEmoji = chosenEmoji;







            emojiInput.value = chosenEmoji;







            if (typeof emojiInput._syncToRich === 'function') {







                emojiInput._syncToRich();







            }







            mappingObj.emoji = chosenEmoji;
            emojiBtn.innerHTML = renderEmojiHtmlOrChar(chosenEmoji);
            updateRrEmbedPreview();
            if (typeof saveReactionRolesDraft === 'function') saveReactionRolesDraft(false);







        });







    });















    emojiInput.addEventListener('input', (e) => {







        const val = e.target.value.trim();







        mappingObj.emoji = val;







        emojiBtn.innerHTML = renderEmojiHtmlOrChar(val);







        updateRrEmbedPreview();







    });















    roleSelect.addEventListener('change', (e) => {







        mappingObj.roleId = e.target.value;
        updateRrEmbedPreview();
        if (typeof saveReactionRolesDraft === 'function') saveReactionRolesDraft(false);







    });















    removeBtn.addEventListener('click', () => {







        row.remove();







        rrMappings = rrMappings.filter(m => m.id !== rowId);
        updateRrEmbedPreview();
        if (typeof saveReactionRolesDraft === 'function') saveReactionRolesDraft(false);







    });















    updateRrEmbedPreview();







}















function refreshAllRrRoleSelects() {







    rrMappings.forEach(m => {







        const sel = document.getElementById(`rrRoleSelect_${m.id}`);







        if (sel) {







            const currentVal = sel.value || m.roleId;







            sel.innerHTML = '<option value="">Select a role to assign...</option>' +







                currentGuildRoles.map(r => `<option value="${r.id}" ${r.id === currentVal ? 'selected' : ''}>${r.name}</option>`).join('');







            m.roleId = sel.value;







        }







    });







}















function updateRrEmbedPreview() {







    const titleEl = document.getElementById('rrTitleInput');







    const descEl = document.getElementById('rrDescInput');







    const simTitle = document.getElementById('rrSimTitle');







    const simDesc = document.getElementById('rrSimDesc');







    const simRolesList = document.getElementById('rrSimRolesList');







    const simReactionsRow = document.getElementById('rrSimReactionsRow');















    if (!simTitle || !simDesc || !simRolesList || !simReactionsRow) return;















    // Apply color theme to embed left border







    const simEmbed = document.getElementById('rrEmbedSimulation');







    if (simEmbed) {







        simEmbed.style.borderLeftColor = currentRrColor;







    }















    // Apply thumbnail







    const simThumb = document.getElementById('rrSimThumbnail');







    const simThumbImg = document.getElementById('rrSimThumbnailImg');







    if (simThumb && simThumbImg) {







        if (currentRrThumbnailMode === 'bot' && currentBotAvatar) {
            simThumb.style.display = 'block';
            simThumbImg.src = currentBotAvatar;
        } else if (currentRrThumbnailMode === 'server' && currentGuildIcon) {
            simThumb.style.display = 'block';
            simThumbImg.src = currentGuildIcon;
        } else {
            simThumb.style.display = 'none';
        }







    }















    // Apply custom footer







    const simFooterText = document.getElementById('rrSimFooterText');







    const simFooterIcon = document.getElementById('rrSimFooterIcon');







    if (simFooterText) {







        simFooterText.innerHTML = renderDiscordMarkdown(currentRrFooterText || 'React below to claim your roles!');







    }







    if (simFooterIcon) {







        if (currentBotAvatar) {







            simFooterIcon.style.display = 'block';







            simFooterIcon.src = currentBotAvatar;







        } else {







            simFooterIcon.style.display = 'none';







        }







    }















    simTitle.innerHTML = renderDiscordMarkdown((titleEl && titleEl.value.trim()) ? titleEl.value.trim() : '✨ Choose Your Roles');







    const rawDesc = descEl ? descEl.value : 'React below to claim your notification & community roles!';







    simDesc.innerHTML = renderDiscordMarkdown(rawDesc);















    let rolesHtml = '';







    let reactionsHtml = '';







    let validCount = 0;















    rrMappings.forEach(m => {







        const emojiVal = m.emoji ? m.emoji.trim() : '';







        const role = currentGuildRoles.find(r => r.id === m.roleId);







        const roleName = role ? role.name : 'Select a Role';







        const roleColor = role && role.color && role.color !== '#000000' && role.color !== '#94a3b8' ? role.color : '#c9cdfb';















        if (emojiVal || role) {







            validCount++;







            rolesHtml += `







                <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 6px;">







                    <span style="font-size: 16px; min-width: 20px; display: inline-flex; align-items: center;">${renderEmojiHtmlOrChar(emojiVal)}</span>







                    <span style="color: #949ba4;">—</span>







                    <span class="discord-mention" style="color: ${roleColor}; font-weight: 600;">@${escapeHtml(roleName)}</span>







                </div>







            `;







        }















        if (emojiVal) {







            reactionsHtml += `







                <div class="discord-reaction-pill">







                    <span style="display: inline-flex; align-items: center;">${renderEmojiHtmlOrChar(emojiVal)}</span>







                    <span class="discord-reaction-count">1</span>







                </div>







            `;







        }







    });















    if (validCount === 0) {







        simRolesList.innerHTML = `<span style="color: #949ba4; font-size: 13px;">No role pairings added yet. Click "+ Add Pair" to configure.</span>`;







    } else {







        simRolesList.innerHTML = rolesHtml;







    }















    simReactionsRow.innerHTML = reactionsHtml;

    const currentPanelType = (document.getElementById('rrPanelType') && document.getElementById('rrPanelType').value) || 'select';
    const simSelectBox = document.getElementById('rrSimSelectBox');
    if (currentPanelType === 'select') {
        if (simSelectBox) simSelectBox.style.display = 'flex';
        simReactionsRow.style.display = 'none';
    } else {
        if (simSelectBox) simSelectBox.style.display = 'none';
        simReactionsRow.style.display = 'flex';
    }







    if (currentBotAvatar) {







        updateBotAvatars(currentBotAvatar);







    }







}















window.insertRrVar = function (text) {







    const richEl = document.getElementById('rrDescInput_rich');







    if (richEl) {







        insertEmojiOrTextIntoRichEditor(richEl, text);







        return;







    }







    const input = document.getElementById('rrDescInput');







    if (!input) return;







    const start = input.selectionStart || input.value.length;







    const end = input.selectionEnd || input.value.length;







    input.value = input.value.substring(0, start) + text + input.value.substring(end);







    input.focus();







    input.selectionStart = input.selectionEnd = start + text.length;







    updateRrEmbedPreview();







};















// ───────────────────── REACTION ROLES PERSISTENT DRAFT & PANEL TYPE ─────────────────────

window.selectRrPanelType = function(type) {
    const input = document.getElementById('rrPanelType');
    if (input) input.value = type;
    document.querySelectorAll('.rr-type-opt').forEach(btn => {
        if (btn.dataset.type === type) {
            btn.classList.add('active');
            btn.style.borderColor = 'var(--primary)';
            btn.style.color = '#ffffff';
        } else {
            btn.classList.remove('active');
            btn.style.borderColor = '';
            btn.style.color = '';
        }
    });
    updateRrEmbedPreview();
};

window.saveReactionRolesDraft = async function(notify = true) {
    const title = (document.getElementById('rrTitleInput') && document.getElementById('rrTitleInput').value.trim()) || 'Role Assignment';
    const description = (document.getElementById('rrDescInput') && document.getElementById('rrDescInput').value.trim()) || 'React below to get your roles!';
    const footer = (document.getElementById('rrFooterInput') && document.getElementById('rrFooterInput').value.trim()) || '';
    const channelId = (document.getElementById('rrChannelSelect') && document.getElementById('rrChannelSelect').value) || '';
    const panelType = (document.getElementById('rrPanelType') && document.getElementById('rrPanelType').value) || 'select';
    const exclusive = document.getElementById('rrExclusiveCheckbox') ? document.getElementById('rrExclusiveCheckbox').checked : true;
    const thumbMode = (document.getElementById('rrThumbnailMode') && document.getElementById('rrThumbnailMode').value) || 'none';
    const color = (document.getElementById('rrColorInput') && document.getElementById('rrColorInput').value) || '#2dd4bf';

    const mappings = [];
    if (Array.isArray(rrMappings)) {
        rrMappings.forEach(m => {
            if (m.roleId && m.emoji) {
                mappings.push({ role_id: String(m.roleId), emoji: m.emoji.trim() });
            }
        });
    }

    const payload = {
        title,
        description,
        footer,
        channel_id: channelId,
        panel_type: panelType,
        exclusive,
        thumbnail_mode: thumbMode,
        color,
        mappings
    };

    try {
        const resp = await fetch(`/api/guild/${currentGuildId}/reaction_roles/save_draft`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        const res = await resp.json();
        if (res.success && notify) {
            showToast('💾 Reaction roles draft saved successfully!');
        }
    } catch (e) {
        if (notify) showToast('❌ Failed to save draft: ' + e.message);
    }
};

window.clearReactionRolesDraft = async function() {
    if (!confirm('Are you sure you want to clear all reaction role pairings and reset the panel?')) return;
    try {
        await fetch(`/api/guild/${currentGuildId}/reaction_roles/clear_draft`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' }
        });
    } catch (e) {}

    rrMappings = [];
    const container = document.getElementById('rrMappingsContainer');
    if (container) container.innerHTML = '';
    addRrMappingRow('🎉', '');
    addRrMappingRow('🔔', '');
    updateRrEmbedPreview();
    showToast('🗑️ Cleared reaction roles configuration.');
};

async function loadReactionRolesSettings() {
    try {
        // 1. First check if a saved draft exists in memory
        const draftResp = await fetch(`/api/guild/${currentGuildId}/reaction_roles/saved_draft`);
        const draftData = await draftResp.json();
        const draft = draftData.draft;

        if (draft && draft.mappings && Array.isArray(draft.mappings) && draft.mappings.length > 0) {
            if (draft.title && document.getElementById('rrTitleInput')) document.getElementById('rrTitleInput').value = draft.title;
            if (draft.description && document.getElementById('rrDescInput')) document.getElementById('rrDescInput').value = draft.description;
            if (draft.footer && document.getElementById('rrFooterInput')) document.getElementById('rrFooterInput').value = draft.footer;
            if (draft.channel_id && document.getElementById('rrChannelSelect')) document.getElementById('rrChannelSelect').value = draft.channel_id;
            if (draft.exclusive !== undefined && document.getElementById('rrExclusiveCheckbox')) document.getElementById('rrExclusiveCheckbox').checked = !!draft.exclusive;
            if (draft.color && document.getElementById('rrColorInput')) {
                document.getElementById('rrColorInput').value = draft.color;
                currentRrColor = draft.color;
            }
            if (draft.panel_type) {
                selectRrPanelType(draft.panel_type);
            }
            if (draft.thumbnail_mode && typeof selectRrThumbMode === 'function') {
                selectRrThumbMode(draft.thumbnail_mode);
            }

            rrMappings = [];
            const container = document.getElementById('rrMappingsContainer');
            if (container) container.innerHTML = '';
            draft.mappings.forEach(m => {
                addRrMappingRow(m.emoji, String(m.role_id));
            });
        } else {
            // Fallback: check existing active panel mappings
            const resp = await fetch(`/api/guild/${currentGuildId}/reaction_roles`);
            const data = await resp.json();
            if (data.mappings && Array.isArray(data.mappings) && data.mappings.length > 0) {
                rrMappings = [];
                const container = document.getElementById('rrMappingsContainer');
                if (container) container.innerHTML = '';
                data.mappings.forEach(m => {
                    addRrMappingRow(m.emoji, String(m.role_id));
                });
            } else if (!rrMappings || rrMappings.length === 0) {
                const container = document.getElementById('rrMappingsContainer');
                if (container && container.children.length === 0) {
                    addRrMappingRow('🎉', '');
                    addRrMappingRow('🔔', '');
                }
            }
        }
    } catch (e) {
        console.error('Error loading reaction roles:', e);
    }
    syncAllRichEmojiEditors();
    updateRrEmbedPreview();
}

// ───────────────────── STAFF CUSTOM PREFIX & WHITELIST ENGINE ─────────────────────

let prefixWhitelistedRoles = [];
let prefixWhitelistedMembers = [];
let musicCmdChannels = [];
let prefixGuildChannels = [];

function renderMusicCmdChannels() {
    const container = document.getElementById('musicCmdChannelsContainer');
    if (!container) return;
    if (musicCmdChannels.length === 0) {
        container.innerHTML = '<span style="font-size: 12px; color: var(--text-muted); padding: 4px 0;">No extra channels added. All Voice Channel chats + the Member Commands Channel above remain active.</span>';
        return;
    }
    container.innerHTML = musicCmdChannels.map(cid => {
        const ch = prefixGuildChannels.find(c => String(c.id) === String(cid));
        const name = ch ? (ch.name || cid) : cid;
        return `
            <span style="display: inline-flex; align-items: center; gap: 6px; padding: 4px 10px; background: rgba(139, 92, 246, 0.14); border: 1px solid rgba(139, 92, 246, 0.35); border-radius: 6px; font-size: 12px; color: #c4b5fd;">
                <span>#${escapeHtml(name)}</span>
                <span onclick="removeMusicCmdChannel('${cid}')" style="cursor: pointer; opacity: 0.7; font-weight: bold; margin-left: 2px;" title="Remove channel">&times;</span>
            </span>
        `;
    }).join('');
}

window.removeMusicCmdChannel = function(cid) {
    musicCmdChannels = musicCmdChannels.filter(c => String(c) !== String(cid));
    renderMusicCmdChannels();
};

function populatePrefixSelects() {
    const rSelect = document.getElementById('prefixRoleSelect');
    if (rSelect && Array.isArray(currentGuildRoles)) {
        rSelect.innerHTML = '<option value="">Select a role to whitelist...</option>' +
            currentGuildRoles.map(r => `<option value="${r.id}">${escapeHtml(r.name)}</option>`).join('');
    }
    const mSelect = document.getElementById('prefixMemberSelect');
    if (mSelect && Array.isArray(currentGuildMembers)) {
        mSelect.innerHTML = '<option value="">Select a member to whitelist...</option>' +
            currentGuildMembers.map(m => `<option value="${m.id}">${escapeHtml(m.username || m.name || m.id)}</option>`).join('');
    }
}

function renderPrefixRoles() {
    const container = document.getElementById('prefixRolesContainer');
    if (!container) return;
    if (prefixWhitelistedRoles.length === 0) {
        container.innerHTML = '<span style="font-size: 12px; color: var(--text-muted); padding: 4px 0;">No roles whitelisted. Only Server Owner and Bot Owner can execute.</span>';
        return;
    }
    container.innerHTML = prefixWhitelistedRoles.map(rid => {
        const role = currentGuildRoles.find(r => String(r.id) === String(rid));
        const name = role ? role.name : `Role (${rid})`;
        const color = role && role.color && role.color !== '#000000' ? role.color : '#2dd4bf';
        return `
            <span style="display: inline-flex; align-items: center; gap: 6px; padding: 4px 10px; background: rgba(45, 212, 191, 0.1); border: 1px solid rgba(45, 212, 191, 0.3); border-radius: 6px; font-size: 12px; color: ${color};">
                <span>🛡️ ${escapeHtml(name)}</span>
                <span onclick="removePrefixRole('${rid}')" style="cursor: pointer; opacity: 0.7; font-weight: bold; margin-left: 2px;" title="Remove role">&times;</span>
            </span>
        `;
    }).join('');
}

function renderPrefixMembers() {
    const container = document.getElementById('prefixMembersContainer');
    if (!container) return;
    if (prefixWhitelistedMembers.length === 0) {
        container.innerHTML = '<span style="font-size: 12px; color: var(--text-muted); padding: 4px 0;">No specific staff members whitelisted.</span>';
        return;
    }
    container.innerHTML = prefixWhitelistedMembers.map(mid => {
        const m = currentGuildMembers.find(mem => String(mem.id) === String(mid));
        const name = m ? (m.username || m.name || mid) : `User (${mid})`;
        return `
            <span style="display: inline-flex; align-items: center; gap: 6px; padding: 4px 10px; background: rgba(56, 189, 248, 0.1); border: 1px solid rgba(56, 189, 248, 0.3); border-radius: 6px; font-size: 12px; color: #38bdf8;">
                <span>👤 ${escapeHtml(name)}</span>
                <span onclick="removePrefixMember('${mid}')" style="cursor: pointer; opacity: 0.7; font-weight: bold; margin-left: 2px;" title="Remove member">&times;</span>
            </span>
        `;
    }).join('');
}

window.removePrefixRole = function(rid) {
    prefixWhitelistedRoles = prefixWhitelistedRoles.filter(r => String(r) !== String(rid));
    renderPrefixRoles();
};

window.removePrefixMember = function(mid) {
    prefixWhitelistedMembers = prefixWhitelistedMembers.filter(m => String(m) !== String(mid));
    renderPrefixMembers();
};

window.loadPrefixSettings = async function() {
    populatePrefixSelects();
    try {
        const resp = await fetch(`/api/guild/${currentGuildId}/prefix_settings`);
        const res = await resp.json();
        if (res.success) {
            const prefix = res.prefix || '!';
            const musicPrefix = res.music_prefix || '';
            const pInput = document.getElementById('customPrefixInput');
            if (pInput) pInput.value = prefix;
            const mInput = document.getElementById('musicPrefixInput');
            if (mInput) mInput.value = musicPrefix;
            document.querySelectorAll('.prefixRefDisplay').forEach(el => el.textContent = prefix);
            document.querySelectorAll('.musicPrefixRefDisplay').forEach(el => el.textContent = musicPrefix || prefix);

            const wl = res.whitelist || {};
            prefixWhitelistedRoles = Array.isArray(wl.roles) ? wl.roles.map(String) : [];
            prefixWhitelistedMembers = Array.isArray(wl.members) ? wl.members.map(String) : [];
            musicCmdChannels = Array.isArray(res.music_command_channels) ? res.music_command_channels.map(String) : [];

            const cmds = wl.commands || {};
            if (document.getElementById('prefixCmd_music')) document.getElementById('prefixCmd_music').checked = cmds.music !== false;
            if (document.getElementById('prefixCmd_economy')) document.getElementById('prefixCmd_economy').checked = cmds.economy !== false;
            if (document.getElementById('prefixCmd_tts')) document.getElementById('prefixCmd_tts').checked = cmds.tts !== false;
            if (document.getElementById('prefixCmd_purge')) document.getElementById('prefixCmd_purge').checked = cmds.purge !== false;
            if (document.getElementById('prefixCmd_lock')) document.getElementById('prefixCmd_lock').checked = cmds.lock !== false;
            if (document.getElementById('prefixCmd_unlock')) document.getElementById('prefixCmd_unlock').checked = cmds.unlock !== false;
            if (document.getElementById('prefixCmd_ban')) document.getElementById('prefixCmd_ban').checked = cmds.ban !== false;
            if (document.getElementById('prefixCmd_tm')) document.getElementById('prefixCmd_tm').checked = cmds.tm !== false;

            renderPrefixRoles();
            renderPrefixMembers();

            // Populate and select dedicated member commands channel & extra music command channels
            const chanSelect = document.getElementById('memberCommandsChannelSelect');
            const musicChanSelect = document.getElementById('musicCmdChannelSelect');
            if (chanSelect || musicChanSelect) {
                try {
                    const cResp = await fetch(`/api/guild/${currentGuildId}/channels`);
                    const cData = await cResp.json();
                    const channels = Array.isArray(cData) ? cData : (cData.channels || []);
                    prefixGuildChannels = channels;
                    if (chanSelect) {
                        chanSelect.innerHTML = '<option value="">Allow in All Channels (No restriction)</option>';
                    }
                    if (musicChanSelect) {
                        musicChanSelect.innerHTML = '<option value="">Select an extra channel for music commands...</option>';
                    }
                    channels.forEach(ch => {
                        if (ch.type === 0 || ch.type === 'text' || !ch.type) {
                            if (chanSelect) {
                                const opt = document.createElement('option');
                                opt.value = ch.id;
                                opt.textContent = '#' + (ch.name || ch.id);
                                chanSelect.appendChild(opt);
                            }
                            if (musicChanSelect) {
                                const mOpt = document.createElement('option');
                                mOpt.value = ch.id;
                                mOpt.textContent = '#' + (ch.name || ch.id);
                                musicChanSelect.appendChild(mOpt);
                            }
                        }
                    });
                    if (chanSelect && res.command_channel) {
                        chanSelect.value = String(res.command_channel);
                    }
                } catch (ce) {
                    console.error('Error populating command channels:', ce);
                }
            }
            renderMusicCmdChannels();
        }
    } catch (e) {
        console.error('Error loading prefix settings:', e);
    }
};

window.savePrefixSettings = async function() {
    const pInput = document.getElementById('customPrefixInput');
    const prefix = (pInput ? pInput.value.trim() : '!') || '!';
    if (prefix.length > 5) {
        return showToast('⚠️ Prefix cannot be longer than 5 characters!');
    }

    const mInput = document.getElementById('musicPrefixInput');
    const music_prefix = mInput ? mInput.value.trim() : '';
    if (music_prefix.length > 5) {
        return showToast('⚠️ Music prefix cannot be longer than 5 characters!');
    }

    const chanSelect = document.getElementById('memberCommandsChannelSelect');
    const command_channel = chanSelect ? chanSelect.value.trim() : '';

    const commands = {
        music: document.getElementById('prefixCmd_music') ? document.getElementById('prefixCmd_music').checked : true,
        economy: document.getElementById('prefixCmd_economy') ? document.getElementById('prefixCmd_economy').checked : true,
        tts: document.getElementById('prefixCmd_tts') ? document.getElementById('prefixCmd_tts').checked : true,
        purge: document.getElementById('prefixCmd_purge') ? document.getElementById('prefixCmd_purge').checked : true,
        lock: document.getElementById('prefixCmd_lock') ? document.getElementById('prefixCmd_lock').checked : true,
        unlock: document.getElementById('prefixCmd_unlock') ? document.getElementById('prefixCmd_unlock').checked : true,
        ban: document.getElementById('prefixCmd_ban') ? document.getElementById('prefixCmd_ban').checked : true,
        tm: document.getElementById('prefixCmd_tm') ? document.getElementById('prefixCmd_tm').checked : true
    };

    const payload = {
        prefix,
        music_prefix,
        command_channel,
        music_command_channels: musicCmdChannels,
        whitelist: {
            roles: prefixWhitelistedRoles,
            members: prefixWhitelistedMembers,
            commands
        }
    };

    try {
        const resp = await fetch(`/api/guild/${currentGuildId}/prefix_settings`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        const res = await resp.json();
        if (res.success) {
            showToast('✅ Staff prefix & whitelist settings saved successfully!');
            document.querySelectorAll('.prefixRefDisplay').forEach(el => el.textContent = prefix);
            document.querySelectorAll('.musicPrefixRefDisplay').forEach(el => el.textContent = music_prefix || prefix);
        } else {
            showToast('❌ Failed to save prefix settings: ' + (res.error || 'Unknown error'));
        }
    } catch (e) {
        showToast('❌ Error saving prefix settings: ' + e.message);
    }
};















async function deployReactionPanel() {







    const channelSelect = document.getElementById('rrChannelSelect');







    const channelId = channelSelect.value;







    if (!channelId) {







        return showToast('⚠️ Select a channel to post the reaction panel in!');







    }















    const title = document.getElementById('rrTitleInput').value.trim() || 'Role Assignment';







    const description = document.getElementById('rrDescInput').value.trim() || 'React below to get your roles!';















    const validMappings = [];







    for (const m of rrMappings) {







        if (!m.roleId) continue;







        if (!m.emoji || !m.emoji.trim()) continue;







        validMappings.push({







            role_id: m.roleId,







            emoji: m.emoji.trim()







        });







    }















    if (validMappings.length === 0) {







        return showToast('⚠️ Add at least one valid role & emoji pairing before deploying!');







    }















    const deployBtn = document.getElementById('deployReactionPanelBtn');







    deployBtn.disabled = true;







    const origHtml = deployBtn.innerHTML;







    deployBtn.innerHTML = `<span>⏳</span> Deploying Panel to Discord...`;















    try {







        const resp = await fetch(`/api/guild/${currentGuildId}/reaction_roles/create`, {







            method: 'POST',







            headers: { 'Content-Type': 'application/json' },







            body: JSON.stringify({







                channel_id: channelId,







                title: title,







                description: description,







                mappings: validMappings,







                color: currentRrColor,







                panel_type: (document.getElementById('rrPanelType') && document.getElementById('rrPanelType').value) || 'select',
                show_thumbnail: currentRrThumbnailMode !== 'none',
                thumbnail_mode: currentRrThumbnailMode,
                exclusive: document.getElementById('rrExclusiveCheckbox')?.checked !== false,
                footer: currentRrFooterText







            })







        });







        const data = await resp.json();







        if (data.success) {







            showToast(`🎉 Reaction Panel deployed in #${data.channel_name}! (${data.count} roles mapped)`);
            if (typeof saveReactionRolesDraft === 'function') saveReactionRolesDraft(false);







        } else {







            showToast(`❌ Error: ${data.error || 'Failed to deploy panel'}`);







        }







    } catch (err) {







        showToast("❌ Network error deploying reaction panel");







    } finally {







        deployBtn.disabled = false;







        deployBtn.innerHTML = origHtml;







    }







}















// ───────────────────── Whitelist & Tags Rendering ─────────────────────







async function addWhitelistUser(type) {







    const select = type === 'antinuke' ? document.getElementById('whitelistSelect') : document.getElementById('abuseWhitelistSelect');







    const userId = select.value;







    if (!userId) return showToast('⚠️ Select a member first');







    const ep = type === 'antinuke' ? `/api/guild/${currentGuildId}/whitelist/add` : `/api/guild/${currentGuildId}/antiabuse/whitelist/add`;







    const resp = await fetch(ep, {







        method: 'POST',







        headers: { 'Content-Type': 'application/json' },







        body: JSON.stringify({ user_id: userId })







    });







    const data = await resp.json();







    if (data.success) {







        select.value = '';







        showToast('🛡️ User granted immunity');







        if (type === 'antinuke') loadAntinukeSettings();







        else loadAntiabuseSettings();







    }







}















async function removeWhitelistUser(userId, type) {







    const ep = type === 'antinuke' ? `/api/guild/${currentGuildId}/whitelist/remove` : `/api/guild/${currentGuildId}/antiabuse/whitelist/remove`;







    await fetch(ep, {







        method: 'POST',







        headers: { 'Content-Type': 'application/json' },







        body: JSON.stringify({ user_id: userId })







    });







    showToast('User removed from whitelist');







    if (type === 'antinuke') loadAntinukeSettings();







    else loadAntiabuseSettings();







}















function renderWhitelist(containerId, users, type) {







    const cont = document.getElementById(containerId);







    if (!cont) return;







    if (!users || !Array.isArray(users) || users.length === 0) {







        cont.innerHTML = '<div class="whitelist-empty">No whitelisted members yet. Add trusted users above.</div>';







        return;







    }







    cont.innerHTML = '';







    users.forEach(u => {







        const item = document.createElement('div');







        item.className = 'whitelist-item';







        const uid = typeof u === 'object' && u !== null ? String(u.id || '') : String(u);







        const member = (typeof currentGuildMembers !== 'undefined' && Array.isArray(currentGuildMembers))







            ? currentGuildMembers.find(m => String(m.id) === String(uid))







            : null;







        const rawUsername = (typeof u === 'object' && u !== null && u.username) ? u.username : (member ? member.username : `User ${uid}`);







        const username = String(rawUsername || `User ${uid}`);







        const avatar = (typeof u === 'object' && u !== null && u.avatar) ? u.avatar : (member ? member.avatar : null);







        const initial = username.length > 0 ? username.charAt(0).toUpperCase() : '?';







        const avatarHtml = avatar 







            ? `<img src="${avatar}" alt="" class="whitelist-avatar" style="width: 32px; height: 32px; max-width: 32px; max-height: 32px; border-radius: 50%; object-fit: cover; display: inline-block;">` 







            : `<div class="default-avatar" style="width: 32px; height: 32px; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-weight: bold; font-size: 14px;">${initial}</div>`;







        item.innerHTML = `







            <div class="user-info" style="display: flex; align-items: center; gap: 10px;">







                ${avatarHtml}







                <div>







                    <span class="user-name-text" style="font-weight: 600; color: #fff;">${escapeHtml(username)}</span>







                    <span class="user-id-pill" style="font-size: 11px; color: var(--text-muted); margin-left: 6px;">${escapeHtml(uid)}</span>







                </div>







            </div>







            <button class="btn btn-danger" style="padding: 5px 10px; font-size: 12px;" type="button">Remove</button>







        `;







        item.querySelector('button').addEventListener('click', () => removeWhitelistUser(uid, type));







        cont.appendChild(item);







    });







}















function renderTags(containerId, items, onRemove) {







    const cont = document.getElementById(containerId);







    if (!cont) return;







    cont.innerHTML = '';







    if (items.length === 0) {







        cont.innerHTML = '<span style="font-size:13px; color:var(--text-muted); padding: 6px 0;">None configured yet.</span>';







        return;







    }







    items.forEach(i => {







        const tag = document.createElement('div');







        tag.className = 'tag';







        tag.innerHTML = `<span>${escapeHtml(String(i))}</span><span class="tag-remove">&times;</span>`;







        tag.querySelector('.tag-remove').addEventListener('click', () => onRemove(i));







        cont.appendChild(tag);







    });







}















// ───────────────────── Toast Utility ─────────────────────







function showToast(msg) {







    toastMessage.textContent = msg;







    toast.classList.add('show');







    setTimeout(() => toast.classList.remove('show'), 3000);







}

function showNotification(msg, type) {
    if (typeof showToast === 'function') {
        let icon = 'ℹ️ ';
        if (type === 'success') icon = '✅ ';
        else if (type === 'error') icon = '❌ ';
        else if (type === 'warning') icon = '⚠️ ';
        else if (type === 'info') icon = 'ℹ️ ';
        showToast(icon + msg);
    } else {
        console.log(`[${type || 'info'}] ${msg}`);
    }
}
window.showNotification = showNotification;
















// ───────────────────── Announcements Logic ─────────────────────







async function loadAnnouncementsSettings() {







    try {







        const resp = await fetch(`/api/guild/${currentGuildId}/announcements`);







        const data = await resp.json();







        configuredAnnChannelId = data.channel_id;















        const badge = document.getElementById('annActiveChannelBadge');







        const destSelect = document.getElementById('annDestChannelSelect');















        if (configuredAnnChannelId) {







            if (destSelect) destSelect.value = configuredAnnChannelId;







            const composeSelect = document.getElementById('annComposeChannelSelect');







            if (composeSelect && !composeSelect.value) {







                composeSelect.value = configuredAnnChannelId;







            }







            const chanObj = currentGuildChannels.find(c => String(c.id) === String(configuredAnnChannelId));







            const chanName = chanObj ? `#${chanObj.name}` : `ID: ${configuredAnnChannelId}`;







            if (badge) {







                badge.textContent = `📢 Active: ${chanName}`;







                badge.style.background = 'rgba(45, 212, 191, 0.15)';







                badge.style.color = '#2dd4bf';







                badge.style.borderColor = 'rgba(45, 212, 191, 0.3)';







            }







        } else {







            if (destSelect) destSelect.value = '';







            if (badge) {







                badge.textContent = '⚠️ Not Configured (Silent)';







                badge.style.background = 'rgba(239, 68, 68, 0.15)';







                badge.style.color = '#f87171';







                badge.style.borderColor = 'rgba(239, 68, 68, 0.3)';







            }







        }















        syncAllRichEmojiEditors();
        updateAnnPreview();
        if (typeof loadScheduledAnnouncements === 'function') {
            loadScheduledAnnouncements();
        }







    } catch (e) {







        console.error("Error loading announcements settings:", e);







    }







}















async function saveAnnouncementChannel() {







    const destSelect = document.getElementById('annDestChannelSelect');







    if (!destSelect) return;







    const channelId = destSelect.value;















    const btn = document.getElementById('saveAnnChannelBtn');







    const origHtml = btn.innerHTML;







    btn.disabled = true;







    btn.innerHTML = `<span>⏳</span> Saving...`;















    try {







        const resp = await fetch(`/api/guild/${currentGuildId}/announcements/channel`, {







            method: 'POST',







            headers: { 'Content-Type': 'application/json' },







            body: JSON.stringify({ channel_id: channelId })







        });







        const data = await resp.json();







        if (data.success) {







            configuredAnnChannelId = data.channel_id;







            const chanObj = currentGuildChannels.find(c => String(c.id) === String(configuredAnnChannelId));







            const chanName = chanObj ? `#${chanObj.name}` : channelId;







            showToast(channelId ? `📢 Official Announcement Channel set to ${chanName}!` : `📢 Announcement Channel cleared.`);







            await loadAnnouncementsSettings();







        } else {







            showToast(`❌ Error: ${data.error || 'Failed to update channel'}`);







        }







    } catch (err) {







        showToast("❌ Network error saving announcement channel");







    } finally {







        btn.disabled = false;







        btn.innerHTML = origHtml;







    }







}















window.insertAnnVar = function (text) {







    const richEl = document.getElementById('annContentInput_rich');







    if (richEl) {







        insertEmojiOrTextIntoRichEditor(richEl, text);







        return;







    }







    const input = document.getElementById('annContentInput');







    if (!input) return;















    let start = input.value.length;







    let end = input.value.length;







    if (input._savedCaret && typeof input._savedCaret.start === 'number') {







        start = input._savedCaret.start;







        end = input._savedCaret.end;







    } else if (typeof input.selectionStart === 'number') {







        start = input.selectionStart;







        end = input.selectionEnd;







    }















    const savedScrollTop = input.scrollTop;







    input.value = input.value.substring(0, start) + text + input.value.substring(end);







    try {







        input.focus({ preventScroll: true });







    } catch (e) {







        input.focus();







    }







    input.selectionStart = input.selectionEnd = start + text.length;







    input.scrollTop = savedScrollTop;







    input._savedCaret = { start: input.selectionStart, end: input.selectionEnd };







    updateAnnPreview();







};















function updateAnnMediaUI() {
    const statusWrap = document.getElementById('annMediaStatus');
    const thumbEl = document.getElementById('annMediaThumbPreview');
    const textEl = document.getElementById('annMediaStatusText');
    const clearBtn = document.getElementById('annMediaClearBtn');
    const url = (window.currentAnnMediaUrl || '').trim();
    const localFile = (window.currentAnnMediaLocalFile || '').trim();
    const fname = (window.currentAnnMediaFilename || '').trim();
    const hasValidPreview = url && (url.startsWith('http://') || url.startsWith('https://') || url.startsWith('/static/uploads/announcements/'));

    if (statusWrap && clearBtn) {
        if (hasValidPreview) {
            statusWrap.style.display = 'flex';
            clearBtn.style.display = 'inline-flex';
            if (thumbEl) thumbEl.src = url;
            if (textEl) textEl.textContent = localFile ? (`Uploaded file: ${fname || localFile}`) : (`Linked media: ${url}`);
        } else {
            statusWrap.style.display = 'none';
            clearBtn.style.display = 'none';
            if (thumbEl) thumbEl.src = '';
            if (textEl) textEl.textContent = '';
        }
    }
}

function clearAnnMedia() {
    window.currentAnnMediaUrl = '';
    window.currentAnnMediaLocalFile = '';
    window.currentAnnMediaFilename = '';
    const urlIn = document.getElementById('annMediaUrlInput');
    if (urlIn) urlIn.value = '';
    const fileIn = document.getElementById('annMediaFileInput');
    if (fileIn) fileIn.value = '';
    updateAnnMediaUI();
}

function updateAnnPreview() {







    const titleEl = document.getElementById('annTitleInput');







    const contentEl = document.getElementById('annContentInput');







    const simTitle = document.getElementById('annSimTitle');







    const simContent = document.getElementById('annSimContent');







    const simMentionRow = document.getElementById('annSimMentionRow');







    const simMentionPill = document.getElementById('annSimMentionPill');







    const simEmbed = document.getElementById('annEmbedSimulation');







    const simNormal = document.getElementById('annNormalSimulation');







    const simNormalTitle = document.getElementById('annSimNormalTitle');







    const simNormalContent = document.getElementById('annSimNormalContent');







    const simThumb = document.getElementById('annSimThumbnail');







    const simThumbImg = document.getElementById('annSimThumbnailImg');







    const simFooterText = document.getElementById('annSimFooterText');







    const simFooterIcon = document.getElementById('annSimFooterIcon');















    if (!simTitle || !simContent || !simEmbed) return;















    // Apply color theme to embed left border







    simEmbed.style.borderLeftColor = currentAnnColor;















    // Mention ping row







    if (simMentionRow && simMentionPill) {







        if (currentAnnPing === 'everyone') {







            simMentionRow.style.display = 'block';







            simMentionPill.textContent = '@everyone';







            simMentionPill.style.color = '#f87171';







            simMentionPill.style.background = 'rgba(239, 68, 68, 0.2)';







        } else if (currentAnnPing === 'here') {







            simMentionRow.style.display = 'block';







            simMentionPill.textContent = '@here';







            simMentionPill.style.color = '#fbbf24';







            simMentionPill.style.background = 'rgba(245, 158, 11, 0.2)';







        } else {







            simMentionRow.style.display = 'none';







        }







    }















    const rawTitle = titleEl ? titleEl.value.trim() : '';







    const rawContent = contentEl ? contentEl.value : '';















    if (currentAnnFormat === 'normal') {







        // Normal chat message format (no embed container, matches screenshot)







        if (simEmbed) simEmbed.style.display = 'none';







        if (simNormal) {







            simNormal.style.display = 'block';







            if (simNormalTitle) {







                if (rawTitle) {







                    simNormalTitle.style.display = 'block';







                    simNormalTitle.innerHTML = renderDiscordMarkdown(rawTitle);







                } else {







                    simNormalTitle.style.display = 'none';







                    simNormalTitle.innerHTML = '';







                }







            }







            if (simNormalContent) {







                simNormalContent.innerHTML = renderDiscordMarkdown(rawContent);







            }







        }







    } else {







        // Rich Embed Box format







        if (simNormal) simNormal.style.display = 'none';







        if (simEmbed) simEmbed.style.display = 'block';















        // Title







        simTitle.innerHTML = rawTitle ? renderDiscordMarkdown(rawTitle) : '📢 Official Announcement';















        // Content body with line-by-line markdown







        simContent.innerHTML = renderDiscordMarkdown(rawContent);















        // Thumbnail & Icon Source (Friday, Server, or None)
        let chosenAvatar = null;
        if (currentAnnAvatarMode === 'friday') {
            chosenAvatar = currentBotAvatar;
        } else if (currentAnnAvatarMode === 'server') {
            chosenAvatar = (typeof currentGuildIcon !== 'undefined' && currentGuildIcon) ? currentGuildIcon : (window.currentGuildIcon || currentBotAvatar);
        }

        if (simThumb && simThumbImg) {
            if (currentAnnAvatarMode !== 'none' && chosenAvatar) {
                simThumb.style.display = 'block';
                simThumbImg.src = chosenAvatar;
            } else {
                simThumb.style.display = 'none';
            }
        }















        // Footer







        if (simFooterText) {







            simFooterText.innerHTML = renderDiscordMarkdown(currentAnnFooterText || 'Friday Broadcast System • Official Notification');







        }







        if (simFooterIcon) {
            if (currentAnnAvatarMode !== 'none' && chosenAvatar) {
                simFooterIcon.style.display = 'block';
                simFooterIcon.src = chosenAvatar;
            } else {
                simFooterIcon.style.display = 'none';
            }
        }
    }

    // Update Attached Image / GIF Preview for BOTH Normal & Embed modes
    const mediaPreviewUrl = (window.currentAnnMediaUrl || '').trim();
    const hasMedia = mediaPreviewUrl && (mediaPreviewUrl.startsWith('http://') || mediaPreviewUrl.startsWith('https://') || mediaPreviewUrl.startsWith('/static/uploads/announcements/'));
    const simNormalMediaWrap = document.getElementById('annSimNormalMediaWrap');
    const simNormalMediaImg = document.getElementById('annSimNormalMediaImg');
    const simEmbedMediaWrap = document.getElementById('annSimEmbedMediaWrap');
    const simEmbedMediaImg = document.getElementById('annSimEmbedMediaImg');
    if (simNormalMediaWrap && simNormalMediaImg) {
        if (hasMedia && currentAnnFormat === 'normal') {
            simNormalMediaWrap.style.display = 'block';
            simNormalMediaImg.src = mediaPreviewUrl;
        } else {
            simNormalMediaWrap.style.display = 'none';
        }
    }
    if (simEmbedMediaWrap && simEmbedMediaImg) {
        if (hasMedia && currentAnnFormat !== 'normal') {
            simEmbedMediaWrap.style.display = 'block';
            simEmbedMediaImg.src = mediaPreviewUrl;
        } else {
            simEmbedMediaWrap.style.display = 'none';
        }
    }















    if (currentBotAvatar) {







        updateBotAvatars(currentBotAvatar);







    }







}















async function broadcastAnnouncement() {







    const composeSelect = document.getElementById('annComposeChannelSelect');







    let targetChannelId = composeSelect ? composeSelect.value : '';







    if (!targetChannelId) {







        targetChannelId = configuredAnnChannelId;







    }















    if (!targetChannelId) {







        return showToast('⚠️ Please select or configure a destination channel before broadcasting!');







    }















    const title = document.getElementById('annTitleInput') ? document.getElementById('annTitleInput').value.trim() : '';







    const content = document.getElementById('annContentInput') ? document.getElementById('annContentInput').value.trim() : '';















    if (!title && !content && !(window.currentAnnMediaUrl || window.currentAnnMediaLocalFile)) {
        return showToast('⚠️ Enter a title, message body, or attach an image/GIF!');
    }

    const scheduleToggle = document.getElementById('annScheduleToggle');
    const isScheduled = !!(scheduleToggle && scheduleToggle.checked);
    let scheduledTimeVal = null;
    let scheduledTs = null;

    if (isScheduled) {
        const dtInput = document.getElementById('annScheduleDateTimeInput');
        scheduledTimeVal = dtInput ? dtInput.value.trim() : '';
        if (!scheduledTimeVal) {
            return showToast('⚠️ Please select a scheduled date and time!');
        }
        const pickedDate = new Date(scheduledTimeVal);
        if (isNaN(pickedDate.getTime())) {
            return showToast('⚠️ Invalid scheduled date/time! Please pick a valid date & time.');
        }
        if (pickedDate.getTime() <= Date.now() + 15000) {
            return showToast('⚠️ Scheduled time must be in the future! (at least 1 minute ahead)');
        }
        scheduledTs = Math.floor(pickedDate.getTime() / 1000);
    }

    const btn = document.getElementById('broadcastAnnouncementBtn');
    btn.disabled = true;
    const origHtml = btn.innerHTML;
    btn.innerHTML = isScheduled ? '<span>⏳</span> Scheduling...' : '<span>⏳</span> Broadcasting...';

    try {
        const payload = {
            channel_id: targetChannelId,
            title: title,
            content: content,
            format: currentAnnFormat,
            ping: currentAnnPing,
            color: currentAnnColor,
            show_thumbnail: currentAnnAvatarMode !== 'none',
            avatar_mode: currentAnnAvatarMode,
            footer: currentAnnFooterText,
            media_url: (window.currentAnnMediaUrl || '').trim(),
            media_local_file: (window.currentAnnMediaLocalFile || '').trim(),
            media_filename: (window.currentAnnMediaFilename || '').trim()
        };
        if (isScheduled && scheduledTimeVal) {
            payload.scheduled_time = scheduledTimeVal;
            payload.scheduled_ts = scheduledTs;
            try {
                payload.timezone = Intl.DateTimeFormat().resolvedOptions().timeZone;
            } catch (e) {}
        }

        const resp = await fetch('/api/guild/' + currentGuildId + '/announcements/send', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });

        const data = await resp.json();

        if (data.success) {
            if (data.scheduled) {
                showToast('🗓️ ' + (data.message || 'Announcement scheduled successfully!'));
                if (typeof loadScheduledAnnouncements === 'function') {
                    loadScheduledAnnouncements();
                }
                const tInput = document.getElementById('annTitleInput');
                if (tInput) tInput.value = '';
                const cInput = document.getElementById('annContentInput');
                if (cInput) cInput.value = '';
                clearAnnMedia();
                if (typeof updateAnnPreview === 'function') {
                    updateAnnPreview();
                }
                if (scheduleToggle) {
                    scheduleToggle.checked = false;
                    const optWrap = document.getElementById('annScheduleOptionsWrap');
                    if (optWrap) optWrap.style.display = 'none';
                    const btnText = document.getElementById('annBroadcastBtnText');
                    if (btnText) btnText.textContent = 'Broadcast Now';
                }
            } else {
                showToast('🎉 Announcement broadcasted to #' + data.channel_name + '!');
            }
        } else {
            showToast('❌ Error: ' + (data.error || (isScheduled ? 'Failed to schedule announcement' : 'Failed to broadcast announcement')));
        }
    } catch (err) {
        console.error('Announcement error:', err);
        showToast(isScheduled ? '❌ Network error scheduling announcement' : '❌ Network error broadcasting announcement');
    } finally {
        btn.disabled = false;
        btn.innerHTML = origHtml;
    }
}















// ───────────────────── Ticket System Studio Logic ─────────────────────







let currentTicketColor = '#2dd4bf';
let currentTicketThumbnailMode = 'bot';















window.insertTicketVar = function (text) {







    const richEl = document.getElementById('ticketDescInput_rich');







    if (richEl) {







        insertEmojiOrTextIntoRichEditor(richEl, text);







        return;







    }







    const input = document.getElementById('ticketDescInput');







    if (!input) return;







    const start = input.selectionStart || 0;







    const end = input.selectionEnd || 0;







    const val = input.value;







    input.value = val.substring(0, start) + text + val.substring(end);







    input.focus();







    input.selectionStart = input.selectionEnd = start + text.length;







    updateTicketPreview();







};















function updateTicketButtonEmojiVisual(num) {







    const input = document.getElementById(`ticketBtn${num}`);







    const btn = document.getElementById(`ticketBtn${num}EmojiBtn`);







    if (!input || !btn) return;







    const raw = input.value.trim();







    const parsed = parseBtnForPreview(raw);







    if (parsed.emojiHtml) {







        btn.innerHTML = parsed.emojiHtml;







    } else {







        btn.textContent = '🙂';







    }







}















window.setTicketButtonEmoji = function (num, emojiStr) {







    const input = document.getElementById(`ticketBtn${num}`);







    if (!input) return;







    let val = input.value.trim();















    // Clean existing leading custom emoji <a?:name:id>, colon emoji :name:, or unicode emoji







    val = val.replace(/^<a?:[a-zA-Z0-9_]+:[0-9]+>\s*/, '');







    val = val.replace(/^:[a-zA-Z0-9_]+:\s*/, '');







    val = val.replace(/^[^\w\s\d<:]{1,4}\s*/, '');















    // Clean trailing or leftover colon emojis or duplicate unicode emojis







    val = val.replace(/\s*:[a-zA-Z0-9_]+:\s*$/, '').trim();







    val = val.replace(/:([a-zA-Z0-9_]+):/g, '').trim();







    val = val.replace(/\s*[^\w\s\d<:]{1,4}$/, '').trim();















    if (!val) {







        val = num === 1 ? 'General Support' : (num === 2 ? 'Giveaway Claim' : (num === 3 ? 'Report User' : 'Partnerships'));







    }















    // Put selected emoji at the 1st place!







    input.value = `${emojiStr} ${val}`;







    input.focus();







    if (input._syncToRich) input._syncToRich();







    updateTicketButtonEmojiVisual(num);







    updateTicketPreview();







};















function parseBtnForPreview(btnText) {







    let raw = (btnText || '').trim();







    let emojiHtml = '';







    let cleanLabel = raw;















    // 1. Custom emoji: <a:name:id> or <:name:id>







    const customMatch = raw.match(/<(a?):([a-zA-Z0-9_]+):([0-9]+)>/);







    if (customMatch) {







        const isAnim = customMatch[1] === 'a';







        const name = customMatch[2];







        const id = customMatch[3];







        const url = `https://cdn.discordapp.com/emojis/${id}.${isAnim ? 'gif' : 'png'}?size=48&quality=lossless`;







        emojiHtml = `<img class="discord-custom-emoji${isAnim ? ' animated' : ''}" src="${url}" alt="${name}" style="width: 18px; height: 18px; vertical-align: middle; margin-right: 6px; object-fit: contain;">`;







        cleanLabel = raw.replace(customMatch[0], '').trim();







    } else {







        // 2. Colon custom emoji: :name:







        const colonMatch = raw.match(/:([a-zA-Z0-9_]+):/);







        if (colonMatch) {







            const name = colonMatch[1].toLowerCase();







            const found = typeof currentServerEmojis !== 'undefined' ? currentServerEmojis.find(e => e.name.toLowerCase() === name) : null;







            if (found) {







                emojiHtml = `<img class="discord-custom-emoji${found.animated ? ' animated' : ''}" src="${found.url}" alt="${found.name}" style="width: 18px; height: 18px; vertical-align: middle; margin-right: 6px; object-fit: contain;">`;







            }







            cleanLabel = raw.replace(colonMatch[0], '').trim();







        } else {







            // 3. Leading unicode emoji







            const uniMatch = raw.match(/^([^\w\s\d<:]{1,4})\s*/);







            if (uniMatch) {







                emojiHtml = `<span style="font-size: 16px; margin-right: 6px; vertical-align: middle;">${uniMatch[1].trim()}</span>`;







                cleanLabel = raw.substring(uniMatch[0].length).trim();







            }







        }







    }















    // Clean any trailing or leftover colon emojis or duplicate standard emojis from label







    cleanLabel = cleanLabel.replace(/^([^\w\s\d<:]{1,4})\s*/, '').replace(/\s*([^\w\s\d<:]{1,4})$/, '').replace(/:([a-zA-Z0-9_]+):/g, '').trim();







    if (!cleanLabel) cleanLabel = "Support";















    return { emojiHtml, cleanLabel };







}















window.applyTicketPreset = function (type) {







    const b1 = document.getElementById('ticketBtn1');







    const b2 = document.getElementById('ticketBtn2');







    const b3 = document.getElementById('ticketBtn3');







    const b4 = document.getElementById('ticketBtn4');







    if (!b1) return;















    if (type === 'support') {







        b1.value = '💬 General Support';







        if (b2) b2.value = '';







        if (b3) b3.value = '';







        if (b4) b4.value = '';







    } else if (type === 'support_gw') {







        b1.value = '💬 General Support';







        if (b2) b2.value = '🎁 Giveaway Claim';







        if (b3) b3.value = '';







        if (b4) b4.value = '';







    } else if (type === 'full') {







        b1.value = '💬 General Support';







        if (b2) b2.value = '🎁 Giveaway Claim';







        if (b3) b3.value = '🛡️ Report User';







        if (b4) b4.value = '💼 Partnerships';







    }







    syncAllRichEmojiEditors();







    updateTicketPreview();







    showToast('✨ Ticket button preset applied!');







};















function updateTicketPreview() {







    const titleEl = document.getElementById('ticketTitleInput');







    const descEl = document.getElementById('ticketDescInput');







    const simTitle = document.getElementById('ticketSimTitle');







    const simDesc = document.getElementById('ticketSimDesc');







    const simEmbed = document.getElementById('ticketEmbedSimulation');







    const simThumb = document.getElementById('ticketSimThumbnail');







    const simThumbImg = document.getElementById('ticketSimThumbnailImg');







    const buttonsRow = document.getElementById('ticketSimButtonsRow');







    const simAvatar = document.getElementById('ticketSimAvatar');















    if (!simTitle || !simDesc || !simEmbed) return;















    // Apply color accent stripe







    simEmbed.style.borderLeftColor = currentTicketColor;















    // Update Avatar







    if (simAvatar && currentBotAvatar) {







        simAvatar.innerHTML = `<img src="${currentBotAvatar}" alt="Friday">`;







    }















    // Render Title







    const rawTitle = titleEl ? titleEl.value.trim() : '';







    simTitle.innerHTML = rawTitle ? renderDiscordMarkdown(rawTitle) : '🎫 Server Support & Help Desk';















    // Render Description with rich markdown & emojis







    const rawDesc = descEl ? descEl.value : '';







    simDesc.innerHTML = rawDesc ? renderDiscordMarkdown(rawDesc) : 'Click an inquiry button below to open a ticket.';















    // Thumbnail
    if (simThumb && simThumbImg) {
        if (currentTicketThumbnailMode === 'bot' && currentBotAvatar) {
            simThumb.style.display = 'block';
            simThumbImg.src = currentBotAvatar;
        } else if (currentTicketThumbnailMode === 'server' && typeof currentGuildIcon !== 'undefined' && currentGuildIcon) {
            simThumb.style.display = 'block';
            simThumbImg.src = currentGuildIcon;
        } else {
            simThumb.style.display = 'none';
        }
    }















    // Buttons Action Row - Render exactly as Discord secondary buttons with emoji at the 1st place!







    if (buttonsRow) {







        buttonsRow.innerHTML = '';







        const b1 = document.getElementById('ticketBtn1') ? document.getElementById('ticketBtn1').value.trim() : '';







        const b2 = document.getElementById('ticketBtn2') ? document.getElementById('ticketBtn2').value.trim() : '';







        const b3 = document.getElementById('ticketBtn3') ? document.getElementById('ticketBtn3').value.trim() : '';







        const b4 = document.getElementById('ticketBtn4') ? document.getElementById('ticketBtn4').value.trim() : '';















        const activeButtons = [b1, b2, b3, b4].filter(Boolean);







        if (activeButtons.length === 0) {







            activeButtons.push('💬 General Support');







        }















        activeButtons.forEach(btnText => {







            const { emojiHtml, cleanLabel } = parseBtnForPreview(btnText);







            const btnEl = document.createElement('button');







            btnEl.type = 'button';







            btnEl.className = 'discord-btn-secondary';







            btnEl.style.cssText = 'background: #4e5058; color: #ffffff; border: none; border-radius: 8px; padding: 7px 14px; font-size: 13px; font-weight: 500; display: inline-flex; align-items: center; justify-content: center; cursor: pointer; transition: background 0.15s ease; box-shadow: 0 1px 2px rgba(0,0,0,0.2);';







            btnEl.innerHTML = `${emojiHtml}<span>${escapeHtml(cleanLabel)}</span>`;







            btnEl.addEventListener('click', () => {







                showToast(`ℹ️ Simulated: Clicking "${cleanLabel}" opens an isolated ticket channel!`);







            });







            buttonsRow.appendChild(btnEl);







        });







    }















        [1, 2, 3, 4].forEach(n => updateTicketButtonEmojiVisual(n));
    updateTicketDmPreview();
}

function updateTicketDmPreview() {
    const titleEl = document.getElementById('ticketDmTitleInput');
    const descEl = document.getElementById('ticketDmDescInput');
    const colorEl = document.getElementById('ticketDmColorInput');
    const cardEl = document.getElementById('ticketSimDmCard');
    const simTitle = document.getElementById('ticketSimDmTitle');
    const simDesc = document.getElementById('ticketSimDmDesc');
    const notifyToggle = document.getElementById('ticketDmNotifyToggle');
    const wrapper = document.getElementById('ticketDmCustomizationWrapper');

    if (notifyToggle && wrapper) {
        wrapper.style.opacity = notifyToggle.checked ? '1' : '0.4';
        wrapper.style.pointerEvents = notifyToggle.checked ? 'auto' : 'none';
    }

    if (!cardEl || !simTitle || !simDesc) return;

    const color = colorEl ? colorEl.value : '#2dd4bf';
    cardEl.style.borderLeftColor = color;

    let rawTitle = titleEl ? titleEl.value.trim() : '';
    if (!rawTitle) rawTitle = '🎫 Ticket Closed • {ticket}';
    let safeTitle = rawTitle.replace(/\{user\}/gi, '@Member')
        .replace(/\{username\}/gi, 'Member')
        .replace(/\{ticket\}/gi, 'ticket-001-general')
        .replace(/\{reason\}/gi, 'Issue resolved')
        .replace(/\{closer\}/gi, '@Staff')
        .replace(/\{closer_name\}/gi, 'Staff')
        .replace(/\{server\}/gi, 'The Heaven')
        .replace(/\{claimed_by\}/gi, '@Staff');

    simTitle.innerHTML = typeof renderDiscordMarkdown === 'function' ? renderDiscordMarkdown(safeTitle) : escapeHtml(safeTitle);

    let rawDesc = descEl ? descEl.value : '';
    if (!rawDesc) {
        rawDesc = 'Hello {user}, your ticket **{ticket}** in **{server}** has been closed.\n\n**Closed By:** {closer}\n**Reason:** {reason}\n\nThank you for reaching out! If you have further questions, feel free to open a new ticket.';
    }
    let safeDesc = rawDesc.replace(/\{user\}/gi, '@Member')
        .replace(/\{username\}/gi, 'Member')
        .replace(/\{ticket\}/gi, 'ticket-001-general')
        .replace(/\{reason\}/gi, 'Issue resolved')
        .replace(/\{closer\}/gi, '@Staff')
        .replace(/\{closer_name\}/gi, 'Staff')
        .replace(/\{server\}/gi, 'The Heaven')
        .replace(/\{claimed_by\}/gi, '@Staff');

    simDesc.innerHTML = typeof renderDiscordMarkdown === 'function' ? renderDiscordMarkdown(safeDesc) : escapeHtml(safeDesc);
}
















async function loadTicketsSettings() {







    try {







        const resp = await fetch(`/api/guild/${currentGuildId}/tickets`);







        const data = await resp.json();







        const roleSelect = document.getElementById('ticketRoleSelect');







        if (roleSelect && data.support_role_id) {







            roleSelect.value = String(data.support_role_id);







        }















        // Restore latest deployed panel OR saved config draft







        const panels = data.panels ? Object.values(data.panels) : [];







        const p = data.config || (panels.length > 0 ? panels[panels.length - 1] : null);







        if (p) {







            const chanSelect = document.getElementById('ticketPanelChannelSelect');







            if (chanSelect && p.channel_id) {







                chanSelect.value = String(p.channel_id);







            }















            const catSelect = document.getElementById('ticketCategorySelect');







            if (catSelect && p.category_id) {







                catSelect.value = String(p.category_id);







            }















            const transChanSelect = document.getElementById('ticketTranscriptChannelSelect');







            if (transChanSelect && p.transcript_channel_id !== undefined) {







                transChanSelect.value = p.transcript_channel_id ? String(p.transcript_channel_id) : '';







            }















            const transCatSelect = document.getElementById('ticketTranscriptCategorySelect');







            if (transCatSelect && p.transcript_category_id !== undefined) {







                transCatSelect.value = p.transcript_category_id ? String(p.transcript_category_id) : '';







            }















            const privToggle = document.getElementById('ticketPrivateToggle');







            if (privToggle && p.private !== undefined) {







                privToggle.checked = Boolean(p.private);







            }















            const transToggle = document.getElementById('ticketTranscriptToggle');
            if (transToggle && p.transcription !== undefined) {
                transToggle.checked = Boolean(p.transcription);
                const wrapper = document.getElementById('ticketTranscriptCategoryWrapper');
                if (wrapper) {
                    wrapper.style.opacity = transToggle.checked ? '1' : '0.4';
                    wrapper.style.pointerEvents = transToggle.checked ? 'auto' : 'none';
                }
            }















            const titleInput = document.getElementById('ticketTitleInput');







            if (titleInput && p.title) {







                titleInput.value = p.title;







            }















            const descInput = document.getElementById('ticketDescInput');







            if (descInput && p.description) {







                descInput.value = p.description;







            }















            if (p.buttons && Array.isArray(p.buttons)) {







                const b1 = document.getElementById('ticketBtn1');







                const b2 = document.getElementById('ticketBtn2');







                const b3 = document.getElementById('ticketBtn3');







                const b4 = document.getElementById('ticketBtn4');







                if (b1) b1.value = p.buttons[0] || '';







                if (b2) b2.value = p.buttons[1] || '';







                if (b3) b3.value = p.buttons[2] || '';







                if (b4) b4.value = p.buttons[3] || '';







            }















            if (p.color) {







                let hex;







                if (typeof p.color === 'number') {







                    hex = '#' + p.color.toString(16).padStart(6, '0');







                } else {







                    hex = String(p.color);







                }







                currentTicketColor = hex;







                const hexEl = document.getElementById('ticketColorHexCode');







                if (hexEl) hexEl.textContent = hex;







                const colInput = document.getElementById('ticketCustomColorInput');







                if (colInput) colInput.value = hex;







                document.querySelectorAll('.ticket-theme-chip').forEach(c => {
                    c.classList.toggle('active', c.dataset.color.toLowerCase() === hex.toLowerCase());
                });
            }

            // Restore Embed Thumbnail Mode ('bot' | 'server' | 'none')
            currentTicketThumbnailMode = ['bot', 'server', 'none'].includes(p.thumbnail_mode) ? p.thumbnail_mode : 'bot';
            document.querySelectorAll('.ticket-thumb-opt').forEach(b => {
                b.classList.toggle('active', b.dataset.mode === currentTicketThumbnailMode);
            });
            const thumbHidden = document.getElementById('ticketThumbnailMode');
            if (thumbHidden) thumbHidden.value = currentTicketThumbnailMode;

            // Restore Member DM & Modal settings
            const dmNotifyToggle = document.getElementById('ticketDmNotifyToggle');
            if (dmNotifyToggle && p.dm_on_close !== undefined) {
                dmNotifyToggle.checked = Boolean(p.dm_on_close);
                const dmWrap = document.getElementById('ticketDmCustomizationWrapper');
                if (dmWrap) {
                    dmWrap.style.opacity = dmNotifyToggle.checked ? '1' : '0.4';
                    dmWrap.style.pointerEvents = dmNotifyToggle.checked ? 'auto' : 'none';
                }
            }

            const closeModalToggle = document.getElementById('ticketCloseModalToggle');
            if (closeModalToggle && p.dm_require_modal !== undefined) {
                closeModalToggle.checked = Boolean(p.dm_require_modal);
            }

            const dmTitleInput = document.getElementById('ticketDmTitleInput');
            if (dmTitleInput && p.dm_title) {
                dmTitleInput.value = p.dm_title;
            }

            const dmDescInput = document.getElementById('ticketDmDescInput');
            if (dmDescInput && p.dm_description) {
                dmDescInput.value = p.dm_description;
            }

            const dmColorInput = document.getElementById('ticketDmColorInput');
            if (dmColorInput && p.dm_color) {
                dmColorInput.value = p.dm_color;
            }







        }







    } catch (e) {







        console.error("Failed to load ticket settings", e);







    } finally {







        syncAllRichEmojiEditors();







        updateTicketPreview();







    }







}















async function saveTicketConfig() {







    const btn = document.getElementById('saveTicketConfigBtn');







    const channel_id = document.getElementById('ticketPanelChannelSelect').value;







    const category_id = document.getElementById('ticketCategorySelect').value;







    const support_role_id = document.getElementById('ticketRoleSelect').value;







    const transcript_channel_id = document.getElementById('ticketTranscriptChannelSelect').value;







    const transcript_category_id = document.getElementById('ticketTranscriptCategorySelect').value;







    







    const title = document.getElementById('ticketTitleInput').value;







    const desc = document.getElementById('ticketDescInput').value;







    







    const b1 = document.getElementById('ticketBtn1').value;







    const b2 = document.getElementById('ticketBtn2').value;







    const b3 = document.getElementById('ticketBtn3').value;







    const b4 = document.getElementById('ticketBtn4').value;







    







    const privateTicket = document.getElementById('ticketPrivateToggle').checked;







        const dm_on_close = document.getElementById('ticketDmNotifyToggle')?.checked !== false;
    const dm_require_modal = document.getElementById('ticketCloseModalToggle')?.checked !== false;
    const dm_title = document.getElementById('ticketDmTitleInput')?.value || '🎫 Ticket Closed • {ticket}';
    const dm_description = document.getElementById('ticketDmDescInput')?.value || '';
    const dm_color = document.getElementById('ticketDmColorInput')?.value || '#2dd4bf';

    const transcription = document.getElementById('ticketTranscriptToggle').checked;















    if (btn) btn.disabled = true;















    try {







        const payload = {







channel_id,







            category_id,







            support_role_id,







            transcript_channel_id,







            transcript_category_id,







            title,







            description: desc,







            buttons: [b1, b2, b3, b4].filter(x => x.trim() !== ''),







            private: privateTicket,







            transcription,







            color: currentTicketColor,
            thumbnail_mode: currentTicketThumbnailMode,
            dm_on_close,
            dm_require_modal,
            dm_title,
            dm_description,
            dm_color
        };















        const resp = await fetch(`/api/guild/${currentGuildId}/tickets/config`, {







            method: 'POST',







            headers: { 'Content-Type': 'application/json' },







            body: JSON.stringify(payload)







        });







        const data = await resp.json();







        if (data.success) {







            showToast('💾 Ticket settings draft saved successfully!');







        } else {







            showToast('❌ ' + (data.error || 'Failed to save settings'));







        }







    } catch(e) {







        showToast('❌ Network error saving ticket settings');







    } finally {







        if (btn) btn.disabled = false;







    }







}















async function deployTicketPanel() {







    const btn = document.getElementById('deployTicketPanelBtn');







    







    const channel_id = document.getElementById('ticketPanelChannelSelect').value;







    const category_id = document.getElementById('ticketCategorySelect').value;







    const support_role_id = document.getElementById('ticketRoleSelect').value;







    const transcript_channel_id = document.getElementById('ticketTranscriptChannelSelect').value;







    const transcript_category_id = document.getElementById('ticketTranscriptCategorySelect').value;







    







    const title = document.getElementById('ticketTitleInput').value;







    const desc = document.getElementById('ticketDescInput').value;







    







    const b1 = document.getElementById('ticketBtn1').value;







    const b2 = document.getElementById('ticketBtn2').value;







    const b3 = document.getElementById('ticketBtn3').value;







    const b4 = document.getElementById('ticketBtn4').value;







    







    const privateTicket = document.getElementById('ticketPrivateToggle').checked;
    const transcription = document.getElementById('ticketTranscriptToggle').checked;
    const dm_on_close = document.getElementById('ticketDmNotifyToggle')?.checked !== false;
    const dm_require_modal = document.getElementById('ticketCloseModalToggle')?.checked !== false;
    const dm_title = document.getElementById('ticketDmTitleInput')?.value || '🎫 Ticket Closed • {ticket}';
    const dm_description = document.getElementById('ticketDmDescInput')?.value || '';
    const dm_color = document.getElementById('ticketDmColorInput')?.value || '#2dd4bf';















    if (!channel_id) return showToast('⚠️ Select a Panel Channel!');







    if (!category_id) return showToast('⚠️ Select a Ticket Category!');







    if (!b1.trim()) return showToast('⚠️ Button 1 is required!');















    btn.disabled = true;







    const origHtml = btn.innerHTML;







    btn.innerHTML = `<span>⏳</span> Deploying...`;















    try {







        // First save support role







        await fetch(`/api/guild/${currentGuildId}/tickets`, {







            method: 'POST',







            headers: { 'Content-Type': 'application/json' },







            body: JSON.stringify({ support_role_id })







        });















        // Then deploy panel with theme color & transcript destination







        const payload = {







channel_id,







            category_id,







            title,







            description: desc,







            buttons: [b1, b2, b3, b4].filter(x => x.trim() !== ''),







            private: privateTicket,







            transcription,







            transcript_channel_id,







            transcript_category_id,







            color: currentTicketColor,
            thumbnail_mode: currentTicketThumbnailMode,
            dm_on_close,
            dm_require_modal,
            dm_title,
            dm_description,
            dm_color
        };















        const resp = await fetch(`/api/guild/${currentGuildId}/tickets/panel`, {







            method: 'POST',







            headers: { 'Content-Type': 'application/json' },







            body: JSON.stringify(payload)







        });







        







        const data = await resp.json();







        if (data.success) {







            showToast('🎉 Interactive Ticket Panel deployed to your server!');







        } else {







            showToast('❌ Error: ' + (data.error || 'Failed to deploy panel'));







        }







    } catch (e) {







        showToast('❌ Network Error deploying panel');







    } finally {







        btn.disabled = false;







        btn.innerHTML = origHtml;







    }







}















// ───────────────────── Mention Autocomplete System ─────────────────────







let activeMentionInput = null;







let mentionMatchStart = -1;















function setupMentionAutocomplete() {







    const popover = document.getElementById('mentionAutocompletePopover');







    const popoverList = document.getElementById('mentionPopoverList');







    if (!popover || !popoverList) return;















    const targetSelectors = [







        '#annContentInput', '#annTitleInput',







        '#ticketTitleInput', '#ticketDescInput',







        '#ticketBtn1', '#ticketBtn2', '#ticketBtn3', '#ticketBtn4',







        '#levelMessageInput', '#rrTitleInput', '#rrDescInput'







    ];















    document.querySelectorAll(targetSelectors.join(',')).forEach(el => {







        el.addEventListener('input', () => handleMentionInput(el));







        el.addEventListener('keydown', (e) => {







            if (popover.classList.contains('open') && e.key === 'Escape') {







                closeMentionPopover();







            }







        });







    });















    document.addEventListener('click', (e) => {







        if (!popover.contains(e.target) && e.target !== activeMentionInput) {







            closeMentionPopover();







        }







    });







}















function handleMentionInput(inputEl) {







    const popover = document.getElementById('mentionAutocompletePopover');







    const popoverList = document.getElementById('mentionPopoverList');







    if (!popover || !popoverList) return;















    const cursor = inputEl.selectionStart;







    const text = inputEl.value.slice(0, cursor);







    







    // Check if we just typed @ or @something without whitespace







    const match = text.match(/@([a-zA-Z0-9_]*)$/);







    if (!match) {







        closeMentionPopover();







        return;







    }















    activeMentionInput = inputEl;







    mentionMatchStart = cursor - match[0].length;







    const query = match[1].toLowerCase();















    // Collect matching roles and members







    const roles = (currentGuildRoles || []).filter(r => r.name.toLowerCase().includes(query));







    const members = (currentGuildMembers || []).filter(m => m.username.toLowerCase().includes(query));















    popoverList.innerHTML = '';















    // Special mentions







    if ('everyone'.includes(query)) {







        appendMentionItem(popoverList, {







            type: 'special',







            tag: '@everyone',







            label: '@everyone',







            sub: 'Notify all members in channel',







            color: '#f87171'







        });







    }







    if ('here'.includes(query)) {







        appendMentionItem(popoverList, {







            type: 'special',







            tag: '@here',







            label: '@here',







            sub: 'Notify online members in channel',







            color: '#fbbf24'







        });







    }















    // Roles (up to 8)







    roles.slice(0, 8).forEach(r => {







        appendMentionItem(popoverList, {







            type: 'role',







            tag: `<@&${r.id}>`,







            label: `@${r.name}`,







            sub: `Role • ${r.id}`,







            color: r.color || '#5865f2'







        });







    });















    // Members (up to 10)







    members.slice(0, 10).forEach(m => {







        appendMentionItem(popoverList, {







            type: 'member',







            tag: `<@${m.id}>`,







            label: `@${m.username}`,







            sub: `Member • ${m.id}`,







            avatar: m.avatar







        });







    });















    if (popoverList.children.length === 0) {







        popoverList.innerHTML = '<div style="padding: 10px; font-size: 12px; color: #949ba4; text-align: center;">No matching roles or members</div>';







    }















    // Position popover relative to input element







    const rect = inputEl.getBoundingClientRect();







    popover.style.position = 'fixed';







    popover.style.left = `${Math.max(10, Math.min(window.innerWidth - 300, rect.left))}px`;







    







    let top = rect.bottom + 6;







    if (top + 260 > window.innerHeight) {







        top = Math.max(10, rect.top - 260);







    }







    popover.style.top = `${top}px`;







    popover.classList.add('open');







}















function appendMentionItem(container, item) {







    const div = document.createElement('div');







    div.className = 'mention-popover-item';







    







    let iconHtml = '';







    if (item.avatar) {







        iconHtml = `<img src="${item.avatar}" style="width: 20px; height: 20px; border-radius: 50%; object-fit: cover;" alt="">`;







    } else {







        const bg = item.color || '#5865f2';







        iconHtml = `<div style="width: 14px; height: 14px; border-radius: 50%; background: ${bg}; flex-shrink: 0;"></div>`;







    }















    div.innerHTML = `







        <div style="display: flex; align-items: center; gap: 8px; flex: 1; min-width: 0;">







            ${iconHtml}







            <span class="mention-item-name" style="color: ${item.color || '#ffffff'};">${escapeHtml(item.label)}</span>







        </div>







        <span class="mention-item-sub">${escapeHtml(item.sub)}</span>







    `;















    div.addEventListener('click', (e) => {







        e.preventDefault();







        e.stopPropagation();







        insertMentionTag(item.tag);







    });















    container.appendChild(div);







}















function insertMentionTag(tag) {







    if (!activeMentionInput || mentionMatchStart < 0) return;







    const input = activeMentionInput;







    const val = input.value;







    const cursor = input.selectionStart;







    







    // Replace text from mentionMatchStart to cursor with tag + ' '







    const before = val.slice(0, mentionMatchStart);







    const after = val.slice(cursor);







    input.value = before + tag + ' ' + after;







    







    const newPos = before.length + tag.length + 1;







    input.selectionStart = input.selectionEnd = newPos;







    input.focus();







    







    closeMentionPopover();







    







    // Trigger input event for live preview updates!







    input.dispatchEvent(new Event('input', { bubbles: true }));







}















function closeMentionPopover() {







    const popover = document.getElementById('mentionAutocompletePopover');







    if (popover) popover.classList.remove('open');







    activeMentionInput = null;







    mentionMatchStart = -1;







}























// ───────────────────── Member Real-time Search ─────────────────────







function setupMemberSearch() {







    function filterSelect(searchInputId, selectId) {







        const searchInput = document.getElementById(searchInputId);







        const select = document.getElementById(selectId);







        if (!searchInput || !select) return;







        







        searchInput.addEventListener('input', (e) => {







            const query = e.target.value.toLowerCase();







            Array.from(select.options).forEach(opt => {







                if (opt.value === "") return; // Skip placeholder







                const text = opt.text.toLowerCase();







                opt.style.display = text.includes(query) ? '' : 'none';







            });







        });







    }







    







    filterSelect('whitelistSearch', 'whitelistSelect');







    filterSelect('abuseWhitelistSearch', 'abuseWhitelistSelect');







}























// ───────────────────── Custom Searchable Select ─────────────────────







function initCustomSelects() {







    document.querySelectorAll('select.searchable-select').forEach(select => {







        if (select.nextElementSibling && select.nextElementSibling.classList.contains('custom-select-wrapper')) {







            select.nextElementSibling.remove();







        }







        







        select.style.display = 'none'; // hide original select







        







        const wrapper = document.createElement('div');







        wrapper.className = 'custom-select-wrapper';







        







        const trigger = document.createElement('div');







        trigger.className = 'custom-select-trigger';







        trigger.innerHTML = `<span>${select.options[select.selectedIndex]?.text || 'Select...'}</span>







            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">







                <path d="m6 9 6 6 6-6"/>







            </svg>`;







            







        const dropdown = document.createElement('div');







        dropdown.className = 'custom-select-dropdown';







        







        const searchBox = document.createElement('div');







        searchBox.className = 'custom-select-search';







        const searchInput = document.createElement('input');







        searchInput.type = 'text';







        searchInput.placeholder = 'Search...';







        searchBox.appendChild(searchInput);







        







        const optionsContainer = document.createElement('div');







        optionsContainer.className = 'custom-select-options';







        







        function renderOptions(query = '') {







            optionsContainer.innerHTML = '';







            Array.from(select.options).forEach(opt => {







                if (opt.value === "") return; // Skip empty placeholder







                if (opt.text.toLowerCase().includes(query.toLowerCase())) {







                    const optEl = document.createElement('div');







                    optEl.className = 'custom-select-option' + (opt.selected ? ' selected' : '');







                    optEl.textContent = opt.text;







                    optEl.addEventListener('click', () => {







                        select.value = opt.value;







                        select.dispatchEvent(new Event('change'));







                        trigger.querySelector('span').textContent = opt.text;







                        wrapper.classList.remove('open');







                        renderOptions(); // Reset selected state







                    });







                    optionsContainer.appendChild(optEl);







                }







            });







        }







        







        renderOptions();







        







        dropdown.appendChild(searchBox);







        dropdown.appendChild(optionsContainer);







        wrapper.appendChild(trigger);







        wrapper.appendChild(dropdown);







        select.parentNode.insertBefore(wrapper, select.nextSibling);







        







        trigger.addEventListener('click', (e) => {







            document.querySelectorAll('.custom-select-wrapper').forEach(w => {







                if (w !== wrapper) w.classList.remove('open');







            });







            wrapper.classList.toggle('open');







            if (wrapper.classList.contains('open')) {







                searchInput.focus();







                searchInput.value = '';







                renderOptions();







            }







        });







        







        searchInput.addEventListener('input', (e) => renderOptions(e.target.value));







        







        document.addEventListener('click', (e) => {







            if (!wrapper.contains(e.target)) wrapper.classList.remove('open');







        });







        







        // Sync trigger text if original select changes externally







        select.addEventListener('change', () => {







            const selectedOpt = select.options[select.selectedIndex];







            if (selectedOpt) trigger.querySelector('span').textContent = selectedOpt.text;







        });







    });







}























// ───────────────────── Custom Bot Responses (Comprehensive Codebase Audit) ─────────────────────







const ALL_RESPONSE_FIELDS = [







    'resp_ban_success',







    'resp_unban_success',







    'resp_timeout_success',







    'resp_untimeout_success',







    'resp_purge_success',







    'resp_nick_success',







    'resp_nick_reset',







    'resp_announcement_confirm_prompt',







    'resp_announcement_broadcast_success',







    'resp_announcement_cancel',







    'resp_announcement_timeout',







    'resp_announcement_access_denied',







    'resp_announcement_perm_err',







    'resp_ticket_welcome_msg',







    'resp_ticket_already_open',







    'resp_ticket_created_ack',







    'resp_ticket_closing_msg',







    'resp_ticket_created_success',







    'resp_abuse_warning_msg',







    'resp_abuse_edit_warning_msg',







    'resp_security_invite_warn',







    'resp_security_spam_warn',







    'resp_security_link_warn',







    'resp_perm_err_timeout',







    'resp_admin_timeout_err',







    'resp_not_timed_out',







    'resp_perm_err_ban',







    'resp_perm_err_unban',







    'resp_perm_err_purge',







    'resp_hierarchy_err',







    'resp_unban_not_found',







    'resp_nick_perm_err',







    'resp_nick_bot_err',







    'resp_level_up_msg',







    'resp_lockdown_initiated',







    'resp_lockdown_lifted',







    'resp_ai_manipulation_refusal'







];















async function loadResponsesSettings() {







    try {







        const resp = await fetch(`/api/guild/${currentGuildId}/responses`);







        const data = await resp.json();







        if (data.success && data.config) {







            ALL_RESPONSE_FIELDS.forEach(fieldId => {







                const key = fieldId.replace('resp_', '');







                const input = document.getElementById(fieldId);







                if (input && data.config[key] !== undefined) {







                    input.value = data.config[key];







                }







            });







            document.querySelectorAll('input[id^="resp_"]').forEach(input => {







                const key = input.id.replace('resp_', '');







                if (data.config[key] !== undefined) {







                    input.value = data.config[key];







                }







            });







            const autoAiInput = document.getElementById('autoAiThinkingInput');







            if (autoAiInput && data.config['ai_thinking'] !== undefined) {







                autoAiInput.value = data.config['ai_thinking'];







            }







            initAllRichEmojiEditors();







            syncAllRichEmojiEditors();







        }







    } catch(e) {







        console.error("Failed to load custom responses", e);







    }







}































const CUSTOM_RESPONSES_SCHEMA = [







    {"id": "ban_success", "label": "Ban Success Message", "category": "Moderation", "vars": ["{member}", "{reason}"]},







    {"id": "unban_success", "label": "Unban Success Message", "category": "Moderation", "vars": ["{member}"]},







    {"id": "timeout_success", "label": "Timeout Success Message", "category": "Moderation", "vars": ["{member}", "{minutes}", "{reason}"]},







    {"id": "untimeout_success", "label": "Untimeout Success Message", "category": "Moderation", "vars": ["{member}"]},







    {"id": "purge_success", "label": "Purge Messages Success", "category": "Moderation", "vars": ["{count}"]},







    {"id": "warn_success", "label": "Warning Issued Message", "category": "Moderation", "vars": ["{member}", "{reason}", "{warns}"]},







    {"id": "nick_success", "label": "Nickname Change Success", "category": "Moderation", "vars": ["{member}", "{nick}"]},







    {"id": "nick_reset", "label": "Nickname Reset Success", "category": "Moderation", "vars": ["{member}"]},







    {"id": "announcement_confirm_prompt", "label": "Broadcast Confirmation Prompt", "category": "Announcements", "vars": ["{channel}"]},







    {"id": "announcement_broadcast_success", "label": "Broadcast Sent Successfully", "category": "Announcements", "vars": ["{channel}", "{url}"]},







    {"id": "announcement_cancel", "label": "Broadcast Cancelled Notice", "category": "Announcements", "vars": []},







    {"id": "announcement_timeout", "label": "Broadcast Timed Out Notice", "category": "Announcements", "vars": []},







    {"id": "announcement_access_denied", "label": "Announcement Permission Denied Alert", "category": "Announcements", "vars": []},







    {"id": "announcement_perm_err", "label": "Bot Missing Perms in Announcement Channel", "category": "Announcements", "vars": ["{channel}"]},







    {"id": "ticket_welcome_msg", "label": "Welcome Message Inside Ticket", "category": "Tickets", "vars": ["{member}"]},







    {"id": "ticket_already_open", "label": "Existing Ticket Open Alert", "category": "Tickets", "vars": ["{channel}"]},







    {"id": "ticket_created_ack", "label": "Ticket Creation Acknowledgement", "category": "Tickets", "vars": []},







    {"id": "ticket_closing_msg", "label": "Ticket Closing Countdown", "category": "Tickets", "vars": []},







    {"id": "ticket_created_success", "label": "Ticket Created Direct Confirmation", "category": "Tickets", "vars": ["{channel}"]},







    {"id": "abuse_warning_msg", "label": "Banned Word Warning", "category": "Security & Filters", "vars": ["{member}"]},







    {"id": "abuse_edit_warning_msg", "label": "Edited Message Banned Word Warning", "category": "Security & Filters", "vars": ["{member}"]},







    {"id": "security_invite_warn", "label": "Unauthorized Invite Link Warning", "category": "Security & Filters", "vars": ["{member}"]},







    {"id": "security_spam_warn", "label": "Rapid Spam Velocity Warning", "category": "Security & Filters", "vars": ["{member}"]},







    {"id": "security_link_warn", "label": "External Link Warning", "category": "Security & Filters", "vars": ["{member}"]},







    {"id": "perm_err_timeout", "label": "Timeout Permission / Role Error", "category": "Permissions & Ephemeral Errors", "vars": ["{member}"]},







    {"id": "admin_timeout_err", "label": "Administrator Timeout Restriction", "category": "Permissions & Ephemeral Errors", "vars": []},







    {"id": "not_timed_out", "label": "Target Not Timed Out Alert", "category": "Permissions & Ephemeral Errors", "vars": ["{member}"]},







    {"id": "perm_err_ban", "label": "Ban Permission / Role Error", "category": "Permissions & Ephemeral Errors", "vars": ["{member}"]},







    {"id": "perm_err_unban", "label": "Unban Permission Error", "category": "Permissions & Ephemeral Errors", "vars": []},







    {"id": "unban_not_found", "label": "Unban Target Not Found", "category": "Permissions & Ephemeral Errors", "vars": ["{user}"]},







    {"id": "perm_err_purge", "label": "Purge Permission Error", "category": "Permissions & Ephemeral Errors", "vars": []},







    {"id": "hierarchy_err", "label": "Staff Role Hierarchy Alert", "category": "Permissions & Ephemeral Errors", "vars": ["{member}"]},







    {"id": "nick_perm_err", "label": "Staff Missing Manage Nicknames Perm", "category": "Permissions & Ephemeral Errors", "vars": []},







    {"id": "nick_bot_err", "label": "Bot Role Lower Than Target (Nickname)", "category": "Permissions & Ephemeral Errors", "vars": []},







    {"id": "level_up_msg", "label": "Milestone Level-Up Message", "category": "Community & Lockdown", "vars": ["{user}", "{level}"]},







    {"id": "lockdown_initiated", "label": "Server Lockdown Initiated Notice", "category": "Community & Lockdown", "vars": ["{privated}", "{ignored}"]},







    {"id": "lockdown_lifted", "label": "Server Lockdown Lifted Notice", "category": "Community & Lockdown", "vars": ["{count}"]},







    {"id": "music_connected", "label": "Voice Channel Connected", "category": "Music & Audio", "vars": ["{channel}"]},







    {"id": "music_already_connected", "label": "Already Connected Alert", "category": "Music & Audio", "vars": ["{channel}"]},







    {"id": "music_moved", "label": "Moved Voice Channel Notice", "category": "Music & Audio", "vars": ["{channel}"]},







    {"id": "music_not_in_vc", "label": "User Not In Voice Channel Alert", "category": "Music & Audio", "vars": []},







    {"id": "music_bot_not_in_vc", "label": "Bot Not In Voice Channel Alert", "category": "Music & Audio", "vars": []},







    {"id": "music_disconnected", "label": "Voice Channel Disconnected", "category": "Music & Audio", "vars": []},







    {"id": "music_nothing_playing", "label": "Nothing Playing Alert", "category": "Music & Audio", "vars": []},







    {"id": "music_paused", "label": "Playback Paused Notice", "category": "Music & Audio", "vars": []},







    {"id": "music_resumed", "label": "Playback Resumed Notice", "category": "Music & Audio", "vars": []},







    {"id": "music_skipped", "label": "Track Skipped Notice", "category": "Music & Audio", "vars": []},







    {"id": "music_stopped", "label": "Playback Stopped Notice", "category": "Music & Audio", "vars": []},







    {"id": "music_queue_empty", "label": "Queue Empty Alert", "category": "Music & Audio", "vars": []},







    {"id": "ai_thinking", "label": "AI Processing / Thinking Message", "category": "AI Assistant & Conversation", "vars": ["{user}"]},







    {"id": "ai_manipulation_refusal", "label": "Anti-Manipulation & Anti-Parrot Refusal", "category": "AI Assistant & Conversation", "vars": ["{user}"]},







    {"id": "welcome_greeting_text", "label": "Server Join Welcome Message", "category": "Welcomer", "vars": ["{user}", "{username}", "{server}", "{member_count}", "{channel}", "{rules}"]},
    {"id": "farewell_notice_text", "label": "Server Leave Farewell Notice", "category": "Welcomer", "vars": ["{user_display}", "{username}", "{id}", "{server}", "{member_count}", "{channel}"]},
    {"id": "gw_participants_response", "label": "Giveaway Participants Response Header", "category": "Giveaways", "vars": ["{emoji}", "{prize}", "{count}", "{server}"]},
    {"id": "gw_no_entries_response", "label": "Giveaway Concluded (No Entries) Body", "category": "Giveaways", "vars": ["{prize}", "{host}", "{server}", "{link}"]}
];















function initCustomResponsesControls() {







    const container = document.getElementById('customResponsesContainer');







    if (!container) return;







    







    container.innerHTML = '';







    







    // Group by category







    const categories = {};







    CUSTOM_RESPONSES_SCHEMA.forEach(cr => {







        if (!categories[cr.category]) categories[cr.category] = [];







        categories[cr.category].push(cr);







    });







    







    // Build the UI







    for (const cat in categories) {







        const catCard = document.createElement('div');







        catCard.className = 'bg-slate-800 rounded-lg p-5 border border-slate-700 h-fit';







        catCard.innerHTML = `<h3 class="text-lg font-bold text-slate-100 mb-4">${cat}</h3>`;







        







        categories[cat].forEach(cr => {







            const wrap = document.createElement('div');







            wrap.className = 'mb-4';







            







            let varsHtml = cr.vars.map(v => `<span class="bg-slate-700/50 text-slate-300 text-xs px-2 py-0.5 rounded cursor-pointer hover:bg-slate-700 transition-colors" onclick="insertCrVar('${cr.id}', '${v}')">${v}</span>`).join(' ');







            







            wrap.innerHTML = `







                <div class="flex items-center justify-between mb-1">







                    <label class="text-sm font-medium text-slate-300">${cr.label}</label>







                    <div class="flex gap-1">${varsHtml}</div>







                </div>







                <div class="relative">







                    <textarea id="cr_${cr.id}" class="w-full bg-slate-900 border border-slate-700 rounded-lg p-3 text-slate-200 focus:outline-none focus:border-blurple focus:ring-1 focus:ring-blurple transition-all text-sm resize-y min-h-[60px]" placeholder="Leave blank for default"></textarea>







                    <button type="button" class="absolute bottom-2 right-2 p-1.5 bg-slate-800 hover:bg-slate-700 rounded-md text-slate-400 hover:text-slate-200 transition-colors" onclick="openCrEmojiPicker('${cr.id}')">







                        <i data-lucide="smile" class="w-4 h-4"></i>







                    </button>







                </div>







            `;







            catCard.appendChild(wrap);







        });







        







        container.appendChild(catCard);







    }







    







    if (window.lucide) {







        lucide.createIcons();







    }







}















function insertCrVar(id, variable) {







    const input = document.getElementById(`cr_${id}`);







    if (input) {







        const start = input.selectionStart || input.value.length;







        const end = input.selectionEnd || input.value.length;







        input.value = input.value.substring(0, start) + variable + input.value.substring(end);







        input.focus();







        input.selectionStart = input.selectionEnd = start + variable.length;







    }







}















function openCrEmojiPicker(id) {







    const btn = document.querySelector(`#cr_${id}`).nextElementSibling;







    openEmojiPicker(btn, (val) => {







        const input = document.getElementById(`cr_${id}`);







        if (input) {







            const start = input.selectionStart || input.value.length;







            const end = input.selectionEnd || input.value.length;







            input.value = input.value.substring(0, start) + val + ' ' + input.value.substring(end);







            input.focus();







            input.selectionStart = input.selectionEnd = start + val.length + 1;







        }







    });







}















async function loadCustomResponsesSettings() {







    if (!currentGuildId) return;







    try {







        const resp = await fetch(`/api/guild/${currentGuildId}/custom_responses`);







        const data = await resp.json();







        const conf = data.config || data || {};







        CUSTOM_RESPONSES_SCHEMA.forEach(cr => {







            const input = document.getElementById(`resp_${cr.id}`) || document.getElementById(`cr_${cr.id}`);







            if (input) {







                input.value = conf[cr.id] !== undefined ? conf[cr.id] : (conf[`resp_${cr.id}`] || '');







            }







        });







    } catch (e) {







        console.error("Failed to load custom responses", e);







    }







}















async function saveResponsesSettings() {







    if (!currentGuildId) return showToast('⚠️ Select a server first!');







    const saveBtn = document.getElementById('saveResponsesBtn') || document.getElementById('saveCustomResponsesBtn');







    const origHtml = saveBtn ? saveBtn.innerHTML : '';







    if (saveBtn) {







        saveBtn.disabled = true;







        saveBtn.innerHTML = `<span>⏳</span> Saving...`;







    }







    







    const payload = {};







    CUSTOM_RESPONSES_SCHEMA.forEach(cr => {







        const input = document.getElementById(`resp_${cr.id}`) || document.getElementById(`cr_${cr.id}`) || document.getElementById(cr.id);







        if (input) {







            payload[cr.id] = input.value.trim();







        }







    });















    ALL_RESPONSE_FIELDS.forEach(fieldId => {







        const key = fieldId.replace('resp_', '');







        const input = document.getElementById(fieldId);







        if (input) {







            payload[key] = input.value.trim();







        }







    });















    document.querySelectorAll('input[id^="resp_"]').forEach(input => {







        const key = input.id.replace('resp_', '');







        payload[key] = input.value.trim();







    });















    if (document.getElementById('autoAiThinkingInput')) {







        const autoVal = document.getElementById('autoAiThinkingInput').value.trim();







        if (autoVal) payload['ai_thinking'] = autoVal;







    }







    







    try {







        const res = await fetch(`/api/guild/${currentGuildId}/custom_responses/update`, {







            method: 'POST',







            headers: { 'Content-Type': 'application/json' },







            body: JSON.stringify(payload)







        });







        const resData = await res.json();







        if (resData.success) {







            showToast('✅ Custom responses saved successfully!');







        } else {







            showToast('❌ Failed to save custom responses');







        }







    } catch (e) {







        showToast('❌ Failed to save custom responses');







    } finally {







        if (saveBtn) {







            saveBtn.disabled = false;







            saveBtn.innerHTML = origHtml;







        }







    }







}























async function saveLimits() {







    if (!currentGuildId) return showToast('⚠️ Select a server first!');







    const saveBtn = document.getElementById('saveLimitsBtn');







    const topSaveBtn = document.getElementById('topSaveSecurityBtn');







    const origHtml = topSaveBtn ? topSaveBtn.innerHTML : (saveBtn ? saveBtn.innerHTML : '');







    







    if (saveBtn) {







        saveBtn.disabled = true;







        saveBtn.innerHTML = `<span>⏳</span> Saving...`;







    }







    if (topSaveBtn) {







        topSaveBtn.disabled = true;







        topSaveBtn.innerHTML = `<span>⏳</span> Saving...`;







    }















    try {







        const limitsData = {};







        const limitKeys = ['ban', 'kick', 'role_create', 'role_delete', 'channel_create', 'channel_delete', 'mention'];







        limitKeys.forEach(k => {







            const limVal = (document.getElementById(`sec_lim_${k}_val`) || document.getElementById(`sec_lim_${k}`))?.value;







            const punVal = document.getElementById(`sec_lim_${k}_pun`)?.value;







            const tmVal = document.getElementById(`sec_lim_${k}_tm`)?.value;







            const toggleVal = (document.getElementById(`sec_lim_${k}_en`) || document.getElementById(`sec_lim_${k}_tgl`))?.checked;







            limitsData[k] = {







                limit: parseInt(limVal || 3),







                punishment: punVal || 'ban',







                timeout_mins: parseInt(tmVal || 10),







                enabled: toggleVal !== false







            };







        });















        const instantData = {};







        const instantKeys = [







            'bot_add', 'prune', 'dangerous_perms', 'dangerous_role_add',







            'vanity_change', 'server_rename', 'server_icon', 'role_rename',







            'channel_rename', 'emoji_delete', 'emoji_rename', 'invite_delete'







        ];







        instantKeys.forEach(k => {







            const punVal = document.getElementById(`sec_inst_${k}_pun`)?.value;







            const tmVal = document.getElementById(`sec_inst_${k}_tm`)?.value;







            const toggleVal = (document.getElementById(`sec_inst_${k}_en`) || document.getElementById(`sec_inst_${k}_tgl`))?.checked;







            instantData[k] = {







                punishment: punVal || 'kick',







                timeout_mins: parseInt(tmVal || 10),







                enabled: toggleVal !== false







            };







        });















        const detectData = {







            invite_link: {







                enabled: (document.getElementById('sec_det_invite_link_en') || document.getElementById('sec_det_invite_tgl'))?.checked ?? true







            },







            anti_link: {







                enabled: (document.getElementById('sec_det_link_en') || document.getElementById('sec_det_link_tgl'))?.checked ?? true,







                allow_gifs: document.getElementById('sec_det_link_allow_gifs')?.checked ?? true







            },







            anti_gif: {







                enabled: (document.getElementById('sec_det_gif_en') || document.getElementById('sec_det_gif_tgl'))?.checked ?? false







            },







            ghost_ping: {







                enabled: (document.getElementById('sec_det_ghost_ping_en') || document.getElementById('sec_det_ghost_tgl'))?.checked ?? true







            }







        };















        const antiraidData = {







            enabled: document.getElementById('antiRaidToggle')?.checked ?? true,







            join_threshold: parseInt((document.getElementById('secRaidThreshold') || document.getElementById('secRaidLimit'))?.value || 5),







            time_window: 10,







            action: document.getElementById('secRaidAction')?.value || 'kick',







            timeout_mins: parseInt(document.getElementById('sec_raid_tm')?.value || 10)







        };















        const antispamData = {







            enabled: document.getElementById('antiSpamToggle')?.checked ?? true,







            rate_limit: parseInt((document.getElementById('secSpamRate') || document.getElementById('secSpamLimit'))?.value || 5),







            time_window: 4,







            duplicate_limit: 3,







            newline_limit: parseInt(document.getElementById('secSpamNewlineLimit')?.value || 4),







            action: document.getElementById('secSpamAction')?.value || 'timeout',







            timeout_mins: parseInt(document.getElementById('sec_spam_tm')?.value || 2)







        };















        const payload = {







            antinuke_active: document.getElementById('antinukeToggle')?.checked ?? true,







            security_settings: {







                limits: limitsData,







                instant: instantData,







                detect: detectData,







                antiraid: antiraidData,







                antispam: antispamData







            },







            feature_whitelists: currentFeatureWhitelists







        };















        fetch(`/api/guild/${currentGuildId}/security/update`, {







            method: 'POST',







            headers: { 'Content-Type': 'application/json' },







            body: JSON.stringify(payload)







        }).then(r => r.json()).then(res => {







            showToast("✅ Security Matrix Saved Successfully!");







            loadAntinukeSettings();







        }).catch(err => {







            showToast("❌ Error saving security matrix");







        }).finally(() => {







            if (saveBtn) {







                saveBtn.disabled = false;







                saveBtn.innerHTML = origHtml;







            }







            if (topSaveBtn) {







                topSaveBtn.disabled = false;







                topSaveBtn.innerHTML = origHtml;







            }







        });















    } catch (e) {







        showToast("❌ Error saving security matrix");







        console.error(e);







        if (saveBtn) {







            saveBtn.disabled = false;







            saveBtn.innerHTML = origHtml;







        }







        if (topSaveBtn) {







            topSaveBtn.disabled = false;







            topSaveBtn.innerHTML = origHtml;







        }







    }







}















async function loadAntinukeSettings() {







    try {







        const resp = await fetch(`/api/guild/${currentGuildId}/security?t=${Date.now()}`);







        const data = await resp.json();







        if (data.success) {







            const tgl = document.getElementById('antinukeToggle');







            if (tgl) {







                tgl.checked = Boolean(data.antinuke_active);







                updateAntinukeBadge(Boolean(data.antinuke_active));







            }







            







            const cfg = data.security_settings || {};







            const limits = cfg.limits || {};







            Object.keys(limits).forEach(k => {







                const limitInput = document.getElementById(`sec_lim_${k}_val`) || document.getElementById(`sec_lim_${k}`);







                const punSelect = document.getElementById(`sec_lim_${k}_pun`);







                const tmInput = document.getElementById(`sec_lim_${k}_tm`);







                const tmWrap = document.getElementById(`sec_lim_${k}_tm_wrap`);







                const tgl = document.getElementById(`sec_lim_${k}_en`) || document.getElementById(`sec_lim_${k}_tgl`);







                







                if (limitInput) limitInput.value = limits[k].limit || 3;







                if (punSelect) {







                    punSelect.value = limits[k].punishment || 'ban';







                    if (tmWrap) {







                        tmWrap.style.display = punSelect.value === 'timeout' ? 'inline-flex' : 'none';







                    }







                }







                if (tmInput) tmInput.value = limits[k].timeout_mins || 10;







                if (tgl) tgl.checked = limits[k].enabled !== false;







            });







            







            const instant = cfg.instant || {};







            Object.keys(instant).forEach(k => {







                const punSelect = document.getElementById(`sec_inst_${k}_pun`);







                const tmInput = document.getElementById(`sec_inst_${k}_tm`);







                const tmWrap = document.getElementById(`sec_inst_${k}_tm_wrap`);







                const tgl = document.getElementById(`sec_inst_${k}_en`) || document.getElementById(`sec_inst_${k}_tgl`);







                







                if (punSelect) {







                    punSelect.value = instant[k].punishment || 'kick';







                    if (tmWrap) {







                        tmWrap.style.display = punSelect.value === 'timeout' ? 'inline-flex' : 'none';







                    }







                }







                if (tmInput) tmInput.value = instant[k].timeout_mins || 10;







                if (tgl) tgl.checked = instant[k].enabled !== false;







            });







            







            const detect = cfg.detect || {};







            const invTgl = document.getElementById('sec_det_invite_link_en') || document.getElementById('sec_det_invite_tgl');







            if (invTgl) invTgl.checked = detect.invite_link?.enabled !== false;







            const linkTgl = document.getElementById('sec_det_link_en') || document.getElementById('sec_det_link_tgl');







            if (linkTgl) linkTgl.checked = detect.anti_link?.enabled !== false;







            const linkAllowGifs = document.getElementById('sec_det_link_allow_gifs');







            if (linkAllowGifs) linkAllowGifs.checked = detect.anti_link?.allow_gifs !== false;







            const gifTgl = document.getElementById('sec_det_gif_en') || document.getElementById('sec_det_gif_tgl');







            if (gifTgl) gifTgl.checked = detect.anti_gif?.enabled === true;







            const ghostTgl = document.getElementById('sec_det_ghost_ping_en') || document.getElementById('sec_det_ghost_tgl');







            if (ghostTgl) ghostTgl.checked = detect.ghost_ping?.enabled !== false;







            







            const raid = cfg.antiraid || {};







            if (document.getElementById('antiRaidToggle')) document.getElementById('antiRaidToggle').checked = raid.enabled !== false;







            const raidThresh = document.getElementById('secRaidThreshold') || document.getElementById('secRaidLimit');







            if (raidThresh) raidThresh.value = raid.join_threshold || 5;







            if (document.getElementById('secRaidAction')) {







                document.getElementById('secRaidAction').value = raid.action || 'kick';







                const raidWrap = document.getElementById('sec_raid_tm_wrap');







                if (raidWrap) raidWrap.style.display = raid.action === 'timeout' ? 'inline-flex' : 'none';







            }







            if (document.getElementById('sec_raid_tm')) document.getElementById('sec_raid_tm').value = raid.timeout_mins || 10;







            







            const spam = cfg.antispam || {};







            if (document.getElementById('antiSpamToggle')) document.getElementById('antiSpamToggle').checked = spam.enabled !== false;







            const spamRate = document.getElementById('secSpamRate') || document.getElementById('secSpamLimit');







            if (spamRate) spamRate.value = spam.rate_limit || 5;







            const spamNewline = document.getElementById('secSpamNewlineLimit');
            if (spamNewline) spamNewline.value = spam.newline_limit || 4;







            if (document.getElementById('secSpamAction')) {







                document.getElementById('secSpamAction').value = spam.action || 'timeout';







                const spamWrap = document.getElementById('sec_spam_tm_wrap');







                if (spamWrap) spamWrap.style.display = spam.action === 'timeout' ? 'inline-flex' : 'none';







            }







            if (document.getElementById('sec_spam_tm')) document.getElementById('sec_spam_tm').value = spam.timeout_mins || 2;















            // Global Whitelist







            renderWhitelist('whitelistList', data.whitelist || [], 'antinuke');







            







            // Feature Whitelists (Per-feature anti-x)







            currentFeatureWhitelists = data.feature_whitelists || {};







            renderFeatureWhitelists(currentFeatureWhitelists);















            // Channels - Render Horizontally in Row







            const serverLogs = data.server_logs || {};







            const CHANNEL_SPECS = [







                { key: 'audit-antinuke', label: 'Anti-Nuke', icon: '🛡️' },







                { key: 'audit-banned', label: 'Bans', icon: '🔨' },







                { key: 'audit-timeouts', label: 'Timeouts', icon: '⏱️' },







                { key: 'audit-deleted', label: 'Deletions', icon: '🗑️' },







                { key: 'audit-roles', label: 'Roles', icon: '👑' },







                { key: 'audit-channels', label: 'Channels', icon: '📁' },







                { key: 'audit-whitelisted', label: 'Whitelist', icon: '👥' },







                { key: 'audit-abuse', label: 'Abuse', icon: '🤬' },







                { key: 'audit-antiraid', label: 'Anti-Raid', icon: '🚨' },







                { key: 'audit-antispam', label: 'Anti-Spam', icon: '💬' }







            ];















            const pillGrid = document.getElementById('secPillGrid');







            if (pillGrid) {







                pillGrid.innerHTML = '';







                let linkedCount = 0;







                CHANNEL_SPECS.forEach(spec => {







                    const isLinked = Boolean(serverLogs[spec.key]);







                    if (isLinked) linkedCount++;







                    const badge = document.createElement('div');







                    badge.className = `sec-pill-badge ${isLinked ? 'linked' : 'missing'}`;







                    badge.title = isLinked ? `Channel linked: #${serverLogs[spec.key]}` : `Channel #${spec.key} missing - click Auto-Create to link`;







                    badge.innerHTML = `







                        <span class="sec-pill-icon">${spec.icon}</span>







                        <span class="sec-pill-name">${spec.label}</span>







                        <span class="sec-pill-status">







                            <span class="sec-pill-status-dot"></span>







                            ${isLinked ? 'Linked' : 'Missing'}







                        </span>







                    `;







                    pillGrid.appendChild(badge);







                });















                const badgeEl = document.getElementById('secChannelsBadge');







                const badgeText = document.getElementById('secChannelsCountText');







                if (badgeText) {







                    badgeText.textContent = `${linkedCount}/10 Channels Active`;







                }







                if (badgeEl) {







                    if (linkedCount === 10) {







                        badgeEl.className = 'sec-channels-badge all-active';







                    } else {







                        badgeEl.className = 'sec-channels-badge';







                    }







                }







            }







        }







    } catch (e) {







        console.error("loadAntinukeSettings error:", e);







    }







}















// ───────────────────── Per-Feature Whitelist Logic (Anti-X) ─────────────────────







const ALL_SECURITY_FEATURES = [







    // Limit & Punish







    { key: 'ban', name: 'Anti Ban', icon: '🔨' },







    { key: 'kick', name: 'Anti Kick', icon: '👢' },







    { key: 'role_create', name: 'Anti Role Create', icon: '➕' },







    { key: 'role_delete', name: 'Anti Role Delete', icon: '➖' },







    { key: 'channel_create', name: 'Anti Channel Create', icon: '📁' },







    { key: 'channel_delete', name: 'Anti Channel Delete', icon: '🗑️' },







    { key: 'mention', name: 'Anti Mention Spam', icon: '📢' },







    // Instant







    { key: 'bot_add', name: 'Anti Bot Add', icon: '🤖' },







    { key: 'prune', name: 'Anti Prune', icon: '✂️' },







    { key: 'dangerous_perms', name: 'Anti Dangerous Role Permission Update', icon: '⚠️' },







    { key: 'dangerous_role_add', name: 'Anti Dangerous Role Add', icon: '👑' },







    { key: 'vanity_change', name: 'Anti Vanity Change', icon: '🔗' },







    { key: 'server_rename', name: 'Anti Server Rename', icon: '🏰' },







    { key: 'server_icon', name: 'Anti Server Icon Change', icon: '🖼️' },







    { key: 'role_rename', name: 'Anti Role Rename', icon: '🏷️' },







    { key: 'channel_rename', name: 'Anti Channel Rename', icon: '📝' },







    { key: 'emoji_delete', name: 'Anti Emoji Delete', icon: '💔' },







    { key: 'emoji_rename', name: 'Anti Emoji Rename', icon: '✏️' },







    { key: 'invite_delete', name: 'Anti Invite Delete', icon: '🗑️' },







    // Detect Only Whitelists







    { key: 'anti_link', name: 'Anti Link', icon: '🔗' },







    { key: 'anti_gif', name: 'Anti GIF', icon: '🎞️' },







    { key: 'invite_link', name: 'Anti Invite Link', icon: '✉️' }







];















let currentFeatureWhitelists = {};







let activeFeatureForPopover = null;















function renderFeatureWhitelists(fwData) {







    if (!fwData) fwData = {};







    ALL_SECURITY_FEATURES.forEach(feat => {







        const k = feat.key;







        const userIds = fwData[k] || [];















        // Count element







        const countEl = document.getElementById(`fw_count_${k}`);







        if (countEl) countEl.textContent = userIds.length;















        // Toggle button







        const btnToggle = document.getElementById(`fw_btn_${k}`);







        if (btnToggle) {







            btnToggle.style.display = userIds.length > 0 ? 'inline-flex' : 'none';







        }















        // List in drawer







        const listEl = document.getElementById(`fw_list_${k}`);







        const drawerEl = document.getElementById(`fw_drawer_${k}`);







        if (listEl) {







            listEl.innerHTML = '';







            if (userIds.length === 0) {







                listEl.innerHTML = `<span style="font-size: 11px; color: var(--text-muted); font-style: italic;">No members whitelisted specifically for this feature. Click <b>+</b> to exempt a member.</span>`;







                if (drawerEl) drawerEl.style.display = 'none';







                if (btnToggle) btnToggle.classList.remove('open');







            } else {







                if (drawerEl) drawerEl.style.display = 'block';







                if (btnToggle) {







                    btnToggle.style.display = 'inline-flex';







                    btnToggle.classList.add('open');







                }







                userIds.forEach(item => {







                    const uid = typeof item === 'object' && item !== null ? String(item.id || '') : String(item);







                    const itemUsername = typeof item === 'object' && item !== null ? item.username : null;







                    const itemAvatar = typeof item === 'object' && item !== null ? item.avatar : null;







                    const member = (typeof currentGuildMembers !== 'undefined' && Array.isArray(currentGuildMembers))







                        ? currentGuildMembers.find(m => String(m.id) === String(uid))







                        : null;







                    const rawUsername = member ? member.username : (itemUsername || `User ${uid}`);







                    const username = String(rawUsername || `User ${uid}`);







                    const avatar = member && member.avatar ? member.avatar : itemAvatar;







                    const initial = username.length > 0 ? username.charAt(0).toUpperCase() : '?';







                    const avatarHtml = avatar ? `<img src="${avatar}" alt="" class="fw-chip-avatar" width="22" height="22" style="width: 22px; height: 22px; max-width: 22px; max-height: 22px; border-radius: 50%; object-fit: cover; display: inline-block;">` : `<div class="fw-chip-avatar-fallback">${initial}</div>`;















                    const chip = document.createElement('div');







                    chip.className = 'fw-member-chip';







                    chip.innerHTML = `







                        ${avatarHtml}







                        <span class="fw-chip-name">${escapeHtml(username)}</span>







                        <span class="fw-chip-id">${escapeHtml(uid)}</span>







                        <button class="fw-chip-remove" type="button" title="Remove whitelist for ${escapeHtml(username)}">&times;</button>







                    `;







                    chip.querySelector('.fw-chip-remove').addEventListener('click', (e) => {







                        e.stopPropagation();







                        removeFeatureWhitelistUser(k, uid, username);







                    });







                    listEl.appendChild(chip);







                });







            }







        }







    });







}















function toggleFeatureDrawer(featureKey) {







    const drawer = document.getElementById(`fw_drawer_${featureKey}`);







    const btn = document.getElementById(`fw_btn_${featureKey}`);







    if (!drawer) return;







    const isClosed = drawer.style.display === 'none' || !drawer.style.display;







    drawer.style.display = isClosed ? 'block' : 'none';







    if (btn) btn.classList.toggle('open', isClosed);







}















function openFeatureWhitelistPopover(featureKey, buttonEl) {







    if (!currentGuildId) return showToast("⚠️ Select a server first!");







    activeFeatureForPopover = featureKey;







    const featObj = ALL_SECURITY_FEATURES.find(f => f.key === featureKey);







    const titleEl = document.getElementById('featWlPopoverTitle');







    if (titleEl) {







        titleEl.textContent = `Whitelist: ${featObj ? featObj.name : featureKey}`;







    }















    const popover = document.getElementById('featWlPopover');







    const searchInput = document.getElementById('featWlSearchInput');







    if (!popover) return;















    // Position popover relative to button







    const rect = buttonEl.getBoundingClientRect();







    popover.style.display = 'block';















    const popWidth = 320;







    let left = rect.left;







    if (left + popWidth > window.innerWidth - 16) {







        left = window.innerWidth - popWidth - 16;







    }







    if (left < 16) left = 16;















    let top = rect.bottom + 8;







    if (top + 340 > window.innerHeight) {







        top = Math.max(16, rect.top - 340);







    }















    popover.style.left = `${left}px`;







    popover.style.top = `${top}px`;















    if (searchInput) {







        searchInput.value = '';







        setTimeout(() => searchInput.focus(), 60);







    }















    renderFeaturePopoverMembers('');







}















function closeFeatureWhitelistPopover() {







    const popover = document.getElementById('featWlPopover');







    if (popover) popover.style.display = 'none';







    activeFeatureForPopover = null;







}















function renderFeaturePopoverMembers(query) {







    const listEl = document.getElementById('featWlMemberList');







    if (!listEl) return;







    listEl.innerHTML = '';















    const q = (query || '').toLowerCase().trim();







    const currentList = (currentFeatureWhitelists[activeFeatureForPopover] || []).map(x => typeof x === 'object' && x !== null ? String(x.id) : String(x));















    const filtered = currentGuildMembers.filter(m => {







        const matchesQuery = !q || m.username.toLowerCase().includes(q) || String(m.id).includes(q);







        const notAlreadyAdded = !currentList.includes(String(m.id));







        return matchesQuery && notAlreadyAdded;







    });















    if (filtered.length === 0) {







        listEl.innerHTML = `<div style="padding: 16px; text-align: center; color: var(--text-muted); font-size: 12px;">No eligible members found</div>`;







        return;







    }















    filtered.slice(0, 30).forEach(m => {







        const item = document.createElement('div');







        item.className = 'fw-popover-item';







        const avatarHtml = m.avatar ? `<img src="${m.avatar}" alt="" class="fw-popover-avatar" width="28" height="28" style="width: 28px; height: 28px; max-width: 28px; max-height: 28px; border-radius: 50%; object-fit: cover; flex-shrink: 0;">` : `<div class="fw-popover-avatar-fallback">${m.username.charAt(0).toUpperCase()}</div>`;







        item.innerHTML = `







            ${avatarHtml}







            <div class="fw-popover-user-info">







                <span class="fw-popover-username">${escapeHtml(m.username)}</span>







                <span class="fw-popover-userid">${m.id}</span>







            </div>







            <button class="fw-popover-add-btn" type="button">Select</button>







        `;







        item.addEventListener('click', () => {







            addFeatureWhitelistUser(activeFeatureForPopover, m.id, m.username);







        });







        listEl.appendChild(item);







    });







}















async function addFeatureWhitelistUser(featureKey, userId, username) {







    try {







        const resp = await fetch(`/api/guild/${currentGuildId}/security/feature_whitelist/add`, {







            method: 'POST',







            headers: { 'Content-Type': 'application/json' },







            body: JSON.stringify({ feature: featureKey, user_id: userId })







        });







        const data = await resp.json();







        if (data.success) {







            if (!currentFeatureWhitelists[featureKey]) currentFeatureWhitelists[featureKey] = [];







            const alreadyPresent = currentFeatureWhitelists[featureKey].some(x => {







                const id = typeof x === 'object' && x !== null ? x.id : x;







                return String(id) === String(userId);







            });







            if (!alreadyPresent) {







                currentFeatureWhitelists[featureKey].push(data.user || { id: String(userId), username: username });







            }







            renderFeatureWhitelists(currentFeatureWhitelists);















            // Expand drawer so user sees newly whitelisted member







            const drawer = document.getElementById(`fw_drawer_${featureKey}`);







            const btn = document.getElementById(`fw_btn_${featureKey}`);







            if (drawer) drawer.style.display = 'block';







            if (btn) btn.classList.add('open');















            closeFeatureWhitelistPopover();







            const featObj = ALL_SECURITY_FEATURES.find(f => f.key === featureKey);







            showToast(`🛡️ Whitelisted @${username} for ${featObj ? featObj.name : featureKey}`);







        } else {







            showToast(`❌ Error: ${data.error || 'Failed to add'}`);







        }







    } catch (e) {







        showToast("❌ Network error adding whitelisted member");







    }







}















async function removeFeatureWhitelistUser(featureKey, userId, username) {







    try {







        const resp = await fetch(`/api/guild/${currentGuildId}/security/feature_whitelist/remove`, {







            method: 'POST',







            headers: { 'Content-Type': 'application/json' },







            body: JSON.stringify({ feature: featureKey, user_id: userId })







        });







        const data = await resp.json();







        if (data.success) {







            if (currentFeatureWhitelists[featureKey]) {







                currentFeatureWhitelists[featureKey] = currentFeatureWhitelists[featureKey].filter(x => {







                    const id = typeof x === 'object' && x !== null ? x.id : x;







                    return String(id) !== String(userId);







                });







            }







            renderFeatureWhitelists(currentFeatureWhitelists);







            const featObj = ALL_SECURITY_FEATURES.find(f => f.key === featureKey);







            showToast(`Removed @${username} from ${featObj ? featObj.name : featureKey}`);







        } else {







            showToast(`❌ Error: ${data.error || 'Failed to remove'}`);







        }







    } catch (e) {







        showToast("❌ Network error removing whitelisted member");







    }







}















function setupFeatureWhitelistEvents() {







    const section = document.getElementById('antinukeSection');







    if (!section) return;















    // Delegation for clicking "+" add button, toggle drawer button, or feature name







    section.addEventListener('click', (e) => {







        const addBtn = e.target.closest('.btn-fw-add');







        if (addBtn) {







            e.preventDefault();







            e.stopPropagation();







            const feat = addBtn.dataset.feature;







            if (feat) openFeatureWhitelistPopover(feat, addBtn);







            return;







        }















        const toggleBtn = e.target.closest('.btn-fw-toggle');







        if (toggleBtn) {







            e.preventDefault();







            e.stopPropagation();







            const feat = toggleBtn.dataset.feature;







            if (feat) toggleFeatureDrawer(feat);







            return;







        }















        const clickableName = e.target.closest('.sec-name.clickable-name');







        if (clickableName) {







            e.preventDefault();







            e.stopPropagation();







            const feat = clickableName.dataset.feature;







            if (feat) toggleFeatureDrawer(feat);







            return;







        }







    });















    // Popover close button







    const closeBtn = document.getElementById('featWlPopoverClose');







    if (closeBtn) {







        closeBtn.addEventListener('click', (e) => {







            e.stopPropagation();







            closeFeatureWhitelistPopover();







        });







    }















    // Search input typing







    const searchInput = document.getElementById('featWlSearchInput');







    if (searchInput) {







        searchInput.addEventListener('input', (e) => {







            renderFeaturePopoverMembers(e.target.value);







        });







        searchInput.addEventListener('keydown', (e) => {







            if (e.key === 'Escape') {







                closeFeatureWhitelistPopover();







            }







        });







    }















    // Clicking outside closes popover







    document.addEventListener('click', (e) => {







        const popover = document.getElementById('featWlPopover');







        if (popover && popover.style.display !== 'none') {







            if (!popover.contains(e.target) && !e.target.closest('.btn-fw-add')) {







                closeFeatureWhitelistPopover();







            }







        }







    });















    // Escape closes popover







    document.addEventListener('keydown', (e) => {







        if (e.key === 'Escape') {







            closeFeatureWhitelistPopover();







        }







    });







}























// ───────────────────── Module 8: Automations (Auto Mentions) Logic ─────────────────────







let currentAutoreactRules = [];







let currentAutoresponderRules = [];







let currentAutoresponderIgnoredChannels = [];















async function loadAutomationsSettings() {







    if (!currentGuildId) return;







    try {







        const resp = await fetch(`/api/guild/${currentGuildId}/automations`);







        const data = await resp.json();







        if (data.success) {







            currentAutoreactRules = data.autoreact || [];







            const arData = data.autoresponder || {};







            currentAutoresponderRules = arData.rules || [];







            currentAutoresponderIgnoredChannels = (arData.ignored_channels || []).map(String);















            renderAutoReactRules();







            renderAutoResponderRules();







            renderIgnoredChannels();















            syncAllRichEmojiEditors();







        }







    } catch (e) {







        console.error("Failed to load automations", e);







    }







}















function renderAutoReactRules() {







    const listEl = document.getElementById('autoReactRulesList');







    const countEl = document.getElementById('autoReactCount');







    if (!listEl) return;







    if (countEl) countEl.textContent = currentAutoreactRules.length;















    if (currentAutoreactRules.length === 0) {







        listEl.innerHTML = '<div class="empty-rules-placeholder">No auto-react rules configured yet.</div>';







        return;







    }















    listEl.innerHTML = '';







    currentAutoreactRules.forEach(rule => {







        const member = currentGuildMembers.find(m => String(m.id) === String(rule.user_id));







        const username = member ? (member.name || member.username) : (rule.user_name || `Member`);







        const handle = member && member.username && member.name && member.name !== member.username ? `@${member.username}` : (rule.user_name && rule.user_name !== username ? `@${rule.user_name}` : '');







        const avatar = member ? member.avatar : null;







        const avatarHtml = avatar ? `<img src="${avatar}" alt="" class="auto-rule-avatar">` : `<div class="auto-rule-avatar-fallback">${username.charAt(0).toUpperCase()}</div>`;















        const item = document.createElement('div');







        item.className = 'auto-react-rule-card';







        item.innerHTML = `







            <div class="auto-rule-target">







                ${avatarHtml}







                <div class="auto-rule-meta">







                    <div class="auto-rule-title-row">







                        <span class="auto-rule-name">${escapeHtml(username)}</span>







                        ${handle ? `<span class="auto-rule-handle">${escapeHtml(handle)}</span>` : ''}







                    </div>







                    <span class="auto-rule-subtext">Reacts with emoji when tagged in chat</span>







                </div>







            </div>







            <div class="auto-react-emoji-box" title="Reaction emoji">







                ${renderEmojiHtmlOrChar(rule.emoji, 24)}







            </div>







            <button class="btn-delete-rule" title="Remove rule" type="button" data-user="${rule.user_id}">







                <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="3 6 5 6 21 6"></polyline><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path></svg>







            </button>







        `;















        item.querySelector('.btn-delete-rule').addEventListener('click', () => {







            removeAutoReactRule(rule.user_id);







        });















        listEl.appendChild(item);







    });







}















let autoRespCurrentType = 'mention';
let autoRespCurrentChannelMode = 'all';















function renderAutoResponderRules() {







    const listEl = document.getElementById('autoRespRulesList');







    const countEl = document.getElementById('autoRespCount');







    if (!listEl) return;







    if (countEl) countEl.textContent = currentAutoresponderRules.length;















    if (currentAutoresponderRules.length === 0) {







        listEl.innerHTML = `







            <div class="empty-rules-placeholder" style="padding: 36px 20px; text-align: center;">







                <svg width="34" height="34" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" style="color: #64748b; margin-bottom: 8px;">







                    <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"></path>







                </svg>







                <div style="font-weight: 600; color: #cbd5e1; font-size: 13.5px; margin-bottom: 4px;">No auto-responder rules configured</div>







                <div style="font-size: 11.5px; color: #94a3b8;">Create a member mention reply or a keyword trigger on the left to get started.</div>







            </div>







        `;







        return;







    }















    listEl.innerHTML = '';







    currentAutoresponderRules.forEach(rule => {







                const isWord = (rule.type === 'word' || (!rule.user_id && rule.trigger));

        const cMode = rule.channel_mode || 'all';
        const cList = Array.isArray(rule.channels) ? rule.channels : [];
        let channelScopeBadge = '';
        if (cMode === 'only' && cList.length > 0) {
            const names = cList.map(cid => {
                const ch = (currentGuildChannels || []).find(c => String(c.id) === String(cid));
                return ch ? `#${ch.name}` : `#${cid}`;
            }).join(', ');
            channelScopeBadge = `<span class="auto-rule-chan-badge only" title="Triggers ONLY in: ${escapeHtml(names)}">🎯 ${escapeHtml(names)}</span>`;
        } else if (cMode === 'ignore' && cList.length > 0) {
            const names = cList.map(cid => {
                const ch = (currentGuildChannels || []).find(c => String(c.id) === String(cid));
                return ch ? `#${ch.name}` : `#${cid}`;
            }).join(', ');
            channelScopeBadge = `<span class="auto-rule-chan-badge ignore" title="Excluded in: ${escapeHtml(names)}">🚫 Excluded: ${escapeHtml(names)}</span>`;
        } else {
            channelScopeBadge = `<span class="auto-rule-chan-badge all" title="Active in all server channels">🌐 All Channels</span>`;
        }







        let headerHtml = '';















        if (isWord) {







            const triggerText = rule.trigger || '';







            headerHtml = `







                <div class="auto-rule-target">







                    <div class="auto-rule-avatar-fallback word">#</div>







                    <div class="auto-rule-meta">







                        <div class="auto-rule-title-row">







                            <span class="auto-rule-type-pill word"># KEYWORD</span>







                            <span class="auto-rule-name word-name">"${escapeHtml(triggerText)}"</span>







                        
                            ${channelScopeBadge}
</div>







                        <span class="auto-rule-subtext">Matches standalone word or phrase</span>







                    </div>







                </div>







            `;







        } else {







            const member = currentGuildMembers.find(m => String(m.id) === String(rule.user_id));







            const username = member ? (member.name || member.username) : (rule.user_name || `Member`);







            const handle = member && member.username && member.name && member.name !== member.username ? `@${member.username}` : (rule.user_name && rule.user_name !== username ? `@${rule.user_name}` : '');







            const avatar = member ? member.avatar : null;







            const avatarHtml = avatar 







                ? `<img src="${avatar}" alt="" class="auto-rule-avatar">` 







                : `<div class="auto-rule-avatar-fallback">${username.charAt(0).toUpperCase()}</div>`;















            headerHtml = `







                <div class="auto-rule-target">







                    ${avatarHtml}







                    <div class="auto-rule-meta">







                        <div class="auto-rule-title-row">







                            <span class="auto-rule-type-pill mention">@ MENTION</span>







                            <span class="auto-rule-name">${escapeHtml(username)}</span>







                            ${handle ? `<span class="auto-rule-handle">${escapeHtml(handle)}</span>` : ''}







                        
                            ${channelScopeBadge}
</div>







                        <span class="auto-rule-subtext">Triggers when member is tagged in chat</span>







                    </div>







                </div>







            `;







        }















        const reactionBadge = rule.emoji ? `







            <div class="auto-rule-reaction-badge" title="Also reacts to the triggering message">







                <span style="font-size:10.5px;color:#94a3b8;font-weight:600;">Reacts:</span>







                ${renderEmojiHtmlOrChar(rule.emoji, 18)}







            </div>







        ` : '';















        const item = document.createElement('div');







        item.className = 'auto-rule-card';







        item.innerHTML = `







            <div class="auto-rule-header">







                ${headerHtml}







                <div class="auto-rule-actions">







                    ${reactionBadge}







                    <button class="btn-delete-rule" title="Remove rule" type="button">







                        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="3 6 5 6 21 6"></polyline><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path></svg>







                    </button>







                </div>







            </div>







            ${rule.response ? `
            <div class="auto-rule-bubble ${isWord ? 'word-bubble' : ''}">
                <div class="auto-rule-bubble-label">Automated Reply:</div>
                <div class="auto-rule-bubble-text">${renderDiscordMarkdown(rule.response || '')}</div>
            </div>
            ` : `
            <div class="auto-rule-bubble ${isWord ? 'word-bubble' : ''}" style="background: rgba(255,255,255,0.03); border: 1px dashed rgba(255,255,255,0.12); padding: 8px 12px; border-radius: 8px;">
                <div class="auto-rule-bubble-label" style="color: #94a3b8; font-size: 11px;">Reaction-Only Dispatch:</div>
                <div class="auto-rule-bubble-text" style="color: #cbd5e1; display: flex; align-items: center; gap: 8px; margin-top: 2px;">
                    <span>Reacts to message with</span> ${renderEmojiHtmlOrChar(rule.emoji, 20)} <span>(No chat reply message)</span>
                </div>
            </div>
            `}







        `;















        item.querySelector('.btn-delete-rule').addEventListener('click', () => {







            removeAutoResponderRule(rule.id, rule.user_id, rule.trigger);







        });















        listEl.appendChild(item);







    });







}















function renderIgnoredChannels() {







    const listEl = document.getElementById('autoRespIgnoredChipsList');







    const countEl = document.getElementById('autoRespIgnoredCount');







    if (!listEl) return;







    if (countEl) countEl.textContent = currentAutoresponderIgnoredChannels.length;















    if (currentAutoresponderIgnoredChannels.length === 0) {







        listEl.innerHTML = '<div class="empty-rules-placeholder">No channels ignored. Auto-responder operates server-wide.</div>';







        return;







    }















    listEl.innerHTML = '';







    currentAutoresponderIgnoredChannels.forEach(chanId => {







        const chan = currentGuildChannels.find(c => String(c.id) === String(chanId));







        const chanName = chan ? chan.name : `channel-${chanId}`;















        const chip = document.createElement('div');







        chip.className = 'channel-chip-tag';







        chip.innerHTML = `







            <span># ${escapeHtml(chanName)}</span>







            <button class="channel-chip-remove" title="Unignore channel" type="button" data-chan="${chanId}">&times;</button>







        `;















        chip.querySelector('.channel-chip-remove').addEventListener('click', () => {







            removeIgnoredChannel(chanId);







        });















        listEl.appendChild(chip);







    });







}















async function addAutoReactRule() {







    if (!currentGuildId) return showToast("⚠️ Select a server first!");







    const memberSelect = document.getElementById('autoReactMemberSelect');







    const emojiInput = document.getElementById('autoReactEmojiInput');







    const userId = memberSelect ? memberSelect.value : '';







    const emoji = emojiInput ? (emojiInput.dataset.rawEmoji || emojiInput.value).trim() : '';















    if (!userId) return showToast("⚠️ Please select a target member!");







    if (!emoji) return showToast("⚠️ Please choose a reaction emoji!");















    const member = currentGuildMembers.find(m => String(m.id) === String(userId));







    const userName = member ? member.username : `User ${userId}`;















    try {







        const resp = await fetch(`/api/guild/${currentGuildId}/autoreact/add`, {







            method: 'POST',







            headers: { 'Content-Type': 'application/json' },







            body: JSON.stringify({ user_id: userId, user_name: userName, emoji: emoji })







        });







        const data = await resp.json();







        if (data.success) {







            currentAutoreactRules = data.autoreact || [];







            renderAutoReactRules();







            showToast("✅ Auto-react rule saved!");







            if (emojiInput) {







                emojiInput.value = '';







                emojiInput.dataset.rawEmoji = '';







            }







            const arEmojiBtn = document.getElementById('autoReactEmojiBtn');







            if (arEmojiBtn) arEmojiBtn.textContent = '😊';







            if (memberSelect) memberSelect.value = '';







        } else {







            showToast(`❌ Error: ${data.error || 'Failed to add rule'}`);







        }







    } catch (e) {







        showToast("❌ Network error adding auto-react rule");







    }







}















async function removeAutoReactRule(userId) {







    if (!currentGuildId) return;







    try {







        const resp = await fetch(`/api/guild/${currentGuildId}/autoreact/remove`, {







            method: 'POST',







            headers: { 'Content-Type': 'application/json' },







            body: JSON.stringify({ user_id: userId })







        });







        const data = await resp.json();







        if (data.success) {







            currentAutoreactRules = data.autoreact || [];







            renderAutoReactRules();







            showToast("🗑️ Auto-react rule removed.");







        }







    } catch (e) {







        showToast("❌ Failed to remove rule");







    }







}















async function addAutoResponderRule() {







    if (!currentGuildId) return showToast("⚠️ Select a server first!");







    const textInput = document.getElementById('autoRespTextInput');







    const responseText = textInput ? textInput.value.trim() : '';







    const emojiInput = document.getElementById('autoRespEmojiInput');







    const rawEmoji = emojiInput ? (emojiInput.dataset.rawEmoji || emojiInput.value).trim() : '';
    if (!responseText && !rawEmoji) {
        return showToast("⚠️ Please enter a response message, choose an emoji reaction, or both!");
    }















        let selectedChannels = [];
    if (autoRespCurrentChannelMode === 'only' || autoRespCurrentChannelMode === 'ignore') {
        const chanSelect = document.getElementById('autoRespChannelSelect');
        if (chanSelect) {
            selectedChannels = Array.from(chanSelect.selectedOptions).map(o => o.value).filter(Boolean);
        }
        if (selectedChannels.length === 0) {
            return showToast("⚠️ Please select at least one channel from the list for the chosen channel filter!");
        }
    }

    const payload = {
        type: autoRespCurrentType,
        channel_mode: autoRespCurrentChannelMode,
        channels: selectedChannels,







        response: responseText,







        emoji: rawEmoji







    };















    if (autoRespCurrentType === 'word') {







        const wordInput = document.getElementById('autoRespWordInput');







        const trigger = wordInput ? wordInput.value.trim() : '';







        if (!trigger) return showToast("⚠️ Please enter a standalone trigger word (e.g. IP)!");







        payload.trigger = trigger;







    } else {







        const memberSelect = document.getElementById('autoRespMemberSelect');







        const userId = memberSelect ? memberSelect.value : '';







        if (!userId) return showToast("⚠️ Please select a target member!");







        const member = currentGuildMembers.find(m => String(m.id) === String(userId));







        payload.user_id = userId;







        payload.user_name = member ? member.username : `User ${userId}`;







    }















    try {







        const resp = await fetch(`/api/guild/${currentGuildId}/autoresponder/add`, {







            method: 'POST',







            headers: { 'Content-Type': 'application/json' },







            body: JSON.stringify(payload)







        });







        const data = await resp.json();







        if (data.success) {







            currentAutoresponderRules = (data.autoresponder && data.autoresponder.rules) || [];







            renderAutoResponderRules();







            showToast("✅ Auto-responder rule saved!");
            // Reset channel filter selection
            autoRespCurrentChannelMode = 'all';
            const allChanBtn = document.getElementById('autoRespChanAllBtn');
            const onlyChanBtn = document.getElementById('autoRespChanOnlyBtn');
            const ignChanBtn = document.getElementById('autoRespChanIgnoreBtn');
            if (allChanBtn) allChanBtn.classList.add('active');
            if (onlyChanBtn) onlyChanBtn.classList.remove('active');
            if (ignChanBtn) ignChanBtn.classList.remove('active');
            const chanPickerWrap = document.getElementById('autoRespChannelPickerWrap');
            if (chanPickerWrap) chanPickerWrap.style.display = 'none';
            const chanSelectEl = document.getElementById('autoRespChannelSelect');
            if (chanSelectEl) {
                Array.from(chanSelectEl.options).forEach(o => o.selected = false);
            }
















            // Reset inputs







            if (textInput) {







                textInput.value = '';







                if (typeof textInput._syncToRich === 'function') textInput._syncToRich();







            }







            const wordInput = document.getElementById('autoRespWordInput');







            if (wordInput) wordInput.value = '';







            if (emojiInput) {







                emojiInput.value = '';







                emojiInput.dataset.rawEmoji = '';







            }







            const autoRespEmojiBtn = document.getElementById('autoRespEmojiBtn');







            if (autoRespEmojiBtn) autoRespEmojiBtn.innerHTML = '😊';







            const autoRespEmojiClearBtn = document.getElementById('autoRespEmojiClearBtn');







            if (autoRespEmojiClearBtn) autoRespEmojiClearBtn.style.display = 'none';







            const memberSelect = document.getElementById('autoRespMemberSelect');







            if (memberSelect) memberSelect.value = '';







        } else {







            showToast(`❌ Error: ${data.error || 'Failed to add rule'}`);







        }







    } catch (e) {







        showToast("❌ Network error adding auto-responder rule");







    }







}















async function removeAutoResponderRule(ruleId, userId, trigger) {







    if (!currentGuildId) return;







    try {







        const payload = {};







        if (ruleId) payload.id = ruleId;







        if (userId) payload.user_id = userId;







        if (trigger) payload.trigger = trigger;















        const resp = await fetch(`/api/guild/${currentGuildId}/autoresponder/remove`, {







            method: 'POST',







            headers: { 'Content-Type': 'application/json' },







            body: JSON.stringify(payload)







        });







        const data = await resp.json();







        if (data.success) {







            currentAutoresponderRules = (data.autoresponder && data.autoresponder.rules) || [];







            renderAutoResponderRules();







            showToast("🗑️ Auto-responder rule removed.");







        }







    } catch (e) {







        showToast("❌ Failed to remove rule");







    }







}















async function addAutoRespIgnoredChannel() {







    if (!currentGuildId) return showToast("⚠️ Select a server first!");







    const chanSelect = document.getElementById('autoRespIgnoreChannelSelect');







    const channelId = chanSelect ? chanSelect.value : '';







    if (!channelId) return showToast("⚠️ Please select a channel to ignore!");















    try {







        const resp = await fetch(`/api/guild/${currentGuildId}/autoresponder/ignore_channel`, {







            method: 'POST',







            headers: { 'Content-Type': 'application/json' },







            body: JSON.stringify({ channel_id: channelId })







        });







        const data = await resp.json();







        if (data.success) {







            currentAutoresponderIgnoredChannels = (data.autoresponder && data.autoresponder.ignored_channels) || [];







            renderIgnoredChannels();







            showToast("✅ Channel added to ignore list!");







            if (chanSelect) chanSelect.value = '';







        } else {







            showToast(`❌ Error: ${data.error || 'Failed to ignore channel'}`);







        }







    } catch (e) {







        showToast("❌ Network error adding ignored channel");







    }







}















async function removeIgnoredChannel(channelId) {







    if (!currentGuildId) return;







    try {







        const resp = await fetch(`/api/guild/${currentGuildId}/autoresponder/unignore_channel`, {







            method: 'POST',







            headers: { 'Content-Type': 'application/json' },







            body: JSON.stringify({ channel_id: channelId })







        });







        const data = await resp.json();







        if (data.success) {







            currentAutoresponderIgnoredChannels = (data.autoresponder && data.autoresponder.ignored_channels) || [];







            renderIgnoredChannels();







            showToast("🗑️ Channel removed from ignore list.");







        }







    } catch (e) {







        showToast("❌ Failed to remove channel");







    }







}















function setupAutomationEvents() {







    // 1. Autoreact Emoji Picker







    const arEmojiBtn = document.getElementById('autoReactEmojiBtn');







    const arEmojiInput = document.getElementById('autoReactEmojiInput');















    const triggerArPicker = (e) => {







        if (e) {







            e.preventDefault();







            e.stopPropagation();







        }







        openEmojiPicker(arEmojiBtn || arEmojiInput, (emojiVal) => {







            if (!emojiVal) return;







            if (arEmojiInput) {







                arEmojiInput.dataset.rawEmoji = emojiVal;







                arEmojiInput.value = emojiVal;







                if (typeof arEmojiInput._syncToRich === 'function') {







                    arEmojiInput._syncToRich();







                }







            }







            if (arEmojiBtn) {







                arEmojiBtn.innerHTML = renderEmojiHtmlOrChar(emojiVal, 22);







            }







        });







    };















    if (arEmojiBtn) arEmojiBtn.addEventListener('click', triggerArPicker);







    if (arEmojiInput) {







        arEmojiInput.style.cursor = 'pointer';







        arEmojiInput.addEventListener('click', triggerArPicker);







        arEmojiInput.addEventListener('input', (e) => {







            const val = e.target.value.trim();







            if (arEmojiBtn) arEmojiBtn.innerHTML = renderEmojiHtmlOrChar(val, 22);







        });







    }















    // 2. Autoresponder Trigger Type Mode Switcher







        const allChanBtn = document.getElementById('autoRespChanAllBtn');
    const onlyChanBtn = document.getElementById('autoRespChanOnlyBtn');
    const ignChanBtn = document.getElementById('autoRespChanIgnoreBtn');
    const chanPickerWrap = document.getElementById('autoRespChannelPickerWrap');
    const chanPickerLabel = document.getElementById('autoRespChannelPickerLabel');

    if (allChanBtn && onlyChanBtn && ignChanBtn) {
        allChanBtn.addEventListener('click', () => {
            autoRespCurrentChannelMode = 'all';
            allChanBtn.classList.add('active');
            onlyChanBtn.classList.remove('active');
            ignChanBtn.classList.remove('active');
            if (chanPickerWrap) chanPickerWrap.style.display = 'none';
        });

        onlyChanBtn.addEventListener('click', () => {
            autoRespCurrentChannelMode = 'only';
            onlyChanBtn.classList.add('active');
            allChanBtn.classList.remove('active');
            ignChanBtn.classList.remove('active');
            if (chanPickerWrap) {
                chanPickerWrap.style.display = 'block';
                if (chanPickerLabel) chanPickerLabel.textContent = 'Trigger ONLY in these channel(s) (Hold Ctrl/Cmd for multiple):';
            }
        });

        ignChanBtn.addEventListener('click', () => {
            autoRespCurrentChannelMode = 'ignore';
            ignChanBtn.classList.add('active');
            allChanBtn.classList.remove('active');
            onlyChanBtn.classList.remove('active');
            if (chanPickerWrap) {
                chanPickerWrap.style.display = 'block';
                if (chanPickerLabel) chanPickerLabel.textContent = 'Exclude / Ignore in these channel(s) (Runs everywhere else):';
            }
        });
    }

    const mentionBtn = document.getElementById('autoRespTypeMentionBtn');







    const wordBtn = document.getElementById('autoRespTypeWordBtn');







    const memberWrap = document.getElementById('autoRespMemberWrap');







    const wordWrap = document.getElementById('autoRespWordWrap');















    if (mentionBtn && wordBtn) {







        mentionBtn.addEventListener('click', () => {







            autoRespCurrentType = 'mention';







            mentionBtn.classList.add('active');







            wordBtn.classList.remove('active');







            if (memberWrap) memberWrap.style.display = 'block';







            if (wordWrap) wordWrap.style.display = 'none';







        });















        wordBtn.addEventListener('click', () => {







            autoRespCurrentType = 'word';







            wordBtn.classList.add('active');







            mentionBtn.classList.remove('active');







            if (wordWrap) wordWrap.style.display = 'block';







            if (memberWrap) memberWrap.style.display = 'none';







        });







    }















    // 3. Autoresponder Emoji Reaction Picker







    const autoRespEmojiBtn = document.getElementById('autoRespEmojiBtn');







    const autoRespEmojiInput = document.getElementById('autoRespEmojiInput');















    const triggerAutoRespEmojiPicker = (e) => {







        if (e) {







            e.preventDefault();







            e.stopPropagation();







        }







        openEmojiPicker(autoRespEmojiBtn || autoRespEmojiInput, (emojiVal) => {







            if (!emojiVal) return;







            if (autoRespEmojiInput) {







                autoRespEmojiInput.dataset.rawEmoji = emojiVal;







                autoRespEmojiInput.value = emojiVal;







                if (typeof autoRespEmojiInput._syncToRich === 'function') {







                    autoRespEmojiInput._syncToRich();







                }







            }







            if (autoRespEmojiBtn) {







                autoRespEmojiBtn.innerHTML = renderEmojiHtmlOrChar(emojiVal, 22);







            }







            const clearBtn = document.getElementById('autoRespEmojiClearBtn');







            if (clearBtn) clearBtn.style.display = 'inline-flex';







        });







    };















    if (autoRespEmojiBtn) autoRespEmojiBtn.addEventListener('click', triggerAutoRespEmojiPicker);







    if (autoRespEmojiInput) {







        autoRespEmojiInput.style.cursor = 'pointer';







        autoRespEmojiInput.addEventListener('click', triggerAutoRespEmojiPicker);







        autoRespEmojiInput.addEventListener('input', (e) => {







            const val = e.target.value.trim();







            if (autoRespEmojiBtn) autoRespEmojiBtn.innerHTML = renderEmojiHtmlOrChar(val, 22);







            const clearBtn = document.getElementById('autoRespEmojiClearBtn');







            if (clearBtn) clearBtn.style.display = val ? 'inline-flex' : 'none';







        });







    }















    const autoRespEmojiClearBtn = document.getElementById('autoRespEmojiClearBtn');







    if (autoRespEmojiClearBtn) {







        autoRespEmojiClearBtn.addEventListener('click', (e) => {







            e.preventDefault();







            e.stopPropagation();







            if (autoRespEmojiInput) {







                autoRespEmojiInput.value = '';







                autoRespEmojiInput.dataset.rawEmoji = '';







                if (typeof autoRespEmojiInput._syncToRich === 'function') autoRespEmojiInput._syncToRich();







            }







            if (autoRespEmojiBtn) autoRespEmojiBtn.innerHTML = '😊';







            autoRespEmojiClearBtn.style.display = 'none';







        });







    }















    const addArBtn = document.getElementById('addAutoReactBtn');







    if (addArBtn) addArBtn.addEventListener('click', addAutoReactRule);















    const addRespBtn = document.getElementById('addAutoRespBtn');







    if (addRespBtn) addRespBtn.addEventListener('click', addAutoResponderRule);















    const addIgnBtn = document.getElementById('addIgnoreChannelBtn');







    if (addIgnBtn) addIgnBtn.addEventListener('click', addAutoRespIgnoredChannel);







}















// Hook setupAutomationEvents on DOMContentLoaded







document.addEventListener('DOMContentLoaded', () => {







    setupAutomationEvents();







    setupWelcomeAndFarewellEvents();
    setupFirstWelcomeAndAfkEvents();







});















// ───────────────────── MODULE 9: FIRST CHAT WELCOME ─────────────────────







let currentFwColor = "#10b981";















async function loadFirstWelcomeSettings() {







    if (!currentGuildId) return;







    try {







        const resp = await fetch(`/api/guild/${currentGuildId}/first_welcome`);







        const data = await resp.json();







        if (data.success && data.config) {







            const cfg = data.config;







            const tgl = document.getElementById('firstWelcomeToggle');







            if (tgl) {







                tgl.checked = !!cfg.enabled;







                updateFirstWelcomeStatusBadge(!!cfg.enabled);







            }















            const chanSelect = document.getElementById('firstWelcomeChannelSelect');







            if (chanSelect && cfg.channel_id) chanSelect.value = cfg.channel_id;















            const titleInput = document.getElementById('firstWelcomeTitleInput');







            if (titleInput) titleInput.value = cfg.title || "WELCOME TO {server}";















            const msgInput = document.getElementById('firstWelcomeMsgInput');







            if (msgInput) msgInput.value = cfg.message || "Welcome to **{server}**, {user}! We are thrilled to have you here. Feel free to introduce yourself and make yourself at home! 💫";















            const avtTgl = document.getElementById('firstWelcomeAvatarToggle');







            if (avtTgl) avtTgl.checked = cfg.show_avatar !== false;















            const color = cfg.custom_hex || "#10b981";







            setFirstWelcomeColor(color);







            updateFirstWelcomePreview();







            initAllRichEmojiEditors();







            syncAllRichEmojiEditors();







        }







    } catch (e) {







        console.error("Error loading first welcome settings:", e);







    }







}















function updateFirstWelcomeStatusBadge(isActive) {







    const badge = document.getElementById('firstWelcomeStatusBadge');







    if (!badge) return;







    if (isActive) {







        badge.className = 'status-pill active';







        badge.innerHTML = '<span class="status-pulse"></span> Active';







    } else {







        badge.className = 'status-pill paused';







        badge.innerHTML = 'Paused';







    }







}















function setFirstWelcomeColor(hex) {







    currentFwColor = hex;







    const picker = document.getElementById('firstWelcomeColorPicker');







    if (picker) picker.value = hex;







    const hexInput = document.getElementById('firstWelcomeHexInput');







    if (hexInput) hexInput.value = hex;















    document.querySelectorAll('.fw-color-btn').forEach(btn => {







        if (btn.dataset.color && btn.dataset.color.toLowerCase() === hex.toLowerCase()) {







            btn.style.borderColor = '#ffffff';







            btn.classList.add('active');







        } else {







            btn.style.borderColor = 'transparent';







            btn.classList.remove('active');







        }







    });















    updateFirstWelcomePreview();







}















function updateFirstWelcomePreview() {







    const titleInput = document.getElementById('firstWelcomeTitleInput');







    const msgInput = document.getElementById('firstWelcomeMsgInput');







    const avtTgl = document.getElementById('firstWelcomeAvatarToggle');







    const simEmbed = document.getElementById('fwSimEmbed');







    const simTitle = document.getElementById('fwSimTitle');







    const simMsg = document.getElementById('fwSimMsg');







    const simThumbnail = document.getElementById('fwSimThumbnail');















    if (simEmbed) {







        simEmbed.style.borderLeftColor = currentFwColor;







    }















    const guildName = (guildNameDisplay && guildNameDisplay.textContent !== "Select a server...") 







        ? guildNameDisplay.textContent 







        : "Our Community";















    if (simTitle && titleInput) {







        let t = titleInput.value || "WELCOME TO {server}";







        t = t.replace(/{server}/g, guildName).replace(/{username}/g, "Alex").replace(/{user}/g, "@Alex");







        simTitle.innerHTML = renderDiscordMarkdown(`✓ ${t}`);







    }















    if (simMsg && msgInput) {







        let m = msgInput.value || "Hey {user}, welcome to **{server}**! 🎉\n\n> We're thrilled to have you here with us.\n> Feel free to introduce yourself and say hello!\n\n📌 Review {rules} to get started and enjoy your stay.";







        const dummyGid = currentGuildId || "123456789";







        m = m.replace(/{server}/g, guildName)







             .replace(/{username}/g, "Alex")







             .replace(/{user}/g, "@Alex")







             .replace(/{name}/g, "Alex")







             .replace(/{member_count}/g, "1,420")







             .replace(/{rules}/g, `[#rules](https://discord.com/channels/${dummyGid}/rules)`)







             .replace(/{rules_link}/g, `[#rules](https://discord.com/channels/${dummyGid}/rules)`)







             .replace(/{rules_box}/g, `<span class="discord-mention">#rules</span>`)







             .replace(/{channel}/g, `[#general](https://discord.com/channels/${dummyGid}/general)`)







             .replace(/{channel_link}/g, `[#general](https://discord.com/channels/${dummyGid}/general)`)







             .replace(/{channel_box}/g, `<span class="discord-mention">#general</span>`);







        // Resolve {link:...} in simulator to clickable bright blue Discord markdown link







        m = m.replace(/\{link:([^\}]+)\}/gi, (match, chTarget) => {







            const raw = chTarget.trim();







            const clean = raw.replace(/^#/, '').trim();







            let foundName = clean;







            let foundId = clean;







            if (typeof currentGuildChannels !== 'undefined' && currentGuildChannels.length) {







                const found = currentGuildChannels.find(c => 







                    String(c.id) === clean || 







                    c.name.toLowerCase() === clean.toLowerCase() ||







                    c.name === clean







                );







                if (found) {







                    foundName = found.name;







                    foundId = found.id;







                }







            }







            return `[#${foundName}](https://discord.com/channels/${dummyGid}/${foundId})`;







        });















        simMsg.innerHTML = renderDiscordMarkdown(m);







    }















    if (simThumbnail && avtTgl) {







        simThumbnail.style.display = avtTgl.checked ? "flex" : "none";







    }







}















async function saveFirstWelcomeSettings() {







    if (!currentGuildId) return showToast("⚠️ Select a server first!");















    const tgl = document.getElementById('firstWelcomeToggle');







    const chanSelect = document.getElementById('firstWelcomeChannelSelect');







    const titleInput = document.getElementById('firstWelcomeTitleInput');







    const msgInput = document.getElementById('firstWelcomeMsgInput');







    const avtTgl = document.getElementById('firstWelcomeAvatarToggle');















    const payload = {







        enabled: tgl ? tgl.checked : false,







        channel_id: chanSelect ? (chanSelect.value || null) : null,







        title: titleInput ? titleInput.value : "WELCOME TO {server}",







        message: msgInput ? msgInput.value : "Welcome to **{server}**, {user}!",







        show_avatar: avtTgl ? avtTgl.checked : true,







        custom_hex: currentFwColor,







        status_color: "success"







    };















    try {







        const resp = await fetch(`/api/guild/${currentGuildId}/first_welcome/update`, {







            method: 'POST',







            headers: { 'Content-Type': 'application/json' },







            body: JSON.stringify(payload)







        });







        const data = await resp.json();







        if (data.success) {
            showToast("✅ First Welcome settings saved successfully!");
            if (tgl) updateFirstWelcomeStatusBadge(tgl.checked);
            if (payload.enabled) {
                const sJoinTgl = document.getElementById('welcomeToggle');
                if (sJoinTgl && sJoinTgl.checked) {
                    sJoinTgl.checked = false;
                    if (typeof updateWelcomeStatusBadge === 'function') {
                        updateWelcomeStatusBadge(false);
                    }
                }
            }







        } else {







            showToast(`❌ Error: ${data.error || 'Failed to save'}`);







        }







    } catch (e) {







        showToast("❌ Network error saving settings");







    }







}















async function sendTestFirstWelcome() {







    if (!currentGuildId) return showToast("⚠️ Select a server first!");















    try {







        showToast("🚀 Sending test welcome card to Discord...");







        const resp = await fetch(`/api/guild/${currentGuildId}/first_welcome/test`, {







            method: 'POST',







            headers: { 'Content-Type': 'application/json' }







        });







        const data = await resp.json();







        if (data.success) {







            showToast(`✅ Test card sent to #${data.channel_name}!`);







        } else {







            showToast(`❌ Test failed: ${data.error || 'Check bot permissions'}`);







        }







    } catch (e) {







        showToast("❌ Network error sending test card");







    }







}
















// ───────────────────── 📢 Chat Join Notice Functions ─────────────────────

let currentJaColor = "#5865F2";

async function loadJoinAnnounceSettings() {
    if (!currentGuildId) return;
    try {
        const resp = await fetch(`/api/guild/${currentGuildId}/join_announce`);
        const data = await resp.json();
        if (data.success && data.config) {
            const cfg = data.config;

            const tgl = document.getElementById('joinAnnounceToggle');
            if (tgl) {
                tgl.checked = !!cfg.enabled;
                updateJoinAnnounceStatusBadge(!!cfg.enabled);
            }

            const chanSelect = document.getElementById('joinAnnounceChannelSelect');
            if (chanSelect && cfg.channel_id) chanSelect.value = cfg.channel_id;

            const msgInput = document.getElementById('joinAnnounceMsgInput');
            if (msgInput) {
                msgInput.value = cfg.message || "👋 Welcome {user} to **{server}**! Everyone say hello! 🎉";
                if (!document.getElementById('joinAnnounceMsgInput_rich') && typeof attachRichEmojiEditor === 'function') {
                    attachRichEmojiEditor('joinAnnounceMsgInput');
                }
                const richMsg = document.getElementById('joinAnnounceMsgInput_rich');
                if (richMsg && typeof rawMarkdownToRichHtml === 'function') {
                    richMsg.innerHTML = rawMarkdownToRichHtml(msgInput.value);
                }
            }

            const avtTgl = document.getElementById('joinAnnounceAvatarToggle');
            if (avtTgl) avtTgl.checked = cfg.show_avatar !== false;

            const color = cfg.custom_hex || "#5865F2";
            setJoinAnnounceColor(color);

            updateJoinAnnouncePreview();
        }
    } catch (e) {
        console.error("Error loading chat join notice settings:", e);
    }
}

function updateJoinAnnounceStatusBadge(isActive) {
    const badge = document.getElementById('joinAnnounceStatusBadge');
    if (!badge) return;
    if (isActive) {
        badge.className = 'status-pill active';
        badge.innerHTML = '<span class="status-pulse"></span> Active';
    } else {
        badge.className = 'status-pill paused';
        badge.textContent = 'Paused';
    }
}

function setJoinAnnounceColor(hex) {
    if (!hex) hex = "#5865F2";
    currentJaColor = hex;

    const picker = document.getElementById('joinAnnounceColorPicker');
    if (picker) picker.value = hex;

    const hexInput = document.getElementById('joinAnnounceHexInput');
    if (hexInput) hexInput.value = hex;

    document.querySelectorAll('.ja-color-btn').forEach(btn => {
        if (btn.dataset.color && btn.dataset.color.toLowerCase() === hex.toLowerCase()) {
            btn.style.borderColor = '#ffffff';
            btn.classList.add('active');
        } else {
            btn.style.borderColor = 'transparent';
            btn.classList.remove('active');
        }
    });

    updateJoinAnnouncePreview();
}

function updateJoinAnnouncePreview() {
    const msgInput = document.getElementById('joinAnnounceMsgInput');
    const avtTgl = document.getElementById('joinAnnounceAvatarToggle');
    const simEmbed = document.getElementById('jaSimEmbed');
    const simMsg = document.getElementById('jaSimMsg');
    const simThumbnail = document.getElementById('jaSimThumbnail');
    const simFooterText = document.getElementById('jaSimFooterText');

    if (simEmbed) {
        simEmbed.style.borderLeftColor = currentJaColor;
    }

    const guildName = (guildNameDisplay && guildNameDisplay.textContent !== "Select a server...") 
        ? guildNameDisplay.textContent 
        : "Our Community";

    if (simFooterText) {
        simFooterText.textContent = `Member #1,420 • ${guildName}`;
    }

    if (simThumbnail && avtTgl) {
        simThumbnail.style.display = avtTgl.checked ? 'flex' : 'none';
    }

    if (simMsg && msgInput) {
        const richMsg = document.getElementById('joinAnnounceMsgInput_rich');
        let m = (richMsg && typeof richHtmlToRawMarkdown === 'function')
            ? richHtmlToRawMarkdown(richMsg)
            : (msgInput.value || "👋 Welcome {user} to **{server}**! Everyone say hello! 🎉");
        const dummyGid = currentGuildId || "123456789";
        m = m.replace(/{server}/g, guildName)
             .replace(/{username}/g, "Alex")
             .replace(/{user}/g, "@Alex")
             .replace(/{name}/g, "Alex")
             .replace(/{member_count}/g, "1,420")
             .replace(/{rules}/g, `[#rules](https://discord.com/channels/${dummyGid}/rules)`)
             .replace(/{channel}/g, `[#chat](https://discord.com/channels/${dummyGid}/chat)`);

        if (typeof renderDiscordMarkdown === 'function') {
            simMsg.innerHTML = renderDiscordMarkdown(m);
        } else {
            simMsg.textContent = m;
        }
    }
}

async function saveJoinAnnounceSettings() {
    if (!currentGuildId) return showToast("⚠️ Select a server first!");

    const tgl = document.getElementById('joinAnnounceToggle');
    const chanSelect = document.getElementById('joinAnnounceChannelSelect');
    const msgInput = document.getElementById('joinAnnounceMsgInput');
    const avtTgl = document.getElementById('joinAnnounceAvatarToggle');
    const richMsg = document.getElementById('joinAnnounceMsgInput_rich');

    const messageText = (richMsg && typeof richHtmlToRawMarkdown === 'function')
        ? richHtmlToRawMarkdown(richMsg)
        : (msgInput ? msgInput.value : "👋 Welcome {user} to **{server}**! Everyone say hello! 🎉");

    const payload = {
        enabled: tgl ? tgl.checked : false,
        channel_id: chanSelect ? (chanSelect.value || null) : null,
        message: messageText,
        show_avatar: avtTgl ? avtTgl.checked : true,
        custom_hex: currentJaColor
    };

    try {
        const resp = await fetch(`/api/guild/${currentGuildId}/join_announce/update`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        const data = await resp.json();
        if (data.success) {
            showToast("✅ Chat Join Notice settings saved successfully!");
            if (tgl) updateJoinAnnounceStatusBadge(tgl.checked);
        } else {
            showToast("❌ Error saving settings: " + (data.error || "Unknown"));
        }
    } catch (e) {
        showToast("❌ Network error saving settings");
    }
}

async function sendTestJoinAnnounce() {
    if (!currentGuildId) return showToast("⚠️ Select a server first!");
    try {
        showToast("🚀 Sending test chat join notice to Discord...");
        const resp = await fetch(`/api/guild/${currentGuildId}/join_announce/test`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' }
        });
        const data = await resp.json();
        if (data.success) {
            showToast(`✅ Test notice sent to #${data.channel_name}!`);
        } else {
            showToast(`❌ Test failed: ${data.error || 'Check bot permissions'}`);
        }
    } catch (e) {
        showToast("❌ Network error sending test notice");
    }
}

// ══════════════════════════════════════════════════════════════
// 🌟 MODULE 9: WELCOME & FAREWELL STUDIO (JOIN & LEAVE)
// ══════════════════════════════════════════════════════════════

function switchWelcomeSubtab(tabName) {
    const btnJoin = document.getElementById('subtabBtnJoin');
    const btnLeave = document.getElementById('subtabBtnLeave');
    const btnFirstChat = document.getElementById('subtabBtnFirstChat');
    const btnJoinAnnounce = document.getElementById('subtabBtnJoinAnnounce');
    const panelJoin = document.getElementById('subtabJoinPanel');
    const panelLeave = document.getElementById('subtabLeavePanel');
    const panelFirstChat = document.getElementById('subtabFirstChatPanel');
    const panelJoinAnnounce = document.getElementById('subtabJoinAnnouncePanel');

    if (btnJoin) btnJoin.classList.toggle('active', tabName === 'join');
    if (btnLeave) btnLeave.classList.toggle('active', tabName === 'leave');
    if (btnFirstChat) btnFirstChat.classList.toggle('active', tabName === 'first_chat');
    if (btnJoinAnnounce) btnJoinAnnounce.classList.toggle('active', tabName === 'join_announce');

    if (panelJoin) panelJoin.style.display = (tabName === 'join') ? 'block' : 'none';
    if (panelLeave) panelLeave.style.display = (tabName === 'leave') ? 'block' : 'none';
    if (panelFirstChat) panelFirstChat.style.display = (tabName === 'first_chat') ? 'block' : 'none';
    if (panelJoinAnnounce) panelJoinAnnounce.style.display = (tabName === 'join_announce') ? 'block' : 'none';

    if (tabName === 'join_announce') {
        loadJoinAnnounceSettings();
    }
}

// ───────────────────── 🌟 Server Join Welcome ─────────────────────

async function loadWelcomeSettings() {
    if (!currentGuildId) return;
    try {
        const resp = await fetch(`/api/guild/${currentGuildId}/welcome`);
        const data = await resp.json();
        if (!data.success) return;
        const cfg = data.config || {};

        const tgl = document.getElementById('welcomeToggle');
        if (tgl) {
            tgl.checked = !!cfg.enabled;
            updateWelcomeStatusBadge(!!cfg.enabled);
        }

        const chanSelect = document.getElementById('welcomeChannelSelect');
        if (chanSelect && cfg.channel_id) {
            chanSelect.value = cfg.channel_id;
        }

        const embedToggle = document.getElementById('welcomeEmbedToggle');
        if (embedToggle) embedToggle.checked = (cfg.is_embed !== false);

        const hdrInput = document.getElementById('welcomeHeaderText');
        if (hdrInput) {
            hdrInput.value = cfg.header_text || "👋 Welcome {user} !";
            if (!document.getElementById('welcomeHeaderText_rich') && typeof attachRichEmojiEditor === 'function') {
                attachRichEmojiEditor('welcomeHeaderText', true);
            }
            const richHdr = document.getElementById('welcomeHeaderText_rich');
            if (richHdr && typeof rawMarkdownToRichHtml === 'function') {
                richHdr.innerHTML = rawMarkdownToRichHtml(hdrInput.value);
            }
        }

        const titleInput = document.getElementById('welcomeTitleInput');
        if (titleInput) {
            titleInput.value = cfg.title || "WELCOME TO {server}!";
            if (!document.getElementById('welcomeTitleInput_rich') && typeof attachRichEmojiEditor === 'function') {
                attachRichEmojiEditor('welcomeTitleInput', true);
            }
            const richTitle = document.getElementById('welcomeTitleInput_rich');
            if (richTitle && typeof rawMarkdownToRichHtml === 'function') {
                richTitle.innerHTML = rawMarkdownToRichHtml(titleInput.value);
            }
        }

        const msgInput = document.getElementById('welcomeMsgInput');
        if (msgInput) {
            msgInput.value = cfg.message || "Hey {user}, welcome to **{server}**! 🎉\n\n> We're thrilled to have you here with us.\n> Feel free to introduce yourself and say hello!\n\n📌 Review {rules} to get started and enjoy your stay.";
            if (!document.getElementById('welcomeMsgInput_rich') && typeof attachRichEmojiEditor === 'function') {
                attachRichEmojiEditor('welcomeMsgInput');
            }
            const richMsg = document.getElementById('welcomeMsgInput_rich');
            if (richMsg && typeof rawMarkdownToRichHtml === 'function') {
                richMsg.innerHTML = rawMarkdownToRichHtml(msgInput.value);
            }
        }

        const imgInput = document.getElementById('welcomeImageUrlInput');
        const clearBtn = document.getElementById('welcomeBannerClearBtn');
        if (imgInput) {
            imgInput.value = cfg.image_url || '';
            if (clearBtn) clearBtn.style.display = cfg.image_url ? 'inline-flex' : 'none';
        }

        const avtTgl = document.getElementById('welcomeAvatarToggle');
        if (avtTgl) avtTgl.checked = (cfg.show_avatar !== false);

        const pingTgl = document.getElementById('welcomePingToggle');
        if (pingTgl) pingTgl.checked = (cfg.ping_user !== false);

        setWelcomeColor(cfg.custom_hex || '#10b981');
        updateWelcomePreview();
    } catch (e) {
        console.error("Error loading welcome settings:", e);
    }
}

function updateWelcomeStatusBadge(isActive) {
    const badge = document.getElementById('welcomeStatusBadge');
    if (!badge) return;
    if (isActive) {
        badge.className = 'status-pill active';
        badge.textContent = 'Active';
    } else {
        badge.className = 'status-pill paused';
        badge.textContent = 'Paused';
    }
}

function setWelcomeColor(hex) {
    if (!hex) hex = '#10b981';
    const picker = document.getElementById('welcomeColorPicker');
    const hexInput = document.getElementById('welcomeHexInput');
    if (picker) picker.value = hex;
    if (hexInput) hexInput.value = hex;

    document.querySelectorAll('.welcome-color-btn').forEach(btn => {
        btn.classList.toggle('active', btn.dataset.color && btn.dataset.color.toLowerCase() === hex.toLowerCase());
        btn.style.borderColor = (btn.dataset.color && btn.dataset.color.toLowerCase() === hex.toLowerCase()) ? '#fff' : 'transparent';
    });

    updateWelcomePreview();
}

function updateWelcomePreview() {
    try {
        const titleInput = document.getElementById('welcomeTitleInput');
        const msgInput = document.getElementById('welcomeMsgInput');
        const imgInput = document.getElementById('welcomeImageUrlInput');
        const avtTgl = document.getElementById('welcomeAvatarToggle');
        const pingTgl = document.getElementById('welcomePingToggle');
        const hexInput = document.getElementById('welcomeHexInput');

        const richTitle = document.getElementById('welcomeTitleInput_rich');
        const richMsg = document.getElementById('welcomeMsgInput_rich');

        let rawTitle = '';
        if (richTitle && typeof richHtmlToRawMarkdown === 'function') {
            rawTitle = richHtmlToRawMarkdown(richTitle);
        } else if (titleInput) {
            rawTitle = titleInput.value;
        }

        let rawMsg = '';
        if (richMsg && typeof richHtmlToRawMarkdown === 'function') {
            rawMsg = richHtmlToRawMarkdown(richMsg);
        } else if (msgInput) {
            rawMsg = msgInput.value;
        }

        const imgUrl = imgInput ? imgInput.value.trim() : '';
        const showAvatar = avtTgl ? avtTgl.checked : true;
        const showPing = pingTgl ? pingTgl.checked : true;
        const colorHex = hexInput ? hexInput.value : '#10b981';

        const serverName = (window.currentGuildName) || 'Our Community';

        function parseTemplate(text) {
            if (!text) return '';
            let res = text
                .replace(/\{user\}/gi, '<@Alex>')
                .replace(/\{username\}/gi, 'Alex')
                .replace(/\{name\}/gi, 'Alex')
                .replace(/\{id\}/gi, '1179633364358156490')
                .replace(/\{user_id\}/gi, '1179633364358156490')
                .replace(/\{server\}/gi, serverName)
                .replace(/\{member_count\}/gi, '1,420')
                .replace(/\{rules(?:_link|_box)?\}/gi, '<#rules>')
                .replace(/\{channel(?:_link|_box)?\}/gi, '<#welcome>')
                .replace(/\{link:#?([^\}]+)\}/gi, '<#$1>');
            return (typeof renderDiscordMarkdown === 'function') ? renderDiscordMarkdown(res) : res;
        }

        const hdrInput = document.getElementById('welcomeHeaderText');
        const richHdr = document.getElementById('welcomeHeaderText_rich');
        let rawHdr = '';
        if (richHdr && typeof richHtmlToRawMarkdown === 'function') {
            rawHdr = richHtmlToRawMarkdown(richHdr);
        } else if (hdrInput) {
            rawHdr = hdrInput.value;
        }
        if (!rawHdr && hdrInput) rawHdr = hdrInput.value || '👋 Welcome {user} !';

        const simEmbed = document.getElementById('welcomeSimEmbed');
        if (simEmbed) simEmbed.style.borderLeftColor = colorHex;

        const simPingLine = document.getElementById('welcomeSimPingLine');
        if (simPingLine) {
            if (!showPing) {
                simPingLine.style.display = 'none';
            } else {
                simPingLine.style.display = 'block';
                simPingLine.innerHTML = parseTemplate(rawHdr || '👋 Welcome {user} !');
            }
        }

        const simTitle = document.getElementById('welcomeSimTitle');
        if (simTitle) {
            simTitle.innerHTML = parseTemplate(rawTitle || 'WELCOME TO THE SERVER!');
        }

        const simMsg = document.getElementById('welcomeSimMsg');
        if (simMsg) {
            simMsg.innerHTML = parseTemplate(rawMsg || 'Welcome to our server!');
        }

        const simThumbnail = document.getElementById('welcomeSimThumbnail');
        if (simThumbnail) simThumbnail.style.display = showAvatar ? 'flex' : 'none';

        const simBannerWrap = document.getElementById('welcomeSimBannerWrap');
        const simBannerImg = document.getElementById('welcomeSimBannerImg');
        const clearBtn = document.getElementById('welcomeBannerClearBtn');

        if (simBannerWrap && simBannerImg) {
            if (imgUrl && (imgUrl.startsWith('http://') || imgUrl.startsWith('https://') || imgUrl.startsWith('/static/') || imgUrl.startsWith('data:'))) {
                simBannerWrap.style.display = 'block';
                if (simBannerImg.dataset.currentUrl !== imgUrl) {
                    simBannerImg.dataset.currentUrl = imgUrl;
                    simBannerImg.dataset.proxyTried = 'false';
                    simBannerImg.src = imgUrl;
                }
                simBannerImg.onerror = () => {
                    if (simBannerImg.dataset.proxyTried !== 'true' && imgUrl.startsWith('http')) {
                        simBannerImg.dataset.proxyTried = 'true';
                        simBannerImg.src = `/api/proxy-image?url=${encodeURIComponent(imgUrl)}`;
                    }
                };
                if (clearBtn) clearBtn.style.display = 'inline-flex';
            } else {
                simBannerImg.dataset.currentUrl = '';
                simBannerImg.dataset.proxyTried = 'false';
                simBannerImg.src = '';
                simBannerWrap.style.display = 'none';
                if (clearBtn) clearBtn.style.display = 'none';
            }
        }

        const simFooter = document.getElementById('welcomeSimFooterText');
        if (simFooter) {
            simFooter.textContent = `Member #1,420 • ${serverName} 🌸`;
        }
    } catch (e) {
        console.error("Error in updateWelcomePreview:", e);
    }
}

async function saveWelcomeSettings() {
    if (!currentGuildId) return showToast("⚠️ Select a server first!");

    const tgl = document.getElementById('welcomeToggle');
    const chanSelect = document.getElementById('welcomeChannelSelect');
    const embedToggle = document.getElementById('welcomeEmbedToggle');
    const titleInput = document.getElementById('welcomeTitleInput');
    const msgInput = document.getElementById('welcomeMsgInput');
    const imgInput = document.getElementById('welcomeImageUrlInput');
    const avtTgl = document.getElementById('welcomeAvatarToggle');
    const pingTgl = document.getElementById('welcomePingToggle');
    const hexInput = document.getElementById('welcomeHexInput');

    const richTitle = document.getElementById('welcomeTitleInput_rich');
    const richMsg = document.getElementById('welcomeMsgInput_rich');

    let rawTitle = '';
    if (richTitle && typeof richHtmlToRawMarkdown === 'function') {
        rawTitle = richHtmlToRawMarkdown(richTitle);
    } else if (titleInput) {
        rawTitle = titleInput.value;
    }

    let rawMsg = '';
    if (richMsg && typeof richHtmlToRawMarkdown === 'function') {
        rawMsg = richHtmlToRawMarkdown(richMsg);
    } else if (msgInput) {
        rawMsg = msgInput.value;
    }

    const hdrInput = document.getElementById('welcomeHeaderText');
    const richHdr = document.getElementById('welcomeHeaderText_rich');
    let rawHdr = '';
    if (richHdr && typeof richHtmlToRawMarkdown === 'function') {
        rawHdr = richHtmlToRawMarkdown(richHdr);
    } else if (hdrInput) {
        rawHdr = hdrInput.value;
    }

    const payload = {
        enabled: tgl ? tgl.checked : false,
        channel_id: chanSelect ? chanSelect.value : null,
        is_embed: embedToggle ? embedToggle.checked : true,
        header_text: rawHdr || '👋 Welcome {user} !',
        title: rawTitle,
        message: rawMsg,
        image_url: imgInput ? imgInput.value.trim() : '',
        show_avatar: avtTgl ? avtTgl.checked : true,
        ping_user: pingTgl ? pingTgl.checked : true,
        custom_hex: hexInput ? hexInput.value : '#10b981'
    };

    try {
        const resp = await fetch(`/api/guild/${currentGuildId}/welcome/update`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        const data = await resp.json();
        if (data.success) {
            showToast("✅ Welcome settings saved successfully!");
            if (tgl) updateWelcomeStatusBadge(tgl.checked);
            if (payload.enabled) {
                const fwTgl = document.getElementById('firstWelcomeToggle');
                if (fwTgl && fwTgl.checked) {
                    fwTgl.checked = false;
                    if (typeof updateFirstWelcomeStatusBadge === 'function') {
                        updateFirstWelcomeStatusBadge(false);
                    }
                }
            }
        } else {
            showToast(`❌ Save failed: ${data.error || 'Unknown error'}`);
        }
    } catch (e) {
        showToast("❌ Network error saving welcome settings");
    }
}

async function sendTestWelcome() {
    if (!currentGuildId) return showToast("⚠️ Select a server first!");
    try {
        showToast("🚀 Sending test welcome card to Discord...");
        const resp = await fetch(`/api/guild/${currentGuildId}/welcome/test`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({})
        });
        const data = await resp.json();
        if (data.success) {
            showToast(`✅ Test card sent to #${data.channel_name}!`);
        } else {
            showToast(`❌ Test failed: ${data.error || 'Check bot permissions'}`);
        }
    } catch (e) {
        showToast("❌ Network error sending test card");
    }
}

async function resetFirstWelcomeHistory() {
    if (!currentGuildId) return showToast("⚠️ Select a server first!");
    if (!confirm("Are you sure you want to reset the first-chat welcome history for this server? All previously greeted members will be eligible to be greeted again upon their next message.")) {
        return;
    }
    try {
        const resp = await fetch(`/api/guild/${currentGuildId}/first_welcome/reset-history`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' }
        });
        const data = await resp.json();
        if (data.success) {
            showToast("🔄 First chat welcome history cleared! You can now re-test greetings in chat.");
        } else {
            showToast(`❌ Failed to reset: ${data.error || 'Unknown error'}`);
        }
    } catch (e) {
        showToast("❌ Network error resetting welcome history");
    }
}

// ───────────────────── 🚪 Server Leave Farewell ─────────────────────

async function loadFarewellSettings() {
    if (!currentGuildId) return;
    try {
        const resp = await fetch(`/api/guild/${currentGuildId}/farewell`);
        const data = await resp.json();
        if (!data.success) return;
        const cfg = data.config || {};

        const tgl = document.getElementById('farewellToggle');
        if (tgl) {
            tgl.checked = !!cfg.enabled;
            updateFarewellStatusBadge(!!cfg.enabled);
        }

        const chanSelect = document.getElementById('farewellChannelSelect');
        if (chanSelect && cfg.channel_id) {
            chanSelect.value = cfg.channel_id;
        }

        const embedToggle = document.getElementById('farewellEmbedToggle');
        if (embedToggle) embedToggle.checked = (cfg.is_embed !== false);

        const idSelect = document.getElementById('farewellIdentifierSelect');
        if (idSelect && cfg.identifier_mode) {
            idSelect.value = cfg.identifier_mode;
        }

        const hdrInput = document.getElementById('farewellHeaderText');
        if (hdrInput) {
            hdrInput.value = cfg.header_text || "👋 Farewell {user} !";
            if (!document.getElementById('farewellHeaderText_rich') && typeof attachRichEmojiEditor === 'function') {
                attachRichEmojiEditor('farewellHeaderText', true);
            }
            const richHdr = document.getElementById('farewellHeaderText_rich');
            if (richHdr && typeof rawMarkdownToRichHtml === 'function') {
                richHdr.innerHTML = rawMarkdownToRichHtml(hdrInput.value);
            }
        }

        const titleInput = document.getElementById('farewellTitleInput');
        if (titleInput) {
            titleInput.value = cfg.title || "GOODBYE {username}!";
            if (!document.getElementById('farewellTitleInput_rich') && typeof attachRichEmojiEditor === 'function') {
                attachRichEmojiEditor('farewellTitleInput', true);
            }
            const richTitle = document.getElementById('farewellTitleInput_rich');
            if (richTitle && typeof rawMarkdownToRichHtml === 'function') {
                richTitle.innerHTML = rawMarkdownToRichHtml(titleInput.value);
            }
        }

        const msgInput = document.getElementById('farewellMsgInput');
        if (msgInput) {
            msgInput.value = cfg.message || "**{user_display}** has left the server. 👋\n\n> We're sad to see you go! Thank you for being a part of our community.\n\n📉 We now have **{member_count}** members remaining.";
            if (!document.getElementById('farewellMsgInput_rich') && typeof attachRichEmojiEditor === 'function') {
                attachRichEmojiEditor('farewellMsgInput');
            }
            const richMsg = document.getElementById('farewellMsgInput_rich');
            if (richMsg && typeof rawMarkdownToRichHtml === 'function') {
                richMsg.innerHTML = rawMarkdownToRichHtml(msgInput.value);
            }
        }

        const imgInput = document.getElementById('farewellImageUrlInput');
        const clearBtn = document.getElementById('farewellBannerClearBtn');
        if (imgInput) {
            imgInput.value = cfg.image_url || '';
            if (clearBtn) clearBtn.style.display = cfg.image_url ? 'inline-flex' : 'none';
        }

        const avtTgl = document.getElementById('farewellAvatarToggle');
        if (avtTgl) avtTgl.checked = (cfg.show_avatar !== false);

        setFarewellColor(cfg.custom_hex || '#ef4444');
        updateFarewellPreview();
    } catch (e) {
        console.error("Error loading farewell settings:", e);
    }
}

function updateFarewellStatusBadge(isActive) {
    const badge = document.getElementById('farewellStatusBadge');
    if (!badge) return;
    if (isActive) {
        badge.className = 'status-pill active';
        badge.textContent = 'Active';
    } else {
        badge.className = 'status-pill paused';
        badge.textContent = 'Paused';
    }
}

function setFarewellColor(hex) {
    if (!hex) hex = '#ef4444';
    const picker = document.getElementById('farewellColorPicker');
    const hexInput = document.getElementById('farewellHexInput');
    if (picker) picker.value = hex;
    if (hexInput) hexInput.value = hex;

    document.querySelectorAll('.farewell-color-btn').forEach(btn => {
        btn.classList.toggle('active', btn.dataset.color && btn.dataset.color.toLowerCase() === hex.toLowerCase());
        btn.style.borderColor = (btn.dataset.color && btn.dataset.color.toLowerCase() === hex.toLowerCase()) ? '#fff' : 'transparent';
    });

    updateFarewellPreview();
}

function updateFarewellPreview() {
    try {
        const titleInput = document.getElementById('farewellTitleInput');
        const msgInput = document.getElementById('farewellMsgInput');
        const imgInput = document.getElementById('farewellImageUrlInput');
        const avtTgl = document.getElementById('farewellAvatarToggle');
        const idSelect = document.getElementById('farewellIdentifierSelect');
        const hexInput = document.getElementById('farewellHexInput');

        const richTitle = document.getElementById('farewellTitleInput_rich');
        const richMsg = document.getElementById('farewellMsgInput_rich');

        let rawTitle = '';
        if (richTitle && typeof richHtmlToRawMarkdown === 'function') {
            rawTitle = richHtmlToRawMarkdown(richTitle);
        } else if (titleInput) {
            rawTitle = titleInput.value;
        }

        let rawMsg = '';
        if (richMsg && typeof richHtmlToRawMarkdown === 'function') {
            rawMsg = richHtmlToRawMarkdown(richMsg);
        } else if (msgInput) {
            rawMsg = msgInput.value;
        }

        const imgUrl = imgInput ? imgInput.value.trim() : '';
        const showAvatar = avtTgl ? avtTgl.checked : true;
        const idMode = idSelect ? idSelect.value : 'name';
        const colorHex = hexInput ? hexInput.value : '#ef4444';

        const serverName = (window.currentGuildName) || 'Our Community';

        let userDisplay = 'Alex';
        if (idMode === 'id') userDisplay = '1179633364358156490';
        else if (idMode === 'mention') userDisplay = '@Alex';
        else if (idMode === 'both') userDisplay = 'Alex (1179633364358156490)';

        function parseTemplate(text) {
            if (!text) return '';
            let res = text
                .replace(/\{user_display\}/gi, userDisplay)
                .replace(/\{user\}/gi, '<@Alex>')
                .replace(/\{username\}/gi, 'Alex')
                .replace(/\{name\}/gi, 'Alex')
                .replace(/\{id\}/gi, '1179633364358156490')
                .replace(/\{user_id\}/gi, '1179633364358156490')
                .replace(/\{server\}/gi, serverName)
                .replace(/\{member_count\}/gi, '1,419')
                .replace(/\{channel(?:_link|_box)?\}/gi, '<#goodbye>')
                .replace(/\{link:#?([^\}]+)\}/gi, '<#$1>');
            return (typeof renderDiscordMarkdown === 'function') ? renderDiscordMarkdown(res) : res;
        }

        const hdrInput = document.getElementById('farewellHeaderText');
        const richHdr = document.getElementById('farewellHeaderText_rich');
        let rawHdr = '';
        if (richHdr && typeof richHtmlToRawMarkdown === 'function') {
            rawHdr = richHtmlToRawMarkdown(richHdr);
        } else if (hdrInput) {
            rawHdr = hdrInput.value;
        }
        if (!rawHdr && hdrInput) rawHdr = hdrInput.value;

        const simFarewellPing = document.getElementById('farewellSimPingLine');
        if (simFarewellPing) {
            if (!rawHdr || !rawHdr.trim()) {
                simFarewellPing.style.display = 'none';
            } else {
                simFarewellPing.style.display = 'block';
                simFarewellPing.innerHTML = parseTemplate(rawHdr);
            }
        }

        const simEmbed = document.getElementById('farewellSimEmbed');
        if (simEmbed) simEmbed.style.borderLeftColor = colorHex;

        const simTitle = document.getElementById('farewellSimTitle');
        if (simTitle) {
            simTitle.innerHTML = parseTemplate(rawTitle || 'GOODBYE ALEX!');
        }

        const simMsg = document.getElementById('farewellSimMsg');
        if (simMsg) {
            simMsg.innerHTML = parseTemplate(rawMsg || '**Alex** has left the server. 👋');
        }

        const simThumbnail = document.getElementById('farewellSimThumbnail');
        if (simThumbnail) simThumbnail.style.display = showAvatar ? 'flex' : 'none';

        const simBannerWrap = document.getElementById('farewellSimBannerWrap');
        const simBannerImg = document.getElementById('farewellSimBannerImg');
        const clearBtn = document.getElementById('farewellBannerClearBtn');

        if (simBannerWrap && simBannerImg) {
            if (imgUrl && (imgUrl.startsWith('http://') || imgUrl.startsWith('https://') || imgUrl.startsWith('/static/') || imgUrl.startsWith('data:'))) {
                simBannerWrap.style.display = 'block';
                if (simBannerImg.dataset.currentUrl !== imgUrl) {
                    simBannerImg.dataset.currentUrl = imgUrl;
                    simBannerImg.dataset.proxyTried = 'false';
                    simBannerImg.src = imgUrl;
                }
                simBannerImg.onerror = () => {
                    if (simBannerImg.dataset.proxyTried !== 'true' && imgUrl.startsWith('http')) {
                        simBannerImg.dataset.proxyTried = 'true';
                        simBannerImg.src = `/api/proxy-image?url=${encodeURIComponent(imgUrl)}`;
                    }
                };
                if (clearBtn) clearBtn.style.display = 'inline-flex';
            } else {
                simBannerImg.dataset.currentUrl = '';
                simBannerImg.dataset.proxyTried = 'false';
                simBannerImg.src = '';
                simBannerWrap.style.display = 'none';
                if (clearBtn) clearBtn.style.display = 'none';
            }
        }

        const simFooter = document.getElementById('farewellSimFooterText');
        if (simFooter) {
            simFooter.textContent = `User ID: 1179633364358156490 • ${serverName}`;
        }
    } catch (e) {
        console.error("Error in updateFarewellPreview:", e);
    }
}

async function saveFarewellSettings() {
    if (!currentGuildId) return showToast("⚠️ Select a server first!");

    const tgl = document.getElementById('farewellToggle');
    const chanSelect = document.getElementById('farewellChannelSelect');
    const embedToggle = document.getElementById('farewellEmbedToggle');
    const idSelect = document.getElementById('farewellIdentifierSelect');
    const titleInput = document.getElementById('farewellTitleInput');
    const msgInput = document.getElementById('farewellMsgInput');
    const imgInput = document.getElementById('farewellImageUrlInput');
    const avtTgl = document.getElementById('farewellAvatarToggle');
    const hexInput = document.getElementById('farewellHexInput');

    const richTitle = document.getElementById('farewellTitleInput_rich');
    const richMsg = document.getElementById('farewellMsgInput_rich');

    let rawTitle = '';
    if (richTitle && typeof richHtmlToRawMarkdown === 'function') {
        rawTitle = richHtmlToRawMarkdown(richTitle);
    } else if (titleInput) {
        rawTitle = titleInput.value;
    }

    let rawMsg = '';
    if (richMsg && typeof richHtmlToRawMarkdown === 'function') {
        rawMsg = richHtmlToRawMarkdown(richMsg);
    } else if (msgInput) {
        rawMsg = msgInput.value;
    }

    const hdrInput = document.getElementById('farewellHeaderText');
    const richHdr = document.getElementById('farewellHeaderText_rich');
    let rawHdr = '';
    if (richHdr && typeof richHtmlToRawMarkdown === 'function') {
        rawHdr = richHtmlToRawMarkdown(richHdr);
    } else if (hdrInput) {
        rawHdr = hdrInput.value;
    }

    const payload = {
        enabled: tgl ? tgl.checked : false,
        channel_id: chanSelect ? chanSelect.value : null,
        is_embed: embedToggle ? embedToggle.checked : true,
        identifier_mode: idSelect ? idSelect.value : 'name',
        header_text: rawHdr || '👋 Farewell {user} !',
        title: rawTitle,
        message: rawMsg,
        image_url: imgInput ? imgInput.value.trim() : '',
        show_avatar: avtTgl ? avtTgl.checked : true,
        custom_hex: hexInput ? hexInput.value : '#ef4444'
    };

    try {
        const resp = await fetch(`/api/guild/${currentGuildId}/farewell/update`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        const data = await resp.json();
        if (data.success) {
            showToast("✅ Farewell settings saved successfully!");
            if (tgl) updateFarewellStatusBadge(tgl.checked);
        } else {
            showToast(`❌ Save failed: ${data.error || 'Unknown error'}`);
        }
    } catch (e) {
        showToast("❌ Network error saving farewell settings");
    }
}

async function sendTestFarewell() {
    if (!currentGuildId) return showToast("⚠️ Select a server first!");
    try {
        showToast("🚀 Sending test farewell card to Discord...");
        const resp = await fetch(`/api/guild/${currentGuildId}/farewell/test`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({})
        });
        const data = await resp.json();
        if (data.success) {
            showToast(`🚪 Test card sent to #${data.channel_name}!`);
        } else {
            showToast(`❌ Test failed: ${data.error || 'Check bot permissions'}`);
        }
    } catch (e) {
        showToast("❌ Network error sending test card");
    }
}

// ───────────────────── ⚙️ Setup Event Listeners & Uploaders ─────────────────────

function setupBannerUploader(prefix) {
    const textInput = document.getElementById(`${prefix}ImageUrlInput`);
    const uploadBtn = document.getElementById(`${prefix}BannerUploadBtn`);
    const clearBtn = document.getElementById(`${prefix}BannerClearBtn`);
    const fileInput = document.getElementById(`${prefix}BannerFileInput`);
    const dropzone = document.getElementById(`${prefix}BannerDropzone`);

    const updatePreviewFn = (prefix === 'welcome') ? updateWelcomePreview : updateFarewellPreview;
    const saveFn = (prefix === 'welcome') ? saveWelcomeSettings : saveFarewellSettings;

    if (uploadBtn && fileInput) {
        uploadBtn.addEventListener('click', (e) => {
            e.preventDefault();
            if (!currentGuildId) return showToast("⚠️ Select a server first!");
            fileInput.click();
        });
    }

    if (dropzone && fileInput) {
        dropzone.addEventListener('click', (e) => {
            if (e.target !== fileInput && e.target !== clearBtn) {
                if (!currentGuildId) return showToast("⚠️ Select a server first!");
                fileInput.click();
            }
        });

        ['dragenter', 'dragover'].forEach(eventName => {
            dropzone.addEventListener(eventName, (e) => {
                e.preventDefault();
                e.stopPropagation();
                dropzone.classList.add('border-indigo-500', 'bg-indigo-500/10');
            });
        });

        ['dragleave', 'drop'].forEach(eventName => {
            dropzone.addEventListener(eventName, (e) => {
                e.preventDefault();
                e.stopPropagation();
                dropzone.classList.remove('border-indigo-500', 'bg-indigo-500/10');
            });
        });

        dropzone.addEventListener('drop', (e) => {
            e.preventDefault();
            e.stopPropagation();
            dropzone.classList.remove('border-indigo-500', 'bg-indigo-500/10');
            const files = e.dataTransfer.files;
            if (files && files.length > 0) {
                handleFileUpload(files[0]);
            }
        });
    }

    if (clearBtn && textInput) {
        clearBtn.addEventListener('click', async (e) => {
            e.preventDefault();
            textInput.value = '';
            clearBtn.style.display = 'none';
            if (fileInput) fileInput.value = '';
            updatePreviewFn();
            showToast("🗑️ Banner removed.");
            await saveFn();
        });
    }

    if (fileInput) {
        fileInput.addEventListener('change', () => {
            if (fileInput.files && fileInput.files.length > 0) {
                handleFileUpload(fileInput.files[0]);
            }
        });
    }

    if (textInput) {
        ['input', 'keyup', 'paste'].forEach(evt => {
            textInput.addEventListener(evt, () => setTimeout(updatePreviewFn, 40));
        });
        textInput.addEventListener('change', async () => {
            const val = (textInput.value || '').trim();
            if (val.startsWith('http://') || val.startsWith('https://')) {
                try {
                    const cResp = await fetch(`/api/guild/${currentGuildId}/auto-cache-banner`, {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ url: val, category: prefix })
                    });
                    const cData = await cResp.json();
                    if (cData.success && cData.url) {
                        textInput.value = cData.url;
                        showToast("⚡ Preserved image locally on server! It will never expire.");
                        updatePreviewFn();
                        await saveFn();
                    } else if (cData.error && cData.error.includes("404")) {
                        showToast("⚠️ Note: This Discord image link has expired on Discord CDN. Please upload the GIF file directly with 'Browse File' or drag and drop.", 6000);
                    }
                } catch(e) {}
            }
        });
    }

    async function handleFileUpload(file) {
        if (!currentGuildId) return showToast("⚠️ Select a server first!");
        if (!file) return;

        const validTypes = ['image/png', 'image/jpeg', 'image/gif', 'image/webp'];
        if (!validTypes.includes(file.type)) {
            return showToast("❌ Unsupported file format. Please upload PNG, JPG, GIF, or WebP.");
        }

        if (file.size > 15 * 1024 * 1024) {
            return showToast("❌ File size exceeds 15MB limit.");
        }

        showToast("⏳ Uploading banner...");
        const formData = new FormData();
        formData.append('banner_file', file);
        const uploadUrl = (prefix === 'farewell') ? `/api/guild/${currentGuildId}/farewell/upload-banner` : `/api/guild/${currentGuildId}/welcome/upload-banner`;

        try {
            const resp = await fetch(uploadUrl, {
                method: 'POST',
                body: formData
            });
            const data = await resp.json();
            if (data.success && data.url) {
                if (textInput) textInput.value = data.url;
                if (clearBtn) clearBtn.style.display = 'inline-flex';
                updatePreviewFn();
                showToast("✅ Banner uploaded & permanently hosted!");
                await saveFn();
            } else {
                showToast(`❌ Upload failed: ${data.error || 'Server error'}`);
            }
        } catch (err) {
            showToast("❌ Network error uploading banner.");
        }
    }
}

function setupWelcomeAndFarewellEvents() {
    // Sub-tab Navigation
    const subJoin = document.getElementById('subtabBtnJoin');
    const subLeave = document.getElementById('subtabBtnLeave');
    const subFirst = document.getElementById('subtabBtnFirstChat');
    const subJoinAnnounce = document.getElementById('subtabBtnJoinAnnounce');
    if (subJoin) subJoin.addEventListener('click', () => switchWelcomeSubtab('join'));
    if (subLeave) subLeave.addEventListener('click', () => switchWelcomeSubtab('leave'));
    if (subFirst) subFirst.addEventListener('click', () => switchWelcomeSubtab('first_chat'));
    if (subJoinAnnounce) subJoinAnnounce.addEventListener('click', () => switchWelcomeSubtab('join_announce'));

    // ── Welcome Listeners ──
    const welcomeTgl = document.getElementById('welcomeToggle');
    if (welcomeTgl) {
        welcomeTgl.addEventListener('change', async (e) => {
            const isChecked = e.target.checked;
            updateWelcomeStatusBadge(isChecked);
            if (isChecked) {
                const fwTgl = document.getElementById('firstWelcomeToggle');
                if (fwTgl && fwTgl.checked) {
                    fwTgl.checked = false;
                    if (typeof updateFirstWelcomeStatusBadge === 'function') {
                        updateFirstWelcomeStatusBadge(false);
                    }
                }
            }
            if (!currentGuildId) return showToast("⚠️ Select a server first!");
            try {
                const resp = await fetch(`/api/guild/${currentGuildId}/welcome/toggle`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ active: isChecked })
                });
                const data = await resp.json();
                if (data.success) {
                    showToast(isChecked ? "🟢 Welcome greetings activated!" : "⏸️ Welcome greetings paused.");
                }
            } catch (err) {
                showToast("❌ Error updating welcome status");
            }
        });
    }

    // Input listeners for Welcome
    const welcomeInputs = [
        'welcomeChannelSelect', 'welcomeEmbedToggle', 'welcomeTitleInput', 'welcomeMsgInput',
        'welcomeTitleInput_rich', 'welcomeMsgInput_rich', 'welcomeHeaderText', 'welcomeHeaderText_rich',
        'welcomeImageUrlInput', 'welcomeAvatarToggle', 'welcomePingToggle', 'welcomeHexInput'
    ];
    welcomeInputs.forEach(id => {
        const el = document.getElementById(id);
        if (el) {
            el.addEventListener('input', updateWelcomePreview);
            el.addEventListener('keyup', updateWelcomePreview);
            el.addEventListener('change', updateWelcomePreview);
            el.addEventListener('paste', () => setTimeout(updateWelcomePreview, 50));
        }
    });

    // Direct dynamic rich editor attachment listeners for Welcome
    ['welcomeTitleInput_rich', 'welcomeMsgInput_rich', 'welcomeHeaderText_rich'].forEach(id => {
        const el = document.getElementById(id);
        if (el) {
            el.addEventListener('input', updateWelcomePreview);
            el.addEventListener('keyup', updateWelcomePreview);
            el.addEventListener('paste', () => setTimeout(updateWelcomePreview, 50));
        }
    });

    // Welcome Emojis
    
    // Welcome Header Emoji Pickers
    const bindHdrEmoji = (btnId, inputId, updateFn) => {
        const btn = document.getElementById(btnId);
        const input = document.getElementById(inputId);
        if (btn && input) {
            btn.addEventListener('click', (e) => {
                e.preventDefault();
                e.stopPropagation();
                const richEl = document.getElementById(inputId + '_rich');
                if (richEl) {
                    const sel = window.getSelection();
                    if (sel && sel.rangeCount && richEl.contains(sel.anchorNode)) {
                        richEl._savedRange = sel.getRangeAt(0).cloneRange();
                    }
                    openEmojiPicker(btn, (emojiVal) => {
                        if (!emojiVal) return;
                        insertEmojiOrTextIntoRichEditor(richEl, emojiVal);
                        updateFn();
                    });
                    return;
                }
                openEmojiPicker(btn, (emojiVal) => {
                    if (!emojiVal) return;
                    input.value += emojiVal;
                    updateFn();
                });
            });
        }
    };
    bindHdrEmoji('welcomeHeaderEmojiBtn', 'welcomeHeaderText', updateWelcomePreview);
    bindHdrEmoji('welcomeHeaderEmojiInlineBtn', 'welcomeHeaderText', updateWelcomePreview);
    bindHdrEmoji('farewellHeaderEmojiBtn', 'farewellHeaderText', updateFarewellPreview);
    bindHdrEmoji('farewellHeaderEmojiInlineBtn', 'farewellHeaderText', updateFarewellPreview);

    const wTitleEmojiBtn = document.getElementById('welcomeTitleEmojiBtn');
    const wTitleInput = document.getElementById('welcomeTitleInput');
    if (wTitleEmojiBtn && wTitleInput) {
        wTitleEmojiBtn.addEventListener('click', (e) => {
            e.preventDefault();
            e.stopPropagation();
            const richEl = document.getElementById('welcomeTitleInput_rich');
            if (richEl) {
                const sel = window.getSelection();
                if (sel && sel.rangeCount && richEl.contains(sel.anchorNode)) {
                    richEl._savedRange = sel.getRangeAt(0).cloneRange();
                }
                openEmojiPicker(wTitleEmojiBtn, (emojiVal) => {
                    if (!emojiVal) return;
                    insertEmojiOrTextIntoRichEditor(richEl, emojiVal);
                    wTitleEmojiBtn.innerHTML = renderEmojiHtmlOrChar(emojiVal, 20);
                    updateWelcomePreview();
                });
                return;
            }
            openEmojiPicker(wTitleEmojiBtn, (emojiVal) => {
                if (!emojiVal) return;
                wTitleInput.value += emojiVal;
                wTitleEmojiBtn.innerHTML = renderEmojiHtmlOrChar(emojiVal, 20);
                updateWelcomePreview();
            });
        });
    }

    const wMsgEmojiBtn = document.getElementById('welcomeMsgEmojiBtn');
    const wMsgInput = document.getElementById('welcomeMsgInput');
    if (wMsgEmojiBtn && wMsgInput) {
        wMsgEmojiBtn.addEventListener('click', (e) => {
            e.preventDefault();
            e.stopPropagation();
            const richEl = document.getElementById('welcomeMsgInput_rich');
            if (richEl) {
                const sel = window.getSelection();
                if (sel && sel.rangeCount && richEl.contains(sel.anchorNode)) {
                    richEl._savedRange = sel.getRangeAt(0).cloneRange();
                }
                openEmojiPicker(wMsgEmojiBtn, (emojiVal) => {
                    if (!emojiVal) return;
                    insertEmojiOrTextIntoRichEditor(richEl, emojiVal);
                    updateWelcomePreview();
                });
                return;
            }
            openEmojiPicker(wMsgEmojiBtn, (emojiVal) => {
                if (!emojiVal) return;
                wMsgInput.value += emojiVal;
                updateWelcomePreview();
            });
        });
    }

    // Welcome Channel Link Picker
    const wChanPickerBtn = document.getElementById('welcomeChannelPickerBtn');
    if (wChanPickerBtn && wMsgInput) {
        wChanPickerBtn.addEventListener('click', (e) => {
            e.preventDefault();
            e.stopPropagation();
            const richEl = document.getElementById('welcomeMsgInput_rich');
            if (richEl) {
                const sel = window.getSelection();
                if (sel && sel.rangeCount && richEl.contains(sel.anchorNode)) {
                    richEl._savedRange = sel.getRangeAt(0).cloneRange();
                }
                openChannelLinkPicker(wChanPickerBtn, (chObj) => {
                    if (!chObj) return;
                    const token = `{link:#${chObj.name}}`;
                    insertEmojiOrTextIntoRichEditor(richEl, token + ' ');
                    updateWelcomePreview();
                    showToast(`🔗 Inserted link for #${chObj.name}`);
                });
                return;
            }
            openChannelLinkPicker(wChanPickerBtn, (chObj) => {
                if (!chObj) return;
                wMsgInput.value += ` {link:#${chObj.name}} `;
                updateWelcomePreview();
                showToast(`🔗 Inserted link for #${chObj.name}`);
            });
        });
    }

    // Welcome Colors
    const wColorPicker = document.getElementById('welcomeColorPicker');
    if (wColorPicker) wColorPicker.addEventListener('input', (e) => setWelcomeColor(e.target.value));

    const wHexInput = document.getElementById('welcomeHexInput');
    if (wHexInput) {
        wHexInput.addEventListener('input', (e) => {
            const val = e.target.value.trim();
            if (/^#[0-9A-Fa-f]{6}$/.test(val)) setWelcomeColor(val);
        });
    }

    document.querySelectorAll('.welcome-color-btn').forEach(btn => {
        btn.addEventListener('click', () => setWelcomeColor(btn.dataset.color));
    });

    const saveWBtn = document.getElementById('saveWelcomeBtn');
    if (saveWBtn) saveWBtn.addEventListener('click', saveWelcomeSettings);

    const testWBtn = document.getElementById('testWelcomeBtn');
    if (testWBtn) testWBtn.addEventListener('click', sendTestWelcome);

    // Setup Drag-and-Drop & Browse File upload for Welcome
    setupBannerUploader('welcome');

    // ── Farewell Listeners ──
    const farewellTgl = document.getElementById('farewellToggle');
    if (farewellTgl) {
        farewellTgl.addEventListener('change', async (e) => {
            const isChecked = e.target.checked;
            updateFarewellStatusBadge(isChecked);
            if (!currentGuildId) return showToast("⚠️ Select a server first!");
            try {
                const resp = await fetch(`/api/guild/${currentGuildId}/farewell/toggle`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ active: isChecked })
                });
                const data = await resp.json();
                if (data.success) {
                    showToast(isChecked ? "🟢 Farewell notices activated!" : "⏸️ Farewell notices paused.");
                }
            } catch (err) {
                showToast("❌ Error updating farewell status");
            }
        });
    }

    // Input listeners for Farewell
    const farewellInputs = [
        'farewellChannelSelect', 'farewellEmbedToggle', 'farewellIdentifierSelect',
        'farewellTitleInput', 'farewellMsgInput', 'farewellTitleInput_rich', 'farewellMsgInput_rich',
        'farewellHeaderText', 'farewellHeaderText_rich',
        'farewellImageUrlInput', 'farewellAvatarToggle', 'farewellHexInput'
    ];
    farewellInputs.forEach(id => {
        const el = document.getElementById(id);
        if (el) {
            el.addEventListener('input', updateFarewellPreview);
            el.addEventListener('keyup', updateFarewellPreview);
            el.addEventListener('change', updateFarewellPreview);
            el.addEventListener('paste', () => setTimeout(updateFarewellPreview, 50));
        }
    });

    // Direct dynamic rich editor attachment listeners for Farewell
    ['farewellTitleInput_rich', 'farewellMsgInput_rich', 'farewellHeaderText_rich'].forEach(id => {
        const el = document.getElementById(id);
        if (el) {
            el.addEventListener('input', updateFarewellPreview);
            el.addEventListener('keyup', updateFarewellPreview);
            el.addEventListener('paste', () => setTimeout(updateFarewellPreview, 50));
        }
    });

    // Farewell Emojis
    const fTitleEmojiBtn = document.getElementById('farewellTitleEmojiBtn');
    const fTitleInput = document.getElementById('farewellTitleInput');
    if (fTitleEmojiBtn && fTitleInput) {
        fTitleEmojiBtn.addEventListener('click', (e) => {
            e.preventDefault();
            e.stopPropagation();
            const richEl = document.getElementById('farewellTitleInput_rich');
            if (richEl) {
                const sel = window.getSelection();
                if (sel && sel.rangeCount && richEl.contains(sel.anchorNode)) {
                    richEl._savedRange = sel.getRangeAt(0).cloneRange();
                }
                openEmojiPicker(fTitleEmojiBtn, (emojiVal) => {
                    if (!emojiVal) return;
                    insertEmojiOrTextIntoRichEditor(richEl, emojiVal);
                    fTitleEmojiBtn.innerHTML = renderEmojiHtmlOrChar(emojiVal, 20);
                    updateFarewellPreview();
                });
                return;
            }
            openEmojiPicker(fTitleEmojiBtn, (emojiVal) => {
                if (!emojiVal) return;
                fTitleInput.value += emojiVal;
                fTitleEmojiBtn.innerHTML = renderEmojiHtmlOrChar(emojiVal, 20);
                updateFarewellPreview();
            });
        });
    }

    const fMsgEmojiBtn = document.getElementById('farewellMsgEmojiBtn');
    const fMsgInput = document.getElementById('farewellMsgInput');
    if (fMsgEmojiBtn && fMsgInput) {
        fMsgEmojiBtn.addEventListener('click', (e) => {
            e.preventDefault();
            e.stopPropagation();
            const richEl = document.getElementById('farewellMsgInput_rich');
            if (richEl) {
                const sel = window.getSelection();
                if (sel && sel.rangeCount && richEl.contains(sel.anchorNode)) {
                    richEl._savedRange = sel.getRangeAt(0).cloneRange();
                }
                openEmojiPicker(fMsgEmojiBtn, (emojiVal) => {
                    if (!emojiVal) return;
                    insertEmojiOrTextIntoRichEditor(richEl, emojiVal);
                    updateFarewellPreview();
                });
                return;
            }
            openEmojiPicker(fMsgEmojiBtn, (emojiVal) => {
                if (!emojiVal) return;
                fMsgInput.value += emojiVal;
                updateFarewellPreview();
            });
        });
    }

    // Farewell Channel Link Picker
    const fChanPickerBtn = document.getElementById('farewellChannelPickerBtn');
    if (fChanPickerBtn && fMsgInput) {
        fChanPickerBtn.addEventListener('click', (e) => {
            e.preventDefault();
            e.stopPropagation();
            const richEl = document.getElementById('farewellMsgInput_rich');
            if (richEl) {
                const sel = window.getSelection();
                if (sel && sel.rangeCount && richEl.contains(sel.anchorNode)) {
                    richEl._savedRange = sel.getRangeAt(0).cloneRange();
                }
                openChannelLinkPicker(fChanPickerBtn, (chObj) => {
                    if (!chObj) return;
                    const token = `{link:#${chObj.name}}`;
                    insertEmojiOrTextIntoRichEditor(richEl, token + ' ');
                    updateFarewellPreview();
                    showToast(`🔗 Inserted link for #${chObj.name}`);
                });
                return;
            }
            openChannelLinkPicker(fChanPickerBtn, (chObj) => {
                if (!chObj) return;
                fMsgInput.value += ` {link:#${chObj.name}} `;
                updateFarewellPreview();
                showToast(`🔗 Inserted link for #${chObj.name}`);
            });
        });
    }

    // Farewell Colors
    const fColorPicker = document.getElementById('farewellColorPicker');
    if (fColorPicker) fColorPicker.addEventListener('input', (e) => setFarewellColor(e.target.value));

    const fHexInput = document.getElementById('farewellHexInput');
    if (fHexInput) {
        fHexInput.addEventListener('input', (e) => {
            const val = e.target.value.trim();
            if (/^#[0-9A-Fa-f]{6}$/.test(val)) setFarewellColor(val);
        });
    }

    document.querySelectorAll('.farewell-color-btn').forEach(btn => {
        btn.addEventListener('click', () => setFarewellColor(btn.dataset.color));
    });

    const saveFBtn = document.getElementById('saveFarewellBtn');
    if (saveFBtn) saveFBtn.addEventListener('click', saveFarewellSettings);

    const testFBtn = document.getElementById('testFarewellBtn');
    if (testFBtn) testFBtn.addEventListener('click', sendTestFarewell);

    // Setup Drag-and-Drop & Browse File upload for Farewell
    setupBannerUploader('farewell');

    // Initial Previews
    updateWelcomePreview();
    updateFarewellPreview();
}


// ───────────────────── MODULE 10: AFK SYSTEM & PING TRACKER ─────────────────────















async function loadAfkSettings() {







    if (!currentGuildId) return;







    try {







        const resp = await fetch(`/api/guild/${currentGuildId}/afk`);







        const data = await resp.json();







        const listContainer = document.getElementById('afkMembersList');







        const countSpan = document.getElementById('afkActiveCount');















        if (data.success && Array.isArray(data.afk_members)) {







            const members = data.afk_members;







            if (countSpan) countSpan.textContent = members.length;















            if (!listContainer) return;















            if (members.length === 0) {







                listContainer.innerHTML = '<div class="empty-rules-placeholder">No members are currently AFK in this server.</div>';







                return;







            }















            listContainer.innerHTML = members.map(m => {







                const avatarImg = m.avatar 







                    ? `<img src="${m.avatar}" style="width: 38px; height: 38px; border-radius: 50%; object-fit: cover;">`







                    : `<div style="width: 38px; height: 38px; border-radius: 50%; background: #2b2d31; display: flex; align-items: center; justify-content: center; font-weight: 700; color: #fff;">${escapeHtml(m.username.charAt(0).toUpperCase())}</div>`;







                







                return `







                    <div style="display: flex; justify-content: space-between; align-items: center; background: rgba(255,255,255,0.03); border: 1px solid var(--border-subtle); border-radius: 8px; padding: 12px 16px;">







                        <div style="display: flex; align-items: center; gap: 12px;">







                            ${avatarImg}







                            <div>







                                <div style="display: flex; align-items: center; gap: 8px;">







                                    <span style="font-weight: 700; font-size: 14px; color: var(--text-primary);">${escapeHtml(m.username)}</span>







                                    <span style="font-size: 11px; background: rgba(99, 102, 241, 0.15); color: #818cf8; border-radius: 4px; padding: 2px 6px; font-weight: 600;">AFK ${escapeHtml(m.duration)}</span>







                                    ${m.mentions_count > 0 ? `<span style="font-size: 11px; background: rgba(245, 158, 11, 0.15); color: #fbbf24; border-radius: 4px; padding: 2px 6px; font-weight: 600;">📬 ${m.mentions_count} pings</span>` : ''}







                                </div>







                                <div style="font-size: 12px; color: var(--text-muted); margin-top: 3px;">







                                    Reason: <span style="color: var(--text-secondary); font-style: italic;">"${escapeHtml(m.reason)}"</span>







                                </div>







                            </div>







                        </div>







                        <button type="button" class="btn-clear-afk" onclick="clearAfkStatus('${m.user_id}')" style="background: rgba(239, 68, 68, 0.12); color: #ef4444; border: 1px solid rgba(239, 68, 68, 0.3); border-radius: 6px; padding: 6px 12px; font-size: 12px; font-weight: 600; cursor: pointer; display: flex; align-items: center; gap: 6px; transition: all 0.2s ease;">







                            <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg>







                            Clear AFK







                        </button>







                    </div>







                `;







            }).join('');







        }







    } catch (e) {







        console.error("Error loading AFK data:", e);







    }







}















async function clearAfkStatus(userId) {







    if (!currentGuildId || !userId) return;







    try {







        const resp = await fetch(`/api/guild/${currentGuildId}/afk/clear`, {







            method: 'POST',







            headers: { 'Content-Type': 'application/json' },







            body: JSON.stringify({ user_id: userId })







        });







        const data = await resp.json();







        if (data.success) {







            showToast("✅ Member AFK status cleared.");







            await loadAfkSettings();







        } else {







            showToast(`❌ Error: ${data.error || 'Failed to clear'}`);







        }







    } catch (e) {







        showToast("❌ Network error clearing AFK");







    }







}















function setupFirstWelcomeAndAfkEvents() {







    // Master Toggle Listener (Instant Sync to Server)







    const welcomeTgl = document.getElementById('firstWelcomeToggle');







    if (welcomeTgl) {







        welcomeTgl.addEventListener('change', async (e) => {







            const isChecked = e.target.checked;
            updateFirstWelcomeStatusBadge(isChecked);
            if (isChecked) {
                const sJoinTgl = document.getElementById('welcomeToggle');
                if (sJoinTgl && sJoinTgl.checked) {
                    sJoinTgl.checked = false;
                    if (typeof updateWelcomeStatusBadge === 'function') {
                        updateWelcomeStatusBadge(false);
                    }
                }
            }







            if (!currentGuildId) return showToast("⚠️ Select a server first!");







            try {







                const resp = await fetch(`/api/guild/${currentGuildId}/first_welcome/toggle`, {







                    method: 'POST',







                    headers: { 'Content-Type': 'application/json' },







                    body: JSON.stringify({ active: isChecked })







                });







                const data = await resp.json();







                if (data.success) {







                    showToast(isChecked ? "👋 Welcome Greeting Enabled" : "⏸️ Welcome Greeting Paused");







                } else {







                    showToast(`❌ Error: ${data.error || 'Failed to toggle'}`);







                }







            } catch (err) {







                showToast("❌ Network error toggling Welcome Greeting");







            }







        });







    }















    // Inputs live simulator listeners







    const titleInput = document.getElementById('firstWelcomeTitleInput');







    if (titleInput) titleInput.addEventListener('input', updateFirstWelcomePreview);















    const titleEmojiBtn = document.getElementById('firstWelcomeTitleEmojiBtn');







    if (titleEmojiBtn && titleInput) {







        titleEmojiBtn.addEventListener('click', (e) => {







            e.preventDefault();







            e.stopPropagation();







            const richEl = document.getElementById('firstWelcomeTitleInput_rich');







            if (richEl) {







                const sel = window.getSelection();







                if (sel && sel.rangeCount && richEl.contains(sel.anchorNode)) {







                    richEl._savedRange = sel.getRangeAt(0).cloneRange();







                }







                openEmojiPicker(titleEmojiBtn, (emojiVal) => {







                    if (!emojiVal) return;







                    insertEmojiOrTextIntoRichEditor(richEl, emojiVal);







                    titleEmojiBtn.innerHTML = renderEmojiHtmlOrChar(emojiVal, 20);







                    updateFirstWelcomePreview();







                });







                return;







            }







            if (typeof titleInput.selectionStart === 'number') {







                titleInput._savedCaret = { start: titleInput.selectionStart, end: titleInput.selectionEnd };







            }







            openEmojiPicker(titleEmojiBtn, (emojiVal) => {







                if (!emojiVal) return;







                const start = (titleInput._savedCaret && typeof titleInput._savedCaret.start === 'number') ? titleInput._savedCaret.start : (titleInput.selectionStart ?? titleInput.value.length);







                const end = (titleInput._savedCaret && typeof titleInput._savedCaret.end === 'number') ? titleInput._savedCaret.end : (titleInput.selectionEnd ?? titleInput.value.length);







                titleInput.value = titleInput.value.substring(0, start) + emojiVal + ' ' + titleInput.value.substring(end);







                titleInput.focus();







                const newPos = start + emojiVal.length + 1;







                titleInput.selectionStart = titleInput.selectionEnd = newPos;







                titleInput._savedCaret = { start: newPos, end: newPos };







                titleEmojiBtn.innerHTML = renderEmojiHtmlOrChar(emojiVal, 20);







                updateFirstWelcomePreview();







            });







        });







    }















    const msgInput = document.getElementById('firstWelcomeMsgInput');







    if (msgInput) msgInput.addEventListener('input', updateFirstWelcomePreview);















    const msgEmojiBtn = document.getElementById('firstWelcomeMsgEmojiBtn');







    if (msgEmojiBtn && msgInput) {







        msgEmojiBtn.addEventListener('click', (e) => {







            e.preventDefault();







            e.stopPropagation();







            const richEl = document.getElementById('firstWelcomeMsgInput_rich');







            if (richEl) {







                const sel = window.getSelection();







                if (sel && sel.rangeCount && richEl.contains(sel.anchorNode)) {







                    richEl._savedRange = sel.getRangeAt(0).cloneRange();







                }







                openEmojiPicker(msgEmojiBtn, (emojiVal) => {







                    if (!emojiVal) return;







                    insertEmojiOrTextIntoRichEditor(richEl, emojiVal);







                    updateFirstWelcomePreview();







                });







                return;







            }







            if (typeof msgInput.selectionStart === 'number') {







                msgInput._savedCaret = { start: msgInput.selectionStart, end: msgInput.selectionEnd };







            }







            openEmojiPicker(msgEmojiBtn, (emojiVal) => {







                if (!emojiVal) return;







                const start = (msgInput._savedCaret && typeof msgInput._savedCaret.start === 'number') ? msgInput._savedCaret.start : (msgInput.selectionStart ?? msgInput.value.length);







                const end = (msgInput._savedCaret && typeof msgInput._savedCaret.end === 'number') ? msgInput._savedCaret.end : (msgInput.selectionEnd ?? msgInput.value.length);







                msgInput.value = msgInput.value.substring(0, start) + emojiVal + ' ' + msgInput.value.substring(end);







                msgInput.focus();







                const newPos = start + emojiVal.length + 1;







                msgInput.selectionStart = msgInput.selectionEnd = newPos;







                msgInput._savedCaret = { start: newPos, end: newPos };







                updateFirstWelcomePreview();







            });







        });







    }















    const chanPickerBtn = document.getElementById('firstWelcomeChannelPickerBtn');







    if (chanPickerBtn && msgInput) {







        chanPickerBtn.addEventListener('click', (e) => {







            e.preventDefault();







            e.stopPropagation();







            const richEl = document.getElementById('firstWelcomeMsgInput_rich');







            if (richEl) {







                const sel = window.getSelection();







                if (sel && sel.rangeCount && richEl.contains(sel.anchorNode)) {







                    richEl._savedRange = sel.getRangeAt(0).cloneRange();







                }







                openChannelLinkPicker(chanPickerBtn, (chObj) => {







                    if (!chObj) return;







                    const token = `{link:#${chObj.name}}`;







                    insertEmojiOrTextIntoRichEditor(richEl, token + ' ');







                    updateFirstWelcomePreview();







                    showToast(`🔗 Inserted link for #${chObj.name}`);







                });







                return;







            }







            if (typeof msgInput.selectionStart === 'number') {







                msgInput._savedCaret = { start: msgInput.selectionStart, end: msgInput.selectionEnd };







            }







            openChannelLinkPicker(chanPickerBtn, (chObj) => {







                if (!chObj) return;







                const token = `{link:#${chObj.name}}`;







                const start = (msgInput._savedCaret && typeof msgInput._savedCaret.start === 'number') ? msgInput._savedCaret.start : (msgInput.selectionStart ?? msgInput.value.length);







                const end = (msgInput._savedCaret && typeof msgInput._savedCaret.end === 'number') ? msgInput._savedCaret.end : (msgInput.selectionEnd ?? msgInput.value.length);







                msgInput.value = msgInput.value.substring(0, start) + token + ' ' + msgInput.value.substring(end);







                msgInput.focus();







                const newPos = start + token.length + 1;







                msgInput.selectionStart = msgInput.selectionEnd = newPos;







                msgInput._savedCaret = { start: newPos, end: newPos };







                updateFirstWelcomePreview();







                showToast(`🔗 Inserted link for #${chObj.name}`);







            });







        });







    }















    const avtTgl = document.getElementById('firstWelcomeAvatarToggle');







    if (avtTgl) avtTgl.addEventListener('change', updateFirstWelcomePreview);















    const colorPicker = document.getElementById('firstWelcomeColorPicker');







    if (colorPicker) {







        colorPicker.addEventListener('input', (e) => setFirstWelcomeColor(e.target.value));







    }















    const hexInput = document.getElementById('firstWelcomeHexInput');







    if (hexInput) {







        hexInput.addEventListener('input', (e) => {







            const val = e.target.value.trim();







            if (/^#[0-9A-Fa-f]{6}$/.test(val)) {







                setFirstWelcomeColor(val);







            }







        });







    }















    document.querySelectorAll('.fw-color-btn').forEach(btn => {







        btn.addEventListener('click', () => setFirstWelcomeColor(btn.dataset.color));







    });















    const saveFwBtn = document.getElementById('saveFirstWelcomeBtn');







    if (saveFwBtn) saveFwBtn.addEventListener('click', saveFirstWelcomeSettings);















    const testFwBtn = document.getElementById('testFirstWelcomeBtn');
    if (testFwBtn) testFwBtn.addEventListener('click', sendTestFirstWelcome);

    const resetFwBtn = document.getElementById('resetFirstWelcomeHistoryBtn');
    if (resetFwBtn) resetFwBtn.addEventListener('click', resetFirstWelcomeHistory);

    // ── Chat Join Notice Listeners ──
    const jaTgl = document.getElementById('joinAnnounceToggle');
    if (jaTgl) {
        jaTgl.addEventListener('change', async (e) => {
            const isChecked = e.target.checked;
            updateJoinAnnounceStatusBadge(isChecked);
            if (!currentGuildId) return showToast("⚠️ Select a server first!");
            try {
                const resp = await fetch(`/api/guild/${currentGuildId}/join_announce/toggle`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ active: isChecked })
                });
                const data = await resp.json();
                if (data.success) {
                    showToast(isChecked ? "🟢 Chat Join Notice activated!" : "⏸️ Chat Join Notice paused.");
                }
            } catch (err) {
                showToast("❌ Error updating status");
            }
        });
    }

    const jaInputs = ['joinAnnounceChannelSelect', 'joinAnnounceMsgInput', 'joinAnnounceMsgInput_rich', 'joinAnnounceAvatarToggle', 'joinAnnounceHexInput'];
    jaInputs.forEach(id => {
        const el = document.getElementById(id);
        if (el) {
            el.addEventListener('input', updateJoinAnnouncePreview);
            el.addEventListener('keyup', updateJoinAnnouncePreview);
            el.addEventListener('change', updateJoinAnnouncePreview);
            el.addEventListener('paste', () => setTimeout(updateJoinAnnouncePreview, 50));
        }
    });

    const jaColorPicker = document.getElementById('joinAnnounceColorPicker');
    if (jaColorPicker) jaColorPicker.addEventListener('input', (e) => setJoinAnnounceColor(e.target.value));

    const jaHexInput = document.getElementById('joinAnnounceHexInput');
    if (jaHexInput) {
        jaHexInput.addEventListener('input', (e) => {
            const val = e.target.value.trim();
            if (/^#[0-9A-Fa-f]{6}$/.test(val)) {
                setJoinAnnounceColor(val);
            }
        });
    }

    document.querySelectorAll('.ja-color-btn').forEach(btn => {
        btn.addEventListener('click', () => setJoinAnnounceColor(btn.dataset.color));
    });

    const saveJaBtn = document.getElementById('saveJoinAnnounceBtn');
    if (saveJaBtn) saveJaBtn.addEventListener('click', saveJoinAnnounceSettings);

    const testJaBtn = document.getElementById('testJoinAnnounceBtn');
    if (testJaBtn) testJaBtn.addEventListener('click', sendTestJoinAnnounce);















    const refreshAfkBtn = document.getElementById('refreshAfkBtn');







    if (refreshAfkBtn) refreshAfkBtn.addEventListener('click', () => {







        loadAfkSettings();







        showToast("🔄 AFK list refreshed.");







    });







}















// ───────────────────── TEMPORARY VOICE CHANNELS (JOIN-TO-CREATE) ─────────────────────















let currentGuildVoiceChannels = [];















async function loadTempVoiceSettings() {







    if (!currentGuildId) return;







    try {







        const [vcResp, tvResp] = await Promise.all([







            fetch(`/api/guild/${currentGuildId}/voice-channels`),







            fetch(`/api/guild/${currentGuildId}/temp-voice`)







        ]);







        currentGuildVoiceChannels = await vcResp.json();







        const tvData = await tvResp.json();















        // Populate Voice Hub select







        const hubSelect = document.getElementById('tempVoiceHubSelect');







        if (hubSelect) {







            hubSelect.innerHTML = '<option value="">Select a voice channel...</option>' +







                currentGuildVoiceChannels.map(vc => `<option value="${vc.id}">🔊 ${escapeHtml(vc.name)}</option>`).join('');







            if (tvData.hub_channel_id) hubSelect.value = tvData.hub_channel_id;







        }















        // Populate Category select







        const catSelect = document.getElementById('tempVoiceCategorySelect');







        if (catSelect) {







            catSelect.innerHTML = '<option value="">Same as Hub Channel (Default)</option>' +







                (currentGuildCategories || []).map(cat => `<option value="${cat.id}">📁 ${escapeHtml(cat.name)}</option>`).join('');







            if (tvData.category_id) catSelect.value = tvData.category_id;







        }















        // Master toggle & label







        const enabledToggle = document.getElementById('tempVoiceEnabledToggle');







        const statusLabel = document.getElementById('tempVoiceStatusLabel');







        if (enabledToggle) {







            enabledToggle.checked = Boolean(tvData.enabled);







        }







        if (statusLabel) {







            statusLabel.textContent = tvData.enabled ? 'Voice Hub Enabled' : 'Voice Hub Disabled';







            statusLabel.style.color = tvData.enabled ? '#34d399' : 'var(--text-secondary)';







        }















        // Inputs







        const nameInput = document.getElementById('tempVoiceNameInput');







        if (nameInput) nameInput.value = tvData.default_name || "🔊 {user}'s Room";















        const limitInput = document.getElementById('tempVoiceLimitInput');
        if (limitInput) limitInput.value = (tvData.user_limit !== undefined) ? tvData.user_limit : 0;

        // Public VC Role ("In VC")
        if (!Array.isArray(currentGuildRoles) || !currentGuildRoles.length) {
            try {
                const rResp = await fetch(`/api/guild/${currentGuildId}/roles?t=${Date.now()}`);
                if (rResp.ok) currentGuildRoles = await rResp.json();
            } catch (e) {}
        }
        const vcRoleToggle = document.getElementById('tempVoiceRoleEnabledToggle');
        const vcRoleLabel = document.getElementById('tempVoiceRoleStatusLabel');
        const vcRoleSelect = document.getElementById('tempVoiceRoleSelect');
        if (vcRoleToggle) {
            vcRoleToggle.checked = Boolean(tvData.vc_role_enabled);
            if (!vcRoleToggle._dgBound) {
                vcRoleToggle._dgBound = true;
                vcRoleToggle.addEventListener('change', () => {
                    if (vcRoleLabel) {
                        vcRoleLabel.textContent = vcRoleToggle.checked ? 'Enabled' : 'Off';
                        vcRoleLabel.style.color = vcRoleToggle.checked ? '#34d399' : 'var(--text-secondary)';
                    }
                });
            }
        }
        if (vcRoleLabel) {
            vcRoleLabel.textContent = tvData.vc_role_enabled ? 'Enabled' : 'Off';
            vcRoleLabel.style.color = tvData.vc_role_enabled ? '#34d399' : 'var(--text-secondary)';
        }
        if (vcRoleSelect) {
            const roles = Array.isArray(currentGuildRoles) ? currentGuildRoles : [];
            vcRoleSelect.innerHTML = '<option value="">Select a role...</option>' +
                roles
                    .filter(r => r.name !== '@everyone' && !r.managed)
                    .map(r => `<option value="${escapeHtml(String(r.id))}">@${escapeHtml(r.name)}</option>`)
                    .join('');
            if (tvData.vc_role_id) vcRoleSelect.value = String(tvData.vc_role_id);
        }

        // Active Rooms
        renderActiveTempVoiceRooms(tvData.active_rooms || []);















        setTimeout(initCustomSelects, 50);







    } catch (e) {







        console.error("Error loading temp voice settings:", e);







    }







}















function renderActiveTempVoiceRooms(rooms) {







    const listEl = document.getElementById('tempVoiceRoomsList');







    const countEl = document.getElementById('tempVoiceActiveCount');







    if (countEl) countEl.textContent = rooms.length;















    if (!listEl) return;







    if (!rooms || rooms.length === 0) {







        listEl.innerHTML = '<div class="empty-rules-placeholder">No temporary voice rooms are currently active.</div>';







        return;







    }















    listEl.innerHTML = '';







    rooms.forEach(room => {







        const card = document.createElement('div');







        card.className = 'tv-room-card';















        const lockPill = room.locked 







            ? '<span class="tv-status-pill locked">🔒 Locked</span>'







            : '<span class="tv-status-pill public">🔓 Public</span>';















        const visPill = room.hidden







            ? '<span class="tv-status-pill hidden-pill">🙈 Hidden</span>'







            : '';















        const avatarHtml = room.owner_avatar







            ? `<img src="${room.owner_avatar}" alt="" class="tv-room-avatar">`







            : `<div class="tv-room-avatar-fallback">${(room.owner_name || 'U').charAt(0).toUpperCase()}</div>`;















        const limitStr = room.limit ? `${room.member_count} / ${room.limit}` : `${room.member_count} users`;















        card.innerHTML = `







            <div class="tv-room-top">







                <div class="tv-room-title">







                    <span>🔊</span>







                    <span>${escapeHtml(room.name)}</span>







                </div>







                <div class="tv-room-pills">







                    ${lockPill}







                    ${visPill}







                </div>







            </div>







            <div class="tv-room-meta">







                <div class="tv-room-owner">







                    ${avatarHtml}







                    <span>Owner: <strong>${escapeHtml(room.owner_name)}</strong></span>







                </div>







                <div>







                    <span>Occupants: <strong>${escapeHtml(limitStr)}</strong></span>







                </div>







            </div>







        `;







        listEl.appendChild(card);







    });







}















function setupTempVoiceEvents() {







    const enabledToggle = document.getElementById('tempVoiceEnabledToggle');







    const statusLabel = document.getElementById('tempVoiceStatusLabel');







    if (enabledToggle && statusLabel) {







        enabledToggle.addEventListener('change', async () => {







            const isChecked = enabledToggle.checked;







            statusLabel.textContent = isChecked ? 'Voice Hub Enabled' : 'Voice Hub Disabled';







            statusLabel.style.color = isChecked ? '#34d399' : 'var(--text-secondary)';







            if (!currentGuildId) return;







            try {







                await fetch(`/api/guild/${currentGuildId}/temp-voice`, {







                    method: 'POST',







                    headers: { 'Content-Type': 'application/json' },







                    body: JSON.stringify({







                        enabled: isChecked,







                        hub_channel_id: document.getElementById('tempVoiceHubSelect')?.value || null,







                        category_id: document.getElementById('tempVoiceCategorySelect')?.value || null,







                        default_name: document.getElementById('tempVoiceNameInput')?.value || "🔊 {user}'s Room",







                        user_limit: parseInt(document.getElementById('tempVoiceLimitInput')?.value || 0)







                    })







                });







                showToast(isChecked ? "🔊 Voice Hub Enabled" : "⏸️ Voice Hub Paused");







            } catch (e) {}







        });







    }















    const saveBtn = document.getElementById('saveTempVoiceBtn');







    if (saveBtn) {







        saveBtn.addEventListener('click', async () => {







            if (!currentGuildId) return showToast('⚠️ Select a server first!');







            saveBtn.disabled = true;







            try {







                const payload = {
                    enabled: document.getElementById('tempVoiceEnabledToggle')?.checked || false,
                    hub_channel_id: document.getElementById('tempVoiceHubSelect')?.value || null,
                    category_id: document.getElementById('tempVoiceCategorySelect')?.value || null,
                    default_name: document.getElementById('tempVoiceNameInput')?.value || "🔊 {user}'s Room",
                    user_limit: parseInt(document.getElementById('tempVoiceLimitInput')?.value || 0),
                    vc_role_enabled: document.getElementById('tempVoiceRoleEnabledToggle')?.checked || false,
                    vc_role_id: document.getElementById('tempVoiceRoleSelect')?.value || null
                };















                const resp = await fetch(`/api/guild/${currentGuildId}/temp-voice`, {







                    method: 'POST',







                    headers: { 'Content-Type': 'application/json' },







                    body: JSON.stringify(payload)







                });







                const res = await resp.json();







                if (res.success) {







                    showToast('✅ Voice Hub settings saved successfully!');







                } else {







                    showToast(`❌ Error: ${res.error || 'Failed to save settings'}`);







                }







            } catch (err) {







                showToast('❌ Network error saving Voice Hub settings');







            } finally {







                saveBtn.disabled = false;







            }







        });







    }















    const autoHubBtn = document.getElementById('tempVoiceAutoHubBtn');







    if (autoHubBtn) {







        autoHubBtn.addEventListener('click', async () => {







            if (!currentGuildId) return showToast('⚠️ Select a server first!');







            autoHubBtn.disabled = true;







            autoHubBtn.innerHTML = 'Creating...';







            try {







                const resp = await fetch(`/api/guild/${currentGuildId}/temp-voice/autohub`, {







                    method: 'POST',







                    headers: { 'Content-Type': 'application/json' }







                });







                const res = await resp.json();







                if (res.success) {







                    showToast(`✨ ${res.message || 'Auto-created Voice Hub!'}`);







                    await loadTempVoiceSettings();







                } else {







                    showToast(`❌ Error: ${res.error || 'Auto-setup failed'}`);







                }







            } catch (err) {







                showToast('❌ Network error during auto-setup');







            } finally {







                autoHubBtn.disabled = false;







                autoHubBtn.innerHTML = `







                    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 2v20M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"/></svg>







                    Auto-Create Hub Channel &amp; Category







                `;







            }







        });







    }















    const refreshRoomsBtn = document.getElementById('refreshTempVoiceRoomsBtn');







    if (refreshRoomsBtn) {







        refreshRoomsBtn.addEventListener('click', async () => {







            await loadTempVoiceSettings();







            showToast('🔄 Refreshed active voice rooms');







        });







    }







}















// ───────────────────── Server Backups & Disaster Recovery ─────────────────────















let currentBackups = [];







let activeRestoreBackupId = null;















async function loadBackups() {







    if (!currentGuildId) return;







    try {







        const resp = await fetch(`/api/guild/${currentGuildId}/backups?t=${Date.now()}`);







        const data = await resp.json();







        if (data.success) {







            currentBackups = data.backups || [];







            renderBackups(currentBackups);
            if (typeof loadAutoBackupConfig === 'function') loadAutoBackupConfig();







        } else {







            showToast(`❌ Error: ${data.error || 'Failed to fetch backups'}`);







        }







    } catch (err) {







        showToast('❌ Network error loading server backups');







    }







}















function renderBackups(backups) {







    const listCont = document.getElementById('backupListContainer');







    const statCount = document.getElementById('backupStatCount');







    const statLatest = document.getElementById('backupStatLatest');















    if (statCount) statCount.textContent = backups.length;







    if (statLatest) {







        statLatest.textContent = backups.length > 0 ? (backups[0].created_at_formatted || 'Recently') : 'None saved yet';







    }















    if (!listCont) return;















    if (!backups || backups.length === 0) {







        listCont.innerHTML = `







            <div class="whitelist-empty" style="padding: 36px 20px; text-align: center;">







                <div style="font-size: 32px; margin-bottom: 10px;">💾</div>







                <div style="font-weight: 700; font-size: 15px; color: #fff; margin-bottom: 4px;">No Snapshots Saved Yet</div>







                <div style="font-size: 13px; color: var(--text-muted); max-width: 400px; margin: 0 auto 16px;">







                    Take a snapshot right now to save your roles, channels, and permission overwrites.







                </div>







            </div>







        `;







        return;







    }















    listCont.innerHTML = '';







    const grid = document.createElement('div');







    grid.style.display = 'grid';







    grid.style.gridTemplateColumns = 'repeat(auto-fill, minmax(320px, 1fr))';







    grid.style.gap = '16px';















    backups.forEach(b => {







        const item = document.createElement('div');







        item.className = 'card';







        item.style.margin = '0';







        item.style.padding = '18px';







        item.style.background = 'rgba(255, 255, 255, 0.03)';







        item.style.border = '1px solid var(--border-color)';







        item.style.borderRadius = '14px';







        item.style.display = 'flex';







        item.style.flexDirection = 'column';







        item.style.justifyContent = 'space-between';















        const createdTime = b.updated_at_formatted || b.created_at_formatted || b.created_at || 'Recently';







        const isUpdated = Boolean(b.updated_at);















        item.innerHTML = `







            <div>







                <div style="display: flex; justify-content: space-between; align-items: flex-start; gap: 10px; margin-bottom: 10px;">







                    <div>







                        <div style="font-size: 15px; font-weight: 700; color: #fff;">${escapeHtml(b.name || 'Server Snapshot')}</div>







                        <div style="font-size: 11px; color: var(--text-muted); margin-top: 2px;">







                            ${escapeHtml(createdTime)} • <span style="font-family: monospace; color: #5865F2;">${escapeHtml(b.id)}</span>







                        </div>







                    </div>







                    <span style="font-size: 11px; padding: 2px 8px; border-radius: 6px; background: ${isUpdated ? 'rgba(16, 185, 129, 0.15)' : 'rgba(88, 101, 242, 0.15)'}; color: ${isUpdated ? '#10B981' : '#5865F2'}; font-weight: 600;">







                        ${isUpdated ? 'Updated' : 'Snapshot'}







                    </span>







                </div>















                <div style="display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 16px;">







                    <span style="font-size: 11px; padding: 4px 10px; border-radius: 8px; background: rgba(255,255,255,0.05); color: #E0E7FF;">







                        👑 <strong>${b.roles_count || 0}</strong> Roles







                    </span>







                    <span style="font-size: 11px; padding: 4px 10px; border-radius: 8px; background: rgba(255,255,255,0.05); color: #E0E7FF;">







                        📁 <strong>${b.categories_count || 0}</strong> Categories







                    </span>







                    <span style="font-size: 11px; padding: 4px 10px; border-radius: 8px; background: rgba(255,255,255,0.05); color: #E0E7FF;">







                        💬 <strong>${b.channels_count || 0}</strong> Channels







                    </span>







                </div>















                <div style="font-size: 11px; color: var(--text-muted); margin-bottom: 16px;">







                    👤 Saved by: <span style="color: var(--text-secondary);">${escapeHtml(b.updated_by || b.created_by || 'Admin')}</span>







                </div>







            </div>















            <div style="display: flex; gap: 8px; border-top: 1px solid rgba(255,255,255,0.06); padding-top: 14px;">







                <button class="btn btn-secondary btn-update-snapshot" style="padding: 7px 12px; font-size: 12px;" type="button" data-id="${escapeHtml(b.id)}" title="Update this snapshot with current server channels & roles">







                    🔄 Update







                </button>







                <button class="btn btn-danger btn-restore-snapshot" style="flex: 1; padding: 7px 12px; font-size: 12px;" type="button" data-id="${escapeHtml(b.id)}" data-name="${escapeHtml(b.name)}">







                    🚨 Restore







                </button>







                <button class="btn btn-secondary btn-delete-snapshot" style="padding: 7px 12px; font-size: 12px;" type="button" data-id="${escapeHtml(b.id)}" title="Delete snapshot">







                    🗑️







                </button>







            </div>







        `;















        item.querySelector('.btn-update-snapshot').addEventListener('click', () => {







            updateBackup(b.id, b.name);







        });















        item.querySelector('.btn-restore-snapshot').addEventListener('click', () => {







            openRestoreModal(b.id, b.name);







        });















        item.querySelector('.btn-delete-snapshot').addEventListener('click', () => {







            deleteBackup(b.id);







        });















        grid.appendChild(item);







    });















    listCont.appendChild(grid);







}















async function createBackup() {







    if (!currentGuildId) return showToast('⚠️ Select a server first!');







    const name = prompt("Enter a label for this server snapshot (optional):", "");







    if (name === null) return;















    const btn = document.getElementById('backupCreateBtn');







    const textSpan = document.getElementById('backupCreateBtnText');







    const originalText = textSpan ? textSpan.textContent : 'Create Live Backup';















    if (btn) btn.disabled = true;







    if (textSpan) {







        textSpan.innerHTML = '<span class="spinner" style="display:inline-block; width:12px; height:12px; border:2px solid #fff; border-top-color:transparent; border-radius:50%; animation:spin 0.6s linear infinite; margin-right:6px; vertical-align:middle;"></span> Capturing Snapshot...';







    }















    try {







        const resp = await fetch(`/api/guild/${currentGuildId}/backups/create`, {







            method: 'POST',







            headers: { 'Content-Type': 'application/json' },







            body: JSON.stringify({ name: name })







        });







        const data = await resp.json();







        if (data.success) {







            showToast('💾 Live server snapshot created successfully!');







            await loadBackups();







        } else {







            showToast(`❌ Error: ${data.error || 'Failed to create backup'}`);







        }







    } catch (err) {







        showToast('❌ Network error capturing snapshot');







    } finally {







        if (btn) btn.disabled = false;







        if (textSpan) textSpan.textContent = originalText;







    }







}















async function updateBackup(backupId, currentName) {







    if (!currentGuildId || !backupId) return;







    const confirmUpdate = confirm(`Overwrite snapshot '${currentName || backupId}' with the CURRENT server structure (roles, channels, permissions)?`);







    if (!confirmUpdate) return;















    const newName = prompt("Enter updated name for this snapshot (leave empty to keep current name):", currentName || "");







    if (newName === null) return;















    try {







        const resp = await fetch(`/api/guild/${currentGuildId}/backups/update`, {







            method: 'POST',







            headers: { 'Content-Type': 'application/json' },







            body: JSON.stringify({ backup_id: backupId, name: newName.trim() })







        });







        const data = await resp.json();







        if (data.success) {







            showToast('🔄 Snapshot updated in-place with current server structure!');







            await loadBackups();







        } else {







            showToast(`❌ Error: ${data.error || 'Failed to update snapshot'}`);







        }







    } catch (err) {







        showToast('❌ Network error updating snapshot');







    }







}















async function openRestoreModal(backupId, backupName) {







    activeRestoreBackupId = backupId;







    const modal = document.getElementById('backupRestoreModal');







    const nameEl = document.getElementById('modalBackupNameText');







    const idEl = document.getElementById('modalBackupIdText');







    const auditBadge = document.getElementById('modalAuditBadge');







    const auditDetails = document.getElementById('modalAuditDetails');







    const cleanBox = document.getElementById('modalCleanUnauthorizedContainer');







    const cleanCheckbox = document.getElementById('modalCleanUnauthorized');







    const cleanDesc = document.getElementById('modalCleanUnauthorizedDesc');















    if (nameEl) nameEl.textContent = backupName || backupId;







    if (idEl) idEl.textContent = `Snapshot ID: ${backupId}`;







    if (cleanCheckbox) cleanCheckbox.checked = false;







    if (cleanBox) cleanBox.style.display = 'none';















    if (auditBadge) {







        auditBadge.textContent = "Analyzing...";







        auditBadge.style.background = "rgba(88,101,242,0.15)";







        auditBadge.style.color = "#5865F2";







    }







    if (auditDetails) {







        auditDetails.innerHTML = "Checking whether channels or roles were deleted or if server is in sync...";







    }















    if (modal) modal.style.display = 'flex';















    // Fetch live audit from bot







    try {







        const resp = await fetch(`/api/guild/${currentGuildId}/backups/${backupId}/audit?t=${Date.now()}`);







        const data = await resp.json();







        if (data.success && data.audit) {







            const audit = data.audit;







            if (audit.is_in_sync) {







                if (auditBadge) {







                    auditBadge.textContent = "✅ Server Intact";







                    auditBadge.style.background = "rgba(16,185,129,0.15)";







                    auditBadge.style.color = "#10B981";







                }







                if (auditDetails) {







                    auditDetails.innerHTML = `<strong>Safe to restore:</strong> All ${audit.total_snapshot_channels} channels and ${audit.total_snapshot_roles} roles already exist. Restoring will synchronize permissions <em>without creating duplicate channels or roles</em>.`;







                }







            } else {







                if (auditBadge) {







                    auditBadge.textContent = "🚨 Disaster Damage";







                    auditBadge.style.background = "rgba(239,68,68,0.15)";







                    auditBadge.style.color = "#EF4444";







                }







                if (auditDetails) {







                    auditDetails.innerHTML = `<strong>Missing items detected:</strong> ${audit.missing_channels_count} channels, ${audit.missing_roles_count} roles, and ${audit.missing_categories_count} categories will be reconstructed.`;







                }







            }















            if (audit.unauthorized_channels_count > 0 && cleanBox) {







                cleanBox.style.display = 'block';







                if (cleanDesc) {







                    cleanDesc.textContent = `Found ${audit.unauthorized_channels_count} rogue/spam channel(s) created after this snapshot. Enable this to purge them.`;







                }







            }







        }







    } catch (e) {







        if (auditDetails) auditDetails.textContent = "Pre-check analysis could not be completed, proceeding with standard safe restore.";







    }







}















function closeRestoreModal() {







    const modal = document.getElementById('backupRestoreModal');







    if (modal) modal.style.display = 'none';







    activeRestoreBackupId = null;







}















async function confirmRestoreBackup() {







    if (!currentGuildId || !activeRestoreBackupId) return;















    const confirmBtn = document.getElementById('modalRestoreConfirmBtn');







    const btnText = document.getElementById('modalRestoreBtnText');







    const origText = btnText ? btnText.textContent : 'Confirm Safe Restore';







    const cleanUnauthorized = Boolean(document.getElementById('modalCleanUnauthorized')?.checked);















    if (confirmBtn) confirmBtn.disabled = true;







    if (btnText) {







        btnText.innerHTML = '<span class="spinner" style="display:inline-block; width:12px; height:12px; border:2px solid #fff; border-top-color:transparent; border-radius:50%; animation:spin 0.6s linear infinite; margin-right:6px; vertical-align:middle;"></span> Restoring Server...';







    }















    try {







        const resp = await fetch(`/api/guild/${currentGuildId}/backups/restore`, {







            method: 'POST',







            headers: { 'Content-Type': 'application/json' },







            body: JSON.stringify({







                backup_id: activeRestoreBackupId,







                clean_unauthorized: cleanUnauthorized







            })







        });







        const data = await resp.json();







        if (data.success) {







            closeRestoreModal();







            const sm = data.summary || {};







            const createdCh = sm.created_channels || 0;







            const createdRo = sm.created_roles || 0;







            const purged = sm.deleted_unauthorized_channels || 0;







            







            let msg = '✅ Server restoration finished!';







            if (sm.was_in_sync && createdCh === 0 && createdRo === 0) {







                msg = '✅ Server in-sync! Permissions & settings synchronized without duplicates.';







            } else {







                msg = `✅ Restored! (${createdCh} channels created, ${createdRo} roles created${purged ? `, ${purged} spam channels purged` : ''})`;







            }







            showToast(msg);







            await loadCoreData();







            await loadBackups();







        } else {







            showToast(`❌ Restoration failed: ${data.error || 'Unknown error'}`);







        }







    } catch (err) {







        showToast('❌ Network error during server restoration');







    } finally {







        if (confirmBtn) confirmBtn.disabled = false;







        if (btnText) btnText.textContent = origText;







    }







}















async function deleteBackup(backupId) {







    if (!currentGuildId || !backupId) return;







    if (!confirm(`Are you sure you want to delete backup snapshot '${backupId}'? This cannot be undone.`)) return;















    try {







        const resp = await fetch(`/api/guild/${currentGuildId}/backups/delete`, {







            method: 'POST',







            headers: { 'Content-Type': 'application/json' },







            body: JSON.stringify({ backup_id: backupId })







        });







        const data = await resp.json();







        if (data.success) {







            showToast('🗑️ Backup snapshot deleted.');







            await loadBackups();







        } else {







            showToast(`❌ Error: ${data.error || 'Failed to delete'}`);







        }







    } catch (err) {







        showToast('❌ Network error deleting backup');







    }







}















function setupBackupEvents() {
    // Automated Backup Routine Handling
    window.loadAutoBackupConfig = async function() {
        if (!currentGuildId) return;
        try {
            const resp = await fetch(`/api/guild/${currentGuildId}/backups/config?t=${Date.now()}`);
            const data = await resp.json();
            if (data.success && data.config) {
                const toggle = document.getElementById('autoBackupToggle');
                const select = document.getElementById('autoBackupIntervalSelect');
                const pill = document.getElementById('autoBackupStatusPill');
                if (toggle) toggle.checked = data.config.auto_backup_enabled !== false;
                if (select) select.value = data.config.interval_hours || 24;
                if (pill) {
                    const en = toggle ? toggle.checked : true;
                    pill.textContent = en ? "Active" : "Disabled";
                    pill.className = en ? "status-pill active" : "status-pill";
                }
            }
        } catch (e) {
            console.error("loadAutoBackupConfig error:", e);
        }
    };

    const saveAutoBackupBtn = document.getElementById('saveAutoBackupConfigBtn');
    if (saveAutoBackupBtn && !saveAutoBackupBtn.dataset.bound) {
        saveAutoBackupBtn.dataset.bound = "true";
        saveAutoBackupBtn.addEventListener('click', async () => {
            if (!currentGuildId) return;
            const toggle = document.getElementById('autoBackupToggle');
            const select = document.getElementById('autoBackupIntervalSelect');
            const pill = document.getElementById('autoBackupStatusPill');
            const enabled = toggle ? toggle.checked : true;
            const interval = select ? parseInt(select.value) || 24 : 24;
            
            try {
                const resp = await fetch(`/api/guild/${currentGuildId}/backups/config`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ auto_backup_enabled: enabled, interval_hours: interval })
                });
                const res = await resp.json();
                if (res.success) {
                    if (typeof showToast === 'function') showToast("Auto-backup schedule updated! 💾", "success");
                    if (pill) {
                        pill.textContent = enabled ? "Active" : "Disabled";
                        pill.className = enabled ? "status-pill active" : "status-pill";
                    }
                } else {
                    if (typeof showToast === 'function') showToast("Failed to save schedule.", "error");
                }
            } catch (err) {
                console.error("Save auto-backup error:", err);
            }
        });
    }

    const refreshBtn = document.getElementById('backupRefreshBtn');







    if (refreshBtn) {







        refreshBtn.addEventListener('click', async () => {







            await loadBackups();







            showToast('🔄 Refreshed server snapshots list');







        });







    }















    const createBtn = document.getElementById('backupCreateBtn');







    if (createBtn) {







        createBtn.addEventListener('click', createBackup);







    }















    const cancelBtn = document.getElementById('modalRestoreCancelBtn');







    if (cancelBtn) {







        cancelBtn.addEventListener('click', closeRestoreModal);







    }















    const confirmBtn = document.getElementById('modalRestoreConfirmBtn');







    if (confirmBtn) {







        confirmBtn.addEventListener('click', confirmRestoreBackup);







    }















    const modal = document.getElementById('backupRestoreModal');







    if (modal) {







        modal.addEventListener('click', (e) => {







            if (e.target === modal) closeRestoreModal();







        });







    }







}















// ───────────────────── SPECIAL VIP INVITES & DM ACCESS ─────────────────────







let currentSpecialInvites = [];















function setupSpecialInvitesEvents() {







    const directBtn = document.getElementById('sendDirectDmBtn');







    if (directBtn) directBtn.addEventListener('click', sendDirectDm);















    const inviteBtn = document.getElementById('sendVipInviteBtn');







    if (inviteBtn) inviteBtn.addEventListener('click', sendVipInvite);















    const refreshBtn = document.getElementById('refreshVipListBtn');







    if (refreshBtn) refreshBtn.addEventListener('click', async () => {







        await loadSpecialInvitesData();







        showToast("🔄 VIP Member Directory refreshed.");







    });















    const refreshLlmBtn = document.getElementById('refreshLlmStatsBtn');







    if (refreshLlmBtn) {







        refreshLlmBtn.addEventListener('click', async () => {







            showToast("⚡ Refreshing live LLM API telemetry...");







            await loadLLMTelemetry();







            showToast("✓ LLM telemetry updated!");







        });







    }















    const refreshTopBtn = document.getElementById('refreshVipListTopBtn');







    if (refreshTopBtn) refreshTopBtn.addEventListener('click', async () => {







        await loadSpecialInvitesData();







        showToast("🔄 VIP Member Directory refreshed.");







    });















    // Setup VIP Direct DM and Invite emoji buttons







    ['vipDirectDmEmojiBtn', 'vipInviteEmojiBtn'].forEach(btnId => {







        const btn = document.getElementById(btnId);







        if (btn && !btn.dataset.pickerAttached) {







            btn.dataset.pickerAttached = 'true';







            btn.addEventListener('click', (e) => {







                e.preventDefault();







                e.stopPropagation();







                const targetId = btn.getAttribute('data-target');







                const richEl = document.getElementById(targetId + '_rich');







                if (richEl) {







                    const sel = window.getSelection();







                    if (sel && sel.rangeCount && richEl.contains(sel.anchorNode)) {







                        richEl._savedRange = sel.getRangeAt(0).cloneRange();







                    }







                    openEmojiPicker(btn, (emojiVal) => {







                        if (!emojiVal) return;







                        insertEmojiOrTextIntoRichEditor(richEl, emojiVal);







                    });







                }







            });







        }







    });















    // Initialize Searchable Member Autocomplete







    setupMemberAutocomplete('vipDirectDm');







    setupMemberAutocomplete('vipInvite');







}















function setupMemberAutocomplete(prefix) {







    const searchInput = document.getElementById(`${prefix}SearchInput`);







    const clearBtn = document.getElementById(`${prefix}ClearBtn`);







    const dropdown = document.getElementById(`${prefix}Dropdown`);







    const selectedCard = document.getElementById(`${prefix}SelectedCard`);







    const selectedAvatar = document.getElementById(`${prefix}SelectedAvatar`);







    const selectedName = document.getElementById(`${prefix}SelectedName`);







    const selectedId = document.getElementById(`${prefix}SelectedId`);







    const hiddenUserId = document.getElementById(`${prefix}UserId`);















    if (!searchInput || !dropdown || !hiddenUserId) return;















    function selectMember(member) {







        hiddenUserId.value = member.id;







        searchInput.value = '';







        searchInput.style.display = 'none';







        if (clearBtn) clearBtn.style.display = 'none';







        dropdown.style.display = 'none';















        if (selectedCard) {







            selectedCard.style.display = 'flex';







            if (selectedAvatar) {







                if (member.avatar) {







                    selectedAvatar.innerHTML = `<img src="${member.avatar}" alt="" style="width: 100%; height: 100%; border-radius: 50%; object-fit: cover;">`;







                } else {







                    selectedAvatar.innerHTML = (member.username || 'U').charAt(0).toUpperCase();







                }







            }







            if (selectedName) selectedName.textContent = member.username || member.display_name || `User (${member.id})`;







            if (selectedId) selectedId.textContent = `(${member.id})`;







        }







    }















    function clearSelection() {







        hiddenUserId.value = '';







        searchInput.value = '';







        searchInput.style.display = 'block';







        if (clearBtn) clearBtn.style.display = 'none';







        dropdown.style.display = 'none';







        if (selectedCard) selectedCard.style.display = 'none';







        searchInput.focus();







    }















    if (clearBtn) {







        clearBtn.addEventListener('click', (e) => {







            e.stopPropagation();







            searchInput.value = '';







            clearBtn.style.display = 'none';







            renderDropdown('');







            searchInput.focus();







        });







    }















    if (selectedCard) {







        selectedCard.style.cursor = 'pointer';







        selectedCard.title = 'Click to change selected member';







        selectedCard.addEventListener('click', () => {







            clearSelection();







        });







    }















    function renderDropdown(query) {







        const q = (query || '').toLowerCase().trim();







        dropdown.innerHTML = '';















        const members = Array.isArray(currentGuildMembers) ? currentGuildMembers : [];







        const isSnowflake = /^\d{17,20}$/.test(q);















        let filtered = [];







        if (q) {







            filtered = members.filter(m => {







                const u = (m.username || '').toLowerCase();







                const d = (m.display_name || '').toLowerCase();







                const id = String(m.id || '');







                return u.includes(q) || d.includes(q) || id.includes(q);







            }).slice(0, 30);







        } else {







            filtered = members.slice(0, 20);







        }















        // If query is a snowflake ID not in list, provide manual option







        if (isSnowflake && !filtered.some(m => String(m.id) === q)) {







            const manualItem = document.createElement('div');







            manualItem.style.padding = '10px 14px';







            manualItem.style.cursor = 'pointer';







            manualItem.style.display = 'flex';







            manualItem.style.alignItems = 'center';







            manualItem.style.gap = '10px';







            manualItem.style.borderBottom = '1px solid rgba(255,255,255,0.06)';







            manualItem.style.background = 'rgba(88, 101, 242, 0.15)';







            manualItem.innerHTML = `







                <div style="width: 28px; height: 28px; border-radius: 50%; background: #5865F2; display: flex; align-items: center; justify-content: center; font-size: 13px;">🆔</div>







                <div>







                    <div style="font-weight: 700; font-size: 13px; color: #fff;">Use User ID: ${escapeHtml(q)}</div>







                    <div style="font-size: 11px; color: var(--text-muted);">Direct snowflake ID dispatch</div>







                </div>







            `;







            manualItem.addEventListener('click', () => {







                selectMember({ id: q, username: `User ${q}`, avatar: null });







            });







            dropdown.appendChild(manualItem);







        }















        if (filtered.length === 0 && !isSnowflake) {







            dropdown.innerHTML = `







                <div style="padding: 14px; text-align: center; color: var(--text-muted); font-size: 12px;">







                    ${q ? `No members matching "<strong>${escapeHtml(q)}</strong>"` : 'No members available'}







                </div>







            `;







            dropdown.style.display = 'block';







            return;







        }















        filtered.forEach(m => {







            const item = document.createElement('div');







            item.style.padding = '8px 12px';







            item.style.cursor = 'pointer';







            item.style.display = 'flex';







            item.style.alignItems = 'center';







            item.style.gap = '10px';







            item.style.transition = 'background 0.15s ease';







            item.addEventListener('mouseenter', () => item.style.background = 'rgba(255,255,255,0.08)');







            item.addEventListener('mouseleave', () => item.style.background = 'transparent');















            const avatarHtml = m.avatar 







                ? `<img src="${m.avatar}" alt="" style="width: 26px; height: 26px; border-radius: 50%; object-fit: cover;">`







                : `<div style="width: 26px; height: 26px; border-radius: 50%; background: #5865F2; display: flex; align-items: center; justify-content: center; font-size: 11px; font-weight: 700; color: #fff;">${(m.username || 'U').charAt(0).toUpperCase()}</div>`;















            item.innerHTML = `







                ${avatarHtml}







                <div style="flex: 1; overflow: hidden;">







                    <div style="font-size: 13px; font-weight: 600; color: #fff; white-space: nowrap; text-overflow: ellipsis; overflow: hidden;">







                        ${escapeHtml(m.username)}







                        ${m.display_name && m.display_name !== m.username ? `<span style="font-size: 11px; color: var(--text-muted); font-weight: normal; margin-left: 4px;">(${escapeHtml(m.display_name)})</span>` : ''}







                    </div>







                    <div style="font-size: 11px; color: var(--text-muted); font-family: monospace;">${m.id}</div>







                </div>







            `;







            item.addEventListener('click', () => {







                selectMember(m);







            });







            dropdown.appendChild(item);







        });















        dropdown.style.display = 'block';







    }















    searchInput.addEventListener('input', (e) => {







        const val = e.target.value;







        if (clearBtn) clearBtn.style.display = val ? 'block' : 'none';







        renderDropdown(val);







    });















    searchInput.addEventListener('focus', () => {







        renderDropdown(searchInput.value);







    });















    document.addEventListener('click', (e) => {







        if (!searchInput.contains(e.target) && !dropdown.contains(e.target) && (!clearBtn || !clearBtn.contains(e.target))) {







            dropdown.style.display = 'none';







        }







    });







}















async function loadLLMTelemetry() {







    try {







        const resp = await fetch('/api/llm/telemetry?t=' + Date.now());







        const data = await resp.json();







        if (data.success && data.telemetry) {







            const t = data.telemetry;







            const rl = t.rate_limits || {};







            const remReq = rl.remaining_requests !== undefined ? rl.remaining_requests : 30;







            const limReq = rl.limit_requests || 30;







            const remTok = rl.remaining_tokens !== undefined ? rl.remaining_tokens : 6000;







            const limTok = rl.limit_tokens || 6000;















            const elReq = document.getElementById('llmStatRemainingReq');







            if (elReq) elReq.textContent = `${remReq} / ${limReq} RPM`;















            const elTok = document.getElementById('llmStatRemainingTok');







            if (elTok) elTok.textContent = `${Number(remTok).toLocaleString()} / ${Number(limTok).toLocaleString()} TPM avail`;















            const elTotalTok = document.getElementById('llmStatTotalTokens');







            if (elTotalTok) elTotalTok.textContent = `${Number(t.total_tokens || 0).toLocaleString()} Tokens`;















            const elCost = document.getElementById('llmStatCost');







            if (elCost) {







                const cost = Number(t.estimated_cost_usd || 0);







                elCost.textContent = cost > 0 ? `$${cost.toFixed(4)}` : "$0.00 (Free Tier)";







            }















            const elCalls = document.getElementById('llmTotalCalls');







            if (elCalls) elCalls.textContent = t.total_requests || 0;















            const elSuccess = document.getElementById('llmSuccessCalls');







            if (elSuccess) elSuccess.textContent = t.successful_requests || 0;















            const elRateHits = document.getElementById('llmRateLimitHits');







            if (elRateHits) elRateHits.textContent = t.failed_requests || 0;















            const elProvModel = document.getElementById('llmActiveProviderModel');







            if (elProvModel) {







                elProvModel.textContent = `Provider: ${t.active_provider || 'Groq'} • Model: ${t.last_model_used || 'llama-3.3-70b-versatile'}`;







            }







        }







    } catch (e) {







        console.error("Error loading LLM telemetry:", e);







    }







}















async function loadSpecialInvitesData() {







    if (!currentGuildId) return;







    try {







        const resp = await fetch(`/api/guild/${currentGuildId}/special_invites?t=${Date.now()}`);







        const data = await resp.json();







        currentSpecialInvites = data || [];







        renderSpecialInvites(currentSpecialInvites);







        loadLLMTelemetry();







    } catch (err) {







        showToast("❌ Network error loading VIP invites list");







    }







}















function renderSpecialInvites(invites) {







    const container = document.getElementById('vipInvitesContainer');







    const totalStat = document.getElementById('vipStatTotal');







    const activeStat = document.getElementById('vipStatActive');















    if (totalStat) totalStat.textContent = invites.length;







    const activeCount = invites.filter(i => i.status === 'active').length;







    if (activeStat) activeStat.textContent = activeCount;















    if (!container) return;















    if (!invites || invites.length === 0) {







        container.innerHTML = `







            <div class="whitelist-empty" style="padding: 36px 20px; text-align: center;">







                <div style="font-size: 32px; margin-bottom: 10px;">⭐</div>







                <div style="font-weight: 700; font-size: 15px; color: #fff; margin-bottom: 4px;">No VIP DM Members Yet</div>







                <div style="font-size: 13px; color: var(--text-muted); max-width: 400px; margin: 0 auto;">







                    Select a member above and dispatch their VIP invite to unlock private 1-on-1 chats with Friday!







                </div>







            </div>







        `;







        return;







    }















    const moodBadges = {







        'cheerful': { label: '✨ Cheerful & Radiant', bg: 'rgba(245, 158, 11, 0.15)', color: '#F59E0B' },







        'sassy': { label: '💅 Sassy & Feisty', bg: 'rgba(236, 72, 153, 0.15)', color: '#EC4899' },







        'playful': { label: '😜 Cheeky & Playful', bg: 'rgba(59, 130, 246, 0.15)', color: '#60A5FA' },







        'sleepy': { label: '☕ Cozy & Sleepy', bg: 'rgba(139, 92, 246, 0.15)', color: '#A78BFA' },







        'dramatic': { label: '🎭 Melodramatic', bg: 'rgba(239, 68, 68, 0.15)', color: '#F87171' }







    };















    container.innerHTML = '';







    const grid = document.createElement('div');







    grid.style.display = 'grid';







    grid.style.gridTemplateColumns = 'repeat(auto-fill, minmax(340px, 1fr))';







    grid.style.gap = '16px';















    invites.forEach(inv => {







        const item = document.createElement('div');







        item.className = 'card';







        item.style.margin = '0';







        item.style.padding = '18px';







        item.style.background = 'rgba(255, 255, 255, 0.03)';







        item.style.border = '1px solid var(--border-color)';







        item.style.borderRadius = '14px';







        item.style.display = 'flex';







        item.style.flexDirection = 'column';







        item.style.justifyContent = 'space-between';















        const moodInfo = moodBadges[inv.current_mood] || moodBadges['cheerful'];







        const avatarHtml = inv.avatar







            ? `<img src="${inv.avatar}" alt="" style="width: 40px; height: 40px; border-radius: 50%; object-fit: cover;">`







            : `<div style="width: 40px; height: 40px; border-radius: 50%; background: #5865F2; display: flex; align-items: center; justify-content: center; font-weight: 700; color: #fff;">${(inv.username || 'U').charAt(0).toUpperCase()}</div>`;















        const isActive = inv.status === 'active';







        const nicknameDisplay = inv.custom_nickname ? `<strong>${escapeHtml(inv.custom_nickname)}</strong>` : `<span style="color: var(--text-muted); font-style: italic;">Awaiting user response...</span>`;















        item.innerHTML = `







            <div>







                <div style="display: flex; justify-content: space-between; align-items: flex-start; gap: 12px; margin-bottom: 12px;">







                    <div style="display: flex; align-items: center; gap: 12px;">







                        ${avatarHtml}







                        <div>







                            <div style="font-size: 15px; font-weight: 700; color: #fff;">${escapeHtml(inv.username)}</div>







                            <div style="font-size: 11px; color: var(--text-muted); font-family: monospace;">${inv.user_id}</div>







                        </div>







                    </div>







                    <span style="font-size: 11px; padding: 2px 8px; border-radius: 6px; background: ${isActive ? 'rgba(16, 185, 129, 0.15)' : 'rgba(245, 158, 11, 0.15)'}; color: ${isActive ? '#10B981' : '#F59E0B'}; font-weight: 600;">







                        ${isActive ? 'Active VIP' : 'Onboarding'}







                    </span>







                </div>















                <div style="background: rgba(0,0,0,0.2); border-radius: 8px; padding: 10px; margin-bottom: 14px; font-size: 12px; display: flex; flex-direction: column; gap: 6px;">







                    <div style="display: flex; justify-content: space-between; align-items: center;">







                        <span style="color: var(--text-muted);">Calling Name:</span>







                        <div style="display: flex; align-items: center; gap: 6px;">







                            <span>${nicknameDisplay}</span>







                            <button type="button" class="btn btn-secondary" onclick="editVipNickname('${inv.user_id}', '${escapeHtml(inv.custom_nickname || '')}')" style="font-size: 10px; padding: 1px 6px; border-radius: 4px;" title="Edit Calling Name">✏️</button>







                        </div>







                    </div>







                    <div style="display: flex; justify-content: space-between; align-items: center;">







                        <span style="color: var(--text-muted);">Current Mood:</span>







                        <span style="font-size: 11px; padding: 1px 6px; border-radius: 4px; background: ${moodInfo.bg}; color: ${moodInfo.color}; font-weight: 600;">







                            ${moodInfo.label}







                        </span>







                    </div>







                    ${inv.notes ? `







                    <div style="margin-top: 4px; padding-top: 4px; border-top: 1px solid rgba(255,255,255,0.05); color: var(--text-secondary); font-size: 11px;">







                        💡 <strong>Memory:</strong> ${escapeHtml(inv.notes)}







                    </div>` : ''}







                </div>















                <div style="font-size: 11px; color: var(--text-muted); margin-bottom: 14px;">







                    📅 Granted: ${escapeHtml(inv.invited_at || 'Recently')}







                </div>







            </div>















            <div style="display: flex; gap: 8px; border-top: 1px solid rgba(255,255,255,0.06); padding-top: 12px;">







                <button class="btn btn-secondary btn-action-secondary btn-reset-vip-persona" type="button" data-uid="${inv.user_id}" style="flex: 1; font-size: 12px; padding: 6px 10px;">







                    🔄 Reset Persona







                </button>







                <button class="btn btn-danger btn-revoke-vip" type="button" data-uid="${inv.user_id}" data-name="${escapeHtml(inv.username)}" style="font-size: 12px; padding: 6px 10px;" title="Revoke VIP DM Access">







                    🗑️ Revoke







                </button>







            </div>







        `;















        item.querySelector('.btn-reset-vip-persona').addEventListener('click', () => resetVipPersona(inv.user_id));







        item.querySelector('.btn-revoke-vip').addEventListener('click', () => revokeSpecialInvite(inv.user_id, inv.username));















        grid.appendChild(item);







    });















    container.appendChild(grid);







}















async function sendDirectDm() {







    if (!currentGuildId) return showToast("⚠️ Select a server first!");







    const uidInp = document.getElementById('vipDirectDmUserId');







    const legacyInp = document.getElementById('vipDirectDmUserIdInput');







    const legacySel = document.getElementById('vipDirectDmMemberSelect');







    const userId = (uidInp && uidInp.value.trim()) || (legacyInp && legacyInp.value.trim()) || (legacySel && legacySel.value) || '';















    if (!userId) return showToast("⚠️ Please search & select a target member first!");















    const contentInp = document.getElementById('vipDirectDmContent');







    const richEl = document.getElementById('vipDirectDmContent_rich');







    const msg = (contentInp && contentInp.value.trim()) || (richEl ? richHtmlToRawMarkdown(richEl).trim() : '');







    if (!msg) return showToast("⚠️ Direct message content cannot be empty!");















    const btn = document.getElementById('sendDirectDmBtn');







    const origHtml = btn ? btn.innerHTML : 'Send Direct DM';







    if (btn) {







        btn.disabled = true;







        btn.innerHTML = '<span>⏳</span> Sending DM...';







    }















    try {







        const resp = await fetch(`/api/guild/${currentGuildId}/special_invites/send_dm`, {







            method: 'POST',







            headers: { 'Content-Type': 'application/json' },







            body: JSON.stringify({ user_id: userId, message: msg })







        });







        const data = await resp.json();







        if (data.success) {







            showToast(`✅ ${data.message || 'Direct message sent to user!'}`);







            if (richEl) richEl.innerHTML = '';







            if (contentInp) {







                contentInp.value = '';







                contentInp.dispatchEvent(new Event('input', { bubbles: true }));







            }







        } else {







            showToast(`❌ Error: ${data.error || 'Failed to send DM'}`);







        }







    } catch (e) {







        showToast("❌ Network error sending direct DM");







    } finally {







        if (btn) {







            btn.disabled = false;







            btn.innerHTML = origHtml;







        }







    }







}















async function sendVipInvite() {







    if (!currentGuildId) return showToast("⚠️ Select a server first!");







    const uidInp = document.getElementById('vipInviteUserId');







    const legacyInp = document.getElementById('vipInviteUserIdInput');







    const legacySel = document.getElementById('vipInviteMemberSelect');







    const userId = (uidInp && uidInp.value.trim()) || (legacyInp && legacyInp.value.trim()) || (legacySel && legacySel.value) || '';















    if (!userId) return showToast("⚠️ Please search & select a target member first!");















    const contentInp = document.getElementById('vipInviteMsgContent');







    const richEl = document.getElementById('vipInviteMsgContent_rich');







    const msg = (contentInp && contentInp.value.trim()) || (richEl ? richHtmlToRawMarkdown(richEl).trim() : '');















    const btn = document.getElementById('sendVipInviteBtn');







    const origHtml = btn ? btn.innerHTML : 'Send VIP Invite';







    if (btn) {







        btn.disabled = true;







        btn.innerHTML = '<span>⏳</span> Dispatching VIP Invite...';







    }















    try {







        const resp = await fetch(`/api/guild/${currentGuildId}/special_invites/invite`, {







            method: 'POST',







            headers: { 'Content-Type': 'application/json' },







            body: JSON.stringify({ user_id: userId, invite_message: msg })







        });







        const data = await resp.json();







        if (data.success) {







            showToast(`🚀 ${data.message || 'VIP Invite sent and access granted!'}`);







            await loadSpecialInvitesData();







        } else {







            showToast(`❌ Error: ${data.error || 'Failed to send invite'}`);







        }







    } catch (e) {







        showToast("❌ Network error sending VIP invite");







    } finally {







        if (btn) {







            btn.disabled = false;







            btn.innerHTML = origHtml;







        }







    }







}















async function revokeSpecialInvite(userId, username) {







    if (!currentGuildId || !userId) return;







    if (!confirm(`Are you sure you want to revoke VIP DM access for ${username || userId}? Friday will no longer respond to their private DMs.`)) return;















    try {







        const resp = await fetch(`/api/guild/${currentGuildId}/special_invites/revoke`, {







            method: 'POST',







            headers: { 'Content-Type': 'application/json' },







            body: JSON.stringify({ user_id: userId })







        });







        const data = await resp.json();







        if (data.success) {







            showToast(`🗑️ Revoked VIP DM access for ${username || userId}`);







            await loadSpecialInvitesData();







        } else {







            showToast(`❌ Error: ${data.error || 'Failed to revoke'}`);







        }







    } catch (e) {







        showToast("❌ Network error revoking VIP access");







    }







}















async function editVipNickname(userId, currentNick) {







    if (!currentGuildId || !userId) return;







    const newNick = prompt("Enter preferred calling name for Friday's private DMs:", currentNick || "");







    if (newNick === null) return;







    try {







        const resp = await fetch(`/api/guild/${currentGuildId}/special_invites/update_nickname`, {







            method: 'POST',







            headers: { 'Content-Type': 'application/json' },







            body: JSON.stringify({ user_id: userId, nickname: newNick })







        });







        const data = await resp.json();







        if (data.success) {







            showToast(`✅ Calling name updated to "${data.nickname}"!`);







            await loadSpecialInvitesData();







        } else {







            showToast(`❌ Error: ${data.error || 'Failed to update'}`);







        }







    } catch (e) {







        showToast("❌ Network error updating nickname");







    }







}















async function resetVipPersona(userId) {







    if (!currentGuildId || !userId) return;







    if (!confirm("Reset Friday's DM persona for this user? She will ask them their preferred name again on their next message.")) return;















    try {







        const resp = await fetch(`/api/guild/${currentGuildId}/special_invites/reset_persona`, {







            method: 'POST',







            headers: { 'Content-Type': 'application/json' },







            body: JSON.stringify({ user_id: userId })







        });







        const data = await resp.json();







        if (data.success) {







            showToast("🔄 VIP Persona reset successfully!");







            await loadSpecialInvitesData();







        } else {







            showToast(`❌ Error: ${data.error || 'Failed to reset'}`);







        }







    } catch (e) {







        showToast("❌ Network error resetting persona");







    }







}















































// ───────────────────── MODULE: GIVEAWAYS STUDIO & HUB ─────────────────────















let gwCountdownInterval = null;















function setGwDuration(val) {







    const input = document.getElementById('gwDurationInput');







    if (input) {







        input.value = val;







        updateGwPreview();







    }







}















function insertGwVar(targetOrVal, maybeVal) {
    let targetId = 'gwDescInput';
    let val = targetOrVal;
    if (maybeVal !== undefined) {
        targetId = targetOrVal;
        val = maybeVal;
    }
    const input = document.getElementById(targetId);
    const richEl = document.getElementById(targetId + '_rich');
    if (richEl) {
        insertEmojiOrTextIntoRichEditor(richEl, val);
        updateGwPreview();
        updateGwWinnerPreview();
        return;
    }
    if (input) {
        const start = input.selectionStart ?? input.value.length;
        const end = input.selectionEnd ?? input.value.length;
        const text = input.value;
        input.value = text.substring(0, start) + val + text.substring(end);
        input.selectionStart = input.selectionEnd = start + val.length;
        input.focus();
        updateGwPreview();
        updateGwWinnerPreview();
    }
}















let currentGwAnnouncementMode = 'winner';















function updateGwWinnerPreview() {







    const simAvatar = document.getElementById('gwWinnerSimAvatar');







    if (simAvatar && currentBotAvatar) {







        simAvatar.src = currentBotAvatar;







    }















    const simTitle = document.getElementById('gwWinnerSimTitle');







    const simBody = document.getElementById('gwWinnerSimBody');







    const simPing = document.getElementById('gwWinnerSimPing');















    const emojiPrize = (document.getElementById('gwEmojiPrize')?.value.trim()) || "🎁";







    const emojiHost = (document.getElementById('gwEmojiHost')?.value.trim()) || "👑";







    const emojiWinners = (document.getElementById('gwEmojiWinners')?.value.trim()) || "🏆";







    const emojiEntries = (document.getElementById('gwEmojiEntries')?.value.trim()) || "🎟️";















    const simPrizeIcon = document.getElementById('gwWinnerSimPrizeIcon');







    const simHostIcon = document.getElementById('gwWinnerSimHostIcon');







    const simEntriesIcon = document.getElementById('gwWinnerSimEntriesIcon');







    const simHostLabel = document.getElementById('gwWinnerSimHostLabel');







    const simEntriesLabel = document.getElementById('gwWinnerSimEntriesLabel');















    if (simPrizeIcon) simPrizeIcon.innerHTML = renderDiscordMarkdown(emojiPrize);















    if (currentGwAnnouncementMode === 'winner') {
        const titleVal = document.getElementById('gwWinnerTitle')?.value || '🎉 GIVEAWAY CONCLUDED! 🎉';
        const msgVal = document.getElementById('gwWinnerMessage')?.value || '> 🎊 Congratulations {winners}! You won **{prize}**! 🎁\n\n👑 **Hosted by:** {host}\n🎟️ **Entries:** {entries}\n🔗 **Jump to Giveaway:** {link}';
        const pingVal = (document.getElementById('gwWinnerPing')?.value.trim()) || '🎉 **Congratulations** {winners}! You won **{prize}**! {emoji_prize}';

        if (simTitle) simTitle.innerHTML = renderDiscordMarkdown(titleVal);
        if (simBody) simBody.innerHTML = renderDiscordMarkdown(msgVal);
        const pingText = pingVal.replace(/{emoji_prize}/g, emojiPrize);
        if (simPing) simPing.innerHTML = renderDiscordMarkdown(pingText);
        if (simPrizeIcon) simPrizeIcon.innerHTML = renderDiscordMarkdown(emojiPrize);
        if (simHostIcon) simHostIcon.innerHTML = renderDiscordMarkdown(emojiHost);
        if (simHostLabel) simHostLabel.textContent = 'Hosted by:';
        if (simEntriesIcon) simEntriesIcon.innerHTML = renderDiscordMarkdown(emojiEntries);
        if (simEntriesLabel) simEntriesLabel.textContent = 'Entries:';
    } else if (currentGwAnnouncementMode === 'reroll') {
        const titleVal = document.getElementById('gwRerollTitle')?.value || '🎲 GIVEAWAY REROLLED! 🎲';
        const msgVal = document.getElementById('gwRerollMessage')?.value || '> 🥳 New winner selected! Congratulations {winners}! You won **{prize}**! 🎁\n\n🔗 **Jump to Giveaway:** {link}';
        const pingVal = (document.getElementById('gwRerollPing')?.value.trim()) || '🎲 **Giveaway Rerolled!** Congratulations {winners}!';

        if (simTitle) simTitle.innerHTML = renderDiscordMarkdown(titleVal);
        if (simBody) simBody.innerHTML = renderDiscordMarkdown(msgVal);
        if (simPing) simPing.innerHTML = renderDiscordMarkdown(pingVal);
        if (simPrizeIcon) simPrizeIcon.innerHTML = renderDiscordMarkdown(emojiPrize);
        if (simHostIcon) simHostIcon.innerHTML = renderDiscordMarkdown(emojiWinners);
        if (simHostLabel) simHostLabel.textContent = 'Rerolled By:';
        if (simEntriesIcon) simEntriesIcon.innerHTML = renderDiscordMarkdown(emojiWinners);
        if (simEntriesLabel) simEntriesLabel.textContent = 'New Winner(s):';
    } else if (currentGwAnnouncementMode === 'participants') {
        const emojiParts = (document.getElementById('gwEmojiParticipants')?.value.trim()) || "👥";
        const headerVal = document.getElementById('gwParticipantsHeader')?.value || '{emoji} **Participants for {prize} ({count}):**';
        const formattedHdr = headerVal
            .replace(/{emoji}/g, emojiParts)
            .replace(/{prize}/g, '1 Month Discord Nitro Classic')
            .replace(/{count}/g, '3')
            .replace(/{total}/g, '3')
            .replace(/{server}/g, window.currentGuildName || 'Our Server');
        const sampleBody = `${formattedHdr}\n1. @Alex\n2. @Mayuresh.exe\n3. @Member`;

        if (simTitle) simTitle.innerHTML = '<span style="display:inline-flex;align-items:center;gap:6px;">🔒 Ephemeral Participant List</span>';
        if (simBody) simBody.innerHTML = renderDiscordMarkdown(sampleBody);
        if (simPing) simPing.innerHTML = '<span style="font-size:11px;color:#949ba4;background:rgba(255,255,255,0.05);padding:2px 8px;border-radius:4px;">🔒 Only visible to you • Friday Ephemeral Protocol</span>';
        if (simPrizeIcon) simPrizeIcon.innerHTML = renderDiscordMarkdown(emojiParts);
        if (simHostIcon) simHostIcon.innerHTML = renderDiscordMarkdown(emojiHost);
        if (simHostLabel) simHostLabel.textContent = 'Requested:';
        if (simEntriesIcon) simEntriesIcon.innerHTML = renderDiscordMarkdown(emojiParts);
        if (simEntriesLabel) simEntriesLabel.textContent = 'List Mode:';
    } else if (currentGwAnnouncementMode === 'logs') {
        const titleVal = document.getElementById('gwLogConcludedTitle')?.value || '📜 Giveaway Concluded';
        const msgVal = document.getElementById('gwLogConcludedMessage')?.value || '**Prize:** 1 Month Discord Nitro Classic\n**Winners (1):** @Alex\n**Total Entries:** 42\n**Channel:** #giveaway\n**Sponsored by:** @Mayuresh.exe';
        const formattedLog = msgVal
            .replace(/{prize}/g, '1 Month Discord Nitro Classic')
            .replace(/{winners}/g, '@Alex')
            .replace(/{winner_count}/g, '1')
            .replace(/{entries}/g, '42')
            .replace(/{channel}/g, '#giveaway')
            .replace(/{host}/g, '@Mayuresh.exe')
            .replace(/{server}/g, window.currentGuildName || 'Our Server');
        if (simTitle) simTitle.innerHTML = renderDiscordMarkdown(titleVal);
        if (simBody) simBody.innerHTML = renderDiscordMarkdown(formattedLog);
        if (simPing) simPing.innerHTML = '<span style="font-size:11px;color:#facc15;background:rgba(245,158,11,0.15);padding:2px 8px;border-radius:4px;">📜 In-Server Audit Trail • Delivered to #giveaway-logs</span>';
        if (simPrizeIcon) simPrizeIcon.innerHTML = renderDiscordMarkdown('📜');
        if (simHostIcon) simHostIcon.innerHTML = renderDiscordMarkdown(emojiHost);
        if (simHostLabel) simHostLabel.textContent = 'Audited:';
        if (simEntriesIcon) simEntriesIcon.innerHTML = renderDiscordMarkdown(emojiWinners);
        if (simEntriesLabel) simEntriesLabel.textContent = 'Status:';
    } else if (currentGwAnnouncementMode === 'requests') {
        const titleVal = document.getElementById('gwReqApprovalTitle')?.value || '📝 New Member Giveaway Request';
        const msgVal = document.getElementById('gwReqApprovalMessage')?.value || 'A member has requested to host a giveaway!\n\n**Prize:** 1 Month Discord Nitro Classic\n**Sponsor:** @Mayuresh.exe\n**Duration:** 1h\n**Winners:** 1\n**Description:** Community reward';
        const formattedReq = msgVal
            .replace(/{prize}/g, '1 Month Discord Nitro Classic')
            .replace(/{user}/g, '@Mayuresh.exe')
            .replace(/{sponsor}/g, '@Mayuresh.exe')
            .replace(/{duration}/g, '1h')
            .replace(/{winners}/g, '1')
            .replace(/{description}/g, 'Community reward')
            .replace(/{server}/g, window.currentGuildName || 'Our Server');
        if (simTitle) simTitle.innerHTML = renderDiscordMarkdown(titleVal);
        if (simBody) simBody.innerHTML = renderDiscordMarkdown(formattedReq);
        if (simPing) simPing.innerHTML = '<span style="font-size:11px;color:#60a5fa;background:rgba(59,130,246,0.15);padding:2px 8px;border-radius:4px;">🛡️ Staff Review Queue • Delivered to #giveaway-approvals</span>';
        if (simPrizeIcon) simPrizeIcon.innerHTML = renderDiscordMarkdown('📝');
        if (simHostIcon) simHostIcon.innerHTML = renderDiscordMarkdown(emojiHost);
        if (simHostLabel) simHostLabel.textContent = 'Requester:';
        if (simEntriesIcon) simEntriesIcon.innerHTML = renderDiscordMarkdown('⚖️');
        if (simEntriesLabel) simEntriesLabel.textContent = 'Action:';
    }
}















function setGwEmojiVisual(id, val) {







    val = (val || '').trim();







    if (!val) {







        const defaults = {







            'gwEmojiHeader': '🎉',
            'gwEmojiPrize': '🎁',
            'gwEmojiParticipants': '👥',







            'gwEmojiHost': '👑',







            'gwEmojiWinners': '🏆',







            'gwEmojiEntries': '🎟️',







            'gwEmojiEnds': '⏳',







            'gwEmojiEnded': '🔒',
            'gwEmojiBullet': '•'







        };







        val = defaults[id] || '🎁';







    }















    const input = document.getElementById(id);







    if (input) input.value = val;















    const preview = document.getElementById(id + 'Preview');







    const imgEl = document.getElementById(id + 'Img');







    const textEl = document.getElementById(id + 'Text');















    const renderedLarge = renderEmojiHtmlOrChar(val, 28);







    const renderedSmall = renderEmojiHtmlOrChar(val, 22);















    if (preview) preview.innerHTML = renderedLarge;







    if (imgEl) imgEl.innerHTML = renderedSmall;















    const labels = {







        'gwEmojiHeader': 'Header Announcement Icon',
        'gwEmojiPrize': 'Prize & Button Icon',
        'gwEmojiParticipants': 'Participants Button Icon',







        'gwEmojiHost': 'Host / Sponsor Icon',







        'gwEmojiWinners': 'Winners Icon',







        'gwEmojiEntries': 'Entries Icon',







        'gwEmojiEnds': 'Countdown / Ends Icon',







        'gwEmojiEnded': 'Concluded Lock Icon',
        'gwEmojiBullet': 'Bullet Point / List Logo'







    };















    if (textEl) {







        textEl.textContent = labels[id] || 'Custom Icon';







    }







    updateGwPreview();







    updateGwWinnerPreview();







}















// ───────────────────── Searchable Giveaway Host Picker (Direct Search Box) ─────────────────────

function renderGwHostOptions(query = '') {

    const listEl = document.getElementById('gwHostList');

    if (!listEl) return;

    listEl.innerHTML = '';



    const currentVal = document.getElementById('gwHostSelect')?.value || '';

    const q = (query || '').trim().toLowerCase();



    // 1. Default Option: Server Staff (👑)

    if (!q || 'server staff default'.includes(q)) {

        const staffItem = document.createElement('div');

        staffItem.className = 'gw-host-item' + (!currentVal ? ' selected' : '');

        staffItem.innerHTML = `

            <span class="gw-host-icon-slot">👑</span>

            <div style="display: flex; flex-direction: column;">

                <span style="font-weight: 600; color: #ffffff;">Server Staff (Default)</span>

                <span style="font-size: 11px; color: var(--text-muted);">Default sponsor for server giveaways</span>

            </div>

        `;

        staffItem.addEventListener('click', (e) => {

            e.stopPropagation();

            setGwHostSelection('', 'Server Staff (Default)', null);

        });

        listEl.appendChild(staffItem);

    }



    // 2. Filter Guild Members

    const members = (typeof currentGuildMembers !== 'undefined' && Array.isArray(currentGuildMembers))

        ? currentGuildMembers

        : [];



    let matchCount = 0;

    members.forEach(m => {

        const displayName = m.global_name ? `${m.global_name} (@${m.username})` : `@${m.username}`;

        const searchTarget = `${m.username} ${m.global_name || ''} ${m.id}`.toLowerCase();



        if (q && !searchTarget.includes(q)) return;



        matchCount++;

        const item = document.createElement('div');

        const isSelected = currentVal === String(m.id);

        item.className = 'gw-host-item' + (isSelected ? ' selected' : '');



        let avatarUrl = m.avatar;

        if (!avatarUrl && m.id) {

            try {

                const disc = (BigInt(m.id) >> 22n) % 6n;

                avatarUrl = `https://cdn.discordapp.com/embed/avatars/${disc}.png`;

            } catch (err) {

                avatarUrl = 'https://cdn.discordapp.com/embed/avatars/0.png';

            }

        }

        if (!avatarUrl) avatarUrl = 'https://cdn.discordapp.com/embed/avatars/0.png';



        item.innerHTML = `

            <span class="gw-host-icon-slot"><img src="${avatarUrl}" onerror="this.src='https://cdn.discordapp.com/embed/avatars/0.png'" alt="" /></span>

            <div style="display: flex; flex-direction: column; overflow: hidden; flex: 1;">

                <span style="font-weight: 600; color: #f1f5f9; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;">@${escapeHtml(m.username)}</span>

                ${m.global_name ? `<span style="font-size: 11px; color: var(--text-muted); overflow: hidden; text-overflow: ellipsis; white-space: nowrap;">${escapeHtml(m.global_name)}</span>` : ''}

            </div>

        `;



        item.addEventListener('click', (e) => {

            e.stopPropagation();

            setGwHostSelection(m.id, displayName, avatarUrl);

        });



        listEl.appendChild(item);

    });



    if (q && matchCount === 0 && !'server staff default'.includes(q)) {

        const empty = document.createElement('div');

        empty.className = 'gw-host-item-empty';

        empty.textContent = `No server members found matching "${query}"`;

        listEl.appendChild(empty);

    }

}



function setGwHostSelection(id, displayName, avatarUrl) {

    const input = document.getElementById('gwHostSelect');

    const searchInput = document.getElementById('gwHostSearchInput');

    const iconSlot = document.getElementById('gwHostIconSlot');

    const clearBtn = document.getElementById('gwHostClearBtn');

    const wrap = document.getElementById('gwHostBoxWrap');

    const dropdown = document.getElementById('gwHostDropdown');



    if (input) input.value = id || '';



    if (searchInput) {

        searchInput.value = displayName || 'Server Staff (Default)';

        searchInput.dataset.selectedName = searchInput.value;

    }



    if (iconSlot) {

        if (id && avatarUrl) {

            iconSlot.innerHTML = `<img src="${avatarUrl}" onerror="this.src='https://cdn.discordapp.com/embed/avatars/0.png'" alt="" />`;

        } else {

            iconSlot.innerHTML = '👑';

        }

    }



    if (clearBtn) {

        clearBtn.style.display = id ? 'flex' : 'none';

    }



    if (dropdown) dropdown.style.display = 'none';

    if (wrap) wrap.classList.remove('open');



    updateGwPreview();

}



function setupGwHostPicker() {

    const wrap = document.getElementById('gwHostBoxWrap');

    const searchInput = document.getElementById('gwHostSearchInput');

    const toggleBtn = document.getElementById('gwHostToggleBtn');

    const clearBtn = document.getElementById('gwHostClearBtn');

    const dropdown = document.getElementById('gwHostDropdown');



    if (!wrap || !searchInput) return;

    if (wrap.dataset.pickerReady === 'true') return;

    wrap.dataset.pickerReady = 'true';



    function openHostDropdown() {

        if (dropdown) dropdown.style.display = 'block';

        wrap.classList.add('open');

        const curText = searchInput.value;

        renderGwHostOptions(curText === 'Server Staff (Default)' ? '' : curText);

    }



    function closeHostDropdown() {

        if (dropdown) dropdown.style.display = 'none';

        wrap.classList.remove('open');

        if (searchInput.dataset.selectedName) {

            searchInput.value = searchInput.dataset.selectedName;

        } else if (!document.getElementById('gwHostSelect')?.value) {

            searchInput.value = 'Server Staff (Default)';

        }

    }



    searchInput.dataset.selectedName = searchInput.value;



    searchInput.addEventListener('focus', () => {

        if (searchInput.value === 'Server Staff (Default)') {

            searchInput.select();

        }

        openHostDropdown();

    });



    searchInput.addEventListener('click', (e) => {

        e.stopPropagation();

        openHostDropdown();

    });



    searchInput.addEventListener('input', (e) => {
        if (dropdown && dropdown.style.display !== 'block') {
            dropdown.style.display = 'block';
            wrap.classList.add('open');
        }
        renderGwHostOptions(e.target.value);
        updateGwPreview();
    });
    searchInput.addEventListener('change', () => updateGwPreview());
    searchInput.addEventListener('keyup', () => updateGwPreview());



    if (toggleBtn) {

        toggleBtn.addEventListener('click', (e) => {

            e.preventDefault();

            e.stopPropagation();

            if (dropdown && dropdown.style.display === 'block') {

                closeHostDropdown();

            } else {

                openHostDropdown();

                searchInput.focus();

            }

        });

    }



    if (clearBtn) {

        clearBtn.addEventListener('click', (e) => {

            e.preventDefault();

            e.stopPropagation();

            setGwHostSelection('', 'Server Staff (Default)', null);

        });

    }



    document.addEventListener('click', (e) => {

        if (wrap && !wrap.contains(e.target)) {

            closeHostDropdown();

        }

    });



    document.addEventListener('keydown', (e) => {

        if (e.key === 'Escape' && wrap && wrap.classList.contains('open')) {

            closeHostDropdown();

        }

    });

}



function updateGwPreview() {







    const prizeInput = document.getElementById('gwPrizeInput');
    const headerEmojiVal = (document.getElementById('gwEmojiHeader')?.value.trim()) || '🎉';
    const simHeaderEl = document.getElementById('gwSimHeaderContent');
    if (simHeaderEl) {
        const renderedHdrEmoji = renderEmojiHtmlOrChar(headerEmojiVal, 16);
        simHeaderEl.innerHTML = `<span style="display:inline-flex; align-items:center;">${renderedHdrEmoji}</span> <span style="font-weight:700; color:#ffffff;">New Giveaway</span> <span style="display:inline-flex; align-items:center;">${renderedHdrEmoji}</span>`;
    }







    const durInput = document.getElementById('gwDurationInput');







    const winInput = document.getElementById('gwWinnersInput');







    const descInput = document.getElementById('gwDescInput');







    const bannerInput = document.getElementById('gwBannerInput');







    const defaultBannerInput = document.getElementById('gwDefaultBanner');















    const emojiPrize = (document.getElementById('gwEmojiPrize')?.value.trim()) || "🎁";







    const emojiHost = (document.getElementById('gwEmojiHost')?.value.trim()) || "👑";







    const emojiWinners = (document.getElementById('gwEmojiWinners')?.value.trim()) || "🏆";







    const emojiEntries = (document.getElementById('gwEmojiEntries')?.value.trim()) || "🎟️";







    const emojiEnds = (document.getElementById('gwEmojiEnds')?.value.trim()) || "⏳";















    const prize = (prizeInput && prizeInput.value.trim()) ? prizeInput.value.trim() : "1 Month Discord Nitro Classic";







    const duration = (durInput && durInput.value.trim()) ? durInput.value.trim() : "1h";







    const winners = (winInput && winInput.value) ? winInput.value : "1";







    const desc = (descInput && descInput.value.trim()) ? descInput.value.trim() : "React with the button below to participate! Must be a verified server member to claim.";















    const simTitle = document.getElementById('gwSimTitle');







    const simDesc = document.getElementById('gwSimDesc');

    // Bullet point / list logo rendering
    const emojiBullet = (document.getElementById('gwEmojiBullet')?.value.trim()) || '•';
    const renderedBullet = (emojiBullet === '•')
        ? '<span style="color: #949ba4;">•</span>'
        : renderDiscordMarkdown(emojiBullet);
    document.querySelectorAll('.gw-sim-bullet').forEach(el => {
        el.innerHTML = renderedBullet;
    });







    const simWinners = document.getElementById('gwSimWinners');







    const simEnds = document.getElementById('gwSimEnds');







    const simAvatar = document.getElementById('gwSimAvatar');







    const simThumbnail = document.getElementById('gwSimThumbnail');







    const simFooterIcon = document.getElementById('gwSimFooterIcon');







    const simFooterText = document.getElementById('gwSimFooterText');







    const simBannerWrap = document.getElementById('gwSimBannerWrap');







    const simBanner = document.getElementById('gwSimBanner');







    const simButtonIcon = document.getElementById('gwSimButtonIcon');















    if (simAvatar && currentBotAvatar) {







        simAvatar.src = currentBotAvatar;







    }















    const iconUrl = currentGuildIcon || currentBotAvatar || 'https://cdn.discordapp.com/embed/avatars/0.png';







    if (simThumbnail) {







        simThumbnail.src = iconUrl;







    }







    if (simFooterIcon) {







        simFooterIcon.src = iconUrl;







    }















    if (simTitle) {







        simTitle.innerHTML = renderDiscordMarkdown(`${emojiPrize} **${prize}** ${emojiPrize}`);







    }















    if (simDesc) {







        simDesc.innerHTML = renderDiscordMarkdown(desc);







    }















    if (simWinners) {







        simWinners.textContent = winners;







    }















    if (simEnds) {







        simEnds.textContent = `in ${duration}`;







    }















    if (simFooterText) {







        let addMs = 3600 * 1000;







        const dur = duration.toLowerCase();







        if (dur.includes('m')) addMs = (parseInt(dur) || 60) * 60 * 1000;







        if (dur.includes('h')) addMs = (parseInt(dur) || 1) * 3600 * 1000;







        if (dur.includes('d')) addMs = (parseInt(dur) || 1) * 86400 * 1000;







        if (dur.includes('w')) addMs = (parseInt(dur) || 1) * 7 * 86400 * 1000;







        const endDate = new Date(Date.now() + addMs);







        const mm = String(endDate.getMonth() + 1).padStart(2, '0');







        const dd = String(endDate.getDate()).padStart(2, '0');







        const yy = String(endDate.getFullYear()).slice(-2);







        simFooterText.textContent = `Ends • ${mm}/${dd}/${yy}`;







    }















    // Banner image / GIF handling
    let bannerUrl = '';
    const activeEl = document.activeElement;
    const bannerVal = (bannerInput?.value || '').trim();
    const defaultVal = (defaultBannerInput?.value || '').trim();

    // Priority: If user is actively typing/focused in default banner field, prioritize it!
    if (activeEl === defaultBannerInput && defaultVal) {
        bannerUrl = defaultVal;
    } else if (bannerVal) {
        bannerUrl = bannerVal;
    } else if (defaultVal) {
        bannerUrl = defaultVal;
    }

    // Clean any surrounding quotes
    if ((bannerUrl.startsWith('"') && bannerUrl.endsWith('"')) || (bannerUrl.startsWith("'") && bannerUrl.endsWith("'"))) {
        bannerUrl = bannerUrl.slice(1, -1).trim();
    }

    if (simBannerWrap && simBanner) {
        if (bannerUrl && (bannerUrl.startsWith('http://') || bannerUrl.startsWith('https://') || bannerUrl.startsWith('/static/') || bannerUrl.startsWith('data:'))) {
            if (simBanner.dataset.currentUrl !== bannerUrl) {
                simBanner.dataset.currentUrl = bannerUrl;
                simBanner.dataset.proxyTried = 'false';
                simBanner.src = bannerUrl;
            }
            if (simBanner.complete && simBanner.naturalWidth > 0) {
                simBannerWrap.style.display = 'block';
            }
            simBanner.onload = () => {
                simBannerWrap.style.display = 'block';
            };
            simBanner.onerror = () => {
                if (simBanner.dataset.proxyTried !== 'true' && bannerUrl.startsWith('http')) {
                    simBanner.dataset.proxyTried = 'true';
                    simBanner.src = `/api/proxy-image?url=${encodeURIComponent(bannerUrl)}`;
                } else {
                    simBannerWrap.style.display = 'none';
                }
            };
        } else {
            simBanner.dataset.currentUrl = '';
            simBanner.dataset.proxyTried = 'false';
            simBanner.src = '';
            simBannerWrap.style.display = 'none';
        }
    }

    if (simButtonIcon) simButtonIcon.innerHTML = renderDiscordMarkdown(emojiPrize);
    const simReactionIcon = document.getElementById('gwSimReactionIcon');
    if (simReactionIcon) simReactionIcon.innerHTML = renderDiscordMarkdown(emojiPrize);
    const emojiParticipants = (document.getElementById('gwEmojiParticipants')?.value.trim()) || '👥';
    const simPartsIcon = document.getElementById('gwSimParticipantsIcon');
    if (simPartsIcon) simPartsIcon.innerHTML = renderDiscordMarkdown(emojiParticipants);

    // Embed Left Border Accent Color
    const embedColor = (document.getElementById('gwEmbedColor')?.value.trim()) || (document.getElementById('gwDefaultEmbedColor')?.value.trim()) || "#5865F2";
    const simEmbed = document.getElementById('gwSimEmbed');
    if (simEmbed) simEmbed.style.borderLeftColor = embedColor;

    // Update Host / Sponsor label in simulator
    const searchInput = document.getElementById('gwHostSearchInput');
    const hostSelect = document.getElementById('gwHostSelect');
    let hostLabel = '@ServerStaff';
    const rawHostVal = (searchInput?.value || searchInput?.dataset?.selectedName || '').trim();
    if (rawHostVal && rawHostVal !== 'Server Staff (Default)') {
        hostLabel = rawHostVal.startsWith('@') ? rawHostVal : `@${rawHostVal}`;
    } else if (hostSelect && hostSelect.selectedOptions && hostSelect.selectedOptions[0] && hostSelect.value) {
        hostLabel = hostSelect.selectedOptions[0].textContent;
        if (!hostLabel.startsWith('@')) hostLabel = `@${hostLabel}`;
    }
    const simHost = document.getElementById('gwSimHost');
    if (simHost) simHost.textContent = hostLabel;

    // Respect Entry Method: Button Only vs Reaction Only
    const entryMethod = (document.getElementById('gwEntryMethodSelect')?.value) || 'button';
    const simBtn = document.getElementById('gwSimButton');
    const simPartsBtn = document.getElementById('gwSimParticipantsBtn');
    const simRx = document.getElementById('gwSimReactionPill');
    if (entryMethod === 'reaction') {
        if (simBtn) simBtn.style.display = 'none';
        if (simPartsBtn) simPartsBtn.style.display = 'none';
        if (simRx) simRx.style.display = 'inline-flex';
    } else {
        if (simBtn) simBtn.style.display = 'inline-flex';
        if (simPartsBtn) simPartsBtn.style.display = 'inline-flex';
        if (simRx) simRx.style.display = 'none';
    }

    // Clear banner button visibility
    const clearBtn = document.getElementById('gwBannerClearBtn');
    if (clearBtn) clearBtn.style.display = bannerVal ? 'inline-flex' : 'none';
    const defaultClearBtn = document.getElementById('gwDefaultBannerClearBtn');
    if (defaultClearBtn) defaultClearBtn.style.display = defaultVal ? 'inline-flex' : 'none';
}

function setGwEmbedColor(hex) {







    if (!hex) hex = '#5865F2';







    const colorInput = document.getElementById('gwEmbedColor');







    const colorPicker = document.getElementById('gwEmbedColorPicker');







    if (colorInput) {







        colorInput.value = hex;







        colorInput.dataset.userModified = 'true';







    }







    if (colorPicker) colorPicker.value = hex;







    updateGwPreview();







}















async function loadGiveawaysData() {







    if (!currentGuildId) return;















    // Instant zero-flicker pre-fill from local cache on page refresh
    try {
        const cachedStr = localStorage.getItem('friday_gw_cfg_' + currentGuildId);
        if (cachedStr) {
            const preCfg = JSON.parse(cachedStr);
            if (preCfg.emoji_header) setGwEmojiVisual('gwEmojiHeader', preCfg.emoji_header);
            if (preCfg.emoji_prize) setGwEmojiVisual('gwEmojiPrize', preCfg.emoji_prize);
            if (preCfg.emoji_participants) setGwEmojiVisual('gwEmojiParticipants', preCfg.emoji_participants);
            if (preCfg.emoji_host) setGwEmojiVisual('gwEmojiHost', preCfg.emoji_host);
            if (preCfg.emoji_winners) setGwEmojiVisual('gwEmojiWinners', preCfg.emoji_winners);
            if (preCfg.emoji_entries) setGwEmojiVisual('gwEmojiEntries', preCfg.emoji_entries);
            if (preCfg.emoji_ends) setGwEmojiVisual('gwEmojiEnds', preCfg.emoji_ends);
            if (preCfg.emoji_ended) setGwEmojiVisual('gwEmojiEnded', preCfg.emoji_ended);
            if (preCfg.emoji_bullet) setGwEmojiVisual('gwEmojiBullet', preCfg.emoji_bullet);
            if (preCfg.default_banner && document.getElementById('gwDefaultBanner')) {
                document.getElementById('gwDefaultBanner').value = preCfg.default_banner;
            }
            updateGwPreview();
        }
    } catch (e) {}

    try {







        const resp = await fetch(`/api/guild/${currentGuildId}/giveaways`);







        const data = await resp.json();







        if (!data.success) {







            console.error("Failed to load giveaways data:", data.error);







            return;







        }















        // Set channel select values







        cachedGiveawayConfig = data.config || {};
        try {
            if (currentGuildId && data.config) {
                localStorage.setItem('friday_gw_cfg_' + currentGuildId, JSON.stringify(data.config));
            }
        } catch (e) {}







        const cfg = cachedGiveawayConfig;







        populateChannelDropdown(







            document.getElementById('gwChannelSelect'),







            currentGuildChannels,







            cfg.giveaway_channel || cfg.channel_id,







            'Select a channel...'







        );







        populateChannelDropdown(







            document.getElementById('gwApprovalChannelSelect'),







            currentGuildChannels,







            cfg.approval_channel || cfg.approval_channel_id,







            'Select a private staff channel...'







        );







        populateChannelDropdown(







            document.getElementById('gwLogChannelSelect'),







            currentGuildChannels,







            cfg.log_channel || cfg.log_channel_id,







            'Select a private log channel...'







        );















        if (document.getElementById('gwEntryMethodSelect')) {







            document.getElementById('gwEntryMethodSelect').value = cfg.entry_method || 'button';







        }















        // Setup Searchable Host / Sponsor Picker & render options
        setupGwHostPicker();
        renderGwHostOptions();















        setGwEmojiVisual('gwEmojiHeader', cfg.emoji_header || '🎉');
        setGwEmojiVisual('gwEmojiPrize', cfg.emoji_prize || '🎁');
        setGwEmojiVisual('gwEmojiParticipants', cfg.emoji_participants || '👥');
        setGwEmojiVisual('gwEmojiHost', cfg.emoji_host || '👑');
        setGwEmojiVisual('gwEmojiWinners', cfg.emoji_winners || '🏆');
        setGwEmojiVisual('gwEmojiEntries', cfg.emoji_entries || '🎟️');
        setGwEmojiVisual('gwEmojiEnds', cfg.emoji_ends || '⏳');
        setGwEmojiVisual('gwEmojiEnded', cfg.emoji_ended || '🔒');
        setGwEmojiVisual('gwEmojiBullet', cfg.emoji_bullet || '•');
        if (document.getElementById('gwDefaultBanner')) {
            document.getElementById('gwDefaultBanner').value = cfg.default_banner || '';
        }















        if (document.getElementById('gwParticipantsHeader')) {
            document.getElementById('gwParticipantsHeader').value = cfg.participants_header || '{emoji} **Participants for {prize} ({count}):**';
            if (typeof document.getElementById('gwParticipantsHeader')._syncToRich === 'function') {
                document.getElementById('gwParticipantsHeader')._syncToRich();
            }
        }
        if (document.getElementById('gwParticipantsEmpty')) {
            document.getElementById('gwParticipantsEmpty').value = cfg.participants_empty || '{emoji} **Participants for {prize} (0):**\nNo members have entered this giveaway yet. Be the first to enter!';
            if (typeof document.getElementById('gwParticipantsEmpty')._syncToRich === 'function') {
                document.getElementById('gwParticipantsEmpty')._syncToRich();
            }
        }
        if (document.getElementById('gwNoEntriesMessage')) {
            document.getElementById('gwNoEntriesMessage').value = cfg.no_entries_message || 'The giveaway for **{prize}** has ended with **0 entries**.\nNo winners could be selected.';
            if (typeof document.getElementById('gwNoEntriesMessage')._syncToRich === 'function') {
                document.getElementById('gwNoEntriesMessage')._syncToRich();
            }
        }
        if (document.getElementById('gwWinnerPing')) {







            document.getElementById('gwWinnerPing').value = cfg.winner_ping || '🎉 **Congratulations** {winners}! You won **{prize}**! {emoji_prize}';







            if (typeof document.getElementById('gwWinnerPing')._syncToRich === 'function') {







                document.getElementById('gwWinnerPing')._syncToRich();







            }







        }















        if (document.getElementById('gwRerollPing')) {







            document.getElementById('gwRerollPing').value = cfg.reroll_ping || '🎲 **Giveaway Rerolled!** Congratulations {winners}!';







            if (typeof document.getElementById('gwRerollPing')._syncToRich === 'function') {







                document.getElementById('gwRerollPing')._syncToRich();







            }







        }







        if (document.getElementById('gwDefaultBanner')) {







            document.getElementById('gwDefaultBanner').value = cfg.default_banner || '';







        }







        const serverEmbedColor = cfg.embed_color || '#5865F2';







        if (document.getElementById('gwDefaultEmbedColor')) {







            document.getElementById('gwDefaultEmbedColor').value = serverEmbedColor;







        }







        if (document.getElementById('gwDefaultEmbedColorPicker')) {







            document.getElementById('gwDefaultEmbedColorPicker').value = serverEmbedColor;







        }







        if (document.getElementById('gwEmbedColor') && !document.getElementById('gwEmbedColor').dataset.userModified) {







            document.getElementById('gwEmbedColor').value = serverEmbedColor;







        }







        if (document.getElementById('gwEmbedColorPicker') && !document.getElementById('gwEmbedColor')?.dataset.userModified) {







            document.getElementById('gwEmbedColorPicker').value = serverEmbedColor;







        }







        if (document.getElementById('gwWinnerTitle') && cfg.winner_title) {
            document.getElementById('gwWinnerTitle').value = cfg.winner_title;
            if (typeof document.getElementById('gwWinnerTitle')._syncToRich === 'function') {
                document.getElementById('gwWinnerTitle')._syncToRich();
            }
        }

        // Load Winner Claim Ticket Channel settings
        if (typeof populateGwClaimSelects === 'function') {
            populateGwClaimSelects(cfg.claim_category_id || '', cfg.claim_staff_role_id || '');
        }
        const claimToggle = document.getElementById('gwClaimEnabledToggle');
        const claimStatus = document.getElementById('gwClaimStatusLabel');
        const claimIsOn = cfg.claim_enabled !== false;
        if (claimToggle) claimToggle.checked = claimIsOn;
        if (claimStatus) {
            claimStatus.textContent = claimIsOn ? 'Enabled' : 'Disabled';
            claimStatus.style.color = claimIsOn ? '#34d399' : '#94a3b8';
        }
        const claimColor = cfg.claim_color || cfg.embed_color || '#f59e0b';
        if (document.getElementById('gwClaimColor')) document.getElementById('gwClaimColor').value = claimColor;
        if (document.getElementById('gwClaimColorPicker')) document.getElementById('gwClaimColorPicker').value = claimColor;

        const syncClaimField = (id, val) => {
            const el = document.getElementById(id);
            if (!el) return;
            if (val) el.value = val;
            if (typeof el._syncToRich === 'function') el._syncToRich();
        };
        syncClaimField('gwClaimPing', cfg.claim_ping || '{winner} {host}');
        syncClaimField('gwClaimTitle', cfg.claim_title || '🎉 Congratulations on Winning!');
        syncClaimField('gwClaimMessage', cfg.claim_message || 'Congratulations {winner}! You won **{prize}** in **{server}**!\n\n{host} will help you claim your prize right here. Please share any details requested and stay patient!');
        if (typeof bindGwClaimEvents === 'function') bindGwClaimEvents();
        if (typeof updateGwClaimPreview === 'function') updateGwClaimPreview();







        if (document.getElementById('gwWinnerMessage') && cfg.winner_message) {







            document.getElementById('gwWinnerMessage').value = cfg.winner_message;







            if (typeof document.getElementById('gwWinnerMessage')._syncToRich === 'function') {







                document.getElementById('gwWinnerMessage')._syncToRich();







            }







        }







        if (document.getElementById('gwRerollTitle') && cfg.reroll_title) {







            document.getElementById('gwRerollTitle').value = cfg.reroll_title;







            if (typeof document.getElementById('gwRerollTitle')._syncToRich === 'function') {







                document.getElementById('gwRerollTitle')._syncToRich();







            }







        }







        if (document.getElementById('gwRerollMessage') && cfg.reroll_message) {
            document.getElementById('gwRerollMessage').value = cfg.reroll_message;
            if (typeof document.getElementById('gwRerollMessage')._syncToRich === 'function') {
                document.getElementById('gwRerollMessage')._syncToRich();
            }
        }

        const extraTemplateKeys = [
            { id: 'gwNoEntriesMessage', key: 'no_entries_message' },
            { id: 'gwParticipantsHeader', key: 'participants_header' },
            { id: 'gwParticipantsEmpty', key: 'participants_empty' },
            { id: 'gwLogCreatedTitle', key: 'log_created_title' },
            { id: 'gwLogCreatedMessage', key: 'log_created_message' },
            { id: 'gwLogConcludedTitle', key: 'log_concluded_title' },
            { id: 'gwLogConcludedMessage', key: 'log_concluded_message' },
            { id: 'gwLogRerollTitle', key: 'log_reroll_title' },
            { id: 'gwLogRerollMessage', key: 'log_reroll_message' },
            { id: 'gwReqSubmittedMessage', key: 'req_submitted_message' },
            { id: 'gwReqApprovalTitle', key: 'req_approval_title' },
            { id: 'gwReqApprovalMessage', key: 'req_approval_message' },
            { id: 'gwReqApprovedMessage', key: 'req_approved_message' },
            { id: 'gwReqRejectedMessage', key: 'req_rejected_message' }
        ];
        extraTemplateKeys.forEach(item => {
            const el = document.getElementById(item.id);
            if (el && cfg[item.key] !== undefined && cfg[item.key] !== null) {
                el.value = cfg[item.key];
                if (typeof el._syncToRich === 'function') {
                    el._syncToRich();
                }
            }
        });

        try { updateGwPreview(); } catch (e) { console.warn("[GW Preview Error]", e); }

        try { updateGwWinnerPreview(); } catch (e) { console.warn("[GW Winner Preview Error]", e); }

        // Populate Active Giveaways Table







        const activeTbody = document.getElementById('gwActiveTableBody');







        const activeCountBadge = document.getElementById('gwActiveCountBadge');







        const activeList = data.active || [];















        if (activeCountBadge) activeCountBadge.textContent = activeList.length;















        if (activeTbody) {







            if (activeList.length === 0) {







                activeTbody.innerHTML = `







                    <tr>







                        <td colspan="6" style="padding: 24px; text-align: center; color: var(--text-muted);">







                            No active giveaways currently running in this server.







                        </td>







                    </tr>







                `;







            } else {







                activeTbody.innerHTML = activeList.map(gw => {







                    const entriesCount = (gw.entries || []).length;







                    const chName = getChannelNameById(gw.channel_id) || "channel";







                    const endTs = gw.end_time || (Date.now() / 1000 + 3600);







                    return `







                        <tr style="border-bottom: 1px solid rgba(255, 255, 255, 0.05);">







                            <td style="padding: 12px; font-weight: 600; color: #fff;">







                                <span class="badge" style="background: rgba(139, 92, 246, 0.2); color: #c4b5fd; border: 1px solid rgba(139, 92, 246, 0.4); padding: 2px 7px; border-radius: 4px; font-size: 11px; font-family: monospace; margin-right: 6px;">[${escapeHtml(gw.giveaway_id || gw.custom_id || ('GW-' + String(gw.id || gw.message_id || '').slice(-4)))}]</span> ${renderDiscordMarkdown(gw.prize || "Prize")}







                            </td>







                            <td style="padding: 12px; color: var(--primary-light);">







                                #${escapeHtml(chName)}







                            </td>







                            <td style="padding: 12px; color: #fff;">







                                ${gw.winners_count || 1}







                            </td>







                            <td style="padding: 12px; color: #fff;">







                                <span class="badge" onclick="openGwEntriesModal('${gw.id || gw.message_id || gw.key}')" style="background: rgba(88, 101, 242, 0.2); color: #818cf8; padding: 3px 8px; border-radius: 4px; font-weight: 700; cursor: pointer;" title="Click to view participant list">







                                    👥 ${entriesCount} entries







                                </span>







                            </td>







                            <td style="padding: 12px; font-size: 13px; font-family: monospace;" data-end-ts="${endTs}">







                                <span class="gw-countdown" data-ts="${endTs}">${formatCountdown(endTs)}</span>







                            </td>







                            <td style="padding: 12px; text-align: right; white-space: nowrap;">







                                <button class="btn btn-secondary" onclick="openGwEntriesModal('${gw.id || gw.message_id || gw.key}')" style="font-size: 11px; padding: 4px 12px; border-radius: 20px; color: #38bdf8; border-color: rgba(56, 189, 248, 0.4); margin-right: 6px;" title="View all entered participants">







                                    👥 Entries







                                </button>







                                <button class="btn btn-secondary" onclick="endGiveaway('${gw.id || gw.message_id || gw.key}')" style="font-size: 11px; padding: 4px 12px; border-radius: 20px; color: #f59e0b; border-color: rgba(245, 158, 11, 0.4); margin-right: 6px;" title="Draw winners and end immediately">







                                    ⏹️ End Early







                                </button>







                                <button class="btn btn-secondary" onclick="cancelGiveaway('${gw.id || gw.message_id || gw.key}')" style="font-size: 11px; padding: 4px 12px; border-radius: 20px; color: #ef4444; border-color: rgba(239, 68, 68, 0.4);" title="Cancel without drawing winners">







                                    ❌ Cancel







                                </button>







                            </td>







                        </tr>







                    `;







                }).join('');







            }







        }















        // Start / maintain live countdown timer ticker







        startGwCountdownTicker();















        // Populate Ended Giveaways History Table







        const endedTbody = document.getElementById('gwEndedTableBody');







        const endedCountBadge = document.getElementById('gwEndedCountBadge');







        const endedList = data.ended || [];















        if (endedCountBadge) endedCountBadge.textContent = endedList.length;















        if (endedTbody) {







            if (endedList.length === 0) {







                endedTbody.innerHTML = `







                    <tr>







                        <td colspan="6" style="padding: 24px; text-align: center; color: var(--text-muted);">







                            No past giveaways on record.







                        </td>







                    </tr>







                `;







            } else {







                endedTbody.innerHTML = endedList.map(gw => {







                    const entriesCount = (gw.entries || []).length;







                    const hostName = gw.host_name ? `@${escapeHtml(gw.host_name)}` : `@Staff`;







                    let winnersDisplay = "None";







                    if (gw.winners && gw.winners.length > 0) {







                        winnersDisplay = gw.winners.map(w => {







                            let name = 'Winner';







                            if (typeof w === 'object' && w !== null) {







                                name = w.display_name || w.username || w.id || 'Winner';







                            } else {







                                const uid = String(w);







                                const mem = (typeof currentGuildMembers !== 'undefined' && Array.isArray(currentGuildMembers))







                                    ? currentGuildMembers.find(m => String(m.id) === uid)







                                    : null;







                                name = mem ? (mem.global_name || mem.username) : `User ${uid.slice(-4)}`;







                            }







                            return `<span class="discord-mention" style="font-size: 11px;">@${escapeHtml(name)}</span>`;







                        }).join(' ');







                    } else if (gw.cancelled) {







                        winnersDisplay = `<span style="color: #ef4444; font-size: 12px;">Cancelled</span>`;







                    }







                    const statusBadge = gw.cancelled







                        ? `<span class="badge" style="background: rgba(239, 68, 68, 0.15); color: #f87171; padding: 2px 8px; border-radius: 4px;">Cancelled</span>`







                        : `<span class="badge" style="background: rgba(16, 185, 129, 0.15); color: #34d399; padding: 2px 8px; border-radius: 4px;">Ended</span>`;















                    return `







                        <tr style="border-bottom: 1px solid rgba(255, 255, 255, 0.05);">







                            <td style="padding: 12px; font-weight: 600; color: #fff;">







                                <span class="badge" style="background: rgba(139, 92, 246, 0.2); color: #c4b5fd; border: 1px solid rgba(139, 92, 246, 0.4); padding: 2px 7px; border-radius: 4px; font-size: 11px; font-family: monospace; margin-right: 6px;">[${escapeHtml(gw.giveaway_id || gw.custom_id || ('GW-' + String(gw.id || gw.message_id || '').slice(-4)))}]</span> ${renderDiscordMarkdown(gw.prize || "Prize")}







                            </td>







                            <td style="padding: 12px; color: var(--text-muted); font-size: 12px;">







                                ${hostName}







                            </td>







                            <td style="padding: 12px;">







                                ${winnersDisplay}







                            </td>







                            <td style="padding: 12px; color: #fff;">







                                <span class="badge" onclick="openGwEntriesModal('${gw.id || gw.message_id || gw.key}')" style="background: rgba(255, 255, 255, 0.05); color: #fff; padding: 2px 8px; border-radius: 4px; cursor: pointer;" title="Click to view participant list">







                                    👥 ${entriesCount}







                                </span>







                            </td>







                            <td style="padding: 12px;">







                                ${statusBadge}







                            </td>







                            <td style="padding: 12px; text-align: right; white-space: nowrap;">







                                ${!gw.cancelled ? `







                                    <button class="btn btn-secondary" onclick="rerollGiveaway('${gw.id || gw.message_id || gw.key}')" style="font-size: 11px; padding: 4px 12px; border-radius: 20px; color: #818cf8; border-color: rgba(88, 101, 242, 0.4);" title="Reroll new winner(s)">







                                        🎲 Reroll







                                    </button>







                                ` : ''}







                            </td>







                        </tr>







                    `;







                }).join('');







            }







        }

        if (!window._gwAutoSyncInterval) {
            window._gwAutoSyncInterval = setInterval(async () => {
                const sec = document.getElementById('giveawaysSection');
                if (sec && !sec.classList.contains('hidden') && currentGuildId) {
                    try {
                        const r = await fetch(`/api/guild/${currentGuildId}/giveaways`);
                        const d = await r.json();
                        if (d && d.success && Array.isArray(d.active)) {
                            const activeTbody = document.getElementById('gwActiveTableBody');
                            const activeCountBadge = document.getElementById('gwActiveCountBadge');
                            if (activeCountBadge) activeCountBadge.textContent = d.active.length;
                            if (activeTbody && !document.querySelector('.modal-backdrop:not(.hidden)')) {
                                const newSig = d.active.map(g => (g.giveaway_id || g.custom_id || g.id) + ':' + (g.entries || []).length).join('|');
                                if (activeTbody.dataset.renderedSig && activeTbody.dataset.renderedSig !== newSig) {
                                    activeTbody.dataset.renderedSig = newSig;
                                    await loadGiveawaysData();
                                } else {
                                    activeTbody.dataset.renderedSig = newSig;
                                }
                            }
                        }
                    } catch (e) {}
                }
            }, 10000);
        }

    } catch (err) {

        console.error("Error loading giveaways:", err);

    }







}























async function openGwEntriesModal(gwKeyOrId) {







    if (!currentGuildId || !gwKeyOrId) return;







    const modal = document.getElementById('gwEntriesModal');







    const titleEl = document.getElementById('gwEntriesModalTitle');







    const subtitleEl = document.getElementById('gwEntriesModalSubtitle');







    const listEl = document.getElementById('gwEntriesModalList');







    if (!modal || !listEl) return;















    modal.style.display = 'flex';







    listEl.innerHTML = '<div style="text-align: center; color: var(--text-muted); padding: 24px;">Loading participants...</div>';







    if (subtitleEl) subtitleEl.textContent = 'Fetching entry records from Friday...';















    try {







        const resp = await fetch(`/api/guild/${currentGuildId}/giveaways/${encodeURIComponent(gwKeyOrId)}/entries`);







        const data = await resp.json();







        if (data.success) {







            const prize = data.prize || 'Giveaway';







            if (titleEl) titleEl.textContent = `Participants: ${prize}`;







            if (subtitleEl) subtitleEl.textContent = `${data.count || 0} member${data.count === 1 ? '' : 's'} entered`;















            const entries = data.entries || [];







            if (entries.length === 0) {







                listEl.innerHTML = `







                    <div style="text-align: center; color: var(--text-muted); padding: 32px 16px;">







                        <div style="font-size: 28px; margin-bottom: 8px;">📭</div>







                        <div style="font-weight: 600; color: #dbdee1;">No Entries Yet</div>







                        <div style="font-size: 12px; margin-top: 4px;">Members who click the button or react on Discord will appear here.</div>







                    </div>







                `;







            } else {







                listEl.innerHTML = entries.map((u, idx) => {







                    const avatarUrl = u.avatar || 'https://cdn.discordapp.com/embed/avatars/0.png';







                    const tag = u.tag || u.username || `Member ${u.id}`;







                    const globalName = u.global_name ? `<span style="font-size: 11px; color: var(--text-muted); margin-left: 6px;">(${escapeHtml(u.global_name)})</span>` : '';







                    return `







                        <div style="display: flex; align-items: center; justify-content: space-between; padding: 8px 12px; background: rgba(255, 255, 255, 0.03); border: 1px solid rgba(255, 255, 255, 0.06); border-radius: 6px;">







                            <div style="display: flex; align-items: center; gap: 10px; min-width: 0;">







                                <span style="font-size: 12px; font-weight: 700; color: var(--text-muted); width: 20px;">#${idx + 1}</span>







                                <img src="${avatarUrl}" onerror="this.src='https://cdn.discordapp.com/embed/avatars/0.png'" style="width: 32px; height: 32px; border-radius: 50%; object-fit: cover; flex-shrink: 0;" />







                                <div style="min-width: 0;">







                                    <div style="font-size: 13px; font-weight: 600; color: #ffffff; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;">







                                        @${escapeHtml(tag)}${globalName}







                                    </div>







                                    <div style="font-size: 11px; color: var(--text-muted); font-family: monospace;">ID: ${escapeHtml(u.id)}</div>







                                </div>







                            </div>







                        </div>







                    `;







                }).join('');







            }







        } else {







            listEl.innerHTML = `<div style="text-align: center; color: #ef4444; padding: 24px;">❌ Error: ${escapeHtml(data.error || 'Failed to load entries')}</div>`;







        }







    } catch (e) {







        listEl.innerHTML = '<div style="text-align: center; color: #ef4444; padding: 24px;">❌ Network error loading participants</div>';







    }







}















function closeGwEntriesModal() {







    const modal = document.getElementById('gwEntriesModal');







    if (modal) modal.style.display = 'none';







}















function getChannelNameById(chId) {







    if (!chId) return null;







    const strId = String(chId).trim();







    if (typeof currentGuildChannels !== 'undefined' && Array.isArray(currentGuildChannels) && currentGuildChannels.length) {







        const exact = currentGuildChannels.find(c => String(c.id) === strId);







        if (exact) return exact.name;







        if (strId.length >= 14) {







            const prefix = strId.slice(0, 14);







            const fuzzy = currentGuildChannels.find(c => String(c.id).startsWith(prefix));







            if (fuzzy) return fuzzy.name;







        }







    }







    return strId;







}















function formatCountdown(endTs) {







    const now = Math.floor(Date.now() / 1000);







    const diff = endTs - now;







    if (diff <= 0) return "Ending now...";







    const days = Math.floor(diff / 86400);







    const hours = Math.floor((diff % 86400) / 3600);







    const mins = Math.floor((diff % 3600) / 60);







    const secs = diff % 60;







    if (days > 0) return `${days}d ${hours}h left`;







    if (hours > 0) return `${hours}h ${mins}m left`;







    if (mins > 0) return `${mins}m ${secs}s left`;







    return `${secs}s left`;







}















function startGwCountdownTicker() {







    if (gwCountdownInterval) clearInterval(gwCountdownInterval);







    gwCountdownInterval = setInterval(() => {







        const nodes = document.querySelectorAll('.gw-countdown');







        if (!nodes.length) {







            clearInterval(gwCountdownInterval);







            gwCountdownInterval = null;







            return;







        }







        nodes.forEach(node => {







            const ts = parseInt(node.dataset.ts);







            if (ts) node.textContent = formatCountdown(ts);







        });







    }, 1000);







}















async function saveGwConfig(silent = false) {







    if (!currentGuildId) return showToast("⚠️ Select a server first!");















    const chSelect = document.getElementById('gwChannelSelect');







    const appSelect = document.getElementById('gwApprovalChannelSelect');







    const logSelect = document.getElementById('gwLogChannelSelect');















    const payload = {







        giveaway_channel: chSelect ? chSelect.value : null,







        approval_channel: appSelect ? appSelect.value : null,







        log_channel: logSelect ? logSelect.value : null,















        entry_method: document.getElementById('gwEntryMethodSelect')?.value || 'button',







        entry_method: document.getElementById('gwEntryMethodSelect')?.value || 'button',







        embed_color: document.getElementById('gwDefaultEmbedColor')?.value.trim() || '#5865F2',







        emoji_header: document.getElementById('gwEmojiHeader')?.value.trim() || '🎉',
        emoji_prize: document.getElementById('gwEmojiPrize')?.value.trim() || '🎁',
        emoji_participants: document.getElementById('gwEmojiParticipants')?.value.trim() || '👥',
        emoji_host: document.getElementById('gwEmojiHost')?.value.trim() || '👑',
        emoji_winners: document.getElementById('gwEmojiWinners')?.value.trim() || '🏆',
        emoji_entries: document.getElementById('gwEmojiEntries')?.value.trim() || '🎟️',
        emoji_ends: document.getElementById('gwEmojiEnds')?.value.trim() || '⏳',
        emoji_ended: document.getElementById('gwEmojiEnded')?.value.trim() || '🔒',
        emoji_bullet: document.getElementById('gwEmojiBullet')?.value.trim() || '•',
        participants_header: document.getElementById('gwParticipantsHeader')?.value.trim() || '{emoji} **Participants for {prize} ({count}):**',
        participants_empty: document.getElementById('gwParticipantsEmpty')?.value.trim() || '{emoji} **Participants for {prize} (0):**\nNo members have entered this giveaway yet. Be the first to enter!',
        no_entries_message: document.getElementById('gwNoEntriesMessage')?.value.trim() || 'The giveaway for **{prize}** has ended with **0 entries**.\nNo winners could be selected.',
        default_banner: document.getElementById('gwDefaultBanner')?.value.trim() || null,







        winner_ping: document.getElementById('gwWinnerPing')?.value.trim() || '🎉 **Congratulations** {winners}! You won **{prize}**! {emoji_prize}',
        claim_enabled: document.getElementById('gwClaimEnabledToggle') ? document.getElementById('gwClaimEnabledToggle').checked : true,
        claim_category_id: document.getElementById('gwClaimCategorySelect')?.value || null,
        claim_staff_role_id: document.getElementById('gwClaimStaffRoleSelect')?.value || null,
        claim_color: document.getElementById('gwClaimColor')?.value.trim() || '#f59e0b',
        claim_ping: document.getElementById('gwClaimPing')?.value.trim() || '{winner} {host}',
        claim_title: document.getElementById('gwClaimTitle')?.value.trim() || '🎉 Congratulations on Winning!',
        claim_message: document.getElementById('gwClaimMessage')?.value.trim() || 'Congratulations {winner}! You won **{prize}** in **{server}**!\n\n{host} will help you claim your prize right here. Please share any details requested and stay patient!',







        reroll_ping: document.getElementById('gwRerollPing')?.value.trim() || '🎲 **Giveaway Rerolled!** Congratulations {winners}!',















        winner_title: document.getElementById('gwWinnerTitle')?.value.trim() || '🎉 GIVEAWAY CONCLUDED! 🎉',







        winner_message: document.getElementById('gwWinnerMessage')?.value.trim() || '> 🎊 Congratulations {winners}! You won **{prize}**! 🎁\n\n👑 **Hosted by:** {host}\n🎟️ **Entries:** {entries}\n🔗 **Jump to Giveaway:** {link}',







        reroll_title: document.getElementById('gwRerollTitle')?.value.trim() || '🎲 GIVEAWAY REROLLED! 🎲',







        reroll_message: document.getElementById('gwRerollMessage')?.value.trim() || '> 🥳 New winner selected! Congratulations {winners}! You won **{prize}**! 🎁\n\n🔗 **Jump to Giveaway:** {link}',
        log_created_title: document.getElementById('gwLogCreatedTitle')?.value.trim() || '🎉 New Giveaway Started!',
        log_created_message: document.getElementById('gwLogCreatedMessage')?.value.trim() || '**Prize:** {prize}\n**Host:** {host}\n**Winners:** {winners}\n**Ends:** {duration}\n**Channel:** {channel}',
        log_concluded_title: document.getElementById('gwLogConcludedTitle')?.value.trim() || '📜 Giveaway Concluded',
        log_concluded_message: document.getElementById('gwLogConcludedMessage')?.value.trim() || '**Prize:** {prize}\n**Winners ({winner_count}):** {winners}\n**Total Entries:** {entries}\n**Channel:** {channel}\n**Sponsored by:** {host}',
        log_reroll_title: document.getElementById('gwLogRerollTitle')?.value.trim() || '🎲 Giveaway Rerolled',
        log_reroll_message: document.getElementById('gwLogRerollMessage')?.value.trim() || '**Prize:** {prize}\n**New Winners:** {winners}\n**Channel:** {channel}',
        req_submitted_message: document.getElementById('gwReqSubmittedMessage')?.value.trim() || '🎉 **Your giveaway request has been submitted to staff!**\n> **Prize:** {prize}\n> **Review Status:** Pending Staff Approval\nWe will notify you here once staff reviews your request.',
        req_approval_title: document.getElementById('gwReqApprovalTitle')?.value.trim() || '📝 New Member Giveaway Request',
        req_approval_message: document.getElementById('gwReqApprovalMessage')?.value.trim() || 'A member has requested to host a giveaway in this server!\n\n**Prize:** {prize}\n**Sponsor:** {user}\n**Duration:** {duration}\n**Winners:** {winners}\n**Description:** {description}',
        req_approved_message: document.getElementById('gwReqApprovedMessage')?.value.trim() || '✅ **Your giveaway proposal for {prize} has been approved by staff!**\nIt has now been published to {channel}. Good luck to all participants!',
        req_rejected_message: document.getElementById('gwReqRejectedMessage')?.value.trim() || '❌ **Your giveaway proposal for {prize} was declined by staff.**\nReason: {reason}'
    };















    try {







        const resp = await fetch(`/api/guild/${currentGuildId}/giveaways/config`, {







            method: 'POST',







            headers: { 'Content-Type': 'application/json' },







            body: JSON.stringify(payload)







        });







        const data = await resp.json();







        if (data.success) {







            cachedGiveawayConfig = data.config || payload;
            try {
                if (currentGuildId) {
                    localStorage.setItem('friday_gw_cfg_' + currentGuildId, JSON.stringify(cachedGiveawayConfig));
                }
            } catch (e) {}







            populateChannelDropdown(







                document.getElementById('gwChannelSelect'),







                currentGuildChannels,







                cachedGiveawayConfig.giveaway_channel,







                'Select a channel...'







            );







            populateChannelDropdown(







                document.getElementById('gwApprovalChannelSelect'),







                currentGuildChannels,







                cachedGiveawayConfig.approval_channel,







                'Select a private staff channel...'







            );







            populateChannelDropdown(







                document.getElementById('gwLogChannelSelect'),







                currentGuildChannels,







                cachedGiveawayConfig.log_channel,







                'Select a private log channel...'







            );







            showToast("✅ Giveaway channel routing saved successfully!");







        } else {







            showToast(`❌ Error: ${data.error || 'Failed to save routing'}`);







        }







    } catch (e) {







        showToast("❌ Network error saving giveaway routing");







    }







}















async function autoProvisionGwHub() {







    if (!currentGuildId) return showToast("⚠️ Select a server first!");







    const btn = document.getElementById('gwAutoProvisionBtn');







    if (btn) btn.disabled = true;















    try {







        showToast("🪄 Provisioning Giveaway channels & category in Discord...");







        const resp = await fetch(`/api/guild/${currentGuildId}/giveaways/autohub`, {







            method: 'POST',







            headers: { 'Content-Type': 'application/json' }







        });







        const data = await resp.json();







        if (data.success) {







            showToast("✨ Successfully provisioned #giveaways, #giveaway-approvals, and #giveaway-logs!");







            await loadGuildChannels(currentGuildId);







            await loadGiveawaysData();







        } else {







            showToast(`❌ Error: ${data.error || 'Failed to auto-provision'}`);







        }







    } catch (e) {







        showToast("❌ Network error auto-provisioning channels");







    } finally {







        if (btn) btn.disabled = false;







    }







}















async function launchGiveaway() {







    if (!currentGuildId) return showToast("⚠️ Select a server first!");















    const prizeInput = document.getElementById('gwPrizeInput');







    const durInput = document.getElementById('gwDurationInput');







    const winInput = document.getElementById('gwWinnersInput');







    const descInput = document.getElementById('gwDescInput');







    const targetChSelect = document.getElementById('gwTargetChannelSelect');















    const prize = prizeInput ? prizeInput.value.trim() : "";







    const duration = durInput ? durInput.value.trim() : "1h";







    const winners = winInput ? parseInt(winInput.value || "1") : 1;







    const desc = descInput ? descInput.value.trim() : "";







    const channelId = targetChSelect ? targetChSelect.value : null;















    if (!prize) return showToast("⚠️ Please enter a prize title!");















    const btn = document.getElementById('gwLaunchBtn');







    if (btn) btn.disabled = true;















    try {







        const resp = await fetch(`/api/guild/${currentGuildId}/giveaways/create`, {







            method: 'POST',







            headers: { 'Content-Type': 'application/json' },







            body: JSON.stringify({







                prize,







                duration,







                winners,







                description: desc,







                channel_id: channelId,







                host_id: document.getElementById('gwHostSelect')?.value || null,
                host_name: document.getElementById('gwHostSearchInput')?.value || null,







                entry_method: document.getElementById('gwEntryMethodSelect')?.value || 'button',







                embed_color: document.getElementById('gwEmbedColor')?.value.trim() || '#5865F2',







                image_url: document.getElementById('gwBannerInput')?.value.trim() || null,
                emoji_header: document.getElementById('gwEmojiHeader')?.value.trim() || '🎉',
                emoji_prize: document.getElementById('gwEmojiPrize')?.value.trim() || '🎁',
                emoji_participants: document.getElementById('gwEmojiParticipants')?.value.trim() || '👥',
                emoji_host: document.getElementById('gwEmojiHost')?.value.trim() || '👑',
                emoji_winners: document.getElementById('gwEmojiWinners')?.value.trim() || '🏆',
                emoji_entries: document.getElementById('gwEmojiEntries')?.value.trim() || '🎟️',
                emoji_ends: document.getElementById('gwEmojiEnds')?.value.trim() || '⏳'







            })







        });







        const data = await resp.json();







        if (data.success) {







            showToast("🎉 Giveaway launched successfully in Discord!");







            if (prizeInput) prizeInput.value = "";







            if (descInput) descInput.value = "React with the button below to participate! Must be a verified server member to claim.";







            if (document.getElementById('gwBannerInput')) document.getElementById('gwBannerInput').value = "";







            syncAllRichEmojiEditors();







            updateGwPreview();







            await loadGiveawaysData();







        } else {







            showToast(`❌ Error: ${data.error || 'Failed to launch giveaway'}`);







        }







    } catch (e) {







        showToast("❌ Network error launching giveaway");







    } finally {







        if (btn) btn.disabled = false;







    }







}















async function endGiveaway(gwId) {







    if (!currentGuildId || !gwId) return;







    if (!confirm("Are you sure you want to end this giveaway early and draw winners right now?")) return;















    try {







        const resp = await fetch(`/api/guild/${currentGuildId}/giveaways/end`, {







            method: 'POST',







            headers: { 'Content-Type': 'application/json' },







            body: JSON.stringify({ message_id: gwId, id: gwId, key: gwId })







        });







        const data = await resp.json();







        if (data.success) {







            showToast("⏹️ Giveaway ended and winners drawn!");







            await loadGiveawaysData();







        } else {







            showToast(`❌ Error: ${data.error || 'Failed to end giveaway'}`);







        }







    } catch (e) {







        showToast("❌ Network error ending giveaway");







    }







}















async function rerollGiveaway(gwId) {







    if (!currentGuildId || !gwId) return;







    if (!confirm("Reroll new winner(s) for this ended giveaway?")) return;















    try {







        const resp = await fetch(`/api/guild/${currentGuildId}/giveaways/reroll`, {







            method: 'POST',







            headers: { 'Content-Type': 'application/json' },







            body: JSON.stringify({ message_id: gwId, id: gwId, key: gwId })







        });







        const data = await resp.json();







        if (data.success) {







            showToast("🎲 Winners successfully rerolled!");







            await loadGiveawaysData();







        } else {







            showToast(`❌ Error: ${data.error || 'Failed to reroll'}`);







        }







    } catch (e) {







        showToast("❌ Network error rerolling giveaway");







    }







}















async function cancelGiveaway(gwId) {







    if (!currentGuildId || !gwId) return;







    if (!confirm("Are you sure you want to cancel this giveaway? No winners will be drawn.")) return;















    try {







        const resp = await fetch(`/api/guild/${currentGuildId}/giveaways/cancel`, {







            method: 'POST',







            headers: { 'Content-Type': 'application/json' },







            body: JSON.stringify({ message_id: gwId, id: gwId, key: gwId })







        });







        const data = await resp.json();







        if (data.success) {







            showToast("❌ Giveaway cancelled.");







            await loadGiveawaysData();







        } else {







            showToast(`❌ Error: ${data.error || 'Failed to cancel'}`);







        }







    } catch (e) {







        showToast("❌ Network error cancelling giveaway");







    }







}















function setupGiveawayEvents() {

    setupGwHostPicker();







    const prizeInput = document.getElementById('gwPrizeInput');







    const durInput = document.getElementById('gwDurationInput');







    const winInput = document.getElementById('gwWinnersInput');







    const descInput = document.getElementById('gwDescInput');







    const hostSelect = document.getElementById('gwHostSelect');







    const entryMethodSelect = document.getElementById('gwEntryMethodSelect');















    if (prizeInput) prizeInput.addEventListener('input', updateGwPreview);







    if (durInput) durInput.addEventListener('input', updateGwPreview);







    if (winInput) winInput.addEventListener('input', updateGwPreview);







    if (descInput) descInput.addEventListener('input', updateGwPreview);







    if (hostSelect) hostSelect.addEventListener('change', updateGwPreview);







    if (entryMethodSelect) entryMethodSelect.addEventListener('change', updateGwPreview);















    const bannerInput = document.getElementById('gwBannerInput');







    const defaultBanner = document.getElementById('gwDefaultBanner');







    ['input', 'change', 'paste', 'keyup', 'blur'].forEach(evt => {
        if (bannerInput) {
            bannerInput.addEventListener(evt, () => setTimeout(updateGwPreview, 30));
        }
        if (defaultBanner) {
            defaultBanner.addEventListener(evt, () => {
                setTimeout(updateGwPreview, 30);
                try {
                    if (currentGuildId) {
                        const localCfg = JSON.parse(localStorage.getItem('friday_gw_cfg_' + currentGuildId) || '{}');
                        localCfg.default_banner = defaultBanner.value.trim();
                        localStorage.setItem('friday_gw_cfg_' + currentGuildId, JSON.stringify(localCfg));
                    }
                } catch (e) {}
            });
        }
    });

    if (defaultBanner) {
        defaultBanner.addEventListener('change', () => {
            saveGwConfig(true);
        });
    }















    const embedColor = document.getElementById('gwEmbedColor');







    const embedPicker = document.getElementById('gwEmbedColorPicker');







    if (embedColor && embedPicker) {







        embedColor.addEventListener('input', () => {







            embedColor.dataset.userModified = 'true';







            embedPicker.value = embedColor.value;







            updateGwPreview();







        });







        embedPicker.addEventListener('input', () => {







            if (embedColor) {







                embedColor.dataset.userModified = 'true';







                embedColor.value = embedPicker.value.toUpperCase();







            }







            updateGwPreview();







        });







    }















    const defaultColor = document.getElementById('gwDefaultEmbedColor');







    const defaultPicker = document.getElementById('gwDefaultEmbedColorPicker');







    if (defaultColor && defaultPicker) {







        defaultColor.addEventListener('input', () => {







            defaultPicker.value = defaultColor.value;







        });







        defaultPicker.addEventListener('input', () => {







            defaultColor.value = defaultPicker.value.toUpperCase();







        });







    }















    // Helper to setup Giveaway Banner File Upload, Dropzone, and Clear
    function setupGiveawayBannerDropzone(inputId, fileInputId, uploadBtnId, clearBtnId, dropzoneId) {
        const inputEl = document.getElementById(inputId);
        const fileInputEl = document.getElementById(fileInputId);
        const uploadBtn = document.getElementById(uploadBtnId);
        const clearBtn = document.getElementById(clearBtnId);
        const dropzone = document.getElementById(dropzoneId);

        if (uploadBtn && fileInputEl) {
            uploadBtn.addEventListener('click', (e) => {
                e.preventDefault();
                if (!currentGuildId) return showToast("⚠️ Select a server first!");
                fileInputEl.click();
            });

            fileInputEl.addEventListener('change', async () => {
                if (!fileInputEl.files || !fileInputEl.files[0]) return;
                await handleGiveawayBannerUpload(fileInputEl.files[0], inputEl);
                fileInputEl.value = '';
            });
        }

        if (dropzone && fileInputEl) {
            dropzone.addEventListener('click', (e) => {
                if (e.target !== fileInputEl && e.target !== clearBtn) {
                    if (!currentGuildId) return showToast("⚠️ Select a server first!");
                    fileInputEl.click();
                }
            });
        }

        if (clearBtn && inputEl) {
            clearBtn.addEventListener('click', async (e) => {
                e.preventDefault();
                inputEl.value = '';
                updateGwPreview();
                if (inputEl.id === 'gwDefaultBanner') {
                    try {
                        if (currentGuildId) {
                            const localCfg = JSON.parse(localStorage.getItem('friday_gw_cfg_' + currentGuildId) || '{}');
                            localCfg.default_banner = '';
                            localStorage.setItem('friday_gw_cfg_' + currentGuildId, JSON.stringify(localCfg));
                        }
                    } catch (e) {}
                    await saveGwConfig(true);
                }
            });
        }

        if (dropzone && inputEl) {
            ['dragenter', 'dragover'].forEach(evtName => {
                dropzone.addEventListener(evtName, (e) => {
                    e.preventDefault();
                    e.stopPropagation();
                    dropzone.classList.add('border-indigo-500', 'bg-indigo-500/10');
                });
            });

            ['dragleave', 'drop'].forEach(evtName => {
                dropzone.addEventListener(evtName, (e) => {
                    e.preventDefault();
                    e.stopPropagation();
                    dropzone.classList.remove('border-indigo-500', 'bg-indigo-500/10');
                });
            });

            dropzone.addEventListener('drop', async (e) => {
                e.preventDefault();
                e.stopPropagation();
                const dt = e.dataTransfer;
                const files = dt ? dt.files : null;
                if (!files || !files[0]) return;
                await handleGiveawayBannerUpload(files[0], inputEl);
            });
        }
    }

    async function handleGiveawayBannerUpload(file, targetInput) {
        if (!currentGuildId) return showToast("⚠️ Select a server first!");
        const formData = new FormData();
        formData.append('banner_file', file);

        try {
            showToast("📤 Uploading giveaway banner/GIF...");
            const resp = await fetch(`/api/guild/${currentGuildId}/giveaways/upload-banner`, {
                method: 'POST',
                body: formData
            });
            const data = await resp.json();
            if (data.success) {
                if (targetInput) targetInput.value = data.url;
                showToast("✅ Banner uploaded successfully!");
                updateGwPreview();
                if (targetInput && targetInput.id === 'gwDefaultBanner') {
                    try {
                        if (currentGuildId) {
                            const localCfg = JSON.parse(localStorage.getItem('friday_gw_cfg_' + currentGuildId) || '{}');
                            localCfg.default_banner = data.url;
                            localStorage.setItem('friday_gw_cfg_' + currentGuildId, JSON.stringify(localCfg));
                        }
                    } catch (e) {}
                    await saveGwConfig(true);
                }
            } else {
                showToast(`❌ Error: ${data.error || 'Upload failed'}`);
            }
        } catch (err) {
            showToast("❌ Network error uploading banner");
        }
    }

    // Setup both create banner and default banner uploaders
    setupGiveawayBannerDropzone('gwBannerInput', 'gwBannerFileInput', 'gwBannerUploadBtn', 'gwBannerClearBtn', 'gwBannerDropzone');
    setupGiveawayBannerDropzone('gwDefaultBanner', 'gwDefaultBannerFileInput', 'gwDefaultBannerUploadBtn', 'gwDefaultBannerClearBtn', 'gwDefaultBannerDropzone');















    const saveCfgBtn = document.getElementById('gwSaveConfigBtn');







    if (saveCfgBtn) saveCfgBtn.addEventListener('click', saveGwConfig);















    const autoProvBtn = document.getElementById('gwAutoProvisionBtn');







    if (autoProvBtn) autoProvBtn.addEventListener('click', autoProvisionGwHub);















    const createHeaderBtn = document.getElementById('gwCreateHeaderEmojiBtn');
    const createHeaderPickerBtn = document.getElementById('gwCreateHeaderEmojiPickerBtn');
    const createHeaderInput = document.getElementById('gwCreateHeaderEmojiInput');

    const handleCreateHeaderEmojiPick = (targetBtn) => {
        openEmojiPicker(targetBtn, (chosenEmoji) => {
            if (!chosenEmoji) return;
            if (createHeaderInput) {
                createHeaderInput.value = chosenEmoji;
                createHeaderInput.dataset.userModified = 'true';
            }
            const prev = document.getElementById('gwCreateHeaderEmojiPreview');
            if (prev) prev.innerHTML = renderEmojiHtmlOrChar(chosenEmoji, 20);
            updateGwPreview();
        });
    };

    if (createHeaderBtn) createHeaderBtn.addEventListener('click', (e) => { e.preventDefault(); handleCreateHeaderEmojiPick(createHeaderBtn); });
    if (createHeaderPickerBtn) createHeaderPickerBtn.addEventListener('click', (e) => { e.preventDefault(); handleCreateHeaderEmojiPick(createHeaderPickerBtn); });
    if (createHeaderInput) {
        createHeaderInput.addEventListener('input', () => {
            createHeaderInput.dataset.userModified = 'true';
            const val = createHeaderInput.value.trim() || '🎉';
            const prev = document.getElementById('gwCreateHeaderEmojiPreview');
            if (prev) prev.innerHTML = renderEmojiHtmlOrChar(val, 20);
            updateGwPreview();
        });
    }

    const launchBtn = document.getElementById('gwLaunchBtn');







    if (launchBtn) launchBtn.addEventListener('click', launchGiveaway);















    // Emoji input live preview listeners







    ['gwEmojiHeader', 'gwEmojiPrize', 'gwEmojiParticipants', 'gwEmojiHost', 'gwEmojiWinners', 'gwEmojiEntries', 'gwEmojiEnds', 'gwEmojiEnded', 'gwEmojiBullet'].forEach(id => {







        const el = document.getElementById(id);







        if (el) el.addEventListener('input', updateGwPreview);







    });















    // Universal Visual Emoji Selectors for custom giveaway icons







    const bindGwEmojiTile = (id) => {







        const btn = document.getElementById(id + 'Btn');







        const visual = document.getElementById(id + 'Visual');







        const trigger = (e) => {
            e.preventDefault();
            e.stopPropagation();
            const targetBtn = btn || visual;
            openEmojiPicker(targetBtn, async (chosenEmoji) => {
                if (!chosenEmoji) return;
                setGwEmojiVisual(id, chosenEmoji);
                updateGwPreview();
                try {
                    if (currentGuildId) {
                        const localCfg = JSON.parse(localStorage.getItem('friday_gw_cfg_' + currentGuildId) || '{}');
                        const key = id.replace('gwEmoji', 'emoji_').toLowerCase();
                        localCfg[key] = chosenEmoji;
                        localStorage.setItem('friday_gw_cfg_' + currentGuildId, JSON.stringify(localCfg));
                    }
                } catch (e) {}
                await saveGwConfig(true);
            });
        };

        if (btn) btn.addEventListener('click', trigger);







        if (visual) visual.addEventListener('click', trigger);







    };















    ['gwEmojiHeader', 'gwEmojiPrize', 'gwEmojiParticipants', 'gwEmojiHost', 'gwEmojiWinners', 'gwEmojiEntries', 'gwEmojiEnds', 'gwEmojiEnded', 'gwEmojiBullet'].forEach(bindGwEmojiTile);















    ['gwWinnerPing', 'gwRerollPing'].forEach(id => {







        const el = document.getElementById(id);







        if (el) el.addEventListener('input', updateGwWinnerPreview);







    });















    const resetEmojisBtn = document.getElementById('gwResetEmojisBtn');







    if (resetEmojisBtn) {







        resetEmojisBtn.addEventListener('click', async () => {
            setGwEmojiVisual('gwEmojiHeader', '🎉');
            setGwEmojiVisual('gwEmojiPrize', '🎁');
            setGwEmojiVisual('gwEmojiParticipants', '👥');
            setGwEmojiVisual('gwEmojiHost', '👑');
            setGwEmojiVisual('gwEmojiWinners', '🏆');
            setGwEmojiVisual('gwEmojiEntries', '🎟️');
            setGwEmojiVisual('gwEmojiEnds', '⏳');
            setGwEmojiVisual('gwEmojiEnded', '🔒');
            setGwEmojiVisual('gwEmojiBullet', '•');
            try {
                if (currentGuildId) {
                    const localCfg = JSON.parse(localStorage.getItem('friday_gw_cfg_' + currentGuildId) || '{}');
                    localCfg.emoji_header = '🎉';
                    localCfg.emoji_prize = '🎁';
                    localCfg.emoji_participants = '👥';
                    localCfg.emoji_host = '👑';
                    localCfg.emoji_winners = '🏆';
                    localCfg.emoji_entries = '🎟️';
                    localCfg.emoji_ends = '⏳';
                    localCfg.emoji_ended = '🔒';
                    localCfg.emoji_bullet = '•';
                    localStorage.setItem('friday_gw_cfg_' + currentGuildId, JSON.stringify(localCfg));
                }
            } catch (e) {}
            await saveGwConfig(true);







            updateGwPreview();







            showToast("Reset to default giveaway emojis");







        });







    }















    // Set initial visual state for giveaway emojis (reads from cached server config first to prevent revert on refresh)
    try {
        const cachedStr = currentGuildId ? localStorage.getItem('friday_gw_cfg_' + currentGuildId) : null;
        const cached = cachedStr ? JSON.parse(cachedStr) : {};
        setGwEmojiVisual('gwEmojiHeader', cached.emoji_header || document.getElementById('gwEmojiHeader')?.value || '🎉');
        setGwEmojiVisual('gwEmojiPrize', cached.emoji_prize || document.getElementById('gwEmojiPrize')?.value || '🎁');
        setGwEmojiVisual('gwEmojiParticipants', cached.emoji_participants || document.getElementById('gwEmojiParticipants')?.value || '👥');
        setGwEmojiVisual('gwEmojiHost', cached.emoji_host || document.getElementById('gwEmojiHost')?.value || '👑');
        setGwEmojiVisual('gwEmojiWinners', cached.emoji_winners || document.getElementById('gwEmojiWinners')?.value || '🏆');
        setGwEmojiVisual('gwEmojiEntries', cached.emoji_entries || document.getElementById('gwEmojiEntries')?.value || '🎟️');
        setGwEmojiVisual('gwEmojiEnds', cached.emoji_ends || document.getElementById('gwEmojiEnds')?.value || '⏳');
        setGwEmojiVisual('gwEmojiEnded', cached.emoji_ended || document.getElementById('gwEmojiEnded')?.value || '🔒');
        setGwEmojiVisual('gwEmojiBullet', cached.emoji_bullet || document.getElementById('gwEmojiBullet')?.value || '•');
    } catch (e) {
        setGwEmojiVisual('gwEmojiHeader', document.getElementById('gwEmojiHeader')?.value || '🎉');
        setGwEmojiVisual('gwEmojiPrize', document.getElementById('gwEmojiPrize')?.value || '🎁');
        setGwEmojiVisual('gwEmojiParticipants', document.getElementById('gwEmojiParticipants')?.value || '👥');
        setGwEmojiVisual('gwEmojiHost', document.getElementById('gwEmojiHost')?.value || '👑');
        setGwEmojiVisual('gwEmojiWinners', document.getElementById('gwEmojiWinners')?.value || '🏆');
        setGwEmojiVisual('gwEmojiEntries', document.getElementById('gwEmojiEntries')?.value || '🎟️');
        setGwEmojiVisual('gwEmojiEnds', document.getElementById('gwEmojiEnds')?.value || '⏳');
        setGwEmojiVisual('gwEmojiEnded', document.getElementById('gwEmojiEnded')?.value || '🔒');
        setGwEmojiVisual('gwEmojiBullet', document.getElementById('gwEmojiBullet')?.value || '•');
    }















    // Announcement designer tab switching







    const tabWinBtn = document.getElementById('gwTabWinnerBtn');
    const tabReBtn = document.getElementById('gwTabRerollBtn');
    const tabPartsBtn = document.getElementById('gwTabParticipantsBtn');
    const tabLogsBtn = document.getElementById('gwTabLogsBtn');
    const tabReqsBtn = document.getElementById('gwTabRequestsBtn');
    const panelWin = document.getElementById('gwWinnerPanel');
    const panelRe = document.getElementById('gwRerollPanel');
    const panelParts = document.getElementById('gwParticipantsPanel');
    const panelLogs = document.getElementById('gwLogsPanel');
    const panelReqs = document.getElementById('gwRequestsPanel');

    const allGwTabs = [
        { btn: tabWinBtn, panel: panelWin, mode: 'winner', bg: 'rgba(245, 158, 11, 0.2)', border: 'rgba(245, 158, 11, 0.4)', color: '#fbbf24' },
        { btn: tabReBtn, panel: panelRe, mode: 'reroll', bg: 'rgba(245, 158, 11, 0.2)', border: 'rgba(245, 158, 11, 0.4)', color: '#fbbf24' },
        { btn: tabPartsBtn, panel: panelParts, mode: 'participants', bg: 'rgba(88, 101, 242, 0.2)', border: 'rgba(88, 101, 242, 0.4)', color: '#818cf8' },
        { btn: tabLogsBtn, panel: panelLogs, mode: 'logs', bg: 'rgba(234, 179, 8, 0.2)', border: 'rgba(234, 179, 8, 0.4)', color: '#facc15' },
        { btn: tabReqsBtn, panel: panelReqs, mode: 'requests', bg: 'rgba(59, 130, 246, 0.2)', border: 'rgba(59, 130, 246, 0.4)', color: '#60a5fa' }
    ];

    allGwTabs.forEach(item => {
        if (item.btn) {
            item.btn.addEventListener('click', () => {
                currentGwAnnouncementMode = item.mode;
                allGwTabs.forEach(other => {
                    if (other.btn) {
                        if (other === item) {
                            other.btn.style.background = other.bg;
                            other.btn.style.borderColor = other.border;
                            other.btn.style.color = other.color;
                        } else {
                            other.btn.style.background = '';
                            other.btn.style.borderColor = '';
                            other.btn.style.color = 'var(--text-secondary)';
                        }
                    }
                    if (other.panel) {
                        other.panel.style.display = (other === item) ? 'block' : 'none';
                    }
                });
                updateGwWinnerPreview();
            });
        }
    });















    // Input listeners for announcement live preview







    ['gwWinnerTitle', 'gwWinnerMessage', 'gwRerollTitle', 'gwRerollMessage'].forEach(id => {







        const el = document.getElementById(id);







        if (el) el.addEventListener('input', updateGwWinnerPreview);







    });















    // Direct hooks for Create & Launch description and prize emoji pickers







    const bindRichEditorEmojiBtn = (btnId, inputId) => {







        const btn = document.getElementById(btnId);







        if (!btn) return;







        btn.addEventListener('click', (e) => {







            e.preventDefault();







            e.stopPropagation();







            const richEl = document.getElementById(inputId + '_rich') || attachRichEmojiEditor(inputId);







            openEmojiPicker(btn, (chosenEmoji) => {







                if (!chosenEmoji) return;







                insertEmojiOrTextIntoRichEditor(richEl, chosenEmoji);







                updateGwPreview();







            });







        });







    };







    bindRichEditorEmojiBtn('gwDescEmojiBtn', 'gwDescInput');







    bindRichEditorEmojiBtn('gwPrizeEmojiBtn', 'gwPrizeInput');















        // Participants & Log & Request Announcement & Response Listeners
    [
        'gwParticipantsHeader', 'gwParticipantsEmpty', 'gwNoEntriesMessage',
        'gwLogCreatedTitle', 'gwLogCreatedMessage',
        'gwLogConcludedTitle', 'gwLogConcludedMessage',
        'gwLogRerollTitle', 'gwLogRerollMessage',
        'gwReqSubmittedMessage', 'gwReqApprovalTitle',
        'gwReqApprovalMessage', 'gwReqApprovedMessage', 'gwReqRejectedMessage'
    ].forEach(id => {
        const el = document.getElementById(id);
        if (el) el.addEventListener('input', updateGwWinnerPreview);
        const richEl = document.getElementById(id + '_rich');
        if (richEl) richEl.addEventListener('input', updateGwWinnerPreview);
    });

    const bindGwFieldEmoji = (btnId, inputId) => {
        const btn = document.getElementById(btnId);
        const input = document.getElementById(inputId);
        if (!btn || !input) return;
        btn.addEventListener('click', (e) => {
            e.preventDefault();
            e.stopPropagation();
            const richEl = document.getElementById(inputId + '_rich');
            if (richEl) {
                const sel = window.getSelection();
                if (sel && sel.rangeCount && richEl.contains(sel.anchorNode)) {
                    richEl._savedRange = sel.getRangeAt(0).cloneRange();
                }
                openEmojiPicker(btn, (chosen) => {
                    if (!chosen) return;
                    insertEmojiOrTextIntoRichEditor(richEl, chosen);
                    updateGwWinnerPreview();
                });
                return;
            }
            openEmojiPicker(btn, (chosen) => {
                if (!chosen) return;
                const start = input.selectionStart ?? input.value.length;
                const end = input.selectionEnd ?? input.value.length;
                input.value = input.value.substring(0, start) + chosen + input.value.substring(end);
                input.selectionStart = input.selectionEnd = start + chosen.length;
                updateGwWinnerPreview();
            });
        });
    };

    bindGwFieldEmoji('gwParticipantsHeaderEmojiBtn', 'gwParticipantsHeader');
    bindGwFieldEmoji('gwParticipantsEmptyEmojiBtn', 'gwParticipantsEmpty');
    bindGwFieldEmoji('gwNoEntriesMsgEmojiBtn', 'gwNoEntriesMessage');
    bindGwFieldEmoji('gwLogCreatedTitleEmojiBtn', 'gwLogCreatedTitle');
    bindGwFieldEmoji('gwLogCreatedMsgEmojiBtn', 'gwLogCreatedMessage');
    bindGwFieldEmoji('gwLogConcludedTitleEmojiBtn', 'gwLogConcludedTitle');
    bindGwFieldEmoji('gwLogConcludedMsgEmojiBtn', 'gwLogConcludedMessage');
    bindGwFieldEmoji('gwLogRerollTitleEmojiBtn', 'gwLogRerollTitle');
    bindGwFieldEmoji('gwLogRerollMsgEmojiBtn', 'gwLogRerollMessage');
    bindGwFieldEmoji('gwReqSubmittedMsgEmojiBtn', 'gwReqSubmittedMessage');
    bindGwFieldEmoji('gwReqApprovalTitleEmojiBtn', 'gwReqApprovalTitle');
    bindGwFieldEmoji('gwReqApprovalMsgEmojiBtn', 'gwReqApprovalMessage');
    bindGwFieldEmoji('gwReqApprovedMsgEmojiBtn', 'gwReqApprovedMessage');
    bindGwFieldEmoji('gwReqRejectedMsgEmojiBtn', 'gwReqRejectedMessage');

    const saveAnnounceBtn = document.getElementById('gwSaveAnnouncementBtn');







    if (saveAnnounceBtn) {







        saveAnnounceBtn.addEventListener('click', async () => {







            await saveGwConfig();







            showToast("✨ Winner & Reroll announcement formatting saved!");







        });







    }















    const resetAnnounceBtn = document.getElementById('gwResetWinnerTemplatesBtn');







    if (resetAnnounceBtn) {







        resetAnnounceBtn.addEventListener('click', () => {







            const defWinTitle = '🎉 GIVEAWAY CONCLUDED! 🎉';







            const defWinMsg = '> 🎊 Congratulations {winners}! You won **{prize}**! 🎁\n\n👑 **Hosted by:** {host}\n🎟️ **Entries:** {entries}\n🔗 **Jump to Giveaway:** {link}';







            const defReTitle = '🎲 GIVEAWAY REROLLED! 🎲';







            const defReMsg = '> 🥳 New winner selected! Congratulations {winners}! You won **{prize}**! 🎁\n\n🔗 **Jump to Giveaway:** {link}';















            ['gwWinnerTitle', 'gwWinnerMessage', 'gwRerollTitle', 'gwRerollMessage'].forEach(id => {







                const el = document.getElementById(id);







                if (el) {







                    if (id === 'gwWinnerTitle') el.value = defWinTitle;







                    if (id === 'gwWinnerMessage') el.value = defWinMsg;







                    if (id === 'gwRerollTitle') el.value = defReTitle;







                    if (id === 'gwRerollMessage') el.value = defReMsg;







                    if (typeof el._syncToRich === 'function') el._syncToRich();







                }







            });







            updateGwWinnerPreview();







            showToast("Reset to default announcement templates");







        });







    }















    // Ensure all rich editors in giveaways tab sync their initial HTML







    syncAllRichEmojiEditors();















    // Initial preview setup







    updateGwPreview();







    updateGwWinnerPreview();







}









// ==========================================
// MODULE 16: BIRTHDAY STUDIO & TRACKER
// ==========================================

window.birthdayData = {
    config: {},
    members: {},
    restricted: []
};
window.birthdayCurrentMonthFilter = 'all';

const BIRTHDAY_MONTH_NAMES = ['', 'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const BIRTHDAY_FULL_MONTHS = ['', 'January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];

async function populateBirthdaySelects(selectedFormChan, selectedWishChan, selectedRole) {
    const formChan = document.getElementById('birthdayFormChannelSelect');
    const wishChan = document.getElementById('birthdayWishChannelSelect');
    const roleSel = document.getElementById('birthdayRoleSelect');

    const curForm = selectedFormChan !== undefined ? selectedFormChan : (formChan ? formChan.value : '');
    const curWish = selectedWishChan !== undefined ? selectedWishChan : (wishChan ? wishChan.value : '');
    const curRole = selectedRole !== undefined ? selectedRole : (roleSel ? roleSel.value : '');

    // Ensure channels are loaded from API if empty
    if (!currentGuildChannels || currentGuildChannels.length === 0) {
        if (currentGuildId) {
            try {
                const cRes = await fetch(`/api/guild/${currentGuildId}/channels?t=${Date.now()}`);
                if (cRes.ok) currentGuildChannels = await cRes.json();
            } catch (e) {
                console.error('Failed to load guild channels:', e);
            }
        }
    }

    // Ensure roles are loaded from API if empty
    if (!currentGuildRoles || currentGuildRoles.length === 0) {
        if (currentGuildId) {
            try {
                const rRes = await fetch(`/api/guild/${currentGuildId}/roles?t=${Date.now()}`);
                if (rRes.ok) currentGuildRoles = await rRes.json();
            } catch (e) {
                console.error('Failed to load guild roles:', e);
            }
        }
    }

    if (formChan && typeof populateChannelDropdown === 'function' && Array.isArray(currentGuildChannels) && currentGuildChannels.length) {
        populateChannelDropdown(formChan, currentGuildChannels, curForm, 'Select channel for registration card...');
    } else if (formChan && Array.isArray(currentGuildChannels)) {
        let opts = '<option value="">Select channel for registration card...</option>';
        currentGuildChannels.forEach(c => {
            const isSel = String(c.id) === String(curForm) ? ' selected' : '';
            opts += `<option value="${c.id}"${isSel}># ${escapeHtml(c.name)}</option>`;
        });
        formChan.innerHTML = opts;
    }

    if (wishChan && typeof populateChannelDropdown === 'function' && Array.isArray(currentGuildChannels) && currentGuildChannels.length) {
        populateChannelDropdown(wishChan, currentGuildChannels, curWish, 'Select channel for birthday wishes...');
    } else if (wishChan && Array.isArray(currentGuildChannels)) {
        let opts = '<option value="">Select channel for birthday wishes...</option>';
        currentGuildChannels.forEach(c => {
            const isSel = String(c.id) === String(curWish) ? ' selected' : '';
            opts += `<option value="${c.id}"${isSel}># ${escapeHtml(c.name)}</option>`;
        });
        wishChan.innerHTML = opts;
    }

    if (roleSel && Array.isArray(currentGuildRoles)) {
        let opts = '<option value="">No automatic role</option>';
        currentGuildRoles.forEach(r => {
            if (r.name !== '@everyone') {
                const isSel = String(r.id) === String(curRole) ? ' selected' : '';
                opts += `<option value="${r.id}"${isSel}>${escapeHtml(r.name)}</option>`;
            }
        });
        roleSel.innerHTML = opts;
    }
}

async function loadBirthdayData() {
    if (!currentGuildId) return;
    try {
        const res = await fetch(`/api/guild/${currentGuildId}/birthdays?t=${Date.now()}`);
        const data = await res.json();
        if (!data || (!data.success && data.status !== 'success')) {
            console.error('Failed to load birthday data:', data);
            return;
        }

        window.birthdayData.config = data.config || {};
        
        // Handle members array or map
        if (Array.isArray(data.birthdays)) {
            const map = {};
            data.birthdays.forEach(m => { map[String(m.user_id)] = m; });
            window.birthdayData.members = map;
        } else if (Array.isArray(data.members)) {
            const map = {};
            data.members.forEach(m => { map[String(m.user_id)] = m; });
            window.birthdayData.members = map;
        } else {
            window.birthdayData.members = data.members || data.birthdays || {};
        }

        window.birthdayData.restricted = data.restricted || [];

        const cfg = window.birthdayData.config;

        // 1. Populate channels and roles with exact selected values
        await populateBirthdaySelects(cfg.form_channel_id, cfg.wish_channel_id, cfg.role_id);

        // 2. Populate form fields
        const masterToggle = document.getElementById('birthdayMasterToggle');
        if (masterToggle) masterToggle.checked = (cfg.enabled === true || cfg.enabled === 'true' || cfg.enabled === 1 || cfg.enabled === '1');

        const wishTime = document.getElementById('birthdayWishTimeInput');
        if (wishTime) {
            wishTime.value = cfg.wish_time || '00:00';
            updateBirthdayTimeBadge();
        }

        const tzSel = document.getElementById('birthdayTimezoneSelect');
        if (tzSel && cfg.timezone) tzSel.value = cfg.timezone;

        const mentionToggle = document.getElementById('birthdayMentionUserToggle');
        if (mentionToggle) mentionToggle.checked = cfg.mention_user !== false;

        const pingEveryToggle = document.getElementById('birthdayPingEveryoneToggle');
        if (pingEveryToggle) pingEveryToggle.checked = !!cfg.ping_everyone;

        const wishMsg = document.getElementById('birthdayWishMsgInput');
        if (wishMsg) {
            const rawMsg = (cfg.wish_message || "🎂 Happy Birthday {mention}! Let's celebrate! 🎉")
                .replace(/<span[^>]*>(.*?)<\/span>/gi, '$1')
                .replace(/<div[^>]*>(.*?)<\/div>/gi, '$1');
            wishMsg.value = rawMsg;
        }

        const embedTitle = document.getElementById('birthdayEmbedTitleInput');
        if (embedTitle) embedTitle.value = cfg.embed_title || '🎉 HAPPY BIRTHDAY, {user}! 🎂';

        const embedDesc = document.getElementById('birthdayEmbedDescInput');
        if (embedDesc) embedDesc.value = cfg.embed_description || cfg.embed_desc || 'Wishing a very Happy Birthday to {mention}! May your special day be filled with happiness, success, and endless joy! 🎈✨';

        const embedFooter = document.getElementById('birthdayEmbedFooterInput');
        if (embedFooter) embedFooter.value = cfg.embed_footer || 'Friday Birthday Engine • Wish them in chat!';

        const embedColor = cfg.embed_color || '#ff69b4';
        const colorInput = document.getElementById('birthdayEmbedColorInput');
        const colorPicker = document.getElementById('birthdayEmbedColorPicker');
        if (colorInput) colorInput.value = embedColor;
        if (colorPicker) colorPicker.value = embedColor;

        const bannerInput = document.getElementById('birthdayEmbedImageInput');
        if (bannerInput) bannerInput.value = cfg.embed_image || cfg.banner_url || '';

        const cardTitle = document.getElementById('birthdayCardTitleInput');
        if (cardTitle) cardTitle.value = cfg.form_card_title || '🎂 Member Birthday Registration';

        const cardDesc = document.getElementById('birthdayCardDescInput');
        if (cardDesc) cardDesc.value = cfg.form_card_desc || 'Click the button below to register your birthday! Friday will celebrate and deliver custom wishes on your special day! (Strict Privacy: Only Month & Day saved).';

        const cardBanner = document.getElementById('birthdayCardBannerInput');
        if (cardBanner) cardBanner.value = cfg.form_card_banner || '';

        if (typeof syncAllRichEmojiEditors === 'function') {
            syncAllRichEmojiEditors();
        }

        renderBirthdayMembers();
        renderBirthdayRestricted();
        updateBirthdayPreview();
    } catch (err) {
        console.error('Error loading birthday data:', err);
    }
}

function renderBirthdayMembers() {
    const listEl = document.getElementById('birthdayMembersList');
    const badgeEl = document.getElementById('birthdayCountBadge') || document.getElementById('birthdayTotalCountBadge');
    if (!listEl) return;

    const membersMap = window.birthdayData.members || {};
    const uids = Object.keys(membersMap);
    if (badgeEl) badgeEl.textContent = uids.length;

    const filterMonth = window.birthdayCurrentMonthFilter || 'all';
    const search = (document.getElementById('birthdaySearchInput')?.value || '').toLowerCase().trim();

    let filtered = [];
    uids.forEach(uid => {
        const m = membersMap[uid];
        if (!m) return;
        if (filterMonth !== 'all' && String(m.month) !== String(filterMonth)) {
            return;
        }
        if (search) {
            const nameMatch = (m.user_name || '').toLowerCase().includes(search);
            const idMatch = String(m.user_id || uid).includes(search);
            if (!nameMatch && !idMatch) return;
        }
        filtered.push(m);
    });

    filtered.sort((a, b) => {
        const mA = parseInt(a.month, 10) || 0;
        const mB = parseInt(b.month, 10) || 0;
        if (mA !== mB) return mA - mB;
        const dA = parseInt(a.day, 10) || 0;
        const dB = parseInt(b.day, 10) || 0;
        if (dA !== dB) return dA - dB;
        return (a.user_name || '').localeCompare(b.user_name || '');
    });

    if (filtered.length === 0) {
        listEl.innerHTML = `
            <div style="padding: 36px 16px; text-align: center; color: #94a3b8; font-size: 13px;">
                <div style="font-size: 28px; margin-bottom: 8px;">🎂</div>
                <div style="font-weight: 600; color: #cbd5e1;">No registered birthdays found</div>
                <div style="font-size: 12px; margin-top: 4px; color: #64748b;">
                    ${uids.length === 0 ? 'Deploy the registration card in your server to let members register!' : 'No members matched the selected filter or search term.'}
                </div>
            </div>
        `;
        return;
    }

    let html = '';
    filtered.forEach(m => {
        const uid = String(m.user_id);
        const name = escapeHtml(m.user_name || 'Member ' + uid);
        const monthNum = parseInt(m.month, 10) || 1;
        const dayNum = parseInt(m.day, 10) || 1;
        const monthStr = BIRTHDAY_MONTH_NAMES[monthNum] || ('M' + monthNum);
        const dayStr = String(dayNum).padStart(2, '0');
        const regDate = m.registered_at ? new Date(m.registered_at).toLocaleDateString() : 'Registered';
        const avatarUrl = m.avatar_url || `https://cdn.discordapp.com/embed/avatars/${(parseInt(uid.slice(-2) || '0', 10) % 5)}.png`;
        const safeName = (m.user_name || '').replace(/'/g, "\'").replace(/"/g, '&quot;');

        html += `
            <div class="birthday-member-row">
                <div class="birthday-member-info">
                    <img src="${avatarUrl}" class="birthday-member-avatar" onerror="this.src='https://cdn.discordapp.com/embed/avatars/0.png'" alt="Avatar">
                    <div>
                        <div class="birthday-member-name">${name}</div>
                        <div class="birthday-member-meta">ID: ${uid} • Registered ${regDate}</div>
                    </div>
                </div>
                <div class="birthday-member-actions">
                    <span class="birthday-date-badge">🎂 ${monthStr} ${dayStr}</span>
                    <button type="button" class="btn-action-secondary" onclick="openBirthdayEditModal('${uid}', ${monthNum}, ${dayNum}, '${safeName}')" style="height: 30px; padding: 0 10px; font-size: 12px; display: inline-flex; align-items: center; gap: 4px;">
                        ✏️ Edit
                    </button>
                    <button type="button" class="btn-action-danger" onclick="deleteBirthdayMember('${uid}', '${safeName}')" style="height: 30px; padding: 0 10px; font-size: 12px; display: inline-flex; align-items: center; gap: 4px; background: rgba(239, 68, 68, 0.15); border: 1px solid rgba(239, 68, 68, 0.4); color: #f87171; border-radius: 6px; cursor: pointer;">
                        🗑️ Delete & Lock
                    </button>
                </div>
            </div>
        `;
    });
    listEl.innerHTML = html;
}

function updateBirthdayTimeBadge() {
    const timeInput = document.getElementById('birthdayWishTimeInput');
    const badge = document.getElementById('birthdayTimeReadableBadge');
    if (!badge || !timeInput) return;

    const val = (timeInput.value || '00:00').trim();
    let parts = val.split(':');
    let h = parseInt(parts[0], 10) || 0;
    let m = parseInt(parts[1], 10) || 0;
    h = Math.max(0, Math.min(23, h));
    m = Math.max(0, Math.min(59, m));

    const period = h >= 12 ? 'PM' : 'AM';
    let h12 = h % 12;
    if (h12 === 0) h12 = 12;
    const mStr = String(m).padStart(2, '0');

    let desc = '';
    if (h === 0 && m === 0) {
        desc = 'Midnight';
    } else if (h === 12 && m === 0) {
        desc = 'Noon';
    } else if (h >= 5 && h < 12) {
        desc = 'Morning';
    } else if (h >= 12 && h < 17) {
        desc = 'Afternoon';
    } else if (h >= 17 && h < 21) {
        desc = 'Evening';
    } else {
        desc = 'Night';
    }

    badge.innerHTML = `⏰ ${h12}:${mStr} ${period} (${desc})`;
}

function renderBirthdayRestricted() {
    const listEl = document.getElementById('birthdayRestrictedList');
    const badgeEl = document.getElementById('birthdayRestrictedCountBadge');
    if (!listEl) return;

    const restrictedList = window.birthdayData.restricted || [];
    if (badgeEl) badgeEl.textContent = restrictedList.length;

    if (restrictedList.length === 0) {
        listEl.innerHTML = `
            <div style="padding: 16px; text-align: center; color: #64748b; font-size: 12px;">
                No members currently locked from registration.
            </div>
        `;
        return;
    }

    let html = '';
    restrictedList.forEach(item => {
        const uid = typeof item === 'object' && item !== null ? String(item.user_id) : String(item);
        const name = typeof item === 'object' && item !== null && item.user_name ? item.user_name : ('User ' + uid);
        let defaultIdx = 0;
        try {
            defaultIdx = parseInt(uid.slice(-2) || '0', 10) % 5;
        } catch (e) {
            defaultIdx = 0;
        }
        const avatarUrl = (typeof item === 'object' && item !== null && item.avatar_url) ? item.avatar_url : `https://cdn.discordapp.com/embed/avatars/${defaultIdx}.png`;
        const safeName = (name || '').replace(/'/g, "\\'").replace(/"/g, '&quot;');

        html += `
            <div class="birthday-locked-item">
                <div style="display: flex; align-items: center; gap: 10px; min-width: 0; flex: 1;">
                    <img src="${avatarUrl}" class="birthday-member-avatar" onerror="this.src='https://cdn.discordapp.com/embed/avatars/0.png'" alt="Avatar">
                    <div style="min-width: 0;">
                        <div style="display: flex; align-items: center; gap: 8px;">
                            <span class="birthday-member-name">${escapeHtml(name)}</span>
                            <span style="font-size: 10px; font-weight: 700; background: rgba(239, 68, 68, 0.2); color: #f87171; border: 1px solid rgba(239, 68, 68, 0.4); padding: 1px 6px; border-radius: 4px;">🔒 Locked</span>
                        </div>
                        <div class="birthday-member-meta">ID: ${uid} • Anti-exploit lock active (cannot self-register)</div>
                    </div>
                </div>
                <button type="button" class="btn-action-secondary" onclick="unlockBirthdayMember('${escapeHtml(uid)}', '${safeName}')" style="height: 30px; padding: 0 12px; font-size: 11.5px; border-color: rgba(59, 130, 246, 0.4); color: #60a5fa; flex-shrink: 0; display: inline-flex; align-items: center; gap: 6px;">
                    🔓 Unlock / Allow Re-register
                </button>
            </div>
        `;
    });
    listEl.innerHTML = html;
}

function updateBirthdayPreview() {
    // ── 1. Birthday Wish Simulator ──
    const mentionUser = document.getElementById('birthdayMentionUserToggle')?.checked !== false;
    const pingEveryone = document.getElementById('birthdayPingEveryoneToggle')?.checked || false;

    const wishRich = document.getElementById('birthdayWishMsgInput_rich');
    const rawWishMsg = (wishRich ? richHtmlToRawMarkdown(wishRich) : document.getElementById('birthdayWishMsgInput')?.value) || '';

    const titleRich = document.getElementById('birthdayEmbedTitleInput_rich');
    const rawTitle = (titleRich ? richHtmlToRawMarkdown(titleRich) : document.getElementById('birthdayEmbedTitleInput')?.value) || '';

    const descRich = document.getElementById('birthdayEmbedDescInput_rich');
    const rawDesc = (descRich ? richHtmlToRawMarkdown(descRich) : document.getElementById('birthdayEmbedDescInput')?.value) || '';

    const footerRich = document.getElementById('birthdayEmbedFooterInput_rich');
    const rawFooter = (footerRich ? richHtmlToRawMarkdown(footerRich) : document.getElementById('birthdayEmbedFooterInput')?.value) || '';

    const embedColor = document.getElementById('birthdayEmbedColorInput')?.value || '#ff69b4';
    const bannerUrl = (document.getElementById('birthdayEmbedImageInput')?.value || '').trim();

    // Update timestamp in simulator header
    const timeVal = (document.getElementById('birthdayWishTimeInput')?.value || '00:00').trim();
    const tParts = timeVal.split(':');
    let th = parseInt(tParts[0], 10) || 0;
    let tm = parseInt(tParts[1], 10) || 0;
    th = Math.max(0, Math.min(23, th));
    tm = Math.max(0, Math.min(59, tm));
    const tPer = th >= 12 ? 'PM' : 'AM';
    let th12 = th % 12;
    if (th12 === 0) th12 = 12;
    const tmStr = String(tm).padStart(2, '0');
    const timeTextEl = document.getElementById('previewBirthdayWishTimestamp');
    if (timeTextEl) {
        timeTextEl.textContent = `Today at ${th12}:${tmStr} ${tPer}`;
    }

    const headerEl = document.getElementById('previewBirthdayWishHeader');
    if (headerEl) {
        let lines = [];
        if (pingEveryone) lines.push('@everyone');
        
        let msg = (rawWishMsg || "🎂 Happy Birthday {mention}! Let's celebrate! 🎉")
            .replace(/\{mention\}/g, '@Member')
            .replace(/\{user\}/g, 'Member')
            .replace(/\{server\}/g, 'Server');

        if (mentionUser && !msg.includes('@Member')) {
            lines.push('@Member');
        }

        lines.push(msg);
        const fullMarkdown = lines.join('\n');
        headerEl.innerHTML = typeof renderDiscordMarkdown === 'function' ? renderDiscordMarkdown(fullMarkdown) : escapeHtml(fullMarkdown);
    }

    const cardEl = document.getElementById('previewBirthdayEmbed');
    if (cardEl) {
        cardEl.style.borderLeftColor = embedColor;
    }

    const titleEl = document.getElementById('previewBirthdayEmbedTitle');
    if (titleEl) {
        let t = cleanTitleMarkdown((rawTitle || '🎉 HAPPY BIRTHDAY, {user}! 🎂').replace(/\{user\}/g, 'Member').replace(/\{mention\}/g, '@Member'));
        titleEl.innerHTML = typeof renderDiscordMarkdown === 'function' ? renderDiscordMarkdown(t) : escapeHtml(t);
    }

    const descEl = document.getElementById('previewBirthdayEmbedDesc');
    if (descEl) {
        let d = (rawDesc || 'Wishing a very Happy Birthday to {mention}! May your special day be filled with happiness, success, and endless joy! 🎈✨')
            .replace(/\{mention\}/g, '@Member')
            .replace(/\{user\}/g, 'Member')
            .replace(/\{server\}/g, 'Server');
        descEl.innerHTML = typeof renderDiscordMarkdown === 'function' ? renderDiscordMarkdown(d) : escapeHtml(d);
    }

    const footerEl = document.getElementById('previewBirthdayFooter');
    if (footerEl) {
        let f = rawFooter || 'Friday Birthday Engine • Wish them in chat!';
        footerEl.innerHTML = typeof renderDiscordMarkdown === 'function' ? renderDiscordMarkdown(f) : escapeHtml(f);
    }

    const bannerEl = document.getElementById('previewBirthdayBanner');
    if (bannerEl) {
        if (bannerUrl) {
            bannerEl.onerror = () => { bannerEl.style.display = 'none'; };
            bannerEl.onload = () => { bannerEl.style.display = 'block'; };
            bannerEl.src = bannerUrl;
            bannerEl.style.display = 'block';
        } else {
            bannerEl.src = '';
            bannerEl.style.display = 'none';
        }
    }

    // ── 2. Registration Card Simulator (Form Channel) ──
    const cardTitleEl = document.getElementById('previewBirthdayCardTitle');
    const cardTitleRich = document.getElementById('birthdayCardTitleInput_rich');
    const rawCardTitle = (cardTitleRich ? richHtmlToRawMarkdown(cardTitleRich) : document.getElementById('birthdayCardTitleInput')?.value) || '🎂 Member Birthday Registration';
    if (cardTitleEl) {
        let t = cleanTitleMarkdown(rawCardTitle);
        cardTitleEl.innerHTML = typeof renderDiscordMarkdown === 'function' ? renderDiscordMarkdown(t) : escapeHtml(t);
    }

    const cardDescEl = document.getElementById('previewBirthdayCardDesc');
    const cardDescRich = document.getElementById('birthdayCardDescInput_rich');
    const rawCardDesc = (cardDescRich ? richHtmlToRawMarkdown(cardDescRich) : document.getElementById('birthdayCardDescInput')?.value) || '';
    if (cardDescEl) {
        cardDescEl.innerHTML = typeof renderDiscordMarkdown === 'function' ? renderDiscordMarkdown(rawCardDesc) : escapeHtml(rawCardDesc);
    }

    const cardBannerEl = document.getElementById('previewBirthdayCardBanner');
    const cardBannerUrl = (document.getElementById('birthdayCardBannerInput')?.value || '').trim();
    if (cardBannerEl) {
        if (cardBannerUrl) {
            cardBannerEl.onerror = () => { cardBannerEl.style.display = 'none'; };
            cardBannerEl.onload = () => { cardBannerEl.style.display = 'block'; };
            cardBannerEl.src = cardBannerUrl;
            cardBannerEl.style.display = 'block';
        } else {
            cardBannerEl.src = '';
            cardBannerEl.style.display = 'none';
        }
    }
}

async function saveBirthdaySettings() {
    if (!currentGuildId) return;
    const saveBtn = document.getElementById('saveBirthdayConfigBtn');
    const origHtml = saveBtn ? saveBtn.innerHTML : '';
    if (saveBtn) {
        saveBtn.disabled = true;
        saveBtn.innerHTML = 'Saving...';
    }

    const payload = {
        enabled: document.getElementById('birthdayMasterToggle')?.checked || false,
        form_channel_id: document.getElementById('birthdayFormChannelSelect')?.value || '',
        wish_channel_id: document.getElementById('birthdayWishChannelSelect')?.value || '',
        role_id: document.getElementById('birthdayRoleSelect')?.value || '',
        wish_time: document.getElementById('birthdayWishTimeInput')?.value || '00:00',
        timezone: document.getElementById('birthdayTimezoneSelect')?.value || 'Asia/Kolkata',
        mention_user: document.getElementById('birthdayMentionUserToggle')?.checked !== false,
        ping_everyone: document.getElementById('birthdayPingEveryoneToggle')?.checked || false,
        wish_message: document.getElementById('birthdayWishMsgInput')?.value || '',
        embed_title: document.getElementById('birthdayEmbedTitleInput')?.value || '',
        embed_description: document.getElementById('birthdayEmbedDescInput')?.value || '',
        embed_footer: document.getElementById('birthdayEmbedFooterInput')?.value || '',
        embed_color: document.getElementById('birthdayEmbedColorInput')?.value || '#ff69b4',
        embed_image: document.getElementById('birthdayEmbedImageInput')?.value || '',
        form_card_title: document.getElementById('birthdayCardTitleInput')?.value || '',
        form_card_desc: document.getElementById('birthdayCardDescInput')?.value || '',
        form_card_banner: document.getElementById('birthdayCardBannerInput')?.value || ''
    };

    try {
        const res = await fetch(`/api/guild/${currentGuildId}/birthdays/config`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        const data = await res.json();
        if (data && (data.success || data.status === 'success')) {
            showNotification('Birthday Studio settings saved successfully!', 'success');
            window.birthdayData.config = data.config || payload;
        } else {
            showNotification(data.error || data.message || 'Failed to save birthday settings.', 'error');
        }
    } catch (err) {
        console.error('Error saving birthday config:', err);
        showNotification('Network error saving settings.', 'error');
    } finally {
        if (saveBtn) {
            saveBtn.disabled = false;
            saveBtn.innerHTML = origHtml;
        }
    }
}

async function deployBirthdayForm() {
    if (!currentGuildId) return;
    const deployBtn = document.getElementById('deployBirthdayFormBtn');
    const origText = deployBtn ? deployBtn.innerHTML : '';
    if (deployBtn) {
        deployBtn.disabled = true;
        deployBtn.innerHTML = 'Deploying...';
    }

    try {
        const res = await fetch(`/api/guild/${currentGuildId}/birthdays/post-form`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' }
        });
        const data = await res.json();
        if (data && (data.success || data.status === 'success')) {
            showNotification(data.message || 'Birthday registration card posted successfully!', 'success');
        } else {
            showNotification(data.error || data.message || 'Failed to deploy registration card.', 'error');
        }
    } catch (err) {
        console.error('Error deploying birthday form:', err);
        showNotification('Network error deploying form.', 'error');
    } finally {
        if (deployBtn) {
            deployBtn.disabled = false;
            deployBtn.innerHTML = origText;
        }
    }
}

async function testBirthdayWish() {
    if (!currentGuildId) return;
    const testBtn = document.getElementById('testBirthdayWishBtn');
    const origText = testBtn ? testBtn.innerHTML : '';
    if (testBtn) {
        testBtn.disabled = true;
        testBtn.innerHTML = 'Sending...';
    }

    try {
        const res = await fetch(`/api/guild/${currentGuildId}/birthdays/test`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' }
        });
        const data = await res.json();
        if (data && (data.success || data.status === 'success')) {
            showNotification(data.message || 'Test birthday wish sent successfully!', 'success');
        } else {
            showNotification(data.error || data.message || 'Failed to send test birthday wish.', 'error');
        }
    } catch (err) {
        console.error('Error testing birthday wish:', err);
        showNotification('Network error sending test wish.', 'error');
    } finally {
        if (testBtn) {
            testBtn.disabled = false;
            testBtn.innerHTML = origText;
        }
    }
}

function openBirthdayEditModal(userId, month, day, userName) {
    const modal = document.getElementById('birthdayEditModal');
    if (!modal) return;
    document.getElementById('modalBirthdayUserId').value = userId;
    document.getElementById('modalBirthdayUserText').innerText = `Member: ${userName || userId} (${userId})`;
    document.getElementById('modalBirthdayMonthSelect').value = String(month || 1);
    document.getElementById('modalBirthdayDayInput').value = day || 1;
    modal.style.display = 'flex';
}

async function saveBirthdayModal() {
    if (!currentGuildId) return;
    const userId = document.getElementById('modalBirthdayUserId')?.value;
    const month = parseInt(document.getElementById('modalBirthdayMonthSelect')?.value, 10);
    const day = parseInt(document.getElementById('modalBirthdayDayInput')?.value, 10);

    if (!userId || !month || !day || day < 1 || day > 31) {
        showNotification('Please enter a valid month and day.', 'warning');
        return;
    }

    try {
        const res = await fetch(`/api/guild/${currentGuildId}/birthdays/member/edit`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ user_id: userId, month: month, day: day })
        });
        const data = await res.json();
        if (data && (data.success || data.status === 'success')) {
            showNotification('Member birthday updated successfully!', 'success');
            if (window.birthdayData.members[userId]) {
                window.birthdayData.members[userId].month = month;
                window.birthdayData.members[userId].day = day;
            }
            renderBirthdayMembers();
            const modal = document.getElementById('birthdayEditModal');
            if (modal) modal.style.display = 'none';
        } else {
            showNotification(data.error || data.message || 'Failed to update member birthday.', 'error');
        }
    } catch (err) {
        console.error('Error editing member birthday:', err);
        showNotification('Network error updating member birthday.', 'error');
    }
}

async function deleteBirthdayMember(userId, userName) {
    if (!currentGuildId) return;
    if (!confirm(`Are you sure you want to remove the birthday for ${userName || userId}?\n\nThis will remove their birthday and lock them from self-registering again until staff unlocks them.`)) {
        return;
    }

    try {
        const res = await fetch(`/api/guild/${currentGuildId}/birthdays/member/delete`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ user_id: userId })
        });
        const data = await res.json();
        if (data && (data.success || data.status === 'success')) {
            showNotification('Member birthday removed and locked from self-registration.', 'success');
            const memObj = window.birthdayData.members[userId];
            const memAvatar = memObj ? memObj.avatar_url : '';
            delete window.birthdayData.members[userId];
            const exists = (window.birthdayData.restricted || []).some(x => {
                const xid = typeof x === 'object' && x !== null ? x.user_id : x;
                return String(xid) === String(userId);
            });
            if (!exists) {
                window.birthdayData.restricted.push({
                    user_id: userId,
                    user_name: userName || (memObj ? memObj.user_name : `User ${userId}`),
                    avatar_url: memAvatar
                });
            }
            renderBirthdayMembers();
            renderBirthdayRestricted();
        } else {
            showNotification(data.error || data.message || 'Failed to remove member birthday.', 'error');
        }
    } catch (err) {
        console.error('Error deleting member birthday:', err);
        showNotification('Network error removing member birthday.', 'error');
    }
}

async function unlockBirthdayMember(userId, userName) {
    if (!currentGuildId) return;
    try {
        const res = await fetch(`/api/guild/${currentGuildId}/birthdays/member/unlock`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ user_id: userId })
        });
        const data = await res.json();
        if (data && (data.success || data.status === 'success')) {
            showNotification(`Member ${userName || userId} unlocked! They can now register their birthday again.`, 'success');
            window.birthdayData.restricted = (window.birthdayData.restricted || []).filter(item => {
                const id = typeof item === 'object' && item !== null ? item.user_id : item;
                return String(id) !== String(userId);
            });
            renderBirthdayRestricted();
        } else {
            showNotification(data.error || data.message || 'Failed to unlock member.', 'error');
        }
    } catch (err) {
        console.error('Error unlocking member:', err);
        showNotification('Network error unlocking member.', 'error');
    }
}

async function handleBirthdayUploadGeneric(file, targetInputId) {
    if (!currentGuildId) {
        showNotification('Please select a server first.', 'error');
        return;
    }
    if (!file) return;

    if (file.size > 20 * 1024 * 1024) {
        showNotification('File is too large. Maximum size is 20MB.', 'error');
        return;
    }

    const formData = new FormData();
    formData.append('banner_file', file);
    try {
        showNotification('Uploading image/GIF banner...', 'info');
        const res = await fetch(`/api/guild/${currentGuildId}/birthdays/upload-banner`, {
            method: 'POST',
            body: formData
        });
        const data = await res.json();
        if (data && (data.success || data.status === 'success')) {
            const inputEl = document.getElementById(targetInputId);
            if (inputEl) {
                inputEl.value = data.url || data.banner_url;
                inputEl.dispatchEvent(new Event('input'));
            }
            updateBirthdayPreview();
            showNotification('Banner uploaded successfully!', 'success');
        } else {
            showNotification(data.error || data.message || 'Failed to upload banner.', 'error');
        }
    } catch (err) {
        console.error('Banner upload error:', err);
        showNotification('Network error uploading banner.', 'error');
    }
}

function setupBirthdayEvents() {
    const masterToggle = document.getElementById('birthdayMasterToggle');
    if (masterToggle && !masterToggle.dataset.eventsBound) {
        masterToggle.dataset.eventsBound = "true";
        masterToggle.addEventListener('change', async () => {
            if (!currentGuildId) return;
            const isEnabled = masterToggle.checked;
            try {
                const res = await fetch(`/api/guild/${currentGuildId}/birthdays/toggle`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ enabled: isEnabled })
                });
                const data = await res.json();
                if (data && data.success) {
                    if (window.birthdayData && window.birthdayData.config) {
                        window.birthdayData.config.enabled = isEnabled;
                    }
                    showToast(isEnabled ? "🎂 Birthday system enabled!" : "⏸️ Birthday system paused.");
                } else {
                    masterToggle.checked = !isEnabled;
                    showToast(data.error || "Failed to toggle birthday system.", "error");
                }
            } catch (err) {
                masterToggle.checked = !isEnabled;
                showToast("Network error while toggling birthday system.", "error");
            }
        });
    }

    const saveBtn = document.getElementById('saveBirthdayConfigBtn');
    if (saveBtn) saveBtn.onclick = saveBirthdaySettings;

    const deployBtn = document.getElementById('deployBirthdayFormBtn');
    if (deployBtn) deployBtn.onclick = deployBirthdayForm;

    const testBtn = document.getElementById('testBirthdayWishBtn');
    if (testBtn) testBtn.onclick = testBirthdayWish;

    // Month filter tabs
    document.querySelectorAll('.birthday-month-tab').forEach(tab => {
        tab.onclick = () => {
            document.querySelectorAll('.birthday-month-tab').forEach(t => t.classList.remove('active'));
            tab.classList.add('active');
            window.birthdayCurrentMonthFilter = tab.getAttribute('data-month');
            renderBirthdayMembers();
        };
    });

    const searchInput = document.getElementById('birthdaySearchInput');
    if (searchInput) {
        searchInput.oninput = () => {
            renderBirthdayMembers();
        };
    }

    const colorInput = document.getElementById('birthdayEmbedColorInput');
    const colorPicker = document.getElementById('birthdayEmbedColorPicker');
    if (colorInput && colorPicker) {
        colorPicker.oninput = () => {
            colorInput.value = colorPicker.value;
            updateBirthdayPreview();
        };
        colorInput.oninput = () => {
            if (/^#[0-9A-Fa-f]{6}$/.test(colorInput.value)) {
                colorPicker.value = colorInput.value;
            }
            updateBirthdayPreview();
        };
    }

    // Live preview sync for Wish inputs
    const previewInputs = [
        'birthdayWishMsgInput',
        'birthdayEmbedTitleInput',
        'birthdayEmbedDescInput',
        'birthdayEmbedFooterInput',
        'birthdayEmbedImageInput',
        'birthdayCardTitleInput',
        'birthdayCardDescInput',
        'birthdayCardBannerInput'
    ];
    previewInputs.forEach(id => {
        const el = document.getElementById(id);
        if (el) {
            el.addEventListener('input', updateBirthdayPreview);
        }
    });

    const toggleInputs = [
        'birthdayMentionUserToggle',
        'birthdayPingEveryoneToggle'
    ];
    toggleInputs.forEach(id => {
        const el = document.getElementById(id);
        if (el) {
            el.addEventListener('change', updateBirthdayPreview);
        }
    });

    // Wish Banner local file upload
    const wishUploadBtn = document.getElementById('birthdayBannerUploadBtn');
    const wishFileEl = document.getElementById('birthdayBannerFileInput');
    if (wishUploadBtn && wishFileEl) {
        wishUploadBtn.onclick = () => wishFileEl.click();
    }
    if (wishFileEl) {
        wishFileEl.onchange = () => {
            if (wishFileEl.files && wishFileEl.files[0]) {
                handleBirthdayUploadGeneric(wishFileEl.files[0], 'birthdayEmbedImageInput');
                wishFileEl.value = '';
            }
        };
    }
    const wishClearBtn = document.getElementById('birthdayBannerClearBtn');
    if (wishClearBtn) {
        wishClearBtn.onclick = () => {
            const input = document.getElementById('birthdayEmbedImageInput');
            if (input) input.value = '';
            updateBirthdayPreview();
        };
    }

    // Card Banner local file upload
    const cardUploadBtn = document.getElementById('birthdayCardBannerUploadBtn');
    const cardFileEl = document.getElementById('birthdayCardBannerFileInput');
    if (cardUploadBtn && cardFileEl) {
        cardUploadBtn.onclick = () => cardFileEl.click();
    }
    if (cardFileEl) {
        cardFileEl.onchange = () => {
            if (cardFileEl.files && cardFileEl.files[0]) {
                handleBirthdayUploadGeneric(cardFileEl.files[0], 'birthdayCardBannerInput');
                cardFileEl.value = '';
            }
        };
    }
    const cardClearBtn = document.getElementById('birthdayCardBannerClearBtn');
    if (cardClearBtn) {
        cardClearBtn.onclick = () => {
            const input = document.getElementById('birthdayCardBannerInput');
            if (input) input.value = '';
            updateBirthdayPreview();
        };
    }

    // Wish delivery time live sync
    const wishTimeInput = document.getElementById('birthdayWishTimeInput');
    if (wishTimeInput) {
        wishTimeInput.addEventListener('input', () => {
            updateBirthdayTimeBadge();
            updateBirthdayPreview();
        });
        wishTimeInput.addEventListener('change', () => {
            updateBirthdayTimeBadge();
            updateBirthdayPreview();
        });
    }

    // Attach rich emoji editors
    if (typeof attachRichEmojiEditor === 'function') {
        attachRichEmojiEditor('birthdayWishMsgInput', true);
        attachRichEmojiEditor('birthdayEmbedTitleInput', true);
        attachRichEmojiEditor('birthdayEmbedDescInput', false);
        attachRichEmojiEditor('birthdayEmbedFooterInput', true);
        attachRichEmojiEditor('birthdayCardTitleInput', true);
        attachRichEmojiEditor('birthdayCardDescInput', false);
    }

    // Ensure all emoji picker buttons in Birthday studio open the rich emoji picker
    document.querySelectorAll('#birthdaysSection .resp-emoji-btn[data-target]').forEach(btn => {
        if (!btn.dataset.boundEmoji) {
            btn.dataset.boundEmoji = 'true';
            btn.addEventListener('click', (e) => {
                e.preventDefault();
                e.stopPropagation();
                const targetId = btn.getAttribute('data-target');
                const richEl = document.getElementById(targetId + '_rich');
                if (richEl) {
                    const sel = window.getSelection();
                    if (sel && sel.rangeCount && richEl.contains(sel.anchorNode)) {
                        richEl._savedRange = sel.getRangeAt(0).cloneRange();
                    }
                    if (typeof openEmojiPicker === 'function') {
                        openEmojiPicker(btn, (emojiVal) => {
                            if (!emojiVal) return;
                            insertEmojiOrTextIntoRichEditor(richEl, emojiVal);
                        });
                    }
                } else {
                    const targetEl = document.getElementById(targetId);
                    if (targetEl && typeof openEmojiPicker === 'function') {
                        openEmojiPicker(btn, (emojiVal) => {
                            if (!emojiVal) return;
                            targetEl.value = (targetEl.value || '') + emojiVal;
                            targetEl.dispatchEvent(new Event('input', { bubbles: true }));
                        });
                    }
                }
            });
        }
    });

    // Form Simulator interactive testing (Curved buttons & Confirmation box)
    const simRemoveBtn = document.getElementById('simRemoveBtn');
    const simDialog = document.getElementById('simBirthdayRemoveDialog');
    const simResultBox = document.getElementById('simBirthdayResultBox');
    const simConfirmDelBtn = document.getElementById('simConfirmDelBtn');
    const simCancelDelBtn = document.getElementById('simCancelDelBtn');
    const simRegisterBtn = document.getElementById('simRegisterBtn');

    if (simRemoveBtn && simDialog) {
        simRemoveBtn.onclick = () => {
            simDialog.style.display = simDialog.style.display === 'none' ? 'block' : 'none';
            if (simResultBox) simResultBox.style.display = 'none';
        };
    }

    if (simCancelDelBtn && simDialog) {
        simCancelDelBtn.onclick = () => {
            simDialog.style.display = 'none';
            if (simResultBox) {
                simResultBox.style.display = 'block';
                simResultBox.style.borderLeft = '4px solid #6366f1';
                simResultBox.style.background = '#2b2d31';
                simResultBox.innerHTML = `
                    <div style="font-weight: 700; color: #6366f1; font-size: 13px; margin-bottom: 4px;">◈ Action Cancelled</div>
                    <div style="color: #dbdee1; font-size: 12px;">Your birthday remains registered and safe. No changes were made.</div>
                `;
                setTimeout(() => { if (simResultBox) simResultBox.style.display = 'none'; }, 4000);
            }
        };
    }

    if (simConfirmDelBtn && simDialog) {
        simConfirmDelBtn.onclick = () => {
            simDialog.style.display = 'none';
            if (simResultBox) {
                simResultBox.style.display = 'block';
                simResultBox.style.borderLeft = '4px solid #f59e0b';
                simResultBox.style.background = '#2b2d31';
                simResultBox.innerHTML = `
                    <div style="font-weight: 700; color: #f59e0b; font-size: 13px; margin-bottom: 4px;">▲ Birthday Removed &amp; Locked</div>
                    <div style="color: #dbdee1; font-size: 12px;">Your birthday registration has been removed.<br>🔒 <strong>Notice:</strong> Profile locked to prevent re-registration loops. Contact bot owner to unlock.</div>
                `;
                setTimeout(() => { if (simResultBox) simResultBox.style.display = 'none'; }, 6000);
            }
        };
    }

    if (simRegisterBtn) {
        simRegisterBtn.onclick = () => {
            showNotification('In Discord, members click this button to open the private Month & Day registration modal.', 'info');
        };
    }

    // Modal buttons
    const closeMBtn = document.getElementById('closeBirthdayModalBtn');
    if (closeMBtn) {
        closeMBtn.onclick = () => {
            const modal = document.getElementById('birthdayEditModal');
            if (modal) modal.style.display = 'none';
        };
    }
    const saveMBtn = document.getElementById('saveBirthdayModalBtn');
    if (saveMBtn) saveMBtn.onclick = saveBirthdayModal;
}

// ==========================================
// ANNOUNCEMENTS: SCHEDULING & QUEUE
// ==========================================

function setupAnnouncementScheduling() {
    const scheduleToggle = document.getElementById('annScheduleToggle');
    const scheduleOptionsWrap = document.getElementById('annScheduleOptionsWrap');
    const broadcastBtnText = document.getElementById('annBroadcastBtnText');

    if (scheduleToggle) {
        scheduleToggle.onchange = () => {
            if (scheduleToggle.checked) {
                if (scheduleOptionsWrap) scheduleOptionsWrap.style.display = 'block';
                if (broadcastBtnText) broadcastBtnText.textContent = 'Schedule Announcement';
                // Set default datetime to 1 hour from now if empty, and enforce min date
                const dtInput = document.getElementById('annScheduleDateTimeInput');
                if (dtInput) {
                    const now = new Date();
                    const pad = (n) => String(n).padStart(2, '0');
                    dtInput.min = `${now.getFullYear()}-${pad(now.getMonth()+1)}-${pad(now.getDate())}T${pad(now.getHours())}:${pad(now.getMinutes())}`;
                    if (!dtInput.value) {
                        const d = new Date(Date.now() + 3600 * 1000);
                        dtInput.value = `${d.getFullYear()}-${pad(d.getMonth()+1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
                    }
                }
            } else {
                if (scheduleOptionsWrap) scheduleOptionsWrap.style.display = 'none';
                if (broadcastBtnText) broadcastBtnText.textContent = 'Broadcast Now';
            }
        };
    }

    const refreshBtn = document.getElementById('refreshScheduledAnnouncementsBtn');
    if (refreshBtn) {
        refreshBtn.onclick = loadScheduledAnnouncements;
    }
}

async function loadScheduledAnnouncements() {
    if (!currentGuildId) return;
    const listEl = document.getElementById('scheduledAnnouncementsList');
    if (!listEl) return;

    try {
        const res = await fetch(`/api/guild/${currentGuildId}/announcements/scheduled?t=${Date.now()}`);
        const data = await res.json();
        const queue = (data && data.scheduled) || [];

        if (queue.length === 0) {
            listEl.innerHTML = `
                <div style="padding: 24px; text-align: center; color: var(--text-muted); font-size: 13px;">
                    No announcements currently scheduled.
                </div>
            `;
            return;
        }

        let html = '';
        queue.forEach(item => {
            const id = escapeHtml(item.id);
            const title = escapeHtml(item.title || '(No Title)');
            const snippet = escapeHtml((item.content || '').slice(0, 140)) + (item.content?.length > 140 ? '...' : '');
            const chName = escapeHtml(item.channel_name || item.channel_id || 'announcements');
            const schedDate = item.scheduled_ts ? new Date(item.scheduled_ts * 1000).toLocaleString() : item.scheduled_iso;
            const fmtBadge = item.format === 'embed' ? '<span style="background: rgba(45, 212, 191, 0.15); color: #2dd4bf; padding: 2px 8px; border-radius: 4px; font-size: 11px; font-weight: 600;">📦 Embed</span>' : '<span style="background: rgba(255,255,255,0.06); color: #94a3b8; padding: 2px 8px; border-radius: 4px; font-size: 11px;">💬 Normal</span>';
            const pingBadge = item.ping && item.ping !== 'none' ? `<span style="background: rgba(248, 113, 113, 0.15); color: #f87171; padding: 2px 8px; border-radius: 4px; font-size: 11px; font-weight: 600;">@${escapeHtml(item.ping)}</span>` : '';

            html += `
                <div style="background: rgba(255, 255, 255, 0.02); border: 1px solid rgba(255, 255, 255, 0.08); border-radius: 8px; padding: 14px; display: flex; justify-content: space-between; align-items: center; gap: 14px; flex-wrap: wrap;">
                    <div style="flex: 1; min-width: 240px;">
                        <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 4px;">
                            <span style="font-weight: 700; color: #fff; font-size: 13.5px;">${title}</span>
                            ${fmtBadge}
                            ${pingBadge}
                        </div>
                        <div style="font-size: 12px; color: var(--text-secondary); margin-bottom: 6px;">${snippet}</div>
                        <div style="font-size: 11px; color: #94a3b8; display: flex; align-items: center; gap: 10px;">
                            <span>📢 Target: <strong>#${chName}</strong></span>
                            <span>⏰ Scheduled: <strong style="color: #2dd4bf;">${schedDate}</strong></span>
                            <span>👤 By: ${escapeHtml(item.author_name || 'Staff')}</span>
                        </div>
                    </div>
                    <button type="button" class="btn btn-secondary" onclick="cancelScheduledAnnouncement('${id}')" style="background: rgba(239, 68, 68, 0.15); color: #f87171; border-color: rgba(239, 68, 68, 0.3); height: 32px; padding: 0 12px; font-size: 12px; border-radius: 6px; cursor: pointer;">
                        ✖ Cancel
                    </button>
                </div>
            `;
        });
        listEl.innerHTML = html;
    } catch (e) {
        console.error('Failed to load scheduled announcements:', e);
    }
}

async function cancelScheduledAnnouncement(annId) {
    if (!currentGuildId || !annId) return;
    if (!confirm('Are you sure you want to cancel this scheduled announcement?')) return;
    try {
        const res = await fetch(`/api/guild/${currentGuildId}/announcements/scheduled/${annId}/cancel`, {
            method: 'POST'
        });
        const data = await res.json();
        if (data && data.success) {
            showNotification('Scheduled announcement cancelled.', 'info');
            loadScheduledAnnouncements();
        } else {
            showNotification(data.error || 'Failed to cancel announcement.', 'error');
        }
    } catch (e) {
        console.error('Error cancelling scheduled announcement:', e);
        showNotification('Network error cancelling announcement.', 'error');
    }
}

/* =========================================================================
   APPLICATIONS STUDIO JAVASCRIPT MODULE
   ========================================================================= */

window.applicationData = {
    config: {},
    questions: [],
    simTab: 'panel',
    currentEmbedColor: '#5865f2'
};

function cleanTitleMarkdown(title) {
    if (!title) return '';
    return String(title).replace(/^\s*(?:#+|-#)\s*/, '').trim();
}

async function handleApplicationBannerUpload(file) {
    if (!currentGuildId) {
        showToast('Please select a server first.', 'error');
        return;
    }
    if (!file) return;

    if (file.size > 25 * 1024 * 1024) {
        showToast('File is too large. Maximum size is 25MB.', 'error');
        return;
    }

    const formData = new FormData();
    formData.append('banner', file);
    try {
        showToast('Uploading application panel banner/GIF...', 'info');
        const res = await fetch(`/api/guild/${currentGuildId}/applications/upload-banner`, {
            method: 'POST',
            body: formData
        });
        const data = await res.json();
        if (data && (data.success || data.status === 'success')) {
            const inputEl = document.getElementById('appPanelBannerInput');
            if (inputEl) {
                inputEl.value = data.url || data.banner_url;
                inputEl.dispatchEvent(new Event('input'));
            }
            updateApplicationPreview();
            showToast('Application banner uploaded successfully!', 'success');
        } else {
            showToast(data.error || 'Failed to upload banner.', 'error');
        }
    } catch (err) {
        console.error('Error uploading application banner:', err);
        showToast('Network error while uploading banner.', 'error');
    }
}

function insertAppVar(text) {
    const descEl = document.getElementById('appPanelDescInput');
    if (!descEl) return;
    const richEl = document.getElementById('appPanelDescInput_rich');
    if (richEl && richEl.style.display !== 'none') {
        insertEmojiOrTextIntoRichEditor(richEl, text);
    } else {
        const val = descEl.value || '';
        let start = descEl.selectionStart;
        let end = descEl.selectionEnd;
        if (typeof descEl._lastCaretPos === 'number') {
            start = descEl._lastCaretPos;
            end = descEl._lastCaretPos;
        } else if (start === null || start === undefined || (start === 0 && end === 0 && val.length > 0 && document.activeElement !== descEl)) {
            start = val.length;
            end = val.length;
        }
        descEl.value = val.substring(0, start) + text + val.substring(end);
        descEl.selectionStart = descEl.selectionEnd = start + text.length;
        descEl._lastCaretPos = descEl.selectionEnd;
        descEl.dispatchEvent(new Event('input', { bubbles: true }));
    }
}

function insertAppIntroVar(v) {
    insertEmojiIntoInputOrRich('appIntroDescInput', ' ' + v);
}

function insertAppApprovedVar(v) {
    insertEmojiIntoInputOrRich('appApprovedDescInput', ' ' + v);
}

function insertAppRejectedVar(v) {
    insertEmojiIntoInputOrRich('appRejectedDescInput', ' ' + v);
}

function insertEmojiIntoInputOrRich(targetId, emojiVal) {
    const targetEl = document.getElementById(targetId);
    if (!targetEl) return;
    const richEl = document.getElementById(targetId + '_rich');
    if (richEl && richEl.style.display !== 'none') {
        insertEmojiOrTextIntoRichEditor(richEl, emojiVal);
    } else {
        const val = targetEl.value || '';
        let start = targetEl.selectionStart;
        let end = targetEl.selectionEnd;
        if (typeof targetEl._lastCaretPos === 'number') {
            start = targetEl._lastCaretPos;
            end = targetEl._lastCaretPos;
        } else if (start === null || start === undefined || (start === 0 && end === 0 && val.length > 0 && document.activeElement !== targetEl)) {
            start = val.length;
            end = val.length;
        }
        targetEl.value = val.substring(0, start) + emojiVal + val.substring(end);
        targetEl.selectionStart = targetEl.selectionEnd = start + emojiVal.length;
        targetEl._lastCaretPos = targetEl.selectionEnd;
        targetEl.dispatchEvent(new Event('input', { bubbles: true }));
    }
}

function updateAppModeUI(mode) {
    const sLabel = document.getElementById('appModeServerLabel');
    const dLabel = document.getElementById('appModeDmLabel');
    if (mode === 'server') {
        if (sLabel) {
            sLabel.style.border = '2px solid #5865f2';
            sLabel.style.background = 'rgba(88, 101, 242, 0.1)';
        }
        if (dLabel) {
            dLabel.style.border = '1px solid rgba(255, 255, 255, 0.1)';
            dLabel.style.background = 'rgba(255, 255, 255, 0.02)';
        }
    } else {
        if (dLabel) {
            dLabel.style.border = '2px solid #5865f2';
            dLabel.style.background = 'rgba(88, 101, 242, 0.1)';
        }
        if (sLabel) {
            sLabel.style.border = '1px solid rgba(255, 255, 255, 0.1)';
            sLabel.style.background = 'rgba(255, 255, 255, 0.02)';
        }
    }
}

function populateAppSelects(panelCid, reviewCid, roleId) {
    const panelSelect = document.getElementById('appPanelChannelSelect');
    const reviewSelect = document.getElementById('appReviewChannelSelect');
    const roleSelect = document.getElementById('appApprovedRoleSelect');

    const chans = (typeof currentGuildChannels !== 'undefined' && Array.isArray(currentGuildChannels)) ? currentGuildChannels : [];
    const roles = (typeof currentGuildRoles !== 'undefined' && Array.isArray(currentGuildRoles)) ? currentGuildRoles : [];

    const buildChanOpts = (placeholder, selectedVal) => {
        let html = `<option value="">${placeholder}</option>`;
        const categories = {};
        chans.forEach(c => {
            const cat = c.category || 'General / Uncategorized';
            if (!categories[cat]) categories[cat] = [];
            categories[cat].push(c);
        });
        for (const [catName, chList] of Object.entries(categories)) {
            html += `<optgroup label="📁 ${escapeHtml(catName)}">`;
            chList.forEach(c => {
                const isSel = String(c.id) === String(selectedVal) ? 'selected' : '';
                html += `<option value="${c.id}" ${isSel}># ${escapeHtml(c.name)}</option>`;
            });
            html += '</optgroup>';
        }
        return html;
    };

    if (panelSelect) {
        const cur = panelCid !== undefined ? panelCid : panelSelect.value;
        if (typeof populateChannelDropdown === 'function' && chans.length) {
            populateChannelDropdown(panelSelect, chans, cur, 'Select Panel Channel...');
        } else {
            panelSelect.innerHTML = buildChanOpts('Select Panel Channel...', cur);
        }
    }

    if (reviewSelect) {
        const cur = reviewCid !== undefined ? reviewCid : reviewSelect.value;
        if (typeof populateChannelDropdown === 'function' && chans.length) {
            populateChannelDropdown(reviewSelect, chans, cur, 'Select Staff Review Channel...');
        } else {
            reviewSelect.innerHTML = buildChanOpts('Select Staff Review Channel...', cur);
        }
    }

    if (roleSelect) {
        let rHtml = '<option value="">Select a role to add...</option>';
        roles.forEach(r => {
            if (r.name !== '@everyone' && !r.managed) {
                rHtml += `<option value="${escapeHtml(String(r.id))}">@${escapeHtml(r.name)}</option>`;
            }
        });
        roleSelect.innerHTML = rHtml;
    }

    // Bind Add Role button once
    const addRoleBtn = document.getElementById('appAddApprovedRoleBtn');
    if (addRoleBtn && !addRoleBtn._multiRoleBound) {
        addRoleBtn._multiRoleBound = true;
        addRoleBtn.addEventListener('click', () => {
            const sel = document.getElementById('appApprovedRoleSelect');
            const rid = sel ? String(sel.value || '').trim() : '';
            if (!rid) {
                if (typeof showToast === 'function') showToast('Please pick a role first.', 'warning');
                return;
            }
            if (!window.applicationData) window.applicationData = {};
            if (!Array.isArray(window.applicationData.approvedRoleIds)) {
                window.applicationData.approvedRoleIds = [];
            }
            if (window.applicationData.approvedRoleIds.includes(rid)) {
                if (typeof showToast === 'function') showToast('That role is already added.', 'info');
                return;
            }
            window.applicationData.approvedRoleIds.push(rid);
            if (sel) sel.value = '';
            renderAppApprovedRoles();
        });
    }

    renderAppApprovedRoles();

    // Auto-fetch if channels aren't populated in memory yet
    if (chans.length === 0 && currentGuildId) {
        fetch(`/api/guild/${currentGuildId}/channels?t=${Date.now()}`).then(r => r.json()).then(data => {
            if (Array.isArray(data) && data.length) {
                currentGuildChannels = data;
                populateAppSelects(panelCid, reviewCid, roleId);
            }
        }).catch(() => {});
    }
    if (roles.length === 0 && currentGuildId) {
        fetch(`/api/guild/${currentGuildId}/roles?t=${Date.now()}`).then(r => r.json()).then(data => {
            if (Array.isArray(data) && data.length) {
                currentGuildRoles = data;
                populateAppSelects(panelCid, reviewCid, roleId);
            }
        }).catch(() => {});
    }
}

function renderAppApprovedRoles() {
    const container = document.getElementById('appApprovedRolesList');
    if (!container) return;
    const roleIds = (window.applicationData && Array.isArray(window.applicationData.approvedRoleIds))
        ? window.applicationData.approvedRoleIds
        : [];
    const roles = (typeof currentGuildRoles !== 'undefined' && Array.isArray(currentGuildRoles)) ? currentGuildRoles : [];

    if (!roleIds.length) {
        container.innerHTML = '<span style="font-size: 12px; color: var(--text-muted);">No automatic role selected (review only).</span>';
        return;
    }

    container.innerHTML = roleIds.map((rid, idx) => {
        const found = roles.find(r => String(r.id) === String(rid));
        const roleName = found ? found.name : `Role ${rid}`;
        const roleColor = (found && found.color && found.color !== '#000000') ? found.color : '#818cf8';
        return `
            <span style="display: inline-flex; align-items: center; gap: 7px; padding: 5px 10px 5px 9px; border-radius: 999px; background: rgba(15, 23, 42, 0.75); border: 1px solid rgba(255, 255, 255, 0.14); font-size: 12.5px; font-weight: 600; color: #f1f5f9;">
                <span style="width: 9px; height: 9px; border-radius: 50%; background: ${escapeHtml(roleColor)}; flex-shrink: 0;"></span>
                @${escapeHtml(roleName)}
                <button type="button" class="app-remove-role-btn" data-index="${idx}" title="Remove role" style="background: none; border: none; color: #94a3b8; cursor: pointer; font-size: 13px; line-height: 1; padding: 0 2px;">✕</button>
            </span>
        `;
    }).join('');

    container.querySelectorAll('.app-remove-role-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const idx = parseInt(btn.dataset.index || '-1', 10);
            if (idx >= 0 && window.applicationData && Array.isArray(window.applicationData.approvedRoleIds)) {
                window.applicationData.approvedRoleIds.splice(idx, 1);
                renderAppApprovedRoles();
            }
        });
    });
}

function renderAppQuestionsList() {
    const container = document.getElementById('appQuestionsContainer');
    const badge = document.getElementById('appQuestionsCountBadge');
    if (!container) return;

    const questions = window.applicationData.questions || [];
    if (badge) badge.textContent = `${questions.length} Question${questions.length === 1 ? '' : 's'}`;

    if (questions.length === 0) {
        container.innerHTML = `
            <div style="padding: 24px; text-align: center; color: var(--text-muted); font-size: 13px; background: rgba(255,255,255,0.01); border: 1px dashed rgba(255,255,255,0.08); border-radius: 8px;">
                No questions added yet. Use the input below to add your first question!
            </div>
        `;
        return;
    }

    let html = '';
    questions.forEach((q, idx) => {
        html += `
            <div class="app-question-row" data-index="${idx}" style="display: flex; align-items: center; gap: 8px; padding: 10px 12px; background: rgba(255, 255, 255, 0.03); border: 1px solid rgba(255, 255, 255, 0.08); border-radius: 8px; transition: border-color 0.2s ease;">
                <span style="font-weight: 700; font-size: 12px; color: #818cf8; background: rgba(88, 101, 242, 0.15); border: 1px solid rgba(88, 101, 242, 0.3); border-radius: 6px; padding: 4px 8px; min-width: 32px; text-align: center;">#${idx + 1}</span>
                <input type="text" class="text-input app-question-input" value="${escapeHtml(q)}" oninput="updateAppQuestionText(${idx}, this.value)" style="flex: 1; height: 36px; font-size: 13px;" placeholder="Question text...">
                <button type="button" class="btn btn-secondary" onclick="moveAppQuestion(${idx}, -1)" ${idx === 0 ? 'disabled style="opacity: 0.3; cursor: not-allowed;"' : ''} title="Move Up" style="padding: 0 8px; height: 36px;">▲</button>
                <button type="button" class="btn btn-secondary" onclick="moveAppQuestion(${idx}, 1)" ${idx === questions.length - 1 ? 'disabled style="opacity: 0.3; cursor: not-allowed;"' : ''} title="Move Down" style="padding: 0 8px; height: 36px;">▼</button>
                <button type="button" class="btn btn-secondary" onclick="deleteAppQuestion(${idx})" title="Delete Question" style="padding: 0 10px; height: 36px; background: rgba(239, 68, 68, 0.15); color: #f87171; border-color: rgba(239, 68, 68, 0.3);">✖</button>
            </div>
        `;
    });

    container.innerHTML = html;
}

function updateAppQuestionText(idx, val) {
    if (window.applicationData.questions && window.applicationData.questions[idx] !== undefined) {
        window.applicationData.questions[idx] = val;
    }
}

function moveAppQuestion(idx, direction) {
    const qs = window.applicationData.questions;
    const targetIdx = idx + direction;
    if (targetIdx < 0 || targetIdx >= qs.length) return;
    const temp = qs[idx];
    qs[idx] = qs[targetIdx];
    qs[targetIdx] = temp;
    renderAppQuestionsList();
    updateApplicationPreview();
}

function deleteAppQuestion(idx) {
    const qs = window.applicationData.questions;
    if (idx >= 0 && idx < qs.length) {
        qs.splice(idx, 1);
        renderAppQuestionsList();
        updateApplicationPreview();
    }
}

function addAppQuestion() {
    const input = document.getElementById('appNewQuestionInput');
    if (!input) return;
    const text = input.value.trim();
    if (!text) {
        showToast('Please type a question before adding.', 'warning');
        return;
    }
    window.applicationData.questions.push(text);
    input.value = '';
    renderAppQuestionsList();
    updateApplicationPreview();
    showToast(`Added Question #${window.applicationData.questions.length}!`, 'success');
}

function updateApplicationPreview() {
    const simTab = window.applicationData.simTab || 'panel';
    const embedEl = document.getElementById('appSimEmbed');
    const titleEl = document.getElementById('appSimTitle');
    const descEl = document.getElementById('appSimDesc');
    const footerEl = document.getElementById('appSimFooter');
    const btnRow = document.getElementById('appSimButtonsRow');
    const reviewFields = document.getElementById('appSimReviewFields');
    const simAvatar = document.getElementById('appSimAvatar');
    const simThumbImg = document.getElementById('appSimThumbnailImg');
    const simThumb = document.getElementById('appSimThumbnail');

    if (simAvatar && currentBotAvatar) {
        simAvatar.innerHTML = `<img src="${currentBotAvatar}" alt="Friday" style="width: 100%; height: 100%; border-radius: 50%;">`;
    }
    if (simThumb && simThumbImg) {
        if (currentBotAvatar) {
            simThumb.style.display = 'block';
            simThumbImg.src = currentBotAvatar;
        } else {
            simThumb.style.display = 'none';
        }
    }

    // Shared Form Values
    const rawPanelTitle = document.getElementById('appPanelTitleInput')?.value || '📋 Staff Application';
    const rawPanelDesc = document.getElementById('appPanelDescInput')?.value || '';
    const rawPanelFooter = document.getElementById('appPanelFooterInput')?.value || 'Friday Applications • Click below to apply';
    const panelColor = window.applicationData.currentEmbedColor || '#5865f2';
    const btnLabel = (document.getElementById('appButtonLabelInput')?.value || 'Apply Now').trim();
    const btnEmoji = document.getElementById('appButtonEmojiInput')?.value || '📝';
    const btnStyle = document.getElementById('appButtonStyleSelect')?.value || 'primary';

    const rawIntroTitle = document.getElementById('appIntroTitleInput')?.value || '📝 Staff Application • {server}';
    const rawIntroDesc = document.getElementById('appIntroDescInput')?.value || '';
    const startLabel = document.getElementById('appStartBtnLabel')?.value || "Let's Start";
    const startEmoji = document.getElementById('appStartBtnEmoji')?.value || '🚀';
    const cancelLabel = document.getElementById('appCancelBtnLabel')?.value || 'Cancel';
    const cancelEmoji = document.getElementById('appCancelBtnEmoji')?.value || '✖️';

    const rawAppTitle = document.getElementById('appApprovedTitleInput')?.value || '🎉 Application Approved • {server}';
    const rawAppDesc = document.getElementById('appApprovedDescInput')?.value || '';

    const rawRejTitle = document.getElementById('appRejectedTitleInput')?.value || 'Application Update • {server}';
    const rawRejDesc = document.getElementById('appRejectedDescInput')?.value || '';

    // 1. Update In-Card Intro Live Preview (Directly in Card 4)
    const cardIntroTitle = document.getElementById('cardIntroPreviewTitle');
    const cardIntroDesc = document.getElementById('cardIntroPreviewDesc');
    const cardIntroStart = document.getElementById('cardIntroPreviewStartBtn');
    const cardIntroCancel = document.getElementById('cardIntroPreviewCancelBtn');
    if (cardIntroTitle) {
        cardIntroTitle.innerHTML = renderDiscordMarkdown(cleanTitleMarkdown(rawIntroTitle.replace('{server}', 'Server').replace('{user}', 'Alex')));
    }
    if (cardIntroDesc) {
        cardIntroDesc.innerHTML = renderDiscordMarkdown(rawIntroDesc.replace('{server}', 'Server').replace('{user}', '@Alex').replace('{username}', 'Alex'));
    }
    if (cardIntroStart) {
        cardIntroStart.innerHTML = `${renderEmojiHtmlOrChar(startEmoji, 16)}<span>${escapeHtml(startLabel)}</span>`;
    }
    if (cardIntroCancel) {
        cardIntroCancel.innerHTML = `${renderEmojiHtmlOrChar(cancelEmoji, 16)}<span>${escapeHtml(cancelLabel)}</span>`;
    }

    // 2. Update In-Card Approval Live Preview (Directly in Card 5)
    const cardAppTitle = document.getElementById('cardApprovedPreviewTitle');
    const cardAppDesc = document.getElementById('cardApprovedPreviewDesc');
    if (cardAppTitle) {
        cardAppTitle.innerHTML = renderDiscordMarkdown(cleanTitleMarkdown(rawAppTitle.replace('{server}', 'Server').replace('{user}', 'Alex')));
    }
    if (cardAppDesc) {
        cardAppDesc.innerHTML = renderDiscordMarkdown(
            rawAppDesc.replace('{server}', 'Server')
                      .replace('{user}', '@Alex')
                      .replace('{username}', 'Alex')
                      .replace('{role}', '@Moderator')
                      .replace('{role_name}', 'Moderator')
        );
    }

    // 3. Update In-Card Rejection Live Preview (Directly in Card 5)
    const cardRejTitle = document.getElementById('cardRejectedPreviewTitle');
    const cardRejDesc = document.getElementById('cardRejectedPreviewDesc');
    if (cardRejTitle) {
        cardRejTitle.innerHTML = renderDiscordMarkdown(cleanTitleMarkdown(rawRejTitle.replace('{server}', 'Server').replace('{user}', 'Alex')));
    }
    if (cardRejDesc) {
        cardRejDesc.innerHTML = renderDiscordMarkdown(
            rawRejDesc.replace('{server}', 'Server')
                      .replace('{user}', '@Alex')
                      .replace('{username}', 'Alex')
                      .replace('{reason}', 'Insufficient moderation experience')
        );
    }

    // 4. Update Main Simulator Tab (Right Column)
    if (!embedEl || !titleEl || !descEl) return;

    if (simTab === 'panel') {
        embedEl.style.borderLeftColor = panelColor;
        titleEl.innerHTML = renderDiscordMarkdown(cleanTitleMarkdown(rawPanelTitle));
        descEl.innerHTML = renderDiscordMarkdown(rawPanelDesc);
        if (footerEl) footerEl.innerHTML = `<span>${renderDiscordMarkdown(rawPanelFooter)}</span>`;
        if (reviewFields) reviewFields.style.display = 'none';

        // Update Panel Thumbnail / Icon based on selected mode
        const thumbMode = document.querySelector('input[name="appThumbnailMode"]:checked')?.value || 'friday';
        const thumbBox = document.getElementById('appSimThumbnail');
        const thumbImg = document.getElementById('appSimThumbnailImg');
        if (thumbBox && thumbImg) {
            if (thumbMode === 'none') {
                thumbBox.style.display = 'none';
            } else if (thumbMode === 'server') {
                thumbBox.style.display = 'block';
                const gIcon = currentGuildIcon || (currentGuild ? currentGuild.icon_url : null);
                thumbImg.src = gIcon || '/static/friday_avatar.png';
            } else {
                thumbBox.style.display = 'block';
                thumbImg.src = currentBotAvatar || '/static/friday_avatar.png';
            }
        }

        // Update Panel Banner Image / GIF
        const bannerUrl = (document.getElementById('appPanelBannerInput')?.value || '').trim();
        const bannerContainer = document.getElementById('appSimBannerContainer');
        const bannerImg = document.getElementById('appSimBanner');
        if (bannerContainer && bannerImg) {
            if (bannerUrl) {
                bannerImg.onerror = () => { bannerContainer.style.display = 'none'; };
                bannerImg.onload = () => { bannerContainer.style.display = 'block'; };
                bannerImg.src = bannerUrl;
                bannerContainer.style.display = 'block';
            } else {
                bannerImg.src = '';
                bannerContainer.style.display = 'none';
            }
        }

        // Rounded Apply Button with authentic styling and visual emoji
        if (btnRow) {
            btnRow.innerHTML = '';
            let bgStyle = 'background: #5865f2; color: #fff;';
            if (btnStyle === 'success') bgStyle = 'background: #248046; color: #fff;';
            else if (btnStyle === 'danger') bgStyle = 'background: #da373c; color: #fff;';
            else if (btnStyle === 'secondary') bgStyle = 'background: #4e5058; color: #fff;';

            const buttonEl = document.createElement('button');
            buttonEl.type = 'button';
            buttonEl.style.cssText = `${bgStyle} border: none; border-radius: 8px; padding: 8px 16px; font-size: 13.5px; font-weight: 600; display: inline-flex; align-items: center; gap: 8px; cursor: pointer; box-shadow: 0 1px 3px rgba(0,0,0,0.25);`;
            buttonEl.innerHTML = `${renderEmojiHtmlOrChar(btnEmoji, 18)}<span>${escapeHtml(btnLabel)}</span>`;
            btnRow.appendChild(buttonEl);
        }
    } else if (simTab === 'intro') {
        embedEl.style.borderLeftColor = '#5865f2';
        titleEl.innerHTML = renderDiscordMarkdown(cleanTitleMarkdown(rawIntroTitle.replace('{server}', 'Server').replace('{user}', 'Alex')));
        descEl.innerHTML = renderDiscordMarkdown(rawIntroDesc.replace('{server}', 'Server').replace('{user}', '@Alex'));
        if (footerEl) footerEl.innerHTML = `<span>Server • Application Form</span>`;
        if (reviewFields) reviewFields.style.display = 'none';

        if (btnRow) {
            btnRow.innerHTML = '';
            // Start button
            const btn1 = document.createElement('button');
            btn1.style.cssText = 'background: #248046; color: #fff; border: none; border-radius: 8px; padding: 8px 16px; font-size: 13.5px; font-weight: 600; display: inline-flex; align-items: center; gap: 8px;';
            btn1.innerHTML = `${renderEmojiHtmlOrChar(startEmoji, 18)}<span>${escapeHtml(startLabel)}</span>`;

            // Cancel button
            const btn2 = document.createElement('button');
            btn2.style.cssText = 'background: #da373c; color: #fff; border: none; border-radius: 8px; padding: 8px 16px; font-size: 13.5px; font-weight: 600; display: inline-flex; align-items: center; gap: 8px;';
            btn2.innerHTML = `${renderEmojiHtmlOrChar(cancelEmoji, 18)}<span>${escapeHtml(cancelLabel)}</span>`;

            btnRow.appendChild(btn1);
            btnRow.appendChild(btn2);
        }
    } else if (simTab === 'review') {
        embedEl.style.borderLeftColor = '#f59e0b';
        titleEl.innerHTML = `<span>📋 New Staff Application • #0001</span>`;
        descEl.innerHTML = `
            <strong>Applicant:</strong> <span class="discord-mention">@Alex</span> (<code>alex_dev</code> • ID: <code>1029384756</code>)<br>
            <strong>Account Created:</strong> 2 months ago<br>
            <strong>Status:</strong> ⏳ <span style="background: rgba(245,158,11,0.2); color:#f59e0b; padding: 2px 6px; border-radius: 4px; font-size: 11px; font-weight:700;">Pending Review</span>
        `;
        if (reviewFields) {
            reviewFields.style.display = 'block';
            const qs = window.applicationData.questions || [];
            let fieldsHtml = '';
            const sampleAnswers = [
                'Moderator position. I have 2 years of experience handling active gaming servers.',
                'Age 20, UTC+5:30 (India Standard Time).',
                '20-25 hours per week during peak community hours.',
                'Yes, former senior mod at Apex Legends Community (50k members).',
                'De-escalate politely in chat, issue temporary timeout if guidelines violated, and review logs.'
            ];
            (qs.length ? qs.slice(0, 3) : ['Why do you want to apply?']).forEach((q, idx) => {
                fieldsHtml += `
                    <div style="margin-bottom: 8px;">
                        <div style="font-size: 12px; font-weight: 700; color: #cbd5e1;">${idx + 1}. ${escapeHtml(q)}</div>
                        <div style="font-size: 12px; color: #94a3b8; margin-top: 2px;">${sampleAnswers[idx] || 'Sample applicant answer goes here.'}</div>
                    </div>
                `;
            });
            reviewFields.innerHTML = fieldsHtml;
        }
        if (footerEl) footerEl.innerHTML = `<span>Submission ID: a1b2c3d4 • Reviewed by Server Administrators</span>`;

        if (btnRow) {
            btnRow.innerHTML = '';
            // Approve button
            const btnApp = document.createElement('button');
            btnApp.style.cssText = 'background: #248046; color: #fff; border: none; border-radius: 8px; padding: 8px 16px; font-size: 13.5px; font-weight: 600; display: inline-flex; align-items: center; gap: 8px;';
            btnApp.innerHTML = `<span>✅</span><span>Approve</span>`;

            // Reject button
            const btnRej = document.createElement('button');
            btnRej.style.cssText = 'background: #da373c; color: #fff; border: none; border-radius: 8px; padding: 8px 16px; font-size: 13.5px; font-weight: 600; display: inline-flex; align-items: center; gap: 8px;';
            btnRej.innerHTML = `<span>❌</span><span>Reject</span>`;

            btnRow.appendChild(btnApp);
            btnRow.appendChild(btnRej);
        }
    }
}

function getAppEmojiCleanName(val) {
    if (!val) return ':memo:';
    val = String(val).trim();
    const animMatch = val.match(/<?a:([a-zA-Z0-9_]+):([0-9]{15,22})>?/);
    if (animMatch) return `:${animMatch[1]}:`;
    const staticMatch = val.match(/<?:?([a-zA-Z0-9_]+):([0-9]{15,22})>?/);
    if (staticMatch) return `:${staticMatch[1]}:`;
    const colonMatch = val.match(/^:([a-zA-Z0-9_]+):$/);
    if (colonMatch) return `:${colonMatch[1]}:`;
    return val;
}

function updateAppButtonEmoji(emojiVal) {
    if (!emojiVal) emojiVal = '📝';
    const input = document.getElementById('appButtonEmojiInput');
    const visual = document.getElementById('appButtonEmojiVisual');
    const icon = document.getElementById('appButtonEmojiDisplayIcon');
    const name = document.getElementById('appButtonEmojiDisplayName');

    if (input) {
        input.value = emojiVal;
        input.dataset.rawEmoji = emojiVal;
    }
    if (visual) visual.innerHTML = renderEmojiHtmlOrChar(emojiVal, 18);
    if (icon) icon.innerHTML = renderEmojiHtmlOrChar(emojiVal, 22);
    if (name) {
        const isCustom = emojiVal.includes(':') || /^[0-9]{15,22}$/.test(emojiVal);
        name.innerHTML = isCustom ? '<span style="color:#a1a1aa; font-size:12px;">Server Custom Emoji</span>' : '<span style="color:#cbd5e1; font-size:12px;">Standard Emoji</span>';
    }

    updateApplicationPreview();
}

let appEventsInitialized = false;
function setupAppListenersOnce() {
    if (appEventsInitialized) return;
    appEventsInitialized = true;

    // Delivery mode radio toggle
    const serverRadio = document.getElementById('appModeServerRadio');
    const dmRadio = document.getElementById('appModeDmRadio');
    if (serverRadio) {
        serverRadio.addEventListener('change', () => {
            if (serverRadio.checked) updateAppModeUI('server');
        });
    }
    if (dmRadio) {
        dmRadio.addEventListener('change', () => {
            if (dmRadio.checked) updateAppModeUI('dm');
        });
    }

    // Panel Thumbnail / Avatar Mode toggle
    document.querySelectorAll('input[name="appThumbnailMode"]').forEach(radio => {
        radio.addEventListener('change', () => {
            const val = document.querySelector('input[name="appThumbnailMode"]:checked')?.value || 'friday';
            ['friday', 'server', 'none'].forEach(m => {
                const lbl = document.getElementById('appThumbnailMode' + m.charAt(0).toUpperCase() + m.slice(1) + 'Label');
                if (lbl) {
                    if (m === val) {
                        lbl.style.border = '2px solid #5865f2';
                        lbl.style.background = 'rgba(88, 101, 242, 0.12)';
                    } else {
                        lbl.style.border = '1px solid rgba(255, 255, 255, 0.1)';
                        lbl.style.background = 'rgba(255, 255, 255, 0.02)';
                    }
                }
            });
            updateApplicationPreview();
        });
    });

    // Color pickers & theme chips
    const colorInput = document.getElementById('appPanelColorInput');
    const colorHex = document.getElementById('appPanelColorHex');
    if (colorInput) {
        colorInput.addEventListener('input', () => {
            const hex = colorInput.value;
            if (colorHex) colorHex.textContent = hex;
            window.applicationData.currentEmbedColor = hex;
            updateApplicationPreview();
        });
    }

    document.querySelectorAll('#applicationsSection .ticket-theme-chip').forEach(chip => {
        chip.addEventListener('click', () => {
            document.querySelectorAll('#applicationsSection .ticket-theme-chip').forEach(c => c.classList.remove('active'));
            chip.classList.add('active');
            const col = chip.getAttribute('data-color');
            if (colorInput) colorInput.value = col;
            if (colorHex) colorHex.textContent = col;
            window.applicationData.currentEmbedColor = col;
            updateApplicationPreview();
        });
    });

    // Inputs real-time preview updates
    [
        'appPanelTitleInput', 'appPanelDescInput', 'appPanelFooterInput', 'appPanelBannerInput',
        'appButtonLabelInput', 'appButtonEmojiInput', 'appButtonStyleSelect',
        'appIntroTitleInput', 'appIntroDescInput', 'appStartBtnLabel', 'appCancelBtnLabel',
        'appApprovedTitleInput', 'appApprovedDescInput',
        'appRejectedTitleInput', 'appRejectedDescInput'
    ].forEach(id => {
        const el = document.getElementById(id);
        if (el) {
            el.addEventListener('input', updateApplicationPreview);
            el.addEventListener('change', updateApplicationPreview);
        }
    });

    // Panel Banner / GIF local file upload
    const appBannerUploadBtn = document.getElementById('appPanelBannerUploadBtn');
    const appBannerFileInput = document.getElementById('appPanelBannerFileInput');
    if (appBannerUploadBtn && appBannerFileInput) {
        appBannerUploadBtn.onclick = () => appBannerFileInput.click();
    }
    if (appBannerFileInput) {
        appBannerFileInput.onchange = () => {
            if (appBannerFileInput.files && appBannerFileInput.files[0]) {
                handleApplicationBannerUpload(appBannerFileInput.files[0]);
                appBannerFileInput.value = '';
            }
        };
    }
    const appBannerClearBtn = document.getElementById('appPanelBannerClearBtn');
    if (appBannerClearBtn) {
        appBannerClearBtn.onclick = () => {
            const input = document.getElementById('appPanelBannerInput');
            if (input) input.value = '';
            updateApplicationPreview();
        };
    }

    // Add question button
    const addQBtn = document.getElementById('appAddQuestionBtn');
    if (addQBtn) addQBtn.onclick = addAppQuestion;
    const newQInput = document.getElementById('appNewQuestionInput');
    if (newQInput) {
        newQInput.addEventListener('keydown', (e) => {
            if (e.key === 'Enter') {
                e.preventDefault();
                addAppQuestion();
            }
        });
    }

    // Simulator Tab Switching
    const tabPan = document.getElementById('appSimTabPanel');
    const tabIntro = document.getElementById('appSimTabIntro');
    const tabRev = document.getElementById('appSimTabReview');
    const tabs = [tabPan, tabIntro, tabRev];

    function setSimTab(mode, activeBtn) {
        window.applicationData.simTab = mode;
        tabs.forEach(t => {
            if (t) {
                t.style.background = '';
                t.style.borderColor = '';
            }
        });
        if (activeBtn) {
            activeBtn.style.background = 'rgba(88,101,242,0.3)';
            activeBtn.style.borderColor = '#5865f2';
        }
        updateApplicationPreview();
    }

    if (tabPan) tabPan.onclick = () => setSimTab('panel', tabPan);
    if (tabIntro) tabIntro.onclick = () => setSimTab('intro', tabIntro);
    if (tabRev) tabRev.onclick = () => setSimTab('review', tabRev);

    // Single-emoji picker for Button Emoji
    const btnEmojiBtn = document.getElementById('appButtonEmojiBtn');
    const btnEmojiTile = document.getElementById('appButtonEmojiDisplayTile');
    const triggerBtnEmojiPicker = () => {
        openEmojiPicker(btnEmojiBtn || btnEmojiTile, (chosenEmoji) => {
            if (!chosenEmoji) return;
            updateAppButtonEmoji(chosenEmoji);
        });
    };
    if (btnEmojiBtn) btnEmojiBtn.onclick = triggerBtnEmojiPicker;
    if (btnEmojiTile) btnEmojiTile.onclick = triggerBtnEmojiPicker;

    // Single-emoji picker for Start & Cancel buttons
    const startEmojiBtn = document.getElementById('appStartBtnEmojiBtn');
    const startEmojiInput = document.getElementById('appStartBtnEmoji');
    const startEmojiVisual = document.getElementById('appStartBtnEmojiVisual');
    if (startEmojiBtn) {
        startEmojiBtn.onclick = () => {
            openEmojiPicker(startEmojiBtn, (emojiVal) => {
                if (startEmojiInput) startEmojiInput.value = emojiVal;
                if (startEmojiVisual) startEmojiVisual.innerHTML = renderEmojiHtmlOrChar(emojiVal, 18);
                updateApplicationPreview();
            });
        };
    }

    const cancelEmojiBtn = document.getElementById('appCancelBtnEmojiBtn');
    const cancelEmojiInput = document.getElementById('appCancelBtnEmoji');
    const cancelEmojiVisual = document.getElementById('appCancelBtnEmojiVisual');
    if (cancelEmojiBtn) {
        cancelEmojiBtn.onclick = () => {
            openEmojiPicker(cancelEmojiBtn, (emojiVal) => {
                if (cancelEmojiInput) cancelEmojiInput.value = emojiVal;
                if (cancelEmojiVisual) cancelEmojiVisual.innerHTML = renderEmojiHtmlOrChar(emojiVal, 18);
                updateApplicationPreview();
            });
        };
    }

    // Universal Emoji picker buttons
    const emojiBindings = [
        { btnId: 'appPanelTitleEmojiBtn', targetId: 'appPanelTitleInput' },
        { btnId: 'appPanelDescEmojiBtn', targetId: 'appPanelDescInput' },
        { btnId: 'appNewQuestionEmojiBtn', targetId: 'appNewQuestionInput' },
        { btnId: 'appIntroTitleEmojiBtn', targetId: 'appIntroTitleInput' },
        { btnId: 'appIntroDescEmojiBtn', targetId: 'appIntroDescInput' },
        { btnId: 'appApprovedTitleEmojiBtn', targetId: 'appApprovedTitleInput' },
        { btnId: 'appApprovedDescEmojiBtn', targetId: 'appApprovedDescInput' },
        { btnId: 'appRejectedTitleEmojiBtn', targetId: 'appRejectedTitleInput' },
        { btnId: 'appRejectedDescEmojiBtn', targetId: 'appRejectedDescInput' }
    ];

    emojiBindings.forEach(b => {
        const btn = document.getElementById(b.btnId);
        if (btn) {
            btn.addEventListener('mousedown', () => {
                const richEl = document.getElementById(b.targetId + '_rich');
                if (richEl) {
                    const sel = window.getSelection();
                    if (sel && sel.rangeCount > 0 && richEl.contains(sel.anchorNode)) {
                        richEl._savedRange = sel.getRangeAt(0).cloneRange();
                    }
                }
            });
            btn.onclick = () => {
                openEmojiPicker(btn, (emojiVal) => {
                    insertEmojiIntoInputOrRich(b.targetId, emojiVal);
                    updateApplicationPreview();
                });
            };
        }
    });

    // Save & Deploy Buttons
    const saveBtn = document.getElementById('saveAppConfigBtn');
    if (saveBtn) saveBtn.onclick = saveApplicationsConfig;

    const deployBtn = document.getElementById('deployAppPanelBtn');
    if (deployBtn) deployBtn.onclick = deployApplicationPanel;
}

async function saveApplicationsConfig() {
    if (!currentGuildId) return;
    const saveBtn = document.getElementById('saveAppConfigBtn');
    const origHtml = saveBtn ? saveBtn.innerHTML : '';
    if (saveBtn) {
        saveBtn.disabled = true;
        saveBtn.innerHTML = 'Saving...';
    }

    const mode = document.getElementById('appModeDmRadio')?.checked ? 'dm' : 'server';

    const approvedRoleIds = (window.applicationData && Array.isArray(window.applicationData.approvedRoleIds))
        ? window.applicationData.approvedRoleIds.filter(Boolean).map(String)
        : [];

    const payload = {
        delivery_mode: mode,
        panel_channel_id: document.getElementById('appPanelChannelSelect')?.value || null,
        review_channel_id: document.getElementById('appReviewChannelSelect')?.value || null,
        approved_role_ids: approvedRoleIds,
        approved_role_id: approvedRoleIds.length ? approvedRoleIds[0] : null,
        panel: {
            title: document.getElementById('appPanelTitleInput')?.value || '📋 Staff Application',
            description: document.getElementById('appPanelDescInput')?.value || '',
            color: window.applicationData.currentEmbedColor || '#5865f2',
            footer: document.getElementById('appPanelFooterInput')?.value || 'Friday Applications • Click below to apply',
            button_label: document.getElementById('appButtonLabelInput')?.value || 'Apply Now',
            button_emoji: document.getElementById('appButtonEmojiInput')?.value || '📝',
            button_style: document.getElementById('appButtonStyleSelect')?.value || 'primary',
            thumbnail_mode: document.querySelector('input[name="appThumbnailMode"]:checked')?.value || 'friday',
            image_url: (document.getElementById('appPanelBannerInput')?.value || '').trim()
        },
        questions: window.applicationData.questions || [],
        dm_flow: {
            intro_title: document.getElementById('appIntroTitleInput')?.value || '📝 Staff Application • {server}',
            intro_description: document.getElementById('appIntroDescInput')?.value || '',
            intro_color: window.applicationData.currentEmbedColor || '#5865f2',
            start_btn_label: document.getElementById('appStartBtnLabel')?.value || "Let's Start",
            start_btn_emoji: document.getElementById('appStartBtnEmoji')?.value || '🚀',
            cancel_btn_label: document.getElementById('appCancelBtnLabel')?.value || 'Cancel',
            cancel_btn_emoji: document.getElementById('appCancelBtnEmoji')?.value || '✖️'
        },
        approved_msg: {
            title: document.getElementById('appApprovedTitleInput')?.value || '🎉 Application Approved • {server}',
            description: document.getElementById('appApprovedDescInput')?.value || '',
            color: '#10b981'
        },
        rejected_msg: {
            title: document.getElementById('appRejectedTitleInput')?.value || 'Application Update • {server}',
            description: document.getElementById('appRejectedDescInput')?.value || '',
            color: '#ef4444'
        }
    };

    try {
        const res = await fetch(`/api/guild/${currentGuildId}/applications/config`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        const data = await res.json();
        if (data && data.success) {
            showToast('✅ Application settings saved successfully!', 'success');
            window.applicationData.config = data.config || payload;
        } else {
            showToast(data.error || 'Failed to save application settings.', 'error');
        }
    } catch (err) {
        console.error('Error saving application config:', err);
        showToast('Network error while saving settings.', 'error');
    } finally {
        if (saveBtn) {
            saveBtn.disabled = false;
            saveBtn.innerHTML = origHtml;
        }
    }
}

async function deployApplicationPanel() {
    if (!currentGuildId) return;
    const channelSelect = document.getElementById('appPanelChannelSelect');
    const channelId = channelSelect ? channelSelect.value : null;

    if (!channelId) {
        showToast('⚠️ Please select a Destination Channel first!', 'warning');
        if (channelSelect) channelSelect.focus();
        return;
    }

    const deployBtn = document.getElementById('deployAppPanelBtn');
    const origHtml = deployBtn ? deployBtn.innerHTML : '';
    if (deployBtn) {
        deployBtn.disabled = true;
        deployBtn.innerHTML = 'Deploying...';
    }

    const payload = {
        channel_id: channelId,
        title: document.getElementById('appPanelTitleInput')?.value || '📋 Staff Application',
        description: document.getElementById('appPanelDescInput')?.value || '',
        color: window.applicationData.currentEmbedColor || '#5865f2',
        footer: document.getElementById('appPanelFooterInput')?.value || 'Friday Applications • Click below to apply',
        button_label: document.getElementById('appButtonLabelInput')?.value || 'Apply Now',
        button_emoji: document.getElementById('appButtonEmojiInput')?.value || '📝',
        button_style: document.getElementById('appButtonStyleSelect')?.value || 'primary',
        thumbnail_mode: document.querySelector('input[name="appThumbnailMode"]:checked')?.value || 'friday',
        image_url: (document.getElementById('appPanelBannerInput')?.value || '').trim()
    };

    try {
        const res = await fetch(`/api/guild/${currentGuildId}/applications/panel`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        const data = await res.json();
        if (data && data.success) {
            showToast('🚀 Application Panel successfully deployed to Discord!', 'success');
        } else {
            showToast(data.error || 'Failed to deploy application panel.', 'error');
        }
    } catch (err) {
        console.error('Error deploying application panel:', err);
        showToast('Network error while deploying panel.', 'error');
    } finally {
        if (deployBtn) {
            deployBtn.disabled = false;
            deployBtn.innerHTML = origHtml;
        }
    }
}

async function loadApplicationsSettings() {
    if (!currentGuildId) return;
    try {
        // Ensure channels & roles are available from API if not yet loaded
        if ((!currentGuildChannels || currentGuildChannels.length === 0) && currentGuildId) {
            try {
                const cResp = await fetch(`/api/guild/${currentGuildId}/channels?t=${Date.now()}`);
                if (cResp.ok) {
                    const cData = await cResp.json();
                    if (Array.isArray(cData) && cData.length) currentGuildChannels = cData;
                }
            } catch (e) {}
        }
        if ((!currentGuildRoles || currentGuildRoles.length === 0) && currentGuildId) {
            try {
                const rResp = await fetch(`/api/guild/${currentGuildId}/roles?t=${Date.now()}`);
                if (rResp.ok) {
                    const rData = await rResp.json();
                    if (Array.isArray(rData) && rData.length) currentGuildRoles = rData;
                }
            } catch (e) {}
        }

        const res = await fetch(`/api/guild/${currentGuildId}/applications`);
        const data = await res.json();
        if (!data || !data.success) {
            console.error('Failed to load applications data:', data);
            return;
        }

        const cfg = data.config || {};
        window.applicationData.config = cfg;
        window.applicationData.questions = Array.isArray(cfg.questions) && cfg.questions.length ? [...cfg.questions] : [
            "What position are you applying for and why?",
            "What is your age and timezone?",
            "How many hours per week can you dedicate to the server?",
            "Do you have previous staff or moderation experience? Please describe.",
            "How would you handle a conflict between two heated members in chat?"
        ];

        // 1. Populate Channel and Multi-Role Approval List
        if (Array.isArray(cfg.approved_role_ids) && cfg.approved_role_ids.length) {
            window.applicationData.approvedRoleIds = cfg.approved_role_ids.map(String);
        } else if (cfg.approved_role_id) {
            window.applicationData.approvedRoleIds = [String(cfg.approved_role_id)];
        } else {
            window.applicationData.approvedRoleIds = [];
        }
        populateAppSelects(cfg.panel_channel_id, cfg.review_channel_id, cfg.approved_role_id);

        // 2. Delivery Mode (Server vs DM)
        const mode = cfg.delivery_mode || 'server';
        const serverRadio = document.getElementById('appModeServerRadio');
        const dmRadio = document.getElementById('appModeDmRadio');
        if (serverRadio && dmRadio) {
            if (mode === 'dm') {
                dmRadio.checked = true;
                updateAppModeUI('dm');
            } else {
                serverRadio.checked = true;
                updateAppModeUI('server');
            }
        }

        // Helper to sync raw input and rich emoji editor
        const syncField = (id, val, isSingleLine = false) => {
            const el = document.getElementById(id);
            if (el) {
                el.value = val;
                if (!el._caretBound) {
                    el._caretBound = true;
                    ['keyup', 'mouseup', 'touchend', 'input', 'focus'].forEach(evt => {
                        el.addEventListener(evt, () => {
                            el._lastCaretPos = el.selectionStart;
                        });
                    });
                }
            }
            const rich = document.getElementById(id + '_rich') || (typeof attachRichEmojiEditor === 'function' ? attachRichEmojiEditor(id, isSingleLine) : null);
            if (rich && typeof rawMarkdownToRichHtml === 'function') {
                rich.innerHTML = rawMarkdownToRichHtml(val);
            }
        };

        // 3. Panel Form Controls
        const p = cfg.panel || {};
        syncField('appPanelTitleInput', p.title || '📋 Staff Application', true);
        syncField('appPanelDescInput', p.description || 'Interested in joining our staff team? Click the button below to submit your application!', false);
        syncField('appPanelFooterInput', p.footer || 'Friday Applications • Click below to apply', true);
        syncField('appButtonLabelInput', p.button_label || 'Apply Now', true);

        const colorInput = document.getElementById('appPanelColorInput');
        const colorHex = document.getElementById('appPanelColorHex');
        const panelColor = p.color || '#5865f2';
        if (colorInput) colorInput.value = panelColor;
        if (colorHex) colorHex.textContent = panelColor;
        window.applicationData.currentEmbedColor = panelColor;

        // Theme chips active state
        document.querySelectorAll('#applicationsSection .ticket-theme-chip').forEach(c => {
            if (c.getAttribute('data-color') === panelColor) c.classList.add('active');
            else c.classList.remove('active');
        });

        // Button Customization
        updateAppButtonEmoji(p.button_emoji || '📝');

        const btnStyle = document.getElementById('appButtonStyleSelect');
        if (btnStyle) btnStyle.value = p.button_style || 'primary';

        const bannerInput = document.getElementById('appPanelBannerInput');
        if (bannerInput) {
            bannerInput.value = p.image_url || p.banner || '';
        }

        // Thumbnail Mode
        const thumbMode = p.thumbnail_mode || 'friday';
        const targetRadio = document.querySelector(`input[name="appThumbnailMode"][value="${thumbMode}"]`);
        if (targetRadio) targetRadio.checked = true;
        ['friday', 'server', 'none'].forEach(m => {
            const lbl = document.getElementById('appThumbnailMode' + m.charAt(0).toUpperCase() + m.slice(1) + 'Label');
            if (lbl) {
                if (m === thumbMode) {
                    lbl.style.border = '2px solid #5865f2';
                    lbl.style.background = 'rgba(88, 101, 242, 0.12)';
                } else {
                    lbl.style.border = '1px solid rgba(255, 255, 255, 0.1)';
                    lbl.style.background = 'rgba(255, 255, 255, 0.02)';
                }
            }
        });

        // 4. Questions List
        renderAppQuestionsList();

        // 5. Intro Customization
        const d = cfg.dm_flow || {};
        syncField('appIntroTitleInput', d.intro_title || '📝 Staff Application • {server}', true);
        syncField('appIntroDescInput', d.intro_description || 'Hello {user}! Thank you for your interest in joining the staff team in **{server}**.\n\nYou are about to begin the application form. Please make sure you have enough time to answer all questions thoughtfully.', false);

        const startLabel = document.getElementById('appStartBtnLabel');
        if (startLabel) startLabel.value = d.start_btn_label || "Let's Start";

        const startEmoji = document.getElementById('appStartBtnEmoji');
        if (startEmoji) startEmoji.value = d.start_btn_emoji || '🚀';
        const startEmojiVisual = document.getElementById('appStartBtnEmojiVisual');
        if (startEmojiVisual) startEmojiVisual.innerHTML = renderEmojiHtmlOrChar(d.start_btn_emoji || '🚀', 18);

        const cancelLabel = document.getElementById('appCancelBtnLabel');
        if (cancelLabel) cancelLabel.value = d.cancel_btn_label || 'Cancel';

        const cancelEmoji = document.getElementById('appCancelBtnEmoji');
        if (cancelEmoji) cancelEmoji.value = d.cancel_btn_emoji || '✖️';
        const cancelEmojiVisual = document.getElementById('appCancelBtnEmojiVisual');
        if (cancelEmojiVisual) cancelEmojiVisual.innerHTML = renderEmojiHtmlOrChar(d.cancel_btn_emoji || '✖️', 18);

        // 6. Decision DMs
        const appMsg = cfg.approved_msg || {};
        syncField('appApprovedTitleInput', appMsg.title || '🎉 Application Approved • {server}', true);
        syncField('appApprovedDescInput', appMsg.description || 'Congratulations {user}!\n\nYour staff application for **{server}** has been **APPROVED**! 🎉\nYou have been granted the {role} role. Welcome to the team!', false);

        const rejMsg = cfg.rejected_msg || {};
        syncField('appRejectedTitleInput', rejMsg.title || 'Application Update • {server}', true);
        syncField('appRejectedDescInput', rejMsg.description || 'Hello {user},\n\nThank you for taking the time to apply for a staff position in **{server}**.\nAfter careful review, we regret to inform you that your application was not accepted at this time.\n\n**Reason:** {reason}\n\nYou are welcome to re-apply in the future.', false);

        // Attach Rich Emoji Editors to ensure DOM readiness
        attachRichEmojiEditor('appPanelTitleInput', true);
        attachRichEmojiEditor('appPanelDescInput');
        attachRichEmojiEditor('appPanelFooterInput', true);
        attachRichEmojiEditor('appButtonLabelInput', true);
        attachRichEmojiEditor('appIntroTitleInput', true);
        attachRichEmojiEditor('appIntroDescInput');
        attachRichEmojiEditor('appApprovedTitleInput', true);
        attachRichEmojiEditor('appApprovedDescInput');
        attachRichEmojiEditor('appRejectedTitleInput', true);
        attachRichEmojiEditor('appRejectedDescInput');

        if (typeof syncAllRichEmojiEditors === 'function') {
            syncAllRichEmojiEditors();
        }

        setupAppListenersOnce();
        updateApplicationPreview();
    } catch (err) {
        console.error('Error loading applications data:', err);
    }
}

/* ────────────────────────── RANK CARD WALLPAPER MANAGER ────────────────────────── */
async function uploadCardBackground(input, cardType = 'rank') {
    if (!input.files || !input.files[0]) return;
    if (!currentGuildId) {
        showToast("Please select a server first.");
        return;
    }
    const file = input.files[0];
    const formData = new FormData();
    formData.append('background', file);
    formData.append('card_type', cardType);
    try {
        showToast(`Uploading ${cardType} card wallpaper...`);
        const resp = await fetch(`/api/guild/${currentGuildId}/card-background/upload`, {
            method: 'POST',
            body: formData
        });
        const res = await resp.json();
        if (res.success) {
            showToast(`Custom ${cardType} wallpaper saved successfully!`);
            let statusId = `${cardType}BgStatus`;
            let wrapId = `${cardType}BgPreviewWrap`;
            let imgId = `${cardType}BgPreviewImg`;
            if (cardType === 'invite') {
                statusId = 'inviteCardBgStatus';
                wrapId = 'inviteCardBgPreviewWrap';
                imgId = 'inviteCardBgPreviewImg';
                const status2 = document.getElementById('inviteLvlBgStatus');
                const wrap2 = document.getElementById('inviteLvlBgPreviewWrap');
                const img2 = document.getElementById('inviteLvlBgPreviewImg');
                if (status2) status2.textContent = "Custom Wallpaper Active";
                if (wrap2 && img2) {
                    wrap2.style.display = 'block';
                    img2.src = res.url;
                }
            }
            const bgStatus = document.getElementById(statusId);
            const bgPreviewWrap = document.getElementById(wrapId);
            const bgPreviewImg = document.getElementById(imgId);
            if (bgStatus) bgStatus.textContent = "Custom Wallpaper Active";
            if (bgPreviewWrap && bgPreviewImg) {
                bgPreviewWrap.style.display = 'block';
                bgPreviewImg.src = res.url;
            }
            if (cardType === 'levelup' || cardType === 'rank') {
                const lvlSimCard = document.getElementById('levelCardPreview');
                if (lvlSimCard) {
                    lvlSimCard.style.backgroundImage = `linear-gradient(rgba(12, 16, 26, 0.65), rgba(12, 16, 26, 0.75)), url("${res.url}")`;
                    lvlSimCard.style.backgroundSize = 'cover';
                    lvlSimCard.style.backgroundPosition = 'center';
                }
                updateLevelPreview();
            }
        } else {
            showToast("Upload failed: " + (res.error || "Unknown error"));
        }
    } catch (e) {
        showToast("Upload error: " + e.message);
    } finally {
        input.value = "";
    }
}

async function resetCardBackground(cardType = 'rank') {
    if (!currentGuildId) return;
    try {
        const resp = await fetch(`/api/guild/${currentGuildId}/card-background/reset`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ card_type: cardType })
        });
        const res = await resp.json();
        if (res.success) {
            showToast(`Restored default ${cardType} theme!`);
            let statusId = `${cardType}BgStatus`;
            let wrapId = `${cardType}BgPreviewWrap`;
            let imgId = `${cardType}BgPreviewImg`;
            if (cardType === 'invite') {
                statusId = 'inviteCardBgStatus';
                wrapId = 'inviteCardBgPreviewWrap';
                imgId = 'inviteCardBgPreviewImg';
                const status2 = document.getElementById('inviteLvlBgStatus');
                const wrap2 = document.getElementById('inviteLvlBgPreviewWrap');
                const img2 = document.getElementById('inviteLvlBgPreviewImg');
                if (status2) status2.textContent = "Default Theme Active";
                if (wrap2) wrap2.style.display = 'none';
                if (img2) img2.src = "";
            }
            const bgStatus = document.getElementById(statusId);
            const bgPreviewWrap = document.getElementById(wrapId);
            const bgPreviewImg = document.getElementById(imgId);
            if (bgStatus) bgStatus.textContent = "Default Theme Active";
            if (bgPreviewWrap) bgPreviewWrap.style.display = 'none';
            if (bgPreviewImg) bgPreviewImg.src = "";
            if (cardType === 'levelup' || cardType === 'rank') {
                const lvlSimCard = document.getElementById('levelCardPreview');
                if (lvlSimCard) {
                    lvlSimCard.style.backgroundImage = '';
                    lvlSimCard.style.backgroundSize = '';
                    lvlSimCard.style.backgroundPosition = '';
                }
                updateLevelPreview();
            }
        }
    } catch (e) {
        showToast("Reset error: " + e.message);
    }
}

function uploadRankBackground(input) { return uploadCardBackground(input, 'rank'); }
function resetRankBackground() { return resetCardBackground('rank'); }

/* ────────────────────────── INVITE TRACKER DASHBOARD ENGINE ────────────────────────── */
let currentInvitersList = [];

async function loadInviteTrackerSettings() {
    if (!currentGuildId) return;
    try {
        if (!currentGuildChannels || currentGuildChannels.length === 0) {
            try {
                const cResp = await fetch(`/api/guild/${currentGuildId}/channels`);
                currentGuildChannels = await cResp.json();
            } catch (ce) {
                console.error("Failed to fetch channels for invite tracker:", ce);
            }
        }
        populateInviteChannelsDropdown();

        const resp = await fetch(`/api/guild/${currentGuildId}/invite-tracker`);
        const data = await resp.json();
        if (!data.success) return;

        const cfg = data.config || {};
        const toggle = document.getElementById('inviteTrackerToggle');
        if (toggle) toggle.checked = (cfg.enabled !== false);

        const chanSelect = document.getElementById('inviteChannelSelect');
        if (chanSelect && cfg.log_channel) {
            chanSelect.value = String(cfg.log_channel);
        }

        const joinMsg = document.getElementById('inviteJoinMsg');
        if (joinMsg) joinMsg.value = cfg.join_msg || "";

        const leaveMsg = document.getElementById('inviteLeaveMsg');
        if (leaveMsg) leaveMsg.value = cfg.leave_msg || "";

        const embedToggle = document.getElementById('inviteEmbedToggle');
        if (embedToggle) embedToggle.checked = (cfg.embed !== false);

        const embedTitle = document.getElementById('inviteEmbedTitle');
        if (embedTitle) embedTitle.value = cfg.embed_title || "📥 Member Joined";

        const embedColor = document.getElementById('inviteEmbedColor');
        if (embedColor) embedColor.value = cfg.embed_color || "#5865F2";

        const bannerInput = document.getElementById('inviteBannerUrlInput');
        if (bannerInput) bannerInput.value = cfg.banner_url || "";
        updateInviteBannerPreview(cfg.banner_url || "");

        // /invites Image Card Wallpaper
        const invCardStatus = document.getElementById('inviteCardBgStatus');
        const invCardWrap = document.getElementById('inviteCardBgPreviewWrap');
        const invCardImg = document.getElementById('inviteCardBgPreviewImg');
        const invCardBg = data.invite_card_background || "";
        if (invCardBg) {
            if (invCardStatus) invCardStatus.textContent = "Custom Wallpaper Active";
            if (invCardWrap && invCardImg) {
                invCardWrap.style.display = 'block';
                invCardImg.src = invCardBg;
            }
        } else {
            if (invCardStatus) invCardStatus.textContent = "Default Theme Active";
            if (invCardWrap) invCardWrap.style.display = 'none';
        }

        // Wire server emoji pickers
        const titleEmojiBtn = document.getElementById('inviteTitleEmojiBtn');
        if (titleEmojiBtn) {
            titleEmojiBtn.onclick = () => {
                if (typeof openEmojiPicker === 'function') {
                    openEmojiPicker(titleEmojiBtn, (emojiVal) => {
                        if (!emojiVal) return;
                        insertInviteVar(emojiVal, 'inviteEmbedTitle');
                    });
                }
            };
        }

        const joinEmojiBtn = document.getElementById('inviteJoinMsgEmojiBtn');
        if (joinEmojiBtn) {
            joinEmojiBtn.onclick = () => {
                if (typeof openEmojiPicker === 'function') {
                    openEmojiPicker(joinEmojiBtn, (emojiVal) => {
                        if (!emojiVal) return;
                        insertInviteVar(emojiVal, 'inviteJoinMsg');
                    });
                }
            };
        }

        const leaveEmojiBtn = document.getElementById('inviteLeaveMsgEmojiBtn');
        if (leaveEmojiBtn) {
            leaveEmojiBtn.onclick = () => {
                if (typeof openEmojiPicker === 'function') {
                    openEmojiPicker(leaveEmojiBtn, (emojiVal) => {
                        if (!emojiVal) return;
                        insertInviteVar(emojiVal, 'inviteLeaveMsg');
                    });
                }
            };
        }

        // Attach Rich Emoji Editors for universal visual emoji picker
        if (typeof attachRichEmojiEditor === 'function') {
            attachRichEmojiEditor('inviteJoinMsg');
            attachRichEmojiEditor('inviteLeaveMsg');
            attachRichEmojiEditor('inviteEmbedTitle', true);
        }
        if (typeof syncAllRichEmojiEditors === 'function') {
            syncAllRichEmojiEditors();
        }

        currentInvitersList = data.inviters || [];
        renderInvitersTable(currentInvitersList);
        renderInviteLivePreview();
    } catch (e) {
        console.error("Failed to load invite tracker settings:", e);
    }
}

function populateInviteChannelsDropdown() {
    const select = document.getElementById('inviteChannelSelect');
    if (!select) return;
    const currentVal = select.value;
    select.innerHTML = '<option value="">Disabled (No Announcements)</option>';
    
    if (Array.isArray(currentGuildChannels)) {
        currentGuildChannels.forEach(c => {
            const opt = document.createElement('option');
            opt.value = String(c.id);
            opt.textContent = '#' + (c.name || c.id);
            select.appendChild(opt);
        });
    }
    if (currentVal) select.value = currentVal;
}

function renderInviteLivePreview() {
    const previewBody = document.getElementById('invitePreviewBody');
    const previewEmbed = document.getElementById('invitePreviewEmbed');
    const previewTitle = document.getElementById('invitePreviewTitle');
    const previewDesc = document.getElementById('invitePreviewDesc');
    const embedToggle = document.getElementById('inviteEmbedToggle');
    const embedTitle = document.getElementById('inviteEmbedTitle');
    const embedColor = document.getElementById('inviteEmbedColor');
    const joinMsg = document.getElementById('inviteJoinMsg');
    const bannerWrap = document.getElementById('invitePreviewBannerWrap');
    const bannerImg = document.getElementById('invitePreviewBannerImg');
    const bannerInput = document.getElementById('inviteBannerUrlInput');

    let rawText = (joinMsg ? joinMsg.value : "") || "👋 Welcome {user} to **{guild}**!\nInvited by {inviter} (Code: `{code}`).\n📈 {inviter_name} now has **{invites}** invites (**{regular}** regular, **{bonus}** bonus, **{left}** left, **{fake}** fake)!";
    let formatted = rawText.replace(/{user}/g, "@NewMember")
                           .replace(/{user\.name}/g, "NewMember")
                           .replace(/{guild}/g, currentGuildName || "Community Server")
                           .replace(/{inviter}/g, "@TopInviter")
                           .replace(/{inviter\.name}/g, "TopInviter")
                           .replace(/{code}/g, "friday-vip")
                           .replace(/{invites}/g, "15")
                           .replace(/{regular}/g, "12")
                           .replace(/{bonus}/g, "5")
                           .replace(/{left}/g, "2")
                           .replace(/{fake}/g, "0")
                           .replace(/{total_members}/g, "1,250");

    let htmlContent = formatted;
    if (typeof renderDiscordMarkdown === 'function') {
        htmlContent = renderDiscordMarkdown(formatted);
    }

    const isEmbed = embedToggle ? embedToggle.checked : true;
    if (previewEmbed) {
        if (isEmbed) {
            previewEmbed.style.display = 'flex';
            const rawTitle = (embedTitle && embedTitle.value.trim()) ? embedTitle.value.trim() : "📥 Member Joined";
            if (previewTitle) {
                if (typeof renderDiscordMarkdown === 'function') {
                    previewTitle.innerHTML = renderDiscordMarkdown(rawTitle);
                } else {
                    previewTitle.textContent = rawTitle;
                }
            }
            if (previewDesc) previewDesc.innerHTML = htmlContent;
            if (embedColor) previewEmbed.style.borderLeftColor = embedColor.value || "#5865F2";
            if (previewBody) previewBody.innerHTML = "";

            const bannerUrl = bannerInput ? bannerInput.value.trim() : "";
            if (bannerWrap && bannerImg) {
                if (bannerUrl) {
                    bannerImg.src = bannerUrl;
                    bannerWrap.style.display = 'block';
                } else {
                    bannerWrap.style.display = 'none';
                }
            }
        } else {
            previewEmbed.style.display = 'none';
            if (previewBody) previewBody.innerHTML = htmlContent;
        }
    }
}

function renderInvitersTable(inviters) {
    const tbody = document.getElementById('invitersTableBody');
    if (!tbody) return;

    if (!inviters || inviters.length === 0) {
        tbody.innerHTML = `<tr><td colspan="8" style="padding: 24px; text-align: center; color: var(--text-muted);">No invite records found. Members will populate here as they invite others.</td></tr>`;
        return;
    }

    let rows = '';
    inviters.forEach((inv, idx) => {
        const medal = idx === 0 ? '🥇' : idx === 1 ? '🥈' : idx === 2 ? '🥉' : `#${idx + 1}`;
        const safeName = (typeof escapeHtml === 'function') ? escapeHtml(inv.name) : inv.name;
        rows += `
            <tr style="border-bottom: 1px solid var(--border-card); transition: background 0.2s;">
                <td style="padding: 10px 12px; font-weight: 700; color: #fff;">${medal}</td>
                <td style="padding: 10px 12px;">
                    <div style="display: flex; align-items: center; gap: 10px;">
                        <img src="${inv.avatar}" style="width: 28px; height: 28px; border-radius: 50%; object-fit: cover;" onerror="this.src='/static/avatar.png'">
                        <div>
                            <div style="font-weight: 600; color: #fff;">${safeName}</div>
                            <div style="font-size: 11px; color: var(--text-muted);">ID: ${inv.user_id}</div>
                        </div>
                    </div>
                </td>
                <td style="padding: 10px 12px; font-weight: 700; color: #6366f1; font-size: 14px;">${inv.total}</td>
                <td style="padding: 10px 12px; color: var(--text-secondary);">${inv.regular}</td>
                <td style="padding: 10px 12px; color: #10b981; font-weight: 600;">+${inv.bonus}</td>
                <td style="padding: 10px 12px; color: #ef4444;">-${inv.left}</td>
                <td style="padding: 10px 12px; color: #f59e0b;">${inv.fake}</td>
                <td style="padding: 10px 12px; text-align: right;">
                    <button class="btn btn-secondary btn-action-secondary" style="padding: 4px 8px; font-size: 11px; margin-right: 4px;" onclick="adjustInviteBonus('${inv.user_id}', 1, 'add')">+1</button>
                    <button class="btn btn-secondary btn-action-secondary" style="padding: 4px 8px; font-size: 11px; margin-right: 4px;" onclick="adjustInviteBonus('${inv.user_id}', 5, 'add')">+5</button>
                    <button class="btn btn-secondary btn-action-secondary" style="padding: 4px 8px; font-size: 11px; color: #ef4444;" onclick="adjustInviteBonus('${inv.user_id}', 1, 'remove')">-1</button>
                </td>
            </tr>
        `;
    });
    tbody.innerHTML = rows;
}

function filterInvitersTable(query) {
    const q = (query || "").toLowerCase().trim();
    if (!q) {
        renderInvitersTable(currentInvitersList);
        return;
    }
    const filtered = currentInvitersList.filter(inv => {
        return inv.name.toLowerCase().includes(q) || inv.user_id.includes(q);
    });
    renderInvitersTable(filtered);
}

async function adjustInviteBonus(userId, amount, action) {
    if (!currentGuildId) return;
    try {
        const resp = await fetch(`/api/guild/${currentGuildId}/invite-tracker/bonus`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ user_id: userId, amount: amount, action: action })
        });
        const res = await resp.json();
        if (res.success) {
            showToast(`${action === 'add' ? 'Added' : 'Removed'} ${amount} bonus invite(s)!`);
            await loadInviteTrackerSettings();
        } else {
            showToast("Failed to adjust bonus: " + (res.error || "Unknown error"));
        }
    } catch (e) {
        showToast("Error: " + e.message);
    }
}

async function saveInviteTrackerSettings() {
    if (!currentGuildId) return;
    const toggle = document.getElementById('inviteTrackerToggle');
    const chanSelect = document.getElementById('inviteChannelSelect');
    const joinMsg = document.getElementById('inviteJoinMsg');
    const leaveMsg = document.getElementById('inviteLeaveMsg');
    const embedToggle = document.getElementById('inviteEmbedToggle');
    const embedTitle = document.getElementById('inviteEmbedTitle');
    const embedColor = document.getElementById('inviteEmbedColor');
    const bannerInput = document.getElementById('inviteBannerUrlInput');

    const payload = {
        enabled: toggle ? toggle.checked : true,
        log_channel: chanSelect ? chanSelect.value : "",
        join_msg: joinMsg ? joinMsg.value : "",
        leave_msg: leaveMsg ? leaveMsg.value : "",
        embed: embedToggle ? embedToggle.checked : true,
        embed_title: embedTitle ? embedTitle.value : "📥 Member Joined",
        embed_color: embedColor ? embedColor.value : "#5865F2",
        banner_url: bannerInput ? bannerInput.value.trim() : ""
    };

    try {
        const resp = await fetch(`/api/guild/${currentGuildId}/invite-tracker/save`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        const res = await resp.json();
        if (res.success) {
            showToast("Invite tracker settings saved successfully!");
        } else {
            showToast("Failed to save: " + (res.error || "Unknown error"));
        }
    } catch (e) {
        showToast("Save error: " + e.message);
    }
}

async function testInviteMessage(type) {
    if (!currentGuildId) return;
    const chanSelect = document.getElementById('inviteChannelSelect');
    const channelId = chanSelect ? chanSelect.value : "";
    if (!channelId) {
        showToast("Please select an Announcement Channel first!");
        return;
    }

    const statusEl = document.getElementById('inviteTestStatus');
    if (statusEl) {
        statusEl.textContent = "Dispatching...";
        statusEl.style.opacity = "1";
    }

    try {
        const resp = await fetch(`/api/guild/${currentGuildId}/invite-tracker/test`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ channel_id: channelId, type: type })
        });
        const res = await resp.json();
        if (res.success) {
            if (statusEl) {
                statusEl.textContent = `Sent ${type} card to #${res.channel_name}!`;
                setTimeout(() => { statusEl.style.opacity = "0"; }, 3500);
            }
            showToast(`Sent ${type} card to #${res.channel_name}!`);
        } else {
            if (statusEl) statusEl.style.opacity = "0";
            showToast("Test failed: " + (res.error || "Unknown error"));
        }
    } catch (e) {
        if (statusEl) statusEl.style.opacity = "0";
        showToast("Dispatch error: " + e.message);
    }
}

function updateInviteBannerPreview(url) {
    const wrap = document.getElementById('inviteBannerPreviewWrap');
    const img = document.getElementById('inviteBannerPreviewImg');
    const status = document.getElementById('inviteBannerStatus');
    const clean = (url || "").trim();

    if (clean) {
        if (img) img.src = clean;
        if (wrap) wrap.style.display = 'block';
        if (status) {
            status.textContent = "Custom Banner Active";
            status.style.color = "#10b981";
        }
    } else {
        if (img) img.src = "";
        if (wrap) wrap.style.display = 'none';
        if (status) {
            status.textContent = "No Banner Active";
            status.style.color = "var(--text-muted)";
        }
    }
}

async function uploadInviteBanner(input) {
    if (!input || !input.files || input.files.length === 0) return;
    if (!currentGuildId) {
        showToast("Please select a server first!");
        return;
    }
    const file = input.files[0];
    const statusEl = document.getElementById('inviteBannerStatus');
    if (statusEl) {
        statusEl.textContent = "Uploading banner...";
        statusEl.style.color = "#6366f1";
    }

    const formData = new FormData();
    formData.append('banner', file);

    try {
        const resp = await fetch(`/api/guild/${currentGuildId}/invite-tracker/upload-banner`, {
            method: 'POST',
            body: formData
        });
        const res = await resp.json();
        if (res.success && res.banner_url) {
            const urlInput = document.getElementById('inviteBannerUrlInput');
            if (urlInput) urlInput.value = res.banner_url;
            updateInviteBannerPreview(res.banner_url);
            renderInviteLivePreview();
            showToast("Banner uploaded and attached!");
        } else {
            showToast("Banner upload failed: " + (res.error || "Unknown error"));
            if (statusEl) statusEl.textContent = "Upload failed";
        }
    } catch (e) {
        showToast("Upload error: " + e.message);
        if (statusEl) statusEl.textContent = "Upload error";
    } finally {
        input.value = "";
    }
}

function resetInviteBanner() {
    const urlInput = document.getElementById('inviteBannerUrlInput');
    if (urlInput) urlInput.value = "";
    updateInviteBannerPreview("");
    renderInviteLivePreview();
    showToast("Banner removed.");
}

function onInviteBannerUrlChanged(val) {
    updateInviteBannerPreview(val);
    renderInviteLivePreview();
}

function insertInviteVar(val, targetId) {
    const el = document.getElementById(targetId);
    if (!el) return;
    const start = el.selectionStart || 0;
    const end = el.selectionEnd || 0;
    const text = el.value || "";
    el.value = text.substring(0, start) + val + text.substring(end);
    el.focus();
    el.selectionStart = el.selectionEnd = start + val.length;
    renderInviteLivePreview();
}

function switchProgressionSubtab(tab) {
    const btnLevels = document.getElementById('subtabProgressionLevels');
    const btnInvites = document.getElementById('subtabProgressionInvites');
    const panelLevels = document.getElementById('progressionLevelsPanel');
    const panelInvites = document.getElementById('progressionInvitesPanel');

    if (tab === 'invites') {
        if (btnLevels) btnLevels.classList.remove('active');
        if (btnInvites) btnInvites.classList.add('active');
        if (panelLevels) panelLevels.style.display = 'none';
        if (panelInvites) panelInvites.style.display = 'block';
        if (typeof loadInviteTrackerSettings === 'function') loadInviteTrackerSettings();
    } else {
        if (btnInvites) btnInvites.classList.remove('active');
        if (btnLevels) btnLevels.classList.add('active');
        if (panelInvites) panelInvites.style.display = 'none';
        if (panelLevels) panelLevels.style.display = 'block';
        if (typeof loadLevelingData === 'function') loadLevelingData();
    }
}



// ───────────────────── MODULE: SERVER BOOSTER PERKS & CARDS ─────────────────────

let currentBoosterConfig = null;

function populateBoosterChannelsAndRoles(savedChanId, savedRoleId) {
    const chanSelect = document.getElementById('boosterChannelSelect');
    const roleSelect = document.getElementById('boosterRewardRoleSelect');

    const chans = (typeof currentGuildChannels !== 'undefined' && Array.isArray(currentGuildChannels)) ? currentGuildChannels : [];
    const roles = (typeof currentGuildRoles !== 'undefined' && Array.isArray(currentGuildRoles)) ? currentGuildRoles : [];

    const targetChanId = String(savedChanId !== undefined && savedChanId !== null ? savedChanId : (chanSelect ? chanSelect.value : '')).trim();
    const targetRoleId = String(savedRoleId !== undefined && savedRoleId !== null ? savedRoleId : (roleSelect ? roleSelect.value : '')).trim();

    if (chanSelect) {
        let chanHtml = '<option value="">Select a channel...</option>';
        let chanMatched = false;
        chans.forEach(c => {
            const isSel = targetChanId && String(c.id) === targetChanId;
            if (isSel) chanMatched = true;
            chanHtml += `<option value="${c.id}" ${isSel ? 'selected' : ''}># ${escapeHtml(c.name)}</option>`;
        });
        if (targetChanId && !chanMatched) {
            chanHtml += `<option value="${targetChanId}" selected># channel (${targetChanId})</option>`;
        }
        chanSelect.innerHTML = chanHtml;
    }

    if (roleSelect) {
        let roleHtml = '<option value="">No automatic role</option>';
        let roleMatched = false;
        roles.forEach(r => {
            if (r.name !== '@everyone') {
                const isSel = targetRoleId && String(r.id) === targetRoleId;
                if (isSel) roleMatched = true;
                roleHtml += `<option value="${r.id}" ${isSel ? 'selected' : ''}>${escapeHtml(r.name)}</option>`;
            }
        });
        if (targetRoleId && !roleMatched) {
            roleHtml += `<option value="${targetRoleId}" selected>Role (${targetRoleId})</option>`;
        }
        roleSelect.innerHTML = roleHtml;
    }
}

async function loadBoosterSettings() {
    if (!currentGuildId) return;

    // Ensure channels & roles are available from API if not yet loaded
    if ((!currentGuildChannels || currentGuildChannels.length === 0) && currentGuildId) {
        try {
            const cResp = await fetch(`/api/guild/${currentGuildId}/channels`);
            const cData = await cResp.json();
            if (Array.isArray(cData) && cData.length) currentGuildChannels = cData;
        } catch (e) {}
    }
    if ((!currentGuildRoles || currentGuildRoles.length === 0) && currentGuildId) {
        try {
            const rResp = await fetch(`/api/guild/${currentGuildId}/roles`);
            const rData = await rResp.json();
            if (Array.isArray(rData) && rData.length) currentGuildRoles = rData;
        } catch (e) {}
    }

    try {
        const res = await fetch(`/api/guild/${currentGuildId}/booster`);
        const data = await res.json();
        if (!data.success) return;

        const cfg = data.config || {};
        currentBoosterConfig = cfg;

        // Telemetry
        const boosts = data.current_boosts || 0;
        const tier = data.current_tier || 0;
        const statsLabel = document.getElementById('boosterLiveStatsLabel');
        if (statsLabel) {
            statsLabel.textContent = `${boosts} Boosts • Tier ${tier}`;
        }
        const tierBadge = document.getElementById('boosterLiveCardTierBadge');
        if (tierBadge) {
            tierBadge.textContent = tier > 0 ? `TIER ${tier}` : `TIER 0`;
        }

        // Toggle
        const enableToggle = document.getElementById('boosterEnableToggle');
        if (enableToggle) enableToggle.checked = (cfg.enabled !== false);

        // Populate selects
        populateBoosterChannelsAndRoles(cfg.channel_id, cfg.reward_role_id);

        // Revoke on unboost
        const revokeToggle = document.getElementById('boosterRevokeOnUnboostToggle');
        if (revokeToggle) revokeToggle.checked = (cfg.remove_role_on_unboost !== false);

        // Mode
        const modeSelect = document.getElementById('boosterModeSelect');
        if (modeSelect) modeSelect.value = cfg.mode || 'both';

        // Messages
        const annMsg = document.getElementById('boosterAnnouncementMsg');
        if (annMsg) {
            annMsg.value = cfg.announcement_message || "🚀 Huge thank you to {user} for boosting **{guild}**! You unlocked {reward_role} perks! ✨";
        }

        const dmToggle = document.getElementById('boosterDmEnableToggle');
        if (dmToggle) dmToggle.checked = (cfg.dm_enabled !== false);

        const dmMsg = document.getElementById('boosterDmMsg');
        if (dmMsg) {
            dmMsg.value = cfg.dm_message || "💜 Huge thank you for boosting **{guild}**, {user}!\nYou've unlocked exclusive booster perks and our deepest appreciation! ✨";
        }

        // Wallpaper preview
        updateBoosterWallpaperDisplay(data.wallpaper_url);

        // Attach rich emoji pickers to both textareas
        const annEmojiBtn = document.getElementById('boosterAnnouncementEmojiBtn');
        if (annEmojiBtn && !annEmojiBtn.dataset.bound) {
            annEmojiBtn.dataset.bound = "true";
            annEmojiBtn.addEventListener('click', (e) => {
                e.stopPropagation();
                if (typeof openEmojiPickerForInput === 'function') {
                    openEmojiPickerForInput(annMsg);
                } else if (typeof openEmojiPickerForTarget === 'function') {
                    openEmojiPickerForTarget(annMsg);
                }
            });
        }
        const dmEmojiBtn = document.getElementById('boosterDmEmojiBtn');
        if (dmEmojiBtn && !dmEmojiBtn.dataset.bound) {
            dmEmojiBtn.dataset.bound = "true";
            dmEmojiBtn.addEventListener('click', (e) => {
                e.stopPropagation();
                if (typeof openEmojiPickerForInput === 'function') {
                    openEmojiPickerForInput(dmMsg);
                } else if (typeof openEmojiPickerForTarget === 'function') {
                    openEmojiPickerForTarget(dmMsg);
                }
            });
        }

        updateBoosterLivePreview();
    } catch (e) {
        console.error("Failed to load booster settings:", e);
    }
}

function updateBoosterWallpaperDisplay(url) {
    const thumb = document.getElementById('boosterWallpaperThumb');
    const placeholder = document.getElementById('boosterWallpaperPlaceholder');
    const mockCard = document.getElementById('boosterLiveCardMock');

    if (url) {
        if (thumb) {
            thumb.src = url;
            thumb.style.display = 'block';
        }
        if (placeholder) placeholder.style.display = 'none';
        if (mockCard) {
            mockCard.style.backgroundImage = `linear-gradient(135deg, rgba(10, 12, 18, 0.75), rgba(15, 23, 42, 0.85)), url('${url}')`;
            mockCard.style.backgroundSize = 'cover';
            mockCard.style.backgroundPosition = 'center';
        }
    } else {
        if (thumb) {
            thumb.src = '';
            thumb.style.display = 'none';
        }
        if (placeholder) placeholder.style.display = 'block';
        if (mockCard) {
            mockCard.style.backgroundImage = 'linear-gradient(135deg, rgba(244, 127, 255, 0.08), rgba(15, 23, 42, 0.95))';
        }
    }
}

async function saveBoosterSettings(showToast = true) {
    if (!currentGuildId) return;

    const statusEl = document.getElementById('boosterSaveStatus');
    if (statusEl) {
        statusEl.textContent = "Saving booster settings...";
        statusEl.style.color = "#f47fff";
    }

    const payload = {
        enabled: document.getElementById('boosterEnableToggle')?.checked ?? true,
        channel_id: document.getElementById('boosterChannelSelect')?.value || "",
        reward_role_id: document.getElementById('boosterRewardRoleSelect')?.value || "",
        remove_role_on_unboost: document.getElementById('boosterRevokeOnUnboostToggle')?.checked ?? true,
        mode: document.getElementById('boosterModeSelect')?.value || "both",
        announcement_message: document.getElementById('boosterAnnouncementMsg')?.value || "",
        dm_enabled: document.getElementById('boosterDmEnableToggle')?.checked ?? true,
        dm_message: document.getElementById('boosterDmMsg')?.value || "",
        embed_color: "#f47fff"
    };

    try {
        const resp = await fetch(`/api/guild/${currentGuildId}/booster`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        const data = await resp.json();
        if (data.success) {
            currentBoosterConfig = data.config;
            if (statusEl) {
                statusEl.textContent = "✅ Booster settings saved successfully!";
                statusEl.style.color = "#10b981";
                setTimeout(() => {
                    statusEl.textContent = "Make sure to click Save to apply changes.";
                    statusEl.style.color = "#94a3b8";
                }, 3000);
            }
            if (showToast && typeof showNotification === 'function') {
                showNotification("Booster settings saved successfully!", "success");
            }
        } else {
            throw new Error(data.error || "Save failed");
        }
    } catch (e) {
        if (statusEl) {
            statusEl.textContent = `❌ Error: ${e.message}`;
            statusEl.style.color = "#ef4444";
        }
        if (showToast && typeof showNotification === 'function') {
            showNotification(`Error: ${e.message}`, "error");
        }
    }
}

async function uploadBoosterWallpaper(inputEl) {
    if (!currentGuildId || !inputEl || !inputEl.files || !inputEl.files[0]) return;
    const file = inputEl.files[0];
    const formData = new FormData();
    formData.append('file', file);

    const statusEl = document.getElementById('boosterWallpaperStatus');
    if (statusEl) {
        statusEl.textContent = "Uploading wallpaper...";
        statusEl.style.color = "#f47fff";
        statusEl.style.display = "block";
    }

    try {
        const resp = await fetch(`/api/guild/${currentGuildId}/booster/wallpaper`, {
            method: 'POST',
            body: formData
        });
        const data = await resp.json();
        if (data.success) {
            updateBoosterWallpaperDisplay(data.url);
            if (statusEl) {
                statusEl.textContent = "✅ Custom booster wallpaper uploaded!";
                statusEl.style.color = "#10b981";
                setTimeout(() => { statusEl.style.display = "none"; }, 3000);
            }
            if (typeof showNotification === 'function') {
                showNotification("Custom booster wallpaper updated!", "success");
            }
        } else {
            throw new Error(data.error || "Upload failed");
        }
    } catch (e) {
        if (statusEl) {
            statusEl.textContent = `❌ ${e.message}`;
            statusEl.style.color = "#ef4444";
        }
    }
    inputEl.value = "";
}

async function resetBoosterWallpaper() {
    if (!currentGuildId) return;
    if (!confirm("Are you sure you want to reset the booster card wallpaper to the default dark celestial theme?")) return;

    try {
        const resp = await fetch(`/api/guild/${currentGuildId}/booster/wallpaper/reset`, {
            method: 'POST'
        });
        const data = await resp.json();
        if (data.success) {
            updateBoosterWallpaperDisplay("");
            if (typeof showNotification === 'function') {
                showNotification("Booster card wallpaper reset to default!", "success");
            }
        }
    } catch (e) {
        console.error("Reset wallpaper failed:", e);
    }
}

async function sendBoosterTest() {
    if (!currentGuildId) return;
    const testBtn = document.getElementById('boosterSendTestBtn');
    const chanSelect = document.getElementById('boosterChannelSelect');
    const targetChanId = chanSelect ? chanSelect.value : "";

    if (!targetChanId) {
        alert("Please select an Announcement Channel before sending a test card!");
        if (chanSelect) chanSelect.focus();
        return;
    }

    if (testBtn) {
        testBtn.disabled = true;
        testBtn.innerHTML = "⏳ Sending Test to Server...";
    }

    const payload = {
        channel_id: targetChanId,
        reward_role_id: document.getElementById('boosterRewardRoleSelect')?.value || "",
        mode: document.getElementById('boosterModeSelect')?.value || "both",
        announcement_message: document.getElementById('boosterAnnouncementMsg')?.value || ""
    };

    try {
        const resp = await fetch(`/api/guild/${currentGuildId}/booster/test`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        const data = await resp.json();
        if (data.success) {
            if (typeof showNotification === 'function') {
                showNotification(`🚀 Test booster card sent to #${data.channel_name}!`, "success");
            } else {
                alert(`🚀 Test booster card sent to #${data.channel_name}!`);
            }
        } else {
            throw new Error(data.error || "Failed to send test card");
        }
    } catch (e) {
        if (typeof showNotification === 'function') {
            showNotification(`Failed to send test: ${e.message}`, "error");
        } else {
            alert(`Failed to send test: ${e.message}`);
        }
    } finally {
        if (testBtn) {
            testBtn.disabled = false;
            testBtn.innerHTML = "🚀 Send Live Test to Server";
        }
    }
}

function insertBoosterVar(val, targetId) {
    const el = document.getElementById(targetId);
    if (!el) return;
    const start = el.selectionStart || 0;
    const end = el.selectionEnd || 0;
    const text = el.value || "";
    el.value = text.substring(0, start) + val + text.substring(end);
    el.focus();
    el.selectionStart = el.selectionEnd = start + val.length;
    updateBoosterLivePreview();
}

function updateBoosterLivePreview() {
    const rawMsg = document.getElementById('boosterAnnouncementMsg')?.value || "";
    const previewEl = document.getElementById('boosterLiveMessageText');
    const cardContainer = document.getElementById('boosterLiveCardContainer');
    const mode = document.getElementById('boosterModeSelect')?.value || "both";

    if (cardContainer) {
        cardContainer.style.display = (mode === 'text') ? 'none' : 'block';
    }

    if (previewEl) {
        if (mode === 'image') {
            previewEl.style.display = 'none';
        } else {
            previewEl.style.display = 'block';
            let txt = rawMsg || "🚀 Huge thank you to {user} for boosting **{guild}**! You unlocked {reward_role} perks! ✨";
            const roleSelect = document.getElementById('boosterRewardRoleSelect');
            let roleName = "@Booster";
            if (roleSelect && roleSelect.selectedIndex > 0) {
                roleName = "@" + (roleSelect.options[roleSelect.selectedIndex].text || "Booster");
            }
            txt = txt.replace(/{user}/g, "@Mayuresh.exe")
                     .replace(/{username}/g, "mayuresh_wadile28")
                     .replace(/{guild}/g, "Friday Hub")
                     .replace(/{boosts}/g, "6")
                     .replace(/{tier}/g, "1")
                     .replace(/{reward_role}/g, roleName);
            
            if (typeof renderDiscordMarkdown === 'function') {
                previewEl.innerHTML = renderDiscordMarkdown(txt);
            } else {
                previewEl.textContent = txt;
            }
        }
    }
}

// ───────────────────── Media Channels & Cross-Channel Alerts ─────────────────────

window.insertMediaVar = function(tag) {
    const msgEl = document.getElementById('mediaAnnounceMessage');
    if (!msgEl) return;
    const start = msgEl.selectionStart || 0;
    const end = msgEl.selectionEnd || 0;
    const val = msgEl.value || "";
    msgEl.value = val.substring(0, start) + tag + val.substring(end);
    msgEl.focus();
    msgEl.selectionStart = msgEl.selectionEnd = start + tag.length;
    updateMediaLivePreview();
};

function updateMediaLivePreview() {
    const previewEl = document.getElementById('mediaLivePreviewText');
    const msgEl = document.getElementById('mediaAnnounceMessage');
    const chSelect = document.getElementById('mediaAnnounceChannelSelect');
    if (!previewEl || !msgEl) return;

    let txt = msgEl.value || "{user} just shared a new image/video in {channel}! Go check it out! ✨";
    let chName = "media-channel";
    if (chSelect && chSelect.selectedIndex > 0) {
        chName = (chSelect.options[chSelect.selectedIndex].text || "media-channel").replace(/^#/, "");
    }

    // Replace variables with Discord markdown syntax so renderDiscordMarkdown escapes safely and formats realistic pills
    let previewFormatted = txt
        .replace(/{user}/g, '<@Mayuresh>')
        .replace(/{user_name}/g, 'Mayuresh')
        .replace(/{channel}/g, `<#${chName}>`)
        .replace(/{channel_name}/g, chName);

    if (typeof renderDiscordMarkdown === 'function') {
        previewEl.innerHTML = renderDiscordMarkdown(previewFormatted);
    } else {
        previewEl.textContent = previewFormatted;
    }
}

async function loadMediaAnnouncementsSettings() {
    const gid = currentGuildId;
    if (!gid) return;

    const listContainer = document.getElementById('mediaChannelsListContainer');
    const chSelect = document.getElementById('mediaAnnounceChannelSelect');
    const newChSelect = document.getElementById('mediaNewChannelSelect');
    const toggle = document.getElementById('mediaAnnounceToggle');
    const msgEl = document.getElementById('mediaAnnounceMessage');

    try {
        const res = await fetch(`/api/guild/${gid}/media-announcements`);
        const data = await res.json();
        if (!data.success) return;

        // Toggle state
        if (toggle) toggle.checked = !!data.enabled;

        // Message
        if (msgEl) {
            msgEl.value = data.message || "{user} just shared a new image/video in {channel}! Go check it out! ✨";
        }

        // Channel dropdowns
        if (chSelect) {
            chSelect.innerHTML = '<option value="">-- Select Channel --</option>';
            (data.all_channels || []).forEach(c => {
                const opt = document.createElement('option');
                opt.value = c.id;
                opt.textContent = '#' + c.name;
                if (c.id === data.channel_id) opt.selected = true;
                chSelect.appendChild(opt);
            });
        }

        if (newChSelect) {
            newChSelect.innerHTML = '<option value="">-- Choose Channel to make Media-Only --</option>';
            const existingIds = new Set((data.media_channels || []).map(m => m.id));
            (data.all_channels || []).forEach(c => {
                if (!existingIds.has(c.id)) {
                    const opt = document.createElement('option');
                    opt.value = c.id;
                    opt.textContent = '#' + c.name;
                    newChSelect.appendChild(opt);
                }
            });
        }

        // Render Media Channels list
        if (listContainer) {
            if (!data.media_channels || data.media_channels.length === 0) {
                listContainer.innerHTML = '<div style="text-align: center; padding: 24px; color: var(--text-muted); font-size: 13px;">No media-only channels configured yet. Select a channel above to add one!</div>';
            } else {
                listContainer.innerHTML = data.media_channels.map(ch => `
                    <div style="display: flex; justify-content: space-between; align-items: center; background: rgba(255,255,255,0.03); border: 1px solid var(--border-color); border-radius: 8px; padding: 10px 14px;">
                        <div style="display: flex; align-items: center; gap: 10px;">
                            <span style="color: #38bdf8; font-size: 16px;">📸</span>
                            <span style="font-weight: 600; color: #fff;">#${ch.name}</span>
                            <span style="font-size: 11px; color: var(--text-muted); font-family: monospace;">(${ch.id})</span>
                        </div>
                        <button type="button" class="btn btn-sm btn-danger" onclick="removeMediaChannel('${ch.id}')" style="padding: 4px 10px; font-size: 12px; border-radius: 6px;">
                            Remove
                        </button>
                    </div>
                `).join('');
            }
        }

        updateMediaLivePreview();
    } catch (err) {
        console.error("Failed to load media announcements settings:", err);
    }
}

async function removeMediaChannel(chId) {
    const gid = currentGuildId;
    if (!gid || !chId) return;
    try {
        const res = await fetch(`/api/guild/${gid}/media-channels/remove`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ channel_id: chId })
        });
        const data = await res.json();
        if (data.success) {
            if (typeof showToast === 'function') showToast("Removed channel from media-only list.", "success");
            loadMediaAnnouncementsSettings();
        } else {
            if (typeof showToast === 'function') showToast(data.error || "Failed to remove channel.", "error");
        }
    } catch (err) {
        console.error("Failed to remove media channel:", err);
    }
}

function initMediaAnnouncementsUI() {
    const saveBtn = document.getElementById('saveMediaAnnouncementBtn');
    const addChBtn = document.getElementById('addMediaChannelBtn');
    const emojiBtn = document.getElementById('mediaEmojiPickerBtn');
    const msgEl = document.getElementById('mediaAnnounceMessage');
    const chSelect = document.getElementById('mediaAnnounceChannelSelect');

    if (msgEl) {
        msgEl.addEventListener('input', updateMediaLivePreview);
    }
    if (chSelect) {
        chSelect.addEventListener('change', updateMediaLivePreview);
    }

    if (emojiBtn) {
        emojiBtn.addEventListener('click', (e) => {
            e.preventDefault();
            if (typeof openEmojiPicker === 'function') {
                openEmojiPicker(emojiBtn, (val) => {
                    window.insertMediaVar(val);
                });
            }
        });
    }

    if (saveBtn) {
        saveBtn.addEventListener('click', async () => {
            const gid = currentGuildId;
            if (!gid) return;

            const toggle = document.getElementById('mediaAnnounceToggle');
            const chSelect = document.getElementById('mediaAnnounceChannelSelect');
            const msgEl = document.getElementById('mediaAnnounceMessage');

            const payload = {
                enabled: toggle ? toggle.checked : false,
                channel_id: chSelect ? chSelect.value : "",
                message: msgEl ? msgEl.value.trim() : ""
            };

            saveBtn.disabled = true;
            saveBtn.innerHTML = '<span>Saving...</span>';

            try {
                const res = await fetch(`/api/guild/${gid}/media-announcements`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(payload)
                });
                const data = await res.json();
                if (data.success) {
                    if (typeof showToast === 'function') showToast("Media announcement settings saved successfully! ✨", "success");
                } else {
                    if (typeof showToast === 'function') showToast(data.error || "Failed to save settings.", "error");
                }
            } catch (err) {
                console.error("Save media announcements error:", err);
                if (typeof showToast === 'function') showToast("Network error saving settings.", "error");
            } finally {
                saveBtn.disabled = false;
                saveBtn.innerHTML = `<svg fill="none" height="16" stroke="currentColor" stroke-width="2" viewbox="0 0 24 24" width="16"><path d="M19 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11l5 5v11a2 2 0 0 1-2 2z"></path><polyline points="17 21 17 13 7 13 7 21"></polyline><polyline points="7 3 7 8 15 8"></polyline></svg> Save Announcement Settings`;
            }
        });
    }

    if (addChBtn) {
        addChBtn.addEventListener('click', async () => {
            const gid = currentGuildId;
            const newChSelect = document.getElementById('mediaNewChannelSelect');
            if (!gid || !newChSelect || !newChSelect.value) {
                if (typeof showToast === 'function') showToast("Please select a channel first.", "warning");
                return;
            }

            try {
                const res = await fetch(`/api/guild/${gid}/media-channels/add`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ channel_id: newChSelect.value })
                });
                const data = await res.json();
                if (data.success) {
                    if (typeof showToast === 'function') showToast("Channel added to media-only list! 📸", "success");
                    loadMediaAnnouncementsSettings();
                } else {
                    if (typeof showToast === 'function') showToast(data.error || "Failed to add channel.", "error");
                }
            } catch (err) {
                console.error("Add media channel error:", err);
            }
        });
    }
}

document.addEventListener('DOMContentLoaded', () => {
    initMediaAnnouncementsUI();
});

// ───────────────────── The Court of Friday (AI Vibe Tribunal) ─────────────────────

let courtInitialized = false;

async function loadCourtSettings() {
    const gid = currentGuildId;
    if (!gid) return;

    try {
        const res = await fetch(`/api/guild/${gid}/court`);
        const data = await res.json();
        if (!data.success) {
            console.error("Court data load failed:", data.error);
            return;
        }

        const cfg = data.config || {};
        const channels = data.channels || [];
        const roles = data.roles || [];
        const cases = data.cases || [];
        const records = data.records || [];

        // 1. Core settings
        const enabledToggle = document.getElementById('courtEnabledToggle');
        if (enabledToggle) enabledToggle.checked = cfg.enabled !== false;

        const channelSelect = document.getElementById('courtChannelSelect');
        if (channelSelect) {
            channelSelect.innerHTML = '<option value="">Any Text Channel (Unrestricted)</option>';
            channels.forEach(ch => {
                const opt = document.createElement('option');
                opt.value = ch.id;
                opt.textContent = `#${ch.name}`;
                if (String(cfg.court_channel) === String(ch.id)) opt.selected = true;
                channelSelect.appendChild(opt);
            });
        }

        const juryVotingToggle = document.getElementById('courtJuryVotingToggle');
        if (juryVotingToggle) juryVotingToggle.checked = cfg.jury_voting !== false;

        const juryDurInput = document.getElementById('courtJuryDurationInput');
        if (juryDurInput) juryDurInput.value = cfg.jury_duration || 45;

        const summonsTimeoutInput = document.getElementById('courtSummonsTimeoutInput');
        if (summonsTimeoutInput) summonsTimeoutInput.value = cfg.summons_timeout || 90;

        const evidenceLimitInput = document.getElementById('courtEvidenceLimitInput');
        if (evidenceLimitInput) evidenceLimitInput.value = cfg.evidence_limit || 15;

        // 2. Roles
        const guiltyRoleSelect = document.getElementById('courtGuiltyRoleSelect');
        if (guiltyRoleSelect) {
            guiltyRoleSelect.innerHTML = '<option value="">None (Verbal Roast Only)</option>';
            roles.forEach(r => {
                const opt = document.createElement('option');
                opt.value = r.id;
                opt.textContent = `@${r.name}`;
                if (String(cfg.guilty_role) === String(r.id)) opt.selected = true;
                guiltyRoleSelect.appendChild(opt);
            });
        }

        const innocentRoleSelect = document.getElementById('courtInnocentRoleSelect');
        if (innocentRoleSelect) {
            innocentRoleSelect.innerHTML = '<option value="">None (No Role)</option>';
            roles.forEach(r => {
                const opt = document.createElement('option');
                opt.value = r.id;
                opt.textContent = `@${r.name}`;
                if (String(cfg.innocent_role) === String(r.id)) opt.selected = true;
                innocentRoleSelect.appendChild(opt);
            });
        }

        const roleDurationInput = document.getElementById('courtRoleDurationInput');
        if (roleDurationInput) roleDurationInput.value = cfg.role_duration || 60;

        // 3. Emojis (Visually rendered SVG / image)
        const emojis = cfg.emojis || {};

        setCourtEmojiVisual('courtGavelInput', 'courtGavelTile', emojis.gavel || '⚖️');
        setCourtEmojiVisual('courtGuiltyInput', 'courtGuiltyTile', emojis.guilty || '🔴');
        setCourtEmojiVisual('courtInnocentInput', 'courtInnocentTile', emojis.innocent || '🟢');
        setCourtEmojiVisual('courtDocketInput', 'courtDocketTile', emojis.docket || '📜');

        // 4. Render Case Dockets Table
        renderCourtCasesTable(cases);

        // 5. Render Standings & Leaderboard
        renderCourtStandings(records);

        initCourtEventListeners();

    } catch (err) {
        console.error("Error loading Court settings:", err);
    }
}

function setCourtEmojiVisual(inputId, tileId, emojiVal) {
    const input = document.getElementById(inputId);
    const tile = document.getElementById(tileId);
    if (input) input.value = emojiVal;
    if (tile) {
        tile.innerHTML = renderEmojiHtmlOrChar(emojiVal, 24);
    }
}

function renderCourtCasesTable(cases) {
    const tbody = document.getElementById('courtCasesTableBody');
    if (!tbody) return;

    if (!cases || cases.length === 0) {
        tbody.innerHTML = `
            <tr>
                <td colspan="8" style="text-align: center; padding: 24px; color: var(--text-muted);">
                    <em>No court cases recorded in this server yet. Run <code>/court sue @member [charges]</code> in Discord!</em>
                </td>
            </tr>
        `;
        return;
    }

    tbody.innerHTML = cases.map(c => {
        const dt = c.created_at ? new Date(c.created_at * 1000).toLocaleString() : 'Recent';
        let badgeColor = '#6b7280';
        let badgeBg = 'rgba(107, 114, 128, 0.15)';
        const verd = (c.verdict || 'PENDING').toUpperCase();

        if (verd.includes('GUILTY') && !verd.includes('NOT')) {
            badgeColor = '#ef4444';
            badgeBg = 'rgba(239, 68, 68, 0.15)';
        } else if (verd.includes('NOT GUILTY')) {
            badgeColor = '#10b981';
            badgeBg = 'rgba(16, 185, 129, 0.15)';
        } else if (verd.includes('BOTH') || verd.includes('CLOWN')) {
            badgeColor = '#a855f7';
            badgeBg = 'rgba(168, 85, 247, 0.15)';
        }

        const jury = c.jury_votes || {};
        const gVotes = jury.guilty || 0;
        const iVotes = jury.innocent || 0;
        const juryStr = (gVotes + iVotes > 0) ? `🔴 ${gVotes} vs 🟢 ${iVotes}` : '<em>No votes</em>';

        const isPardoned = c.status === 'pardoned' || c.role_expired;
        const pardonBtn = (verd.includes('GUILTY') && !isPardoned) ? `
            <button class="btn-action-secondary" onclick="pardonCourtCase('${c.id}', '${c.defendant_id}')" style="padding: 4px 10px; font-size: 11px;">
                🕊️ Pardon
            </button>
        ` : `<span style="font-size: 11px; color: var(--text-muted);">${c.status === 'pardoned' ? '🕊️ Pardoned' : 'Resolved'}</span>`;

        return `
            <tr style="border-bottom: 1px solid rgba(255,255,255,0.05); font-size: 13px;">
                <td style="padding: 10px; font-weight: 700; color: #fbbf24;"><code>${c.id}</code></td>
                <td style="padding: 10px; color: var(--text-muted); font-size: 11px;">${dt}</td>
                <td style="padding: 10px; font-weight: 600; color: #fff;">@${c.plaintiff_name || 'Plaintiff'}</td>
                <td style="padding: 10px; font-weight: 600; color: #fff;">@${c.defendant_name || 'Defendant'}</td>
                <td style="padding: 10px; max-width: 220px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; color: var(--text-secondary);" title="${(c.charges || '').replace(/"/g, '&quot;')}">
                    ${c.charges || 'None'}
                </td>
                <td style="padding: 10px;">
                    <span style="display: inline-block; padding: 2px 8px; border-radius: 4px; font-size: 11px; font-weight: 700; color: ${badgeColor}; background: ${badgeBg};">
                        ${verd}
                    </span>
                </td>
                <td style="padding: 10px; font-size: 11px;">${juryStr}</td>
                <td style="padding: 10px; text-align: right;">${pardonBtn}</td>
            </tr>
        `;
    }).join('');
}

function renderCourtStandings(records) {
    const cappersEl = document.getElementById('courtTopCappersList');
    const litigatorsEl = document.getElementById('courtTopLitigatorsList');

    if (cappersEl) {
        const topCappers = (records || []).filter(r => (r.convictions || 0) > 0).sort((a,b) => (b.convictions || 0) - (a.convictions || 0)).slice(0, 5);
        if (topCappers.length === 0) {
            cappersEl.innerHTML = '<p style="font-size: 12px; color: var(--text-muted); margin: 0;"><em>No convictions recorded yet.</em></p>';
        } else {
            cappersEl.innerHTML = topCappers.map((c, i) => `
                <div style="display: flex; justify-content: space-between; align-items: center; padding: 6px 10px; background: rgba(239, 68, 68, 0.08); border-radius: 6px; font-size: 12px;">
                    <span style="font-weight: 600; color: #fff;">#${i+1} @${c.name || 'Member'}</span>
                    <span style="font-weight: 700; color: #f87171;">🔴 ${c.convictions} Convictions</span>
                </div>
            `).join('');
        }
    }

    if (litigatorsEl) {
        const topLitigators = (records || []).filter(r => (r.won_as_plaintiff || 0) > 0).sort((a,b) => (b.won_as_plaintiff || 0) - (a.won_as_plaintiff || 0)).slice(0, 5);
        if (topLitigators.length === 0) {
            litigatorsEl.innerHTML = '<p style="font-size: 12px; color: var(--text-muted); margin: 0;"><em>No victorious plaintiffs recorded yet.</em></p>';
        } else {
            litigatorsEl.innerHTML = topLitigators.map((l, i) => `
                <div style="display: flex; justify-content: space-between; align-items: center; padding: 6px 10px; background: rgba(16, 185, 129, 0.08); border-radius: 6px; font-size: 12px;">
                    <span style="font-weight: 600; color: #fff;">#${i+1} @${l.name || 'Member'}</span>
                    <span style="font-weight: 700; color: #34d399;">⚖️ ${l.won_as_plaintiff} Wins</span>
                </div>
            `).join('');
        }
    }
}

async function pardonCourtCase(caseId, userId) {
    const gid = currentGuildId;
    if (!gid) return;
    if (!confirm(`Are you sure you want to issue an executive pardon for Case ${caseId}?`)) return;

    try {
        const res = await fetch(`/api/guild/${gid}/court/pardon`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ case_id: caseId, user_id: userId })
        });
        const data = await res.json();
        if (data.success) {
            if (typeof showToast === 'function') showToast("Executive pardon granted! 🕊️", "success");
            loadCourtSettings();
        } else {
            if (typeof showToast === 'function') showToast(data.error || "Failed to grant pardon.", "error");
        }
    } catch (e) {
        console.error("Pardon error:", e);
    }
}

function initCourtEventListeners() {
    if (courtInitialized) return;
    courtInitialized = true;

    // Emoji Pickers for Court Emojis
    const emojiConfigs = [
        { pickerId: 'courtGavelPickerBtn', tileId: 'courtGavelTile', inputId: 'courtGavelInput' },
        { pickerId: 'courtGuiltyPickerBtn', tileId: 'courtGuiltyTile', inputId: 'courtGuiltyInput' },
        { pickerId: 'courtInnocentPickerBtn', tileId: 'courtInnocentTile', inputId: 'courtInnocentInput' },
        { pickerId: 'courtDocketPickerBtn', tileId: 'courtDocketTile', inputId: 'courtDocketInput' }
    ];

    emojiConfigs.forEach(cfg => {
        const btn = document.getElementById(cfg.pickerId);
        const tile = document.getElementById(cfg.tileId);
        const trigger = btn || tile;
        if (trigger && !trigger.dataset.bound) {
            trigger.dataset.bound = "true";
            trigger.addEventListener('click', (e) => {
                e.preventDefault();
                e.stopPropagation();
                if (typeof openEmojiPicker === 'function') {
                    openEmojiPicker(trigger, (chosenEmoji) => {
                        setCourtEmojiVisual(cfg.inputId, cfg.tileId, chosenEmoji);
                    });
                }
            });
        }
    });

    // Save Tribunal Config Button
    const saveBtn = document.getElementById('saveCourtConfigBtn');
    if (saveBtn && !saveBtn.dataset.bound) {
        saveBtn.dataset.bound = "true";
        saveBtn.addEventListener('click', async (e) => {
            e.preventDefault();
            const gid = currentGuildId;
            if (!gid) return;

            const payload = {
                enabled: document.getElementById('courtEnabledToggle')?.checked !== false,
                court_channel: document.getElementById('courtChannelSelect')?.value || null,
                jury_voting: document.getElementById('courtJuryVotingToggle')?.checked !== false,
                jury_duration: parseInt(document.getElementById('courtJuryDurationInput')?.value) || 45,
                summons_timeout: parseInt(document.getElementById('courtSummonsTimeoutInput')?.value) || 90,
                evidence_limit: parseInt(document.getElementById('courtEvidenceLimitInput')?.value) || 15,
                guilty_role: document.getElementById('courtGuiltyRoleSelect')?.value || null,
                innocent_role: document.getElementById('courtInnocentRoleSelect')?.value || null,
                role_duration: parseInt(document.getElementById('courtRoleDurationInput')?.value) || 60,
                emojis: {
                    gavel: document.getElementById('courtGavelInput')?.value || '⚖️',
                    guilty: document.getElementById('courtGuiltyInput')?.value || '🔴',
                    innocent: document.getElementById('courtInnocentInput')?.value || '🟢',
                    docket: document.getElementById('courtDocketInput')?.value || '📜'
                }
            };

            try {
                const res = await fetch(`/api/guild/${gid}/court/config`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(payload)
                });
                const data = await res.json();
                if (data.success) {
                    if (typeof showToast === 'function') showToast("Court of Friday settings saved successfully! ⚖️", "success");
                    loadCourtSettings();
                } else {
                    if (typeof showToast === 'function') showToast(data.error || "Failed to save court settings.", "error");
                }
            } catch (err) {
                console.error("Save court config error:", err);
                if (typeof showToast === 'function') showToast("Network error while saving court settings.", "error");
            }
        });
    }

    // Refresh Cases Button
    const refreshBtn = document.getElementById('refreshCourtCasesBtn');
    if (refreshBtn && !refreshBtn.dataset.bound) {
        refreshBtn.dataset.bound = "true";
        refreshBtn.addEventListener('click', (e) => {
            e.preventDefault();
            loadCourtSettings();
            if (typeof showToast === 'function') showToast("Case dockets refreshed! 🔄", "info");
        });
    }
}


// ───────────────────── ECONOMY & MARKETPLACE MODULE ─────────────────────

let currentEconomyConfig = {};
let currentShopItems = {};

async function loadEconomySettings() {
    const gid = currentGuildId;
    if (!gid) return;

    try {
        // Load Channels dropdown
        await populateEconomyChannels(gid);

        // Fetch Economy Config
        const res = await fetch(`/api/guild/${gid}/economy/config`);
        const data = await res.json();
        
        if (data.success) {
            const cfg = data.config || {};
            currentEconomyConfig = cfg;
            
            // Emergency Pause Status
            const isPaused = cfg.paused === true;
            updateEconomyPauseUI(isPaused);

            // Core Identity
            const enInput = document.getElementById('eco_enabled');
            if (enInput) enInput.checked = cfg.enabled !== false;
            
            const nameInput = document.getElementById('eco_currency_name');
            if (nameInput) nameInput.value = cfg.currency_name || 'Coins';
            
            const emojiInput = document.getElementById('eco_currency_emoji');
            if (emojiInput) emojiInput.value = cfg.currency_emoji || '🪙';
            
            const emojiVisual = document.getElementById('ecoCurrencyEmojiVisual');
            if (emojiVisual) {
                emojiVisual.innerHTML = (typeof renderEmojiHtmlOrChar === 'function') 
                    ? renderEmojiHtmlOrChar(cfg.currency_emoji || '🪙', 24) 
                    : (cfg.currency_emoji || '🪙');
            }
            
            const dropCh = document.getElementById('eco_drop_channel');
            if (dropCh && data.drop_channel_id) dropCh.value = data.drop_channel_id;

            // Channels Whitelist Multi-select
            const allowedSelect = document.getElementById('eco_channels_select');
            if (allowedSelect && Array.isArray(data.allowed_channels)) {
                Array.from(allowedSelect.options).forEach(opt => {
                    opt.selected = data.allowed_channels.includes(opt.value);
                });
            }

            // Coinflip Channels Multi-select
            const coinflipSelect = document.getElementById('eco_coinflip_channels_select');
            if (coinflipSelect && Array.isArray(data.coinflip_channels)) {
                Array.from(coinflipSelect.options).forEach(opt => {
                    opt.selected = data.coinflip_channels.includes(opt.value);
                });
            }

            // Coinflip Win Chance & Multiplier
            setVal('eco_coinflip_win_chance', Math.round((cfg.coinflip_win_chance ?? 0.48) * 100));
            setVal('eco_coinflip_win_multiplier', cfg.coinflip_win_multiplier ?? 1.95);

            const tCat = document.getElementById('eco_ticket_category_id');
            if (tCat && cfg.delivery_ticket_category_id) tCat.value = cfg.delivery_ticket_category_id;
            const tLog = document.getElementById('eco_ticket_log_channel_id');
            if (tLog && cfg.delivery_ticket_log_channel_id) tLog.value = cfg.delivery_ticket_log_channel_id;

            // Faucets & Rewards
            setVal('eco_starter_bank', cfg.starter_bank ?? 100);
            setVal('eco_bank_max_initial', cfg.bank_max_initial ?? 2500);
            setVal('eco_bank_upgrade_cost', cfg.bank_upgrade_cost ?? 1500);
            setVal('eco_bank_upgrade_increase', cfg.bank_upgrade_increase ?? 2500);
            
            setVal('eco_passive_earn_chance', (cfg.passive_earn_chance !== undefined ? Math.round(cfg.passive_earn_chance * 100) : 40));
            setVal('eco_passive_min', cfg.passive_min ?? 5);
            setVal('eco_passive_max', cfg.passive_max ?? 15);
            
            setVal('eco_coin_drop_chance', (cfg.coin_drop_chance !== undefined ? cfg.coin_drop_chance * 100 : 1));
            setVal('eco_coin_drop_amount', cfg.coin_drop_amount ?? 250);
            
            setVal('eco_vc_reward', cfg.vc_reward_per_5min ?? 20);
            setVal('eco_vc_min_members', cfg.vc_min_members ?? 2);
            
            setVal('eco_daily_base', cfg.daily_base ?? 250);
            setVal('eco_daily_streak_bonus', cfg.daily_streak_bonus ?? 50);
            setVal('eco_daily_max_streak', cfg.daily_streak_max_days ?? 7);
            
            setVal('eco_work_cooldown', cfg.work_cooldown_minutes ?? 60);
            setVal('eco_work_min', cfg.work_min ?? 80);
            setVal('eco_work_max', cfg.work_max ?? 200);
            
            setVal('eco_crime_cooldown', cfg.crime_cooldown_minutes ?? 30);
            setVal('eco_crime_success_pct', cfg.crime_success_pct ?? 55);
            setVal('eco_crime_earn_min', cfg.crime_earn_min ?? 300);
            setVal('eco_crime_earn_max', cfg.crime_earn_max ?? 600);
            setVal('eco_crime_fail_fine', cfg.crime_fail_fine ?? 200);
            setVal('eco_invite_reward_coins', cfg.invite_reward_coins ?? 100);
            setVal('eco_level_up_reward_coins', cfg.level_up_reward_coins ?? 100);

            // Robbery & Sinks
            setVal('eco_rob_cooldown', cfg.rob_cooldown_hours ?? 2);
            setVal('eco_rob_min_robber', cfg.rob_min_robber_wallet ?? 500);
            setVal('eco_rob_min_victim', cfg.rob_min_victim_wallet ?? 500);
            setVal('eco_rob_success_chance', (cfg.rob_success_chance !== undefined ? Math.round(cfg.rob_success_chance * 100) : 40));
            setVal('eco_rob_steal_min', cfg.rob_steal_min_pct ?? 0.15);
            setVal('eco_rob_steal_max', cfg.rob_steal_max_pct ?? 0.35);
            setVal('eco_rob_fail_fine_pct', cfg.rob_fail_fine_pct ?? 0.20);
            setVal('eco_padlock_fine', cfg.padlock_fine ?? 250);
            setVal('eco_landmine_mult', cfg.landmine_fine_multiplier ?? 2);
            setVal('eco_pay_tax_pct', (cfg.pay_tax_pct !== undefined ? Math.round(cfg.pay_tax_pct * 100) : 8));

            // Mini-Games & PvP Betting
            setVal('eco_tictactoe_hard_reward', cfg.tictactoe_hard_reward ?? 500);
            setVal('eco_ludo_friday_reward', cfg.ludo_friday_reward ?? 500);
            setVal('eco_minigame_max_bet', cfg.minigame_max_bet ?? 50000);

            // Shop items
            const defaultShop = {
                padlock: { name: "Padlock", emoji: "🔒", price: 750, enabled: true, desc: "Blocks next /rob attempt, then shatters." },
                landmine: { name: "Landmine", emoji: "💣", price: 1200, enabled: true, desc: "50% chance to detonate, doubling robber fine." },
                xp_booster: { name: "2x XP Booster", emoji: "⚡", price: 3000, duration_hours: 2, enabled: true, desc: "Grants 2x leveling XP for 2 hours." },
                coin_booster: { name: "2x Coin Booster", emoji: "🪙", price: 5000, duration_hours: 2, enabled: true, desc: "Grants 2x coin earnings in chat and active voice channels for 2 hours." },
                bank_expansion: { name: "Bank Expansion", emoji: "🏦", price: 2500, enabled: true, desc: "Permanently adds +5,000 vault capacity." },
                custom_role_color: { name: "Custom Role Color", emoji: "🎨", price: 15000, enabled: true, requires_ticket: true, desc: "Opens staff delivery ticket to grant cosmetic color role." },
                vip_badge: { name: "VIP Badge", emoji: "👑", price: 50000, enabled: true, desc: "Displays VIP crown on balance." }
            };
            currentShopItems = Object.assign({}, defaultShop, cfg.shop_items || {});
            if (currentShopItems.custom_role_color && currentShopItems.custom_role_color.requires_ticket === undefined) {
                currentShopItems.custom_role_color.requires_ticket = true;
            }
            if (!currentShopItems.coin_booster) {
                currentShopItems.coin_booster = defaultShop.coin_booster;
            }
            if (currentShopItems.xp_booster && !currentShopItems.xp_booster.duration_hours) {
                currentShopItems.xp_booster.duration_hours = 2;
            }
            renderShopItemsTable(currentShopItems);
        }

        // Parallel stats, leaderboard, and audit log loading
        loadEconomyStats();
        loadEconomyLeaderboard();
        loadEconomyTransactions();
        initEconomyModule();

    } catch (e) {
        console.error("loadEconomySettings error:", e);
    }
}

function setVal(id, val) {
    const el = document.getElementById(id);
    if (el) el.value = val;
}

function getNum(id, fallback = 0) {
    const el = document.getElementById(id);
    return el && el.value !== '' ? parseFloat(el.value) : fallback;
}

async function populateEconomyChannels(gid) {
    try {
        const res = await fetch(`/api/guild/${gid}/channels`);
        const channels = await res.json();
        
        const dropSelect = document.getElementById('eco_drop_channel');
        const multiSelect = document.getElementById('eco_channels_select');
        const coinflipSelect = document.getElementById('eco_coinflip_channels_select');
        const ticketLogSelect = document.getElementById('eco_ticket_log_channel_id');
        
        if (dropSelect) {
            const curVal = dropSelect.value;
            dropSelect.innerHTML = '<option value="">Current Message Channel (Default)</option>';
            channels.forEach(ch => {
                dropSelect.innerHTML += `<option value="${ch.id}"># ${escapeHtml(ch.name)}</option>`;
            });
            if (curVal) dropSelect.value = curVal;
        }

        if (multiSelect) {
            multiSelect.innerHTML = '';
            channels.forEach(ch => {
                multiSelect.innerHTML += `<option value="${ch.id}"># ${escapeHtml(ch.name)}</option>`;
            });
        }

        if (coinflipSelect) {
            coinflipSelect.innerHTML = '';
            channels.forEach(ch => {
                coinflipSelect.innerHTML += `<option value="${ch.id}"># ${escapeHtml(ch.name)}</option>`;
            });
        }

        if (ticketLogSelect) {
            const curLog = ticketLogSelect.value;
            ticketLogSelect.innerHTML = '<option value="">No Receipt Logging (Channel Deletes Only)</option>';
            channels.forEach(ch => {
                ticketLogSelect.innerHTML += `<option value="${ch.id}"># ${escapeHtml(ch.name)}</option>`;
            });
            if (curLog) ticketLogSelect.value = curLog;
        }

        try {
            const catRes = await fetch(`/api/guild/${gid}/categories`);
            const cats = await catRes.json();
            const ticketCatSelect = document.getElementById('eco_ticket_category_id');
            if (ticketCatSelect) {
                const curCat = ticketCatSelect.value;
                ticketCatSelect.innerHTML = '<option value="">Default Server Category</option>';
                if (Array.isArray(cats)) {
                    cats.forEach(c => {
                        ticketCatSelect.innerHTML += `<option value="${c.id}">📁 ${escapeHtml(c.name)}</option>`;
                    });
                }
                if (curCat) ticketCatSelect.value = curCat;
            }
        } catch (ce) {}
    } catch (e) {
        console.error("populateEconomyChannels error:", e);
    }
}

function updateEconomyPauseUI(isPaused) {
    const banner = document.getElementById('ecoEmergencyBanner');
    const btn = document.getElementById('toggleEconomyPauseBtn');
    const txt = document.getElementById('ecoPauseBtnText');
    if (banner) banner.style.display = isPaused ? 'flex' : 'none';
    if (btn) {
        if (isPaused) {
            btn.style.background = '#10b981';
            btn.style.borderColor = '#10b981';
            btn.style.color = '#ffffff';
            if (txt) txt.textContent = 'Resume Economy';
        } else {
            btn.style.background = 'rgba(239, 68, 68, 0.15)';
            btn.style.borderColor = '#ef4444';
            btn.style.color = '#ef4444';
            if (txt) txt.textContent = 'Pause Economy';
        }
    }
}

async function toggleEconomyPause() {
    const gid = currentGuildId;
    if (!gid) return;
    try {
        const res = await fetch(`/api/guild/${gid}/economy/toggle-pause`, { method: 'POST' });
        const data = await res.json();
        if (data.success) {
            currentEconomyConfig.paused = data.paused;
            updateEconomyPauseUI(data.paused);
            if (typeof showToast === 'function') {
                if (data.paused) {
                    showToast("⏸️ Economy paused! All commands and faucets are now on hold.", "warning");
                } else {
                    showToast("▶️ Economy resumed! Member commands and faucets are active.", "success");
                }
            }
        } else {
            if (typeof showToast === 'function') showToast(data.error || "Failed to toggle economy pause state.", "error");
        }
    } catch (e) {
        console.error("toggleEconomyPause error:", e);
        if (typeof showToast === 'function') showToast("Network error while toggling economy pause.", "error");
    }
}

async function populateStoreRoles(gid) {
    const roleSelect = document.getElementById('new_item_role_id');
    const ticketRoleSelect = document.getElementById('new_item_ticket_role_id');
    const ticketCatSelect = document.getElementById('new_item_ticket_category_id');
    if (!gid) return;
    try {
        const res = await fetch(`/api/guild/${gid}/roles`);
        const roles = await res.json();
        const roleOpts = ['<option value="">Select a Discord role...</option>'];
        const ticketRoleOpts = ['<option value="">Select Staff Role (Ping & Access)...</option>'];
        if (Array.isArray(roles)) {
            roles.forEach(r => {
                const assignNote = r.assignable ? '' : ' ⚠️ (Bot hierarchy lower)';
                roleOpts.push(`<option value="${r.id}" style="color: ${r.color || '#fff'}">@${escapeHtml(r.name)}${assignNote}</option>`);
                ticketRoleOpts.push(`<option value="${r.id}" style="color: ${r.color || '#fff'}">@${escapeHtml(r.name)}</option>`);
            });
        }
        if (roleSelect) roleSelect.innerHTML = roleOpts.join('');
        if (ticketRoleSelect) ticketRoleSelect.innerHTML = ticketRoleOpts.join('');

        // Populate Categories for Delivery Tickets
        if (ticketCatSelect) {
            try {
                const catRes = await fetch(`/api/guild/${gid}/categories`);
                const cats = await catRes.json();
                const catOpts = ['<option value="">Default Server Ticket Category</option>'];
                if (Array.isArray(cats)) {
                    cats.forEach(c => {
                        catOpts.push(`<option value="${c.id}">📁 ${escapeHtml(c.name)}</option>`);
                    });
                }
                ticketCatSelect.innerHTML = catOpts.join('');
            } catch (ce) {}
        }
    } catch (e) {
        console.error("populateStoreRoles error:", e);
    }
}

function deleteShopItem(itemId) {
    if (!confirm(`Are you sure you want to remove item "${itemId}" from the shop?`)) return;
    delete currentShopItems[itemId];
    renderShopItemsTable(currentShopItems);
    if (typeof showToast === 'function') showToast(`Removed "${itemId}". Click "Save Economy Settings" to save changes!`, "info");
}

function renderShopItemsTable(items) {
    const tbody = document.getElementById('ecoShopItemsTableBody');
    if (!tbody) return;
    
    tbody.innerHTML = '';
    const itemEntries = Object.entries(items);
    
    if (itemEntries.length === 0) {
        tbody.innerHTML = '<tr><td colspan="7" style="padding: 16px; text-align: center; color: var(--text-muted);">No store items registered. Click "Add Store Item / Role" above!</td></tr>';
        return;
    }

    const builtInKeys = ['padlock', 'landmine', 'xp_booster', 'coin_booster', 'bank_expansion', 'custom_role_color', 'vip_badge'];

    itemEntries.forEach(([itemId, it]) => {
        const tr = document.createElement('tr');
        tr.style.borderBottom = '1px solid rgba(255, 255, 255, 0.05)';
        
        const emojiVal = it.emoji || '📦';
        const renderedEmoji = (typeof renderEmojiHtmlOrChar === 'function') 
            ? renderEmojiHtmlOrChar(emojiVal, 22) 
            : emojiVal;
            
        const isBuiltIn = builtInKeys.includes(itemId);
        const isRole = it.type === 'role' || !!it.role_id;
        const roleBadge = isRole 
            ? `<span style="background: rgba(168, 85, 247, 0.15); color: #c084fc; padding: 2px 6px; border-radius: 4px; font-size: 10px; font-weight: 700; margin-left: 6px;">ROLE</span>`
            : '';
        const isTicket = (it.requires_ticket === true || itemId === 'custom_role_color');
        const ticketBadge = isTicket 
            ? `<span style="background: rgba(234, 179, 8, 0.15); color: #facc15; padding: 2px 6px; border-radius: 4px; font-size: 10px; font-weight: 700; margin-left: 6px;" title="Generates Private Delivery Ticket">🎫 TICKET</span>`
            : '';

        const actionCell = isBuiltIn
            ? `<span style="color: var(--text-muted); font-size: 11px;">Default</span>`
            : `<button type="button" class="btn btn-secondary" onclick="deleteShopItem('${escapeHtml(itemId)}')" style="padding: 3px 8px; font-size: 11px; color: #f87171; border-color: rgba(239, 68, 68, 0.3); border-radius: 4px;" title="Delete this custom item">🗑️ Delete</button>`;

        const hasDuration = (itemId === 'xp_booster' || itemId === 'coin_booster' || it.duration_hours !== undefined);
        const durHours = (it.duration_hours !== undefined && it.duration_hours !== null) ? it.duration_hours : 2;
        const durationCell = hasDuration 
            ? `<div style="display: flex; align-items: center; gap: 4px;">
                <input class="text-input" id="ecoItemDuration_${itemId}" type="number" min="0.5" step="0.5" value="${durHours}" style="width: 65px; padding: 6px 8px; font-size: 12px;"/>
                <span style="font-size: 11px; color: var(--text-muted);">hrs</span>
               </div>`
            : `<span style="color: var(--text-muted); font-size: 11px;">Permanent</span>`;

        let defaultDesc = it.desc;
        if (!defaultDesc) {
            if (itemId === 'xp_booster') defaultDesc = `Grants 2x leveling XP for ${durHours} hours.`;
            else if (itemId === 'coin_booster') defaultDesc = `Grants 2x coin earnings in chat and active voice channels for ${durHours} hours.`;
            else if (itemId === 'custom_role_color') defaultDesc = `Opens staff delivery ticket to grant cosmetic color role.`;
            else if (isRole) defaultDesc = 'Grants Discord role upon purchase.';
            else defaultDesc = 'Store item.';
        }

        let effectContent = `
            <div id="ecoItemDesc_${itemId}" style="font-size: 12px; color: var(--text-muted); margin-bottom: 4px;">
                ${escapeHtml(defaultDesc)}
            </div>
        `;
        if (itemId === 'custom_role_color' || !isBuiltIn || it.requires_ticket !== undefined) {
            effectContent += `
                <label style="display: inline-flex; align-items: center; gap: 6px; cursor: pointer; font-size: 11px; color: #facc15;">
                    <input type="checkbox" id="ecoItemTicket_${itemId}" ${(it.requires_ticket !== false || itemId === 'custom_role_color') ? 'checked' : ''}/>
                    <span>🎫 Requires Delivery Ticket</span>
                </label>
            `;
        }

        tr.innerHTML = `
            <td style="padding: 12px 10px;">
                <code style="background: rgba(255, 255, 255, 0.06); padding: 3px 6px; border-radius: 4px; font-size: 11.5px; color: #60a5fa;">${escapeHtml(itemId)}</code>
                ${roleBadge}
                ${ticketBadge}
            </td>
            <td style="padding: 12px 10px;">
                <div style="display: flex; align-items: center; gap: 8px;">
                    <div id="ecoItemVisual_${itemId}" style="width: 32px; height: 32px; border-radius: 6px; background: rgba(255,255,255,0.06); border: 1px solid var(--border-color); display: flex; align-items: center; justify-content: center;">
                        ${renderedEmoji}
                    </div>
                    <button type="button" class="btn btn-secondary emoji-picker-btn" id="ecoItemEmojiBtn_${itemId}" style="padding: 3px 8px; font-size: 11px;">
                        Emoji
                    </button>
                    <input type="hidden" id="ecoItemEmojiInput_${itemId}" value="${escapeHtml(emojiVal)}"/>
                </div>
            </td>
            <td style="padding: 12px 10px;">
                <input class="text-input" id="ecoItemName_${itemId}" type="text" value="${escapeHtml(it.name || itemId)}" style="width: 160px; padding: 6px 10px; font-size: 12.5px;"/>
            </td>
            <td style="padding: 12px 10px;">
                <input class="text-input" id="ecoItemPrice_${itemId}" type="number" value="${it.price ?? 0}" style="width: 120px; padding: 6px 10px; font-size: 12.5px;"/>
            </td>
            <td style="padding: 12px 10px;">
                ${durationCell}
            </td>
            <td style="padding: 12px 10px;">
                <label class="switch">
                    <input id="ecoItemEnabled_${itemId}" type="checkbox" ${it.enabled !== false ? 'checked' : ''}/>
                    <span class="slider"></span>
                </label>
            </td>
            <td style="padding: 12px 10px; max-width: 280px;">
                ${effectContent}
            </td>
            <td style="padding: 12px 10px; text-align: center;">
                ${actionCell}
            </td>
        `;
        tbody.appendChild(tr);

        // Bind duration input live description sync
        const durInput = tr.querySelector(`#ecoItemDuration_${itemId}`);
        const descDiv = tr.querySelector(`#ecoItemDesc_${itemId}`);
        if (durInput && descDiv) {
            durInput.addEventListener('input', () => {
                const h = durInput.value || '2';
                if (itemId === 'xp_booster') {
                    descDiv.textContent = `Grants 2x leveling XP for ${h} hours.`;
                } else if (itemId === 'coin_booster') {
                    descDiv.textContent = `Grants 2x coin earnings in chat and active voice channels for ${h} hours.`;
                }
            });
        }

        // Bind emoji picker button for this shop item
        const itemBtn = tr.querySelector(`#ecoItemEmojiBtn_${itemId}`);
        const itemVisual = tr.querySelector(`#ecoItemVisual_${itemId}`);
        const itemInput = tr.querySelector(`#ecoItemEmojiInput_${itemId}`);
        
        if (itemBtn) {
            itemBtn.addEventListener('click', (e) => {
                e.preventDefault();
                if (typeof openEmojiPicker === 'function') {
                    openEmojiPicker(itemBtn, (chosenEmoji) => {
                        itemInput.value = chosenEmoji;
                        itemVisual.innerHTML = (typeof renderEmojiHtmlOrChar === 'function') 
                            ? renderEmojiHtmlOrChar(chosenEmoji, 22) 
                            : chosenEmoji;
                    });
                }
            });
        }
    });
}

async function loadEconomyStats() {
    const gid = currentGuildId;
    if (!gid) return;
    try {
        const res = await fetch(`/api/guild/${gid}/economy/stats`);
        const data = await res.json();
        if (data.success && data.stats) {
            const s = data.stats;
            
            const elCirc = document.getElementById('eco_stat_circulation');
            if (elCirc) elCirc.textContent = `${Number(s.total_circulation).toLocaleString()}`;
            
            const elUsers = document.getElementById('eco_stat_users');
            if (elUsers) elUsers.textContent = `${Number(s.total_users).toLocaleString()}`;
            
            const elBank = document.getElementById('eco_stat_bank');
            if (elBank) elBank.textContent = `${Number(s.total_bank).toLocaleString()}`;
            
            const elTop = document.getElementById('eco_stat_top');
            if (elTop) elTop.textContent = `${Number(s.highest_net_worth).toLocaleString()}`;
        }
    } catch (e) {
        console.error("loadEconomyStats error:", e);
    }
}

async function loadEconomyLeaderboard() {
    const gid = currentGuildId;
    const tbody = document.getElementById('ecoLeaderboardTableBody');
    if (!gid || !tbody) return;

    try {
        const res = await fetch(`/api/guild/${gid}/economy/leaderboard`);
        const data = await res.json();
        
        if (!data.success || !Array.isArray(data.leaderboard) || data.leaderboard.length === 0) {
            tbody.innerHTML = '<tr><td colspan="5" style="text-align: center; padding: 20px; color: var(--text-muted);">No recorded leaderboard entries yet.</td></tr>';
            return;
        }

        const medals = ['🥇', '🥈', '🥉'];
        tbody.innerHTML = data.leaderboard.map(item => {
            const icon = medals[item.rank - 1] || `<span style="font-weight: 700; color: var(--text-muted);">#${item.rank}</span>`;
            const avImg = item.avatar ? `<img src="${item.avatar}" style="width: 24px; height: 24px; border-radius: 50%; vertical-align: middle; margin-right: 8px;">` : '';
            return `
                <tr style="border-bottom: 1px solid rgba(255, 255, 255, 0.04); font-size: 12.5px;">
                    <td style="padding: 10px 8px; text-align: center;">${icon}</td>
                    <td style="padding: 10px 8px; font-weight: 600; color: #ffffff;">${avImg}${escapeHtml(item.username)}</td>
                    <td style="padding: 10px 8px; color: #34d399;">${Number(item.wallet).toLocaleString()}</td>
                    <td style="padding: 10px 8px; color: #60a5fa;">${Number(item.bank).toLocaleString()}</td>
                    <td style="padding: 10px 8px; font-weight: 700; color: #f59e0b;">${Number(item.net_worth).toLocaleString()}</td>
                </tr>
            `;
        }).join('');
    } catch (e) {
        console.error("loadEconomyLeaderboard error:", e);
        if (tbody) tbody.innerHTML = '<tr><td colspan="5" style="text-align: center; padding: 20px; color: var(--text-muted);">Failed to load leaderboard.</td></tr>';
    }
}

async function loadEconomyTransactions() {
    const gid = currentGuildId;
    const tbody = document.getElementById('ecoTransactionsTableBody');
    if (!gid || !tbody) return;

    try {
        const res = await fetch(`/api/guild/${gid}/economy/transactions`);
        const data = await res.json();
        
        if (!data.success || !Array.isArray(data.transactions) || data.transactions.length === 0) {
            tbody.innerHTML = '<tr><td colspan="5" style="text-align: center; padding: 20px; color: var(--text-muted);">No recent transactions recorded.</td></tr>';
            return;
        }

        tbody.innerHTML = data.transactions.map(tx => {
            const isPos = tx.amount >= 0;
            const amtStr = isPos ? `+${Number(tx.amount).toLocaleString()}` : `${Number(tx.amount).toLocaleString()}`;
            const amtColor = isPos ? '#34d399' : '#f87171';
            return `
                <tr style="border-bottom: 1px solid rgba(255, 255, 255, 0.04); font-size: 11.5px;">
                    <td style="padding: 8px; color: var(--text-muted);">${tx.formatted_time || ''}</td>
                    <td style="padding: 8px; font-weight: 600; color: #ffffff;">${escapeHtml(tx.username)}</td>
                    <td style="padding: 8px;"><code style="background: rgba(255,255,255,0.06); padding: 2px 5px; border-radius: 4px; font-size: 10.5px;">${escapeHtml(tx.type)}</code></td>
                    <td style="padding: 8px; font-weight: 700; color: ${amtColor};">${amtStr}</td>
                    <td style="padding: 8px; color: var(--text-secondary);">${Number(tx.balance_after).toLocaleString()}</td>
                </tr>
            `;
        }).join('');
    } catch (e) {
        console.error("loadEconomyTransactions error:", e);
        if (tbody) tbody.innerHTML = '<tr><td colspan="5" style="text-align: center; padding: 20px; color: var(--text-muted);">Failed to load transactions.</td></tr>';
    }
}

function initEconomyModule() {
    // Currency Emoji Picker
    const curEmojiBtn = document.getElementById('ecoCurrencyEmojiBtn');
    const curEmojiVisual = document.getElementById('ecoCurrencyEmojiVisual');
    const curEmojiInput = document.getElementById('eco_currency_emoji');
    const quickSaveCurrencyBtn = document.getElementById('saveEcoCurrencyQuickBtn');
    
    if (curEmojiBtn && !curEmojiBtn.dataset.bound) {
        curEmojiBtn.dataset.bound = "true";
        curEmojiBtn.addEventListener('click', (e) => {
            e.preventDefault();
            if (typeof openEmojiPicker === 'function') {
                openEmojiPicker(curEmojiBtn, async (emojiVal) => {
                    if (curEmojiInput) curEmojiInput.value = emojiVal;
                    if (curEmojiVisual) {
                        curEmojiVisual.innerHTML = (typeof renderEmojiHtmlOrChar === 'function') 
                            ? renderEmojiHtmlOrChar(emojiVal, 24) 
                            : emojiVal;
                    }
                    // Auto-save currency change immediately
                    const gid = currentGuildId;
                    if (gid) {
                        const name = (document.getElementById('eco_currency_name') || {}).value || 'Coins';
                        try {
                            const res = await fetch(`/api/guild/${gid}/economy/currency`, {
                                method: 'POST',
                                headers: { 'Content-Type': 'application/json' },
                                body: JSON.stringify({ currency_name: name, currency_emoji: emojiVal })
                            });
                            const data = await res.json();
                            if (data.success && typeof showToast === 'function') {
                                showToast(`Currency symbol updated to ${emojiVal}! ✨`, "success");
                            }
                        } catch (err) {}
                    }
                });
            }
        });
    }

    if (quickSaveCurrencyBtn && !quickSaveCurrencyBtn.dataset.bound) {
        quickSaveCurrencyBtn.dataset.bound = "true";
        quickSaveCurrencyBtn.addEventListener('click', async (e) => {
            e.preventDefault();
            const gid = currentGuildId;
            if (!gid) {
                if (typeof showToast === 'function') showToast("Please select a server first!", "error");
                return;
            }
            const name = (document.getElementById('eco_currency_name') || {}).value || 'Coins';
            const emoji = (document.getElementById('eco_currency_emoji') || {}).value || '🪙';
            try {
                const res = await fetch(`/api/guild/${gid}/economy/currency`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ currency_name: name, currency_emoji: emoji })
                });
                const data = await res.json();
                if (data.success) {
                    if (typeof showToast === 'function') showToast(`Currency updated to ${emoji} ${name}! 🪙`, "success");
                } else {
                    if (typeof showToast === 'function') showToast(data.error || "Failed to update currency.", "error");
                }
            } catch (err) {
                console.error("Save currency error:", err);
                if (typeof showToast === 'function') showToast("Network error saving currency.", "error");
            }
        });
    }

    // Refresh Stats Button
    const refreshBtn = document.getElementById('refreshEconomyBtn');
    if (refreshBtn && !refreshBtn.dataset.bound) {
        refreshBtn.dataset.bound = "true";
        refreshBtn.addEventListener('click', (e) => {
            e.preventDefault();
            loadEconomySettings();
            if (typeof showToast === 'function') showToast("Economy metrics refreshed! 🔄", "info");
        });
    }

    // Force Sync Slash Commands Button
    const syncSlashBtn = document.getElementById('syncEconomySlashBtn');
    if (syncSlashBtn && !syncSlashBtn.dataset.bound) {
        syncSlashBtn.dataset.bound = "true";
        syncSlashBtn.addEventListener('click', async (e) => {
            e.preventDefault();
            const gid = currentGuildId;
            if (!gid) return;
            syncSlashBtn.disabled = true;
            syncSlashBtn.innerHTML = '⏳ Syncing...';
            try {
                const res = await fetch(`/api/guild/${gid}/economy/sync-commands`, { method: 'POST' });
                const data = await res.json();
                if (data.success) {
                    if (typeof showToast === 'function') {
                        showToast(`⚡ ${data.message} Press Ctrl+R in Discord!`, "success");
                    }
                } else {
                    if (typeof showToast === 'function') {
                        showToast(data.error || "Failed to sync commands.", "error");
                    }
                }
            } catch (err) {
                console.error("Sync error:", err);
                if (typeof showToast === 'function') showToast("Network error while syncing commands.", "error");
            } finally {
                syncSlashBtn.disabled = false;
                syncSlashBtn.innerHTML = `
                    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"></polygon></svg>
                    Sync Slash Commands
                `;
            }
        });
    }

    // Trigger Instant Coin Drop Button
    const triggerDropBtn = document.getElementById('triggerEconomyDropBtn');
    if (triggerDropBtn && !triggerDropBtn.dataset.bound) {
        triggerDropBtn.dataset.bound = "true";
        triggerDropBtn.addEventListener('click', async (e) => {
            e.preventDefault();
            const gid = currentGuildId;
            if (!gid) return;
            triggerDropBtn.disabled = true;
            try {
                const res = await fetch(`/api/guild/${gid}/economy/trigger-drop`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({})
                });
                const data = await res.json();
                if (data.success) {
                    if (typeof showToast === 'function') showToast(data.message || "Loot crate dropped! 💰", "success");
                } else {
                    if (typeof showToast === 'function') showToast(data.error || "Failed to drop crate.", "error");
                }
            } catch (err) {
                console.error("Trigger drop error:", err);
            } finally {
                triggerDropBtn.disabled = false;
            }
        });
    }

    // Emergency Pause / Resume Button
    const pauseBtn = document.getElementById('toggleEconomyPauseBtn');
    if (pauseBtn && !pauseBtn.dataset.bound) {
        pauseBtn.dataset.bound = "true";
        pauseBtn.addEventListener('click', (e) => {
            e.preventDefault();
            toggleEconomyPause();
        });
    }

    // Banner Resume Button
    const bannerResumeBtn = document.getElementById('bannerResumeEconomyBtn');
    if (bannerResumeBtn && !bannerResumeBtn.dataset.bound) {
        bannerResumeBtn.dataset.bound = "true";
        bannerResumeBtn.addEventListener('click', (e) => {
            e.preventDefault();
            toggleEconomyPause();
        });
    }

    // Add Store Item Drawer
    const openAddBtn = document.getElementById('openAddShopItemBtn');
    const addDrawer = document.getElementById('addShopItemDrawer');
    const cancelAddBtn = document.getElementById('cancelAddShopItemBtn');
    const confirmAddBtn = document.getElementById('confirmAddShopItemBtn');
    const itemTypeSelect = document.getElementById('new_item_type');
    const roleGroup = document.getElementById('newItemRoleGroup');
    const itemEmojiBtn = document.getElementById('newItemEmojiBtn');
    const itemEmojiInput = document.getElementById('new_item_emoji');
    const itemEmojiVisual = document.getElementById('new_item_emoji_visual');

    if (openAddBtn && !openAddBtn.dataset.bound) {
        openAddBtn.dataset.bound = "true";
        openAddBtn.addEventListener('click', (e) => {
            e.preventDefault();
            if (addDrawer) {
                const isOpen = addDrawer.style.display !== 'none';
                addDrawer.style.display = isOpen ? 'none' : 'block';
                if (!isOpen) {
                    populateStoreRoles(currentGuildId);
                }
            }
        });
    }

    if (cancelAddBtn && !cancelAddBtn.dataset.bound) {
        cancelAddBtn.dataset.bound = "true";
        cancelAddBtn.addEventListener('click', (e) => {
            e.preventDefault();
            if (addDrawer) addDrawer.style.display = 'none';
        });
    }

    if (itemTypeSelect && !itemTypeSelect.dataset.bound) {
        itemTypeSelect.dataset.bound = "true";
        itemTypeSelect.addEventListener('change', () => {
            if (roleGroup) {
                roleGroup.style.display = itemTypeSelect.value === 'role' ? 'block' : 'none';
            }
        });
    }

    const ticketToggle = document.getElementById('new_item_requires_ticket');
    const ticketOpts = document.getElementById('newItemTicketOptions');
    if (ticketToggle && !ticketToggle.dataset.bound) {
        ticketToggle.dataset.bound = "true";
        ticketToggle.addEventListener('change', () => {
            if (ticketOpts) {
                ticketOpts.style.display = ticketToggle.checked ? 'grid' : 'none';
            }
        });
    }

    if (itemEmojiBtn && !itemEmojiBtn.dataset.bound) {
        itemEmojiBtn.dataset.bound = "true";
        itemEmojiBtn.addEventListener('click', (e) => {
            e.preventDefault();
            if (typeof openEmojiPicker === 'function') {
                openEmojiPicker(itemEmojiBtn, (chosen) => {
                    if (itemEmojiInput) itemEmojiInput.value = chosen;
                    if (itemEmojiVisual) {
                        itemEmojiVisual.innerHTML = (typeof renderEmojiHtmlOrChar === 'function')
                            ? renderEmojiHtmlOrChar(chosen, 22)
                            : chosen;
                    }
                });
            }
        });
    }

    if (confirmAddBtn && !confirmAddBtn.dataset.bound) {
        confirmAddBtn.dataset.bound = "true";
        confirmAddBtn.addEventListener('click', (e) => {
            e.preventDefault();
            const idInput = document.getElementById('new_item_id');
            const nameInput = document.getElementById('new_item_name');
            const priceInput = document.getElementById('new_item_price');
            const descInput = document.getElementById('new_item_desc');
            const roleSelect = document.getElementById('new_item_role_id');
            const ticketRoleSelect = document.getElementById('new_item_ticket_role_id');
            const ticketCatSelect = document.getElementById('new_item_ticket_category_id');

            const id = idInput ? idInput.value.trim().toLowerCase().replace(/[^a-z0-9_]/g, '') : '';
            const name = nameInput ? nameInput.value.trim() : '';
            const price = priceInput ? parseInt(priceInput.value) || 0 : 0;
            const type = itemTypeSelect ? itemTypeSelect.value : 'perk';
            const roleId = roleSelect ? roleSelect.value : null;
            const emoji = itemEmojiInput ? itemEmojiInput.value : '🎁';
            const desc = descInput ? descInput.value.trim() : '';
            const requiresTicket = ticketToggle ? ticketToggle.checked : false;
            const ticketRoleId = ticketRoleSelect ? ticketRoleSelect.value : null;
            const ticketCatId = ticketCatSelect ? ticketCatSelect.value : null;

            if (!id) {
                if (typeof showToast === 'function') showToast("Please enter an Item ID / Slug (lowercase letters & numbers).", "error");
                return;
            }
            if (currentShopItems[id]) {
                if (typeof showToast === 'function') showToast(`Item with ID "${id}" already exists in the catalog!`, "error");
                return;
            }
            if (!name) {
                if (typeof showToast === 'function') showToast("Please provide a Display Name for this item.", "error");
                return;
            }
            if (price <= 0) {
                if (typeof showToast === 'function') showToast("Please provide a Price greater than 0.", "error");
                return;
            }
            if (type === 'role' && !roleId) {
                if (typeof showToast === 'function') showToast("Please select a target Discord role to assign.", "error");
                return;
            }

            currentShopItems[id] = {
                name: name,
                emoji: emoji,
                price: price,
                type: type,
                role_id: type === 'role' ? roleId : null,
                desc: desc || (type === 'role' ? 'Grants Discord role upon purchase.' : 'Specialty server store item.'),
                enabled: true,
                requires_ticket: requiresTicket,
                ticket_role_id: ticketRoleId || null,
                ticket_category_id: ticketCatId || null
            };

            renderShopItemsTable(currentShopItems);
            if (addDrawer) addDrawer.style.display = 'none';

            // Reset inputs
            if (idInput) idInput.value = '';
            if (nameInput) nameInput.value = '';
            if (descInput) descInput.value = '';
            if (priceInput) priceInput.value = '1000';
            if (itemEmojiInput) itemEmojiInput.value = '🎁';
            if (itemEmojiVisual) itemEmojiVisual.innerHTML = '🎁';
            if (ticketToggle) ticketToggle.checked = false;
            if (ticketOpts) ticketOpts.style.display = 'none';

            if (typeof showToast === 'function') showToast(`Added "${name}" to shop! Click "Save Economy Settings" to save changes. 🪙`, "success");
        });
    }

    // Save Settings Button
    const saveBtn = document.getElementById('saveEconomyBtn');
    if (saveBtn && !saveBtn.dataset.bound) {
        saveBtn.dataset.bound = "true";
        saveBtn.addEventListener('click', async (e) => {
            e.preventDefault();
            const gid = currentGuildId;
            if (!gid) return;

            // Reconstruct updated shop items
            const updatedShop = {};
            Object.keys(currentShopItems).forEach(iid => {
                const nameEl = document.getElementById(`ecoItemName_${iid}`);
                const priceEl = document.getElementById(`ecoItemPrice_${iid}`);
                const enEl = document.getElementById(`ecoItemEnabled_${iid}`);
                const emInput = document.getElementById(`ecoItemEmojiInput_${iid}`);
                const durEl = document.getElementById(`ecoItemDuration_${iid}`);
                const ticketEl = document.getElementById(`ecoItemTicket_${iid}`);

                const durVal = durEl ? (parseFloat(durEl.value) || 2) : currentShopItems[iid].duration_hours;
                let reqTicket = ticketEl ? ticketEl.checked : currentShopItems[iid].requires_ticket;
                if (iid === 'custom_role_color' && (reqTicket === undefined || reqTicket === null)) {
                    reqTicket = true;
                }

                let descVal = currentShopItems[iid].desc;
                if (iid === 'xp_booster') {
                    descVal = `Grants 2x leveling XP for ${durVal} hours.`;
                } else if (iid === 'coin_booster') {
                    descVal = `Grants 2x coin earnings in chat and active voice channels for ${durVal} hours.`;
                } else if (iid === 'custom_role_color') {
                    descVal = `Opens staff delivery ticket to grant cosmetic color role.`;
                }

                updatedShop[iid] = {
                    ...currentShopItems[iid],
                    name: nameEl ? nameEl.value : currentShopItems[iid].name,
                    price: priceEl ? parseInt(priceEl.value) || 0 : currentShopItems[iid].price,
                    enabled: enEl ? enEl.checked : true,
                    emoji: emInput ? emInput.value : (currentShopItems[iid].emoji || '📦'),
                    duration_hours: durVal,
                    requires_ticket: reqTicket,
                    desc: descVal
                };
            });

            // Gather channels
            const dropCh = document.getElementById('eco_drop_channel');
            const dropChVal = dropCh ? dropCh.value : null;

            const multiCh = document.getElementById('eco_channels_select');
            const allowedChs = multiCh ? Array.from(multiCh.selectedOptions).map(o => o.value) : [];

            const coinflipCh = document.getElementById('eco_coinflip_channels_select');
            const coinflipChs = coinflipCh ? Array.from(coinflipCh.selectedOptions).map(o => o.value) : [];

            const payload = {
                drop_channel_id: dropChVal,
                allowed_channels: allowedChs,
                coinflip_channels: coinflipChs,
                config: {
                    enabled: (document.getElementById('eco_enabled') || {}).checked !== false,
                    paused: currentEconomyConfig.paused === true,
                    currency_name: (document.getElementById('eco_currency_name') || {}).value || 'Coins',
                    currency_emoji: (document.getElementById('eco_currency_emoji') || {}).value || '🪙',
                    
                    starter_bank: getNum('eco_starter_bank', 100),
                    bank_max_initial: getNum('eco_bank_max_initial', 2500),
                    bank_upgrade_cost: getNum('eco_bank_upgrade_cost', 1500),
                    bank_upgrade_increase: getNum('eco_bank_upgrade_increase', 2500),
                    
                    passive_earn_chance: getNum('eco_passive_earn_chance', 40) / 100,
                    passive_min: getNum('eco_passive_min', 5),
                    passive_max: getNum('eco_passive_max', 15),
                    
                    coin_drop_chance: getNum('eco_coin_drop_chance', 1) / 100,
                    coin_drop_amount: getNum('eco_coin_drop_amount', 250),
                    
                    vc_reward_per_5min: getNum('eco_vc_reward', 20),
                    vc_min_members: getNum('eco_vc_min_members', 2),
                    
                    daily_base: getNum('eco_daily_base', 250),
                    daily_streak_bonus: getNum('eco_daily_streak_bonus', 50),
                    daily_streak_max_days: getNum('eco_daily_max_streak', 7),
                    
                    work_cooldown_minutes: getNum('eco_work_cooldown', 60),
                    work_min: getNum('eco_work_min', 80),
                    work_max: getNum('eco_work_max', 200),
                    
                    crime_cooldown_minutes: getNum('eco_crime_cooldown', 30),
                    crime_success_pct: getNum('eco_crime_success_pct', 55),
                    crime_earn_min: getNum('eco_crime_earn_min', 300),
                    crime_earn_max: getNum('eco_crime_earn_max', 600),
                    crime_fail_fine: getNum('eco_crime_fail_fine', 200),
                    invite_reward_coins: getNum('eco_invite_reward_coins', 100),
                    level_up_reward_coins: getNum('eco_level_up_reward_coins', 100),

                    coinflip_win_chance: getNum('eco_coinflip_win_chance', 48) / 100,
                    coinflip_win_multiplier: getNum('eco_coinflip_win_multiplier', 1.95),
                    
                    rob_cooldown_hours: getNum('eco_rob_cooldown', 2),
                    rob_min_robber_wallet: getNum('eco_rob_min_robber', 500),
                    rob_min_victim_wallet: getNum('eco_rob_min_victim', 500),
                    rob_success_chance: getNum('eco_rob_success_chance', 40) / 100,
                    rob_steal_min_pct: getNum('eco_rob_steal_min', 0.15),
                    rob_steal_max_pct: getNum('eco_rob_steal_max', 0.35),
                    rob_fail_fine_pct: getNum('eco_rob_fail_fine_pct', 0.20),
                    padlock_fine: getNum('eco_padlock_fine', 250),
                    landmine_fine_multiplier: getNum('eco_landmine_mult', 2),
                    pay_tax_pct: getNum('eco_pay_tax_pct', 8) / 100,

                    tictactoe_hard_reward: getNum('eco_tictactoe_hard_reward', 500),
                    ludo_friday_reward: getNum('eco_ludo_friday_reward', 500),
                    minigame_max_bet: getNum('eco_minigame_max_bet', 50000),
                    
                    delivery_ticket_category_id: (document.getElementById('eco_ticket_category_id') || {}).value || '',
                    delivery_ticket_log_channel_id: (document.getElementById('eco_ticket_log_channel_id') || {}).value || '',
                    shop_items: updatedShop
                }
            };

            try {
                const res = await fetch(`/api/guild/${gid}/economy/config`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(payload)
                });
                const data = await res.json();
                if (data.success) {
                    if (typeof showToast === 'function') showToast("Economy & Shop settings saved successfully! 🪙", "success");
                    loadEconomySettings();
                } else {
                    if (typeof showToast === 'function') showToast(data.error || "Failed to save economy settings.", "error");
                }
            } catch (err) {
                console.error("Save economy settings error:", err);
                if (typeof showToast === 'function') showToast("Network error while saving economy settings.", "error");
            }
        });
    }

    const saveRoutingBtn = document.getElementById('saveEcoRoutingQuickBtn');
    if (saveRoutingBtn && !saveRoutingBtn.dataset.bound) {
        saveRoutingBtn.dataset.bound = "true";
        saveRoutingBtn.addEventListener('click', (e) => {
            e.preventDefault();
            if (saveBtn) saveBtn.click();
        });
    }

    // Admin Give / Take Buttons (shared handler)
    async function submitEconomyAdjustment(mode) {
        const gid = currentGuildId;
        const uidInput = document.getElementById('eco_admin_user_id');
        const amtInput = document.getElementById('eco_admin_amount');
        const destSelect = document.getElementById('eco_admin_dest');

        const uid = uidInput ? uidInput.value.trim() : '';
        const parsed = amtInput ? parseInt(amtInput.value, 10) : 0;
        const dest = destSelect ? destSelect.value : 'wallet';

        if (!gid || !uid || !parsed || Number.isNaN(parsed)) {
            if (typeof showToast === 'function') showToast("Please provide a valid Member ID and non-zero Amount.", "error");
            return;
        }

        const amount = mode === 'take' ? -Math.abs(parsed) : parsed;
        const endpoint = mode === 'take' ? '/api/economy/admin/take' : '/api/economy/admin/give';

        try {
            const res = await fetch(endpoint, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ guild_id: gid, user_id: uid, amount, destination: dest })
            });
            const data = await res.json();
            if (data.success) {
                const actionLabel = amount < 0
                    ? `Removed ${(data.adjusted ?? Math.abs(amount)).toLocaleString()}`
                    : `Granted ${(data.adjusted ?? amount).toLocaleString()}`;
                const balLabel = dest === 'auto'
                    ? `Total balance: ${data.new_balance.toLocaleString()} (Wallet: ${data.wallet.toLocaleString()} | Bank: ${data.bank.toLocaleString()})`
                    : `New ${dest} balance: ${data.new_balance.toLocaleString()}`;
                if (typeof showToast === 'function') showToast(`${actionLabel} coins! ${balLabel} 💸`, "success");
                if (amtInput) amtInput.value = '';
                loadEconomyStats();
                loadEconomyLeaderboard();
                loadEconomyTransactions();
            } else {
                if (typeof showToast === 'function') showToast(data.error || "Failed to adjust balance.", "error");
            }
        } catch (err) {
            console.error(`Admin ${mode} error:`, err);
            if (typeof showToast === 'function') showToast("Network error while adjusting balance.", "error");
        }
    }

    const adminGiveBtn = document.getElementById('ecoAdminGiveBtn');
    if (adminGiveBtn && !adminGiveBtn.dataset.bound) {
        adminGiveBtn.dataset.bound = "true";
        adminGiveBtn.addEventListener('click', (e) => {
            e.preventDefault();
            submitEconomyAdjustment('give');
        });
    }

    const adminTakeBtn = document.getElementById('ecoAdminTakeBtn');
    if (adminTakeBtn && !adminTakeBtn.dataset.bound) {
        adminTakeBtn.dataset.bound = "true";
        adminTakeBtn.addEventListener('click', (e) => {
            e.preventDefault();
            submitEconomyAdjustment('take');
        });
    }

    // Admin Reset Button
    const adminResetBtn = document.getElementById('ecoAdminResetBtn');
    if (adminResetBtn && !adminResetBtn.dataset.bound) {
        adminResetBtn.dataset.bound = "true";
        adminResetBtn.addEventListener('click', async (e) => {
            e.preventDefault();
            const gid = currentGuildId;
            const uidInput = document.getElementById('eco_admin_reset_user_id');
            const uid = uidInput ? uidInput.value.trim() : '';

            if (!gid || !uid) {
                if (typeof showToast === 'function') showToast("Please enter a valid Member ID to reset.", "error");
                return;
            }

            if (!confirm(`Are you SURE you want to completely wipe the economy profile for member ${uid}? This cannot be undone.`)) {
                return;
            }

            try {
                const res = await fetch('/api/economy/admin/reset', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ guild_id: gid, user_id: uid })
                });
                const data = await res.json();
                if (data.success) {
                    if (typeof showToast === 'function') showToast("Member economy profile wiped! 🧹", "success");
                    if (uidInput) uidInput.value = '';
                    loadEconomyStats();
                    loadEconomyLeaderboard();
                    loadEconomyTransactions();
                } else {
                    if (typeof showToast === 'function') showToast(data.error || "Failed to reset profile.", "error");
                }
            } catch (err) {
                console.error("Admin reset error:", err);
            }
        });
    }
}

// ───────────────────── Module: Voice Text-to-Speech (TTS) ─────────────────────

async function loadTtsSettings() {
    const gid = currentGuildId;
    if (!gid) return;

    try {
        const chanSelect = document.getElementById('ttsChannelSelect');
        if (chanSelect && typeof window.currentGuildChannels !== 'undefined') {
            const currentVal = chanSelect.value;
            let opts = '<option value="">🎙️ Active Voice Channel Text Chat (Default)</option>';
            if (Array.isArray(window.currentGuildChannels)) {
                window.currentGuildChannels.filter(c => c.type === 0 || c.type === 'text').forEach(c => {
                    opts += `<option value="${c.id}">#${c.name}</option>`;
                });
            }
            chanSelect.innerHTML = opts;
            if (currentVal) chanSelect.value = currentVal;
        }

        const res = await fetch(`/api/guild/${gid}/tts?t=${Date.now()}`);
        const data = await res.json();
        if (!data.success) return;

        const cfg = data.config || {};
        const masterToggle = document.getElementById('ttsMasterToggle');
        if (masterToggle) masterToggle.checked = Boolean(cfg.enabled);

        const voiceSelect = document.getElementById('ttsVoiceSelect');
        if (voiceSelect && cfg.voice_preset) voiceSelect.value = cfg.voice_preset;

        if (chanSelect && cfg.channel_id) chanSelect.value = cfg.channel_id;

        const maxLenInput = document.getElementById('ttsMaxLengthInput');
        if (maxLenInput) maxLenInput.value = cfg.max_length || 150;

        const announceToggle = document.getElementById('ttsAnnounceAuthorToggle');
        if (announceToggle) announceToggle.checked = (cfg.announce_author !== false);

        const musicMuteToggle = document.getElementById('ttsAutoMuteMusicToggle');
        if (musicMuteToggle) musicMuteToggle.checked = (cfg.auto_mute_music !== false);

        // Update live status card
        const vcStatusText = document.getElementById('ttsVcStatusText');
        const statusBadge = document.getElementById('ttsStatusBadge');
        const vs = data.voice_state || {};

        if (vs.connected) {
            if (vcStatusText) vcStatusText.innerHTML = `Connected to voice channel: <strong style="color: #60a5fa;">${vs.channel_name}</strong>`;
            if (statusBadge) {
                if (cfg.enabled) {
                    statusBadge.textContent = "🟢 Live & Speaking";
                    statusBadge.style.background = "rgba(34, 197, 94, 0.15)";
                    statusBadge.style.color = "#4ade80";
                    statusBadge.style.borderColor = "rgba(34, 197, 94, 0.3)";
                } else {
                    statusBadge.textContent = "🟡 In VC (Disabled)";
                    statusBadge.style.background = "rgba(234, 179, 8, 0.15)";
                    statusBadge.style.color = "#facc15";
                    statusBadge.style.borderColor = "rgba(234, 179, 8, 0.3)";
                }
            }
        } else {
            if (vcStatusText) vcStatusText.textContent = "Not connected to any voice channel. Use /tts join in Discord to summon Friday.";
            if (statusBadge) {
                statusBadge.textContent = cfg.enabled ? "🟡 Ready to Speak" : "🔴 TTS Inactive";
                statusBadge.style.background = cfg.enabled ? "rgba(234, 179, 8, 0.15)" : "rgba(239, 68, 68, 0.15)";
                statusBadge.style.color = cfg.enabled ? "#facc15" : "#f87171";
                statusBadge.style.borderColor = cfg.enabled ? "rgba(234, 179, 8, 0.3)" : "rgba(239, 68, 68, 0.3)";
            }
        }
    } catch (err) {
        console.error("Error loading TTS settings:", err);
    }
}

async function saveTtsSettings() {
    const gid = currentGuildId;
    if (!gid) return;

    const saveBtn = document.getElementById('saveTtsBtn');
    const oldText = saveBtn ? saveBtn.innerHTML : '';
    if (saveBtn) saveBtn.innerHTML = '⏳ Saving...';

    const payload = {
        enabled: document.getElementById('ttsMasterToggle')?.checked || false,
        voice_preset: document.getElementById('ttsVoiceSelect')?.value || 'friday_cute',
        channel_id: document.getElementById('ttsChannelSelect')?.value || '',
        max_length: parseInt(document.getElementById('ttsMaxLengthInput')?.value || 150, 10),
        announce_author: document.getElementById('ttsAnnounceAuthorToggle')?.checked || false,
        auto_mute_music: document.getElementById('ttsAutoMuteMusicToggle')?.checked || false
    };

    try {
        const res = await fetch(`/api/guild/${gid}/tts/config`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        const data = await res.json();
        if (data.success) {
            if (typeof showToast === 'function') showToast("Friday TTS configuration saved successfully! 🌸", "success");
            await loadTtsSettings();
        } else {
            if (typeof showToast === 'function') showToast(data.error || "Failed to save TTS settings.", "error");
        }
    } catch (err) {
        console.error("Save TTS error:", err);
        if (typeof showToast === 'function') showToast("Network error saving TTS settings.", "error");
    } finally {
        if (saveBtn) saveBtn.innerHTML = oldText;
    }
}

// ───────────────────── Daily Greetings & Nightly Summary ─────────────────────

let dgSlotsState = [];
let dgTodayStats = { joins: 0, leaves: 0, bots_joined: 0, bots_left: 0 };
let dgListenersBound = false;

function dgGetDefaultSlots() {
    return [
        {
            id: 'good_morning',
            name: 'Good Morning',
            enabled: false,
            time: '08:00',
            channel_id: '',
            ping_type: 'none',
            ping_role_id: '',
            mode: 'ai',
            manual_message: 'Good morning everyone! Hope you all have a lovely day ahead.',
            ai_hint: '',
            include_summary: false,
            last_sent_date: ''
        },
        {
            id: 'good_afternoon',
            name: 'Good Afternoon',
            enabled: false,
            time: '13:00',
            channel_id: '',
            ping_type: 'none',
            ping_role_id: '',
            mode: 'ai',
            manual_message: "Good afternoon everyone! Hope your day is going well — don't forget to grab lunch and take a quick break.",
            ai_hint: '',
            include_summary: false,
            last_sent_date: ''
        },
        {
            id: 'good_night',
            name: 'Good Night',
            enabled: false,
            time: '23:00',
            channel_id: '',
            ping_type: 'none',
            ping_role_id: '',
            mode: 'ai',
            manual_message: 'Good night everyone! Rest well and see you all tomorrow.',
            ai_hint: '',
            include_summary: true,
            last_sent_date: ''
        }
    ];
}

function dgBindGlobalListeners() {
    if (dgListenersBound) return;
    dgListenersBound = true;

    const addBtn = document.getElementById('dgAddSlotBtn');
    if (addBtn) {
        addBtn.addEventListener('click', () => {
            dgSyncStateFromDOM();
            const newId = 'slot_' + Math.random().toString(36).slice(2, 10);
            dgSlotsState.push({
                id: newId,
                name: 'Custom Greeting',
                enabled: false,
                time: '18:00',
                channel_id: '',
                ping_type: 'none',
                ping_role_id: '',
                mode: 'ai',
                manual_message: 'Hey everyone! Hope you are all having a great time!',
                ai_hint: '',
                include_summary: false,
                last_sent_date: ''
            });
            dgRenderSlots();
            if (typeof showToast === 'function') showToast('Added a new greeting slot — remember to click Save All Settings!', 'info');
        });
    }

    const saveBtn = document.getElementById('dgSaveAllBtn');
    if (saveBtn) {
        saveBtn.addEventListener('click', saveDailyGreetingsSettings);
    }
}

function dgBuildChannelOptions(selectedId) {
    const channels = Array.isArray(currentGuildChannels) ? currentGuildChannels : [];
    let opts = `<option value="">-- Select Channel --</option>`;
    for (const ch of channels) {
        if (ch.type !== undefined && ch.type !== 0 && ch.type !== 5 && String(ch.type) !== 'text' && String(ch.type) !== 'news') continue;
        const sel = String(ch.id) === String(selectedId) ? 'selected' : '';
        opts += `<option value="${escapeHtml(String(ch.id))}" ${sel}>#${escapeHtml(ch.name || ch.id)}</option>`;
    }
    return opts;
}

function dgBuildRoleOptions(selectedId) {
    const roles = Array.isArray(currentGuildRoles) ? currentGuildRoles : [];
    let opts = `<option value="">-- Select Role --</option>`;
    for (const r of roles) {
        if (r.name === '@everyone' || r.managed) continue;
        const sel = String(r.id) === String(selectedId) ? 'selected' : '';
        opts += `<option value="${escapeHtml(String(r.id))}" ${sel}>@${escapeHtml(r.name || r.id)}</option>`;
    }
    return opts;
}

function dgUpdateStatsUI() {
    const joinsEl = document.getElementById('dgStatJoins');
    const leavesEl = document.getElementById('dgStatLeaves');
    const botsEl = document.getElementById('dgStatBots');
    const moodEl = document.getElementById('dgMoodPreviewBadge');

    const j = Number(dgTodayStats.joins || 0);
    const l = Number(dgTodayStats.leaves || 0);
    const b = Number(dgTodayStats.bots_joined || 0);

    if (joinsEl) joinsEl.textContent = String(j);
    if (leavesEl) leavesEl.textContent = String(l);
    if (botsEl) botsEl.textContent = String(b);

    if (moodEl) {
        if (j > l) {
            moodEl.textContent = 'Friday Mood: Happy & Growing (+net)';
            moodEl.style.color = '#34d399';
            moodEl.style.borderColor = 'rgba(52, 211, 153, 0.35)';
            moodEl.style.background = 'rgba(52, 211, 153, 0.1)';
        } else if (l > j) {
            moodEl.textContent = 'Friday Mood: Slightly Sad (-net)';
            moodEl.style.color = '#fca5a5';
            moodEl.style.borderColor = 'rgba(248, 113, 113, 0.35)';
            moodEl.style.background = 'rgba(248, 113, 113, 0.1)';
        } else {
            moodEl.textContent = 'Friday Mood: Cozy & Calm (even)';
            moodEl.style.color = '#cbd5e1';
            moodEl.style.borderColor = 'rgba(255, 255, 255, 0.12)';
            moodEl.style.background = 'rgba(255, 255, 255, 0.05)';
        }
    }
}

function dgSyncStateFromDOM() {
    const container = document.getElementById('dgSlotsContainer');
    if (!container) return;
    const cards = container.querySelectorAll('.dg-slot-card');
    if (!cards.length) return;

    const updated = [];
    cards.forEach(card => {
        const idx = parseInt(card.dataset.index || '0', 10);
        const orig = dgSlotsState[idx] || {};
        const name = card.querySelector('.dg-slot-name')?.value?.trim() || 'Daily Greeting';
        const enabled = Boolean(card.querySelector('.dg-slot-enabled')?.checked);
        const time = card.querySelector('.dg-slot-time')?.value || '09:00';
        const channel_id = card.querySelector('.dg-slot-channel')?.value || '';
        const ping_type = card.querySelector('.dg-slot-ping-type')?.value || 'none';
        const ping_role_id = card.querySelector('.dg-slot-ping-role')?.value || '';
        const mode = card.querySelector('.dg-slot-mode')?.value || 'ai';
        const manual_message = card.querySelector('.dg-slot-manual-msg')?.value || '';
        const ai_hint = card.querySelector('.dg-slot-ai-hint')?.value || '';
        const include_summary = Boolean(card.querySelector('.dg-slot-summary')?.checked);

        updated.push({
            id: orig.id || ('slot_' + Math.random().toString(36).slice(2, 10)),
            name,
            enabled,
            time,
            channel_id,
            ping_type,
            ping_role_id,
            mode,
            manual_message,
            ai_hint,
            include_summary,
            last_sent_date: orig.last_sent_date || ''
        });
    });
    dgSlotsState = updated;
}

function dgInsertAtInput(inputEl, textToInsert) {
    if (!inputEl) return;
    const richEl = inputEl.id ? document.getElementById(inputEl.id + '_rich') : null;
    if (richEl && typeof insertEmojiOrTextIntoRichEditor === 'function') {
        insertEmojiOrTextIntoRichEditor(richEl, textToInsert);
        return;
    }
    const start = inputEl.selectionStart ?? inputEl.value.length;
    const end = inputEl.selectionEnd ?? inputEl.value.length;
    inputEl.value = inputEl.value.slice(0, start) + textToInsert + inputEl.value.slice(end);
    inputEl.dispatchEvent(new Event('input', { bubbles: true }));
    inputEl.focus();
}

function dgRenderSlots() {
    const container = document.getElementById('dgSlotsContainer');
    if (!container) return;

    if (!dgSlotsState.length) {
        container.innerHTML = `
            <div class="card" style="padding: 28px; text-align: center; color: var(--text-muted); font-size: 13px;">
                No greeting slots configured yet. Click <strong>+ Add Slot</strong> above to create one!
            </div>
        `;
        return;
    }

    container.innerHTML = dgSlotsState.map((slot, idx) => {
        const isManual = slot.mode === 'manual';
        const showRole = slot.ping_type === 'role';
        const manualId = `dgManualInput_${idx}`;
        const previewHtml = (typeof renderDiscordMarkdown === 'function')
            ? renderDiscordMarkdown(slot.manual_message || '')
            : escapeHtml(slot.manual_message || '');

        const statusBadge = slot.enabled
            ? `<span class="dg-status-badge" style="font-size: 11px; font-weight: 700; padding: 4px 10px; border-radius: 999px; background: rgba(16, 185, 129, 0.14); color: #34d399; border: 1px solid rgba(16, 185, 129, 0.32);">Active</span>`
            : `<span class="dg-status-badge" style="font-size: 11px; font-weight: 700; padding: 4px 10px; border-radius: 999px; background: rgba(148, 163, 184, 0.14); color: #94a3b8; border: 1px solid rgba(148, 163, 184, 0.25);">Off</span>`;

        const lastSentNote = slot.last_sent_date
            ? `<span style="font-size: 11.5px; color: var(--text-muted);">Last sent: ${escapeHtml(slot.last_sent_date)}</span>`
            : '';

        return `
        <div class="card dg-slot-card" data-index="${idx}" style="padding: 22px; background: rgba(15, 23, 42, 0.45); border: 1px solid var(--border-card);">
            <div style="display: flex; align-items: center; justify-content: space-between; gap: 14px; flex-wrap: wrap; margin-bottom: 18px;">
                <div style="display: flex; align-items: center; gap: 12px; flex: 1; min-width: 240px;">
                    <label class="switch" title="Turn this greeting slot ON or OFF">
                        <input type="checkbox" class="dg-slot-enabled" ${slot.enabled ? 'checked' : ''}>
                        <span class="slider"></span>
                    </label>
                    <input type="text" class="text-input dg-slot-name" value="${escapeHtml(slot.name || '')}" placeholder="e.g. Good Morning" style="max-width: 260px; margin: 0; font-weight: 600;">
                    ${statusBadge}
                    ${lastSentNote}
                </div>
                <div style="display: flex; align-items: center; gap: 8px;">
                    <button type="button" class="btn-action-secondary dg-test-slot-btn" data-index="${idx}" style="padding: 8px 14px; font-size: 12.5px;">
                        Send Test Now
                    </button>
                    <button type="button" class="btn-action-secondary dg-delete-slot-btn" data-index="${idx}" style="padding: 8px 12px; font-size: 12.5px; color: #f87171; border-color: rgba(248, 113, 113, 0.3);">
                        Delete
                    </button>
                </div>
            </div>

            <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(185px, 1fr)); gap: 14px; margin-bottom: 16px;">
                <div>
                    <label class="form-sublabel" style="display: block; font-size: 12px; font-weight: 600; color: var(--text-secondary); margin-bottom: 6px;">Time (IST 24-hour)</label>
                    <input type="time" class="text-input dg-slot-time" value="${escapeHtml(slot.time || '09:00')}" style="width: 100%; margin: 0; color-scheme: dark; box-sizing: border-box;">
                </div>
                <div>
                    <label class="form-sublabel" style="display: block; font-size: 12px; font-weight: 600; color: var(--text-secondary); margin-bottom: 6px;">Channel</label>
                    <select class="custom-select select-styled dg-slot-channel" style="width: 100%; margin: 0;">
                        ${dgBuildChannelOptions(slot.channel_id)}
                    </select>
                </div>
                <div>
                    <label class="form-sublabel" style="display: block; font-size: 12px; font-weight: 600; color: var(--text-secondary); margin-bottom: 6px;">Ping Target</label>
                    <select class="custom-select select-styled dg-slot-ping-type" style="width: 100%; margin: 0;">
                        <option value="none" ${slot.ping_type === 'none' ? 'selected' : ''}>No Ping</option>
                        <option value="role" ${slot.ping_type === 'role' ? 'selected' : ''}>Specific Role</option>
                        <option value="here" ${slot.ping_type === 'here' ? 'selected' : ''}>@here</option>
                        <option value="everyone" ${slot.ping_type === 'everyone' ? 'selected' : ''}>@everyone</option>
                    </select>
                </div>
                <div class="dg-role-wrap" style="display: ${showRole ? 'block' : 'none'};">
                    <label class="form-sublabel" style="display: block; font-size: 12px; font-weight: 600; color: var(--text-secondary); margin-bottom: 6px;">Select Role</label>
                    <select class="custom-select select-styled dg-slot-ping-role" style="width: 100%; margin: 0;">
                        ${dgBuildRoleOptions(slot.ping_role_id)}
                    </select>
                </div>
                <div>
                    <label class="form-sublabel" style="display: block; font-size: 12px; font-weight: 600; color: var(--text-secondary); margin-bottom: 6px;">Message Mode</label>
                    <select class="custom-select select-styled dg-slot-mode" style="width: 100%; margin: 0;">
                        <option value="ai" ${slot.mode === 'ai' ? 'selected' : ''}>AI Generated (English)</option>
                        <option value="manual" ${slot.mode === 'manual' ? 'selected' : ''}>Manual Message</option>
                    </select>
                </div>
            </div>

            <div class="dg-ai-wrap form-field-full" style="display: ${isManual ? 'none' : 'block'}; margin-bottom: 16px;">
                <label class="form-sublabel" style="display: block; font-size: 12px; font-weight: 600; color: var(--text-secondary); margin-bottom: 6px;">Optional AI Vibe / Note</label>
                <input type="text" class="text-input dg-slot-ai-hint" value="${escapeHtml(slot.ai_hint || '')}" placeholder="Leave blank — Friday automatically reads the title (e.g. Good Morning, Good Night)!" style="width: 100%; margin: 0; box-sizing: border-box;">
                <span style="display: block; font-size: 11.5px; color: var(--text-muted); margin-top: 5px;">Friday automatically understands the slot title and writes a fresh, short, plain-text English message each day.</span>
            </div>

            <div class="dg-manual-wrap form-field-full" style="display: ${isManual ? 'block' : 'none'}; margin-bottom: 16px;">
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; gap: 8px; flex-wrap: wrap;">
                    <label class="form-sublabel" style="font-size: 12px; font-weight: 600; color: var(--text-secondary); margin: 0;">Manual Plain-Text Message</label>
                    <div style="display: flex; align-items: center; gap: 6px; flex-wrap: wrap;">
                        <button type="button" class="btn-action-secondary dg-emoji-btn" data-target="${manualId}" style="padding: 5px 10px; font-size: 12px;">😊 Server Emojis</button>
                        <button type="button" class="resp-var-badge dg-var-btn" data-target="${manualId}" data-var="{joined}">{joined}</button>
                        <button type="button" class="resp-var-badge dg-var-btn" data-target="${manualId}" data-var="{left}">{left}</button>
                        <button type="button" class="resp-var-badge dg-var-btn" data-target="${manualId}" data-var="{bots_joined}">{bots_joined}</button>
                        <button type="button" class="resp-var-badge dg-var-btn" data-target="${manualId}" data-var="{server}">{server}</button>
                    </div>
                </div>
                <textarea id="${manualId}" class="text-input dg-slot-manual-msg" rows="3" placeholder="Type your custom greeting message here..." style="width: 100%; margin: 0; box-sizing: border-box;">${escapeHtml(slot.manual_message || '')}</textarea>
                <div class="dg-manual-preview" style="margin-top: 8px; padding: 10px 14px; border-radius: 8px; background: rgba(10, 14, 26, 0.55); border: 1px solid rgba(255,255,255,0.06); font-size: 13px; color: #e2e8f0; min-height: 38px; white-space: pre-wrap;">${previewHtml}</div>
            </div>

            <div style="display: flex; align-items: center; justify-content: space-between; gap: 14px; padding: 12px 14px; border-radius: 10px; background: rgba(10, 14, 26, 0.45); border: 1px solid rgba(255,255,255,0.06);">
                <div>
                    <div style="font-size: 13px; font-weight: 600; color: #f1f5f9;">Include short daily join/leave summary inside this message</div>
                    <div style="font-size: 12px; color: var(--text-muted); margin-top: 2px;">Recommended for Good Night. Happy if more humans joined, slightly sad if more left, and playfully notes any bots like her added today.</div>
                </div>
                <label class="switch" title="Include daily join/leave summary">
                    <input type="checkbox" class="dg-slot-summary" ${slot.include_summary ? 'checked' : ''}>
                    <span class="slider"></span>
                </label>
            </div>
        </div>
        `;
    }).join('');

    // Wire dynamic per-card controls
    container.querySelectorAll('.dg-slot-card').forEach(card => {
        const idx = parseInt(card.dataset.index || '0', 10);

        const enabledToggle = card.querySelector('.dg-slot-enabled');
        const statusBadge = card.querySelector('.dg-status-badge');
        if (enabledToggle && statusBadge) {
            enabledToggle.addEventListener('change', () => {
                if (enabledToggle.checked) {
                    statusBadge.textContent = 'Active';
                    statusBadge.style.background = 'rgba(16, 185, 129, 0.14)';
                    statusBadge.style.color = '#34d399';
                    statusBadge.style.borderColor = 'rgba(16, 185, 129, 0.32)';
                } else {
                    statusBadge.textContent = 'Off';
                    statusBadge.style.background = 'rgba(148, 163, 184, 0.14)';
                    statusBadge.style.color = '#94a3b8';
                    statusBadge.style.borderColor = 'rgba(148, 163, 184, 0.25)';
                }
            });
        }

        const pingSelect = card.querySelector('.dg-slot-ping-type');
        const roleWrap = card.querySelector('.dg-role-wrap');
        if (pingSelect && roleWrap) {
            pingSelect.addEventListener('change', () => {
                roleWrap.style.display = pingSelect.value === 'role' ? 'block' : 'none';
            });
        }

        const modeSelect = card.querySelector('.dg-slot-mode');
        const aiWrap = card.querySelector('.dg-ai-wrap');
        const manualWrap = card.querySelector('.dg-manual-wrap');
        if (modeSelect && aiWrap && manualWrap) {
            modeSelect.addEventListener('change', () => {
                const manual = modeSelect.value === 'manual';
                aiWrap.style.display = manual ? 'none' : 'block';
                manualWrap.style.display = manual ? 'block' : 'none';
            });
        }

        const manualInput = card.querySelector('.dg-slot-manual-msg');
        const previewEl = card.querySelector('.dg-manual-preview');
        if (manualInput) {
            if (typeof attachRichEmojiEditor === 'function') {
                attachRichEmojiEditor(manualInput.id, false);
            }
            manualInput.addEventListener('input', () => {
                if (previewEl) {
                    previewEl.innerHTML = (typeof renderDiscordMarkdown === 'function')
                        ? renderDiscordMarkdown(manualInput.value || '')
                        : escapeHtml(manualInput.value || '');
                }
            });
        }

        const emojiBtn = card.querySelector('.dg-emoji-btn');
        if (emojiBtn && manualInput) {
            emojiBtn.addEventListener('click', () => {
                if (typeof openEmojiPicker === 'function') {
                    openEmojiPicker(emojiBtn, (emojiVal) => {
                        dgInsertAtInput(manualInput, emojiVal);
                    });
                }
            });
        }

        card.querySelectorAll('.dg-var-btn').forEach(vbtn => {
            vbtn.addEventListener('click', () => {
                const target = document.getElementById(vbtn.dataset.target);
                dgInsertAtInput(target, vbtn.dataset.var || '');
            });
        });

        const delBtn = card.querySelector('.dg-delete-slot-btn');
        if (delBtn) {
            delBtn.addEventListener('click', () => {
                dgSyncStateFromDOM();
                dgSlotsState.splice(idx, 1);
                dgRenderSlots();
            });
        }

        const testBtn = card.querySelector('.dg-test-slot-btn');
        if (testBtn) {
            testBtn.addEventListener('click', async () => {
                dgSyncStateFromDOM();
                const slot = dgSlotsState[idx];
                if (!slot) return;
                if (!slot.channel_id) {
                    if (typeof showToast === 'function') showToast('Please pick a channel for this slot first!', 'warning');
                    return;
                }
                const oldLabel = testBtn.innerHTML;
                testBtn.disabled = true;
                testBtn.innerHTML = 'Sending...';
                try {
                    const res = await fetch(`/api/guild/${currentGuildId}/daily-greetings/test`, {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ slot })
                    });
                    const data = await res.json();
                    if (data.success) {
                        if (typeof showToast === 'function') showToast(data.message || 'Test greeting sent!', 'success');
                    } else {
                        if (typeof showToast === 'function') showToast(data.error || 'Failed to send test greeting.', 'error');
                    }
                } catch (err) {
                    if (typeof showToast === 'function') showToast('Network error sending test greeting.', 'error');
                } finally {
                    testBtn.disabled = false;
                    testBtn.innerHTML = oldLabel;
                }
            });
        }
    });
}

async function loadDailyGreetingsSettings() {
    dgBindGlobalListeners();
    const gid = currentGuildId;
    if (!gid) return;

    // Ensure channels & roles are populated even if user jumps straight to this tab
    try {
        if (!Array.isArray(currentGuildChannels) || !currentGuildChannels.length) {
            const cResp = await fetch(`/api/guild/${gid}/channels`);
            if (cResp.ok) currentGuildChannels = await cResp.json();
        }
        if (!Array.isArray(currentGuildRoles) || !currentGuildRoles.length) {
            const rResp = await fetch(`/api/guild/${gid}/roles`);
            if (rResp.ok) currentGuildRoles = await rResp.json();
        }
    } catch (e) {
        console.warn('DailyGreetings prefetch channels/roles warning:', e);
    }

    try {
        const res = await fetch(`/api/guild/${gid}/daily-greetings`);
        const data = await res.json();
        if (!res.ok || !data.success) {
            if (!dgSlotsState.length) dgSlotsState = dgGetDefaultSlots();
            dgUpdateStatsUI();
            dgRenderSlots();
            if (typeof showToast === 'function') showToast(data.error || 'Could not load saved daily greetings (showing defaults).', 'warning');
            return;
        }

        dgSlotsState = (Array.isArray(data.slots) && data.slots.length) ? data.slots : dgGetDefaultSlots();
        dgTodayStats = data.today_stats || { joins: 0, leaves: 0, bots_joined: 0, bots_left: 0 };

        const timeBadge = document.getElementById('dgServerTimeBadge');
        if (timeBadge && data.server_time_ist) {
            timeBadge.textContent = `IST: ${data.server_time_ist}`;
        }

        dgUpdateStatsUI();
        dgRenderSlots();
    } catch (err) {
        console.error('Error loading daily greetings settings:', err);
        if (!dgSlotsState.length) dgSlotsState = dgGetDefaultSlots();
        dgUpdateStatsUI();
        dgRenderSlots();
        if (typeof showToast === 'function') showToast('Failed to load daily greetings from server (showing defaults).', 'error');
    }
}

async function saveDailyGreetingsSettings() {
    const gid = currentGuildId;
    if (!gid) return;

    dgSyncStateFromDOM();
    const saveBtn = document.getElementById('dgSaveAllBtn');
    const oldText = saveBtn ? saveBtn.innerHTML : '';
    if (saveBtn) {
        saveBtn.disabled = true;
        saveBtn.innerHTML = 'Saving...';
    }

    try {
        const res = await fetch(`/api/guild/${gid}/daily-greetings`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ slots: dgSlotsState })
        });
        const data = await res.json();
        if (data.success) {
            dgSlotsState = Array.isArray(data.slots) ? data.slots : dgSlotsState;
            dgRenderSlots();
            if (typeof showToast === 'function') showToast(data.message || 'Daily greetings saved!', 'success');
        } else {
            if (typeof showToast === 'function') showToast(data.error || 'Failed to save daily greetings.', 'error');
        }
    } catch (err) {
        console.error('Error saving daily greetings:', err);
        if (typeof showToast === 'function') showToast('Network error saving daily greetings.', 'error');
    } finally {
        if (saveBtn) {
            saveBtn.disabled = false;
            saveBtn.innerHTML = oldText;
        }
    }
}

// ───────────────────── Giveaway Winner Claim Ticket Helpers ─────────────────────

function populateGwClaimSelects(selectedCatId, selectedRoleId) {
    const catSel = document.getElementById('gwClaimCategorySelect');
    if (catSel) {
        const cats = (typeof currentGuildCategories !== 'undefined' && Array.isArray(currentGuildCategories)) ? currentGuildCategories : [];
        catSel.innerHTML = '<option value="">Same as Giveaway Channel...</option>' +
            cats.map(c => `<option value="${escapeHtml(String(c.id))}">📁 ${escapeHtml(c.name)}</option>`).join('');
        if (selectedCatId) catSel.value = String(selectedCatId);
    }

    const roleSel = document.getElementById('gwClaimStaffRoleSelect');
    if (roleSel) {
        const roles = (typeof currentGuildRoles !== 'undefined' && Array.isArray(currentGuildRoles)) ? currentGuildRoles : [];
        roleSel.innerHTML = '<option value="">Host &amp; Admins Only</option>' +
            roles
                .filter(r => r.name !== '@everyone' && !r.managed)
                .map(r => `<option value="${escapeHtml(String(r.id))}">@${escapeHtml(r.name)}</option>`)
                .join('');
        if (selectedRoleId) roleSel.value = String(selectedRoleId);
    }
}

function updateGwClaimPreview() {
    const pingRaw = document.getElementById('gwClaimPing')?.value || '{winner} {host}';
    const titleRaw = document.getElementById('gwClaimTitle')?.value || '🎉 Congratulations on Winning!';
    const descRaw = document.getElementById('gwClaimMessage')?.value || '';
    const color = document.getElementById('gwClaimColor')?.value || '#f59e0b';

    const replaceVars = (str) => String(str)
        .replace(/\{winner\}/g, '@Alex')
        .replace(/\{winners\}/g, '@Alex')
        .replace(/\{winner_name\}/g, 'Alex')
        .replace(/\{host\}/g, '@Host')
        .replace(/\{prize\}/g, 'Discord Nitro')
        .replace(/\{server\}/g, 'Friday Server')
        .replace(/\{giveaway_id\}/g, 'GW-4829')
        .replace(/\{id\}/g, 'GW-4829')
        .replace(/\{entries\}/g, '42')
        .replace(/\{link\}/g, 'https://discord.com/channels/...');

    const toHtml = (s) => (typeof renderDiscordMarkdown === 'function')
        ? renderDiscordMarkdown(replaceVars(s))
        : escapeHtml(replaceVars(s));

    const pingEl = document.getElementById('gwClaimPingPreview');
    const titleEl = document.getElementById('gwClaimTitlePreview');
    const descEl = document.getElementById('gwClaimDescPreview');
    const boxEl = document.getElementById('gwClaimEmbedPreview');

    if (pingEl) pingEl.innerHTML = toHtml(pingRaw);
    if (titleEl) titleEl.innerHTML = toHtml(titleRaw);
    if (descEl) descEl.innerHTML = toHtml(descRaw);
    if (boxEl && /^#[0-9a-fA-F]{6}$/.test(color.trim())) {
        boxEl.style.borderLeftColor = color.trim();
    }
}

let gwClaimEventsBound = false;
function bindGwClaimEvents() {
    if (gwClaimEventsBound) return;
    gwClaimEventsBound = true;

    const toggle = document.getElementById('gwClaimEnabledToggle');
    const statusLabel = document.getElementById('gwClaimStatusLabel');
    if (toggle && statusLabel) {
        toggle.addEventListener('change', () => {
            statusLabel.textContent = toggle.checked ? 'Enabled' : 'Disabled';
            statusLabel.style.color = toggle.checked ? '#34d399' : '#94a3b8';
        });
    }

    const picker = document.getElementById('gwClaimColorPicker');
    const hexInput = document.getElementById('gwClaimColor');
    if (picker && hexInput) {
        picker.addEventListener('input', () => {
            hexInput.value = picker.value;
            updateGwClaimPreview();
        });
        hexInput.addEventListener('input', () => {
            if (/^#[0-9a-fA-F]{6}$/.test(hexInput.value.trim())) {
                picker.value = hexInput.value.trim();
            }
            updateGwClaimPreview();
        });
    }

    ['gwClaimPing', 'gwClaimTitle', 'gwClaimMessage'].forEach(id => {
        const el = document.getElementById(id);
        if (el) {
            if (typeof attachRichEmojiEditor === 'function') {
                attachRichEmojiEditor(id, id !== 'gwClaimMessage');
            }
            el.addEventListener('input', updateGwClaimPreview);
        }
    });

    const saveClaimBtn = document.getElementById('gwSaveClaimBtn');
    const mainSaveBtn = document.getElementById('gwSaveConfigBtn');
    if (saveClaimBtn && mainSaveBtn) {
        saveClaimBtn.addEventListener('click', () => {
            mainSaveBtn.click();
        });
    }
}

/* ───────────────────── LIVE CONSOLE & SERVER ANALYTICS ───────────────────── */
const LC_MAX_CACHED_LOGS = 1500;
let lcPollTimer = null;
let lcPaused = false;
let lcActiveCat = 'all';
let lcSearchQuery = '';
let lcGuildId = null;
let lcLogs = [];
let lcSeenSeqs = new Set();
let lcLastSeq = 0;
let lcBootId = '';
let lcDayKey = '';
let lcCharts = {};
let lcWired = false;

function lcCacheKey(gid) {
    return `friday_live_logs_${gid}`;
}

function lcEscapeHtml(str) {
    return String(str || '')
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;');
}

function lcFormatUptime(secs) {
    secs = Math.max(0, Number(secs) || 0);
    const d = Math.floor(secs / 86400);
    const h = Math.floor((secs % 86400) / 3600);
    const m = Math.floor((secs % 3600) / 60);
    if (d > 0) return `${d}d ${h}h ${m}m`;
    if (h > 0) return `${h}h ${m}m`;
    return `${m}m`;
}

function lcEventKey(ev, fallbackBoot) {
    const b = (ev && ev.boot_id) ? ev.boot_id : (fallbackBoot || 'legacy');
    return `${b}:${ev.seq}`;
}

function lcLoadCache(gid) {
    lcLogs = [];
    lcSeenSeqs = new Set();
    lcLastSeq = 0;
    lcBootId = '';
    lcDayKey = '';
    try {
        const raw = localStorage.getItem(lcCacheKey(gid));
        if (!raw) return;
        const parsed = JSON.parse(raw);
        if (parsed && typeof parsed === 'object' && Array.isArray(parsed.logs)) {
            lcBootId = parsed.boot_id || '';
            lcDayKey = parsed.day_key || '';
            lcLogs = parsed.logs.slice(-LC_MAX_CACHED_LOGS);
        } else if (Array.isArray(parsed)) {
            lcLogs = parsed.slice(-LC_MAX_CACHED_LOGS);
        }
        for (const item of lcLogs) {
            if (item && item.seq != null) {
                lcSeenSeqs.add(lcEventKey(item, lcBootId));
                if ((!lcBootId || item.boot_id === lcBootId) && item.seq > lcLastSeq) {
                    lcLastSeq = item.seq;
                }
            }
        }
    } catch (e) {}
}

function lcSaveCache(gid) {
    try {
        localStorage.setItem(lcCacheKey(gid), JSON.stringify({
            boot_id: lcBootId,
            day_key: lcDayKey,
            logs: lcLogs.slice(-LC_MAX_CACHED_LOGS)
        }));
    } catch (e) {}
}

function lcSetStatus(text, stateClass) {
    const pill = document.getElementById('lcLivePill');
    const label = document.getElementById('lcLiveStatusText');
    if (label) label.textContent = text;
    if (pill) {
        pill.classList.remove('paused', 'error');
        if (stateClass) pill.classList.add(stateClass);
    }
}

function lcRenderTerminal() {
    const body = document.getElementById('lcTerminalBody');
    const countEl = document.getElementById('lcLogCount');
    if (countEl) countEl.textContent = `${lcLogs.length} logs cached`;
    if (!body) return;

    const q = lcSearchQuery.trim().toLowerCase();
    const filtered = lcLogs.filter(ev => {
        if (lcActiveCat !== 'all' && ev.cat !== lcActiveCat) return false;
        if (q) {
            const hay = `${ev.title || ''} ${ev.detail || ''} ${ev.actor || ''} ${ev.cat || ''}`.toLowerCase();
            if (!hay.includes(q)) return false;
        }
        return true;
    });

    if (!filtered.length) {
        body.innerHTML = `<div class="lc-term-empty">No matching events yet. Waiting for activity...</div>`;
        return;
    }

    const html = filtered.slice(-250).map(ev => {
        const dt = ev.iso ? new Date(ev.iso) : new Date((ev.ts || Date.now() / 1000) * 1000);
        const timeStr = dt.toLocaleTimeString([], { hour12: false, hour: '2-digit', minute: '2-digit', second: '2-digit' });
        const cat = lcEscapeHtml(ev.cat || 'system');
        const level = lcEscapeHtml(ev.level || 'info');
        const title = lcEscapeHtml(ev.title || '');
        const detail = ev.detail ? `<span class="lc-log-detail">— ${lcEscapeHtml(ev.detail)}</span>` : '';
        return `<div class="lc-log-row"><span class="lc-log-time">${timeStr}</span><span class="lc-log-badge cat-${cat}">${cat}</span><span class="lc-log-msg level-${level}"><strong>${title}</strong>${detail}</span></div>`;
    }).join('');
    const nearBottom = (body.scrollHeight - body.scrollTop - body.clientHeight) < 60;
    body.innerHTML = html;
    if (nearBottom && !lcPaused) body.scrollTop = body.scrollHeight;
}

function lcUpdateKpis(stats, analytics, botStatus) {
    const setText = (id, v) => { const el = document.getElementById(id); if (el) el.textContent = v; };
    if (stats) {
        setText('lcKpiMembers', Number(stats.member_count || 0).toLocaleString());
        setText('lcKpiMembersSub', `Humans: ${Number(stats.humans || 0).toLocaleString()} • Bots: ${Number(stats.bots || 0).toLocaleString()}`);
        setText('lcKpiOnline', Number(stats.online || 0).toLocaleString());
        setText('lcKpiPresenceSub', `Idle: ${stats.idle || 0} • DND: ${stats.dnd || 0}`);
        setText('lcKpiVoice', Number(stats.in_voice || 0).toLocaleString());
        setText('lcKpiVoiceSub', `Active VC rooms: ${stats.active_vc_rooms || 0}`);
        setText('lcKpiChannels', `${stats.channels || 0} ch`);
        setText('lcKpiStructureSub', `Roles: ${stats.roles || 0} • Boost Lvl ${stats.boost_tier || 0} (${stats.boosts || 0})`);
        const shieldEl = document.getElementById('lcKpiShield');
        if (shieldEl) {
            shieldEl.textContent = stats.antinuke_active ? 'ARMED' : 'OFF';
            shieldEl.className = `lc-kpi-val ${stats.antinuke_active ? 'lc-green' : 'lc-red'}`;
        }
    }
    if (botStatus) {
        setText('lcKpiPing', `${botStatus.ping_ms ?? '—'} ms`);
        setText('lcKpiUptimeSub', `Uptime: ${lcFormatUptime(botStatus.uptime_secs)}`);
    }
    if (analytics && analytics.totals) {
        const t = analytics.totals;
        setText('lcKpiSecSub', `Triggers (24h): ${t.security || 0}`);
        setText('lcTotalMsgTag', `${t.messages || 0} msgs • ${t.commands || 0} cmds`);
        setText('lcTotalJoinTag', `+${(t.human_joins || 0) + (t.bot_joins || 0)} / -${t.leaves || 0}`);
        setText('lcSecTag', `${t.security || 0} alerts`);
    }
}

function lcRenderCharts(stats, analytics) {
    if (typeof Chart === 'undefined' || !analytics) return;
    const baseGrid = 'rgba(255,255,255,0.06)';
    const baseTick = '#94a3b8';

    const upsert = (key, canvasId, cfg) => {
        const canvas = document.getElementById(canvasId);
        if (!canvas) return;
        if (lcCharts[key]) {
            lcCharts[key].data = cfg.data;
            lcCharts[key].update('none');
            return;
        }
        lcCharts[key] = new Chart(canvas, cfg);
    };

    const labels = analytics.labels || [];
    upsert('activity', 'lcChartActivity', {
        type: 'line',
        data: {
            labels,
            datasets: [
                { label: 'Messages', data: analytics.messages || [], borderColor: '#60a5fa', backgroundColor: 'rgba(96,165,250,0.16)', fill: true, tension: 0.35, pointRadius: 1.5 },
                { label: 'Commands', data: analytics.commands || [], borderColor: '#a78bfa', backgroundColor: 'rgba(167,139,250,0.12)', fill: true, tension: 0.35, pointRadius: 1.5 },
            ]
        },
        options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { labels: { color: baseTick, boxWidth: 12 } } }, scales: { x: { ticks: { color: baseTick, maxTicksLimit: 8 }, grid: { color: baseGrid } }, y: { beginAtZero: true, ticks: { color: baseTick }, grid: { color: baseGrid } } } }
    });

    upsert('members', 'lcChartMembers', {
        type: 'bar',
        data: {
            labels,
            datasets: [
                { label: 'Humans Joined', data: analytics.human_joins || [], backgroundColor: 'rgba(52,211,153,0.75)' },
                { label: 'Bots Joined', data: analytics.bot_joins || [], backgroundColor: 'rgba(96,165,250,0.75)' },
                { label: 'Left', data: analytics.leaves || [], backgroundColor: 'rgba(248,113,113,0.75)' },
            ]
        },
        options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { labels: { color: baseTick, boxWidth: 12 } } }, scales: { x: { ticks: { color: baseTick, maxTicksLimit: 8 }, grid: { color: baseGrid } }, y: { beginAtZero: true, ticks: { color: baseTick }, grid: { color: baseGrid } } } }
    });

    const pData = stats ? [stats.online || 0, stats.idle || 0, stats.dnd || 0, stats.offline || 0] : [0, 0, 0, 0];
    upsert('presence', 'lcChartPresence', {
        type: 'doughnut',
        data: {
            labels: ['Online', 'Idle', 'DND', 'Offline'],
            datasets: [{ data: pData, backgroundColor: ['#10b981', '#f59e0b', '#ef4444', '#475569'], borderWidth: 0 }]
        },
        options: { responsive: true, maintainAspectRatio: false, cutout: '62%', plugins: { legend: { position: 'right', labels: { color: baseTick, boxWidth: 12 } } } }
    });

    upsert('security', 'lcChartSecurity', {
        type: 'bar',
        data: {
            labels,
            datasets: [
                { label: 'Security Alerts', data: analytics.security || [], backgroundColor: 'rgba(239,68,68,0.72)' },
                { label: 'VC Peak', data: analytics.vc_peak || [], type: 'line', borderColor: '#38bdf8', backgroundColor: 'rgba(56,189,248,0.1)', tension: 0.3, pointRadius: 2 },
            ]
        },
        options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { labels: { color: baseTick, boxWidth: 12 } } }, scales: { x: { ticks: { color: baseTick, maxTicksLimit: 8 }, grid: { color: baseGrid } }, y: { beginAtZero: true, ticks: { color: baseTick }, grid: { color: baseGrid } } } }
    });

    const tc = analytics.top_commands || { labels: [], values: [] };
    upsert('topCmds', 'lcChartTopCmds', {
        type: 'bar',
        data: {
            labels: tc.labels.length ? tc.labels : ['No commands yet'],
            datasets: [{ label: 'Uses', data: tc.values.length ? tc.values : [0], backgroundColor: 'rgba(88,101,242,0.82)', borderRadius: 6 }]
        },
        options: { indexAxis: 'y', responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { x: { beginAtZero: true, ticks: { color: baseTick }, grid: { color: baseGrid } }, y: { ticks: { color: '#e2e8f0' }, grid: { display: false } } } }
    });

    const tch = analytics.top_channels || { labels: [], values: [] };
    upsert('topChans', 'lcChartTopChans', {
        type: 'bar',
        data: {
            labels: tch.labels.length ? tch.labels : ['No activity yet'],
            datasets: [{ label: 'Messages', data: tch.values.length ? tch.values : [0], backgroundColor: 'rgba(16,185,129,0.78)', borderRadius: 6 }]
        },
        options: { indexAxis: 'y', responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { x: { beginAtZero: true, ticks: { color: baseTick }, grid: { color: baseGrid } }, y: { ticks: { color: '#e2e8f0' }, grid: { display: false } } } }
    });
}

function wireLiveConsoleUI() {
    if (lcWired) return;
    lcWired = true;

    const filterRow = document.getElementById('lcFilterRow');
    if (filterRow) {
        filterRow.addEventListener('click', e => {
            const btn = e.target.closest('.lc-filter-pill');
            if (!btn) return;
            filterRow.querySelectorAll('.lc-filter-pill').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            lcActiveCat = btn.dataset.cat || 'all';
            lcRenderTerminal();
        });
    }

    const searchEl = document.getElementById('lcSearchInput');
    if (searchEl) {
        searchEl.addEventListener('input', () => {
            lcSearchQuery = searchEl.value || '';
            lcRenderTerminal();
        });
    }

    const pauseBtn = document.getElementById('lcPauseBtn');
    if (pauseBtn) {
        pauseBtn.addEventListener('click', () => {
            lcPaused = !lcPaused;
            pauseBtn.textContent = lcPaused ? 'Resume' : 'Pause';
            lcSetStatus(lcPaused ? 'Paused' : 'Live (3s)', lcPaused ? 'paused' : '');
            if (!lcPaused) pollLiveConsoleOnce();
        });
    }

    const refreshBtn = document.getElementById('lcRefreshBtn');
    if (refreshBtn) {
        refreshBtn.addEventListener('click', () => pollLiveConsoleOnce());
    }

    const clearBtn = document.getElementById('lcClearBtn');
    if (clearBtn) {
        clearBtn.addEventListener('click', () => {
            lcLogs = [];
            lcSeenSeqs = new Set();
            if (lcGuildId) {
                try { localStorage.removeItem(lcCacheKey(lcGuildId)); } catch (e) {}
            }
            lcRenderTerminal();
        });
    }

    const exportBtn = document.getElementById('lcExportBtn');
    if (exportBtn) {
        exportBtn.addEventListener('click', () => {
            const lines = lcLogs.map(ev => `[${ev.iso || ''}] [${(ev.cat || '').toUpperCase()}] ${ev.title || ''}${ev.detail ? ' — ' + ev.detail : ''}`);
            const blob = new Blob([lines.join('\n')], { type: 'text/plain;charset=utf-8' });
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `friday-live-logs-${lcGuildId || 'server'}.txt`;
            a.click();
            URL.revokeObjectURL(url);
        });
    }

    document.addEventListener('visibilitychange', () => {
        if (document.hidden) {
            if (lcPollTimer) { clearInterval(lcPollTimer); lcPollTimer = null; }
        } else {
            const activeTab = document.querySelector('.nav-item.active');
            if (activeTab && activeTab.dataset.tab === 'liveConsoleSection' && !lcPollTimer) {
                pollLiveConsoleOnce();
                lcPollTimer = setInterval(pollLiveConsoleOnce, 3000);
            }
        }
    });

    // Danger Zone: Leave Server & Delete VM Data modal
    const leaveBtn = document.getElementById('lcLeaveServerBtn');
    const modal = document.getElementById('lcLeaveModal');
    const cancelBtn = document.getElementById('lcLeaveCancelBtn');
    const confirmBtn = document.getElementById('lcLeaveConfirmBtn');
    const pwInput = document.getElementById('lcLeavePassword');
    const errBox = document.getElementById('lcLeaveError');
    const nameEl = document.getElementById('lcLeaveServerName');
    const idEl = document.getElementById('lcLeaveServerId');

    const closeModal = () => {
        if (modal) modal.style.display = 'none';
        if (pwInput) pwInput.value = '';
        if (errBox) { errBox.style.display = 'none'; errBox.textContent = ''; }
    };

    if (leaveBtn && modal) {
        leaveBtn.addEventListener('click', () => {
            const gid = (typeof currentGuildId !== 'undefined' && currentGuildId) ? String(currentGuildId) : '';
            if (!gid) {
                if (typeof showToast === 'function') showToast('Select a server first.', 'error');
                return;
            }
            const gName = (document.getElementById('guildNameDisplay')?.textContent || 'this server').trim();
            if (nameEl) nameEl.textContent = gName;
            if (idEl) idEl.textContent = gid;
            if (errBox) { errBox.style.display = 'none'; errBox.textContent = ''; }
            if (pwInput) pwInput.value = '';
            modal.style.display = 'flex';
            if (pwInput) setTimeout(() => pwInput.focus(), 50);
        });
    }
    if (cancelBtn) cancelBtn.addEventListener('click', closeModal);
    if (modal) {
        modal.addEventListener('click', e => {
            if (e.target === modal) closeModal();
        });
    }
    if (confirmBtn) {
        confirmBtn.addEventListener('click', async () => {
            const gid = (typeof currentGuildId !== 'undefined' && currentGuildId) ? String(currentGuildId) : '';
            const password = pwInput ? pwInput.value : '';
            if (!gid) return;
            if (!password) {
                if (errBox) { errBox.textContent = 'Please enter the confirmation password.'; errBox.style.display = 'block'; }
                return;
            }
            confirmBtn.disabled = true;
            confirmBtn.textContent = 'Removing...';
            try {
                const res = await fetch(`/api/guild/${encodeURIComponent(gid)}/leave-and-purge`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ password })
                });
                const data = await res.json();
                if (!res.ok || !data.success) {
                    if (errBox) { errBox.textContent = data.error || 'Failed to remove server.'; errBox.style.display = 'block'; }
                    return;
                }
                try { localStorage.removeItem(lcCacheKey(gid)); } catch (e) {}
                closeModal();
                stopLiveConsole();
                if (typeof showToast === 'function') {
                    showToast(data.message || 'Friday left the server and wiped its data.', 'success');
                }
                setTimeout(() => window.location.reload(), 900);
            } catch (err) {
                if (errBox) { errBox.textContent = 'Network error. Please retry.'; errBox.style.display = 'block'; }
            } finally {
                confirmBtn.disabled = false;
                confirmBtn.textContent = 'Confirm Leave & Wipe';
            }
        });
    }
    if (pwInput && confirmBtn) {
        pwInput.addEventListener('keydown', e => {
            if (e.key === 'Enter') confirmBtn.click();
            else if (e.key === 'Escape') closeModal();
        });
    }
}

async function pollLiveConsoleOnce() {
    if (lcPaused) return;
    const gid = (typeof currentGuildId !== 'undefined' && currentGuildId) ? String(currentGuildId) : null;
    if (!gid) return;
    if (lcGuildId !== gid) {
        lcGuildId = gid;
        lcLoadCache(gid);
        lcRenderTerminal();
    }
    try {
        const tzOffset = new Date().getTimezoneOffset();
        const res = await fetch(`/api/guild/${encodeURIComponent(gid)}/live-console?since=${lcLastSeq}&tz_offset=${tzOffset}&boot_id=${encodeURIComponent(lcBootId || '')}`);
        if (!res.ok) {
            lcSetStatus(`HTTP ${res.status}`, 'error');
            return;
        }
        const data = await res.json();
        if (!data || !data.success) {
            lcSetStatus('Bot offline', 'error');
            return;
        }
        // Auto-vanish yesterday's cache cleanly at 12:00 AM rollover
        if (data.day_key && lcDayKey && data.day_key !== lcDayKey) {
            lcLogs = [];
            lcSeenSeqs = new Set();
            lcLastSeq = 0;
            try { localStorage.removeItem(lcCacheKey(gid)); } catch (e) {}
        }
        if (data.day_key) lcDayKey = data.day_key;

        // Bot restarted? Reset sequence cursor so zero new events are ever skipped!
        if (data.boot_id && lcBootId && data.boot_id !== lcBootId) {
            lcBootId = data.boot_id;
            lcLastSeq = 0;
        } else if (data.boot_id && !lcBootId) {
            lcBootId = data.boot_id;
        }

        let added = false;
        for (const ev of (data.events || [])) {
            if (!ev || ev.seq == null) continue;
            const eKey = lcEventKey(ev, data.boot_id || lcBootId);
            if (!lcSeenSeqs.has(eKey)) {
                lcSeenSeqs.add(eKey);
                lcLogs.push(ev);
                added = true;
            }
            if (ev.seq > lcLastSeq) lcLastSeq = ev.seq;
        }
        if (typeof data.next_seq === 'number') {
            lcLastSeq = data.next_seq;
        }
        if (lcLogs.length > LC_MAX_CACHED_LOGS) {
            lcLogs = lcLogs.slice(-LC_MAX_CACHED_LOGS);
        }
        if (added) {
            lcSaveCache(gid);
            lcRenderTerminal();
        } else {
            const countEl = document.getElementById('lcLogCount');
            if (countEl) countEl.textContent = `${lcLogs.length} logs cached`;
        }
        lcUpdateKpis(data.live_stats, data.analytics, data.bot_status);
        lcRenderCharts(data.live_stats, data.analytics);
        lcSetStatus('Live (3s)', '');
    } catch (e) {
        lcSetStatus('Disconnected', 'error');
    }
}

async function startLiveConsole() {
    wireLiveConsoleUI();
    await pollLiveConsoleOnce();
    if (lcPollTimer) clearInterval(lcPollTimer);
    lcPollTimer = setInterval(pollLiveConsoleOnce, 3000);
}

function stopLiveConsole() {
    if (lcPollTimer) {
        clearInterval(lcPollTimer);
        lcPollTimer = null;
    }
}



