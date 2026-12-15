"""Constants, message encoding and field validation shared by the server and the test client."""

from __future__ import annotations

import ipaddress
import json
import re
from typing import Any

from . import __version__

PROTO = 1
SERVER_NAME = "opfg-server"
SERVER_VERSION = __version__

MAX_LINE = 16 * 1024
MAX_DATAGRAM = 512
MAX_RELAY_DATAGRAM = 1472  # what the relay passes on: a game packet, up to a whole Ethernet frame of UDP payload

# The product's name, in one place (the owner chooses the real one; the launcher has its own in CMakeLists.txt)
PRODUCT_NAME = "Ohera Online"

# game id -> online modes (practice is offline and never reaches the server; online training is "training").
#   op     One Piece: Great Pirate Colosseum (Japan 1.1.0)
#   dbz    Dragon Ball Z: Extreme Butoden (Japan 1.6.0), Phase 3
#   cross  cross battle: a team of one series against a team of the other, as the developers made it (Phase 3)
GAMES: dict[str, tuple[str, ...]] = {
    "op": ("battle", "training"),
    "dbz": ("battle", "training"),
    "cross": ("battle", "training"),
}
# Each app is a product with its own games: its hello says which ("product"; our launchers name none). Kept from the
# server this one is forked from, so a second app could share the instance; this instance has one product.
PRODUCTS: dict[str, tuple[str, ...]] = {
    "opfg": ("op", "dbz", "cross"),
}
DEFAULT_PRODUCT = "opfg"
PRODUCT_MIN_CLIENT: dict[str, str] = {}
# the modes whose players can pick on the game's own select screen (the launcher's "-"): a series' next match goes
# back there in them
SELECT_SCREEN_MODES: frozenset[str] = frozenset({"battle", "training"})
# the modes whose matches end with the players' games waiting on the character select screen for the next one
# (app.py _holds_select)
HOLD_SELECT_MODES: frozenset[str] = frozenset({"battle"})
# Online Practice: two friends by a lobby's code (never listed, never queued), fights without a timer or a knockout
# until one of them goes back to the select screen; nothing is recorded
LOBBY_ONLY_MODES: frozenset[str] = frozenset({"training"})
# Ranked is Kombat only (1.0.15): Chess, Puzzle and Motor Kombat are played in Kasual and lobbies. Their old ranked
# records stay in the database, out of every list (no ranked search, leaderboard or profile entry)
RANKED_MODES: frozenset[str] = frozenset({"battle"})
# the modes whose players always pick on the game's own select screen, whatever a launcher sends: nobody's fighter is
# picked for them, in a series' next match either (Online Practice; Puzzle Kombat since 1.0.15)
PICK_IN_GAME_MODES: frozenset[str] = frozenset({"training"})
# the ranked record whose title a mode's players show (lobby members, the badges in the game): a mode with no record of
# its own shows the one its fights are (1.0.14: Online Practice showed every player as a new one, a Beginner; 1.0.15:
# the side modes, out of ranked)
TITLE_MODE: dict[str, str] = {"training": "battle"}
REGIONS: tuple[str, ...] = ("na", "sa", "eu", "me", "af", "as", "oc")

NAME_RE = re.compile(r"^[A-Za-z0-9_-]{3,16}$")
# what a refused name is told (LAUNCHER.md 5): the same rule in words a player reads in the game's menu
NAME_RULE = "An account name is 3 to 16 letters (A-Z, no accents), digits, '_' or '-': no spaces or other signs."

CHARACTER_RE = re.compile(r"^[A-Za-z0-9_.-]{0,24}$")
BUILD_RE = re.compile(r"^[A-Za-z0-9_.:-]{0,96}$")
TOKEN_RE = re.compile(r"^[0-9a-f]{16,128}$")
PASSWORD_MIN, PASSWORD_MAX = 6, 128
LOBBY_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
LOBBY_CODE_LEN = 5
LOBBY_NAME_MAX = 32
CHAT_MAX = 200
ROUNDS_ALLOWED = (1, 3, 5)
DELAY_MAX = 4
# what a launcher can do beyond the protocol's start, as its hello says (`features`) and the server's welcome lists:
# "koth", King of the Hill lobbies (docs/PROTOCOL.md 1.10.2)
# "roster", the cross battle setting (docs/LAUNCHER.md 4.9): its launcher sends the roster to its game, so it may
# join a room whose roster is not One Piece's alone
FEATURES: tuple[str, ...] = ("koth", "roster")
RATING_MIN, RATING_MAX = 1, 10  # a King of the Hill rating of the winner, a whole number


