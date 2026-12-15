r"""What a cross battle changes in a One Piece program fight (round 12, item 8; docs\engine\DBZ-RULES.md).

Every cross rule of the fight hangs on one word, setup_is_cross (0x002F...: g_battle_setup + 0x2A10 when
+0x2A0C is 0). A run here plays one fight straight from n2.state with two made up players (the same buttons for
the same seeds), so two runs of the same teams differ only in what is changed between them: the cross word
poked on or off from a frame of the fight on (--cross 1|0), or the teams. Each run writes after every tick the
cross word, the six per-team values (om + 0x57EE4 + t*0x1C), the team gauges, the waits and their lengths, the
ten characters' life and the setup's member records (+0x08, +0x0C, +0x18 of each); `show` prints them, `diff`
compares two runs.

    python -I netplay\tools\crossrules.py run NAME --teams "A;B" [--stage 4] [--cross 1|0 --from FRAME] [--frames 5200]
    python -I netplay\tools\crossrules.py show NAME
    python -I netplay\tools\crossrules.py diff NAME1 NAME2

The runs are work\opfg-rollback\x-NAME (deleted by `clean`)."""
import argparse
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import net  # noqa: E402

SETUP = 0x006823B8                     # g_battle_setup
CROSS = SETUP + 0x2A10                 # setup_is_cross returns this word while +0x2A0C is 0
RECORDS = SETUP + 0x22C + 0x50         # member records of team t, member m: + t*0x174 + m*0x1C
OM = "0x52419C"                        # pointer to the object manager


def watches():
    w = [f"x={CROSS:#x}", f"xo={CROSS - 4:#x}", f"g={OM}>{0x57EB8:#x}"]
    for t in (0, 1):   # the setup team: the EX flags (+0x4C, a byte a fighter) and the first fighter's id and colour
        team = SETUP + 0x22C + t * 0x174
        w += [f"e{t}={team + 0x4C:#x}", f"i{t}={team + 0x10:#x}", f"k{t}={team + 0x1C:#x}"]
    for t in (0, 1):
        w += [f"v{t}a={OM}>{0x57EE4 + t * 0x1C:#x}", f"v{t}b={OM}>{0x57EE8 + t * 0x1C:#x}"]
    for k in range(5):   # the waits (s16, team t member m at t*10 + m*2) and their lengths
        w += [f"w{k}={OM}>{0x57E18 + 4 * k:#x}", f"n{k}={OM}>{0x57E2C + 4 * k:#x}"]
    for i in range(10):
        w.append(f"l{i}={net.CHARS}>{i * 0xF3E0 + 0x904:#x}")
        w.append(f"c{i}={net.CHARS}>{i * 0xF3E0 + 0x1A78:#x}")   # byte +0x1A79: the cost (GP) of a Dragon Ball fighter
    w.append(f"cnt={OM}>{0x57DF0:#x}")   # the teams' fighter counts the damage of a One Piece fighter's hit scales by
    for t in (0, 1):
        for m in range(5):
            r = RECORDS + t * 0x174 + m * 0x1C
            w += [f"r{t}{m}a={r + 8:#x}", f"r{t}{m}b={r + 0xC:#x}", f"r{t}{m}s={r + 0x18:#x}"]
    return ";".join(w)


def name_of(name):
    return "x-" + name


def run(a):
    net.need_state()
    name = name_of(a.name)
    fight = argparse.Namespace(teams=a.teams, stage=a.stage, rounds=0, time=a.time)
    env = [*net.fight_env(fight), f"OPFG_TEST_MASH={a.seeds}", "OPFG_TEST_HASH=0",
           f"OPFG_TEST_LOG={net.path(name, 'net.log')}", f"ZAKURO_HASH={net.path(name + '.hash')}",
           "ZAKURO_HASH_REGIONS=rng=0x520CE0>0:0x1398", f"ZAKURO_WATCH={watches()}"]
    pokes = []
    if a.cross is not None:
        pokes = [(CROSS, a.cross)] + ([(CROSS - 4, 0)] if a.cross else [])   # on: its guard +0x2A0C off too
    if a.flag is not None:   # the cross flag itself (+0x2A0C, docs\engine\CROSS.md "What the cross flag changes")
        pokes = [(CROSS - 4, a.flag)] + ([(CROSS, 0)] if a.flag == 0 else [])   # off: the crew word too, so only the flag's own rules come on
    if pokes:
        last = net.STATE_AT + net.LOADING + a.frames
        env.append("ZAKURO_POKE=" + ";".join(f"{f}:{at:#x}:{v}" for f in range(a.at, last + 1, 50) for at, v in pokes))   # the game does not write it back in a fight (the watch shows it)
    net.from_state(name, a.frames, env=env)
    head, rows = net.load_columns(net.path(name + ".hash"))
    print(f"{name}: {len(rows)} ticks written")
    show(a)


