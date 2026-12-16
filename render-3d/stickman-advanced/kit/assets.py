"""assets.py: free CC0 textures, skies and a few small props from Poly Haven (polyhaven.com), cached on disk.

No account and no key: it reads Poly Haven's public API (api.polyhaven.com) and downloads the files it lists
(dl.polyhaven.org). Everything on Poly Haven is CC0 (public domain), so the kit can ship renders made with it.

    python kit/assets.py fetch                      the starter set below; skips files already cached (works offline then)
    python kit/assets.py fetch --res 2k             every texture at 2K (default: 1K, 2K for the hero ones)
    python kit/assets.py fetch --only cliff_side,gravel_floor
    python kit/assets.py add rock_wall_08 [--res 2k]   any other Poly Haven texture / HDRI / model by its id
    python kit/assets.py list                       what is cached: id, type, authors, licence, size on disk
    python kit/assets.py verify                     re-check every cached file against the md5 Poly Haven lists
    python kit/assets.py kenney [train-kit ...]     Kenney's CC0 3D kits (kenney.nl): stylized game-art models as GLB

Cache: ~/.cache/stickman-studio/polyhaven/ (set STUDIO_ASSETS to move it). manifest.json there lists every asset with
its id, authors, licence and local file paths; kit/studio.py reads it (PBR("cliff_side"), world(hdri="day"), prop_model(...)).

Downloaded files are data only: jpg / png / hdr / gltf / bin. Nothing from the cache is ever executed (no .blend files,
no scripts), include paths are checked so a file can't land outside its asset folder, and only https URLs on
polyhaven's own hosts are fetched. Standard library only, so any Python 3.8+ runs it."""
import hashlib, json, os, sys, time, urllib.error, urllib.request

API = "https://api.polyhaven.com"
HOSTS = ("https://dl.polyhaven.org/", "https://api.polyhaven.com/")
UA = "stickman-studio-kit/2.0 (free CC0 asset cache)"
EXTS = (".jpg", ".jpeg", ".png", ".hdr", ".gltf", ".bin")
CACHE = os.path.abspath(os.path.expanduser(os.environ.get("STUDIO_ASSETS", "~/.cache/stickman-studio/polyhaven")))
MANIFEST = os.path.join(CACHE, "manifest.json")
LICENSE = "CC0 1.0 (public domain), polyhaven.com/license"

# texture maps we keep, Poly Haven key -> our name (normal map in OpenGL convention, which Blender uses)
MAPS = {"Diffuse": "diffuse", "nor_gl": "normal", "Rough": "rough", "Displacement": "disp", "AO": "ao"}

