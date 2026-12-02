#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GREAT KHANH x AGS JOHIR • ULTIMATE SYSTEM v54.1 (VN+)
Spam liên tục • Checker streaming • Không chờ
AUTO MODE: VN / khanh / 5 acc — tự xoá bot.json cũ, chạy luôn
"""

import os
import sys
import time
import json
import random
import string
import hmac
import hashlib
import re
import uuid
import queue
from datetime import datetime, timedelta
import shutil
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed, wait, FIRST_COMPLETED

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import requests
import urllib3
from Cryptodome.Cipher import AES
from Cryptodome.Util.Padding import pad

try:
    import blackboxprotobuf
except ImportError:
    print("Thiếu blackboxprotobuf, cài:  pip install blackboxprotobuf")
    sys.exit(1)

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# =============================================================================
# CẤU HÌNH
# =============================================================================
PROXY_SOURCE_URL = [
    "https://raw.githubusercontent.com/Monosans/proxy-list/main/proxies/http.txt",
    "https://raw.githubusercontent.com/zaeem20/FREE_PROXY_LIST/master/http.txt",
    "https://raw.githubusercontent.com/ShiftyTR/Proxy-List/master/proxy.txt",
    "https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/http.txt",
    "https://raw.githubusercontent.com/proxifly/free-proxy-list/main/proxies/protocols/http/data.txt",
]

THREADS         = 30
CHECK_THREADS   = 150
PROXY_TIMEOUT   = (4, 6)
HTTP_TIMEOUT    = (8, 15)
PROXY_RETRY     = 3
PROXY_429_LIMIT = 10
CHECK_INTERVAL  = 180
ACQUIRE_TIMEOUT = 2
BOT_FILE        = "bot.json"
EXPIRE_DAYS     = 30

# ── AUTO MODE CONFIG ──
DEFAULT_SERVER   = 7          # 7 = VN
DEFAULT_NAME     = "khanh"
DEFAULT_TARGET   = 5
AUTO_BACKUP_JSON = False      # True = backup bot.json trước khi xoá

# =============================================================================
# UI
# =============================================================================
class C:
    RESET  = "\033[0m"
    BOLD   = "\033[1m"
    RED    = "\033[38;2;255;70;70m"
    GOLD   = "\033[38;2;255;215;0m"
    TEXT   = "\033[38;2;235;235;235m"
    DIM    = "\033[38;2;130;130;130m"
    CYAN   = "\033[38;2;0;220;255m"
    GREEN  = "\033[38;2;0;255;140m"
    PURPLE = "\033[38;2;200;120;255m"

BOX_TOP = "╭═══════════════════ ༺ 𝙺𝙷𝙰𝙽𝙷 𝚉𝙰𝙷𝙸𝚁 ༻ ═══════════════════╮"
BOX_MID = "├─────────────────────────────────────────────────────────┤"
BOX_BOT = "╰─────────────────────────────────────────────────────────╯"
BOX_W   = 57

ANSI_RE = re.compile(r'\x1b\[[0-9;]*m')


def strip_ansi(s):
    return ANSI_RE.sub('', s)


def vis_len(s):
    return len(strip_ansi(s))


def term_cols():
    return shutil.get_terminal_size((80, 20)).columns


def print_centered(text=""):
    pad = max(0, (term_cols() - vis_len(text)) // 2)
    print(" " * pad + text)


PRINT_LOCK = threading.Lock()


def _log(icon, color, msg):
    with PRINT_LOCK:
        print_centered(f"{color}{icon}{C.RESET} {C.TEXT}{msg}{C.RESET}")


def log_info(m):
    _log("◈", C.CYAN, m)


def log_ok(m):
    _log("✔", C.GREEN, m)


def log_warn(m):
    _log("⚠", C.GOLD, m)


def log_err(m):
    _log("✖", C.RED, m)

# =============================================================================
# BOT.JSON
# =============================================================================
BOT_LOCK = threading.Lock()
BOT_DATA = {"bots": []}


def _now_str():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _expire_str():
    return (datetime.now() + timedelta(days=EXPIRE_DAYS)).strftime("%Y-%m-%d %H:%M:%S")


def bot_load():
    global BOT_DATA
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), BOT_FILE)
    if not os.path.exists(path):
        BOT_DATA = {"bots": []}
        return 0
    try:
        with open(path, "r", encoding="utf-8") as f:
            d = json.load(f)
        BOT_DATA = d if isinstance(d, dict) and isinstance(d.get("bots"), list) else {"bots": []}
    except Exception:
        BOT_DATA = {"bots": []}
    return len(BOT_DATA["bots"])


def bot_save():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), BOT_FILE)
    tmp = path + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(BOT_DATA, f, indent=4, ensure_ascii=False)
        os.replace(tmp, path)
    except Exception as e:
        log_warn(f"bot_save: {e}")


def _uid_exists(uid_str):
    for b in BOT_DATA["bots"]:
        for a in b.get("access_bot", []):
            if str(a.get("uid")) == str(uid_str):
                return True
    return False


def bot_add(acc, name_prefix):
    with BOT_LOCK:
        uid = str(acc["uid"])
        pwd = str(acc["password"])
        if _uid_exists(uid):
            return "duplicate"
        new_id = 1
        for b in BOT_DATA["bots"]:
            try:
                new_id = max(new_id, int(b.get("bot_id", 0)) + 1)
            except Exception:
                pass
        now = _now_str()
        expire = _expire_str()
        entry = {
            "bot_id": new_id,
            "auth_bot_login": {"access_token": f"{uid}:{pwd}"},
            "access_bot": [{
                "uid": uid,
                "expire": expire,
                "created_at": now,
                "updated_at": now,
            }],
            "active_clan": True,
            "botid": int(acc["account_id"]) if str(acc["account_id"]).isdigit() else acc["account_id"],
            "nickname": acc.get("name", name_prefix),
            "type": "telegram",
        }
        BOT_DATA["bots"].append(entry)
        bot_save()
        return "added"

# =============================================================================
# PROXY
# =============================================================================
CHECK_URL = "https://100067.connect.garena.com/"


def parse_proxy(pstr):
    if not pstr:
        return None
    if "://" in pstr:
        return {"http": pstr, "https": pstr}
    parts = pstr.split(":")
    if len(parts) == 2:
        u = f"http://{pstr}"
        return {"http": u, "https": u}
    if len(parts) == 4:
        ip, port, user, pw = parts
        u = f"http://{user}:{pw}@{ip}:{port}"
        return {"http": u, "https": u}
    return None


def check_one_proxy(pstr):
    parsed = parse_proxy(pstr)
    if not parsed:
        return pstr, False
    try:
        r = requests.get(
            CHECK_URL,
            proxies=parsed,
            verify=False,
            timeout=PROXY_TIMEOUT,
            headers={"User-Agent": "GarenaMSDK/4.0.44"},
            allow_redirects=False,
        )
        return pstr, r.status_code in (200, 400, 401, 404, 405)
    except Exception:
        return pstr, False


class ProxyPool:
    def __init__(self):
        self._lock = threading.Lock()
        self._q = queue.Queue()
        self._fail = {}
        self._cnt429 = {}
        self._dead = set()
        self._seen = set()

    def reset(self):
        with self._lock:
            while not self._q.empty():
                try:
                    self._q.get_nowait()
                except queue.Empty:
                    break
            self._fail = {}
            self._cnt429 = {}
            self._dead = set()
            self._seen = set()

    def add(self, p):
        with self._lock:
            if p in self._seen:
                return False
            self._seen.add(p)
            self._q.put(p)
            return True

    def acquire(self, timeout=None):
        try:
            return self._q.get(timeout=timeout)
        except queue.Empty:
            return None

    def release(self, p, fail=False):
        if not p:
            return
        with self._lock:
            if p not in self._seen:
                return
            if fail:
                c = self._fail.get(p, 0) + 1
                self._fail[p] = c
                if c >= 3:
                    self._dead.add(p)
                    return
        self._q.put(p)

    def record_429(self, p):
        if not p:
            return
        with self._lock:
            c = self._cnt429.get(p, 0) + 1
            self._cnt429[p] = c
            if c >= PROXY_429_LIMIT:
                self._dead.add(p)
                return
        self._q.put(p)

    def alive(self):
        return self._q.qsize()

    def dead(self):
        with self._lock:
            return len(self._dead)


PROXY_POOL = ProxyPool()


def _fetch_all_urls():
    seen = set()
    out = []
    lock = threading.Lock()

    def fetch_one(url):
        try:
            r = requests.get(
                url,
                timeout=10,
                verify=False,
                headers={"User-Agent": "Mozilla/5.0"},
            )
            if r.status_code == 200:
                local = []
                for ln in r.text.splitlines():
                    ln = ln.strip()
                    if not ln or ln.startswith("#") or ":" not in ln:
                        continue
                    local.append(ln)
                with lock:
                    for ln in local:
                        if ln not in seen:
                            seen.add(ln)
                            out.append(ln)
        except Exception:
            pass

    ths = [threading.Thread(target=fetch_one, args=(u,), daemon=True) for u in PROXY_SOURCE_URL]
    for t in ths:
        t.start()
    for t in ths:
        t.join(timeout=12)
    return out


def _check_stream(proxy_list, stop_event):
    if not proxy_list:
        return 0
    found = 0
    with ThreadPoolExecutor(max_workers=CHECK_THREADS) as ex:
        futs = [ex.submit(check_one_proxy, p) for p in proxy_list]
        for f in as_completed(futs):
            if stop_event.is_set():
                break
            try:
                p, okf = f.result()
                if okf and PROXY_POOL.add(p):
                    found += 1
            except Exception:
                pass
    return found


def proxy_checker_loop(stop_event):
    round_no = 0
    while not stop_event.is_set():
        round_no += 1
        t0 = time.time()
        log_info(f"[CHECKER #{round_no}] Fetch {len(PROXY_SOURCE_URL)} URL song song...")
        raw = _fetch_all_urls()
        if not raw:
            log_warn("[CHECKER] Không fetch được proxy — thử lại sau 3s")
            stop_event.wait(3)
            continue
        log_info(f"[CHECKER] Có {len(raw)} proxy thô — check streaming...")
        PROXY_POOL.reset()
        found = _check_stream(raw, stop_event)
        dt = time.time() - t0
        log_ok(f"[CHECKER] Xong {dt:.1f}s — sống {found}/{len(raw)} | pool: {PROXY_POOL.alive()}")
        stop_event.wait(CHECK_INTERVAL)

# =============================================================================
# GARENA CONFIG
# =============================================================================
GUEST_REGISTER = "https://ffmconnect.live.gop.garenanow.com/api/v2/oauth/guest:register"
TOKEN_GRANT    = "https://ffmconnect.live.gop.garenanow.com/api/v2/oauth/guest/token:grant"
MAJOR_REGISTER = "https://loginbp.ppmainecoonghj.com/MajorRegister"
NEWBIE_CHOICE  = "https://loginbp.ppmainecoonghj.com/ChooseNewbieChoice"

MAIN_KEY = bytes.fromhex(
    '326565343438313965396234353938383435313431303637'
    '6232383136323138373464306435643761663964386637653030'
    '6331653534373135623764316533'
)
AES_KEY = bytes([89, 103, 38, 116, 99, 37, 68, 69, 117, 104, 54, 37, 90, 99, 94, 56])
AES_IV  = bytes([54, 111, 121, 90, 68, 114, 50, 50, 69, 51, 121, 99, 104, 106, 77, 37])
CLIENT_SECRET = "2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3"
APP_ID       = 100067
RELEASE_VER  = "OB55"
GAME_VERSION = "2.132.4"

USERAGENTS_MSDK = [
    "GarenaMSDK/4.0.44(ASUS_AI2501_B ;Android 12;en;US;app 2.132.1 2019118525;)",
    "GarenaMSDK/4.0.42(SM-S918B ;Android 14;en;US;app 2.132.1 2019118525;)",
    "GarenaMSDK/4.0.45(Pixel 7 ;Android 14;en;US;app 2.132.1 2019118525;)",
    "GarenaMSDK/4.0.43(OnePlus 11 ;Android 14;en;US;app 2.132.1 2019118525;)",
    "GarenaMSDK/4.0.41(Xiaomi 13 ;Android 13;en;US;app 2.132.1 2019118525;)",
    "GarenaMSDK/4.0.40(POCO F5 ;Android 13;en;US;app 2.132.1 2019118525;)",
    "GarenaMSDK/4.0.39(Redmi Note 11 ;Android 12;en;US;app 2.132.1 2019118525;)",
    "GarenaMSDK/4.0.38(SM-A546B ;Android 14;en;US;app 2.132.1 2019118525;)",
]

HEADERS_MSDK = {
    "User-Agent": USERAGENTS_MSDK[0],
    "Content-Type": "application/json; charset=utf-8",
    "Connection": "keep-alive",
}
HEADERS_LOGINBP = {
    'Host': 'loginbp.ppmainecoonghj.com',
    'User-Agent': 'UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)',
    'Accept': '*/*',
    'Accept-Encoding': 'deflate, gzip',
    'Authorization': 'Bearer',
    'X-GA': 'v1 1',
    'ReleaseVersion': RELEASE_VER,
    'Content-Type': 'application/x-www-form-urlencoded',
    'X-Unity-Version': '2018.4.12f1',
}

# =============================================================================
# HELPERS
# =============================================================================
def h2o():
    return hashlib.sha256(
        ''.join(random.choice(string.ascii_letters + string.digits) for _ in range(32)).encode()
    ).hexdigest().upper()


DEFAULT_NAMES = ["khanh", "khanhmod"]
SUPERSCRIPT_DIGITS = "¹²³⁴⁵⁶⁷⁸⁹"


def co2():
    prefix = random.choice(DEFAULT_NAMES)
    avail = 12 - len(prefix)
    suffix = "".join(random.choice(SUPERSCRIPT_DIGITS) for _ in range(max(1, avail)))
    return f"{prefix}{suffix}".encode("utf-8")


def enc_aes(data):
    return AES.new(AES_KEY, AES.MODE_CBC, AES_IV).encrypt(pad(data, AES.block_size))


def encode_f14(s):
    ks = [
        0x30, 0x30, 0x30, 0x32, 0x30, 0x31, 0x37, 0x30, 0x30, 0x30, 0x30, 0x30, 0x32, 0x30, 0x31, 0x37,
        0x30, 0x30, 0x30, 0x30, 0x30, 0x32, 0x30, 0x31, 0x37, 0x30, 0x30, 0x30, 0x30, 0x30, 0x32, 0x30,
    ]
    return bytes(ord(c) ^ ks[i % len(ks)] for i, c in enumerate(s))


def _tf(t):
    return {'type': t, 'name': ''}


typedef_reg = {
    '1': _tf('bytes'), '2': _tf('bytes'), '3': _tf('bytes'), '5': _tf('int'),
    '6': _tf('int'), '7': _tf('int'), '13': _tf('int'), '14': _tf('bytes'),
    '15': _tf('bytes'), '16': _tf('int'), '20': _tf('bytes'), '21': _tf('int'),
    '22': _tf('bytes'),
}
typedef_newbie = {'1': _tf('int'), '2': _tf('int'), '3': _tf('int')}

FIELD_22 = bytes.fromhex(
    "4747524501010100620200001052aa0d669c6a368f08338060d2ee0690053af84a41edcd3558556ec10f24f46c93ac64ca41a16732c46a2cb071246a79b8929032f9e1b6f4ef331bd53cabf29b09b97349a46e9863c0314e1a0d80819fef8aabf03876b3d037db354a7ccb5c1bce96411fb3753f6f50e44c69c4ed617fa30efb8ffc0517ff2f636739be1f304d999cfd6fd48bf69454199794c3dc88f55a4bdbd66534d5a061359cdfd1fb680cd37918df9fdb3cf7d80067b0a3506c90063cf62b2ccec11e23913a2fd7c4ef091331967bb518a5ad1e551146b90821be800883abadde39d6c80a5d798611466c748f075481806c5842ce45e6bd4e3368ec08fe2ec41ceb880cd86249eb71693f79f0bccf9e590c3fae12519fe08c7a1905d0927690109e0df28574bb14847225db1a59230e6662ed7730e15ff9a6c815cb41b420edeada735a4b03e181037c37c2c850257311df2f07b0a56e759372cbd0268e3f13a292ee4373e38ab5096e0342a5e0d7fec6da2bbc265d74baadd2b24ee4f74862f82c21d6694bac53f8ce80312a30068a6276a641c19b11d0305c6fe2f531ac7de578b29f543697f5c73663e6f23aa15277b6122dcd4d4171e38f9ac0b173f39c58416a16c5c1f4a35acd065ce78f449cf538a249339e763272d458e4ed86c976591a9c066b3a37111e44091eb6b5a795249f3e5145db022a6055f2cc675936391312f688f89627845df222a91156555225be36f9714a0ba50246d0f003bda3c9c1292ab73b4f79635ddd023218eda93a302d79e023404c14396544a930b98ed54771aca7fec10d095587685b473e81a9619764fad9256529dcd6e911f4f4629612287d4ee3ec5389f6ec4ec020b0e2aac017232a9197be9e46239ce690fe5d4872b2e98e651510c971667f3aca8b59f3e9d50e43"
)

# =============================================================================
# REGISTER
# =============================================================================
def register_one(proxy_str):
    if not proxy_str:
        return None, "no_proxy", "proxy"
    session = requests.Session()
    session.verify = False
    parsed = parse_proxy(proxy_str)
    if parsed:
        session.proxies.update(parsed)

    try:
        pwd = h2o()
        body = json.dumps(
            {"app_id": APP_ID, "client_type": 2, "password": pwd, "source": 2},
            separators=(",", ":"),
        )
        sig = hmac.new(MAIN_KEY, body.encode(), hashlib.sha256).hexdigest()
        h = dict(HEADERS_MSDK)
        h["User-Agent"] = random.choice(USERAGENTS_MSDK)
        h["Authorization"] = "Signature " + sig

        r = session.post(GUEST_REGISTER, headers=h, data=body, verify=False, timeout=HTTP_TIMEOUT)
        if r.status_code == 429:
            return None, "guest 429", "429"
        if r.status_code != 200:
            return None, f"guest {r.status_code}", "other"

        uid = r.json()["data"]["uid"]
        gl = f"02-{uuid.uuid4()}"
        grant_body = {
            "client_id": APP_ID,
            "client_secret": CLIENT_SECRET,
            "client_type": 2,
            "device_id": gl,
            "password": pwd,
            "response_type": "token",
            "uid": int(uid),
        }
        r2 = session.post(
            TOKEN_GRANT,
            headers=HEADERS_MSDK,
            json=grant_body,
            verify=False,
            timeout=HTTP_TIMEOUT,
        )
        if r2.status_code == 429:
            return None, "grant 429", "429"
        if r2.status_code != 200:
            return None, f"grant {r2.status_code}", "other"

        gd = r2.json()["data"]
        access_token, open_id = gd["access_token"], gd["open_id"]

        ni = co2()
        reg_msg = {
            '1': ni,
            '2': access_token.encode(),
            '3': open_id.encode(),
            '5': 102000007,
            '6': 4,
            '7': 1,
            '13': 1,
            '14': encode_f14(open_id),
            '15': b'vi',
            '16': 2,
            '20': GAME_VERSION.encode(),
            '21': 1,
            '22': FIELD_22,
        }
        hdr = dict(HEADERS_LOGINBP)
        rr = session.post(
            MAJOR_REGISTER,
            headers=hdr,
            data=enc_aes(blackboxprotobuf.encode_message(reg_msg, typedef_reg)),
            verify=False,
            timeout=HTTP_TIMEOUT,
        )
        if rr.status_code == 429:
            return None, "majorreg 429", "429"
        if rr.status_code != 200:
            return None, f"majorreg {rr.status_code}", "other"

        res, _ = blackboxprotobuf.decode_message(rr.content)
        acc_id = res.get('3') or res.get(b'3') if isinstance(res, dict) else None
        if not acc_id:
            return None, "no account_id", "other"

        nr = session.post(
            NEWBIE_CHOICE,
            headers=hdr,
            data=enc_aes(blackboxprotobuf.encode_message({'1': int(acc_id), '2': 2, '3': 3}, typedef_newbie)),
            verify=False,
            timeout=HTTP_TIMEOUT,
        )
        if nr.status_code == 429:
            return None, "newbie 429", "429"
        if nr.status_code != 200:
            return None, f"newbie {nr.status_code}", "other"

        ni_str = ni.decode('utf-8', errors='ignore')
        return {
            "uid": str(uid),
            "password": str(pwd),
            "name": ni_str,
            "account_id": str(acc_id),
            "proxy": proxy_str,
        }, None, None

    except (
        requests.exceptions.ProxyError,
        requests.exceptions.ConnectTimeout,
        requests.exceptions.ReadTimeout,
        requests.exceptions.ConnectionError,
    ) as e:
        return None, f"PROXY_ERR: {type(e).__name__}", "proxy"
    except Exception as e:
        return None, str(e), "other"
    finally:
        try:
            session.close()
        except Exception:
            pass

# =============================================================================
# PREMIUM BOX
# =============================================================================
def _row(label, value, color):
    left = f" {C.DIM}▸ {label:<7}{C.RESET}"
    right = f" {color}{value}{C.RESET}"
    pad = max(0, BOX_W - vis_len(left) - vis_len(right) - 2)
    return f"{C.GOLD}│{C.RESET}{left}{right}{' ' * pad}{C.GOLD}│{C.RESET}"


def print_premium_box(data, idx, total):
    with PRINT_LOCK:
        title = f"{C.BOLD}{C.RED}✦ ACC {idx}/{total} — THÀNH CÔNG ✦{C.RESET}"
        tpad = max(0, BOX_W - vis_len(title))
        tl, tr = " " * (tpad // 2), " " * (tpad - tpad // 2)
        print_centered(f"{C.GOLD}{BOX_TOP}{C.RESET}")
        print_centered(f"{C.GOLD}│{C.RESET}{tl}{title}{tr}{C.GOLD}│{C.RESET}")
        print_centered(f"{C.GOLD}{BOX_MID}{C.RESET}")
        print_centered(_row("Name", data['name'], C.GOLD))
        print_centered(_row("UID", data['uid'], C.RED))
        print_centered(_row("Pass", "GREAT KHANH | @restricted_zu", C.GOLD))
        print_centered(_row("Acc ID", data['account_id'], C.CYAN))
        print_centered(f"{C.GOLD}{BOX_BOT}{C.RESET}\n")

# =============================================================================
# ENGINE — SPAM LIÊN TỤC
# =============================================================================
SUCCESS = FAIL = DUP = NO_PROXY = 0
STATS_LOCK = threading.Lock()
_IDX = 0
_IDX_LOCK = threading.Lock()
TARGET = 5
NAME_PREFIX = "khanh"


def _enough():
    return SUCCESS >= TARGET


def worker(stop_event):
    global SUCCESS, FAIL, DUP, NO_PROXY, _IDX

    if _enough() or stop_event.is_set():
        return

    with _IDX_LOCK:
        _IDX += 1
        idx = _IDX

    acc = None
    err = None

    for _ in range(PROXY_RETRY):
        if stop_event.is_set() or _enough():
            return

        proxy_str = None
        while not stop_event.is_set() and not _enough():
            proxy_str = PROXY_POOL.acquire(timeout=ACQUIRE_TIMEOUT)
            if proxy_str:
                break
            time.sleep(0.05)

        if stop_event.is_set() or _enough():
            if proxy_str:
                PROXY_POOL.release(proxy_str, fail=False)
            return
        if not proxy_str:
            err = "NO_PROXY"
            break

        a, e, et = register_one(proxy_str)

        if stop_event.is_set() or _enough():
            PROXY_POOL.release(proxy_str, fail=False)
            return

        if a:
            acc = a
            PROXY_POOL.release(proxy_str, fail=False)
            break
        else:
            err = e
            if et == "429":
                PROXY_POOL.record_429(proxy_str)
                continue
            elif et == "proxy":
                PROXY_POOL.release(proxy_str, fail=True)
                continue
            else:
                PROXY_POOL.release(proxy_str, fail=False)
                break

    if acc is None:
        if stop_event.is_set() or _enough():
            return
        with STATS_LOCK:
            if err == "NO_PROXY":
                NO_PROXY += 1
            else:
                FAIL += 1
        log_err(f"#{idx} {(err or 'unknown')[:100]}")
        return

    with STATS_LOCK:
        if SUCCESS >= TARGET:
            return
        save_status = bot_add(acc, NAME_PREFIX)
        if save_status == "added":
            SUCCESS += 1
            cur = SUCCESS
            reached = (cur >= TARGET)
        else:
            DUP += 1
            cur = SUCCESS
            reached = False

    if save_status == "added":
        log_ok(f"#{idx} ✓ SAVED  {cur}/{TARGET}  UID: {acc['uid']}")
        print_premium_box(acc, cur, TARGET)
        if reached:
            stop_event.set()
            log_ok(f"🎯 Đã đủ {TARGET}/{TARGET} — THÀNH CÔNG, dừng!")
    else:
        log_warn(f"#{idx} ⚠ DUP  UID: {acc['uid']}")


def engine(target, name_prefix, stop_event):
    global SUCCESS, FAIL, DUP, NO_PROXY, _IDX, TARGET, NAME_PREFIX
    SUCCESS = FAIL = DUP = NO_PROXY = 0
    _IDX = 0
    TARGET = target
    NAME_PREFIX = name_prefix

    log_info(f"TARGET: {TARGET} acc | THREADS: {THREADS} | OUT: {BOT_FILE}")
    start = time.time()

    executor = ThreadPoolExecutor(max_workers=THREADS)
    running = {executor.submit(worker, stop_event) for _ in range(THREADS)}

    try:
        while running and not stop_event.is_set():
            done, running = wait(running, return_when=FIRST_COMPLETED)
            for f in done:
                try:
                    f.result()
                except Exception:
                    pass
            if _enough() or stop_event.is_set():
                for fut in running:
                    fut.cancel()
                break
            while len(running) < THREADS and not stop_event.is_set() and not _enough():
                running.add(executor.submit(worker, stop_event))
    except KeyboardInterrupt:
        log_warn("Dừng bởi người dùng")
    finally:
        try:
            executor.shutdown(wait=False, cancel_futures=True)
        except TypeError:
            executor.shutdown(wait=False)

    dt = time.time() - start
    print()
    print_centered(f"{C.GOLD}{BOX_TOP}{C.RESET}")
    print_centered(f"{C.GOLD}│{C.RESET}{C.BOLD}{C.GREEN}{'✅  HOÀN TẤT THÀNH CÔNG  ✅':^{BOX_W}}{C.RESET}{C.GOLD}│{C.RESET}")
    print_centered(f"{C.GOLD}{BOX_MID}{C.RESET}")
    for k, v, col in [
        ("Target", str(TARGET), C.TEXT),
        ("Saved", str(SUCCESS), C.GREEN),
        ("Duplicate", str(DUP), C.GOLD),
        ("Failed", str(FAIL), C.RED),
        ("No Proxy", str(NO_PROXY), C.PURPLE),
        ("Dead", str(PROXY_POOL.dead()), C.RED),
        ("Alive", str(PROXY_POOL.alive()), C.GREEN),
        ("Time", f"{dt:.1f}s", C.CYAN),
        ("Speed", f"{SUCCESS / max(dt, 1) * 60:.1f} acc/min", C.CYAN),
    ]:
        left = f" {C.DIM}▸ {k:<10}{C.RESET}"
        right = f" {col}{v}{C.RESET}"
        pad = max(0, BOX_W - vis_len(left) - vis_len(right) - 2)
        print_centered(f"{C.GOLD}│{C.RESET}{left}{right}{' ' * pad}{C.GOLD}│{C.RESET}")
    print_centered(f"{C.GOLD}{BOX_BOT}{C.RESET}\n")
    log_info(f"File: {BOT_FILE} (tổng {len(BOT_DATA['bots'])} bot)")

# =============================================================================
# CLEAR BOT.JSON
# =============================================================================
def _clear_bot_json():
    """Xoá bot.json cũ trước khi reg (backup 1 bản phòng hờ)."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), BOT_FILE)
    if not os.path.exists(path):
        log_info(f"{BOT_FILE} chưa có → tạo mới")
        return
    if AUTO_BACKUP_JSON:
        try:
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            bak = f"{path}.bak.{ts}"
            shutil.copy2(path, bak)
            log_info(f"Backup {BOT_FILE} → {os.path.basename(bak)}")
        except Exception as e:
            log_warn(f"Backup lỗi (bỏ qua): {e}")
    try:
        os.remove(path)
        global BOT_DATA
        BOT_DATA = {"bots": []}
        log_ok(f"Đã xoá {BOT_FILE} cũ")
    except Exception as e:
        log_err(f"Xoá {BOT_FILE} lỗi: {e}")

