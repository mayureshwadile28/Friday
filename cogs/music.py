import discord
from discord.ext import commands, tasks
from discord import app_commands
import asyncio
import yt_dlp
import urllib.request
import urllib.parse
import urllib.error
import json
import os
import io
import time
import random
import re
import html
import base64
import colorsys
import math
import warnings
import aiohttp
import shutil
import socket
import ipaddress
import subprocess
import threading
from typing import Optional, Tuple, List, Dict, Any
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance, ImageStat
from database import db
from font_utils import get_unicode_font, clean_display_name
from response_utils import make_box_embed, reply_box

# ─────────────────────────────────────────────────────────────
# Intelligent Autoplay Feature & Mood Classifiers
# ─────────────────────────────────────────────────────────────
AUTOPLAY_MOOD_PATTERNS = {
    "sad": re.compile(r'\b(sad|dard|judai|heartbreak|broken|crying|pain|alone|lonely|emotional|tears|channa mereya|agar tum|adhuri|bekhayali|tum hi ho|let her go|someone like you|all too well|traitor|arcade|drivers license|melancholy|acoustic|duriya|khairiyat)\b', re.IGNORECASE),
    "lofi": re.compile(r'\b(lofi|lo-fi|chill|relax|ambient|sleep|study|aesthetic|slowed|reverb|synthwave|cozy|peaceful|midnight)\b', re.IGNORECASE),
    "romantic": re.compile(r'\b(love|romantic|pyaar|ishq|mohabbat|sanware|humsafar|perfect|golden hour|lover|dandelions|until i found you|pehle bhi main|tum mile|kasam|raataan lambiyan|kesariya)\b', re.IGNORECASE),
    "party": re.compile(r'\b(party|dance|nacho|bhangra|remix|club|club mix|beats|drop|celebration|disco|edm|bass boosted|shaky|tauba tauba)\b', re.IGNORECASE),
    "phonk": re.compile(r'\b(phonk|drift|brazilian phonk|gigachad|workout|gym|rage|montage|speed up|kordhell|dvrst|smoke)\b', re.IGNORECASE),
    "rap": re.compile(r'\b(rap|hip hop|drill|diss|cypher|freestyle|trap|boombap|raftaar|emiway|krishna|mc stan|seedhe maut|krsna)\b', re.IGNORECASE),
    "devotional": re.compile(r'\b(bhajan|aarti|mantra|shree ram|krishna|shiva|hanuman|devotional|chalisa|ram siye ram)\b', re.IGNORECASE)
}

# Native script regular expressions for 100% accurate language detection
HINDI_SCRIPT_RE = re.compile(r'[\u0900-\u097F]')
PUNJABI_SCRIPT_RE = re.compile(r'[\u0A00-\u0A7F]')
KOREAN_SCRIPT_RE = re.compile(r'[\uAC00-\uD7AF]')
JAPANESE_SCRIPT_RE = re.compile(r'[\u3040-\u309F\u30A0-\u30FF\u4E00-\u9FAF]')
CYRILLIC_SCRIPT_RE = re.compile(r'[\u0400-\u04FF]')
ARABIC_SCRIPT_RE = re.compile(r'[\u0600-\u06FF]')

KPOP_ARTISTS_RE = re.compile(
    r'\b(bts|blackpink|twice|stray kids|newjeans|txt|enhypen|seventeen|aespa|le sserafim|exo|red velvet|itzy|ateez|kpop|k-pop)\b',
    re.IGNORECASE
)

JAPANESE_ARTISTS_RE = re.compile(
    r'\b(yoasobi|lisa|ado|kenshi yonezu|anime|jpop|j-pop|vocaloid|radwimps|aimer|milet|eve|official hige dandism)\b',
    re.IGNORECASE
)

PUNJABI_ARTISTS_RE = re.compile(
    r'\b(sidhu moose wala|sidhu moosewala|moose wala|moosewala|karan aujla|shubh|diljit dosanjh|diljit|'
    r'ap dhillon|gurinder gill|amrit maan|b praak|jaani|harrdy sandhu|hardy sandhu|jassi gill|'
    r'chani nattan|arjan dhillon|prem dhillon|jordan sandhu|mankirt aulakh)\b',
    re.IGNORECASE
)

INDIAN_ARTISTS_RE = re.compile(
    r'\b(arijit singh|arijit|atif aslam|atif|shreya ghoshal|shreya|jubin nautiyal|jubin|'
    r'sonu nigam|neha kakkar|darshan raval|vishal mishra|pritam|armaan malik|anuv jain|'
    r'prateek kuhad|b praak|jasleen royal|sachin-jigar|sachin jigar|amit trivedi|'
    r'a\.?r\.?\s*rahman|alka yagnik|kumar sanu|udit narayan|kishore kumar|lata mangeshkar|'
    r'mohammed rafi|badshah|honey singh|yo yo honey singh|guru randhawa|'
    r'ayushmann khurrana|lucky ali|papon|asees kaur|goldie sohel|tulsi kumar|dhvani bhanushali|'
    r'palak muchhal|shilpa rao|monali thakur|neeti mohan|sunidhi chauhan|mohit chauhan|'
    r'tanishk bagchi|mithoon|ankit tiwari|akhil sachdeva|stebin ben)\b',
    re.IGNORECASE
)

INDIAN_LABELS_KEYWORDS_RE = re.compile(
    r'\b(bollywood|t-series|tseries|zee music|zeemusic|yrf|speed records|desi music factory|'
    r'geetmp3|white hill|bhangra|sufi|ghazal|qawwali|coke studio|desi)\b',
    re.IGNORECASE
)

HINDI_ROMAN_WORDS_RE = re.compile(
    r'\b(dil|pyaar|pyar|ishq|mohabbat|muhabbat|tere|teri|tera|tujhe|tujhko|tujhse|'
    r'meri|mera|mere|mujhe|mujhko|mujhse|tum|hum|humko|humein|humse|tumko|tumhe|tumhein|tumse|'
    r'apna|apni|apne|zindagi|rabba|rab|khuda|maula|dhol|chitta|nach|kudi|yaar|duniya|jahaan|'
    r'raataan|raat|raatein|raaten|raatan|intezaar|sajna|dhadkan|aashiqui|ashiqui|bewafa|deewana|dewana|deewani|'
    r'banale|chaleya|kesariya|akhiyaan|akhiyan|naina|naino|nazar|lagi|khairiyat|shayari|shayar|'
    r'gaana|geet|hona|hoga|hogi|honge|hota|hoti|hote|suno|kaho|jaane|jana|sath|saath|tu hi|tum hi|mere bina|'
    r'jeena|marjaani|khwab|sapne|sapna|yaad|yaadein|rooh|sukoon|suroor|chahoon|chahun|chahu|chahunga|chahungi|'
    r'phir|bhi|bhee|kya|kyun|kyu|kaise|kaisa|kaisi|kabhi|kisi|raha|rahi|rahe|gaya|gayi|gaye|aaya|aayi|aaye|'
    r'baat|baatein|ankhein|aankhon|lab|saans|saansen|saansein|pal|din|subah|shaam|haseen|khamosh|khamoshi|'
    r'alvida|kahani|afsaana|gham|gam|dard|tasveer|ibadat|dua|sitam|karam|reham|wafa|wafaa|mulaqat|safar|'
    r'manzil|raasta|rasta|musafir|awara|shiddat|kasam|vaada|wada|channa|mereya|hawayein|baarish|muskurane|'
    r'kamleya|satranga|heeriye|kasoor|baarishein|lehanga|yeh|woh|mausam|barsaat)\b',
    re.IGNORECASE
)

PUNJABI_ROMAN_WORDS_RE = re.compile(
    r'\b(punjabi|jatt|munda|kudi|gabru|pind|soorma|gediyan|veham|mittran|yaar|chitta|soch)\b',
    re.IGNORECASE
)

KNOWN_BOLLYWOOD_ARTISTS = [
    "Arijit Singh", "Atif Aslam", "Shreya Ghoshal", "KK", "Mohit Chauhan",
    "Sonu Nigam", "Jubin Nautiyal", "Darshan Raval", "Vishal Mishra",
    "Armaan Malik", "Anuv Jain", "Prateek Kuhad", "B Praak", "Jasleen Royal",
    "Sachin-Jigar", "Shankar Ehsaan Loy", "Amit Trivedi", "A.R. Rahman",
    "Alka Yagnik", "Kumar Sanu", "Udit Narayan", "Kishore Kumar", "Lata Mangeshkar",
    "Mohammed Rafi", "Diljit Dosanjh", "AP Dhillon", "Sidhu Moosewala",
    "Karan Aujla", "Shubh", "Badshah", "Yo Yo Honey Singh", "Neha Kakkar",
    "Sunidhi Chauhan", "Pritam", "Tanishk Bagchi", "Mithoon", "Ankit Tiwari",
    "Akhil Sachdeva", "Stebin Ben", "King", "Guru Randhawa", "Hardy Sandhu",
    "Ayushmann Khurrana", "Lucky Ali", "Shaan", "Javed Ali", "Papon",
    "Asees Kaur", "Goldie Sohel", "Tulsi Kumar", "Dhvani Bhanushali", "Palak Muchhal",
    "Shilpa Rao", "Monali Thakur", "Neeti Mohan", "Prakriti Kakar", "Sukriti Kakar",
    "Jonita Gandhi", "Parampara Tandon", "Sachet Tandon", "Abhay Jodhpurkar",
    "Raghav Chaitanya", "Zack Knight", "Kailash Kher", "Himesh Reshammiya",
    "Meet Bros", "Vishal-Shekhar", "Manan Bhardwaj", "Adnan Sami"
]


# Pure-Python zero-dependency DES tables for JioSaavn CDN URL decryption
_DES_IP = [
    58, 50, 42, 34, 26, 18, 10, 2, 60, 52, 44, 36, 28, 20, 12, 4,
    62, 54, 46, 38, 30, 22, 14, 6, 64, 56, 48, 40, 32, 24, 16, 8,
    57, 49, 41, 33, 25, 17, 9, 1, 59, 51, 43, 35, 27, 19, 11, 3,
    61, 53, 45, 37, 29, 21, 13, 5, 63, 55, 47, 39, 31, 23, 15, 7
]
_DES_FP = [
    40, 8, 48, 16, 56, 24, 64, 32, 39, 7, 47, 15, 55, 23, 63, 31,
    38, 6, 46, 14, 54, 22, 62, 30, 37, 5, 45, 13, 53, 21, 61, 29,
    36, 4, 44, 12, 52, 20, 60, 28, 35, 3, 43, 11, 51, 19, 59, 27,
    34, 2, 42, 10, 50, 18, 58, 26, 33, 1, 41, 9, 49, 17, 57, 25
]
_DES_E = [
    32, 1, 2, 3, 4, 5, 4, 5, 6, 7, 8, 9,
    8, 9, 10, 11, 12, 13, 12, 13, 14, 15, 16, 17,
    16, 17, 18, 19, 20, 21, 20, 21, 22, 23, 24, 25,
    24, 25, 26, 27, 28, 29, 28, 29, 30, 31, 32, 1
]
_DES_P = [
    16, 7, 20, 21, 29, 12, 28, 17, 1, 15, 23, 26, 5, 18, 31, 10,
    2, 8, 24, 14, 32, 27, 3, 9, 19, 13, 30, 6, 22, 11, 4, 25
]
_DES_S = [
    [
        14, 4, 13, 1, 2, 15, 11, 8, 3, 10, 6, 12, 5, 9, 0, 7,
        0, 15, 7, 4, 14, 2, 13, 1, 10, 6, 12, 11, 9, 5, 3, 8,
        4, 1, 14, 8, 13, 6, 2, 11, 15, 12, 9, 7, 3, 10, 5, 0,
        15, 12, 8, 2, 4, 9, 1, 7, 5, 11, 3, 14, 10, 0, 6, 13
    ],
    [
        15, 1, 8, 14, 6, 11, 3, 4, 9, 7, 2, 13, 12, 0, 5, 10,
        3, 13, 4, 7, 15, 2, 8, 14, 12, 0, 1, 10, 6, 9, 11, 5,
        0, 14, 7, 11, 10, 4, 13, 1, 5, 8, 12, 6, 9, 3, 2, 15,
        13, 8, 10, 1, 3, 15, 4, 2, 11, 6, 7, 12, 0, 5, 14, 9
    ],
    [
        10, 0, 9, 14, 6, 3, 15, 5, 1, 13, 12, 7, 11, 4, 2, 8,
        13, 7, 0, 9, 3, 4, 6, 10, 2, 8, 5, 14, 12, 11, 15, 1,
        13, 6, 4, 9, 8, 15, 3, 0, 11, 1, 2, 12, 5, 10, 14, 7,
        1, 10, 13, 0, 6, 9, 8, 7, 4, 15, 14, 3, 11, 5, 2, 12
    ],
    [
        7, 13, 14, 3, 0, 6, 9, 10, 1, 2, 8, 5, 11, 12, 4, 15,
        13, 8, 11, 5, 6, 15, 0, 3, 4, 7, 2, 12, 1, 10, 14, 9,
        10, 6, 9, 0, 12, 11, 7, 13, 15, 1, 3, 14, 5, 2, 8, 4,
        3, 15, 0, 6, 10, 1, 13, 8, 9, 4, 5, 11, 12, 7, 2, 14
    ],
    [
        2, 12, 4, 1, 7, 10, 11, 6, 8, 5, 3, 15, 13, 0, 14, 9,
        14, 11, 2, 12, 4, 7, 13, 1, 5, 0, 15, 10, 3, 9, 8, 6,
        4, 2, 1, 11, 10, 13, 7, 8, 15, 9, 12, 5, 6, 3, 0, 14,
        11, 8, 12, 7, 1, 14, 2, 13, 6, 15, 0, 9, 10, 4, 5, 3
    ],
    [
        12, 1, 10, 15, 9, 2, 6, 8, 0, 13, 3, 4, 14, 7, 5, 11,
        10, 15, 4, 2, 7, 12, 9, 5, 6, 1, 13, 14, 0, 11, 3, 8,
        9, 14, 15, 5, 2, 8, 12, 3, 7, 0, 4, 10, 1, 13, 11, 6,
        4, 3, 2, 12, 9, 5, 15, 10, 11, 14, 1, 7, 6, 0, 8, 13
    ],
    [
        4, 11, 2, 14, 15, 0, 8, 13, 3, 12, 9, 7, 5, 10, 6, 1,
        13, 0, 11, 7, 4, 9, 1, 10, 14, 3, 5, 12, 2, 15, 8, 6,
        1, 4, 11, 13, 12, 3, 7, 14, 10, 15, 6, 8, 0, 5, 9, 2,
        6, 11, 13, 8, 1, 4, 10, 7, 9, 5, 0, 15, 14, 2, 3, 12
    ],
    [
        13, 2, 8, 4, 6, 15, 11, 1, 10, 9, 3, 14, 5, 0, 12, 7,
        1, 15, 13, 8, 10, 3, 7, 4, 12, 5, 6, 11, 0, 14, 9, 2,
        7, 11, 4, 1, 9, 12, 14, 2, 0, 6, 10, 13, 15, 3, 5, 8,
        2, 1, 14, 7, 4, 10, 8, 13, 15, 12, 9, 0, 3, 5, 6, 11
    ]
]
_DES_PC1 = [
    57, 49, 41, 33, 25, 17, 9, 1, 58, 50, 42, 34, 26, 18,
    10, 2, 59, 51, 43, 35, 27, 19, 11, 3, 60, 52, 44, 36,
    63, 55, 47, 39, 31, 23, 15, 7, 62, 54, 46, 38, 30, 22,
    14, 6, 61, 53, 45, 37, 29, 21, 13, 5, 28, 20, 12, 4
]
_DES_PC2 = [
    14, 17, 11, 24, 1, 5, 3, 28, 15, 6, 21, 10,
    23, 19, 12, 4, 26, 8, 16, 7, 27, 20, 13, 2,
    41, 52, 31, 37, 47, 55, 30, 40, 51, 45, 33, 48,
    44, 49, 39, 56, 34, 53, 46, 42, 50, 36, 29, 32
]
_DES_SHIFTS = [1, 1, 2, 2, 2, 2, 2, 2, 1, 2, 2, 2, 2, 2, 2, 1]

def _des_permute(block, table):
    return [block[x - 1] for x in table]

def _des_bytes_to_bits(data):
    bits = []
    for b in data:
        for i in range(7, -1, -1):
            bits.append((b >> i) & 1)
    return bits

def _des_bits_to_bytes(bits):
    b = bytearray()
    for i in range(0, len(bits), 8):
        byte = 0
        for bit in bits[i:i+8]:
            byte = (byte << 1) | bit
        b.append(byte)
    return bytes(b)

def _des_key_schedule(key_bytes):
    bits = _des_bytes_to_bits(key_bytes)
    perm = _des_permute(bits, _DES_PC1)
    C = perm[:28]
    D = perm[28:]
    subkeys = []
    for s in _DES_SHIFTS:
        C = C[s:] + C[:s]
        D = D[s:] + D[:s]
        subkeys.append(_des_permute(C + D, _DES_PC2))
    return subkeys

def _des_block_decrypt(block_bytes, subkeys):
    bits = _des_permute(_des_bytes_to_bits(block_bytes), _DES_IP)
    L, R = bits[:32], bits[32:]
    for K in reversed(subkeys):
        ER = _des_permute(R, _DES_E)
        xor_res = [a ^ b for a, b in zip(ER, K)]
        sbox_out = []
        for i in range(8):
            chunk = xor_res[i*6:(i+1)*6]
            row = (chunk[0] << 1) | chunk[5]
            col = (chunk[1] << 3) | (chunk[2] << 2) | (chunk[3] << 1) | chunk[4]
            val = _DES_S[i][row * 16 + col]
            for bit_pos in (3, 2, 1, 0):
                sbox_out.append((val >> bit_pos) & 1)
        f_res = _des_permute(sbox_out, _DES_P)
        L, R = R, [a ^ b for a, b in zip(L, f_res)]
    return _des_bits_to_bytes(_des_permute(R + L, _DES_FP))

def decrypt_saavn_url(encrypted_url: str, allow_320: bool = True) -> str:
    """Zero-dependency pure-Python DES-ECB decryptor for JioSaavn 320kbps Akamai CDN streaming URLs."""
    try:
        try:
            from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
            key = b"38346591" * 3
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                cipher = Cipher(algorithms.TripleDES(key), modes.ECB())
                decryptor = cipher.decryptor()
                raw = decryptor.update(base64.b64decode(encrypted_url)) + decryptor.finalize()
            pad = raw[-1]
            decrypted = raw[:-pad].decode('utf-8')
            target_suffix = '_320.mp4' if allow_320 else '_160.mp4'
            return decrypted.replace('_96.mp4', target_suffix).replace('_160.mp4', target_suffix)
        except ImportError:
            pass

        data = base64.b64decode(encrypted_url.strip())
        subkeys = _des_key_schedule(b"38346591")
        decrypted = bytearray()
        for i in range(0, len(data), 8):
            block = data[i:i+8]
            decrypted.extend(_des_block_decrypt(block, subkeys))
        pad = decrypted[-1]
        if pad < 8:
            decrypted = decrypted[:-pad]
        url = decrypted.decode('utf-8')
        target_suffix = '_320.mp4' if allow_320 else '_160.mp4'
        return url.replace('_96.mp4', target_suffix).replace('_160.mp4', target_suffix)
    except Exception as e:
        print(f"[Music] Saavn decrypt error: {e}")
        return None


MAX_QUEUE_SIZE = 200
MAX_QUERY_LENGTH = 400
_SOXR_AVAILABLE_CACHE: Optional[bool] = None


def _ffmpeg_has_soxr() -> bool:
    """Detect libsoxr support once so Studio Master never breaks on minimal FFmpeg builds."""
    global _SOXR_AVAILABLE_CACHE
    if _SOXR_AVAILABLE_CACHE is not None:
        return _SOXR_AVAILABLE_CACHE
    try:
        ff = shutil.which("ffmpeg")
        if not ff:
            _SOXR_AVAILABLE_CACHE = False
            return False
        res = subprocess.run([ff, "-hide_banner", "-filters"], capture_output=True, text=True, timeout=3)
        _SOXR_AVAILABLE_CACHE = ("soxr" in (res.stdout or "") or "soxr" in (res.stderr or ""))
    except Exception:
        _SOXR_AVAILABLE_CACHE = False
    return _SOXR_AVAILABLE_CACHE


def is_safe_public_url(raw_url: str) -> Tuple[bool, str]:
    """Reject non-HTTP(S) schemes, FFmpeg flag injection, and loopback/private/metadata SSRF targets."""
    if not raw_url or not isinstance(raw_url, str):
        return False, "Empty stream URL."
    u = raw_url.strip()
    if u.startswith("-"):
        return False, "Invalid URL format."
    try:
        parsed = urllib.parse.urlparse(u)
    except Exception:
        return False, "Malformed URL."
    if parsed.scheme.lower() not in ("http", "https"):
        return False, "Only http/https audio URLs are permitted."
    host = (parsed.hostname or "").strip().lower()
    if not host:
        return False, "URL missing host."
    if host in ("localhost", "ip6-localhost", "metadata.google.internal") or host.endswith((".local", ".internal", ".localhost")):
        return False, "Local or internal network addresses are blocked."
    try:
        infos = socket.getaddrinfo(host, parsed.port or (443 if parsed.scheme == "https" else 80), type=socket.SOCK_STREAM)
        for info in infos:
            ip_str = info[4][0].split("%")[0]
            ip_obj = ipaddress.ip_address(ip_str)
            if ip_obj.is_private or ip_obj.is_loopback or ip_obj.is_link_local or ip_obj.is_reserved or ip_obj.is_multicast or ip_obj.is_unspecified:
                return False, "Private, loopback, or metadata IP targets are blocked."
    except socket.gaierror:
        return False, "Could not resolve host address."
    except Exception as e:
        return False, f"Invalid host address: {e}"
    return True, ""


def get_cookie_file():
    """Dynamically locate cookies.txt in bot root, cogs directory, or working directory."""
    candidates = [
        os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "cookies.txt"),
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "cookies.txt"),
        os.path.join(os.getcwd(), "cookies.txt")
    ]
    for c in candidates:
        if os.path.isfile(c) and os.path.getsize(c) > 0:
            return c
    return None

COOKIE_FILE = get_cookie_file()
HAS_COOKIES = bool(COOKIE_FILE)

DEFAULT_HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8',
    'Accept-Language': 'en-US,en;q=0.9',
    'Sec-Fetch-Mode': 'navigate',
}

YDL_OPTIONS = {
    'format': 'bestaudio[acodec=opus][abr>=110]/bestaudio[abr>=128]/bestaudio[ext=m4a]/bestaudio/best',
    'noplaylist': True,
    'quiet': True,
    'no_warnings': True,
    'default_search': 'ytsearch1',
    'geo_bypass': True,
    'http_headers': DEFAULT_HEADERS,
}

def is_spotify_url(raw_url: str) -> bool:
    """Strict hostname-based Spotify URL check (blocks attacker.com/?spotify.link=1 SSRF bypass)."""
    if not raw_url or not isinstance(raw_url, str):
        return False
    u = raw_url.strip()
    if not u.startswith(("http://", "https://")):
        u = f"https://{u}"
    try:
        host = (urllib.parse.urlparse(u).hostname or "").strip().lower()
    except Exception:
        return False
    return host in ("open.spotify.com", "play.spotify.com", "spotify.com", "spotify.link", "spoti.fi") or host.endswith(".spotify.com")


async def is_safe_public_url_async(raw_url: str) -> Tuple[bool, str]:
    """Non-blocking SSRF check (runs socket.getaddrinfo in a worker thread)."""
    return await asyncio.to_thread(is_safe_public_url, raw_url)