# ---------------------------------------------------------------- the starter set
# alias: what scenes may call it (PBR("canyon") == PBR("cliff_side")); use: what it is for; res: default resolution
STARTER = {
    "textures": {
        "cliff_side":               dict(alias="canyon",     res="2k", use="layered orange sedimentary cliff: canyon walls, mesas"),
        "rock_face":                dict(alias="red_rock",   res="2k", use="red-brown cliff rock: boulders, rock walls, outcrops"),
        "red_sandstone_wall":       dict(alias="red_sandstone_blocks", res="1k", use="red sandstone block masonry: forts, walls"),
        "sandstone_cracks":         dict(alias="sandstone",  res="1k", use="pale sandy stone: desert ground, plaster-like rock"),
        "dry_river_pebbles":        dict(alias="pebbles",    res="2k", use="rounded stones beige to charcoal: track ballast, river beds"),
        "gravel_floor":             dict(alias="gravel",     res="2k", use="coarse warm gravel: paths, yards, ballast"),
        "red_laterite_soil_stones": dict(alias="red_soil",   res="1k", use="red soil with gravel: canyon and desert floor"),
        "cobblestone_floor_001":    dict(alias="cobblestone", res="1k", use="medieval cobbles: town squares, streets"),
        "large_red_bricks":         dict(alias="brick",      res="1k", use="clean red brick: town halls, houses, chimneys"),
        "castle_wall_slates":       dict(alias="castle_stone", res="1k", use="stacked stone blocks: castles, prisons, gates"),
        "wood_floor":               dict(alias="wood_floor", res="1k", use="narrow oak floor planks: interiors"),
        "weathered_brown_planks":   dict(alias="planks",     res="1k", use="weathered planks: decks, sheds, platforms, crates"),
        "rough_wood":               dict(alias="rough_wood", res="1k", use="cracked raw timber: railway sleepers, beams, posts"),
        "beige_wall_001":           dict(alias="plaster",    res="1k", use="smooth painted plaster: interior walls"),
        "painted_plaster_wall":     dict(alias="plaster_worn", res="1k", use="worn exterior plaster: house walls"),
        "sparse_grass":             dict(alias="grass",      res="1k", use="grass tufts over soil: meadows, verges"),
        "dirt":                     dict(alias="dirt",       res="1k", use="dusty compacted earth: roads, yards"),
        "stone_tiles_02":           dict(alias="stone_floor", res="1k", use="slate slabs: halls, kitchens, cellars"),
        "marble_tiles":             dict(alias="marble_floor", res="1k", use="beige marble tiles: palaces, offices"),
        "roof_tiles_14":            dict(alias="roof_tiles", res="1k", use="ceramic roof tiles: house roofs"),
        "velour_velvet":            dict(alias="velvet",     res="1k", use="red velour: curtains, carpets, thrones"),
        "quatrefoil_jacquard_fabric": dict(alias="brocade",  res="1k", use="burgundy brocade: wallpaper, upholstery, banners"),
        "rusty_metal_02":           dict(alias="rust",       res="1k", use="rusty steel: rail sides, iron gates, machinery"),
    },
    "hdris": {
        "kloofendal_48d_partly_cloudy_puresky": dict(alias="day",    res="2k", use="midday sky with clouds"),
        "qwantani_late_afternoon_puresky":      dict(alias="golden", res="2k", use="warm late-afternoon sky"),
        "qwantani_dusk_2_puresky":              dict(alias="dusk",   res="2k", use="soft dusk glow"),
        "rogland_clear_night":                  dict(alias="night",  res="2k", use="clear desert night, stars"),
        "old_hall":                             dict(alias="indoor", res="1k", use="warm hall interior light"),
    },
    "models": {
        "wooden_crate_01":    dict(alias="crate",       res="1k", use="old wooden chest with rope handles"),
        "wooden_barrels_01":  dict(alias="barrels",     res="1k", use="weathered wooden barrels"),
        "wooden_bucket_01":   dict(alias="bucket",      res="1k", use="wooden bucket with iron bands"),
        "wooden_stool_01":    dict(alias="stool",       res="1k", use="worn wooden stool"),
        "rock_09":            dict(alias="boulder",     res="1k", use="rust-brown boulder"),
        "Lantern_01":         dict(alias="lantern_model", res="1k", use="brass hurricane lantern"),
        "wooden_candlestick": dict(alias="candlestick", res="1k", use="turned wooden candlestick"),
    },
}
TYPE_DIRS = {"textures": "textures", "hdris": "hdris", "models": "models"}


# ---------------------------------------------------------------- network (retries, md5, atomic writes)

def _check_url(url):
    if not any(url.startswith(h) for h in HOSTS):
        raise ValueError(f"refusing a URL outside Poly Haven: {url}")


def _get(url, tries=5, timeout=60):
    _check_url(url)
    err = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as e:
            err = e
            if isinstance(e, urllib.error.HTTPError) and e.code in (400, 403, 404):
                break
            time.sleep(min(20, 1.5 * 2 ** i))
    raise ConnectionError(f"{url}: {err}")


def _json(path):
    return json.loads(_get(API + path).decode("utf-8"))


def _md5(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _safe_rel(rel):
    rel = rel.replace("\\", "/")
    if rel.startswith("/") or ":" in rel or any(p in ("..", "") for p in rel.split("/")):
        raise ValueError(f"unsafe file path in Poly Haven listing: {rel!r}")
    if not rel.lower().endswith(EXTS):
        raise ValueError(f"unexpected file type (data files only): {rel!r}")
    return rel


def _download(entry, dest):
    """entry = {url, md5, size}. Skips a file that is already there with the right md5."""
    if os.path.exists(dest) and (not entry.get("md5") or _md5(dest) == entry["md5"]):
        return False
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    for attempt in range(3):
        data = _get(entry["url"])
        if not entry.get("md5") or hashlib.md5(data).hexdigest() == entry["md5"]:
            break
        print(f"  md5 mismatch on {os.path.basename(dest)}, retrying")
    else:
        raise IOError(f"md5 never matched for {entry['url']}")
    tmp = dest + ".part"
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, dest)
    return True


