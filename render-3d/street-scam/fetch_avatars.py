#!/usr/bin/env python3
"""Download only the Rocketbox avatars you need (Microsoft Rocketbox, MIT licence) into ~/rocketbox.

  python3 fetch_avatars.py list                      every avatar name in the library (Adults, Professions, Children)
  python3 fetch_avatars.py Male_Adult_14 Female_Adult_05     fetch these two (about 90 MB each)
  python3 fetch_avatars.py --previews                fetch every preview picture (small) to choose a cast

Needs git 2.27+. Set ROCKETBOX=/some/path to use another folder (scamkit reads the same variable).
"""
import os, subprocess, sys

REPO = "https://github.com/microsoft/Microsoft-Rocketbox"
DEST = os.environ.get("ROCKETBOX") or os.path.expanduser("~/rocketbox")


def git(*a, cwd=DEST):
    return subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True, text=True).stdout


def ensure():
    if os.path.isdir(os.path.join(DEST, ".git")):
        return
    os.makedirs(os.path.dirname(DEST) or ".", exist_ok=True)
    print("cloning the Rocketbox index (no files yet)...")
    subprocess.run(["git", "clone", "--depth", "1", "--filter=blob:none", "--no-checkout", REPO, DEST], check=True)
    git("config", "gc.auto", "0")
    git("sparse-checkout", "init", "--no-cone")
    git("sparse-checkout", "set", "/README.md")
    git("checkout")


def names():
    ensure()
    out = git("ls-tree", "-d", "--name-only", "HEAD", "Assets/Avatars/Adults/", "Assets/Avatars/Professions/", "Assets/Avatars/Children/")
    return [p for p in out.split()]


def main():
    a = sys.argv[1:]
    if not a or a[0] in ("-h", "--help"):
        print(__doc__); return
    ensure()
    if a[0] == "list":
        for p in names():
            print(p.split("/")[-2] + "/" + p.split("/")[-1])
        return
    if a[0] == "--previews":
        git("sparse-checkout", "add", "/Assets/Avatars/*/*/*.png")
        git("checkout")
        print("previews in", os.path.join(DEST, "Assets", "Avatars")); return
    paths = {p.split("/")[-1]: p for p in names()}
    want = []
    for n in a:
        if n not in paths:
            sys.exit(f"no avatar called {n}. Run: python3 fetch_avatars.py list")
        want.append("/" + paths[n] + "/")
    git("sparse-checkout", "add", *want)
    print("downloading", ", ".join(a), "...")
    subprocess.run(["git", "checkout"], cwd=DEST, check=True)
    for n in a:
        print("ok", os.path.join(DEST, paths[n]))


if __name__ == "__main__":
    main()