def resolve_spotify_url(url: str) -> Optional[dict]:
    """Robust zero-dependency Spotify resolver for tracks, albums, playlists, and shortlinks."""
    clean_url = url.strip()
    if not clean_url.startswith(("http://", "https://")):
        clean_url = f"https://{clean_url}"
    if not is_spotify_url(clean_url):
        return None
    ok_u, _ = is_safe_public_url(clean_url)
    if not ok_u:
        return None

    try:
        short_host = (urllib.parse.urlparse(clean_url).hostname or "").strip().lower()
    except Exception:
        short_host = ""
    if short_host in ("spotify.link", "spoti.fi"):
        try:
            class _SafeNoRedirect(urllib.request.HTTPRedirectHandler):
                def redirect_request(self, req, fp, code, msg, headers, newurl):
                    return None
            opener = urllib.request.build_opener(_SafeNoRedirect)
            cur_u = clean_url
            expanded = None
            for _ in range(4):
                ok_h, _ = is_safe_public_url(cur_u)
                if not ok_h:
                    return None
                req = urllib.request.Request(cur_u, headers=DEFAULT_HEADERS)
                try:
                    with opener.open(req, timeout=5) as resp:
                        expanded = resp.geturl()
                        break
                except urllib.error.HTTPError as he:
                    if he.code in (301, 302, 303, 307, 308):
                        loc = he.headers.get("Location")
                        if not loc:
                            return None
                        cur_u = urllib.parse.urljoin(cur_u, loc)
                        expanded = cur_u
                        continue
                    return None
            if expanded and is_spotify_url(expanded) and is_safe_public_url(expanded)[0]:
                clean_url = expanded
            else:
                return None
        except Exception as e:
            print(f"[Music] Spotify shortlink expansion error: {e}")
            return None

    m = re.search(r'spotify\.com/(?:intl-[a-z]+/)?(track|playlist|album)/([a-zA-Z0-9]+)', clean_url)
    if not m:
        return None

    item_type, item_id = m.group(1), m.group(2)
    embed_url = f"https://open.spotify.com/embed/{item_type}/{item_id}"
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.9'
    }

    try:
        req = urllib.request.Request(embed_url, headers=headers)
        with urllib.request.urlopen(req, timeout=6) as r:
            content = r.read().decode('utf-8', errors='ignore')
            nd = re.search(r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', content)
            if nd:
                data = json.loads(nd.group(1))
                pp = data.get('props', {}).get('pageProps', {})
                state = pp.get('state', {}).get('data', {}).get('entity', {})

                if item_type == 'track':
                    title = state.get('name') or pp.get('title')
                    artists = [a.get('name') for a in state.get('artists', []) if a.get('name')]
                    artist_str = " ".join(artists) if artists else ""
                    if title and artist_str and artist_str.lower() not in title.lower():
                        search_query = f"{title} {artist_str}".strip()
                    else:
                        search_query = (title or "").strip()
                    return {
                        'type': 'track',
                        'title': title,
                        'artist': artist_str,
                        'search_query': search_query
                    }
                elif item_type in ('playlist', 'album'):
                    container_title = state.get('name') or pp.get('title') or f"Spotify {item_type.title()}"
                    track_list = state.get('trackList', [])
                    resolved_tracks = []
                    for t in track_list:
                        t_name = t.get('title')
                        if not t_name:
                            continue
                        sub = t.get('subtitle', '')
                        q = f"{t_name} {sub}".strip() if (sub and sub.lower() not in t_name.lower()) else t_name
                        resolved_tracks.append({
                            'title': t_name,
                            'artist': sub,
                            'search_query': q,
                            'duration': t.get('duration', 0) // 1000 if t.get('duration') else 0
                        })
                    return {
                        'type': item_type,
                        'title': container_title,
                        'tracks': resolved_tracks
                    }
    except Exception as e:
        print(f"[Music] Spotify embed scraping note: {e}")

    try:
        clean_target = clean_url.split('?')[0]
        oe = f"https://open.spotify.com/oembed?url={urllib.parse.quote(clean_target)}"
        req = urllib.request.Request(oe, headers=headers)
        with urllib.request.urlopen(req, timeout=5) as r:
            raw = json.loads(r.read().decode())
            title = raw.get('title', '')
            if title:
                return {
                    'type': item_type,
                    'title': title,
                    'artist': '',
                    'search_query': title
                }
    except Exception as oe_e:
        print(f"[Music] Spotify oEmbed fallback error: {oe_e}")

    return None


# Studio Audiophile DSP & Equalization Profiles (Zero-Crackle Loud 48kHz Engine)
AUDIO_FILTERS = {
    "studio": {
        "name": "Studio Master (Pure 48kHz High-Fidelity)",
        "emoji": "🎧",
        "description": "Crisp low-CPU 48kHz stereo audio (zero unnecessary DSP overhead)",
        "base_gain": 1.0,
        "af": ""
    },
    "bassboost": {
        "name": "Bass Boost",
        "emoji": "🔊",
        "description": "Deep sub-bass punch with anti-clipping headroom",
        "base_gain": 1.05,
        "af": "equalizer=f=60:width_type=h:width=60:g=4.5,equalizer=f=120:width_type=h:width=80:g=2.5"
    },
    "vocal": {
        "name": "Vocal / Acoustic",
        "emoji": "🎙️",
        "description": "Enhanced vocal presence and instrument clarity",
        "base_gain": 1.25,
        "af": "equalizer=f=3000:width_type=o:width=2.0:g=2.0"
    },
    "nightcore": {
        "name": "Nightcore",
        "emoji": "🌙",
        "description": "High-energy speedup (1.25x tempo + higher pitch)",
        "base_gain": 1.2,
        "af": "aresample=48000,asetrate=48000*1.25,aresample=48000"
    },
    "lofi": {
        "name": "Lo-Fi / Warm Chill",
        "emoji": "☕",
        "description": "Warm vintage analog low-pass filter",
        "base_gain": 1.25,
        "af": "lowpass=f=3200,equalizer=f=100:width_type=o:width=1.0:g=2.5"
    },
    "treble": {
        "name": "Treble Boost",
        "emoji": "⚡",
        "description": "Crisp high-frequency clarity and vocal sparkle",
        "base_gain": 1.05,
        "af": "equalizer=f=8000:width_type=h:width=1000:g=4.5,equalizer=f=14000:width_type=h:width=2000:g=3.5"
    },
    "8d": {
        "name": "8D Surround",
        "emoji": "🌐",
        "description": "Rotating spatial binaural 8D surround sound",
        "base_gain": 1.25,
        "af": "apulsator=hz=0.125:amount=1"
    },
    "flat": {
        "name": "Flat / Pure Raw",
        "emoji": "🎚️",
        "description": "Untouched original source stream (48kHz stereo)",
        "base_gain": 1.0,
        "af": ""
    }
}
EQ_CYCLE = ["studio", "bassboost", "vocal", "nightcore", "lofi", "treble", "8d", "flat"]

_LOWPRIO_RUNTIME_CACHE: Dict[str, str] = {}
_YT_STREAM_CACHE: Dict[str, Tuple[float, dict]] = {}
_YT_STREAM_CACHE_TTL = 1200.0  # 20 min (YouTube CDN URLs typically live ~6h)
_YT_STREAM_CACHE_MAX = 200


def _get_lowprio_js_path(rt_name: str, rt_path: str) -> str:
    """
    On Linux VMs (e.g. single-core GCP e2-micro), yt-dlp's Deno JS solver spikes CPU to ~100%
    for several seconds. Wrapping it in `nice -n 19` (+ idle ionice) guarantees the kernel
    always preempts Deno immediately so active ffmpeg/AudioPlayer 20ms frames never stutter!
    """
    if os.name != "posix" or not rt_path:
        return rt_path
    cached = _LOWPRIO_RUNTIME_CACHE.get(rt_path)
    if cached and os.path.exists(cached):
        return cached
    if not shutil.which("nice"):
        return rt_path
    try:
        import shlex
        import tempfile
        safe_name = re.sub(r"[^a-zA-Z0-9_]", "", rt_name) or "jsrt"
        wrapper_path = os.path.join(tempfile.gettempdir(), f"friday_lowprio_v4_{safe_name}.sh")
        quoted = shlex.quote(rt_path)
        nl = chr(10)
        lines = ["#!/bin/sh"]
        if rt_name == "deno":
            # Keep V8 heap tight on 1 GB VMs (avoid --single-threaded which doubled RSS to 310 MB!)
            lines.append('export DENO_V8_FLAGS="--max-old-space-size=96"')
        lines.extend([
            'CMD=""',
            'if command -v timeout >/dev/null 2>&1; then',
            '    CMD="timeout -k 3 25"',
            "fi",
            'if command -v taskset >/dev/null 2>&1 && [ "$(nproc 2>/dev/null || echo 1)" -ge 2 ]; then',
            '    CMD="$CMD taskset -c 0"',
            "fi",
            'if command -v nice >/dev/null 2>&1; then',
            '    CMD="$CMD nice -n 19"',
            "fi",
            'if command -v ionice >/dev/null 2>&1; then',
            '    CMD="$CMD ionice -c3"',
            "fi",
            f'exec $CMD {quoted} "$@"',
            "",
        ])
        script = nl.join(lines)
        with open(wrapper_path, "w", encoding="utf-8", newline=nl) as f:
            f.write(script)
        os.chmod(wrapper_path, 0o755)
        _LOWPRIO_RUNTIME_CACHE[rt_path] = wrapper_path
        return wrapper_path
    except Exception:
        return rt_path


def _extract_yt_vid_id(url_or_id: str) -> Optional[str]:
    if not url_or_id:
        return None
    m = re.search(r'(?:v=|youtu\.be/|shorts/|embed/)([A-Za-z0-9_-]{11})', url_or_id)
    return m.group(1) if m else None


def _get_cached_yt_stream(key: str) -> Optional[dict]:
    if not key:
        return None
    entry = _YT_STREAM_CACHE.get(key)
    if not entry:
        return None
    ts, data = entry
    if time.time() - ts > _YT_STREAM_CACHE_TTL:
        _YT_STREAM_CACHE.pop(key, None)
        return None
    return dict(data)


def _set_cached_yt_stream(key: str, data: dict):
    if not key or not data or not data.get("url"):
        return
    if len(_YT_STREAM_CACHE) >= _YT_STREAM_CACHE_MAX:
        # Evict oldest entry
        oldest_k = min(_YT_STREAM_CACHE.items(), key=lambda kv: kv[1][0])[0]
        _YT_STREAM_CACHE.pop(oldest_k, None)
    _YT_STREAM_CACHE[key] = (time.time(), dict(data))


def _is_direct_opus_url(stream_url: str) -> bool:
    """True when URL is a direct Opus stream safe for zero-decode FFmpegOpusAudio(codec='copy')."""
    if not stream_url:
        return False
    u_low = stream_url.lower()
    if ".m3u8" in u_low or "manifest.googlevideo.com" in u_low or "/hls" in u_low:
        return False
    # YouTube WebM/Opus audio-only itags (249=50k, 250=70k, 251=160k)
    if re.search(r'[?&]itag=(?:249|250|251)(?:&|$)', u_low):
        return True
    path_only = u_low.split("?", 1)[0]
    if path_only.endswith((".opus", ".ogg", ".oga")):
        return True
    return False


def get_ffmpeg_options(filter_key="studio", seek_seconds=0, stream_url: str = "", extra_gain: float = 1.0):
    """Builds fast-start, zero-crackle 48kHz FFmpeg options without async=1 2x speed-bursts."""
    before_parts = []
    if seek_seconds > 0:
        # Put -ss before -i with modest probing so remote seeks stay fast without losing container headers
        before_parts.append(f'-ss {int(seek_seconds)} -probesize 131072 -analyzeduration 500000')
    else:
        before_parts.append('-probesize 32768 -analyzeduration 0')
    u_low = (stream_url or "").lower()
    is_hls = (".m3u8" in u_low) or ("manifest.googlevideo.com" in u_low) or ("/hls" in u_low)
    if is_hls:
        before_parts.append('-reconnect 1 -reconnect_delay_max 5 -nostdin')
    else:
        before_parts.append('-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5 -nostdin')
    before = ' '.join(before_parts)

    preset = AUDIO_FILTERS.get(filter_key, AUDIO_FILTERS["studio"])
    base_af = preset.get("af", "")
    base_gain = float(preset.get("base_gain", 1.0) or 1.0)
    safe_extra = max(1.0, min(2.0, float(extra_gain or 1.0)))
    total_gain = round(base_gain * safe_extra, 2)

    af_parts = []
    if base_af:
        af_parts.append(base_af)
    if total_gain != 1.0 or base_af:
        if total_gain != 1.0:
            af_parts.append(f"volume={total_gain:.2f}")
        af_parts.append("alimiter=limit=0.95:attack=5:release=50:level=disabled")

    # discord.FFmpegPCMAudio already supplies -f s16le -ar 48000 -ac 2
    # -threads 1 prevents FFmpeg from spinning multiple decoder/filter threads on small VMs
    if af_parts:
        options = f"-vn -sn -dn -threads 1 -af {','.join(af_parts)}"
    else:
        options = "-vn -sn -dn -threads 1"
    return {'before_options': before, 'options': options}

FFMPEG_OPTIONS = get_ffmpeg_options("studio")


class Song:
    def __init__(self, title, url, duration, requester, thumbnail=None, webpage_url=None, is_autoplay=False, uploader=""):
        self.title = title
        self.url = url
        self.webpage_url = webpage_url or url
        self.duration = duration
        self.requester = requester
        self.thumbnail = thumbnail
        self.is_autoplay = is_autoplay
        self.uploader = uploader or ""


class _FastPCMVolumeTransformer(discord.PCMVolumeTransformer):
    """Skips Python audioop.mul on every 20ms frame when volume is 1.0 (cuts Python CPU)."""
    def read(self) -> bytes:
        ret = self.original.read()
        if not ret or abs(self._volume - 1.0) < 0.005:
            return ret
        return discord.player.audioop.mul(ret, 2, min(self._volume, 2.0))


class _PrimedAudioSource(discord.AudioSource):
    """Wraps a PCM or Opus AudioSource with a pre-verified first packet so swaps never go silent."""
    def __init__(self, inner: discord.AudioSource, first_chunk: bytes):
        self._inner = inner
        self._first_chunk: Optional[bytes] = first_chunk

    @property
    def volume(self) -> float:
        return getattr(self._inner, "volume", 1.0)

    @volume.setter
    def volume(self, value: float) -> None:
        if not self._inner.is_opus() and hasattr(self._inner, "volume"):
            self._inner.volume = value

    def is_opus(self) -> bool:
        return self._inner.is_opus()

    def read(self) -> bytes:
        if self._first_chunk is not None:
            chunk = self._first_chunk
            self._first_chunk = None
            return chunk
        return self._inner.read()

    def cleanup(self) -> None:
        self._first_chunk = None
        self._inner.cleanup()


def resolve_user_playlist_name(user_pls: dict, query: str) -> Optional[str]:
    """Resolve a user's playlist name exactly or case-insensitively."""
    if not user_pls or not query:
        return None
    q = query.strip()
    if q in user_pls:
        return q
    q_low = q.lower()
    for k in user_pls.keys():
        if k.lower() == q_low:
            return k
    return None


def add_song_to_playlist(uid: str, playlist_name: str, song: Song) -> tuple[str, int, str]:
    """Save a track to the user's playlist and remember it as their active quick-save playlist."""
    user_pls = db.playlists.setdefault(uid, {})
    canonical = resolve_user_playlist_name(user_pls, playlist_name) or playlist_name.strip()[:40] or "Favorites"
    pl_tracks = user_pls.setdefault(canonical, [])

    db.active_playlists[uid] = canonical
    if any(item.get("url") == song.webpage_url for item in pl_tracks):
        db.save_data()
        return ("duplicate", len(pl_tracks), canonical)
    if len(pl_tracks) >= 150:
        return ("full", len(pl_tracks), canonical)

    pl_tracks.append({
        "title": song.title,
        "url": song.webpage_url,
        "duration": song.duration
    })
    db.save_data()
    return ("added", len(pl_tracks), canonical)


class SaveToPlaylistModal(discord.ui.Modal, title="Name Your Playlist"):
    playlist_name = discord.ui.TextInput(
        label="Playlist Name",
        placeholder="e.g. Chill Vibes, Favorites, Gym, Late Night",
        default="",
        min_length=1,
        max_length=40,
        required=True
    )

    def __init__(self, cog, song: Song):
        super().__init__()
        self.cog = cog
        self.song = song

    async def on_submit(self, interaction: discord.Interaction):
        try:
            name = self.playlist_name.value.strip()[:40]
            if not name:
                return await interaction.response.send_message("◈ Please provide a valid playlist name.", ephemeral=True)
            uid = str(interaction.user.id)
            status, total, canonical = add_song_to_playlist(uid, name, self.song)

            if status == "full":
                return await interaction.response.send_message(
                    f"◈ Playlist **{canonical}** is at maximum capacity (150 tracks).",
                    ephemeral=True
                )
            if status == "duplicate":
                return await interaction.response.send_message(
                    f"◈ **[{self.song.title}]({self.song.webpage_url})** is already in **{canonical}** (`{total}` tracks).",
                    ephemeral=True
                )

            embed = make_box_embed(
                title="Playlist Created & Track Saved",
                description=(
                    f"Saved **[{self.song.title}]({self.song.webpage_url})** into **{canonical}** (`{total}` tracks).\n"
                    f"Next time you click **Save to Playlist**, songs will auto-save directly to **{canonical}**!\n"
                    f"*Play it anytime using `/playlist play`.*"
                ),
                status="success"
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
        except Exception as e:
            print(f"[Playlist Modal Error] {e}")
            try:
                if not interaction.response.is_done():
                    await interaction.response.send_message("◈ An error occurred saving to playlist.", ephemeral=True)
            except Exception:
                pass


class PlaylistSwitchView(discord.ui.View):
    """Ephemeral helper shown on auto-save so the user can switch active playlists or create a new one."""
    def __init__(self, cog, uid: str, user_pls: dict, active_name: str, song: Song):
        super().__init__(timeout=180)
        self.cog = cog
        self.uid = uid
        self.song = song

        opts = []
        for p_name, tracks in list(user_pls.items())[:25]:
            prefix = "◈ " if p_name == active_name else ""
            opts.append(discord.SelectOption(
                label=f"{prefix}{p_name}"[:100],
                value=p_name[:100],
                description=f"{len(tracks)} tracks" + (" (Auto-save target)" if p_name == active_name else ""),
                default=(p_name == active_name)
            ))
        if opts:
            sel = discord.ui.Select(
                placeholder="Switch auto-save playlist...",
                options=opts,
                row=0
            )
            sel.callback = self._on_switch
            self.add_item(sel)

    async def _on_switch(self, interaction: discord.Interaction):
        chosen = interaction.data["values"][0]
        status, total, canonical = add_song_to_playlist(self.uid, chosen, self.song)
        if status == "full":
            msg = f"◈ Switched active playlist to **{canonical}**, but it is full (150 tracks)."
        elif status == "duplicate":
            msg = f"◈ Active playlist switched to **{canonical}** (`{total}` tracks). **[{self.song.title}]({self.song.webpage_url})** is already in it."
        else:
            msg = f"◈ Switched active playlist to **{canonical}** and saved **[{self.song.title}]({self.song.webpage_url})** (`{total}` tracks)!"
        await interaction.response.edit_message(
            embed=make_box_embed(title="Active Playlist Updated", description=msg, status="success"),
            view=PlaylistSwitchView(self.cog, self.uid, db.playlists.get(self.uid, {}), canonical, self.song)
        )

    @discord.ui.button(label="＋ New Playlist", style=discord.ButtonStyle.secondary, row=1)
    async def new_pl_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(SaveToPlaylistModal(self.cog, self.song))


def resolve_music_card_background(bg_path: Optional[str]) -> Optional[str]:
    """Robustly resolve custom music wallpaper path across local machine and Linux VM."""
    if not bg_path or not isinstance(bg_path, str):
        return None
    if os.path.exists(bg_path):
        return bg_path
    base = os.path.basename(bg_path)
    cand1 = os.path.join(os.getcwd(), "dashboard", "static", "uploads", "rank_backgrounds", base)
    if os.path.exists(cand1):
        return cand1
    cand2 = os.path.join(os.path.dirname(__file__), "..", "dashboard", "static", "uploads", "rank_backgrounds", base)
    if os.path.exists(cand2):
        return os.path.abspath(cand2)
    return None


class MusicControlView(discord.ui.View):
    """
    Compact 3-Row Studio Music Controller View.
    Row 0: Shuffle, Pause/Resume, Skip, Loop, Stop (5 core playback controls)
    Row 1: Vol -, Vol +, Queue, Like, Autoplay (5 audio & library controls)
    Row 2: Mastering EQ & Save to Playlist Select Menu
    Automatically binds uploaded SVG-style Application Emojis (m_*) if present,
    falling back to crisp monochrome symbols.
    """
    def __init__(self, cog=None, guild_id: int = None):
        super().__init__(timeout=None)
        self.cog = cog
        self.guild_id = guild_id

        # Apply Application Emojis (m_*) if fetched, otherwise use monochrome glyph labels (no emoji slot)
        icon_map = {
            "music_shuffle": ("m_shuffle", "Shuffle", "⇄ Shuffle"),
            "music_pause_resume": ("m_pause", "Pause", "❚❚ Pause"),
            "music_skip": ("m_skip", "Skip", "» Skip"),
            "music_loop": ("m_loop", "Loop", "↻ Loop"),
            "music_stop": ("m_stop", "Stop", "■ Stop"),
            "music_vol_down": ("m_voldown", "Vol -", "− Vol"),
            "music_vol_up": ("m_volup", "Vol +", "+ Vol"),
            "music_queue": ("m_queue", "Queue", "≡ Queue"),
            "music_like": ("m_like", "Like", "♡ Like"),
            "music_autoplay": ("m_autoplay", "Autoplay", "∞ Auto"),
            "music_save_playlist": ("m_save", "Save to Playlist", "＋ Save to Playlist"),
        }
        is_paused = False
        is_loop = False
        is_autoplay = False
        if cog and guild_id:
            try:
                state = cog.get_state(guild_id)
                is_loop = bool(state.get("loop", False))
                is_autoplay = bool(state.get("autoplay", False))
                is_paused = state.get("paused_at") is not None
                guild_obj = cog.bot.get_guild(guild_id) if cog.bot else None
                vc = guild_obj.voice_client if guild_obj else None
                if vc and vc.is_paused():
                    is_paused = True
            except Exception:
                pass

        for child in self.children:
            cid = getattr(child, "custom_id", None)
            if cid in icon_map:
                app_name, clean_lbl, mono_lbl = icon_map[cid]
                if cid == "music_pause_resume" and is_paused:
                    app_name, clean_lbl, mono_lbl = ("m_play", "Resume", "► Resume")
                    child.style = discord.ButtonStyle.success
                elif cid == "music_loop" and is_loop:
                    clean_lbl, mono_lbl = ("Looping", "↻ Looping")
                    child.style = discord.ButtonStyle.primary
                elif cid == "music_autoplay" and is_autoplay:
                    clean_lbl, mono_lbl = ("Auto: ON", "∞ Auto: ON")
                    child.style = discord.ButtonStyle.primary
                app_em = cog.get_ui_emoji(app_name) if cog else None
                child.emoji = app_em
                child.label = clean_lbl if app_em else mono_lbl

    def _get_context(self, interaction: discord.Interaction):
        gid = interaction.guild_id or self.guild_id
        cog = self.cog or (interaction.client.get_cog("Music") if interaction.client else None)
        return gid, cog

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        gid, cog = self._get_context(interaction)
        if not cog or not gid:
            return True
        allowed, reason = cog.can_control_player(gid, interaction)
        if not allowed:
            try:
                if not interaction.response.is_done():
                    await interaction.response.send_message(
                        embed=make_box_embed(title="Control Restricted", description=reason, status="warning"),
                        ephemeral=True
                    )
            except Exception:
                pass
            return False
        return True

    async def on_error(self, interaction: discord.Interaction, error: Exception, item: discord.ui.Item) -> None:
        print(f"[MusicControlView Error on {item}] {error}")
        try:
            if not interaction.response.is_done():
                await interaction.response.send_message("⚠️ An error occurred while controlling music playback.", ephemeral=True)
            else:
                await interaction.followup.send("⚠️ An error occurred while controlling music playback.", ephemeral=True)
        except Exception:
            pass

    @discord.ui.button(label="⇄ Shuffle", style=discord.ButtonStyle.secondary, custom_id="music_shuffle", row=0)
    async def shuffle_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            try:
                if not interaction.response.is_done():
                    await interaction.response.defer(ephemeral=True)
            except Exception:
                pass

            gid, cog = self._get_context(interaction)
            if not cog:
                return
            state = cog.get_state(gid)
            if len(state["queue"]) < 2:
                try:
                    await interaction.followup.send(embed=make_box_embed(title="Queue Notice", description="Add at least 2 songs to the queue to shuffle.", status="info"), ephemeral=True)
                except Exception:
                    pass
                return

            random.shuffle(state["queue"])
            try:
                await interaction.followup.send(embed=make_box_embed(title="Queue Shuffled", description=f"Reordered **{len(state['queue'])}** upcoming tracks in queue.", status="success"), ephemeral=True)
            except Exception:
                pass
        except Exception as e:
            print(f"[Music Button Error: shuffle] {e}")

    @discord.ui.button(label="❚❚ Pause", style=discord.ButtonStyle.secondary, custom_id="music_pause_resume", row=0)
    async def pause_resume_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            if not interaction.response.is_done():
                await interaction.response.defer()
            gid, cog = self._get_context(interaction)
            vc = interaction.guild.voice_client if interaction.guild else None
            if not vc or not (vc.is_playing() or vc.is_paused()):
                return await interaction.followup.send(
                    embed=make_box_embed(title="Playback Inactive", description="Nothing is currently playing.", status="error"),
                    ephemeral=True
                )

            state = cog.get_state(gid) if cog else None
            if vc.is_paused():
                vc.resume()
                if cog and state:
                    cog.mark_resumed(state)
            else:
                vc.pause()
                if cog and state:
                    cog.mark_paused(state)

            # Build a FRESH view so we never mutate the globally registered singleton persistent view!
            fresh_view = MusicControlView(cog, gid) if cog else None
            if cog:
                await cog.refresh_now_playing_card(gid, message=interaction.message, view=fresh_view)
            elif fresh_view:
                try:
                    await interaction.message.edit(view=fresh_view)
                except Exception:
                    pass
        except Exception as e:
            print(f"[Music Button Error: pause] {e}")

    @discord.ui.button(label="» Skip", style=discord.ButtonStyle.secondary, custom_id="music_skip", row=0)
    async def skip_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            if not interaction.response.is_done():
                await interaction.response.defer(ephemeral=True)
            gid, cog = self._get_context(interaction)
            vc = interaction.guild.voice_client if interaction.guild else None
            if not vc or not (vc.is_playing() or vc.is_paused()):
                return await interaction.followup.send(
                    embed=make_box_embed(title="Playback Inactive", description="Nothing is currently playing.", status="error"),
                    ephemeral=True
                )

            if cog:
                state = cog.get_state(gid)
                state["loop"] = False
                state["_intentional_skip"] = True
                state["_rapid_fail_count"] = 0

            if vc and (vc.is_playing() or vc.is_paused()):
                try:
                    vc.stop()
                except Exception:
                    pass

            msg = cog.get_resp(gid, "music_skipped", "Skipped current track to next in queue!") if cog else "Skipped current track!"
            try:
                await interaction.followup.send(embed=make_box_embed(title="Track Skipped", description=msg, status="success"), ephemeral=True)
            except Exception:
                pass
        except Exception as e:
            print(f"[Music Button Error: skip] {e}")

    @discord.ui.button(label="↻ Loop", style=discord.ButtonStyle.secondary, custom_id="music_loop", row=0)
    async def loop_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            if not interaction.response.is_done():
                await interaction.response.defer()
            gid, cog = self._get_context(interaction)
            if not cog:
                return
            state = cog.get_state(gid)
            is_loop = not state.get("loop", False)
            state["loop"] = is_loop
            fresh_view = MusicControlView(cog, gid)
            await cog.refresh_now_playing_card(gid, message=interaction.message, view=fresh_view)
        except Exception as e:
            print(f"[Music Button Error: loop] {e}")

    @discord.ui.button(label="■ Stop", style=discord.ButtonStyle.danger, custom_id="music_stop", row=0)
    async def stop_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            if not interaction.response.is_done():
                await interaction.response.defer()
            gid, cog = self._get_context(interaction)
            vc = interaction.guild.voice_client if interaction.guild else None

            if cog:
                state = cog.get_state(gid)
                cog._next_play_token(state)
                state["_stopping"] = True
                cog._reset_guild_playback_state(state, clear_queue=True, clear_session=True)
                cog._cancel_idle_timer(gid)

            if vc and vc.channel and cog:
                asyncio.create_task(cog.clear_voice_channel_status(vc.channel))

            # Build a FRESH disabled view so we NEVER corrupt the singleton persistent view across guilds!
            disabled_view = MusicControlView(cog, gid)
            for child in disabled_view.children:
                child.disabled = True

            try:
                await interaction.message.edit(view=disabled_view)
            except Exception:
                pass

            if vc and (vc.is_playing() or vc.is_paused()):
                try:
                    vc.stop()
                except Exception:
                    pass
        except Exception as e:
            print(f"[Music Button Error: stop] {e}")
            try:
                if not interaction.response.is_done():
                    await interaction.response.defer(ephemeral=True)
            except Exception:
                pass

    @discord.ui.button(label="− Vol", style=discord.ButtonStyle.secondary, custom_id="music_vol_down", row=1)
    async def vol_down_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            try:
                if not interaction.response.is_done():
                    await interaction.response.defer(ephemeral=True)
            except Exception:
                pass

            gid, cog = self._get_context(interaction)
            if not cog:
                return
            state = cog.get_state(gid)
            current_vol = state.get("volume", 1.0)
            new_vol = max(0.2, round(current_vol - 0.15, 2))
            await cog.apply_volume(gid, new_vol, message=interaction.message, view=MusicControlView(cog, gid))
            try:
                await interaction.followup.send(embed=make_box_embed(title="Volume Lowered", description=f"Master volume adjusted to **{int(new_vol * 100)}%**.", status="audio"), ephemeral=True)
            except Exception:
                pass
        except Exception as e:
            print(f"[Music Button Error: vol_down] {e}")

    @discord.ui.button(label="+ Vol", style=discord.ButtonStyle.secondary, custom_id="music_vol_up", row=1)
    async def vol_up_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            try:
                if not interaction.response.is_done():
                    await interaction.response.defer(ephemeral=True)
            except Exception:
                pass

            gid, cog = self._get_context(interaction)
            if not cog:
                return
            state = cog.get_state(gid)
            current_vol = state.get("volume", 1.0)
            new_vol = min(2.0, round(current_vol + 0.15, 2))
            await cog.apply_volume(gid, new_vol, message=interaction.message, view=MusicControlView(cog, gid))
            try:
                await interaction.followup.send(embed=make_box_embed(title="Volume Raised", description=f"Master volume adjusted to **{int(new_vol * 100)}%**.", status="audio"), ephemeral=True)
            except Exception:
                pass
        except Exception as e:
            print(f"[Music Button Error: vol_up] {e}")

    @discord.ui.button(label="≡ Queue", style=discord.ButtonStyle.secondary, custom_id="music_queue", row=1)
    async def queue_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            try:
                if not interaction.response.is_done():
                    await interaction.response.defer(ephemeral=True)
            except Exception:
                pass

            gid, cog = self._get_context(interaction)
            if not cog:
                return
            state = cog.get_state(gid)
            current = state.get("current")
            queue = state.get("queue", [])
            if not current and not queue:
                msg = cog.get_resp(gid, "music_queue_empty", "The queue is currently empty.")
                try:
                    await interaction.followup.send(embed=make_box_embed(title="Queue Empty", description=msg, status="info"), ephemeral=True)
                except Exception:
                    pass
                return

            embed = discord.Embed(
                title="◈  Playback Queue",
                color=discord.Color.from_rgb(139, 92, 246)
            )
            if current:
                mins, secs = divmod(current.duration or 0, 60)
                if getattr(current, "is_autoplay", False):
                    req_mention = "Autoplay Discovery"
                else:
                    req_mention = current.requester.mention if (getattr(current, 'requester', None) and hasattr(current.requester, 'mention')) else "DJ"
                embed.add_field(
                    name="▶ Currently Playing",
                    value=f"• **[{current.title}]({current.webpage_url})**\n  ⏱ `{mins:02d}:{secs:02d}` • Requested by: {req_mention}",
                    inline=False
                )
            if queue:
                lines = []
                for idx, s in enumerate(queue[:10], start=1):
                    mins, secs = divmod(s.duration or 0, 60)
                    if getattr(s, "is_autoplay", False):
                        s_req = "Autoplay"
                    else:
                        s_req = s.requester.mention if (getattr(s, 'requester', None) and hasattr(s.requester, 'mention')) else "DJ"
                    lines.append(f"`{idx}.` **[{s.title}]({s.webpage_url})** (`{mins:02d}:{secs:02d}`) — {s_req}")
                if len(queue) > 10:
                    lines.append(f"*... and {len(queue) - 10} more songs in queue*")
                embed.add_field(name="Upcoming in Queue", value="\n".join(lines), inline=False)
            else:
                embed.add_field(name="Upcoming in Queue", value="*No upcoming songs. Use `/play` to add more!*", inline=False)

            embed.set_footer(text=f"Total: {len(queue)} upcoming • Friday Studio Audio Engine")
            try:
                await interaction.followup.send(embed=embed, ephemeral=True)
            except Exception:
                pass
        except Exception as e:
            print(f"[Music Button Error: queue] {e}")

    @discord.ui.button(label="♡ Like", style=discord.ButtonStyle.secondary, custom_id="music_like", row=1)
    async def like_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            try:
                if not interaction.response.is_done():
                    await interaction.response.defer(ephemeral=True)
            except Exception:
                pass

            gid, cog = self._get_context(interaction)
            if not cog:
                return
            state = cog.get_state(gid)
            current = state.get("current")
            if not current:
                try:
                    await interaction.followup.send(embed=make_box_embed(title="Liked Songs", description="No track currently playing to like.", status="error"), ephemeral=True)
                except Exception:
                    pass
                return

            uid_str = str(interaction.user.id)
            user_likes = db.liked_songs.setdefault(uid_str, [])
            if any(item.get("url") == current.webpage_url for item in user_likes):
                try:
                    await interaction.followup.send(embed=make_box_embed(title="Already Saved", description=f"**[{current.title}]({current.webpage_url})** is already in your Liked Songs! Use `/likes` to view them.", status="info"), ephemeral=True)
                except Exception:
                    pass
                return

            user_likes.append({
                "title": current.title,
                "url": current.webpage_url,
                "duration": current.duration
            })
            db.save_data()
            try:
                await interaction.followup.send(embed=make_box_embed(title="Song Saved", description=f"Saved **[{current.title}]({current.webpage_url})** to your Liked Songs! Use `/likes` to play them anytime.", status="success"), ephemeral=True)
            except Exception:
                pass
        except Exception as e:
            print(f"[Music Button Error: like] {e}")

    @discord.ui.button(label="∞ Auto", style=discord.ButtonStyle.secondary, custom_id="music_autoplay", row=1)
    async def autoplay_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            if not interaction.response.is_done():
                await interaction.response.defer(ephemeral=True)
            gid, cog = self._get_context(interaction)
            if not cog:
                return
            state = cog.get_state(gid)
            new_auto = not state.get("autoplay", False)
            state["autoplay"] = new_auto

            fresh_view = MusicControlView(cog, gid)
            await cog.refresh_now_playing_card(gid, message=interaction.message, view=fresh_view)

            if new_auto:
                cur = state.get("current")
                dur = int(getattr(cur, "duration", 0) or 0) if cur else 0
                el = cog.get_elapsed_seconds(state, dur) if cur else 0
                if not cur or dur <= 0 or (dur - el) <= 18:
                    asyncio.create_task(cog.ensure_autoplay_queued(gid))
                msg = "Autoplay enabled! Next matching song will be queued ~10s before each track ends."
            else:
                state["queue"] = [s for s in state.get("queue", []) if not getattr(s, "is_autoplay", False)]
                msg = "Autoplay has been turned off. Any upcoming autoplay recommendations have been removed from the queue."
            try:
                await interaction.followup.send(
                    embed=make_box_embed(title="Autoplay Mode", description=f"Autoplay is now **{'ENABLED' if new_auto else 'DISABLED'}**.\n{msg}", status="audio"),
                    ephemeral=True
                )
            except Exception:
                pass
        except Exception as e:
            print(f"[Music Button Error: autoplay] {e}")

    @discord.ui.button(label="＋ Save to Playlist", style=discord.ButtonStyle.secondary, custom_id="music_save_playlist", row=2)
    async def save_playlist_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            gid, cog = self._get_context(interaction)
            if not cog:
                return
            state = cog.get_state(gid)
            current = state.get("current")
            if not current:
                return await interaction.response.send_message("◈ No track currently playing to save.", ephemeral=True)

            uid = str(interaction.user.id)
            user_pls = db.playlists.get(uid, {})
            if not user_pls:
                return await interaction.response.send_modal(SaveToPlaylistModal(cog, current))

            active_name = resolve_user_playlist_name(user_pls, db.active_playlists.get(uid, "")) or list(user_pls.keys())[-1]
            status, total, canonical = add_song_to_playlist(uid, active_name, current)
            switch_view = PlaylistSwitchView(cog, uid, db.playlists.get(uid, {}), canonical, current)

            if status == "full":
                embed = make_box_embed(
                    title="Playlist Full",
                    description=f"Playlist **{canonical}** has reached the 150-track limit.\nSwitch or create a new playlist below.",
                    status="warning"
                )
            elif status == "duplicate":
                embed = make_box_embed(
                    title="Already in Playlist",
                    description=f"**[{current.title}]({current.webpage_url})** is already saved in **{canonical}** (`{total}` tracks).\nWant to save to a different playlist? Switch below.",
                    status="info"
                )
            else:
                embed = make_box_embed(
                    title="Saved to Playlist",
                    description=f"Auto-saved **[{current.title}]({current.webpage_url})** to **{canonical}** (`{total}` tracks).\n*Use `/playlist play` anytime to play your playlist!*",
                    status="success"
                )
            await interaction.response.send_message(embed=embed, view=switch_view, ephemeral=True)
        except Exception as e:
            print(f"[Music Button Error: save_playlist] {e}")
            try:
                if not interaction.response.is_done():
                    await interaction.response.send_message("◈ Could not save track to playlist.", ephemeral=True)
            except Exception:
                pass

    @discord.ui.select(
        placeholder="◈  Mastering EQ Profiles...",
        custom_id="music_eq_select",
        row=3,
        options=[
            discord.SelectOption(label="◈  EQ: Studio Master", value="studio", description="Crisp 48kHz highs, warm punch, anti-clipping"),
            discord.SelectOption(label="◈  EQ: Bass Boost", value="bassboost", description="Deep sub-bass punch for EDM, Phonk, Hip-Hop"),
            discord.SelectOption(label="◈  EQ: Vocal / Acoustic", value="vocal", description="Enhanced vocal presence and instrument clarity"),
            discord.SelectOption(label="◈  EQ: Nightcore", value="nightcore", description="High-energy speedup (1.25x tempo + higher pitch)"),
            discord.SelectOption(label="◈  EQ: Lo-Fi / Warm Chill", value="lofi", description="Warm vintage analog low-pass filter"),
            discord.SelectOption(label="◈  EQ: Treble Boost", value="treble", description="Crisp high-frequency clarity and vocal sparkle"),
            discord.SelectOption(label="◈  EQ: 8D Surround", value="8d", description="Rotating spatial binaural surround sound"),
            discord.SelectOption(label="◈  EQ: Flat / Pure Raw", value="flat", description="Untouched original audio stream"),
        ]
    )
    async def eq_dropdown(self, interaction: discord.Interaction, select: discord.ui.Select):
        try:
            gid, cog = self._get_context(interaction)
            if not cog:
                return
            chosen = select.values[0]
            state = cog.get_state(gid)
            current = state.get("current")

            if chosen == "__save_playlist__":
                if not current:
                    return await interaction.response.send_message("❌ No track currently playing to save.", ephemeral=True)
                return await interaction.response.send_modal(SaveToPlaylistModal(cog, current))

            try:
                if not interaction.response.is_done():
                    await interaction.response.defer(ephemeral=True)
            except Exception:
                pass

            new_eq = chosen
            profile = AUDIO_FILTERS.get(new_eq, AUDIO_FILTERS["studio"])

            vc = interaction.guild.voice_client if interaction.guild else None

            if vc and vc.is_connected() and current and not state.get("_stopping"):
                ok, actual_seek, err_msg = await cog._restart_current_stream(
                    gid,
                    new_filter=new_eq,
                    message=(interaction.message or state.get("np_message")),
                    view=MusicControlView(cog, gid)
                )
                if ok:
                    mins, secs = divmod(actual_seek, 60)
                    desc = (
                        f"Equalizer Profile: **{profile['name']}**\n"
                        f"{profile['description']}\n"
                        f"*Audio switched cleanly at `{mins:02d}:{secs:02d}`.*"
                    )
                    status = "audio"
                    title = "Equalizer Updated"
                else:
                    desc = (
                        f"Could not switch audio to **{profile['name']}** (`{err_msg}`).\n"
                        f"*Previous playback state was preserved so audio doesn't cut out.*"
                    )
                    status = "warning"
                    title = "Equalizer Switch Failed"
            else:
                state["filter"] = new_eq
                desc = f"Equalizer Profile: **{profile['name']}**\n{profile['description']}\n*Will apply to the next track played.*"
                status = "audio"
                title = "Equalizer Updated"

            try:
                await interaction.followup.send(
                    embed=make_box_embed(title=title, description=desc, status=status),
                    ephemeral=True
                )
            except Exception:
                pass
        except Exception as e:
            print(f"[Music Button Error: eq_select] {e}")


class QueueItemView(discord.ui.View):
    """Action buttons for newly queued tracks: Play Now or Remove from Queue."""
    def __init__(self, cog, guild_id: int, song: Song):
        super().__init__(timeout=180)
        self.cog = cog
        self.guild_id = guild_id
        self.song = song

        icon_map = {
            "queue_play_now": ("m_play", "Play Now", "► Play Now"),
            "queue_remove": ("m_remove", "Remove from Queue", "✕ Remove from Queue"),
        }
        for child in self.children:
            cid = getattr(child, "custom_id", None)
            if cid in icon_map:
                app_name, clean_lbl, mono_lbl = icon_map[cid]
                app_em = cog.get_ui_emoji(app_name) if cog else None
                child.emoji = app_em
                child.label = clean_lbl if app_em else mono_lbl

    async def on_error(self, interaction: discord.Interaction, error: Exception, item: discord.ui.Item) -> None:
        print(f"[QueueItemView Error on {item}] {error}")
        try:
            if not interaction.response.is_done():
                await interaction.response.send_message("◈ An error occurred updating the music queue.", ephemeral=True)
            else:
                await interaction.followup.send("◈ An error occurred updating the music queue.", ephemeral=True)
        except Exception:
            pass

    @discord.ui.button(label="► Play Now", style=discord.ButtonStyle.secondary, custom_id="queue_play_now")
    async def play_now_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        allowed, reason = self.cog.can_control_player(self.guild_id, interaction)
        if not allowed:
            return await interaction.response.send_message(
                embed=make_box_embed(title="Control Restricted", description=reason, status="warning"),
                ephemeral=True
            )
        try:
            if not interaction.response.is_done():
                await interaction.response.defer(ephemeral=True, thinking=True)
        except Exception:
            pass

        try:
            state = self.cog.get_state(self.guild_id)
            vc = interaction.guild.voice_client if interaction.guild else None
            if not vc:
                await interaction.followup.send("◈ Friday is not in a voice channel.", ephemeral=True)
                return

            if self.song in state["queue"]:
                state["queue"].remove(self.song)

            state["queue"].insert(0, self.song)
            state["loop"] = False
            state["_intentional_skip"] = True
            state["_rapid_fail_count"] = 0

            if vc.is_playing() or vc.is_paused():
                vc.stop()

            for child in self.children:
                child.disabled = True
            try:
                await interaction.message.edit(view=self)
            except Exception:
                pass
            await interaction.followup.send(f"► Now playing **{self.song.title}** immediately!", ephemeral=True)
        except Exception as e:
            print(f"[Music Queue Button Error] {e}")

    @discord.ui.button(label="Remove from Queue", emoji="✕", style=discord.ButtonStyle.secondary, custom_id="queue_remove")
    async def remove_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        song_req_id = getattr(getattr(self.song, "requester", None), "id", None)
        allowed, reason = self.cog.can_control_player(self.guild_id, interaction, extra_owner_id=song_req_id)
        if not allowed:
            return await interaction.response.send_message(
                embed=make_box_embed(title="Control Restricted", description=reason, status="warning"),
                ephemeral=True
            )
        try:
            if not interaction.response.is_done():
                await interaction.response.defer(ephemeral=True, thinking=True)
        except Exception:
            pass

        try:
            state = self.cog.get_state(self.guild_id)
            if self.song in state["queue"]:
                state["queue"].remove(self.song)
                for child in self.children:
                    child.disabled = True
                try:
                    await interaction.message.edit(view=self)
                except Exception:
                    pass
                await interaction.followup.send(f"✕ Removed **{self.song.title}** from the queue.", ephemeral=True)
            else:
                await interaction.followup.send("◈ This track is already playing or no longer in the queue.", ephemeral=True)
        except Exception as e:
            print(f"[Music Queue Button Error] {e}")


class Music(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.states = {}
        self._play_locks: Dict[int, asyncio.Lock] = {}
        self._idle_tasks: Dict[int, asyncio.Task] = {}
        self._http_session: Optional[aiohttp.ClientSession] = None
        self._yt_cooldown_until: float = 0.0
        self._track_cache: Dict[str, Tuple[float, dict]] = {}
        self._app_emojis: Dict[str, Any] = {}
        self._app_emojis_loaded = False

    VARIANT_PENALTY_RE = [
        (re.compile(r'\bmashup\b', re.I), 'mashup'),
        (re.compile(r'\bremix\b', re.I), 'remix'),
        (re.compile(r'\bcover\b', re.I), 'cover'),
        (re.compile(r'\blo-?fi\b', re.I), 'lofi'),
        (re.compile(r'\bslowed\b|\breverb\b', re.I), 'slowed'),
        (re.compile(r'\bsped\s*up\b|\bspeed\s*up\b', re.I), 'sped up'),
        (re.compile(r'\bnightcore\b', re.I), 'nightcore'),
        (re.compile(r'\bunplugged\b', re.I), 'unplugged'),
        (re.compile(r'\bacoustic\b', re.I), 'acoustic'),
        (re.compile(r'\breprise\b', re.I), 'reprise'),
        (re.compile(r'\blive\b|\bconcert\b', re.I), 'live'),
        (re.compile(r'\bkaraoke\b', re.I), 'karaoke'),
        (re.compile(r'\binstrumental\b', re.I), 'instrumental'),
        (re.compile(r'\b8d\b', re.I), '8d'),
        (re.compile(r'\bbass\s*boost(?:ed)?\b', re.I), 'bass boost'),
        (re.compile(r'\bmedley\b|\bjukebox\b|\bnon-?stop\b|\bfull\s+album\b', re.I), 'jukebox'),
        (re.compile(r'\bdj\s*(?:mix|remix|set)?\b|\bbootleg\b|\bflip\b', re.I), 'dj'),
        (re.compile(r'\btribute\b|\bparody\b|\breaction\b', re.I), 'parody'),
        (re.compile(r'\bpiano\b|\bguitar\b|\bflute\b|\bviolin\b', re.I), 'instrumental'),
        (re.compile(r'\bringtone\b|\bstatus\b|\bshorts\b|\btiktok\b|\breels\b|\b1\s*hour\b|\bbgm\b', re.I), 'short'),
        (re.compile(r'\b(?:sad|female|male|different|extended|party|club|dance)\s+version\b', re.I), 'version'),
        (re.compile(r'\bharddope\b|\blexmorris\b|\bslap\s+house\b|\bversion\b|\bedit\b', re.I), 'edit'),
        (re.compile(r'\b18\+\b|\bnsfw\b|\bsexy\b|\bhot\s+(?:scene|video)\b|\berotic\b|\buncensored\b', re.I), 'nsfw'),
    ]

    GENERIC_QUALIFIER_WORDS = {
        'song', 'songs', 'video', 'audio', 'mp3', 'track', 'full', 'official',
        'lyrics', 'lyric', 'coke', 'studio', 'bharat', 'pakistan', 'season',
        'hindi', 'punjabi', 'bollywood', 'tamil', 'telugu', 'malayalam',
        'english', 'new', 'latest', 'trending', 'viral', 't', 'series',
        'tseries', 'zee', 'sony', 'yrf', 'tips', 'music', 'hd', '4k'
    }

    @classmethod
    def matches_core_query(cls, title_text: str, full_text: str, q_words: list) -> bool:
        """Reject candidates that only match generic qualifiers (e.g. 'coke studio') while missing the actual song name."""
        if not q_words:
            return False
        t_low = (title_text or "").lower()
        f_low = (full_text or "").lower()
        core_words = [w for w in q_words if w not in cls.GENERIC_QUALIFIER_WORDS and len(w) >= 2]
        if not core_words:
            return sum(1 for w in q_words if w in f_low) >= max(1, (len(q_words) + 1) // 2)
        # First core word (song name) must appear, or for multi-word queries at least 60% of core words incl. one in title
        if core_words[0] not in f_low and not (len(core_words) >= 2 and sum(1 for w in core_words if w in t_low) >= math.ceil(len(core_words) * 0.6)):
            return False
        title_hits = sum(1 for w in core_words if w in t_low)
        full_hits = sum(1 for w in core_words if w in f_low)
        if title_hits == 0:
            return False
        if len(core_words) >= 2 and full_hits < math.ceil(len(core_words) * 0.6):
            return False
        return True

    @classmethod
    def score_variant_adjustment(cls, candidate_text: str, query_lower: str) -> int:
        """Heavily penalize mashups, remixes, covers, slowed/reverb, live, etc. unless the user asked for them."""
        cand = (candidate_text or "").lower()
        ql = (query_lower or "").lower()
        adj = 0
        for rx, _label in cls.VARIANT_PENALTY_RE:
            if rx.search(cand):
                if rx.search(ql):
                    adj += 35  # User explicitly asked for this variant
                else:
                    adj -= 220
        # Penalize multi-song mashups ("Song A x Song B x Song C") without hurting single "Artist A x Artist B" collabs
        x_count = len(re.findall(r'\s+x\s+', cand))
        if x_count >= 2 and not re.search(r'\s+x\s+', ql) and 'mashup' not in ql:
            adj -= 180
        return adj

    async def cog_load(self):
        try:
            self.bot.add_view(MusicControlView(self))
            print("[Music] ✅ Persistent MusicControlView registered via cog_load.")
        except Exception as e:
            print(f"[Music] Note: Persistent view registration in cog_load: {e}")
        if not self.music_card_updater.is_running():
            self.music_card_updater.start()
        asyncio.create_task(self.load_app_emojis())

    async def cog_unload(self):
        if self.music_card_updater.is_running():
            self.music_card_updater.cancel()
        for t in self._idle_tasks.values():
            if not t.done():
                t.cancel()
        self._idle_tasks.clear()
        if self._http_session and not self._http_session.closed:
            try:
                await self._http_session.close()
            except Exception:
                pass

    def _get_http_session(self) -> aiohttp.ClientSession:
        if self._http_session is None or self._http_session.closed:
            self._http_session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=6))
        return self._http_session

    def _cancel_idle_timer(self, guild_id: int):
        t = self._idle_tasks.pop(guild_id, None)
        if t and not t.done():
            t.cancel()

    def _schedule_idle_disconnect(self, guild_id: int, delay: int = 180):
        self._cancel_idle_timer(guild_id)

        async def _idle_leave():
            try:
                await asyncio.sleep(delay)
                guild = self.bot.get_guild(guild_id)
                vc = guild.voice_client if guild else None
                if not vc or not vc.is_connected() or not vc.channel:
                    return
                humans = [m for m in vc.channel.members if not m.bot]
                if humans:
                    return
                state = self.get_state(guild_id)
                self._next_play_token(state)
                state["_stopping"] = True
                self._reset_guild_playback_state(state, clear_queue=True, clear_session=True)
                await self.clear_voice_channel_status(vc.channel)
                await vc.disconnect()
            except asyncio.CancelledError:
                pass
            except Exception as e:
                print(f"[Music Idle Cleanup] Guild {guild_id}: {e}")

        self._idle_tasks[guild_id] = asyncio.create_task(_idle_leave())

    @commands.Cog.listener()
    async def on_voice_state_update(self, member: discord.Member, before: discord.VoiceState, after: discord.VoiceState):
        if not member.guild:
            return
        gid = member.guild.id
        if self.bot.user and member.id == self.bot.user.id:
            if before.channel and not after.channel:
                self._cancel_idle_timer(gid)
                if gid in self.states:
                    state = self.states[gid]
                    self._next_play_token(state)
                    state["_stopping"] = True
                    self._reset_guild_playback_state(state, clear_queue=True, clear_session=True)
                    state["_card_cache"] = None
            return

        vc = member.guild.voice_client
        if not vc or not vc.is_connected() or not vc.channel:
            return
        if (before.channel and before.channel.id == vc.channel.id) or (after.channel and after.channel.id == vc.channel.id):
            humans = [m for m in vc.channel.members if not m.bot]
            if not humans:
                self._schedule_idle_disconnect(gid, delay=180)
            else:
                self._cancel_idle_timer(gid)

    async def load_app_emojis(self):
        """Fetch Application Emojis (m_play, m_pause, etc.) once connected so buttons render crisp vector icons."""
        if self._app_emojis_loaded:
            return
        try:
            await self.bot.wait_until_ready()
            emojis = await self.bot.fetch_application_emojis()
            self._app_emojis = {e.name.lower(): discord.PartialEmoji(name=e.name, id=e.id, animated=e.animated) for e in emojis}
            self._app_emojis_loaded = True
            if self._app_emojis:
                print(f"[Music] 🎨 Loaded {len(self._app_emojis)} Application Emojis for player controls.")
        except Exception as e:
            print(f"[Music] Application Emoji fetch note: {e}")

    def get_ui_emoji(self, app_emoji_name: str, fallback=None):
        return self._app_emojis.get(app_emoji_name.lower(), fallback)

    def get_state(self, guild_id: int):
        if guild_id not in self.states:
            self.states[guild_id] = {
                "queue": [],
                "current": None,
                "channel": None,
                "loop": False,
                "autoplay": False,
                "autoplay_history": [],
                "last_played": None,
                "volume": 1.0,
                "transformer": None,
                "filter": "studio",
                "start_time": 0.0,
                "paused_at": None,
                "paused_total": 0.0,
                "np_message": None,
                "_stopping": False,
                "_switching_filter": False,
                "_starting_playback": False,
                "_updating_card": False,
                "_card_cache": None,
                "_play_token": 0,
                "_playback_started_at": 0.0,
                "_rapid_fail_count": 0,
                "_intentional_skip": False,
                "session_requester_id": None,
            }
        return self.states[guild_id]

    def _get_play_lock(self, guild_id: int) -> asyncio.Lock:
        lock = self._play_locks.get(guild_id)
        if lock is None:
            lock = asyncio.Lock()
            self._play_locks[guild_id] = lock
        return lock

    @staticmethod
    def _next_play_token(state: dict) -> int:
        state["_play_token"] = int(state.get("_play_token", 0)) + 1
        return state["_play_token"]

    async def _stop_vc_cleanly(self, vc, state: dict, invalidate_token: bool = True):
        if invalidate_token:
            self._next_play_token(state)
        if not vc:
            return
        old_player = getattr(vc, "_player", None)
        if vc.is_playing() or vc.is_paused() or old_player is not None:
            try:
                vc.stop()
            except Exception:
                pass
            # discord.py's vc.stop() clears _player without joining the thread; wait briefly so
            # the old AudioPlayer flushes trailing silence and exits before a new player starts.
            if isinstance(old_player, threading.Thread) and old_player.is_alive():
                try:
                    await asyncio.to_thread(old_player.join, 0.5)
                except Exception:
                    pass
            for _ in range(10):
                if not (vc.is_playing() or vc.is_paused()):
                    break
                await asyncio.sleep(0.02)

    def _reset_guild_playback_state(self, state: dict, clear_queue: bool = False, clear_session: bool = False):
        state["loop"] = False
        state["current"] = None
        state["transformer"] = None
        state["_rapid_fail_count"] = 0
        state["_intentional_skip"] = False
        if clear_queue:
            state["queue"].clear()
        if clear_session:
            state["last_played"] = None
            state["session_requester_id"] = None
            state["_card_cache"] = None
        self.reset_track_timer(state)

    async def _resolve_safe_stream_url(self, stream_url: str) -> str:
        """Validate URL asynchronously and pre-resolve redirects for untrusted direct-audio hosts."""
        ok, reason = await is_safe_public_url_async(stream_url)
        if not ok:
            raise ValueError(f"Blocked unsafe stream URL: {reason}")
        try:
            host = (urllib.parse.urlparse(stream_url).hostname or "").strip().lower()
        except Exception:
            host = ""
        trusted_suffixes = (".googlevideo.com", ".saavncdn.com", ".sndcdn.com")
        if any(host == s.lstrip(".") or host.endswith(s) for s in trusted_suffixes):
            return stream_url
        cur_url = stream_url
        resolved_non_redirect = False
        try:
            session = self._get_http_session()
            for _hop in range(4):
                ok_hop, reason_hop = await is_safe_public_url_async(cur_url)
                if not ok_hop:
                    raise ValueError(f"Blocked unsafe redirect target: {reason_hop}")
                async with session.get(cur_url, timeout=aiohttp.ClientTimeout(total=4), allow_redirects=False) as resp:
                    if resp.status in (301, 302, 303, 307, 308):
                        loc = resp.headers.get("Location")
                        if not loc:
                            raise ValueError("Blocked incomplete redirect response from stream URL.")
                        cur_url = urllib.parse.urljoin(cur_url, loc)
                        continue
                    resolved_non_redirect = True
                    break
        except ValueError:
            raise
        except asyncio.TimeoutError:
            raise ValueError("Stream URL redirect check timed out.")
        except Exception as probe_err:
            raise ValueError(f"Stream URL redirect check failed: {probe_err}")
        if not resolved_non_redirect:
            raise ValueError("Blocked stream URL: exceeded maximum redirect hops.")
        ok_final, reason_final = await is_safe_public_url_async(cur_url)
        if not ok_final:
            raise ValueError(f"Blocked unsafe stream URL: {reason_final}")
        return cur_url

    def _create_audio_source(
        self,
        guild_id: int,
        song: Song,
        seek_seconds: int = 0,
        filter_key: Optional[str] = None,
        volume: Optional[float] = None,
        stream_url: Optional[str] = None,
        force_pcm: bool = False,
        url_verified: bool = False,
    ) -> discord.AudioSource:
        target_url = stream_url or song.url
        if not url_verified:
            ok, reason = is_safe_public_url(target_url)
            if not ok:
                raise ValueError(f"Blocked unsafe stream URL: {reason}")
        state = self.get_state(guild_id)
        f_key = filter_key if filter_key is not None else state.get("filter", "studio")
        user_vol = max(0.01, min(2.0, float((volume if volume is not None else state.get("volume", 1.0)) or 1.0)))

        # Zero-decode / zero-reencode Opus stream copy for default studio/flat at 100% volume!
        # Drops CPU on small free-tier VMs (e.g. GCP e2-micro) from ~90% down to single digits.
        if (
            not force_pcm
            and f_key in ("studio", "flat")
            and abs(user_vol - 1.0) < 0.005
            and _is_direct_opus_url(target_url)
        ):
            before_parts = []
            if seek_seconds > 0:
                before_parts.append(f"-ss {int(seek_seconds)} -probesize 131072 -analyzeduration 500000")
            else:
                before_parts.append("-probesize 32768 -analyzeduration 0")
            before_parts.append("-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5 -nostdin")
            try:
                return discord.FFmpegOpusAudio(
                    target_url,
                    codec="copy",
                    before_options=" ".join(before_parts),
                    options="-vn -sn -dn -threads 1",
                )
            except Exception as opus_err:
                print(f"[Music] Opus copy fallback to PCM: {opus_err}")

        # Keep Python PCMVolumeTransformer <= 1.0 to avoid int16 hard-clipping crackle;
        # apply any boost >100% inside FFmpeg's 32-bit float domain before alimiter (level=disabled).
        extra_gain = user_vol if user_vol > 1.0 else 1.0
        pcm_vol = 1.0 if user_vol > 1.0 else user_vol
        ffmpeg_opts = get_ffmpeg_options(f_key, seek_seconds=seek_seconds, stream_url=target_url, extra_gain=extra_gain)
        raw_source = discord.FFmpegPCMAudio(target_url, **ffmpeg_opts)
        return _FastPCMVolumeTransformer(raw_source, volume=pcm_vol)

    async def _prime_audio_source(
        self,
        guild_id: int,
        song: Song,
        seek_seconds: int,
        filter_key: str,
        volume: float,
        stream_url: str,
        timeout: float = 8.0,
    ) -> tuple[Optional[_PrimedAudioSource], str]:
        """Start FFmpeg and confirm the first audio packet arrives before tearing down active audio."""
        try:
            verified_url = await self._resolve_safe_stream_url(stream_url)
        except Exception as e:
            return None, str(e)
        for force_pcm in (False, True):
            src = None
            try:
                src = self._create_audio_source(
                    guild_id,
                    song,
                    seek_seconds=seek_seconds,
                    filter_key=filter_key,
                    volume=volume,
                    stream_url=verified_url,
                    force_pcm=force_pcm,
                    url_verified=True,
                )
                was_opus = src.is_opus()
                first_chunk = await asyncio.wait_for(asyncio.to_thread(src.read), timeout=timeout)
                if first_chunk:
                    return _PrimedAudioSource(src, first_chunk), ""
                raw = getattr(src, "original", None)
                err = getattr(raw, "_current_error", None)
                err_msg = str(err) if err else "Empty audio output from FFmpeg"
                try:
                    src.cleanup()
                except Exception:
                    pass
                # Only retry with PCM if the first attempt used Opus copy
                if was_opus and not force_pcm:
                    continue
                return None, err_msg
            except asyncio.TimeoutError:
                if src is not None:
                    was_opus = src.is_opus()
                    try:
                        src.cleanup()
                    except Exception:
                        pass
                    if was_opus and not force_pcm:
                        continue
                return None, f"FFmpeg timed out after {timeout:.1f}s"
            except Exception as e:
                was_opus = src.is_opus() if src is not None else False
                if src is not None:
                    try:
                        src.cleanup()
                    except Exception:
                        pass
                if was_opus and not force_pcm:
                    continue
                return None, str(e)
        return None, "Failed to initialize audio source"

    async def _restart_current_stream(
        self,
        guild_id: int,
        seek_seconds: Optional[int] = None,
        new_filter: Optional[str] = None,
        new_volume: Optional[float] = None,
        message=None,
        view=None,
    ) -> tuple[bool, int, str]:
        """Safely restart the active track for EQ or >100% volume changes with priming, thread join, and fallbacks."""
        refresh_needed = False
        result: tuple[bool, int, str] = (False, 0, "no_active_stream")
        state = self.get_state(guild_id)

        async with self._get_play_lock(guild_id):
            guild = self.bot.get_guild(guild_id)
            vc = guild.voice_client if guild else None
            current = state.get("current")
            if not vc or not vc.is_connected() or not current or state.get("_stopping"):
                if new_filter is not None:
                    state["filter"] = new_filter
                if new_volume is not None:
                    state["volume"] = max(0.01, min(2.0, round(float(new_volume), 2)))
                return (False, 0, "no_active_stream")

            target_filter = new_filter if new_filter is not None else state.get("filter", "studio")
            target_volume = (
                max(0.01, min(2.0, round(float(new_volume), 2)))
                if new_volume is not None
                else max(0.01, min(2.0, float(state.get("volume", 1.0) or 1.0)))
            )
            dur = int(getattr(current, "duration", 0) or 0)
            if seek_seconds is None:
                elapsed = int(self.get_elapsed_seconds(state, dur))
                ss_pos = max(0, min(elapsed, dur - 2)) if dur > 2 else 0
            else:
                ss_pos = max(0, min(int(seek_seconds), dur - 2)) if dur > 2 else max(0, int(seek_seconds))

            was_paused = bool(vc.is_paused())
            used_url = current.url
            actual_seek = ss_pos
            primed, last_err = await self._prime_audio_source(
                guild_id, current, ss_pos, target_filter, target_volume, used_url
            )

            # Fallback 1: evict stale dead URL, refresh stream URL, and retry at the same seek offset
            if primed is None:
                print(f"[Music Switch] Priming failed for '{current.title}' (filter={target_filter}, ss={ss_pos}): {last_err}")
                ref_target = (
                    current.webpage_url
                    if getattr(current, "webpage_url", None) and current.webpage_url.startswith(("http://", "https://"))
                    else current.title
                )
                self._evict_dead_url(ref_target, bad_url=used_url)
                try:
                    info = await self.extract_audio_info(ref_target, title_hint=current.title)
                    if info and info.get("url"):
                        used_url = info["url"]
                        primed, last_err = await self._prime_audio_source(
                            guild_id, current, ss_pos, target_filter, target_volume, used_url
                        )
                except Exception as ref_err:
                    last_err = str(ref_err)
                    print(f"[Music Switch] Stream refresh note: {ref_err}")

            # Fallback 2: if seeking itself failed on this CDN/container, restart cleanly from 00:00
            if primed is None and ss_pos > 0:
                print(f"[Music Switch] Seek at {ss_pos}s failed; retrying from 00:00 for '{current.title}'.")
                actual_seek = 0
                primed, last_err = await self._prime_audio_source(
                    guild_id, current, 0, target_filter, target_volume, used_url
                )

            if primed is None:
                print(f"[Music Switch Error] All attempts failed for '{current.title}': {last_err}")
                return (False, 0, last_err or "Stream failed to restart")

            state["_switching_filter"] = True
            try:
                new_token = self._next_play_token(state)
                await self._stop_vc_cleanly(vc, state, invalidate_token=False)

                state["filter"] = target_filter
                state["volume"] = target_volume
                state["_ffmpeg_extra_gain"] = target_volume if target_volume > 1.0 else 1.0
                if used_url and used_url != current.url:
                    current.url = used_url
                state["transformer"] = primed
                self.reset_track_timer(state, seek_seconds=actual_seek)
                state["_playback_started_at"] = time.time()

                after_play = self._make_after_callback(guild_id, new_token, current)
                vc.play(primed, after=after_play)
                if was_paused:
                    try:
                        vc.pause()
                        self.mark_paused(state)
                    except Exception:
                        pass

                refresh_needed = True
                result = (True, actual_seek, "")
            except Exception as err:
                try:
                    primed.cleanup()
                except Exception:
                    pass
                print(f"[Music Switch Error] {err}")
                result = (False, 0, str(err))
            finally:
                # Clear _switching_filter immediately before any slow card render/upload!
                state["_switching_filter"] = False

        if refresh_needed:
            asyncio.create_task(self.refresh_now_playing_card(guild_id, message=message, view=view))
        return result

    async def apply_volume(self, guild_id: int, new_vol: float, message=None, view=None):
        """Update volume cleanly without Python int16 clipping crackle above 100%."""
        state = self.get_state(guild_id)
        new_vol = max(0.01, min(2.0, round(float(new_vol), 2)))
        prev_extra = float(state.get("_ffmpeg_extra_gain", 1.0) or 1.0)
        new_extra = new_vol if new_vol > 1.0 else 1.0

        guild = self.bot.get_guild(guild_id)
        vc = guild.voice_client if guild else None
        current = state.get("current")

        tr = state.get("transformer")
        switching_from_opus = bool(tr is not None and tr.is_opus() and abs(new_vol - 1.0) >= 0.005)
        if vc and (vc.is_playing() or vc.is_paused()) and current and (switching_from_opus or abs(new_extra - prev_extra) >= 0.01):
            await self._restart_current_stream(guild_id, new_volume=new_vol, message=message, view=view)
            return

        state["volume"] = new_vol
        state["_ffmpeg_extra_gain"] = new_extra
        if tr and not tr.is_opus():
            tr.volume = min(1.0, new_vol)

        asyncio.create_task(self.refresh_now_playing_card(guild_id, message=message, view=view))

    async def _send_now_playing_panel(self, guild_id: int, song: Song, vol: float, send_fn, expected_token: int):
        """Render and send the Now Playing card asynchronously after giving FFmpeg a brief head start."""
        # Yield CPU briefly so FFmpeg & AudioPlayer deliver initial frames with zero 2x catch-up burst
        await asyncio.sleep(0.35)
        state = self.get_state(guild_id)
        if state.get("_play_token") != expected_token or state.get("_stopping"):
            return
        old_msg = state.get("np_message")
        if old_msg:
            try:
                await asyncio.wait_for(old_msg.delete(), timeout=2.5)
            except Exception:
                pass
        if state.get("_play_token") != expected_token or state.get("_stopping"):
            return
        view = MusicControlView(self, guild_id)
        try:
            card_file = await asyncio.wait_for(self.generate_music_card(song, guild_id), timeout=10.0)
            if state.get("_play_token") != expected_token or state.get("_stopping"):
                return
            msg = await send_fn(file=card_file, view=view)
            if state.get("_play_token") == expected_token:
                state["np_message"] = msg
        except Exception as card_err:
            print(f"[Music] Card render fallback: {card_err}")
            if state.get("_play_token") != expected_token or state.get("_stopping"):
                return
            try:
                embed = self.create_now_playing_embed(song, vol, guild_id)
                msg = await send_fn(embed=embed, view=view)
                if state.get("_play_token") == expected_token:
                    state["np_message"] = msg
            except Exception as e2:
                print(f"[Music] Fallback Now Playing send failed: {e2}")

    def _make_after_callback(self, guild_id: int, token: int, song: Song, notify_err: bool = False):
        def _after(err):
            state = self.get_state(guild_id)
            if state.get("_play_token") != token:
                return
            if state.get("_switching_filter") or state.get("_stopping"):
                return
            played_secs = max(0.0, time.time() - float(state.get("_playback_started_at") or time.time()))
            expected_dur = int(getattr(song, "duration", 0) or 0)
            was_intentional = bool(state.get("_intentional_skip", False))
            is_rapid_fail = (not was_intentional) and (
                err is not None or (played_secs < 4.0 and (expected_dur == 0 or expected_dur >= 12))
            )
            if err:
                print(f"[Music Debug] Track '{song.title}' ended with note: {err}")
                if notify_err and state.get("channel"):
                    asyncio.run_coroutine_threadsafe(
                        state["channel"].send(f"⚠️ Audio stream notice: `{err}`"),
                        self.bot.loop
                    )
            self.play_next(guild_id, expected_token=token, rapid_fail=is_rapid_fail)
        return _after

    @staticmethod
    def _record_requester(state: dict, song: Optional[Song]):
        if not song or getattr(song, "is_autoplay", False):
            return
        req = getattr(song, "requester", None)
        if req and not getattr(req, "bot", False) and getattr(req, "id", None):
            state["session_requester_id"] = req.id

    def can_control_member(self, guild_id: int, guild: Optional[discord.Guild], user: discord.abc.User, extra_owner_id: Optional[int] = None) -> tuple[bool, str]:
        """Allow Server Owner, Administrators, or requester in VC (unlocks controls if requester left VC)."""
        if guild and guild.owner_id == user.id:
            return True, ""
        perms = getattr(user, "guild_permissions", None)
        if perms and perms.administrator:
            return True, ""

        state = self.get_state(guild_id)
        vc = guild.voice_client if guild else None
        bot_vc = getattr(vc, "channel", None) if (vc and vc.is_connected()) else None
        user_vc = getattr(getattr(user, "voice", None), "channel", None)

        # Prevent remote hijacking: non-admin callers must be inside Friday's voice channel.
        if bot_vc and (not user_vc or user_vc.id != bot_vc.id):
            return False, f"You must be in {bot_vc.mention} to use these music controls."

        is_active = bool(
            state.get("current")
            or state.get("_starting_playback")
            or state.get("_fetching_autoplay")
            or (vc and vc.is_connected() and (vc.is_playing() or vc.is_paused()))
        )
        if not is_active and not extra_owner_id:
            return True, ""

        current = state.get("current") or state.get("last_played")
        owner_id = extra_owner_id
        if not owner_id:
            if current and not getattr(current, "is_autoplay", False):
                req = getattr(current, "requester", None)
                if req and not getattr(req, "bot", False):
                    owner_id = getattr(req, "id", None)
            if not owner_id:
                owner_id = state.get("session_requester_id")

        if not owner_id or owner_id == user.id:
            return True, ""

        # If the original requester left VC, don't trap everyone else listening in the channel!
        if bot_vc and guild:
            req_member = guild.get_member(owner_id)
            req_vc = getattr(getattr(req_member, "voice", None), "channel", None) if req_member else None
            if not req_vc or req_vc.id != bot_vc.id:
                return True, ""

        owner_mention = f"<@{owner_id}>"
        return False, f"Only {owner_mention}, a **Server Administrator**, or the **Server Owner** can use these music controls."

    def can_control_player(self, guild_id: int, interaction: discord.Interaction, extra_owner_id: Optional[int] = None) -> tuple[bool, str]:
        return self.can_control_member(guild_id, interaction.guild, interaction.user, extra_owner_id=extra_owner_id)

    @staticmethod
    def get_music_prefix(guild_id: int) -> str:
        """Resolve configured per-guild custom music prefix (falls back to main server prefix, then '!')."""
        gid = str(guild_id)
        mp = getattr(db, "music_prefixes", {}).get(gid, "")
        if isinstance(mp, str) and mp.strip():
            return mp.strip()
        cp = getattr(db, "custom_prefixes", {}).get(gid, "!")
        return cp.strip() if isinstance(cp, str) and cp.strip() else "!"

    @staticmethod
    def is_music_prefix_channel_allowed(channel) -> bool:
        """
        Allow music prefix commands in:
        1. All Voice / Stage channel built-in text chats by default (and their threads).
        2. The server's Dedicated Member Commands Channel (db.bot_command_channels).
        3. Any extra custom Music Command Channels configured in the dashboard (db.music_command_channels).
        If neither (2) nor (3) is configured, allow in all channels.
        """
        guild = getattr(channel, "guild", None)
        if not guild:
            return False

        ch_type = getattr(channel, "type", None)
        if isinstance(channel, (discord.VoiceChannel, discord.StageChannel)) or ch_type in (discord.ChannelType.voice, discord.ChannelType.stage_voice):
            return True

        parent_ch = getattr(channel, "parent", None)
        if parent_ch and (isinstance(parent_ch, (discord.VoiceChannel, discord.StageChannel)) or getattr(parent_ch, "type", None) in (discord.ChannelType.voice, discord.ChannelType.stage_voice)):
            return True

        gid = str(guild.id)
        cmd_chan = str(getattr(db, "bot_command_channels", {}).get(gid) or "").strip()
        extra_chans = [str(c).strip() for c in getattr(db, "music_command_channels", {}).get(gid, []) if str(c).strip()]

        allowed_ids = set(extra_chans)
        if cmd_chan:
            allowed_ids.add(cmd_chan)

        if not allowed_ids:
            return True

        if str(getattr(channel, "id", "")) in allowed_ids:
            return True

        parent_id = getattr(channel, "parent_id", None)
        if parent_id and str(parent_id) in allowed_ids:
            return True

        return False

    async def _enforce_control_permission(self, interaction: discord.Interaction) -> bool:
        gid = interaction.guild_id
        if not gid:
            return True
        allowed, reason = self.can_control_player(gid, interaction)
        if not allowed:
            await reply_box(interaction, reason, title="CONTROL RESTRICTED", status="warning", ephemeral=True)
            return False
        return True

    @staticmethod
    def reset_track_timer(state: dict, seek_seconds: float = 0.0):
        state["start_time"] = time.time() - max(0.0, float(seek_seconds or 0.0))
        state["paused_at"] = None
        state["paused_total"] = 0.0

    @staticmethod
    def mark_paused(state: dict):
        if state.get("paused_at") is None:
            state["paused_at"] = time.time()

    @staticmethod
    def mark_resumed(state: dict):
        pa = state.get("paused_at")
        if pa is not None:
            state["paused_total"] = state.get("paused_total", 0.0) + max(0.0, time.time() - pa)
            state["paused_at"] = None

    @staticmethod
    def get_elapsed_seconds(state: dict, duration: int = 0) -> float:
        st = state.get("start_time", 0.0)
        if not st:
            return 0.0
        ref = state["paused_at"] if state.get("paused_at") is not None else time.time()
        elapsed = max(0.0, ref - st - state.get("paused_total", 0.0))
        if duration and duration > 0:
            elapsed = min(float(duration), elapsed)
        return elapsed

    def _get_headphone_markup(self, guild: Optional[discord.Guild]) -> str:
        """Resolve Friday's animated fr_headphone emoji (guild emoji -> App Emoji -> fallback ID)."""
        hp_emoji = discord.utils.get(getattr(guild, "emojis", ()), name="fr_headphone") if guild else None
        if hp_emoji is None:
            hp_emoji = self._app_emojis.get("fr_headphone")
        return str(hp_emoji) if hp_emoji is not None else "<a:fr_headphone:1586007307018440714>"

    async def set_voice_channel_status(self, channel: Optional[discord.VoiceChannel], status: str):
        if not channel or not isinstance(channel, discord.VoiceChannel):
            return
        route = discord.http.Route('PUT', '/channels/{channel_id}/voice-status', channel_id=channel.id)
        # Strip old leading unicode symbols so fr_headphone renders cleanly on the left
        clean_status = status.lstrip("✦♪♫🎵🎧 ").strip()[:440]
        hp_markup = self._get_headphone_markup(channel.guild)

        # Discord's PUT /channels/{id}/voice-status only reads `status` (it silently ignores
        # emoji_id/emoji_name with 204), so embed the custom emoji markup directly in `status`.
        for label, payload in (
            ("custom", {'status': f"{hp_markup} {clean_status}"[:500]}),
            ("unicode", {'status': f"🎧 {clean_status}"[:500]}),
        ):
            try:
                await self.bot.http.request(route, json=payload)
                return
            except Exception as e:
                if label == "custom":
                    print(f"[Music] VC status custom emoji rejected, falling back to 🎧: {e}")
                continue

    async def clear_voice_channel_status(self, channel: Optional[discord.VoiceChannel]):
        if not channel or not isinstance(channel, discord.VoiceChannel):
            return
        try:
            route = discord.http.Route('PUT', '/channels/{channel_id}/voice-status', channel_id=channel.id)
            await self.bot.http.request(route, json={'status': '', 'emoji_name': None, 'emoji_id': None})
        except Exception:
            pass

    def _detect_language(self, title: str) -> str:
        t = title.lower()
        if HINDI_SCRIPT_RE.search(title):
            return "hindi"
        if PUNJABI_SCRIPT_RE.search(title):
            return "punjabi"
        if KOREAN_SCRIPT_RE.search(title):
            return "kpop"
        if JAPANESE_SCRIPT_RE.search(title):
            return "japanese"
        if KPOP_ARTISTS_RE.search(t):
            return "kpop"
        if JAPANESE_ARTISTS_RE.search(t):
            return "japanese"
        if PUNJABI_ARTISTS_RE.search(t) or PUNJABI_ROMAN_WORDS_RE.search(t):
            return "punjabi"
        if INDIAN_ARTISTS_RE.search(t):
            return "hindi"
        if INDIAN_LABELS_KEYWORDS_RE.search(t):
            if 'punjabi' in t or 'bhangra' in t:
                return "punjabi"
            return "hindi"
        if HINDI_ROMAN_WORDS_RE.search(t):
            return "hindi"
        return "english"

    def _extract_artist_and_title(self, raw_title: str, uploader: str = "") -> Tuple[Optional[str], str]:
        junk = r'(?i)\b(official|music|video|audio|lyrics|lyric|hd|4k|remastered|song|track|full\s+song|visualizer|feat\.?|ft\.?)\b'

        def _pick_known_artist(text: str) -> Optional[str]:
            if not text:
                return None
            m = PUNJABI_ARTISTS_RE.search(text) or INDIAN_ARTISTS_RE.search(text)
            return m.group(0).title() if m else None

        if "|" in raw_title:
            parts = [p.strip() for p in raw_title.split("|") if p.strip()]
            title_part = re.sub(junk, '', re.sub(r'[\(\[\{].*?[\)\]\}]', '', parts[0])).strip()
            if " - " in title_part:
                title_part = title_part.split(" - ")[0].strip()

            artist_part = None
            for p in parts[1:]:
                artist_part = _pick_known_artist(p)
                if artist_part:
                    break
            if not artist_part and uploader and uploader.lower() not in ("jiosaavn", "youtube", "soundcloud", "various artists"):
                artist_part = uploader.split(",")[0].strip()
            if not artist_part and len(parts) > 1:
                artist_part = re.sub(junk, '', re.sub(r'[\(\[\{].*?[\)\]\}]', '', parts[-1])).strip()
            return artist_part, title_part

        cleaned = re.sub(r'[\(\[\{].*?[\)\]\}]', '', raw_title).strip()
        cleaned = re.sub(junk, '', cleaned).strip()

        if " - " in cleaned:
            parts = [p.strip() for p in cleaned.split(" - ") if p.strip()]
            # Format from JioSaavn: "Song Title - Artist 1, Artist 2 - Album"
            if uploader.lower() == "jiosaavn" or len(parts) >= 3:
                title_cand = parts[0]
                artist_cand = _pick_known_artist(parts[1]) or parts[1].split(",")[0].strip()
                return artist_cand, title_cand
            # Format: "Artist - Title" or "Title - Artist"
            p0_known = _pick_known_artist(parts[0])
            p1_known = _pick_known_artist(parts[1])
            if p1_known and not p0_known:
                return p1_known, parts[0]
            return p0_known or parts[0], parts[1]

        if uploader and uploader.lower() not in ("jiosaavn", "youtube", "soundcloud", "various artists"):
            return uploader.split(",")[0].strip(), cleaned
        return None, cleaned

    def _detect_song_features(self, title: str, uploader: str = "") -> Tuple[Optional[str], str, Optional[str]]:
        t = f"{title} {uploader}".lower()
        detected_mood = None
        for mood, pattern in AUTOPLAY_MOOD_PATTERNS.items():
            if pattern.search(t):
                detected_mood = mood
                break
        detected_lang = self._detect_language(f"{title} {uploader}")
        artist, _ = self._extract_artist_and_title(title, uploader=uploader)
        return detected_mood, detected_lang, artist

    @staticmethod
    def _contains_url_spam(text: str) -> bool:
        """Detect spammy upload titles/channels containing raw URLs (e.g. youtube.com links pasted as track names)."""
        low = (text or "").lower()
        return any(tok in low for tok in ("http://", "https://", "youtube.com", "youtu.be", "www.", "watch?v="))

    @staticmethod
    def _itunes_canonical_lookup(query: str) -> Optional[Tuple[str, str, int]]:
        """Resolve canonical (artist, track, duration_sec) from global iTunes catalog for ambiguous searches."""
        try:
            q_clean = re.sub(r'\b(song|songs|official|video|audio|lyrics|mp3|full)\b', '', query, flags=re.IGNORECASE).strip() or query.strip()
            q_low = query.lower()
            bad_edits = ('remix', 'slowed', 'reverb', 'sped up', 'nightcore', 'karaoke', 'instrumental', 'kidz bop', 'tribute', 'lullaby', 'cover', 'ringtone')
            for country in ("US", "IN"):
                url = f"https://itunes.apple.com/search?term={urllib.parse.quote(q_clean)}&country={country}&media=music&entity=song&limit=8"
                req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
                with urllib.request.urlopen(req, timeout=3.5) as resp:
                    results = json.loads(resp.read().decode('utf-8')).get('results', [])
                for item in results:
                    t_name = (item.get('trackName') or '').strip()
                    a_name = (item.get('artistName') or '').strip()
                    dur_s = int((item.get('trackTimeMillis') or 0) / 1000)
                    if not t_name or not a_name or dur_s < 45:
                        continue
                    t_low = t_name.lower()
                    if any(b in t_low and b not in q_low for b in bad_edits):
                        continue
                    if any(b in a_name.lower() for b in ('kidz bop', 'karaoke', 'lullaby', 'tribute')):
                        continue
                    return (a_name, t_name, dur_s)
        except Exception:
            pass
        return None

    @staticmethod
    def _itunes_artist_hits(artist: str, clean_norm: str, history: set) -> list:
        """Fetch popular global tracks by an artist for clean Western/Pop Autoplay fallback."""
        hits = []
        if not artist:
            return hits
        try:
            url = f"https://itunes.apple.com/search?term={urllib.parse.quote(artist)}&media=music&entity=song&limit=15"
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=4) as resp:
                results = json.loads(resp.read().decode('utf-8')).get('results', [])
            seen = set()
            for item in results:
                t_name = (item.get('trackName') or '').strip()
                a_name = (item.get('artistName') or '').strip()
                dur_s = int((item.get('trackTimeMillis') or 0) / 1000)
                if not t_name or not a_name or dur_s < 90 or dur_s > 480:
                    continue
                if any(b in t_name.lower() for b in ('remix', 'slowed', 'sped up', 'nightcore', 'instrumental', 'karaoke', 'acoustic', 'live')):
                    continue
                t_norm = re.sub(r'[^a-z0-9]', '', t_name.lower())
                if not t_norm or t_norm in seen or (len(clean_norm) >= 4 and clean_norm in t_norm):
                    continue
                combo = f"{a_name} - {t_name}"
                if combo in history or t_name in history:
                    continue
                seen.add(t_norm)
                hits.append({'title': combo, 'artist': a_name, 'track': t_name, 'duration': dur_s})
        except Exception:
            pass
        return hits

    @staticmethod
    def _is_script_mismatch(seed_title: str, seed_lang: str, cand_title: str, cand_lang: str) -> bool:
        """Reject candidates in unrelated scripts (e.g. Cyrillic/Russian spam during Hindi/English playback)."""
        if CYRILLIC_SCRIPT_RE.search(cand_title) and not CYRILLIC_SCRIPT_RE.search(seed_title):
            return True
        if ARABIC_SCRIPT_RE.search(cand_title) and not ARABIC_SCRIPT_RE.search(seed_title):
            return True
        if KOREAN_SCRIPT_RE.search(cand_title) and seed_lang != "kpop":
            return True
        if JAPANESE_SCRIPT_RE.search(cand_title) and seed_lang != "japanese":
            return True
        if seed_lang in ("hindi", "punjabi") and cand_lang not in ("hindi", "punjabi"):
            # Allow unlabeled tracks only if they match known Indian/Punjabi cues, block unrelated foreign tracks
            return True
        return False

    def _flat_search_sync(self, query: str, playlist_end: int = 12) -> list:
        opts = {
            'extract_flat': 'in_playlist',
            'quiet': True,
            'no_warnings': True,
            'playlistend': playlist_end,
            'http_headers': DEFAULT_HEADERS,
            'socket_timeout': 6
        }
        cookie_path = get_cookie_file()
        if cookie_path and os.path.isfile(cookie_path) and os.path.getsize(cookie_path) > 0:
            opts['cookiefile'] = cookie_path
        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(query, download=False)
                if not info:
                    return []
                if 'entries' in info:
                    return [e for e in info['entries'] if e]
                return [info]
        except Exception as e:
            print(f"[Music Autoplay Flat Search Error] {e}")
            return []

    def _saavn_autoplay_search_sync(self, queries: list, clean_norm: str, history: set, banned_terms: list) -> list:
        """Fast native JioSaavn search returning verified 320kbps candidates matching mood/artist/language."""
        out = []
        seen_ids = set()
        for q in queries:
            if not q:
                continue
            try:
                url = f"https://www.jiosaavn.com/api.php?__call=search.getResults&_format=json&_marker=0&api_version=4&ctx=web6dot0&q={urllib.parse.quote(q)}&n=10&p=1"
                req = urllib.request.Request(url, headers=DEFAULT_HEADERS)
                with urllib.request.urlopen(req, timeout=5) as resp:
                    results = json.loads(resp.read().decode('utf-8')).get('results', [])
                for item in results:
                    sid = item.get('id')
                    if not sid or sid in seen_ids:
                        continue
                    seen_ids.add(sid)
                    raw_t = item.get('title', '')
                    clean_t = raw_t.replace('&quot;', '"').replace('&#039;', "'").replace('&amp;', '&').strip()
                    artists = (item.get('subtitle') or '').strip()
                    full_title = f"{clean_t} - {artists}" if artists else clean_t
                    if not clean_t or full_title in history or clean_t in history:
                        continue
                    more = item.get('more_info', {})
                    enc_url = more.get('encrypted_media_url')
                    if not enc_url:
                        continue
                    dur = int(more.get('duration', 0) or 0)
                    if dur and (dur < 90 or dur > 480):
                        continue
                    low = full_title.lower()
                    if any(bt in low for bt in banned_terms):
                        continue
                    cand_norm = re.sub(r'[^a-z0-9]', '', clean_t.lower())
                    if len(clean_norm) >= 4 and clean_norm in cand_norm:
                        continue
                    allow_320 = more.get('320kbps') in (True, "true", "True")
                    stream_url = decrypt_saavn_url(enc_url, allow_320=allow_320)
                    if not stream_url:
                        continue
                    plays = int(item.get('play_count') or 0)
                    out.append({
                        'title': full_title,
                        'url': stream_url,
                        'webpage_url': item.get('perma_url') or stream_url,
                        'duration': dur,
                        'thumbnail': (item.get('image') or '').replace('150x150', '500x500'),
                        'uploader': artists,
                        'plays': plays,
                        'language': (item.get('language') or '').lower(),
                    })
            except Exception as ex:
                print(f"[Autoplay Saavn Note] {ex}")
        out.sort(key=lambda x: x.get('plays', 0), reverse=True)
        return out

    async def _find_autoplay_track(self, last_song: Song, guild_id: int) -> Optional[Song]:
        """Picks matching tracks strictly locked to seed song language/mood/artist, blocking foreign/spam tracks."""
        state = self.get_state(guild_id)
        last_up = getattr(last_song, "uploader", "") or ""
        mood, lang, artist = self._detect_song_features(last_song.title, uploader=last_up)
        extracted_artist, core_title = self._extract_artist_and_title(last_song.title, uploader=last_up)
        if not artist and extracted_artist:
            artist = extracted_artist
        if not core_title or len(core_title) < 2:
            core_title = last_song.title

        clean_norm = re.sub(r'[^a-z0-9]', '', core_title.lower())
        history = set(state.get("autoplay_history", []))
        candidates = []

        banned_terms = [
            'how i made', 'how to', 'tutorial', 'making of', 'behind the scenes',
            'interview', 'reaction', 'reacting', 'breakdown', 'vlog', 'review',
            'podcast', 'teaser', 'trailer', 'short film', 'documentary', 'episode',
            'prank', 'challenge', 'roast', 'drama', 'gaming', 'gameplay',
            'tiktok', 'reels', 'highlight', 'twitch', 'stream', 'compilation', 'jukebox',
            'lyrics', 'lyric', 'lyrical', 'animated', 'animation', 'mashup', 'cover',
            'status', 'shorts', 'ringtone', 'karaoke', 'instrumental', 'slowed', 'reverb', 'sped up',
            '18+', 'nsfw', 'explicit', 'uncensored', 'hot video', 'sexy', 'vulgar',
            'leaked', 'bhabhi', 'erotic', 'onlyfans', 'porn', 'xxx', 'adult', 'nude',
            'naked', 'bikini', 'kiss scene', 'bed scene', 'hot scene', 'sensual',
            'bold scene', 'web series', 'ullu', 'kooku', 'softcore', 'hardcore'
        ]

        def _is_valid_entry(entry: dict) -> bool:
            t_name = entry.get("title") or ""
            if not t_name or t_name in history or self._contains_url_spam(t_name):
                return False
            dur = entry.get("duration") or 0
            if dur and (dur < 90 or dur > 480):
                return False
            uploader = (entry.get("uploader") or entry.get("channel") or "").lower()
            if self._contains_url_spam(uploader):
                return False
            combined = f"{t_name.lower()} {uploader}"
            if any(bt in combined for bt in banned_terms):
                return False
            cand_norm = re.sub(r'[^a-z0-9]', '', t_name.lower())
            if len(clean_norm) >= 4 and clean_norm in cand_norm:
                return False
            cand_lang = self._detect_language(combined)
            if self._is_script_mismatch(last_song.title, lang, t_name, cand_lang):
                return False
            return True

        is_desi = lang in ("hindi", "punjabi")

        # 1. Primary: YouTube Native Music Mix Radio (RD<video_id>) when seed came from YouTube
        yt_id_match = re.search(r'(?:v=|youtu\.be/)([a-zA-Z0-9_-]{11})', last_song.webpage_url or "")
        if yt_id_match:
            vid_id = yt_id_match.group(1)
            mix_url = f"https://www.youtube.com/watch?v={vid_id}&list=RD{vid_id}"
            try:
                mix_entries = await asyncio.to_thread(self._flat_search_sync, mix_url, 15)
                for entry in mix_entries:
                    if entry.get("id") == vid_id:
                        continue
                    if _is_valid_entry(entry):
                        candidates.append(entry)
            except Exception as mix_err:
                print(f"[Autoplay Mix Error] {mix_err}")

        # 2. For Desi tracks (or when YouTube Mix had few/no valid matches), try JioSaavn direct mood/artist first
        if is_desi and len(candidates) < 2:
            saavn_queries = []
            if artist:
                saavn_queries.append(artist)
            saavn_queries.append(f"{mood or 'sad'} {lang} songs" if lang == "hindi" else f"{artist or 'top'} punjabi songs")
            if mood == "sad" or not mood:
                saavn_queries.append("arijit singh atif aslam sad hindi")
            saavn_hits = await asyncio.to_thread(self._saavn_autoplay_search_sync, saavn_queries, clean_norm, history, banned_terms)
            saavn_hits = [h for h in saavn_hits if not self._is_script_mismatch(last_song.title, lang, h['title'], self._detect_language(h['title']))]
            if saavn_hits:
                pick = random.choice(saavn_hits[:min(6, len(saavn_hits))])
                return Song(
                    title=pick['title'],
                    url=pick['url'],
                    webpage_url=pick['webpage_url'],
                    duration=pick['duration'],
                    requester=self.bot.user,
                    thumbnail=pick['thumbnail'],
                    is_autoplay=True,
                    uploader=pick.get('uploader', '')
                )

        # 3. Fallback: Targeted Official Audio / Topic YouTube Search
        if len(candidates) < 3:
            queries = []
            if artist:
                queries.append(f"{artist} official audio topic")
            if is_desi:
                queries.append(f"top {lang} {mood or 'sad'} songs official audio")
            else:
                queries.append(f"top {mood or 'pop'} songs official audio topic")

            for q in queries:
                try:
                    results = await asyncio.to_thread(self._flat_search_sync, f"ytsearch10:{q}", 10)
                    for entry in results:
                        if _is_valid_entry(entry):
                            candidates.append(entry)
                    if len(candidates) >= 5:
                        break
                except Exception as search_ex:
                    print(f"[Autoplay Search Error for '{q}'] {search_ex}")

        # 4. Extract & verify matching candidates (never pass URL without title_hint)
        candidate_pool = list(candidates[:8])
        random.shuffle(candidate_pool)
        for chosen_entry in candidate_pool:
            vid_id = chosen_entry.get("id")
            track_target = f"https://www.youtube.com/watch?v={vid_id}" if vid_id else (chosen_entry.get("url") or chosen_entry.get("title"))
            title_hint = chosen_entry.get("title") or ""
            try:
                info = await self.extract_audio_info(track_target, title_hint=title_hint)
                if not info or not info.get("url"):
                    continue

                if (info.get("age_limit") or 0) > 0:
                    continue

                categories = [c.lower() for c in (info.get("categories") or [])]
                if categories and "music" not in categories:
                    continue

                info_title = info.get("title") or ""
                info_uploader = info.get("uploader") or info.get("channel") or ""
                if self._contains_url_spam(info_title) or self._contains_url_spam(info_uploader):
                    continue
                if any(bt in f"{info_title.lower()} {info_uploader.lower()}" for bt in banned_terms):
                    continue
                cand_lang = self._detect_language(f"{info_title} {info_uploader}")
                if self._is_script_mismatch(last_song.title, lang, info_title, cand_lang):
                    continue

                return Song(
                    title=info_title,
                    url=info["url"],
                    webpage_url=info.get("webpage_url", track_target),
                    duration=info.get("duration", 0),
                    requester=self.bot.user,
                    thumbnail=info.get("thumbnail") or chosen_entry.get("thumbnail"),
                    is_autoplay=True,
                    uploader=info_uploader
                )
            except Exception as ex:
                print(f"[Autoplay Extract Note] {ex}")
                continue

        # 5. Clean Western/Pop Artist Hit Fallback (prevents YouTube-less VMs from stalling or picking random spam)
        if not is_desi and artist:
            it_hits = await asyncio.to_thread(self._itunes_artist_hits, artist, clean_norm, history)
            random.shuffle(it_hits)
            for hit in it_hits[:4]:
                try:
                    info = await self.extract_audio_info(f"{hit['artist']} {hit['track']}")
                    if info and info.get("url") and not self._contains_url_spam(info.get("title", "")):
                        return Song(
                            title=info["title"],
                            url=info["url"],
                            webpage_url=info.get("webpage_url", info["url"]),
                            duration=info.get("duration", hit["duration"]),
                            requester=self.bot.user,
                            thumbnail=info.get("thumbnail"),
                            is_autoplay=True,
                            uploader=info.get("uploader", hit["artist"])
                        )
                except Exception:
                    continue

        return None

    @staticmethod
    def enqueue_user_song(state: dict, song: Song) -> int:
        """Prioritize human-requested tracks ahead of unplayed Autoplay suggestions and enforce queue cap."""
        state["queue"] = [s for s in state.get("queue", []) if not getattr(s, "is_autoplay", False)]
        if len(state["queue"]) >= MAX_QUEUE_SIZE:
            raise ValueError(f"Queue limit reached ({MAX_QUEUE_SIZE} tracks max).")
        state["queue"].append(song)
        return len(state["queue"])

    async def ensure_autoplay_queued(self, guild_id: int):
        """Quietly pre-fetches the next matching autoplay track right before current playback ends."""
        state = self.get_state(guild_id)
        guild = self.bot.get_guild(guild_id)
        if not guild or not guild.voice_client or not guild.voice_client.is_connected():
            return
        if not state.get("autoplay") or state.get("_stopping"):
            return
        if state.get("queue") or state.get("_fetching_autoplay"):
            return

        ref_song = state.get("current") or state.get("last_played")
        if not ref_song:
            return

        state["_fetching_autoplay"] = True
        try:
            print(f"[Music Autoplay] Pre-fetching next recommendation for guild {guild_id} based on '{ref_song.title}'...")
            next_song = await self._find_autoplay_track(ref_song, guild_id)
            vc = guild.voice_client
            if state.get("queue") or not state.get("autoplay") or state.get("_stopping") or not vc or not vc.is_connected():
                return
            if next_song:
                next_song.is_autoplay = True
                state["queue"].append(next_song)
                print(f"[Music Autoplay] Silently queued next song: '{next_song.title}' (queue length: {len(state['queue'])})")

                if not state.get("_starting_playback") and (state.get("current") is None or not (vc.is_playing() or vc.is_paused())):
                    self.play_next(guild_id, expected_token=state.get("_play_token"))
                else:
                    if not next_song.url or next_song.url == next_song.webpage_url:
                        asyncio.create_task(self._prefetch_next_track(guild_id))
                    asyncio.create_task(self.refresh_now_playing_card(guild_id))
            else:
                print(f"[Music Autoplay] No similar tracks found for '{ref_song.title}'.")
                if vc and vc.channel and (state.get("current") is None and not vc.is_playing()):
                    await self.clear_voice_channel_status(vc.channel)
        except Exception as e:
            print(f"[Music Autoplay Error in ensure_autoplay_queued] {e}")
        finally:
            state["_fetching_autoplay"] = False

    async def _prefetch_next_track(self, guild_id: int):
        """Silently pre-resolve ONLY queue[0] right before the current song ends (zero OOM risk).

        Covers lazy Spotify/playlist tracks, Autoplay tracks, and queued search queries/URLs so
        transitions drop from ~8s down to ~0.5-1s while sharing the exact same single lookup.
        """
        state = self.get_state(guild_id)
        if state.get("_stopping") or state.get("_prefetching_next"):
            return
        queue = state.get("queue") or []
        if not queue:
            return
        next_song = queue[0]
        if next_song.url and next_song.url != next_song.webpage_url:
            return  # already has a live resolved stream URL
        target_query = next_song.webpage_url or next_song.title
        if not target_query:
            return

        state["_prefetching_next"] = True
        try:
            info = await self.extract_audio_info(
                target_query,
                required_artist=getattr(next_song, "uploader", None) or None,
            )
            if not info or not info.get("url"):
                return
            if state.get("_stopping"):
                return
            # Only mutate the song object if it's still queued (cache stays warm either way)
            if next_song in (state.get("queue") or []):
                next_song.url = info["url"]
                if info.get("webpage_url"):
                    next_song.webpage_url = info["webpage_url"]
                if info.get("title"):
                    next_song.title = info["title"]
                if not next_song.thumbnail:
                    next_song.thumbnail = info.get("thumbnail")
                if not next_song.duration:
                    next_song.duration = info.get("duration", 0)
                if not getattr(next_song, "uploader", ""):
                    next_song.uploader = info.get("uploader", "")
                print(f"[Music Prefetch] Pre-resolved next track for instant transition: '{next_song.title}'")
        except Exception as pf_err:
            print(f"[Music Prefetch] Note for '{next_song.title}': {pf_err}")
        finally:
            state["_prefetching_next"] = False

    async def _handle_autoplay(self, guild_id: int, last_song: Song = None):
        if last_song:
            state = self.get_state(guild_id)
            state["last_played"] = last_song
        await self.ensure_autoplay_queued(guild_id)

    def get_ffmpeg_options(self, guild_id: int, seek_seconds: int = 0, stream_url: str = "", extra_gain: float = 1.0):
        state = self.get_state(guild_id)
        f_key = state.get("filter", "studio")
        return get_ffmpeg_options(f_key, seek_seconds=seek_seconds, stream_url=stream_url, extra_gain=extra_gain)

    def get_resp(self, guild_id: int, key: str, default: str, **kwargs) -> str:
        gid_str = str(guild_id)
        msg = db.custom_responses.get(gid_str, {}).get(key, default)
        for k, v in kwargs.items():
            msg = msg.replace(f"{{{k}}}", str(v))
        return msg

    async def fetch_suggestions(self, query: str):
        if not query or len(query.strip()) < 2:
            return []
        try:
            encoded = urllib.parse.quote(query.strip())
            url = f"https://suggestqueries.google.com/complete/search?client=firefox&ds=yt&q={encoded}"
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'})
            loop = asyncio.get_event_loop()

            def do_fetch():
                with urllib.request.urlopen(req, timeout=1.8) as resp:
                    data = json.loads(resp.read().decode('utf-8'))
                    return data[1] if len(data) > 1 else []

            suggestions = await loop.run_in_executor(None, do_fetch)
            choices = []
            for s in suggestions[:15]:
                name = s[:100]
                choices.append(app_commands.Choice(name=name, value=name))
            return choices
        except Exception:
            return []

    def _evict_dead_url(self, query_or_url: str = "", bad_url: str = ""):
        """Remove expired/403 CDN entries from both track and YT stream caches so retries re-resolve."""
        q_key = (query_or_url or "").strip().lower()
        if q_key:
            self._track_cache.pop(q_key, None)
            _YT_STREAM_CACHE.pop(q_key, None)
            vid = _extract_yt_vid_id(query_or_url)
            if vid:
                _YT_STREAM_CACHE.pop(vid, None)
        if bad_url:
            for k in [k for k, v in self._track_cache.items() if isinstance(v[1], dict) and v[1].get("url") == bad_url]:
                self._track_cache.pop(k, None)
            for k in [k for k, v in _YT_STREAM_CACHE.items() if isinstance(v[1], dict) and v[1].get("url") == bad_url]:
                _YT_STREAM_CACHE.pop(k, None)

    async def extract_audio_info(self, query: str, title_hint: Optional[str] = None, required_artist: Optional[str] = None):
        """Extract high-fidelity stream URL prioritizing original studio tracks with fast source routing."""
        cache_key = (query or "").strip().lower()
        now = time.time()
        cached = self._track_cache.get(cache_key)
        if cached and cached[0] > now:
            return dict(cached[1])

        loop = asyncio.get_event_loop()
        yt_in_cooldown = now < self._yt_cooldown_until

        def _extract():
            is_url = query.startswith("http://") or query.startswith("https://")
            if is_url:
                safe_ok, safe_err = is_safe_public_url(query)
                if not safe_ok:
                    raise ValueError(safe_err)
            is_yt_url = is_url and ("youtube.com" in query.lower() or "youtu.be" in query.lower())
            cookie_path = get_cookie_file()
            format_chain = 'bestaudio[acodec=opus][abr>=110]/bestaudio[abr>=128]/bestaudio[acodec=opus]/bestaudio[ext=webm]/bestaudio[ext=m4a]/bestaudio/best'
            active_cookie_path = cookie_path if (cookie_path and os.path.isfile(cookie_path) and os.path.getsize(cookie_path) > 0) else None

            DIRECT_AUDIO_EXTS = ('.mp3', '.m4a', '.wav', '.aac', '.ogg', '.flac', '.opus', '.m3u8')
            if is_url and any(query.lower().split('?')[0].endswith(ext) for ext in DIRECT_AUDIO_EXTS):
                clean_name = query.split('/')[-1].split('?')[0]
                return {
                    'title': clean_name or 'Direct Audio Stream',
                    'url': query,
                    'webpage_url': query,
                    'duration': 0,
                    'thumbnail': None,
                    'age_limit': 0,
                    'uploader': '',
                    'channel': '',
                    'categories': ['Music']
                }

            def _extract_saavn(search_text, required_artist: Optional[str] = None, min_plays: int = 0):
                try:
                    clean_query = re.sub(r'\b(song|songs|video|audio|mp3|official track|track)\b', '', search_text, flags=re.IGNORECASE).strip()
                    clean_query = re.sub(r'\bjho\b', 'jo', clean_query, flags=re.IGNORECASE)
                    if not clean_query:
                        clean_query = search_text.strip()

                    url = f"https://www.jiosaavn.com/api.php?__call=search.getResults&_format=json&_marker=0&api_version=4&ctx=web6dot0&q={urllib.parse.quote(clean_query)}&n=10&p=1"
                    req = urllib.request.Request(url, headers=DEFAULT_HEADERS)
                    with urllib.request.urlopen(req, timeout=5) as resp:
                        content = resp.read().decode('utf-8')
                        data = json.loads(content)
                        results = data.get('results', [])
                        if not results:
                            return None

                        stop_words = {'song', 'songs', 'video', 'audio', 'mp3', 'track', 'full', 'official'}
                        q_words = [w.lower() for w in re.findall(r'\w+', search_text) if w.lower() not in stop_words]
                        if not q_words:
                            q_words = [w.lower() for w in re.findall(r'\w+', search_text)]
                        req_art_words = [w.lower() for w in re.findall(r'\w+', required_artist or "") if len(w) >= 2]

                        best_candidate = None
                        best_score = -999

                        for item in results:
                            raw_t = item.get('title', '')
                            clean_t = raw_t.replace('&quot;', '"').replace('&#039;', "'").replace('&amp;', '&')
                            if self._contains_url_spam(clean_t):
                                continue
                            more_i = item.get('more_info', {})
                            if not more_i.get('encrypted_media_url'):
                                continue
                            dur_i = int(more_i.get('duration', 0) or 0)
                            if dur_i and dur_i < 45:
                                continue
                            plays = 0
                            try:
                                plays = int(item.get('play_count') or 0)
                            except Exception:
                                plays = 0
                            if min_plays > 0 and plays < min_plays:
                                continue
                            sub = item.get('subtitle', '')
                            album = more_i.get('album', '')
                            full_text = f"{clean_t} {sub} {album}".lower()

                            if req_art_words and not any(aw in full_text for aw in req_art_words):
                                continue

                            if not self.matches_core_query(clean_t, full_text, q_words):
                                continue
                            matched_words = [w for w in q_words if w in full_text]
                            if not matched_words:
                                continue
                            # Reject wrong-singer remakes/covers when query includes extra words (e.g. singer name):
                            # e.g. "Dil Diyan Gallan Atif Aslam" must not accept B-Praak (only 3/5 words matched).
                            if len(q_words) >= 4 and (len(matched_words) / len(q_words)) < 0.85:
                                continue

                            score = len(matched_words) * 20
                            if plays > 0:
                                score += min(32, int(math.log10(plays) * 5))
                            score += self.score_variant_adjustment(full_text, search_text)

                            clean_base = re.sub(r'[\(\[].*?[\)\]]', '', clean_t).strip().lower()
                            if clean_base == clean_query.lower():
                                score += 55
                            elif clean_query.lower() in clean_base:
                                score += 15

                            if score > best_score:
                                best_score = score
                                best_candidate = item

                        if not best_candidate or best_score < 65:
                            print(f"[Music] Saavn skipped low-confidence match (score {best_score} < 65) for: '{search_text}'.")
                            return None

                        more = best_candidate.get('more_info', {})
                        enc_url = more.get('encrypted_media_url')
                        if not enc_url:
                            return None

                        allow_320 = more.get('320kbps') in (True, "true", "True")
                        stream_url = decrypt_saavn_url(enc_url, allow_320=allow_320)
                        if not stream_url:
                            return None

                        raw_title = best_candidate.get('title', 'Unknown Track')
                        clean_title = raw_title.replace('&quot;', '"').replace('&#039;', "'").replace('&amp;', '&')
                        artists = best_candidate.get('subtitle', '')
                        dur = int(more.get('duration', 0))
                        img = best_candidate.get('image', '').replace('150x150', '500x500')
                        perma = best_candidate.get('perma_url', '')

                        print(f"[Music] Saavn resolved match: {clean_title} ({artists}) | Score: {best_score} | 320kbps CDN Stream")
                        return {
                            'title': f"{clean_title} - {artists}" if artists else clean_title,
                            'url': stream_url,
                            'webpage_url': perma or stream_url,
                            'duration': dur,
                            'thumbnail': img,
                            'age_limit': 0,
                            'uploader': artists,
                            'channel': 'JioSaavn',
                            'categories': ['Music']
                        }
                except Exception as saavn_err:
                    print(f"[Music] Saavn extraction error: {saavn_err}")
                    return None

            def _extract_sc(search_text, required_artist: Optional[str] = None, expected_dur: int = 0):
                sc_flat_opts = {
                    'extract_flat': 'in_playlist',
                    'quiet': True,
                    'no_warnings': True,
                    'ignoreerrors': True,
                    'socket_timeout': 4,
                }
                sc_stream_opts = {
                    'format': 'bestaudio[protocol^=http][protocol!*=m3u8][abr>=128]/bestaudio[abr>=128]/bestaudio[protocol^=http][protocol!*=m3u8]/bestaudio/best',
                    'noplaylist': True,
                    'quiet': True,
                    'no_warnings': True,
                    'ignoreerrors': True,
                    'socket_timeout': 4,
                }
                q_lower = search_text.lower()
                stop_words = {'song', 'songs', 'video', 'audio', 'mp3', 'track', 'full', 'official'}
                q_words = [w.lower() for w in re.findall(r'\w+', search_text) if w.lower() not in stop_words]
                if not q_words:
                    q_words = [w.lower() for w in re.findall(r'\w+', search_text)]
                req_art_words = [w.lower() for w in re.findall(r'\w+', required_artist or "") if len(w) >= 2]
                allow_cyr = bool(CYRILLIC_SCRIPT_RE.search(search_text))
                allow_arab = bool(ARABIC_SCRIPT_RE.search(search_text))

                with yt_dlp.YoutubeDL(sc_flat_opts) as sc_ydl:
                    info = sc_ydl.extract_info(f"scsearch10:{search_text}", download=False)
                    entries = info.get('entries', []) if info and 'entries' in info else ([info] if info else [])
                if not entries:
                    return None

                scored = []
                for entry in entries:
                    if not entry:
                        continue
                    raw_title = entry.get('title') or ''
                    raw_up = entry.get('uploader') or ''
                    if not raw_title or self._contains_url_spam(raw_title) or self._contains_url_spam(raw_up):
                        continue
                    if not allow_cyr and CYRILLIC_SCRIPT_RE.search(raw_title):
                        continue
                    if not allow_arab and ARABIC_SCRIPT_RE.search(raw_title):
                        continue
                    dur = entry.get('duration') or 0
                    dur_sec = int(dur / 1000) if dur > 10000 else int(dur)
                    # Reject SoundCloud 30s Go+ previews and ultra-long mixes
                    if dur_sec and dur_sec < 55:
                        continue
                    if dur_sec > 600 and "hour" not in q_lower:
                        continue

                    t_low = raw_title.lower()
                    u_low = raw_up.lower()
                    combined = f"{t_low} {u_low}"
                    if req_art_words and not any(aw in combined for aw in req_art_words):
                        continue

                    if not self.matches_core_query(raw_title, combined, q_words):
                        continue
                    matched = [w for w in q_words if w in combined]
                    if not matched:
                        continue
                    score = len(matched) * 25
                    clean_q_text = " ".join(q_words)
                    if clean_q_text and clean_q_text in t_low:
                        score += 25
                    if any(w in u_low for w in q_words):
                        score += 20
                    if expected_dur > 45 and dur_sec > 45 and abs(dur_sec - expected_dur) <= 25:
                        score += 20
                    score += self.score_variant_adjustment(combined, q_lower)
                    if score > -500:
                        scored.append((score, entry))

                scored.sort(key=lambda x: x[0], reverse=True)
                for _, cand in scored[:3]:
                    target_u = cand.get('webpage_url') or cand.get('url')
                    if not target_u:
                        continue
                    try:
                        with yt_dlp.YoutubeDL(sc_stream_opts) as ydl_s:
                            full = ydl_s.extract_info(target_u, download=False)
                        if full and full.get('url') and not self._contains_url_spam(full.get('title', '')):
                            dur = full.get('duration', 0)
                            dur_sec = int(dur / 1000) if dur > 10000 else int(dur)
                            if dur_sec and dur_sec < 55:
                                continue
                            print(f"[Music] SoundCloud resolved match: {full.get('title')} [{full.get('acodec', '?')} {full.get('abr', '?')}kbps]")
                            return {
                                'title': full.get('title', 'Unknown Track'),
                                'url': full.get('url'),
                                'webpage_url': full.get('permalink_url', full.get('webpage_url', target_u)),
                                'duration': dur_sec,
                                'thumbnail': full.get('thumbnail'),
                                'age_limit': 0,
                                'uploader': full.get('uploader', ''),
                                'channel': 'SoundCloud',
                                'categories': ['Music']
                            }
                    except Exception:
                        continue
                return None

            def _extract_yt(target, use_cookies=False, player_clients=None, ipv4_only=False):
                is_search = not (target.startswith("http://") or target.startswith("https://"))
                base_opts = {
                    'format': format_chain,
                    'noplaylist': True,
                    'quiet': True,
                    'no_warnings': True,
                    'geo_bypass': True,
                    'socket_timeout': 3.5
                }
                if ipv4_only:
                    base_opts['source_address'] = '0.0.0.0'
                if player_clients:
                    base_opts['extractor_args'] = {'youtube': {'player_client': player_clients}}

                # Prefer tiny QuickJS-ng (`qjs`, ~5 MB RAM) over heavy Deno V8 (~180-310 MB RAM)
                # so 1 GB free-tier VMs never swap-thrash mid-song. Wrap in low-priority + CPU 0.
                js_rts = {}
                for rt, bins in (
                    ('quickjs', ('qjs', 'quickjs')),
                    ('deno', ('deno',)),
                    ('node', ('node',)),
                    ('bun', ('bun',)),
                ):
                    rt_path = next((shutil.which(b) for b in bins if shutil.which(b)), None)
                    if rt_path:
                        js_rts[rt] = {'path': _get_lowprio_js_path(rt, rt_path)}
                        break
                if js_rts:
                    base_opts['js_runtimes'] = js_rts

                if use_cookies and active_cookie_path:
                    base_opts['cookiefile'] = active_cookie_path
                    if js_rts:
                        base_opts['remote_components'] = ['ejs:github']

                if not is_search:
                    vid_id = _extract_yt_vid_id(target)
                    cached_stream = _get_cached_yt_stream(vid_id) if vid_id else None
                    if cached_stream:
                        return cached_stream
                    with yt_dlp.YoutubeDL(base_opts) as ydl:
                        info = ydl.extract_info(target, download=False)
                        entries = info.get('entries', []) if info and 'entries' in info else ([info] if info else [])
                        if entries and entries[0] and entries[0].get('url'):
                            e = entries[0]
                            out = {
                                'title': e.get('title', 'Unknown Track'),
                                'url': e.get('url'),
                                'webpage_url': e.get('webpage_url', target),
                                'duration': e.get('duration', 0),
                                'thumbnail': e.get('thumbnail'),
                                'age_limit': e.get('age_limit', 0),
                                'uploader': e.get('uploader', ''),
                                'channel': e.get('channel', ''),
                                'categories': e.get('categories', []),
                            }
                            if vid_id:
                                _set_cached_yt_stream(vid_id, out)
                            return out
                    return None

                clean_query = target.replace('ytsearch1:', '').replace('ytsearch5:', '').strip()
                flat_opts = {
                    'extract_flat': 'in_playlist',
                    'quiet': True,
                    'no_warnings': True,
                    'noplaylist': True,
                    'socket_timeout': 3.5
                }
                if ipv4_only:
                    flat_opts['source_address'] = '0.0.0.0'
                if use_cookies and active_cookie_path:
                    flat_opts['cookiefile'] = active_cookie_path

                with yt_dlp.YoutubeDL(flat_opts) as ydl:
                    res = ydl.extract_info(f"ytsearch8:{clean_query}", download=False)
                    entries = res.get('entries', []) if res else []
                    if not entries:
                        return None

                q_lower = clean_query.lower()
                q_words = [w for w in re.findall(r'\w+', q_lower) if w not in ('song', 'video', 'audio', 'mp3', 'lyrics')]
                if not q_words:
                    q_words = re.findall(r'\w+', q_lower)

                scored_yt = []
                for rank_idx, entry in enumerate(entries):
                    if not entry or not entry.get('id'):
                        continue
                    raw_t = entry.get('title') or ''
                    if self._contains_url_spam(raw_t):
                        continue
                    dur = entry.get('duration') or 0
                    if dur and dur < 45 and 'short' not in q_lower:
                        continue
                    if dur and dur > 900 and not any(k in q_lower for k in ('hour', 'jukebox', 'mix', 'mashup', 'lofi')):
                        continue

                    t = raw_t.lower()
                    channel = (entry.get('channel') or entry.get('uploader') or '').lower()
                    if not self.matches_core_query(t, f"{t} {channel}", q_words):
                        continue

                    # Relevance first: exact phrase & title-word coverage + YouTube's native ranking order
                    clean_q_text = " ".join(q_words)
                    title_word_hits = sum(1 for w in q_words if w in t)
                    score = title_word_hits * 30
                    score += sum(15 for w in q_words if w in channel)
                    if clean_q_text and clean_q_text in t:
                        score += 75
                    if q_words and title_word_hits == len(q_words):
                        score += 60
                    # Gentle preference for YouTube's top-ranked hits (#0=+40 .. #7=+5)
                    score += max(0, 40 - (rank_idx * 5))

                    # Cap popularity bonus as a tie-breaker so viral unrelated songs can't override exact matches
                    views = 0
                    try:
                        views = int(entry.get('view_count') or 0)
                    except Exception:
                        views = 0
                    if views > 0:
                        score += min(24, int(math.log10(views) * 3))

                    # Award official/label bonus ONCE (never stack +22 five times on one wrong track)
                    if any(good in t or good in channel for good in ('official', 'vevo', 'topic', 'audio', 'video', 'coke studio', 't-series', 'sony', 'zee', 'yrf', 'tips')):
                        score += 22
                    score += self.score_variant_adjustment(f"{t} {channel}", q_lower)
                    scored_yt.append((score, entry))

                scored_yt.sort(key=lambda x: x[0], reverse=True)
                for _, best_entry in scored_yt[:2]:
                    best_id = best_entry.get('id')
                    cached_best = _get_cached_yt_stream(best_id) if best_id else None
                    if cached_best:
                        return cached_best
                    try:
                        with yt_dlp.YoutubeDL(base_opts) as ydl_stream:
                            info = ydl_stream.extract_info(f"https://www.youtube.com/watch?v={best_id}", download=False)
                        if info and info.get('url') and not ((info.get('age_limit') or 0) > 0):
                            out = {
                                'title': info.get('title', best_entry.get('title', 'Unknown Track')),
                                'url': info.get('url'),
                                'webpage_url': info.get('webpage_url', f"https://www.youtube.com/watch?v={best_id}"),
                                'duration': info.get('duration', 0),
                                'thumbnail': info.get('thumbnail') or best_entry.get('thumbnail'),
                                'age_limit': info.get('age_limit', 0),
                                'uploader': info.get('uploader', ''),
                                'channel': info.get('channel', ''),
                                'categories': info.get('categories', []),
                            }
                            if best_id:
                                _set_cached_yt_stream(best_id, out)
                            return out
                    except Exception as yt_item_err:
                        err_low = str(yt_item_err).lower()
                        if any(k in err_low for k in ('not a bot', 'requested format is not available', 'only images are available', 'needs to be reloaded', 'no player url available')):
                            raise
                        continue
                return None

            eff_required_artist = (required_artist or "").strip() or None
            search_title = query
            is_spotify = is_url and is_spotify_url(query)
            if is_spotify:
                sp_data = resolve_spotify_url(query)
                if sp_data and sp_data.get("search_query"):
                    search_title = sp_data["search_query"]
                    if not eff_required_artist and sp_data.get("artist"):
                        eff_required_artist = sp_data["artist"]
                    print(f"[Music] Spotify resolved metadata: '{search_title}'")
                else:
                    try:
                        clean_u = query.split('?')[0]
                        oe = f"https://open.spotify.com/oembed?url={urllib.parse.quote(clean_u)}"
                        req = urllib.request.Request(oe, headers=DEFAULT_HEADERS)
                        with urllib.request.urlopen(req, timeout=5) as r:
                            raw_title = json.loads(r.read().decode()).get('title', '')
                            if raw_title:
                                search_title = raw_title
                                print(f"[Music] Spotify oEmbed fallback resolved: '{search_title}'")
                    except Exception as oe_err:
                        print(f"[Music] Spotify oEmbed note: {oe_err}")

            search_target = query if (is_url and not is_spotify) else search_title

            indian_keywords = {
                'arijit', 'shreya', 'kumar', 'singh', 'sonu', 'atif', 'badshah', 'neha', 'kakkar',
                'jubin', 'nautiyal', 'diljit', 'dosanjh', 'sidhu', 'moosewala', 'ap dhillon',
                'bollywood', 'hindi', 'punjabi', 'bhojpuri', 'tamil', 'telugu', 'malayalam',
                'b praak', 'anuv jain', 'prateek kuhad', 'darshan raval', 'armaan malik', 'yo yo honey singh'
            }
            prelim_text = title_hint.strip() if title_hint else search_title
            prelim_is_indian = (not is_url or is_spotify) and (
                any(k in prelim_text.lower() for k in indian_keywords) or self._detect_language(prelim_text) in ("hindi", "punjabi")
            )

            # Fast path: JioSaavn 320kbps CDN returns official studio originals in ~0.3s for Indian queries
            saavn_checked = False
            if prelim_is_indian:
                saavn_checked = True
                saavn_fast = _extract_saavn(prelim_text, required_artist=eff_required_artist)
                if saavn_fast:
                    print(f"[Music] Fast-resolved via JioSaavn: {saavn_fast.get('title')}")
                    return saavn_fast

            yt_attempted = False
            yt_succeeded = False
            yt_saw_rate_limit = False
            _RL_MARKERS = ("not a bot", "429", "too many requests", "sign in to confirm")
            if not yt_in_cooldown:
                yt_attempted = True
                if active_cookie_path:
                    try:
                        res_cookie = _extract_yt(search_target, use_cookies=True)
                        if res_cookie:
                            yt_succeeded = True
                            print(f"[Music] Resolved via YouTube (authenticated): {res_cookie.get('title')}")
                            return res_cookie
                    except Exception as e_cook:
                        if any(mk in str(e_cook).lower() for mk in _RL_MARKERS):
                            yt_saw_rate_limit = True
                        print(f"[Music] YouTube cookie extraction note: {e_cook}")

                try:
                    yt_res = _extract_yt(search_target, use_cookies=False)
                    if yt_res:
                        yt_succeeded = True
                        print(f"[Music] Resolved via YouTube: {yt_res.get('title')}")
                        return yt_res
                except Exception as e1:
                    if any(mk in str(e1).lower() for mk in _RL_MARKERS):
                        yt_saw_rate_limit = True
                    print(f"[Music] YouTube extraction note: {e1}")

                # Single fast cookie-less Android client fallback over IPv4
                try:
                    yt_alt = _extract_yt(
                        search_target,
                        use_cookies=False,
                        player_clients=['android_sdkless', 'android_vr'],
                        ipv4_only=True
                    )
                    if yt_alt:
                        yt_succeeded = True
                        print(f"[Music] Resolved via YouTube (android client): {yt_alt.get('title')}")
                        return yt_alt
                except Exception as e_alt:
                    if any(mk in str(e_alt).lower() for mk in _RL_MARKERS):
                        yt_saw_rate_limit = True
                    print(f"[Music] YouTube alt client note: {e_alt}")

                if yt_attempted and not yt_succeeded and yt_saw_rate_limit:
                    # Only trip the global 5-min YouTube cooldown on actual rate-limit / bot-check errors,
                    # NOT when a single user pastes a deleted, private, or geo-blocked link.
                    self._yt_cooldown_until = time.time() + 300.0
                    print("[Music] YouTube rate-limited — routing directly to JioSaavn/SoundCloud for 5 minutes.")

            # CRITICAL: Never pass raw YouTube URLs into SoundCloud / JioSaavn keyword search
            fallback_text = title_hint.strip() if title_hint else search_title
            if is_yt_url and fallback_text.startswith(("http://", "https://")):
                try:
                    oe_url = f"https://www.youtube.com/oembed?url={urllib.parse.quote(query)}&format=json"
                    req_oe = urllib.request.Request(oe_url, headers=DEFAULT_HEADERS)
                    with urllib.request.urlopen(req_oe, timeout=4) as r_oe:
                        oe_data = json.loads(r_oe.read().decode('utf-8'))
                        if oe_data.get('title'):
                            fallback_text = oe_data['title'].strip()
                except Exception:
                    fallback_text = ""

            if not fallback_text or fallback_text.startswith(("http://", "https://")):
                raise Exception("YouTube stream unavailable right now and no fallback title could be resolved.")

            # Resolve canonical (Artist, Title, Duration) from global iTunes catalog when YouTube is unavailable
            # so SoundCloud/JioSaavn never pick unrelated songs (e.g. "FROSTY THE SNOWMAN" for "snowman").
            canon_query = fallback_text
            canon_artist = None
            canon_dur = 0
            if not is_url:
                try:
                    canon = self._itunes_canonical_lookup(fallback_text)
                    if canon:
                        c_art, c_track, c_dur = canon
                        orig_stop = {'song', 'songs', 'video', 'audio', 'mp3', 'track', 'full', 'official', 'lyrics'}
                        orig_words = [w.lower() for w in re.findall(r'\w+', fallback_text) if w.lower() not in orig_stop]
                        if self.matches_core_query(c_track, f"{c_track} {c_art}", orig_words):
                            canon_artist = c_art
                            canon_dur = int(c_dur or 0)
                            clean_c_track = re.sub(r'\s*\(From\s+["\'].*?["\']\)', '', c_track, flags=re.IGNORECASE).strip()
                            canon_query = f"{c_art} {clean_c_track}".strip()
                            print(f"[Music] Canonical match: '{fallback_text}' -> '{canon_query}' ({canon_dur}s)")
                except Exception as canon_err:
                    print(f"[Music] Canonical lookup note: {canon_err}")

            q_lower = fallback_text.lower()
            is_indian = any(k in q_lower for k in indian_keywords) or self._detect_language(fallback_text) in ("hindi", "punjabi")

            if is_indian:
                if not saavn_checked:
                    saavn_res = _extract_saavn(canon_query, required_artist=canon_artist)
                    if saavn_res:
                        print(f"[Music] Resolved via JioSaavn: {saavn_res.get('title')}")
                        return saavn_res
                try:
                    sc_res = _extract_sc(canon_query, required_artist=canon_artist, expected_dur=canon_dur)
                    if not sc_res and canon_query != fallback_text:
                        sc_res = _extract_sc(fallback_text)
                    if sc_res:
                        print(f"[Music] Resolved via SoundCloud: {sc_res.get('title')}")
                        return sc_res
                except Exception as e2:
                    print(f"[Music] SoundCloud extraction note: {e2}")
            else:
                # Non-Indian queries try popular (>=100k plays) 320kbps JioSaavn studio originals first
                # (when available in VM region), then SoundCloud guarded by canonical artist & duration.
                if not saavn_checked:
                    saavn_res = _extract_saavn(canon_query, required_artist=canon_artist, min_plays=100000)
                    if saavn_res:
                        print(f"[Music] Resolved via JioSaavn: {saavn_res.get('title')}")
                        return saavn_res

                try:
                    sc_res = _extract_sc(canon_query, required_artist=canon_artist, expected_dur=canon_dur)
                    if not sc_res and canon_query != fallback_text:
                        sc_res = _extract_sc(fallback_text)
                    if sc_res:
                        print(f"[Music] Resolved via SoundCloud: {sc_res.get('title')}")
                        return sc_res
                except Exception as e2:
                    print(f"[Music] SoundCloud extraction note: {e2}")

            raise Exception("Could not find an exact playable original stream for this track (YouTube is rate-limiting this server and other sources only had DRM previews or wrong matches).")

        try:
            result = await asyncio.wait_for(loop.run_in_executor(None, _extract), timeout=30.0)
            if result and result.get("url") and cache_key:
                if len(self._track_cache) >= 64:
                    oldest_key = min(self._track_cache, key=lambda k: self._track_cache[k][0])
                    self._track_cache.pop(oldest_key, None)
                self._track_cache[cache_key] = (time.time() + 1200.0, dict(result))
            return result
        except asyncio.TimeoutError:
            raise Exception("Audio lookup timed out after 30 seconds. Please retry or try another search query.")

    @staticmethod
    def _extract_accent_color(img_obj: Optional[Image.Image], fallback: Tuple[int, int, int] = (139, 92, 246)) -> Tuple[int, int, int]:
        """Extract vibrant non-muddy RGB accent from wallpaper or album art."""
        if not img_obj:
            return fallback
        try:
            small = img_obj.convert("RGB").resize((60, 40), Image.Resampling.LANCZOS)
            quantized = small.quantize(colors=12).convert("RGB")
            counts: Dict[Tuple[int, int, int], int] = {}
            for px in quantized.getdata():
                counts[px] = counts.get(px, 0) + 1
            best_color = None
            best_score = -1.0
            for color, count in counts.items():
                r, g, b = color
                h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
                if v < 0.25 or (s < 0.15 and v > 0.85):
                    continue
                score = s * (0.5 + v * 0.5) * (count ** 0.5)
                if score > best_score:
                    best_score = score
                    best_color = color
            if best_color:
                r, g, b = best_color
                h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
                v = max(v, 0.78)
                s = max(s, 0.50)
                rr, gg, bb = colorsys.hsv_to_rgb(h, s, v)
                return (int(rr * 255), int(gg * 255), int(bb * 255))
        except Exception:
            pass
        return fallback

    @staticmethod
    def _process_thumbnail_bytes(data: bytes, size: int) -> Image.Image:
        raw = Image.open(io.BytesIO(data)).convert("RGBA")
        w, h = raw.size
        side = min(w, h)
        left = (w - side) // 2
        top = (h - side) // 2
        cropped = raw.crop((left, top, left + side, top + side))
        resized = cropped.resize((size, size), Image.Resampling.LANCZOS)
        mask = Image.new("L", (size, size), 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, size - 1, size - 1), radius=20, fill=255)
        out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        out.paste(resized, (0, 0), mask)
        return out

    async def _fetch_song_thumbnail(self, thumb_url: Optional[str], size: int = 204) -> Image.Image:
        """Fetch (redirect-checked + 5 MB capped), center-crop, and round-mask thumbnail off the event loop."""
        MAX_THUMB_BYTES = 5 * 1024 * 1024
        if thumb_url and isinstance(thumb_url, str) and thumb_url.startswith(("http://", "https://")):
            cur_url = thumb_url
            try:
                session = self._get_http_session()
                for _hop in range(4):
                    safe_ok, _ = await is_safe_public_url_async(cur_url)
                    if not safe_ok:
                        break
                    async with session.get(cur_url, timeout=aiohttp.ClientTimeout(total=5), allow_redirects=False) as resp:
                        if resp.status in (301, 302, 303, 307, 308):
                            loc = resp.headers.get("Location")
                            if not loc:
                                break
                            cur_url = urllib.parse.urljoin(cur_url, loc)
                            continue
                        if resp.status == 200:
                            data = await resp.content.read(MAX_THUMB_BYTES + 1)
                            if len(data) <= MAX_THUMB_BYTES and data:
                                return await asyncio.to_thread(self._process_thumbnail_bytes, data, size)
                        break
            except Exception:
                pass

        fallback = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        fd = ImageDraw.Draw(fallback)
        fd.rounded_rectangle((0, 0, size - 1, size - 1), radius=20, fill=(30, 34, 46, 255), outline=(139, 92, 246, 200), width=3)
        fd.ellipse((34, 34, size - 34, size - 34), fill=(18, 20, 28, 255), outline=(139, 92, 246, 160), width=2)
        fd.ellipse((size // 2 - 22, size // 2 - 22, size // 2 + 22, size // 2 + 22), fill=(139, 92, 246, 230))
        fd.ellipse((size // 2 - 7, size // 2 - 7, size // 2 + 7, size // 2 + 7), fill=(18, 20, 28, 255))
        return fallback

    def _build_card_base_sync(self, thumb_img: Image.Image, bg_path: Optional[str], W: int, H: int, thumb_size: int):
        raw_bg = None
        bg_img = None
        container_alpha = 160
        if bg_path:
            try:
                loaded = Image.open(bg_path).convert("RGBA")
                ratio = max(W / loaded.width, H / loaded.height)
                nw, nh = int(loaded.width * ratio), int(loaded.height * ratio)
                resized = loaded.resize((nw, nh), Image.Resampling.LANCZOS)
                cx, cy = (nw - W) // 2, (nh - H) // 2
                raw_bg = resized.crop((cx, cy, cx + W, cy + H))
                blurred = raw_bg.filter(ImageFilter.GaussianBlur(radius=4))
                mean_lum = ImageStat.Stat(raw_bg.convert("L")).mean[0]
                if mean_lum > 140:
                    dim_factor = max(0.55, 0.85 - ((mean_lum - 140) / 180.0))
                    container_alpha = 62
                elif mean_lum > 95:
                    dim_factor = 0.72
                    container_alpha = 48
                else:
                    dim_factor = 0.86
                    container_alpha = 36
                bg_img = ImageEnhance.Brightness(blurred).enhance(dim_factor)
            except Exception:
                raw_bg = bg_img = None

        has_custom_bg = bg_img is not None
        accent_rgb = self._extract_accent_color(raw_bg if raw_bg else thumb_img)
        ar, ag, ab = accent_rgb
        h_a, s_a, v_a = colorsys.rgb_to_hsv(ar / 255.0, ag / 255.0, ab / 255.0)
        tr, tg, tb = colorsys.hsv_to_rgb(h_a, min(s_a, 0.60), max(v_a, 0.96))
        text_rgb = (int(tr * 255), int(tg * 255), int(tb * 255))

        if not bg_img:
            bg_img = Image.new("RGBA", (W, H), (16, 18, 26, 255))
            d_bg = ImageDraw.Draw(bg_img)
            d_bg.ellipse((-70, -70, 260, 260), fill=(ar, ag, ab, 45))
            d_bg.ellipse((W - 220, H - 200, W + 90, H + 90), fill=(ar // 2, ag // 2, ab, 35))

        overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        od = ImageDraw.Draw(overlay)
        container_fill = (10, 12, 18, container_alpha) if has_custom_bg else (20, 22, 30, 215)
        od.rounded_rectangle(
            (8, 8, W - 8, H - 8),
            radius=22,
            fill=container_fill,
            outline=(text_rgb[0], text_rgb[1], text_rgb[2], 145) if has_custom_bg else (255, 255, 255, 42),
            width=1
        )
        base_img = Image.alpha_composite(bg_img, overlay)

        ax, ay = 28, 28
        glow_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow_layer)
        gd.rounded_rectangle((ax - 4, ay - 4, ax + thumb_size + 4, ay + thumb_size + 4), radius=24, outline=(ar, ag, ab, 95), width=6)
        glow_blurred = glow_layer.filter(ImageFilter.GaussianBlur(radius=4))
        base_img = Image.alpha_composite(base_img, glow_blurred)
        base_img.paste(thumb_img, (ax, ay), thumb_img)
        bd = ImageDraw.Draw(base_img)
        bd.rounded_rectangle((ax, ay, ax + thumb_size - 1, ay + thumb_size - 1), radius=20, outline=(text_rgb[0], text_rgb[1], text_rgb[2], 220), width=2)
        return base_img, accent_rgb, text_rgb, h_a, s_a, v_a, has_custom_bg

    async def _get_music_card_base(self, song: Song, guild_id: Optional[int]) -> Tuple[Image.Image, Tuple[int, int, int], Tuple[int, int, int], float, float, float, bool]:
        """Build or reuse cached blurred/dimmed background + album art off the event loop."""
        W, H = 860, 260
        gid_str = str(guild_id) if guild_id else ""
        bg_raw_path = getattr(db, "music_card_backgrounds", {}).get(gid_str) if gid_str else None
        bg_path = resolve_music_card_background(bg_raw_path)
        bg_mtime = os.path.getmtime(bg_path) if bg_path and os.path.exists(bg_path) else 0
        thumb_url = getattr(song, "thumbnail", None) or ""
        cache_key = (gid_str, bg_path or "", bg_mtime, thumb_url)

        state = self.get_state(guild_id) if guild_id else None
        cached = state.get("_card_cache") if state else None
        if cached and cached.get("key") == cache_key:
            return (
                cached["base_img"],
                cached["accent_rgb"],
                cached["text_rgb"],
                cached["h"],
                cached["s"],
                cached["v"],
                cached["has_custom_bg"],
            )

        thumb_size = 204
        thumb_img = await self._fetch_song_thumbnail(thumb_url, size=thumb_size)
        base_img, accent_rgb, text_rgb, h_a, s_a, v_a, has_custom_bg = await asyncio.to_thread(
            self._build_card_base_sync, thumb_img, bg_path, W, H, thumb_size
        )

        if state is not None:
            state["_card_cache"] = {
                "key": cache_key,
                "base_img": base_img,
                "accent_rgb": accent_rgb,
                "text_rgb": text_rgb,
                "h": h_a,
                "s": s_a,
                "v": v_a,
                "has_custom_bg": has_custom_bg,
            }

        return base_img, accent_rgb, text_rgb, h_a, s_a, v_a, has_custom_bg

    @staticmethod
    def _draw_shadow_text(draw: ImageDraw.ImageDraw, pos: Tuple[int, int], text: str, font, fill: Tuple[int, int, int, int], glow_color: Optional[Tuple[int, int, int, int]] = None):
        x, y = pos
        if glow_color:
            draw.text((x, y), text, font=font, fill=glow_color, stroke_width=2, stroke_fill=glow_color)
        draw.text((x + 2, y + 2), text, font=font, fill=(0, 0, 0, 210))
        draw.text((x, y), text, font=font, fill=fill)

    @staticmethod
    def _truncate_text_to_width(text: str, font, max_width: int) -> str:
        if not text:
            return "Unknown Track"
        if font.getbbox(text)[2] - font.getbbox(text)[0] <= max_width:
            return text
        lo, hi = 1, len(text)
        best = text[:1]
        while lo <= hi:
            mid = (lo + hi) // 2
            cand = text[:mid].rstrip() + "…"
            w = font.getbbox(cand)[2] - font.getbbox(cand)[0]
            if w <= max_width:
                best = cand
                lo = mid + 1
            else:
                hi = mid - 1
        return best

    async def generate_music_card(self, song: Song, guild_id: Optional[int] = None) -> discord.File:
        """Render the 860x260 frosted-glass Now Playing card with live progress bar and adaptive colors."""
        W, H = 860, 260
        base_img, accent_rgb, text_rgb, h_a, s_a, v_a, has_custom_bg = await self._get_music_card_base(song, guild_id)
        ar, ag, ab = accent_rgb
        tar, tag, tab = text_rgb

        state = self.get_state(guild_id) if guild_id else {}
        vol = state.get("volume", 1.0)
        f_key = state.get("filter", "studio")
        profile = AUDIO_FILTERS.get(f_key, AUDIO_FILTERS["studio"])
        eq_short = profile["name"].split("(")[0].strip()[:18]
        is_loop = bool(state.get("loop", False))
        is_auto = bool(state.get("autoplay", False))
        is_paused = state.get("paused_at") is not None
        if guild_id and self.bot:
            g_obj = self.bot.get_guild(guild_id)
            vc = g_obj.voice_client if g_obj else None
            if vc and vc.is_paused():
                is_paused = True

        duration = int(getattr(song, "duration", 0) or 0)
        elapsed = int(self.get_elapsed_seconds(state, duration)) if state else 0

        def _render_sync() -> io.BytesIO:
            img = base_img.copy()
            draw = ImageDraw.Draw(img)

            font_badge = get_unicode_font(12, bold=True)
            font_title = get_unicode_font(25, bold=True)
            font_sub = get_unicode_font(15, bold=False)
            font_meta = get_unicode_font(13, bold=True)
            font_time = get_unicode_font(14, bold=True)

            tx = 256
            right_edge = W - 28
            content_w = right_edge - tx

            # ── Top Pills (Status + Loop/Autoplay on left, Volume + EQ on right) ──
            status_label = "PAUSED" if is_paused else "NOW PLAYING"
            status_rgb = (245, 158, 11) if is_paused else (tar, tag, tab)
            left_pills = [(status_label, status_rgb)]
            if is_loop:
                left_pills.append(("LOOP", (56, 189, 248)))
            if is_auto:
                left_pills.append(("AUTOPLAY", (168, 85, 247)))

            px = tx
            py = 30
            for p_txt, p_col in left_pills:
                bb = font_badge.getbbox(p_txt)
                pw = (bb[2] - bb[0]) + 20
                cr, cg, cb = p_col
                draw.rounded_rectangle((px, py, px + pw, py + 26), radius=13, fill=(cr, cg, cb, 55), outline=(cr, cg, cb, 215), width=1)
                self._draw_shadow_text(draw, (px + 10, py + 6), p_txt, font_badge, (cr, cg, cb, 255))
                px += pw + 8

            right_pills = [
                (f"VOL {int(vol * 100)}%", (253, 224, 71)),
                (f"EQ: {eq_short.upper()}", (186, 230, 253)),
            ]
            rx = right_edge
            for p_txt, p_col in reversed(right_pills):
                bb = font_badge.getbbox(p_txt)
                pw = (bb[2] - bb[0]) + 20
                rpx = rx - pw
                cr, cg, cb = p_col
                draw.rounded_rectangle((rpx, py, rpx + pw, py + 26), radius=13, fill=(cr, cg, cb, 45), outline=(cr, cg, cb, 190), width=1)
                self._draw_shadow_text(draw, (rpx + 10, py + 6), p_txt, font_badge, (cr, cg, cb, 255))
                rx = rpx - 8

            # ── Track Title & Requester Subtitle ──
            raw_title = clean_display_name(getattr(song, "title", "Unknown Track"), max_len=80)
            title_str = self._truncate_text_to_width(raw_title, font_title, content_w)
            title_fill = (255, 255, 255, 255)
            self._draw_shadow_text(draw, (tx, 76), title_str, font_title, title_fill, glow_color=(ar, ag, ab, 90))

            if getattr(song, "is_autoplay", False):
                req_name = "Autoplay Discovery"
            else:
                req_obj = getattr(song, "requester", None)
                req_name = f"@{clean_display_name(req_obj.display_name, max_len=20)}" if req_obj and hasattr(req_obj, "display_name") else "DJ"

            sub_str = self._truncate_text_to_width(f"Requested by {req_name}  •  48kHz Studio Master", font_sub, content_w)
            sub_col = (210, 232, 255, 245) if has_custom_bg else (175, 185, 202, 255)
            self._draw_shadow_text(draw, (tx, 116), sub_str, font_sub, sub_col)

            q_len = len(state.get("queue", [])) if state else 0
            q_hint = f"{q_len} track{'s' if q_len != 1 else ''} up next in queue" if q_len > 0 else "No tracks queued after this"
            self._draw_shadow_text(draw, (tx, 144), q_hint, font_meta, (tar, tag, tab, 240))

            # ── Live Progress Bar ──
            bar_x = tx
            bar_y = 182
            bar_w = content_w
            bar_h = 16
            bar_r = bar_h // 2

            track_fill = (10, 14, 24, 175) if has_custom_bg else (30, 34, 46, 230)
            draw.rounded_rectangle((bar_x, bar_y, bar_x + bar_w, bar_y + bar_h), radius=bar_r, fill=track_fill, outline=(tar, tag, tab, 110), width=1)

            if duration > 0:
                ratio = max(0.0, min(1.0, elapsed / duration))
            else:
                ratio = 1.0

            fill_px = max(bar_h, int(bar_w * ratio)) if ratio > 0 else 0
            if fill_px > 0:
                # Cache the full-width horizontal gradient once per track instead of running
                # ~576 Python hsv_to_rgb calls on every progress bar refresh.
                grad_key = (bar_w, bar_h, round(h_a, 4), round(s_a, 4), round(v_a, 4))
                full_grad = state.get("_bar_grad_cache") if (state and state.get("_bar_grad_key") == grad_key) else None
                if full_grad is None:
                    full_grad = Image.new("RGBA", (bar_w, bar_h), (0, 0, 0, 0))
                    gd = ImageDraw.Draw(full_grad)
                    for i in range(bar_w):
                        t = i / max(1, bar_w - 1)
                        v_g = min(1.0, v_a + (1.0 - v_a) * t * 0.55)
                        s_g = s_a * (1.0 - t * 0.25)
                        rr, gg, bb = colorsys.hsv_to_rgb(h_a, s_g, v_g)
                        gd.line([(i, 0), (i, bar_h - 1)], fill=(int(rr * 255), int(gg * 255), int(bb * 255), 255))
                    if state:
                        state["_bar_grad_key"] = grad_key
                        state["_bar_grad_cache"] = full_grad
                grad = full_grad.crop((0, 0, fill_px, bar_h))
                mask = Image.new("L", (fill_px, bar_h), 0)
                ImageDraw.Draw(mask).rounded_rectangle((0, 0, fill_px - 1, bar_h - 1), radius=bar_r, fill=255)
                grad.putalpha(mask)
                img.paste(grad, (bar_x, bar_y), grad)
                draw = ImageDraw.Draw(img)

                kx = min(bar_x + bar_w - bar_r, bar_x + fill_px)
                ky = bar_y + bar_h // 2
                kr = bar_r + 3
                draw.ellipse((kx - kr, ky - kr, kx + kr, ky + kr), fill=(tar, tag, tab, 235))
                draw.ellipse((kx - bar_r + 1, ky - bar_r + 1, kx + bar_r - 1, ky + bar_r - 1), fill=(255, 255, 255, 255))

            e_m, e_s = divmod(elapsed, 60)
            elapsed_str = f"{e_m:02d}:{e_s:02d}"
            if duration > 0:
                d_m, d_s = divmod(duration, 60)
                dur_str = f"{d_m:02d}:{d_s:02d}"
            else:
                dur_str = "LIVE"

            self._draw_shadow_text(draw, (bar_x, 208), elapsed_str, font_time, (255, 255, 255, 255))
            db_box = font_time.getbbox(dur_str)
            self._draw_shadow_text(draw, (bar_x + bar_w - (db_box[2] - db_box[0]), 208), dur_str, font_time, (tar, tag, tab, 255))

            out_buf = io.BytesIO()
            img.save(out_buf, format="PNG", optimize=False, compress_level=1)
            out_buf.seek(0)
            return out_buf

        buf = await asyncio.to_thread(_render_sync)
        return discord.File(fp=buf, filename="now_playing.png")

    async def refresh_now_playing_card(self, guild_id: int, message: Optional[discord.Message] = None, view: Optional[discord.ui.View] = None):
        """Re-render and edit the Now Playing card in-place without overlapping uploads."""
        state = self.get_state(guild_id)
        current = state.get("current")
        target_msg = message or state.get("np_message")
        if not current or not target_msg or state.get("_updating_card"):
            return
        state["_updating_card"] = True
        try:
            card_file = await self.generate_music_card(current, guild_id)
            kwargs: Dict[str, Any] = {"attachments": [card_file], "embed": None, "content": None}
            if view is not None:
                kwargs["view"] = view
            await target_msg.edit(**kwargs)
        except discord.NotFound:
            if state.get("np_message") == target_msg:
                state["np_message"] = None
        except Exception as e:
            print(f"[Music Card Refresh] Note for guild {guild_id}: {e}")
        finally:
            state["_updating_card"] = False

    @tasks.loop(seconds=30)
    async def music_card_updater(self):
        """Update active music progress bars every 30 seconds while playing (low CPU/upload load)."""
        await self.bot.wait_until_ready()
        for gid, state in list(self.states.items()):
            try:
                if state.get("_stopping") or state.get("_switching_filter") or state.get("_updating_card"):
                    continue
                current = state.get("current")
                np_msg = state.get("np_message")
                if not current or not np_msg:
                    continue
                guild = self.bot.get_guild(gid)
                vc = guild.voice_client if guild else None
                if not vc or not vc.is_connected() or not vc.is_playing() or vc.is_paused():
                    continue
                await self.refresh_now_playing_card(gid, message=np_msg)

                dur = int(getattr(current, "duration", 0) or 0)
                elapsed = self.get_elapsed_seconds(state, dur)
                if elapsed >= 15:
                    state["_rapid_fail_count"] = 0

                # Trigger Autoplay pre-fetch in the last ~38s before the track ends (matches 30s loop)
                if state.get("autoplay") and not state.get("queue") and not state.get("_fetching_autoplay"):
                    if dur > 0 and (dur - elapsed) <= 38:
                        asyncio.create_task(self.ensure_autoplay_queued(gid))
                # Pre-resolve ONLY queue[0] (Spotify, Autoplay, or queued query/URL) in the last ~45s
                # so the next song starts in ~0.5-1s with zero extra total CPU/RAM load.
                elif state.get("queue") and not state.get("_prefetching_next"):
                    q0 = state["queue"][0]
                    if (not q0.url or q0.url == q0.webpage_url) and (dur <= 0 or (dur - elapsed) <= 45):
                        asyncio.create_task(self._prefetch_next_track(gid))
            except Exception as e:
                print(f"[Music Updater Loop] Guild {gid} note: {e}")

    def create_now_playing_embed(self, song: Song, volume: float = 1.0, guild_id: int = None) -> discord.Embed:
        mins, secs = divmod(song.duration or 0, 60)
        embed = discord.Embed(
            title="◈  NOW PLAYING",
            color=discord.Color.from_rgb(139, 92, 246)
        )
        profile_name = "Studio Master"
        if guild_id:
            state = self.get_state(guild_id)
            f_key = state.get("filter", "studio")
            profile = AUDIO_FILTERS.get(f_key, AUDIO_FILTERS["studio"])
            profile_name = f"{profile['emoji']} {profile['name']}"

        if getattr(song, "is_autoplay", False):
            req_mention = "📻 Autoplay Discovery"
        else:
            req_mention = song.requester.mention if (getattr(song, "requester", None) and hasattr(song.requester, "mention")) else "DJ"
        embed.description = (
            f"• **[{song.title}]({song.webpage_url})**\n"
            f"• ⏱ **Duration:** `{mins:02d}m {secs:02d}s` — ({req_mention})\n"
            f"• ◈ **Volume:** `{int(volume * 100)}%`  •  **EQ:** `{profile_name}`\n"
            f"• 🎚 **Engine:** `48kHz Studio Master (YouTube High-Fidelity Audio)`"
        )
        if song.thumbnail and isinstance(song.thumbnail, str) and song.thumbnail.startswith(("http://", "https://")):
            if not getattr(song, "is_autoplay", False):
                embed.set_thumbnail(url=song.thumbnail)
        embed.set_footer(text="Friday Studio Audio • 48kHz Stereo Master Engine • Pure High-Fidelity")
        return embed

    def play_next(self, guild_id: int, expected_token: Optional[int] = None, rapid_fail: bool = False):
        """Thread-safe entry point called from FFmpeg's after_play thread."""
        asyncio.run_coroutine_threadsafe(
            self._play_next_async(guild_id, expected_token=expected_token, rapid_fail=rapid_fail),
            self.bot.loop
        )

    async def _play_next_async(self, guild_id: int, expected_token: Optional[int] = None, rapid_fail: bool = False):
        async with self._get_play_lock(guild_id):
            state = self.get_state(guild_id)
            if expected_token is not None and state.get("_play_token") != expected_token:
                return

            guild = self.bot.get_guild(guild_id)
            if not guild or not guild.voice_client or not guild.voice_client.is_connected():
                state["current"] = None
                state["transformer"] = None
                return

            vc = guild.voice_client

            if state.get("_stopping"):
                state["_stopping"] = False
                self._reset_guild_playback_state(state, clear_queue=True, clear_session=True)
                return

            state["_intentional_skip"] = False

            if rapid_fail:
                state["_rapid_fail_count"] = int(state.get("_rapid_fail_count", 0)) + 1
                print(f"[Music Playback Guard] Rapid stream failure #{state['_rapid_fail_count']} for guild {guild_id}")
                if state["_rapid_fail_count"] >= 3:
                    self._next_play_token(state)
                    state["queue"] = [s for s in state.get("queue", []) if not getattr(s, "is_autoplay", False)]
                    self._reset_guild_playback_state(state, clear_queue=False, clear_session=(not state["queue"]))
                    if vc and vc.channel:
                        await self.clear_voice_channel_status(vc.channel)
                    if state.get("channel"):
                        try:
                            await state["channel"].send(
                                embed=make_box_embed(
                                    title="Playback Cascade Paused",
                                    description="Multiple consecutive streams failed or ended within a few seconds. Playback was paused to prevent rapid skipping.\n\nUse `/play` to start a fresh track.",
                                    status="warning"
                                )
                            )
                        except Exception:
                            pass
                    return
                await asyncio.sleep(1.2)
                if (expected_token is not None and state.get("_play_token") != expected_token) or state.get("_stopping"):
                    return
            else:
                state["_rapid_fail_count"] = 0

            if state.get("loop") and state.get("current"):
                next_song = state["current"]
                print(f"[Music Debug] Loop mode repeating track: {next_song.title}")
            elif state["queue"]:
                next_song = state["queue"].pop(0)
                state["current"] = next_song
            elif state.get("autoplay") and (state.get("last_played") or state.get("current")):
                last_song = state.get("last_played") or state.get("current")
                state["last_played"] = last_song
                state["current"] = None
                state["transformer"] = None
                asyncio.create_task(self.ensure_autoplay_queued(guild_id))
                return
            else:
                self._reset_guild_playback_state(state, clear_queue=False, clear_session=True)
                if vc and vc.channel:
                    await self.clear_voice_channel_status(vc.channel)
                return

            self._record_requester(state, next_song)
            new_token = self._next_play_token(state)
            state["_starting_playback"] = True
            after_play = self._make_after_callback(guild_id, new_token, next_song)

            try:
                # Lazily resolve saved playlist / deferred webpage URLs into live audio stream URLs
                if not next_song.url or next_song.url == next_song.webpage_url:
                    target_query = next_song.webpage_url or next_song.title
                    info = await self.extract_audio_info(target_query, required_artist=getattr(next_song, "uploader", None) or None)
                    if info and info.get("url"):
                        next_song.url = info["url"]
                        if info.get("webpage_url"):
                            next_song.webpage_url = info["webpage_url"]
                        if info.get("title"):
                            next_song.title = info["title"]
                        if not next_song.thumbnail:
                            next_song.thumbnail = info.get("thumbnail")
                        if not next_song.duration:
                            next_song.duration = info.get("duration", 0)
                        if not getattr(next_song, "uploader", ""):
                            next_song.uploader = info.get("uploader", "")
                        state["_card_cache"] = None

                if state.get("_stopping") or state.get("_play_token") != new_token:
                    return

                vol = state.get("volume", 1.0)
                f_key = state.get("filter", "studio")
                # Pre-buffer packet #1 BEFORE vc.play() so AudioPlayer's wall-clock timer doesn't
                # fall behind during HTTPS connect and burst the first 1-3s at 2x speed!
                source, prime_err = await self._prime_audio_source(
                    guild_id, next_song, 0, f_key, vol, next_song.url
                )
                if source is None:
                    raise RuntimeError(prime_err or "Failed to initialize audio stream")
                state["transformer"] = source

                await self._stop_vc_cleanly(vc, state, invalidate_token=False)

                if state.get("_stopping") or state.get("_play_token") != new_token:
                    try:
                        source.cleanup()
                    except Exception:
                        pass
                    return

                self.reset_track_timer(state)
                state["_playback_started_at"] = time.time()
                state["last_played"] = next_song
                history = state.setdefault("autoplay_history", [])
                if next_song.title not in history:
                    history.append(next_song.title)
                    if len(history) > 50:
                        history.pop(0)

                if vc and vc.channel:
                    status_title = f"{next_song.title}"[:48]
                    asyncio.create_task(self.set_voice_channel_status(vc.channel, status_title))

                vc.play(source, after=after_play)
                if vc.ws:
                    asyncio.create_task(vc.ws.speak(discord.SpeakingState.voice))
                # Only fetch immediately if track has no known duration and queue is empty;
                # normal tracks pre-fetch ~10-18s before ending inside music_card_updater.
                if state.get("autoplay") and not state.get("queue") and not int(getattr(next_song, "duration", 0) or 0):
                    asyncio.create_task(self.ensure_autoplay_queued(guild_id))

                if state["channel"]:
                    ch_ref = state["channel"]
                    asyncio.create_task(
                        self._send_now_playing_panel(guild_id, next_song, vol, ch_ref.send, new_token)
                    )
            except Exception as e:
                print(f"[Music] Playback error on '{next_song.title}': {e}. Attempting stream refresh...")
                self._evict_dead_url(next_song.webpage_url or next_song.title, bad_url=getattr(next_song, "url", ""))
                last_ref = float(getattr(next_song, "_refreshed_at", 0.0) or 0.0)
                if (time.monotonic() - last_ref) > 60.0:
                    next_song._refreshed_at = time.monotonic()
                    try:
                        fresh_info = await self.extract_audio_info(next_song.webpage_url or next_song.title)
                        next_song.url = fresh_info['url']
                        if not state.get("loop") and next_song not in state["queue"]:
                            state["queue"].insert(0, next_song)
                    except Exception as ref_err:
                        print(f"[Music] Stream refresh failed for '{next_song.title}': {ref_err}")
                self.play_next(guild_id, expected_token=new_token, rapid_fail=True)
            finally:
                state["_starting_playback"] = False

    # ───────────────────── Slash Commands ─────────────────────

    async def _ensure_vc_for_member(self, guild: discord.Guild, member: discord.Member) -> tuple:
        user_voice = getattr(member, "voice", None)
        if not user_voice or not user_voice.channel:
            msg = self.get_resp(guild.id, "music_not_in_vc", "❌ You must be connected to a voice channel first!")
            return None, msg

        channel = user_voice.channel
        bot_member = guild.me
        perms = channel.permissions_for(bot_member)

        if not perms.connect:
            return None, f"❌ Friday lacks permission to **Connect** to {channel.mention}!"

        warning = None
        if not perms.speak:
            warning = f"⚠️ **Permission Notice**: Friday lacks the **Speak** permission in {channel.mention}! Please grant Friday's role the **Speak** permission in this channel's settings so members can hear music."

        vc = guild.voice_client

        if vc and not vc.is_connected():
            try:
                await asyncio.wait_for(vc.disconnect(force=True), timeout=4.0)
            except Exception:
                pass
            vc = None

        if not vc:
            try:
                vc = await asyncio.wait_for(
                    channel.connect(timeout=12.0, reconnect=False, self_deaf=False),
                    timeout=14.0
                )
                await asyncio.sleep(0.3)
            except Exception as first_err:
                try:
                    await guild.change_voice_state(channel=None)
                    await asyncio.sleep(0.5)
                    vc = await asyncio.wait_for(
                        channel.connect(timeout=12.0, reconnect=False, self_deaf=False),
                        timeout=14.0
                    )
                    await asyncio.sleep(0.3)
                except Exception as e:
                    return None, f"❌ Failed to connect to {channel.mention}: {e or first_err}"
        elif vc.channel and vc.channel.id != channel.id:
            return None, self.get_resp(
                guild.id,
                "music_already_other_vc",
                f"Friday is already connected in {vc.channel.mention}! Please join {vc.channel.mention} or use `/leave` first.",
                channel=vc.channel.mention
            )

        if bot_member.voice:
            if bot_member.voice.mute:
                mute_warn = "⚠️ **Server Mute**: Friday is currently **Server-Muted** in this server! An administrator must right-click Friday and uncheck 'Server Mute' for audio to be heard."
                warning = f"{warning}\n{mute_warn}" if warning else mute_warn
            if bot_member.voice.suppress:
                suppress_warn = "⚠️ **Stage Suppression**: Friday is in a Stage channel as an audience listener! Please invite Friday to Speak."
                warning = f"{warning}\n{suppress_warn}" if warning else suppress_warn

        return vc, warning

    async def ensure_voice_connection(self, interaction: discord.Interaction) -> tuple:
        return await self._ensure_vc_for_member(interaction.guild, interaction.user)

    @app_commands.command(name="join", description="Make Friday join your current voice channel.")
    async def join(self, interaction: discord.Interaction):
        if not interaction.user.voice or not interaction.user.voice.channel:
            msg = self.get_resp(interaction.guild_id, "music_not_in_vc", "You must be connected to a voice channel first.")
            await reply_box(interaction, msg, title="VOICE CHANNEL REQUIRED", status="warning", ephemeral=True)
            return

        await interaction.response.defer()

        channel = interaction.user.voice.channel
        vc = interaction.guild.voice_client
        already_in_same = (vc and vc.is_connected() and vc.channel.id == channel.id)

        vc, warn = await self.ensure_voice_connection(interaction)
        if not vc:
            is_busy = bool(warn and "already connected" in warn.lower())
            await reply_box(
                interaction,
                warn or "Could not connect to voice channel.",
                title="VOICE CHANNEL BUSY" if is_busy else "CONNECTION FAILED",
                status="warning" if is_busy else "danger"
            )
            return

        if already_in_same:
            msg = self.get_resp(interaction.guild_id, "music_already_connected", "Already connected to **{channel}**.", channel=channel.name)
        else:
            msg = self.get_resp(interaction.guild_id, "music_connected", "Connected to **{channel}**. Ready to stream high-fidelity audio.", channel=channel.name)

        if warn:
            msg = f"{msg}\n\n{warn}"
        await reply_box(interaction, msg, title="VOICE CONNECTED", status="success")

    @app_commands.command(name="leave", description="Make Friday stop playback and leave the voice channel.")
    async def leave(self, interaction: discord.Interaction):
        if not await self._enforce_control_permission(interaction):
            return
        await interaction.response.defer()
        vc = interaction.guild.voice_client
        state = self.get_state(interaction.guild.id)
        self._next_play_token(state)
        state["_stopping"] = True
        self._reset_guild_playback_state(state, clear_queue=True, clear_session=True)
        self._cancel_idle_timer(interaction.guild.id)

        if vc and vc.is_connected():
            if vc.channel:
                await self.clear_voice_channel_status(vc.channel)
            await vc.disconnect()
            msg = self.get_resp(interaction.guild_id, "music_disconnected", "Disconnected from voice channel.")
            await reply_box(interaction, msg, title="VOICE DISCONNECTED", status="info")
        else:
            msg = self.get_resp(interaction.guild_id, "music_bot_not_in_vc", "Friday is not connected to any voice channel.")
            await reply_box(interaction, msg, title="NOT CONNECTED", status="warning")

    @app_commands.command(name="soundtest", description="Play a 2-second studio test chime to verify voice channel audio output.")
    async def soundtest(self, interaction: discord.Interaction):
        if not interaction.user.voice or not interaction.user.voice.channel:
            await reply_box(interaction, "You must be connected to a voice channel first.", title="VOICE CHANNEL REQUIRED", status="warning", ephemeral=True)
            return
        vc_cur = interaction.guild.voice_client
        if vc_cur and (vc_cur.is_playing() or vc_cur.is_paused()):
            if not await self._enforce_control_permission(interaction):
                return

        await interaction.response.defer()
        vc, warn = await self.ensure_voice_connection(interaction)
        if not vc:
            is_busy = bool(warn and "already connected" in warn.lower())
            await reply_box(
                interaction,
                warn or "Could not connect to voice channel.",
                title="VOICE CHANNEL BUSY" if is_busy else "CONNECTION FAILED",
                status="warning" if is_busy else "danger"
            )
            return

        if warn:
            try:
                if interaction.channel:
                    await interaction.channel.send(warn)
            except Exception as warn_err:
                print(f"[Music] Notice send warning: {warn_err}")

        chime_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "chime.mp3")
        if not os.path.exists(chime_path):
            await reply_box(interaction, "Sound test audio asset not found.", title="SOUNDTEST FAILED", status="danger")
            return

        if vc.is_playing() or vc.is_paused():
            state = self.get_state(interaction.guild.id)
            self._next_play_token(state)
            vc.stop()

        try:
            if vc.ws:
                try:
                    await vc.ws.speak(discord.SpeakingState.voice)
                except Exception:
                    pass
            source = discord.PCMVolumeTransformer(discord.FFmpegPCMAudio(chime_path), volume=1.5)
            vc.play(source)
            await reply_box(interaction, "Streaming 2-second studio test chime now.\nIf you hear the audio, voice transmission is 100% operational.", title="STUDIO SOUNDTEST", status="success")
        except Exception as e:
            await reply_box(interaction, f"Sound test streaming error: {e}", title="SOUNDTEST ERROR", status="danger")

    async def _execute_play_core(self, guild: discord.Guild, channel, member: discord.Member, music: str, send_fn):
        """Shared playback/queue pipeline for both `/play` and custom `<prefix>p` commands."""
        music = music.strip()
        if not music or len(music) > MAX_QUERY_LENGTH:
            return await send_fn(
                embed=make_box_embed(
                    title="INVALID QUERY",
                    description=f"Please enter a song name or public URL under {MAX_QUERY_LENGTH} characters.",
                    status="warning"
                )
            )
        if music.startswith(("http://", "https://")):
            ok_u, err_u = await is_safe_public_url_async(music)
            if not ok_u:
                return await send_fn(embed=make_box_embed(title="BLOCKED URL", description=err_u, status="danger"))

        vc, warn = await self._ensure_vc_for_member(guild, member)
        if not vc:
            is_busy = bool(warn and "already connected" in warn.lower())
            return await send_fn(
                embed=make_box_embed(
                    title="VOICE CHANNEL BUSY" if is_busy else "CONNECTION FAILED",
                    description=warn or "Could not connect to voice channel.",
                    status="warning" if is_busy else "danger"
                )
            )

        if warn:
            try:
                if channel:
                    await channel.send(warn)
            except Exception as warn_err:
                print(f"[Music] Notice send warning: {warn_err}")

        state = self.get_state(guild.id)
        state["channel"] = channel
        state["_stopping"] = False
        if not vc.is_playing() and not vc.is_paused() and not state.get("queue"):
            state["loop"] = False

        # Instant feedback so users never think Friday ignored the command during the ~4-8s lookup.
        fetching_msg = None
        try:
            hp_markup = self._get_headphone_markup(guild)
            fetching_msg = await send_fn(content=f"{hp_markup} Friday is fetching your music, please hold on…")
        except Exception:
            fetching_msg = None

        async def _clear_fetching_msg():
            if fetching_msg is not None:
                try:
                    await fetching_msg.delete()
                except Exception:
                    pass

        spotify_batch = None
        if is_spotify_url(music):
            sp_res = await asyncio.to_thread(resolve_spotify_url, music)
            if sp_res:
                if sp_res.get("type") in ("playlist", "album") and sp_res.get("tracks"):
                    tracks = sp_res["tracks"]
                    coll_title = sp_res.get("title", "Spotify Collection")
                    coll_type = sp_res.get("type", "playlist").title()
                    await send_fn(content=f"📑 Loading **{len(tracks)} tracks** from Spotify {coll_type}: **{coll_title}**...")
                    music = tracks[0]["search_query"]
                    if len(tracks) > 1:
                        spotify_batch = tracks[1:]
                elif sp_res.get("type") == "track" and sp_res.get("search_query"):
                    music = sp_res["search_query"]

        try:
            song_info = await self.extract_audio_info(music)
        except Exception as e:
            await _clear_fetching_msg()
            return await send_fn(
                embed=make_box_embed(
                    title="AUDIO RETRIEVAL FAILED",
                    description=f"Could not retrieve audio for **{music}**.\n\n`{e}`",
                    status="danger"
                )
            )

        song = Song(
            title=song_info['title'],
            url=song_info['url'],
            webpage_url=song_info['webpage_url'],
            duration=song_info['duration'],
            requester=member,
            thumbnail=song_info.get('thumbnail'),
            uploader=song_info.get('uploader', '')
        )

        queued_pos = None
        async with self._get_play_lock(guild.id):
            if vc.is_playing() or vc.is_paused() or state.get("_starting_playback"):
                try:
                    queued_pos = self.enqueue_user_song(state, song)
                except ValueError as q_err:
                    await _clear_fetching_msg()
                    return await send_fn(embed=make_box_embed(title="QUEUE FULL", description=str(q_err), status="warning"))
            else:
                state["current"] = song
                self._record_requester(state, song)
                state["_rapid_fail_count"] = 0
                state["_intentional_skip"] = False
                new_token = self._next_play_token(state)
                state["_starting_playback"] = True
                after_play = self._make_after_callback(guild.id, new_token, song, notify_err=True)

                try:
                    vol = state.get("volume", 1.0)
                    f_key = state.get("filter", "studio")
                    source, prime_err = await self._prime_audio_source(
                        guild.id, song, 0, f_key, vol, song.url
                    )
                    if source is None:
                        self._evict_dead_url(song.webpage_url or music, bad_url=song.url)
                        raise RuntimeError(prime_err or "Failed to initialize audio stream")
                    state["transformer"] = source

                    await self._stop_vc_cleanly(vc, state, invalidate_token=False)

                    self.reset_track_timer(state)
                    state["_playback_started_at"] = time.time()
                    state["last_played"] = song
                    vc.play(source, after=after_play)
                    if state.get("autoplay") and not state.get("queue") and not int(getattr(song, "duration", 0) or 0):
                        asyncio.create_task(self.ensure_autoplay_queued(guild.id))

                    if vc and vc.channel:
                        status_title = f"{song.title}"[:48]
                        asyncio.create_task(self.set_voice_channel_status(vc.channel, status_title))

                    await _clear_fetching_msg()
                    asyncio.create_task(self._send_now_playing_panel(guild.id, song, vol, send_fn, new_token))
                except Exception as e:
                    await _clear_fetching_msg()
                    await send_fn(
                        embed=make_box_embed(title="STREAM ERROR", description=f"Error initializing audio stream: {e}", status="danger")
                    )
                    self.play_next(guild.id, expected_token=new_token, rapid_fail=True)
                finally:
                    state["_starting_playback"] = False

        if queued_pos is not None:
            await _clear_fetching_msg()
            mins, secs = divmod(song.duration or 0, 60)
            embed = discord.Embed(
                title="◈  ADDED TO QUEUE",
                description=f"• **[{song.title}]({song.webpage_url})**\n• ◈ **Position:** `#{queued_pos}`  •  ◷ **Duration:** `{mins:02d}m {secs:02d}s`\n• ◈ **Requested by:** {member.mention}",
                color=discord.Color.from_rgb(139, 92, 246)
            )
            if song.thumbnail:
                embed.set_thumbnail(url=song.thumbnail)
            embed.set_footer(text=f"Queue length: {queued_pos} tracks • Friday High-Fidelity Audio")
            view = QueueItemView(self, guild.id, song)
            await send_fn(embed=embed, view=view)

        if spotify_batch:
            asyncio.create_task(self._enqueue_spotify_batch(guild.id, spotify_batch, member))

    @app_commands.command(name="play", description="Play a song in VC with live search autocomplete.")
    @app_commands.describe(music="Name of the song, artist, or URL to play")
    async def play(self, interaction: discord.Interaction, music: str):
        if not interaction.user.voice or not interaction.user.voice.channel:
            msg = self.get_resp(interaction.guild_id, "music_not_in_vc", "You must join a voice channel first.")
            await reply_box(interaction, msg, title="VOICE CHANNEL REQUIRED", status="warning", ephemeral=True)
            return

        music_clean = music.strip()
        if not music_clean or len(music_clean) > MAX_QUERY_LENGTH:
            await reply_box(
                interaction,
                f"Please enter a song name or public URL under {MAX_QUERY_LENGTH} characters.",
                title="INVALID QUERY",
                status="warning",
                ephemeral=True
            )
            return
        if music_clean.startswith(("http://", "https://")):
            ok_u, err_u = await is_safe_public_url_async(music_clean)
            if not ok_u:
                await reply_box(interaction, err_u, title="BLOCKED URL", status="danger", ephemeral=True)
                return

        await interaction.response.defer()

        async def _send_slash(**kwargs):
            return await interaction.followup.send(**kwargs)

        await self._execute_play_core(interaction.guild, interaction.channel, interaction.user, music_clean, _send_slash)

    @commands.Cog.listener("on_message")
    async def on_music_prefix_message(self, message: discord.Message):
        """Handle customizable music prefix commands (e.g. `.p <song>`, `.join`, `!join`)."""
        if message.author.bot or not message.guild or not message.content:
            return

        gid = str(message.guild.id)
        wl = getattr(db, "prefix_whitelist", {}).get(gid, {})
        if wl.get("commands", {}).get("music", True) is False:
            return

        raw = message.content.strip()
        music_prefix = self.get_music_prefix(message.guild.id)
        main_prefix = getattr(db, "custom_prefixes", {}).get(gid, "!")
        candidates = []
        for p in (music_prefix, main_prefix):
            if isinstance(p, str) and p.strip() and p.strip() not in candidates:
                candidates.append(p.strip())
        matched_prefix = next((p for p in sorted(candidates, key=len, reverse=True) if raw.startswith(p)), None)
        if not matched_prefix:
            return

        rest = raw[len(matched_prefix):].lstrip()
        if not rest:
            return

        parts = rest.split(None, 1)
        cmd_name = parts[0].lower()
        arg = parts[1].strip() if len(parts) > 1 else ""

        if cmd_name not in ("p", "play", "skip", "sk", "stop", "pause", "resume", "queue", "q", "join", "leave", "dc", "autoplay", "ap", "loop", "vol", "volume"):
            return

        if not self.is_music_prefix_channel_allowed(message.channel):
            return

        async def _send_prefix(**kwargs):
            return await message.reply(mention_author=False, **kwargs)

        if cmd_name in ("p", "play"):
            if not arg:
                await _send_prefix(
                    embed=make_box_embed(
                        title="MUSIC PREFIX USAGE",
                        description=f"Use `{music_prefix}p <song name or URL>` to play or queue music.",
                        status="info"
                    )
                )
                return
            if not getattr(message.author, "voice", None) or not message.author.voice.channel:
                msg = self.get_resp(message.guild.id, "music_not_in_vc", "You must join a voice channel first.")
                await _send_prefix(embed=make_box_embed(title="VOICE CHANNEL REQUIRED", description=msg, status="warning"))
                return
            async with message.channel.typing():
                await self._execute_play_core(message.guild, message.channel, message.author, arg, _send_prefix)
            return

        if cmd_name == "join":
            if not getattr(message.author, "voice", None) or not message.author.voice.channel:
                msg = self.get_resp(message.guild.id, "music_not_in_vc", "You must be connected to a voice channel first.")
                await _send_prefix(embed=make_box_embed(title="VOICE CHANNEL REQUIRED", description=msg, status="warning"))
                return
            channel = message.author.voice.channel
            cur_vc = message.guild.voice_client
            already_in_same = bool(cur_vc and cur_vc.is_connected() and cur_vc.channel and cur_vc.channel.id == channel.id)
            vc, warn = await self._ensure_vc_for_member(message.guild, message.author)
            if not vc:
                is_busy = bool(warn and "already connected" in warn.lower())
                await _send_prefix(embed=make_box_embed(title="VOICE CHANNEL BUSY" if is_busy else "CONNECTION FAILED", description=warn or "Could not connect to voice channel.", status="warning" if is_busy else "danger"))
            else:
                if already_in_same:
                    msg = self.get_resp(message.guild.id, "music_already_connected", "Already connected to **{channel}**.", channel=channel.name)
                else:
                    msg = self.get_resp(message.guild.id, "music_connected", "Connected to **{channel}**. Ready to stream high-fidelity audio.", channel=channel.name)
                if warn:
                    msg = f"{msg}\n\n{warn}"
                await _send_prefix(embed=make_box_embed(title="VOICE CONNECTED", description=msg, status="success"))
            return

        if cmd_name in ("queue", "q"):
            state = self.get_state(message.guild.id)
            current = state.get("current")
            queue = state.get("queue", [])
            if not current and not queue:
                msg = self.get_resp(message.guild.id, "music_queue_empty", "The playback queue is currently empty.")
                await _send_prefix(embed=make_box_embed(title="QUEUE EMPTY", description=msg, status="info"))
                return
            lines = []
            if current:
                lines.append(f"**Now Playing:** [{current.title}]({current.webpage_url})")
            for idx, s in enumerate(queue[:10], start=1):
                mins, secs = divmod(s.duration or 0, 60)
                lines.append(f"`{idx}.` **[{s.title}]({s.webpage_url})** (`{mins:02d}:{secs:02d}`)")
            if len(queue) > 10:
                lines.append(f"*... and {len(queue) - 10} more songs*")
            await _send_prefix(embed=make_box_embed(title="PLAYBACK QUEUE", description="\n".join(lines), status="audio"))
            return

        allowed, reason = self.can_control_member(message.guild.id, message.guild, message.author)
        if not allowed:
            await _send_prefix(embed=make_box_embed(title="CONTROL RESTRICTED", description=reason, status="warning"))
            return

        state = self.get_state(message.guild.id)
        vc = message.guild.voice_client

        if cmd_name in ("skip", "sk"):
            if not vc or not (vc.is_playing() or vc.is_paused()):
                await _send_prefix(embed=make_box_embed(title="PLAYBACK", description="Nothing is currently playing.", status="warning"))
                return
            state["loop"] = False
            state["_intentional_skip"] = True
            state["_rapid_fail_count"] = 0
            vc.stop()
            await _send_prefix(embed=make_box_embed(title="TRACK SKIPPED", description="Skipped current track.", status="info"))
        elif cmd_name == "stop":
            self._next_play_token(state)
            state["_stopping"] = True
            self._reset_guild_playback_state(state, clear_queue=True, clear_session=True)
            self._cancel_idle_timer(message.guild.id)
            if vc and (vc.is_playing() or vc.is_paused()):
                if vc.channel:
                    await self.clear_voice_channel_status(vc.channel)
                vc.stop()
            await _send_prefix(embed=make_box_embed(title="PLAYBACK STOPPED", description="Playback stopped and queue cleared.", status="danger"))
        elif cmd_name == "pause":
            if vc and vc.is_playing():
                vc.pause()
                self.mark_paused(state)
                await self.refresh_now_playing_card(message.guild.id, view=MusicControlView(self, message.guild.id))
                await _send_prefix(embed=make_box_embed(title="PLAYBACK PAUSED", description="Music playback paused.", status="info"))
            else:
                await _send_prefix(embed=make_box_embed(title="PLAYBACK", description="No active track is currently playing.", status="warning"))
        elif cmd_name == "resume":
            if vc and vc.is_paused():
                vc.resume()
                self.mark_resumed(state)
                await self.refresh_now_playing_card(message.guild.id, view=MusicControlView(self, message.guild.id))
                await _send_prefix(embed=make_box_embed(title="PLAYBACK RESUMED", description="Music playback resumed.", status="success"))
            else:
                await _send_prefix(embed=make_box_embed(title="PLAYBACK", description="Music is not currently paused.", status="warning"))
        elif cmd_name in ("leave", "dc"):
            self._next_play_token(state)
            state["_stopping"] = True
            self._reset_guild_playback_state(state, clear_queue=True, clear_session=True)
            self._cancel_idle_timer(message.guild.id)
            if vc and vc.is_connected():
                if vc.channel:
                    await self.clear_voice_channel_status(vc.channel)
                await vc.disconnect()
                await _send_prefix(embed=make_box_embed(title="VOICE DISCONNECTED", description="Disconnected from voice channel.", status="info"))
            else:
                await _send_prefix(embed=make_box_embed(title="NOT CONNECTED", description="Friday is not connected to any voice channel.", status="warning"))
        elif cmd_name in ("autoplay", "ap"):
            new_status = not state.get("autoplay", False)
            state["autoplay"] = new_status
            if not new_status:
                state["queue"] = [s for s in state.get("queue", []) if not getattr(s, "is_autoplay", False)]
            await self.refresh_now_playing_card(message.guild.id, view=MusicControlView(self, message.guild.id))
            await _send_prefix(embed=make_box_embed(title=f"AUTOPLAY {'ENABLED' if new_status else 'DISABLED'}", description=f"Autoplay is now **{'ON' if new_status else 'OFF'}**.", status="audio"))
        elif cmd_name == "loop":
            new_loop = not state.get("loop", False)
            state["loop"] = new_loop
            await self.refresh_now_playing_card(message.guild.id, view=MusicControlView(self, message.guild.id))
            await _send_prefix(embed=make_box_embed(title="LOOP MODE", description=f"Loop is now **{'ON' if new_loop else 'OFF'}**.", status="audio"))
        elif cmd_name in ("vol", "volume"):
            try:
                pct = int(arg)
                if pct < 1 or pct > 200:
                    raise ValueError
            except ValueError:
                await _send_prefix(embed=make_box_embed(title="INVALID VOLUME", description=f"Usage: `{music_prefix}vol <1-200>`", status="warning"))
                return
            new_vol = round(pct / 100.0, 2)
            await self.apply_volume(message.guild.id, new_vol)
            await _send_prefix(embed=make_box_embed(title="VOLUME ADJUSTED", description=f"Master volume set to **{pct}%**.", status="info"))

    async def _enqueue_spotify_batch(self, guild_id: int, tracks: list, requester: discord.Member):
        """Lazily enqueue Spotify playlist tracks in <10ms with ZERO eager yt-dlp/deno calls.

        Previously, resolving all 50 tracks upfront spawned stacked deno subprocesses on timeouts
        until the Linux OOM killer killed friday.service! Each track now resolves only when it plays.
        """
        state = self.get_state(guild_id)
        added = 0
        for t in tracks[:50]:
            if state.get("_stopping") or len(state.get("queue", [])) >= MAX_QUEUE_SIZE:
                break
            q = (t.get("search_query") or t.get("title") or "").strip()
            if not q:
                continue
            song = Song(
                title=str(t.get("title") or q),
                url="",
                webpage_url=q,
                duration=0,
                requester=requester,
                thumbnail=None,
                uploader=str(t.get("artist") or ""),
            )
            self.enqueue_user_song(state, song)
            added += 1
        print(f"[Music] Lazily queued {added} Spotify batch track(s) (queue: {len(state.get('queue', []))}) — zero OOM load!")

    @play.autocomplete('music')
    async def play_autocomplete(self, interaction: discord.Interaction, current: str):
        return await self.fetch_suggestions(current)

    @app_commands.command(name="skip", description="Skip the currently playing song.")
    async def skip(self, interaction: discord.Interaction):
        if not await self._enforce_control_permission(interaction):
            return
        vc = interaction.guild.voice_client
        if not vc or not (vc.is_playing() or vc.is_paused()):
            msg = self.get_resp(interaction.guild_id, "music_nothing_playing", "Nothing is currently playing.")
            await reply_box(interaction, msg, title="PLAYBACK", status="warning", ephemeral=True)
            return

        state = self.get_state(interaction.guild.id)
        state["loop"] = False
        state["_intentional_skip"] = True
        state["_rapid_fail_count"] = 0
        vc.stop()
        msg = self.get_resp(interaction.guild_id, "music_skipped", "Skipped current track to the next song in queue.")
        await reply_box(interaction, msg, title="TRACK SKIPPED", status="info")

    @app_commands.command(name="shuffle", description="Shuffle all songs in the playback queue.")
    async def shuffle(self, interaction: discord.Interaction):
        if not await self._enforce_control_permission(interaction):
            return
        state = self.get_state(interaction.guild.id)
        if len(state["queue"]) < 2:
            await reply_box(interaction, "At least 2 songs are required in queue to shuffle.", title="QUEUE SHUFFLE", status="warning", ephemeral=True)
            return

        random.shuffle(state["queue"])
        await reply_box(interaction, f"Reordered {len(state['queue'])} upcoming tracks randomly.", title="QUEUE SHUFFLED", status="info")

    @app_commands.command(name="pause", description="Pause current music playback.")
    async def pause(self, interaction: discord.Interaction):
        if not await self._enforce_control_permission(interaction):
            return
        vc = interaction.guild.voice_client
        if vc and vc.is_playing():
            vc.pause()
            state = self.get_state(interaction.guild.id)
            self.mark_paused(state)
            asyncio.create_task(self.refresh_now_playing_card(interaction.guild.id, view=MusicControlView(self, interaction.guild.id)))
            msg = self.get_resp(interaction.guild_id, "music_paused", "Music playback paused.")
            await reply_box(interaction, msg, title="PLAYBACK PAUSED", status="info")
        else:
            msg = self.get_resp(interaction.guild_id, "music_nothing_playing", "No active track is currently playing.")
            await reply_box(interaction, msg, title="PLAYBACK", status="warning", ephemeral=True)

    @app_commands.command(name="resume", description="Resume paused music playback.")
    async def resume(self, interaction: discord.Interaction):
        if not await self._enforce_control_permission(interaction):
            return
        vc = interaction.guild.voice_client
        if vc and vc.is_paused():
            vc.resume()
            state = self.get_state(interaction.guild.id)
            self.mark_resumed(state)
            asyncio.create_task(self.refresh_now_playing_card(interaction.guild.id, view=MusicControlView(self, interaction.guild.id)))
            msg = self.get_resp(interaction.guild_id, "music_resumed", "Music playback resumed.")
            await reply_box(interaction, msg, title="PLAYBACK RESUMED", status="success")
        else:
            await reply_box(interaction, "Music is not currently paused.", title="PLAYBACK", status="warning", ephemeral=True)

    @app_commands.command(name="volume", description="Adjust playback volume (1% to 200%).")
    @app_commands.describe(percent="Volume percentage between 1 and 200")
    async def volume_cmd(self, interaction: discord.Interaction, percent: int):
        if not await self._enforce_control_permission(interaction):
            return
        if percent < 1 or percent > 200:
            await reply_box(interaction, "Please specify a volume percentage between 1% and 200%.", title="INVALID VOLUME", status="warning", ephemeral=True)
            return

        # Defer before apply_volume because crossing 100% or leaving Opus copy restarts/primes FFmpeg.
        await interaction.response.defer(ephemeral=False)
        new_vol = round(percent / 100.0, 2)
        await self.apply_volume(interaction.guild.id, new_vol)

        await reply_box(interaction, f"Master volume adjusted to **{percent}%**.", title="VOLUME ADJUSTED", status="info")

    @app_commands.command(name="queue", description="View the current music queue.")
    async def queue_cmd(self, interaction: discord.Interaction):
        state = self.get_state(interaction.guild.id)
        current = state.get("current")
        queue = state.get("queue", [])

        if not current and not queue:
            msg = self.get_resp(interaction.guild_id, "music_queue_empty", "The playback queue is currently empty.")
            await reply_box(interaction, msg, title="QUEUE EMPTY", status="info", ephemeral=True)
            return

        embed = discord.Embed(
            title="◈  PLAYBACK QUEUE",
            color=discord.Color.from_rgb(139, 92, 246)
        )
        if current:
            mins, secs = divmod(current.duration or 0, 60)
            if getattr(current, "is_autoplay", False):
                cur_req = "📻 Autoplay Discovery"
            else:
                cur_req = current.requester.mention if (getattr(current, "requester", None) and hasattr(current.requester, "mention")) else "DJ"
            embed.add_field(
                name="▶ Current Track",
                value=f"• **[{current.title}]({current.webpage_url})**\n  ⏱ `{mins:02d}m {secs:02d}s` • Requested by: {cur_req}",
                inline=False
            )

        if queue:
            lines = []
            for idx, s in enumerate(queue[:10], start=1):
                mins, secs = divmod(s.duration or 0, 60)
                if getattr(s, "is_autoplay", False):
                    s_req = "📻 Autoplay"
                else:
                    s_req = s.requester.mention if (getattr(s, "requester", None) and hasattr(s.requester, "mention")) else "DJ"
                lines.append(f"`{idx}.` **[{s.title}]({s.webpage_url})** (`{mins:02d}:{secs:02d}`) — {s_req}")
            if len(queue) > 10:
                lines.append(f"*... and {len(queue) - 10} more songs in queue*")
            embed.add_field(name="Upcoming in Queue", value="\n".join(lines), inline=False)
        else:
            embed.add_field(name="Upcoming in Queue", value="*No upcoming songs. Use `/play` to add more!*", inline=False)

        embed.set_footer(text=f"Total: {len(queue) + (1 if current else 0)} tracks • Friday High-Fidelity Audio")
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="likes", description="View your saved liked tracks.")
    async def likes_cmd(self, interaction: discord.Interaction):
        uid_str = str(interaction.user.id)
        user_likes = db.liked_songs.get(uid_str, [])

        if not user_likes:
            await reply_box(interaction, "You have not saved any tracks yet.\nClick the **Like** button on any active player to save songs here.", title="SAVED FAVORITES", status="info", ephemeral=True)
            return

        lines = []
        for idx, item in enumerate(user_likes[:15], start=1):
            dur = item.get("duration", 0)
            mins, secs = divmod(dur or 0, 60)
            lines.append(f"`{idx}.` **[{item['title']}]({item['url']})** (`{mins:02d}:{secs:02d}`)")

        if len(user_likes) > 15:
            lines.append(f"*... and {len(user_likes) - 15} more saved favorites*")

        embed = discord.Embed(
            title=f"◈  {interaction.user.display_name.upper()}'S SAVED FAVORITES",
            description="\n".join(lines),
            color=discord.Color.from_rgb(16, 185, 129)
        )
        embed.set_footer(text=f"Total: {len(user_likes)} favorites • Friday Audio Studio")
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="stop", description="Stop music and clear the queue.")
    async def stop(self, interaction: discord.Interaction):
        if not await self._enforce_control_permission(interaction):
            return
        await interaction.response.defer()
        vc = interaction.guild.voice_client
        state = self.get_state(interaction.guild.id)
        self._next_play_token(state)
        state["_stopping"] = True
        self._reset_guild_playback_state(state, clear_queue=True, clear_session=True)
        self._cancel_idle_timer(interaction.guild.id)

        if vc and (vc.is_playing() or vc.is_paused()):
            if vc.channel:
                await self.clear_voice_channel_status(vc.channel)
            vc.stop()
            msg = self.get_resp(interaction.guild_id, "music_stopped", "Playback stopped and queue cleared.")
            await reply_box(interaction, msg, title="PLAYBACK STOPPED", status="danger")
        else:
            if vc and vc.channel:
                await self.clear_voice_channel_status(vc.channel)
            msg = self.get_resp(interaction.guild_id, "music_nothing_playing", "Nothing was currently playing.")
            await reply_box(interaction, msg, title="PLAYBACK STOPPED", status="info")

    @app_commands.command(name="filter", description="Set audio equalization and mastering profile in real time.")
    @app_commands.describe(preset="Select an audio mastering profile")
    @app_commands.choices(preset=[
        app_commands.Choice(name="🎧 Studio Master (Spotify Premium Tuned)", value="studio"),
        app_commands.Choice(name="🔊 Bass Boost (Punchy Sub-Bass)", value="bassboost"),
        app_commands.Choice(name="🎙️ Vocal / Acoustic Boost", value="vocal"),
        app_commands.Choice(name="🌙 Nightcore (Fast & High Pitch)", value="nightcore"),
        app_commands.Choice(name="☕ Lo-Fi (Warm Analog Chill)", value="lofi"),
        app_commands.Choice(name="🎼 Treble Boost (Crisp Highs)", value="treble"),
        app_commands.Choice(name="🌀 8D Spatial Audio (Surround)", value="8d"),
        app_commands.Choice(name="⚡ Flat / Pure Raw (No EQ)", value="flat"),
    ])
    async def filter_cmd(self, interaction: discord.Interaction, preset: str):
        if not await self._enforce_control_permission(interaction):
            return
        state = self.get_state(interaction.guild.id)
        profile = AUDIO_FILTERS.get(preset, AUDIO_FILTERS["studio"])

        vc = interaction.guild.voice_client
        if vc and vc.is_connected() and state.get("current") and not state.get("_stopping"):
            await interaction.response.defer()
            ok, actual_seek, err_msg = await self._restart_current_stream(
                interaction.guild.id,
                new_filter=preset,
            )
            if ok:
                mins, secs = divmod(actual_seek, 60)
                await reply_box(
                    interaction,
                    f"DSP mastering switched to **{profile['name']}**.\n\n*{profile['description']}*\n• Resumed cleanly at `{mins:02d}:{secs:02d}`.",
                    title="EQ FILTER APPLIED",
                    status="success"
                )
            else:
                await reply_box(
                    interaction,
                    f"Could not switch DSP mastering to **{profile['name']}** (`{err_msg}`).\nPrevious playback state was preserved.",
                    title="EQ FILTER FAILED",
                    status="warning"
                )
        else:
            state["filter"] = preset
            await reply_box(
                interaction,
                f"Master profile set to **{profile['name']}**.\n*{profile['description']}*\nWill apply to the next track played.",
                title="EQ FILTER PRESET",
                status="info"
            )

    @app_commands.command(name="autoplay", description="Toggle intelligent music autoplay matching current track mood & language.")
    async def autoplay_cmd(self, interaction: discord.Interaction):
        if not await self._enforce_control_permission(interaction):
            return
        state = self.get_state(interaction.guild_id)
        new_status = not state.get("autoplay", False)
        state["autoplay"] = new_status

        if new_status:
            cur = state.get("current")
            dur = int(getattr(cur, "duration", 0) or 0) if cur else 0
            el = self.get_elapsed_seconds(state, dur) if cur else 0
            if not state.get("queue") and (not cur or dur <= 0 or (dur - el) <= 18):
                asyncio.create_task(self.ensure_autoplay_queued(interaction.guild_id))
            desc = "Autoplay enabled! Matching songs will be fetched cleanly ~10 seconds before the current track finishes."
        else:
            state["queue"] = [s for s in state.get("queue", []) if not getattr(s, "is_autoplay", False)]
            desc = "Autoplay disabled. Playback will stop once the current queue finishes."
        asyncio.create_task(self.refresh_now_playing_card(interaction.guild_id, view=MusicControlView(self, interaction.guild_id)))
        await reply_box(
            interaction,
            desc,
            title=f"AUTOPLAY {'ENABLED' if new_status else 'DISABLED'}",
            status="audio"
        )

    playlist_group = app_commands.Group(name="playlist", description="Manage and play personal music playlists")

    @playlist_group.command(name="add", description="Add a track to your personal playlist (or current playing track if omitted).")
    @app_commands.describe(
        name="Name of your playlist (e.g. Favorites, Gym, Sad Melodies, Bollywood)",
        music="Song title, artist, or URL (optional; if omitted, saves the currently playing song in VC)"
    )
    async def playlist_add(self, interaction: discord.Interaction, name: str, music: Optional[str] = None):
        await interaction.response.defer(ephemeral=True)
        clean_name = name.strip()[:40]
        if not clean_name:
            return await interaction.followup.send("❌ Please provide a valid playlist name.", ephemeral=True)

        uid = str(interaction.user.id)
        user_pls = db.playlists.setdefault(uid, {})
        existing_name = resolve_user_playlist_name(user_pls, clean_name)
        target_name = existing_name or clean_name
        pl_tracks = user_pls.setdefault(target_name, [])

        if len(pl_tracks) >= 150:
            return await interaction.followup.send(f"◈ Playlist **{target_name}** is at maximum capacity (150 tracks).", ephemeral=True)

        song_to_add = None
        if music:
            try:
                info = await self.extract_audio_info(music)
                song_to_add = {
                    "title": info["title"],
                    "url": info["webpage_url"],
                    "duration": info.get("duration", 0)
                }
            except Exception as e:
                return await interaction.followup.send(f"◈ Could not resolve audio for `{music}`: {e}", ephemeral=True)
        else:
            state = self.get_state(interaction.guild_id)
            current = state.get("current")
            if not current:
                return await interaction.followup.send("◈ No track is currently playing in VC. Please specify a song name or URL: `/playlist add name:<name> music:<song>`.", ephemeral=True)
            song_to_add = {
                "title": current.title,
                "url": current.webpage_url,
                "duration": current.duration
            }

        if any(item.get("url") == song_to_add["url"] for item in pl_tracks):
            return await interaction.followup.send(f"◈ **[{song_to_add['title']}]({song_to_add['url']})** is already inside playlist **{target_name}**.", ephemeral=True)

        pl_tracks.append(song_to_add)
        db.active_playlists[uid] = target_name
        db.save_data()

        embed = make_box_embed(
            title="Playlist Updated",
            description=f"Saved **[{song_to_add['title']}]({song_to_add['url']})** into playlist **{target_name}**!\nTotal tracks in `{target_name}`: **{len(pl_tracks)}**\n*Play it anytime using `/playlist play`.*",
            status="success"
        )
        await interaction.followup.send(embed=embed, ephemeral=True)

    @playlist_group.command(name="play", description="Enqueue all tracks from your personal playlist into the voice channel.")
    @app_commands.describe(name="Name of your saved playlist")
    async def playlist_play(self, interaction: discord.Interaction, name: str):
        if not interaction.user.voice or not interaction.user.voice.channel:
            return await reply_box(interaction, "You must join a voice channel first.", title="VOICE CHANNEL REQUIRED", status="warning", ephemeral=True)

        await interaction.response.defer()
        uid = str(interaction.user.id)
        user_pls = db.playlists.get(uid, {})
        canonical = resolve_user_playlist_name(user_pls, name)
        pl_tracks = user_pls.get(canonical) if canonical else None

        if not pl_tracks:
            return await reply_box(interaction, f"Playlist **{name.strip()}** not found or is empty. Use `/playlist list` to see your playlists.", title="PLAYLIST EMPTY", status="error", ephemeral=True)

        vc, warn = await self.ensure_voice_connection(interaction)
        if not vc:
            is_busy = bool(warn and "already connected" in warn.lower())
            return await reply_box(
                interaction,
                warn or "Could not connect to voice channel.",
                title="VOICE CHANNEL BUSY" if is_busy else "CONNECTION FAILED",
                status="warning" if is_busy else "danger"
            )

        state = self.get_state(interaction.guild_id)
        state["channel"] = interaction.channel
        state["_stopping"] = False
        if not vc.is_playing() and not vc.is_paused() and not state.get("current"):
            state["session_requester_id"] = interaction.user.id

        added = 0
        for item in pl_tracks:
            song = Song(
                title=item["title"],
                url=item["url"],
                webpage_url=item["url"],
                duration=item.get("duration", 0),
                requester=interaction.user
            )
            try:
                self.enqueue_user_song(state, song)
                added += 1
            except ValueError:
                break

        if not vc.is_playing() and not vc.is_paused():
            self.play_next(interaction.guild_id, expected_token=state.get("_play_token"))

        embed = make_box_embed(
            title="Playlist Loaded",
            description=f"Enqueued **{added} tracks** from playlist **{canonical}** into the queue!\nUse `/queue` to view upcoming songs.",
            status="audio"
        )
        await interaction.followup.send(embed=embed)

    @playlist_group.command(name="list", description="List all your saved personal playlists.")
    async def playlist_list(self, interaction: discord.Interaction):
        uid = str(interaction.user.id)
        user_pls = db.playlists.get(uid, {})

        if not user_pls:
            return await reply_box(interaction, "You haven't created any playlists yet.\nCreate one with `/playlist add name:<name> music:<song>` or click **Save to Playlist** on any player card!", title="NO PLAYLISTS", status="info", ephemeral=True)

        lines = []
        for idx, (p_name, tracks) in enumerate(user_pls.items(), start=1):
            lines.append(f"`{idx}.` ◈ **{p_name}** — `{len(tracks)} songs`")

        embed = discord.Embed(
            title="◈  Your Personal Playlists",
            description="\n".join(lines),
            color=discord.Color.from_rgb(139, 92, 246)
        )
        embed.set_footer(text=f"Total: {len(user_pls)} playlists • Friday Audio Studio")
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @playlist_group.command(name="view", description="View songs inside a specific personal playlist.")
    @app_commands.describe(name="Playlist name")
    async def playlist_view(self, interaction: discord.Interaction, name: str):
        uid = str(interaction.user.id)
        user_pls = db.playlists.get(uid, {})
        canonical = resolve_user_playlist_name(user_pls, name)
        tracks = user_pls.get(canonical) if canonical else None

        if not tracks:
            return await reply_box(interaction, f"Playlist **{name.strip()}** does not exist or is empty.", title="PLAYLIST EMPTY", status="error", ephemeral=True)

        lines = []
        for idx, t in enumerate(tracks[:20], start=1):
            dur = t.get("duration", 0)
            mins, secs = divmod(dur, 60)
            time_str = f" (`{mins:02d}:{secs:02d}`)" if dur else ""
            lines.append(f"`{idx}.` **[{t['title']}]({t['url']})**{time_str}")

        if len(tracks) > 20:
            lines.append(f"*... and {len(tracks) - 20} more tracks*")

        embed = discord.Embed(
            title=f"◈  Playlist: {canonical}",
            description="\n".join(lines),
            color=discord.Color.from_rgb(16, 185, 129)
        )
        embed.set_footer(text=f"Total: {len(tracks)} songs • Play with /playlist play")
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @playlist_group.command(name="remove", description="Remove a track from a playlist by index.")
    @app_commands.describe(name="Playlist name", track_number="Song number from /playlist view")
    async def playlist_remove(self, interaction: discord.Interaction, name: str, track_number: int):
        uid = str(interaction.user.id)
        user_pls = db.playlists.get(uid, {})
        canonical = resolve_user_playlist_name(user_pls, name)
        tracks = user_pls.get(canonical) if canonical else None

        if not tracks:
            return await reply_box(interaction, f"Playlist **{name.strip()}** does not exist.", title="PLAYLIST NOT FOUND", status="error", ephemeral=True)

        if track_number < 1 or track_number > len(tracks):
            return await reply_box(interaction, f"Invalid track number. Please enter a number between 1 and {len(tracks)}.", title="INVALID INDEX", status="warning", ephemeral=True)

        removed = tracks.pop(track_number - 1)
        db.save_data()
        await reply_box(interaction, f"Removed **{removed['title']}** from playlist **{canonical}**.\nRemaining tracks: **{len(tracks)}**", title="TRACK REMOVED", status="success", ephemeral=True)

    @playlist_group.command(name="delete", description="Delete an entire playlist.")
    @app_commands.describe(name="Playlist name to delete")
    async def playlist_delete(self, interaction: discord.Interaction, name: str):
        uid = str(interaction.user.id)
        user_pls = db.playlists.get(uid, {})
        canonical = resolve_user_playlist_name(user_pls, name)

        if not canonical or canonical not in user_pls:
            return await reply_box(interaction, f"Playlist **{name.strip()}** not found.", title="PLAYLIST NOT FOUND", status="error", ephemeral=True)

        del user_pls[canonical]
        if db.active_playlists.get(uid) == canonical:
            if user_pls:
                db.active_playlists[uid] = list(user_pls.keys())[-1]
            else:
                db.active_playlists.pop(uid, None)
        db.save_data()
        await reply_box(interaction, f"Deleted playlist **{canonical}** permanently.", title="PLAYLIST DELETED", status="success", ephemeral=True)

    async def _playlist_name_autocomplete(self, interaction: discord.Interaction, current: str):
        uid = str(interaction.user.id)
        user_pls = db.playlists.get(uid, {})
        q = (current or "").strip().lower()
        choices = []
        for p_name, tracks in user_pls.items():
            if not q or q in p_name.lower():
                choices.append(app_commands.Choice(
                    name=f"{p_name} ({len(tracks)} tracks)"[:100],
                    value=p_name[:100]
                ))
            if len(choices) >= 25:
                break
        return choices

    @playlist_add.autocomplete('name')
    @playlist_play.autocomplete('name')
    @playlist_view.autocomplete('name')
    @playlist_remove.autocomplete('name')
    @playlist_delete.autocomplete('name')
    async def playlist_name_ac(self, interaction: discord.Interaction, current: str):
        return await self._playlist_name_autocomplete(interaction, current)

    async def cog_app_command_error(self, interaction: discord.Interaction, error: app_commands.AppCommandError):
        import traceback
        print(f"[Music AppCommandError] {error}")
        traceback.print_exception(type(error), error, error.__traceback__)
        await reply_box(
            interaction,
            f"An error occurred while executing the music command:\n`{error}`",
            title="MUSIC COMMAND ERROR",
            status="danger",
            ephemeral=False if interaction.response.is_done() else True,
        )

async def setup(bot):
    await bot.add_cog(Music(bot))