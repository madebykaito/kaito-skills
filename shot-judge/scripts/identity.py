"""Face identity distance with InsightFace buffalo_l. Run with IDENTITY_PYTHON, not the system python.

Usage: python identity.py --candidate take.png --ref sheet.png [sheet2.png ...]
Prints one JSON line: {"distance": d, "similarity": s, "faces": n, "refs_used": [...]} or {"noface": true}.
distance is 1 - cosine similarity of normed embeddings. The candidate face closest to the refs is used,
so a take with several people still matches the right one.
Needs: insightface, onnxruntime, opencv-python, numpy. The buffalo_l pack downloads to ~/.insightface on first use.
"""
import json
import sys

import cv2
import numpy as np
from insightface.app import FaceAnalysis


def main(argv):
    if "--candidate" not in argv or "--ref" not in argv:
        print("usage: identity.py --candidate IMG --ref IMG [IMG ...]", file=sys.stderr)
        return 2
    cand = argv[argv.index("--candidate") + 1]
    i = argv.index("--ref") + 1
    refs = []
    while i < len(argv) and not argv[i].startswith("--"):
        refs.append(argv[i])
        i += 1
    app = FaceAnalysis(name="buffalo_l", providers=["CoreMLExecutionProvider", "CPUExecutionProvider"])
    app.prepare(ctx_id=0, det_size=(640, 640))

    def faces(path):
        img = cv2.imread(path)
        if img is None:
            raise SystemExit(f"cannot read image: {path}")
        return app.get(img)

    ref_emb, used = [], []
    for r in refs:
        f = faces(r)
        if f:
            big = max(f, key=lambda x: (x.bbox[2] - x.bbox[0]) * (x.bbox[3] - x.bbox[1]))
            ref_emb.append(big.normed_embedding)
            used.append(r)
    cf = faces(cand)
    if not ref_emb or not cf:
        print(json.dumps({"noface": True, "refs_used": used, "faces": len(cf)}))
        return 0
    ref = np.mean(np.array(ref_emb), axis=0)
    ref = ref / np.linalg.norm(ref)
    sims = [float(np.dot(ref, f.normed_embedding)) for f in cf]
    s = max(sims)
    print(json.dumps({"distance": round(1.0 - s, 4), "similarity": round(s, 4), "faces": len(cf), "refs_used": used}))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