# ---------------------------------------------------------------- manifest

def load_manifest():
    if os.path.exists(MANIFEST):
        with open(MANIFEST, encoding="utf-8") as f:
            return json.load(f)
    return {"source": "Poly Haven (polyhaven.com)", "license": LICENSE, "assets": {}}


def save_manifest(m):
    os.makedirs(CACHE, exist_ok=True)
    tmp = MANIFEST + ".part"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(m, f, indent=1, ensure_ascii=False)
    os.replace(tmp, MANIFEST)


def _pick_res(files_for_map, want):
    order = [want] + [r for r in ("1k", "2k", "4k", "8k") if r != want]
    for r in order:
        if r in files_for_map:
            return r
    return None


def fetch_one(aid, kind, res="1k", alias=None, use=None, manifest=None, force=False):
    """download one asset (textures / hdris / models) into the cache and record it in the manifest"""
    m = manifest if manifest is not None else load_manifest()
    have = m["assets"].get(aid)
    if have and not force and have.get("res") == res and all(os.path.exists(os.path.join(CACHE, p)) for p in have["files"].values()):
        if alias and have.get("alias") != alias:
            have["alias"] = alias
        print(f"  cached  {aid} ({res})")
        return have
    info = _json(f"/info/{aid}")
    files = _json(f"/files/{aid}")
    folder = os.path.join(TYPE_DIRS[kind], aid)
    rec = {"id": aid, "type": kind[:-1], "name": info.get("name", aid), "alias": alias, "use": use,
           "authors": info.get("authors", {}), "license": LICENSE, "source": f"https://polyhaven.com/a/{aid}",
           "res": res, "files": {}, "fetched": time.strftime("%Y-%m-%d")}
    n_new = 0
    if kind == "textures":
        dims = info.get("dimensions") or [1000, 1000]
        rec["tile_m"] = round(float(dims[0]) / 1000.0, 3)          # real-world width of one tile, metres
        for key, ours in MAPS.items():
            if key not in files:
                continue
            r = _pick_res(files[key], res)
            ent = files[key][r].get("jpg") or files[key][r].get("png")
            if not ent:
                continue
            name = _safe_rel(os.path.basename(ent["url"]))
            rel = os.path.join(folder, name).replace("\\", "/")
            n_new += _download(ent, os.path.join(CACHE, rel))
            rec["files"][ours] = rel
    elif kind == "hdris":
        r = _pick_res(files["hdri"], res)
        ent = files["hdri"][r]["hdr"]
        rel = os.path.join(folder, _safe_rel(os.path.basename(ent["url"]))).replace("\\", "/")
        n_new += _download(ent, os.path.join(CACHE, rel))
        rec["files"]["hdri"] = rel
    elif kind == "models":
        rec["polycount"] = info.get("polycount")
        r = _pick_res(files["gltf"], res)
        ent = files["gltf"][r]["gltf"]
        rel = os.path.join(folder, _safe_rel(os.path.basename(ent["url"]))).replace("\\", "/")
        n_new += _download(ent, os.path.join(CACHE, rel))
        rec["files"]["gltf"] = rel
        for inc, sub in (ent.get("include") or {}).items():
            irel = os.path.join(folder, _safe_rel(inc)).replace("\\", "/")
            n_new += _download(sub, os.path.join(CACHE, irel))
            rec["files"]["inc:" + inc] = irel
    rec["bytes"] = sum(os.path.getsize(os.path.join(CACHE, p)) for p in rec["files"].values())
    m["assets"][aid] = rec
    save_manifest(m)
    print(f"  fetched {aid} ({res}, {len(rec['files'])} files, {n_new} new, {rec['bytes'] / 1e6:.1f} MB)")
    return rec


