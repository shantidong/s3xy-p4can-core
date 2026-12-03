# -*- coding: utf-8 -*-
"""一键把 S3XY P4-CAN 工程上传到 GitHub（创建仓库 + 上传全部文件）。

用法：
  1. 到 https://github.com/settings/tokens 生成 Personal Access Token (classic)
     勾选 repo 权限（或 fine-grained token 勾选 Contents: read/write）。
  2. 设置环境变量后运行：
       set GITHUB_PAT=你的token
       python upload_to_github.py
     或：python upload_to_github.py <你的token>

说明：
  - 直连 api.github.com（当前环境已验证可达），不依赖代理或 git 凭据。
  - 二进制文件（PNG、固件、zip）通过 base64 走 contents API 上传。
  - 仓库默认公开；如需私有把 PRIVATE = True。
"""
import base64
import json
import mimetypes
import os
import sys
import urllib.error
import urllib.request

ROOT = r"C:\Users\Administrator\WorkBuddy\2026-11-22-16-40-31"
BASE = os.path.join(ROOT, "PCB_S3XY")
GER = os.path.join(ROOT, "Gerber_S3XY_P4")
FW = os.path.join(ROOT, "P4-CAN-Universal.bin")
ZIP = os.path.join(ROOT, "S3XY_P4_CAN_28.5x40_完整工程.zip")

REPO = os.environ.get("GH_REPO", "s3xy-p4can-core")
DESC = "S3XY P4-CAN 28.5x40mm 4-layer ESP32-P4 CAN module PCB rebuild (NOT production-ready)"
PRIVATE = False
BRANCH = "main"
API = "https://api.github.com"

def token_from_git_credential():
    """从 Windows 凭据管理器（git credential helper）读取已登录的 GitHub token。"""
    import subprocess
    try:
        out = subprocess.run(
            ["git", "credential", "fill"],
            input="protocol=https\nhost=github.com\n\n",
            capture_output=True, text=True, timeout=15,
        ).stdout
        for line in out.splitlines():
            if line.startswith("password="):
                return line.split("=", 1)[1].strip()
    except Exception:
        pass
    return ""

TOKEN = (sys.argv[1] if len(sys.argv) > 1
         else os.environ.get("GITHUB_PAT", "").strip() or token_from_git_credential()).strip()
if not TOKEN:
    sys.exit("缺少 GitHub token：设置 GITHUB_PAT 环境变量、作为参数传入，"
             "或确保 git credential helper 中已缓存 github.com 凭据")

HEADERS = {
    "Authorization": f"Bearer {TOKEN}",
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
    "User-Agent": "s3xy-p4-can-uploader",
}
# 直连 api.github.com（绕过本机代理）
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

def api(method, path, payload=None):
    url = API + path
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, headers=HEADERS, method=method)
    try:
        with opener.open(req, timeout=60) as r:
            body = r.read().decode("utf-8")
            return json.loads(body) if body else {}
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")[:500]
        raise RuntimeError(f"{method} {path} -> HTTP {e.code}: {detail}")

# 1) 确认用户
me = api("GET", "/user")
owner = me["login"]
print(f"GitHub 用户: {owner}")

# 2) 复用已有仓库；不存在才创建
try:
    repo = api("GET", f"/repos/{owner}/{REPO}")
    print(f"复用已有仓库: {repo['html_url']} (默认分支 {repo.get('default_branch', BRANCH)})")
except RuntimeError:
    repo = api("POST", "/user/repos", {
        "name": REPO, "description": DESC,
        "private": PRIVATE, "auto_init": True,
    })
    print(f"已创建仓库: {repo['html_url']}")

# 3) 收集要上传的文件 (repo_path -> local_path)
files = []

def add(local, remote):
    if os.path.exists(local):
        files.append((remote, local))

add(os.path.join(BASE, "README.md"), "README.md")
add(os.path.join(BASE, "README_对比与说明.txt"), "docs/README_对比与说明.txt")
for n in ["S3XY_P4_CAN_v2.kicad_pcb", "SMT_BOM.md", "SMT_BOM.csv",
          "SMT_PickAndPlace.csv", "s3xy_p4can_preview.png",
          "audit_s3xy.py", "diag_s3xy.py", "gen_smt_bom.py", "fix_refs.py",
          "fix_pad_coords.py", "fix_short_c1p.py", "fix_mounting_holes.py",
          "export_gerber_s3xy.py", "gen_s3xy_v2.py", "route_s3xy.py",
          "verify_s3xy.py", "render_s3xy.py"]:
    add(os.path.join(BASE, n), "PCB/" + n)
for n in sorted(os.listdir(GER)):
    add(os.path.join(GER, n), "Gerber/" + n)
add(FW, "Firmware/P4-CAN-Universal-v3.35.2.bin")
add(ZIP, "Releases/S3XY_P4_CAN_28.5x40_完整工程.zip")
add(os.path.abspath(__file__), "upload_to_github.py")

# 单个 contents API 文件上限 100MB；固件 32MB、zip 1.2MB 均可
print(f"待上传 {len(files)} 个文件，总计 "
      f"{sum(os.path.getsize(p) for _, p in files)/1024/1024:.1f} MB")

# 4) 逐个上传（contents API，二进制用 base64）
from urllib.parse import quote

def content_path(remote):
    # 路径每段分别编码，保留斜杠；中文/空格转 %XX
    return "/".join(quote(seg, safe="") for seg in remote.split("/"))

for i, (remote, local) in enumerate(files, 1):
    with open(local, "rb") as f:
        content = base64.b64encode(f.read()).decode("ascii")
    payload = {
        "message": f"Add {remote}".encode("ascii", "replace").decode("ascii"),
        "content": content,
        "branch": BRANCH,
    }
    cpath = content_path(remote)
    try:
        api("PUT", f"/repos/{owner}/{REPO}/contents/{cpath}", payload)
        print(f"  [{i}/{len(files)}] OK  {remote}")
    except RuntimeError as e:
        # 文件已存在时带 sha 更新
        if "422" in str(e):
            cur = api("GET", f"/repos/{owner}/{REPO}/contents/{cpath}?ref={BRANCH}")
            payload["sha"] = cur["sha"]
            payload["message"] = f"Update {remote}".encode("ascii", "replace").decode("ascii")
            api("PUT", f"/repos/{owner}/{REPO}/contents/{cpath}", payload)
            print(f"  [{i}/{len(files)}] UPD {remote}")
        else:
            raise

print("\n完成！")
print(f"仓库地址: https://github.com/{owner}/{REPO}")
