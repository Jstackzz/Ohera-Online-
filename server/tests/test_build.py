"""The game build id (decision 5): two players meet only with the same build, in the queue and in lobbies."""

from __future__ import annotations

import asyncio

import pytest

from server.client import ServerError

from .conftest import queue_msg
from .test_lobby import create_msg


async def test_casual_searches_meet_only_with_the_same_build(server, connect):
    a, b = await connect("Luffy"), await connect("Zoro")
    await a.request({**queue_msg(), "build": "1.1.0-a"})
    await b.request({**queue_msg(), "build": "1.1.0-b"})
    await asyncio.sleep(0.5)  # several matchmaking ticks: never paired
    assert not server.matches and len(server.queue) == 2
    assert not a.take_all("match_found") and not b.take_all("match_found")

    c = await connect("Nami")
    await c.request({**queue_msg(), "build": "1.1.0-a"})
    fa, fc = await a.expect("match_found"), await c.expect("match_found")
    assert fa["match"] == fc["match"] and fa["opponent"]["name"] == "Nami"
    assert list(server.queue) == [server.db.account_by_name("Zoro")["id"]]


async def test_lobby_join_with_another_build_is_refused(server, connect):
    host, guest = await connect("Goku"), await connect("Vegeta")
    code = (await host.request({**create_msg(), "build": "1.6.0-a"}))["lobby"]["id"]
    with pytest.raises(ServerError) as exc:
        await guest.request({"type": "lobby_join", "lobby": code, "character": "Kenshi", "build": "1.6.0-b"})
    assert exc.value.code == "build_mismatch"
    joined = await guest.request({"type": "lobby_join", "lobby": code, "character": "Kenshi", "build": "1.6.0-a"})
    assert [m["name"] for m in joined["lobby"]["members"]] == ["Goku", "Vegeta"]


async def test_lobby_join_with_other_mods_is_refused_as_mods(server, connect):
    """the same game build with another mods folder (launcher: build id + ":mods-<hash>"): its own refusal"""
    host, guest = await connect("Luffy"), await connect("Zoro")
    code = (await host.request({**create_msg(), "build": "2ee85c95:mods-ab12"}))["lobby"]["id"]
    for build, refusal in (("2ee85c95", "mods_mismatch"), ("2ee85c95:mods-cd34", "mods_mismatch"),
                           ("other:mods-ab12", "build_mismatch")):
        with pytest.raises(ServerError) as exc:
            await guest.request({"type": "lobby_join", "lobby": code, "character": "Kenshi", "build": build})
        assert exc.value.code == refusal
    joined = await guest.request({"type": "lobby_join", "lobby": code, "character": "Kenshi", "build": "2ee85c95:mods-ab12"})
    assert len(joined["lobby"]["members"]) == 2


async def test_lobby_join_refusal_says_whether_mods_or_the_start_state_differ(server, connect):
    """the key <build id>:state-<hex>:mods-<hex>: the same state meets; another state with the same mods is
    state_mismatch (game files, save or app), with other mods mods_mismatch"""
    host, guest = await connect("Luffy"), await connect("Zoro")
    code = (await host.request({**create_msg(), "build": "2ee85c95:state-1111:mods-ab12"}))["lobby"]["id"]
    for build, refusal in (("2ee85c95:state-2222:mods-ab12", "state_mismatch"),
                           ("2ee85c95:state-2222:mods-cd34", "mods_mismatch"),
                           ("other:state-1111:mods-ab12", "build_mismatch")):
        with pytest.raises(ServerError) as exc:
            await guest.request({"type": "lobby_join", "lobby": code, "character": "Kenshi", "build": build})
        assert exc.value.code == refusal
    joined = await guest.request({"type": "lobby_join", "lobby": code, "character": "Kenshi",
                                  "build": "2ee85c95:state-1111:mods-ab12"})
    assert len(joined["lobby"]["members"]) == 2


async def test_two_versions_of_the_app_never_meet(server, connect):
    """the key's last part is the app's own version (status app=<hex>): another one is not paired in a search, and a
    lobby says which of the two it is"""
    key = "2ee85c95:state-18fe01c98efab24a:mods-3bbf69fd6ea21e93:app-"
    a, b, c = await connect("Luffy"), await connect("Zoro"), await connect("Nami")
    await a.request({**queue_msg(), "build": key + "1111111111111111"})
    await b.request({**queue_msg(), "build": key + "2222222222222222"})
    await asyncio.sleep(0.5)
    assert not server.matches and len(server.queue) == 2
    await c.request({**queue_msg(), "build": key + "1111111111111111"})
    assert (await a.expect("match_found"))["opponent"]["name"] == "Nami"
    host, guest = await connect("Sanji"), await connect("Robin")
    code = (await host.request({**create_msg(), "build": key + "1111111111111111"}))["lobby"]["id"]
    with pytest.raises(ServerError) as exc:
        await guest.request({"type": "lobby_join", "lobby": code, "character": "Kenshi", "build": key + "2222222222222222"})
    assert exc.value.code == "app_mismatch"