# =============================================================================
# MAIN — AUTO RUN
# =============================================================================
def main():
    _clear_bot_json()
    bot_load()

    checker_stop = threading.Event()
    checker = threading.Thread(target=proxy_checker_loop, args=(checker_stop,), daemon=True)
    checker.start()

    print()
    print_centered(f"{C.GOLD}{BOX_TOP}{C.RESET}")
    t = f"{C.BOLD}{C.GREEN}◈  AUTO REGISTER  ◈{C.RESET}"
    p = max(0, BOX_W - vis_len(t))
    print_centered(f"{C.GOLD}│{C.RESET}{' ' * (p // 2)}{t}{' ' * (p - p // 2)}{C.GOLD}│{C.RESET}")
    print_centered(f"{C.GOLD}{BOX_MID}{C.RESET}")
    print_centered(_row("Server", "VN (7)", C.GREEN))
    print_centered(_row("Name", DEFAULT_NAME, C.GOLD))
    print_centered(_row("Target", str(DEFAULT_TARGET), C.CYAN))
    print_centered(_row("Output", BOT_FILE, C.TEXT))
    print_centered(f"{C.GOLD}{BOX_BOT}{C.RESET}")
    print()

    run_stop = threading.Event()
    try:
        engine(DEFAULT_TARGET, DEFAULT_NAME, run_stop)
    finally:
        checker_stop.set()
        try:
            bot_save()
        except Exception:
            pass


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print()
        log_err("Đã thoát")
        print()