#!/bin/sh
# render kits: every manifest in the repo is complete, bundle.json files match them, and the manifest rules hold.
. "$(dirname "$0")/lib.sh"
RK="$REPO/tools/render-kits.mjs"

test_repo_manifests_are_complete_and_in_sync() {
  out=$(node "$RK" sync --check 2>&1) || { echo "$out" | head -n 20; exit 1; }
  echo "$out" | grep -q '^render kits ok (' || { echo "$out"; exit 1; }
}

test_engine_kits_have_a_proof_and_cloud_kits_name_accounts() {
  node --input-type=module -e '
    const { kits } = await import(process.argv[1]);
    const all = kits();
    if (all.length < 30) throw new Error("expected the vendored kits, found " + all.length);
    for (const k of all) {
      const m = k.manifest, cloud = k.bundle === "render-cloud";
      if (cloud !== (m.engine === "cloud")) throw new Error(k.name + ": engine " + m.engine + " in " + k.bundle);
      if (cloud && !m.accounts.length) throw new Error(k.name + ": a cloud kit names its accounts");
      if (!cloud && m.engine !== "prompt" && !m.proof) throw new Error(k.name + ": an engine kit has a proof command");
    }
  ' "file://$RK" || exit 1
}

test_manifest_rules() {
  node --input-type=module -e '
    const { checkManifest } = await import(process.argv[1]);
    const good = { version: 1, use: "make a loop", engine: "canvas", needs: ["node"], accounts: [], setup: null, story: "scenes.js",
      render: "node r.js {story} {out}", draft: null, proof: { cmd: "node r.js", out: "out.mp4" }, voice: "none", voice_in: null,
      aspect: "9:16", fits: ["loop"], look: "flat shapes" };
    const bad = (change, text) => {
      const got = checkManifest({ ...good, ...change }, "kit").join("\n");
      if (!got.includes(text)) throw new Error("expected \"" + text + "\", got: " + got);
    };
    if (checkManifest(good, "kit").length) throw new Error("a good manifest failed: " + checkManifest(good, "kit"));
    bad({ use: "x".repeat(61) }, "use must be one line");
    bad({ engine: "unreal" }, "engine must be one of");
    bad({ engine: "cloud" }, "engine cloud and a nonempty accounts list go together");
    bad({ accounts: ["KEY"] }, "engine cloud and a nonempty accounts list go together");
    bad({ proof: null }, "an engine kit needs a proof command");
    bad({ voice: "loud" }, "voice must be one of");
    bad({ aspect: "tall" }, "aspect must look like");
    bad({ fits: [] }, "fits must list");
    if (checkManifest({ version: 1, use: "not described yet" }, "kit").length < 5) throw new Error("an empty manifest passed");
  ' "file://$RK" || exit 1
}

test_proof_out_expands_kit_out() {
  node --input-type=module -e '
    const { expandKitOut } = await import(process.argv[1]);
    for (const [given, want] of [["$KIT_OUT/a/b.mp4", "/o/a/b.mp4"], ["${KIT_OUT}/b.mp4", "/o/b.mp4"],
      ["${KIT_OUT:-out}/work/ad.mp4", "/o/work/ad.mp4"], ["story/out/x.mp4", "story/out/x.mp4"]]) {
      const got = expandKitOut(given, "/o");
      if (got !== want) throw new Error(given + " gave " + got);
    }
  ' "file://$RK" || exit 1
}