class ProtocolError(Exception):
    """A request that cannot be served; turned into an `error` message for the client."""

    def __init__(self, code: str, message: str = "") -> None:
        super().__init__(message or code)
        self.code = code
        self.message = message or code.replace("_", " ")


def encode(msg: dict[str, Any]) -> bytes:
    """One NDJSON line."""
    return (json.dumps(msg, separators=(",", ":"), ensure_ascii=False) + "\n").encode("utf-8")


def encode_datagram(msg: dict[str, Any]) -> bytes:
    return json.dumps(msg, separators=(",", ":")).encode("utf-8")


def decode_line(line: bytes) -> dict[str, Any]:
    try:
        msg = json.loads(line.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ProtocolError("bad_json", "Message is not valid JSON.") from exc
    if not isinstance(msg, dict) or not isinstance(msg.get("type"), str):
        raise ProtocolError("bad_json", "Message must be a JSON object with a string 'type'.")
    return msg


def parse_version(text: str) -> tuple[int, ...]:
    parts = []
    for piece in str(text).split("."):
        digits = re.match(r"\d+", piece)
        parts.append(int(digits.group(0)) if digits else 0)
    return tuple(parts) or (0,)


def version_at_least(version: str, minimum: str) -> bool:
    a, b = parse_version(version), parse_version(minimum)
    width = max(len(a), len(b))
    return a + (0,) * (width - len(a)) >= b + (0,) * (width - len(b))


# where a launcher too old for the server is sent when no update file names a release: none yet. Self-update stays
# off until the owner sets up a release feed (the server's --update-file names a release; without one none is offered)
RELEASES_PAGE = ""


def download_link(url: Any) -> bool:
    """A link launchers may download from: https, or plain http to this PC (development)."""
    return isinstance(url, str) and len(url) <= 500 and (
        url.startswith("https://") or re.match(r"http://(127\.0\.0\.1|localhost)(:\d+)?/", url) is not None)


def parse_update(data: Any) -> dict[str, Any]:
    """The release launchers are offered (the server's update file); ValueError says what is wrong with it."""
    if not isinstance(data, dict):
        raise ValueError("not a JSON object")
    version, url, sha256, size = data.get("version"), data.get("url"), data.get("sha256"), data.get("size")
    notes, page = data.get("notes", ""), data.get("page", RELEASES_PAGE)
    if not isinstance(version, str) or not re.fullmatch(r"\d+(\.\d+)*", version):
        raise ValueError("version must look like 0.1.8")
    if not download_link(url):
        raise ValueError("url must be an https:// link to the release's zip")
    if not isinstance(sha256, str) or not re.fullmatch(r"[0-9a-f]{64}", sha256):
        raise ValueError("sha256 must be the zip's SHA-256, 64 lowercase hex digits")
    if isinstance(size, bool) or not isinstance(size, int) or not 0 < size <= 1 << 30:
        raise ValueError("size must be the zip's size in bytes")
    if not isinstance(notes, str) or len(notes) > 2000:
        raise ValueError("notes must be text, 2000 characters at most")
    if page != "" and not download_link(page):
        raise ValueError("page must be an https:// link")
    return {"version": version, "url": url, "sha256": sha256, "size": size, "notes": notes, "page": page}


def format_endpoint(addr: tuple[str, int] | None) -> str:
    if not addr:
        return ""
    return f"{addr[0]}:{addr[1]}"


def parse_endpoint(text: Any) -> tuple[str, int] | None:
    """'1.2.3.4:7001' -> ('1.2.3.4', 7001); None when malformed (IPv4 only in v1)."""
    if not isinstance(text, str) or text.count(":") != 1:
        return None
    host, _, port = text.partition(":")
    try:
        ip = ipaddress.IPv4Address(host)
        port_no = int(port)
    except ValueError:
        return None
    if not 0 < port_no < 65536:
        return None
    return str(ip), port_no


# --- field access -------------------------------------------------------------------------------


def get_str(msg: dict, key: str, *, default: str | None = None, max_len: int = 256) -> str:
    value = msg.get(key, default)
    if value is None or not isinstance(value, str):
        raise ProtocolError("bad_request", f"Field '{key}' must be a string.")
    if len(value) > max_len:
        raise ProtocolError("bad_request", f"Field '{key}' is too long.")
    return value


def get_bool(msg: dict, key: str, *, default: bool | None = None) -> bool:
    value = msg.get(key, default)
    if not isinstance(value, bool):
        raise ProtocolError("bad_request", f"Field '{key}' must be true or false.")
    return value


def get_int(msg: dict, key: str, *, lo: int, hi: int, default: int | None = None) -> int:
    value = msg.get(key, default)
    if isinstance(value, bool) or not isinstance(value, int):
        raise ProtocolError("bad_request", f"Field '{key}' must be an integer.")
    if not lo <= value <= hi:
        raise ProtocolError("bad_request", f"Field '{key}' must be between {lo} and {hi}.")
    return value


def get_game_mode(msg: dict) -> tuple[str, str]:
    game = msg.get("game")
    if game not in GAMES:
        raise ProtocolError("bad_game", f"Unknown game {game!r}.")
    mode = msg.get("mode")
    if mode not in GAMES[game]:
        raise ProtocolError("bad_mode", f"Mode {mode!r} is not an online mode of {game}.")
    return game, mode


def get_region(msg: dict, key: str = "region") -> str:
    region = msg.get(key)
    if region not in REGIONS:
        raise ProtocolError("bad_region", f"Unknown region {region!r}.")
    return region


def get_character(msg: dict, key: str = "character") -> str:
    value = msg.get(key, "")
    if value is None:
        value = ""
    if not isinstance(value, str) or not CHARACTER_RE.match(value):
        raise ProtocolError("bad_request", "Character ids are up to 24 letters, digits, '_', '.' or '-'.")
    return value


def build_parts(build: str) -> tuple[str, str, str, str]:
    """The launcher's build key, <build id>[:state-<hex>][:mods-<hex>][:app-<hex>] (LAUNCHER.md 4.4): what decides
    pairing is the whole key; its parts say why two keys differ."""
    base, state, mods, app = build, "", "", ""
    for part in build.split(":")[1:]:
        if part.startswith("state-"):
            state = part[6:]
        elif part.startswith("mods-"):
            mods = part[5:]
        elif part.startswith("app-"):
            app = part[4:]
    base = re.split(r":(?:state|mods|app)-", build)[0]
    return base, state, mods, app


def build_refusal(mine: str, theirs: str) -> ProtocolError:
    """Why a lobby join's build key is not the lobby's, in a plain sentence from what differs."""
    (b1, s1, m1, a1), (b2, s2, m2, a2) = build_parts(mine), build_parts(theirs)
    if b1 != b2:
        return ProtocolError("build_mismatch", "This lobby plays another build of the game: update or rebuild yours "
                                               "(both need the same one).")
    if m1 != m2:
        return ProtocolError("mods_mismatch", "This lobby's host has other files in the game's mods folder: both need "
                                              "the same mods to play together.")
    if a1 and a2 and a1 != a2:
        return ProtocolError("app_mismatch", "This lobby's host has another version of Ohera Online: both need the same one. "
                                             "Update the older one.")
    return ProtocolError("state_mismatch", "This lobby's host has the same mods but other game files, another save or "
                                           "another version of the app: both need the same to play together.")


# whose fighters a match's select offers (docs/LAUNCHER.md 4.9): "op" One Piece's (the only one Ranked has),
# "cross" both games' fighters and assists, in any mix
ROSTERS: tuple[str, ...] = ("op", "cross")


def get_roster(msg: dict[str, Any]) -> str:
    v = msg.get("roster", "op")
    if v not in ROSTERS:
        raise ProtocolError("bad_request", "roster must be op or cross.")
    return v


def get_rosters(msg: dict[str, Any]) -> tuple[str, ...]:
    """The rosters the joiner's game can play (lobby_join "rosters"; a launcher that says nothing: all, as far as the
    server knows: the build key keeps games without Dragon Ball's files apart already)."""
    v = msg.get("rosters")
    if not isinstance(v, list):
        return ROSTERS
    return tuple(r for r in v if r in ROSTERS) or ("op",)


def get_build(msg: dict[str, Any]) -> str:
    """The build id of the player's game (docs/LAUNCHER.md): two players meet only with the same one ("" = not
    stamped, a stand-in game or a development build; it meets only another "")."""
    v = msg.get("build", "")
    if not isinstance(v, str) or not BUILD_RE.match(v):
        raise ProtocolError("bad_request", "build must be up to 96 of A-Z a-z 0-9 _ . : -")
    return v