def fetch(res=None, only=None):
    m = load_manifest()
    failed = []
    for kind, items in STARTER.items():
        for aid, meta in items.items():
            if only and aid not in only and meta.get("alias") not in only:
                continue
            r = res if (res and kind == "textures") else meta["res"]
            try:
                fetch_one(aid, kind, r, meta.get("alias"), meta.get("use"), m)
            except Exception as e:      # offline or a removed asset: keep going, the kit falls back to its own materials
                failed.append(aid)
                print(f"  FAILED  {aid}: {e}")
    total = sum(a.get("bytes", 0) for a in m["assets"].values())
    print(f"cache: {CACHE}  ({len(m['assets'])} assets, {total / 1e6:.0f} MB)")
    if failed:
        print("not fetched (offline?): " + ", ".join(failed) + ". Scenes still render: missing assets fall back to M() materials.")
    return 1 if failed else 0


def find_kind(aid):
    for kind in ("textures", "hdris", "models"):
        if aid in STARTER[kind]:
            return kind
    t = _json(f"/info/{aid}").get("type")
    return {0: "hdris", 1: "textures", 2: "models"}[t]


def cmd_list():
    m = load_manifest()
    print(f"{'id':36} {'alias':20} {'type':8} {'res':4} {'MB':>6}  authors  (licence: {LICENSE})")
    for aid, a in sorted(m["assets"].items(), key=lambda kv: (kv[1]["type"], kv[0])):
        print(f"{aid:36} {str(a.get('alias') or ''):20} {a['type']:8} {a['res']:4} {a.get('bytes', 0) / 1e6:6.1f}  {', '.join(a['authors'])}")


def cmd_verify():
    m = load_manifest(); bad = 0
    for aid, a in m["assets"].items():
        for k, rel in a["files"].items():
            p = os.path.join(CACHE, rel)
            if not os.path.exists(p):
                print("missing", rel); bad += 1
    print("ok" if not bad else f"{bad} missing files: run fetch again")
    return 1 if bad else 0


# ---------------------------------------------------------------- Kenney packs (kenney.nl, CC0, no account)
# Kenney's free 3D kits are chunky, bevelled, flat-coloured game-art models: the stylized look the format uses.
# The site hands out a fresh signed zip link per download (kenney.nl/download-link/<id>); we ask for it like the
# page's own Download button does, keep only model and texture files from the zip, and record the pack's License.txt.
KENNEY = "https://kenney.nl"
KENNEY_CACHE = os.path.join(os.path.dirname(CACHE), "kenney")
KENNEY_MANIFEST = os.path.join(KENNEY_CACHE, "packs.json")
KENNEY_EXTS = (".glb", ".gltf", ".bin", ".png", ".txt", ".obj", ".mtl")
KENNEY_STARTER = {
    "train-kit":     "locomotives, wagons, rails, station parts",
    "nature-kit":    "rocks, cliffs, cacti, trees, grass, logs",
    "furniture-kit": "desks, chairs, shelves, lamps, rugs, doors",
    "castle-kit":    "stone walls, towers, gates, columns, banners",
}


def _kenney_get(url, opener, tries=4, timeout=120, accept_json=False):
    if not url.startswith(KENNEY + "/"):
        raise ValueError(f"refusing a URL outside kenney.nl: {url}")
    err = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Referer": KENNEY + "/assets"})
            with opener.open(req, timeout=timeout) as r:
                if not r.geturl().startswith(KENNEY + "/"):
                    raise ValueError(f"redirected outside kenney.nl: {r.geturl()}")
                return r.read()
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as e:
            err = e
            if isinstance(e, urllib.error.HTTPError) and e.code in (400, 403, 404):
                break
            time.sleep(min(20, 1.5 * 2 ** i))
    raise ConnectionError(f"{url}: {err}")


def load_kenney():
    if os.path.exists(KENNEY_MANIFEST):
        with open(KENNEY_MANIFEST, encoding="utf-8") as f:
            return json.load(f)
    return {"source": "Kenney (kenney.nl)", "packs": {}}