def columns(name):
    head, rows = net.load_columns(net.path(name_of(name) + ".hash"))
    return head, {f: [int(v, 16) for v in r] for f, r in rows.items()}


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


def s32(v):
    return v - 0x100000000 if v & 0x80000000 else v


def fight_frames(head, rows):
    """the ticks of the fight: the characters' life readable and above 0 for somebody"""
    lives = [head.index(f"l{i}") for i in range(10)]
    return [f for f in sorted(rows) if 0 < s32(rows[f][lives[0]]) <= 100000]


def show(a):
    head, rows = columns(a.name)
    col = {n: head.index(n) for n in head}
    frames = fight_frames(head, rows)
    if not frames:
        print("no fight in the run")
        return
    first, last = frames[0], frames[-1]
    print(f"fight from tick {first} to {last}; cross word {rows[first][col['x']]} (+0x2A0C {rows[first][col['xo']]}) "
          f"at the start, {rows[last][col['x']]} at the end")
    for t in (0, 1):
        print(f"team {t}: first fighter {rows[first][col[f'i{t}']]}, colour {rows[first][col[f'k{t}']]}, EX flags {rows[first][col[f'e{t}']]:#010x}")
        values = lambda f: list(rows[f][col[f'v{t}a']].to_bytes(4, 'little')) + list(rows[f][col[f'v{t}b']].to_bytes(4, 'little'))[:2]
        seen = sorted({tuple(values(f)) for f in frames})
        print(f"team {t}: six values at om + 0x57EE4: {seen[:4]}{' ...' if len(seen) > 4 else ''}")
        for m in range(5):
            ra, rb, rs = (rows[first][col[f"r{t}{m}{k}"]] for k in "abs")
            rec = (ra.to_bytes(4, "little") + rb.to_bytes(4, "little"))
            print(f"  member record {m}: bytes 8..0xF {rec.hex(' ')}, ability ids {rs & 0xFFFF:#x} {rs >> 16:#x}")
    lives = [s32(rows[last][col[f"l{i}"]]) for i in range(10)]
    print(f"life at the end: team 0 {lives[:5]}, team 1 {lives[5:]}")
    gauges = sorted({rows[f][col["g"]] & 0xFFFF for f in frames})
    print(f"team gauges seen (byte t0, t1): {[(g & 0xFF, g >> 8) for g in gauges][:12]}")
    # each wait as it was set: the length written when a member's wait rises from 0
    waits = []
    for k in range(5):
        for half in (0, 1):
            slot = 2 * k + half
            prev = 0
            for f in frames:
                w = s16(rows[f][col[f"w{k}"]] >> (16 * half) & 0xFFFF)
                if prev <= 0 < w:
                    n = s16(rows[f][col[f"n{k}"]] >> (16 * half) & 0xFFFF)
                    waits.append((f, slot // 5, slot % 5, w, n))
                prev = w
    print(f"waits set (tick, team, member, wait, length): {waits[:24]}{' ...' if len(waits) > 24 else ''}")


def diff(a):
    (head, ra), (_, rb) = columns(a.name), columns(a.other)
    col = {n: head.index(n) for n in head}
    frames = sorted(set(fight_frames(head, ra)) & set(rb))
    for group, names in (("cross word", ["x"]), ("six values", ["v0a", "v0b", "v1a", "v1b"]), ("gauges", ["g"]),
                         ("waits", [f"w{k}" for k in range(5)] + [f"n{k}" for k in range(5)]),
                         ("life", [f"l{i}" for i in range(10)])):
        differ = [f for f in frames if any(ra[f][col[n]] != rb[f][col[n]] for n in names)]
        print(f"{group}: {len(differ)} of {len(frames)} ticks differ" + (f", first at tick {differ[0]}" if differ else ""))
        if differ and group == "life":
            f = differ[0]
            print(f"  at tick {f}: {[s32(ra[f][col[n]]) for n in names]} against {[s32(rb[f][col[n]]) for n in names]}")
    for label, rows in ((a.name, ra), (a.other, rb)):   # the first hits: (tick, character, life lost)
        lives = [col[f"l{i}"] for i in range(10)]
        hits, prev = [], None
        for f in frames:
            now = [s32(rows[f][c]) for c in lives]
            if prev:
                hits += [(f, i, prev[i] - now[i]) for i in range(10) if now[i] < prev[i]]
            prev = now
        print(f"{label}: first hits {hits[:10]}")
    words = [net.matches_of(net.path(name_of(n), "net.log")) for n in (a.name, a.other)]
    if words[0] and words[1]:
        wa, wb = words[0][0][1], words[1][0][1]
        same = [f for f in sorted(set(wa) & set(wb)) if wa[f] == wb[f]]
        apart = [f for f in sorted(set(wa) & set(wb)) if wa[f] != wb[f]]
        print(f"the players' words: {len(same)} fight frames equal, {len(apart)} differ" + (f" (first {apart[0]})" if apart else ""))


def hit_list(name):
    """the hits of a run: (tick, character, life lost), with the counts word and the costs at the start"""
    head, rows = columns(name)
    col = {n: head.index(n) for n in head}
    frames = fight_frames(head, rows)
    lives = [col[f"l{i}"] for i in range(10)]
    hits, prev = [], None
    for f in frames:
        now = [s32(rows[f][c]) for c in lives]
        if prev:
            hits += [(f, i, prev[i] - now[i]) for i in range(10) if now[i] < prev[i]]
        prev = now
    first = frames[0] if frames else None
    info = {}
    if first is not None:
        info = {"flag": rows[first][col["xo"]], "crew": rows[first][col["x"]], "counts": rows[first][col["cnt"]],
                "costs": [rows[first][col[f"c{i}"]] >> 8 & 0xFF for i in range(10)]}
    return hits, info


def hits(a):
    """the hits of two runs side by side, paired by tick and character, with the ratio of the damage"""
    (ha, ia), (hb, ib) = hit_list(a.name), hit_list(a.other)
    for label, info in ((a.name, ia), (a.other, ib)):
        print(f"{label}: +0x2A0C {info.get('flag')}, +0x2A10 {info.get('crew')}, counts word {info.get('counts', 0):#010x}, costs {info.get('costs')}")
    bmap = {(f, i): d for f, i, d in hb}
    paired = 0
    for f, i, d in ha:
        e = bmap.get((f, i))
        if e is None:
            continue
        paired += 1
        if paired <= a.limit:
            print(f"  tick {f} character {i}: {d} against {e}  ({100 * e / d:.1f} %)")
    print(f"{len(ha)} and {len(hb)} hits; {paired} on the same tick and character")


def clean(a):
    for entry in os.listdir(net.WORK):
        if entry.startswith("x-"):
            full = os.path.join(net.WORK, entry)
            shutil.rmtree(full) if os.path.isdir(full) else os.remove(full)
            print("deleted", entry)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("what", choices=["run", "show", "diff", "hits", "clean"])
    p.add_argument("name", nargs="?")
    p.add_argument("other", nargs="?")
    p.add_argument("--teams", default="500+501/523+524;502+503/530+531")
    p.add_argument("--stage", type=int, default=4)
    p.add_argument("--time", type=int, default=30)
    p.add_argument("--frames", type=int, default=5200)
    p.add_argument("--seeds", default="7,11")
    p.add_argument("--cross", type=int, choices=[0, 1])
    p.add_argument("--flag", type=int, choices=[0, 1], help="poke the cross flag +0x2A0C (and, for 0, the crew word)")
    p.add_argument("--from", dest="at", type=int, default=net.STATE_AT + net.LOADING)
    p.add_argument("--limit", type=int, default=20, help="hits: how many pairs to print")
    a = p.parse_args()
    {"run": run, "show": show, "diff": diff, "hits": hits, "clean": clean}[a.what](a)


if __name__ == "__main__":
    sys.exit(main())
