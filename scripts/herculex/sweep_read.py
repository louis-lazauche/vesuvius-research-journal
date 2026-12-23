"""Read a HerculeX band that does not fit on disk: sweep the pieces by angle, keep CT bricks in a fixed-size slot file.

A band needs about 31 GB of CT at 9 um. Pieces are ordered by angle around the scroll axis, and read in batches. A brick
is fetched when a batch first needs it and its slot is reused once it is the brick needed furthest in the future.
Layer stacks are kept only for pieces that pass the first triage step (score > 0.05 and >= 3 x scrambled), plus a fixed
random blank sample (score <= 0.02) for the null test.
Run from the HerculeX folder: sweep_read.py SCROLL SCAN UNIT [MAX_BATCHES]      Safe to stop and rerun."""
import json, os, shutil, sys, time
from pathlib import Path
sys.path.insert(0, os.getcwd())
import numpy as np
from ink.reading import piece_reading as pr
from sampling import column_sampling as sampler
from sampling.piece_images import axis_of_pieces, axis_points, surface_of
from sampling.touched_planes import mark_ranges
from scans.transfer.parallel_fetch import fetch_all
from storage.brick_store import ABSENT, BrickStore
from storage.data_roots import ROUTE_OUTPUTS, stage_folder

MIN_MM2, SLOTS, BATCH, FLOOR = 30, 3000, 24, 19 * 2**30   # FLOOR: free space on the Windows disk
WORK = Path.home() / "vesuvius-project/band4"

def room():
    return shutil.disk_usage("/mnt/c").free

def guard():
    if room() < FLOOR:
        sys.exit(f"STOP: only {room() / 2**30:.1f} GiB free on C:")

def touched(job, store):
    xyz, meta = sampler.load_surface(job[0]); m, normal = surface_of(xyz, meta, job[2])
    r = np.empty((*store.grid, 2), np.int32); r[..., 0] = store.brick[0]; r[..., 1] = -1
    mark_ranges(r, store, m, normal * job[3], meta["stride"])
    return np.flatnonzero(r[..., 1].ravel() >= 0)

def main():
    sample, volume, unit = sys.argv[1:4]; most = int(sys.argv[4]) if len(sys.argv) > 4 else 10**9
    base = ROUTE_OUTPUTS / sample / volume; model = pr.digest()
    rec = [p for p in json.loads((base / "pieces" / unit / "record.json").read_text())["pieces"] if p["written"] and p["area_mm2"] >= MIN_MM2]
    axis = axis_points(sample, volume)
    if axis is None: axis = axis_of_pieces([base / "pieces" / unit])
    jobs = [(base / "pieces" / unit / f"piece-{p['piece']:04d}", stage_folder(base, "faces") / pr.FACES / unit / f"piece-{p['piece']:04d}.png", axis, 1, model) for p in rec]
    folder = WORK / "store"; store, url = sampler.scan_store(sample, volume, folder, 0)
    plan = WORK / f"touched_{unit}.npz"
    if not plan.exists():
        t = time.time(); T = [touched(j, store) for j in jobs]; c = []
        for j in jobs:
            x = sampler.load_surface(j[0])[0]; c.append(x[:, x[0] > 0].mean(1))
        np.savez(plan, flat=np.concatenate(T), n=[len(x) for x in T], c=np.array(c)); print("plan", round(time.time() - t), "s", flush=True)
    d = np.load(plan); T = np.split(d["flat"], np.cumsum(d["n"])[:-1]); c = d["c"]
    order = np.argsort(np.arctan2(c[:, 1] - np.median(axis[:, 2]), c[:, 0] - np.median(axis[:, 1])))
    order = [i for i in order if not pr.done(jobs[i])]
    batches = []; cur, seen = [], set()                 # a batch never needs more bricks than there are slots
    for i in order:
        s = set(T[i].tolist())
        if cur and (len(cur) >= BATCH or len(seen | s) > SLOTS): batches.append(cur); cur, seen = [], set()
        cur.append(i); seen |= s
    if cur: batches.append(cur)
    need = [np.unique(np.concatenate([T[i] for i in b])) for b in batches]
    print(f"{len(jobs)} pieces >= {MIN_MM2} mm2, {len(order)} left, {len(batches)} batches, largest {max(map(len, need), default=0)} bricks", flush=True)
    slot_file = store.path
    while slot_file.stat().st_size < SLOTS * store.size:
        guard()
        with open(slot_file, "ab") as f: f.write(bytes(64 * store.size)); f.flush(); os.fsync(f.fileno())
    print(f"slots ready, C: {room() / 2**30:.1f} GiB free", flush=True)
    where, free, moved = {}, list(range(SLOTS)), 0     # flat brick index -> slot (-1 = absent in the scan)
    store.offsets[:] = ABSENT; NEVER = 10**9
    for k, b in enumerate(batches[:most]):
        guard(); t = time.time(); want = need[k].tolist(); new = [x for x in want if x not in where]
        if len(new) > len(free):
            keep = set(want); later = {}
            for q in range(len(batches) - 1, k, -1):
                for x in need[q].tolist(): later[x] = q
            for x in sorted((x for x in where if x not in keep and where[x] >= 0), key=lambda x: -later.get(x, NEVER))[: len(new) - len(free)]:
                free.append(where.pop(x)); store.offsets.ravel()[x] = ABSENT
        slot = {x: free.pop() for x in new}; fh = os.open(slot_file, os.O_RDWR)
        def deliver(index, body):
            x = int(np.ravel_multi_index(index, store.grid))
            if body is None: where[x] = -1; free.append(slot[x]); return
            if len(body) != store.size: raise OSError(f"short brick {index}")
            os.pwrite(fh, body, slot[x] * store.size); where[x] = slot[x]; store.offsets.ravel()[x] = slot[x] * store.size
        items = [(tuple(int(v) for v in np.unravel_index(x, store.grid)),) for x in new]; items = [(i, "/".join(map(str, i))) for (i,) in items]
        for _ in range(3):
            bad = fetch_all(url, items, deliver) if items else []
            if not bad: break
            items = [(i, "/".join(map(str, i))) for i, _ in bad]; time.sleep(10)
        os.close(fh)
        if bad: sys.exit(f"STOP: {len(bad)} bricks failed, first {bad[0]}")
        store.save(); moved += len(new); t1 = time.time()
        pr.read_all([jobs[i] for i in b], folder, True)
        kept = 0; blank = np.random.default_rng(0).random(10**4)
        for i in b:
            s = json.loads(pr.side_of(jobs[i][1]).read_text()); best = max(s["near"], s["far"]); z = pr.kept_window(jobs[i][0], writing=True)
            good = best > .05 and best >= 3 * (s.get("scrambled") or 0)
            if good or (best <= .02 and blank[i] < .12): kept += 1
            else: z.unlink(missing_ok=True)
        print(f"BATCH {k + 1}/{len(batches)} pieces {len(b)} new bricks {len(new)} fetch {t1 - t:.0f}s read {time.time() - t1:.0f}s kept {kept} moved {moved * store.size / 1e9:.1f} GB C: {room() / 2**30:.1f} GiB", flush=True)
    if most >= len(batches): shutil.rmtree(folder); print("ALL READ", flush=True)

if __name__ == "__main__":
    main()
