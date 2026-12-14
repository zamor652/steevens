"""Write final_noao.json: same as final.json with ambient occlusion off (the render is too slow in CI).

usage: python scripts/noao_props.py projects/<name>
"""
import json
import os
import sys

if len(sys.argv) < 2:
    sys.exit("usage: python scripts/noao_props.py projects/<name>")

proj = sys.argv[1]
src = os.path.join(proj, "final.json")
dst = os.path.join(proj, "final_noao.json")
data = json.load(open(src, encoding="utf-8"))
shots = data["shots"]["shots"]
for s in shots:
    lo = s.setdefault("lookOverrides", {})
    post = lo.setdefault("post", {})
    ao = post.setdefault("ao", {})
    ao["intensity"] = 0
json.dump(data, open(dst, "w", encoding="utf-8"), indent=1)
print("wrote %s (%d shots, AO off)" % (dst, len(shots)))