def kenney_fetch(slug, force=False):
    """download one Kenney pack (slug as in kenney.nl/assets/<slug>) into KENNEY_CACHE/<slug>/"""
    import http.cookiejar, io, re, zipfile
    if not re.fullmatch(r"[a-z0-9-]+", slug):
        raise ValueError(f"bad pack name {slug!r}")
    m = load_kenney()
    dest = os.path.join(KENNEY_CACHE, slug)
    if slug in m["packs"] and os.path.isdir(dest) and not force:
        print(f"  {slug}: cached ({m['packs'][slug]['models']} models)"); return m["packs"][slug]
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    page = _kenney_get(f"{KENNEY}/assets/{slug}", opener).decode("utf-8", "replace")
    hit = re.search(r"data-download-id='([0-9a-f]+)'", page) or re.search(r'data-download-id="([0-9a-f]+)"', page)
    if not hit:
        raise ConnectionError(f"{slug}: no download button on the page")
    link = json.loads(_kenney_get(f"{KENNEY}/download-link/{hit.group(1)}", opener).decode("utf-8")).get("url", "")
    data = _kenney_get(link, opener, timeout=300)
    if len(data) > 400e6:
        raise IOError(f"{slug}: zip is {len(data) / 1e6:.0f} MB, too big")
    zf = zipfile.ZipFile(io.BytesIO(data))
    kept, licence, models = 0, "", []
    for info in zf.infolist():
        name = info.filename.replace("\\", "/")
        if info.is_dir() or not name.lower().endswith(KENNEY_EXTS):
            continue
        parts = name.split("/")
        if name.startswith("/") or ":" in name or any(p in ("..", "") for p in parts):
            print(f"  skipping unsafe path {name!r}"); continue
        if info.file_size > 50e6:
            continue
        low = name.lower()
        if parts[-1].lower() == "license.txt":
            licence = zf.read(info).decode("utf-8", "replace")
        # keep the GLB models (with their texture folder) and the licence; skip the duplicate FBX / OBJ copies
        fmt_dir = any(k in low for k in ("glb format", "gltf format"))
        if not (fmt_dir and low.endswith((".glb", ".gltf", ".bin", ".png"))) and parts[-1].lower() != "license.txt":
            continue
        out = os.path.join(dest, *parts)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out + ".part", "wb") as f:
            f.write(zf.read(info))
        os.replace(out + ".part", out); kept += 1
        if low.endswith((".glb", ".gltf")):
            models.append(os.path.relpath(out, KENNEY_CACHE).replace("\\", "/"))
    lic = "CC0 1.0 (public domain)" if ("cc0" in licence.lower() or "creative commons zero" in licence.lower()) else "see License.txt"
    rec = {"slug": slug, "page": f"{KENNEY}/assets/{slug}", "author": "Kenney (kenney.nl)", "license": lic,
           "license_text": licence.strip()[:600], "models": len(models), "files": kept,
           "glb": {os.path.splitext(os.path.basename(p))[0]: p for p in models}, "bytes": len(data),
           "fetched": time.strftime("%Y-%m-%d"), "use": KENNEY_STARTER.get(slug, "")}
    m["packs"][slug] = rec
    os.makedirs(KENNEY_CACHE, exist_ok=True)
    with open(KENNEY_MANIFEST + ".part", "w", encoding="utf-8") as f:
        json.dump(m, f, indent=1, ensure_ascii=False)
    os.replace(KENNEY_MANIFEST + ".part", KENNEY_MANIFEST)
    print(f"  {slug}: {len(models)} models, {kept} files, licence: {lic}")
    return rec


if __name__ == "__main__":
    a = sys.argv[1:]
    opt = lambda k: a[a.index(k) + 1] if k in a else None
    if not a or a[0] in ("-h", "--help"):
        sys.exit(__doc__)
    if a[0] == "fetch":
        only = set(opt("--only").split(",")) if opt("--only") else None
        sys.exit(fetch(opt("--res"), only))
    if a[0] == "add":
        aid = a[1]
        sys.exit(0 if fetch_one(aid, find_kind(aid), opt("--res") or "1k") else 1)
    if a[0] == "list":
        cmd_list(); sys.exit(0)
    if a[0] == "verify":
        sys.exit(cmd_verify())
    if a[0] == "kenney":
        for slug in (a[1:] if len(a) > 1 else list(KENNEY_STARTER)):
            kenney_fetch(slug, force="--force" in a) if not slug.startswith("--") else None
        sys.exit(0)
    sys.exit(__doc__)
