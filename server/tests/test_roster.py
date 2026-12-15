"""The cross battle setting (docs/LAUNCHER.md 4.9): roster op|cross in Casual searches and lobbies; only equal
rosters meet, Ranked is One Piece's alone, a lobby shows its roster and refuses a launcher or game that cannot play it."""

from __future__ import annotations

import asyncio

import pytest

from server.client import ServerError

from .conftest import queue_msg
from .test_lobby import create_msg


async def test_casual_searches_meet_only_with_the_same_roster(server, connect):
    a, b = await connect("Luffy"), await connect("Goku")
    queued = await a.request({**queue_msg(), "roster": "cross"})
    assert queued["roster"] == "cross"
    await b.request(queue_msg())  # no roster: One Piece's, as an old launcher's search
    await asyncio.sleep(0.5)  # several matchmaking ticks: never paired
    assert not server.matches and len(server.queue) == 2

    c = await connect("Vegeta")
    await c.request({**queue_msg(), "roster": "cross"})
    fa, fc = await a.expect("match_found"), await c.expect("match_found")
    assert fa["match"] == fc["match"] and fa["roster"] == fc["roster"] == "cross"
    assert list(server.queue) == [server.db.account_by_name("Goku")["id"]]
    assert server.matches[fa["match"]].roster == "cross"


async def test_an_unknown_roster_is_refused_not_guessed(server, connect):
    a = await connect("Luffy")
    for word in ("mixed", "", "CROSS", 1, None):  # ("mixed": the third roster until round 28)
        for msg in (queue_msg(), create_msg()):
            with pytest.raises(ServerError) as exc:
                await a.request({**msg, "roster": word})
            assert exc.value.code == "bad_request"
    assert not server.lobbies


async def test_ranked_and_other_modes_are_one_pieces_alone(server, connect):
    a = await connect("Luffy")
    for msg in ({**queue_msg(ranked=True), "roster": "cross"}, {**queue_msg(mode="puzzle"), "roster": "cross"},
                {**queue_msg(), "roster": "dbz"}):
        with pytest.raises(ServerError) as exc:
            await a.request(msg)
        assert exc.value.code in ("bad_mode", "bad_request")
    with pytest.raises(ServerError) as exc:
        await a.request({**create_msg(), "mode": "puzzle", "roster": "cross"})
    assert exc.value.code == "bad_mode"


async def test_a_lobby_shows_its_roster_and_its_joiner_plays_it(server, connect):
    host, guest = await connect("Goku"), await connect("Zoro")
    created = await host.request({**create_msg(), "roster": "cross"})
    code = created["lobby"]["id"]
    assert created["lobby"]["roster"] == "cross"
    listed = await guest.request({"type": "lobby_list"})
    assert [(lb["id"], lb["roster"]) for lb in listed["lobbies"]] == [(code, "cross")]
    joined = await guest.request({"type": "lobby_join", "lobby": code, "character": "Kenshi"})
    assert joined["lobby"]["roster"] == "cross"
    plain = await connect("Nami")
    op = (await plain.request(create_msg()))["lobby"]
    assert op["roster"] == "op"


async def test_a_cross_lobby_refuses_an_old_launcher_and_a_game_without_the_fighters(server, connect):
    host = await connect("Goku")
    code = (await host.request({**create_msg(), "roster": "cross"}))["lobby"]["id"]
    old = await connect("BoRaiCho", features=())
    with pytest.raises(ServerError) as exc:
        await old.request({"type": "lobby_join", "lobby": code, "character": "Kenshi"})
    assert exc.value.code == "update_needed"
    cannot = await connect("Usopp")
    with pytest.raises(ServerError) as exc:
        await cannot.request({"type": "lobby_join", "lobby": code, "character": "Kenshi", "rosters": ["op"]})
    assert exc.value.code == "roster_mismatch"
    watcher = await connect("Nami")
    with pytest.raises(ServerError) as exc:
        await watcher.request({"type": "lobby_join", "lobby": code, "spectate": True, "rosters": ["op"]})
    assert exc.value.code == "roster_mismatch"
    can = await connect("Vegeta")
    joined = await can.request({"type": "lobby_join", "lobby": code, "character": "Kenshi",
                                "rosters": ["op", "cross"]})
    assert joined["lobby"]["roster"] == "cross"
    # an old launcher still joins a One Piece lobby
    code2 = (await (await connect("Sanji")).request(create_msg()))["lobby"]["id"]
    joined = await old.request({"type": "lobby_join", "lobby": code2, "character": "Kenshi"})
    assert joined["lobby"]["roster"] == "op"
