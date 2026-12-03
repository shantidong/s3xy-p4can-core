# -*- coding: utf-8 -*-
"""同步本地 S3XY P4-CAN 工程到 GitHub：按 git blob sha 对比，只上传有差异的文件。"""
import base64, hashlib, json, os, re, sys, urllib.error, urllib.request
from urllib.parse import quote

ROOT = r"C:\Users\Administrator\WorkBuddy\2026-11-22-16-40-31"
BASE = os.path.join(ROOT, "PCB_S3XY")
GER2 = os.path.join(ROOT, "Gerber_S3XY_P4")
GER3 = os.path.join(ROOT, "Gerber_S3XY_P4_V3")
OWNER, REPO, BRANCH = "shantidong", "s3xy-p4can-core", "main"
API = "https://api.github.com"

# token 从已有脚本读取，避免明文再存一份
s = open(os.path.join(ROOT, "fix_readme_v3.py"), encoding="utf-8").read()
TOKEN = re.search(r'TOK\s*=\s*"([^"]+)"', s).group(1)
HEADERS = {
    "Authorization": "Bearer " + TOKEN,
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
    "User-Agent": "s3xy-sync",
}
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def api(method, path, payload=None):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(API + path, data=data, headers=HEADERS, method=method)
    try:
        with opener.open(req, timeout=90) as r:
            b = r.read().decode("utf-8")
            return json.loads(b) if b else {}
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"{method} {path} -> HTTP {e.code}: {e.read().decode('utf-8','replace')[:400]}")


def cpath(remote):
    return "/".join(quote(seg, safe="") for seg in remote.split("/"))


def blob_sha(data):
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


# ---- 远端所有 blob 的 sha ----
tree = api("GET", f"/repos/{OWNER}/{REPO}/git/trees/{BRANCH}?recursive=1")
remote = {t["path"]: t["sha"] for t in tree["tree"] if t["type"] == "blob"}

# ---- 本地 -> 远端 映射 ----
pairs = []


def add(local, remote_path):
    if os.path.exists(local):
        pairs.append((remote_path, local))
    else:
        print("  [WARN] 本地缺失:", local)


add(os.path.join(BASE, "README.md"), "README.md")
add(os.path.join(BASE, "README_对比与说明.txt"), "docs/README_对比与说明.txt")
for n in ["S3XY_P4_CAN_v2.kicad_pcb", "SMT_BOM.md", "SMT_BOM.csv",
          "SMT_PickAndPlace.csv", "s3xy_p4can_preview.png",
          "audit_s3xy.py", "diag_s3xy.py", "gen_smt_bom.py", "fix_refs.py",
          "fix_pad_coords.py", "fix_short_c1p.py", "fix_mounting_holes.py",
          "export_gerber_s3xy.py", "gen_s3xy_v2.py", "route_s3xy.py",
          "verify_s3xy.py", "render_s3xy.py"]:
    add(os.path.join(BASE, n), "PCB/" + n)
for n in sorted(os.listdir(GER2)):
    add(os.path.join(GER2, n), "Gerber/" + n)
add(os.path.join(ROOT, "P4-CAN-Universal.bin"), "Firmware/P4-CAN-Universal-v3.35.2.bin")
add(os.path.join(ROOT, "S3XY_P4_CAN_28.5x40_完整工程.zip"),
    "Releases/S3XY_P4_CAN_28.5x40_完整工程.zip")

# V3
for n in ["README_v3.md", "S3XY_P4_CAN_v3.kicad_pcb", "SMT_BOM_v3.csv",
          "SMT_BOM_v3.md", "SMT_PickAndPlace_v3.csv", "audit_v3.py",
          "audit_v3_routes.py", "export_gerber_v3.py", "gen_s3xy_v3.py",
          "gen_smt_bom_v3.py", "norm_v3.py", "route_s3xy_v3.py",
          "u1_official_pads.json", "layout_v3.json"]:
    add(os.path.join(BASE, n), "V3/PCB/" + n)
for n in sorted(os.listdir(GER3)):
    add(os.path.join(GER3, n), "V3/Gerber/" + n)
add(os.path.join(ROOT, "S3XY_P4_CAN_v3_完整工程.zip"),
    "V3/Releases/S3XY_P4_CAN_v3_完整工程.zip")
add(os.path.join(ROOT, "upload_to_github.py"), "upload_to_github.py")

DRY = "--dry" in sys.argv
changed = []
for remote_path, local in pairs:
    data = open(local, "rb").read()
    sha = blob_sha(data)
    if remote.get(remote_path) == sha:
        continue
    changed.append((remote_path, local, data, remote.get(remote_path)))

print(f"本地 {len(pairs)} 个文件，需同步 {len(changed)} 个：")
for rp, _, _, old in changed:
    print(f"  {'NEW ' if old is None else 'MOD '} {rp}")

if DRY:
    sys.exit("(dry-run，未上传)")

for i, (rp, local, data, old) in enumerate(changed, 1):
    payload = {
        "message": ("Sync %s" % rp).encode("ascii", "replace").decode("ascii"),
        "content": base64.b64encode(data).decode("ascii"),
        "branch": BRANCH,
    }
    if old:
        payload["sha"] = old
    api("PUT", f"/repos/{OWNER}/{REPO}/contents/{cpath(rp)}", payload)
    print(f"  [{i}/{len(changed)}] OK {rp}")

print(f"\n完成，已上传 {len(changed)} 个文件。")
print(f"https://github.com/{OWNER}/{REPO}")
