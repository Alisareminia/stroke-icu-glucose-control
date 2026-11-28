#!/usr/bin/env python3
"""Minimal Kaggle API v1 client using the bearer token in ~/.kaggle/access_token (never printed or logged).
Commands:
  kapi.py check
  kapi.py dataset-create <folder>        (folder has dataset-metadata.json + files; created PRIVATE)
  kapi.py dataset-version <folder> <msg> (new version of an existing dataset)
  kapi.py kernel-push <folder>           (folder has kernel-metadata.json + notebook)
  kapi.py kernel-status <user/slug>
  kapi.py kernel-output <user/slug> <out_dir>"""
import json, os, sys, time, urllib.parse
import requests

B = "https://www.kaggle.com/api/v1"
TOK = open(os.path.expanduser("~/.kaggle/access_token")).read().strip()
H = {"Authorization": f"Bearer {TOK}", "Content-Type": "application/json"}

def call(method, path, **kw):
    r = requests.request(method, B + path, headers=H, timeout=120, **kw)
    if r.status_code >= 400:
        print("HTTP", r.status_code, path, r.text[:300]); sys.exit(1)
    return r.json() if r.text.strip().startswith(("{", "[")) else r.text

def upload_files(folder):
    toks = []
    for f in sorted(os.listdir(folder)):
        p = os.path.join(folder, f)
        if f.endswith("-metadata.json") or not os.path.isfile(p): continue
        st = os.stat(p)
        r = call("POST", "/blobs/upload", json={"type": "dataset", "name": f, "contentLength": st.st_size, "lastModifiedEpochSeconds": int(st.st_mtime)})
        with open(p, "rb") as fh:
            u = requests.put(r["createUrl"], data=fh, headers={"Content-Type": "application/octet-stream"}, timeout=300)
        u.raise_for_status(); toks.append({"token": r["token"]}); print("uploaded", f)
    return toks

cmd = sys.argv[1]
if cmd == "check":
    r = call("GET", "/datasets/list?" + urllib.parse.urlencode({"user": "alisaremi", "page": 1}))
    print("auth ok; my datasets listed:", len(r) if isinstance(r, list) else "?")
elif cmd == "dataset-create":
    folder = sys.argv[2]; m = json.load(open(os.path.join(folder, "dataset-metadata.json")))
    owner, slug = m["id"].split("/")
    body = {"ownerSlug": owner, "slug": slug, "title": m["title"], "licenseName": m["licenses"][0]["name"], "isPrivate": True,
            "description": m.get("description", ""), "convertToCsv": False, "files": upload_files(folder)}
    r = call("POST", "/datasets/create/new", json=body); print("create:", {k: r.get(k) for k in ("status", "url", "error", "ref")})
elif cmd == "dataset-version":
    folder, msg = sys.argv[2], sys.argv[3]; m = json.load(open(os.path.join(folder, "dataset-metadata.json")))
    owner, slug = m["id"].split("/")
    r = call("POST", f"/datasets/create/version/{owner}/{slug}", json={"versionNotes": msg, "files": upload_files(folder), "deleteOldVersions": False})
    print("version:", {k: r.get(k) for k in ("status", "url", "error", "ref")})
elif cmd == "kernel-push":
    folder = sys.argv[2]; m = json.load(open(os.path.join(folder, "kernel-metadata.json")))
    body = {"slug": m["id"], "newTitle": m["title"], "text": open(os.path.join(folder, m["code_file"])).read(), "language": m["language"],
            "kernelType": m["kernel_type"], "isPrivate": m["is_private"], "enableGpu": m["enable_gpu"], "enableInternet": m["enable_internet"],
            "datasetDataSources": m["dataset_sources"], "competitionDataSources": [], "kernelDataSources": [], "categoryIds": []}
    r = call("POST", "/kernels/push", json=body); print("push:", {k: r.get(k) for k in ("ref", "url", "versionNumber", "error", "invalidDatasetSources")})
elif cmd == "kernel-status":
    u, s = sys.argv[2].split("/"); r = call("GET", "/kernels/status?" + urllib.parse.urlencode({"userName": u, "kernelSlug": s}))
    print("status:", r.get("status"), r.get("failureMessage") or "")
elif cmd == "kernel-output":
    u, s = sys.argv[2].split("/"); out = sys.argv[3]; os.makedirs(out, exist_ok=True)
    r = call("GET", "/kernels/output?" + urllib.parse.urlencode({"userName": u, "kernelSlug": s}))
    for f in r.get("files", []):
        d = requests.get(f["url"], timeout=300); open(os.path.join(out, os.path.basename(f["fileName"])), "wb").write(d.content)
        print("downloaded", f["fileName"])
    open(os.path.join(out, "kaggle_log.txt"), "w").write(r.get("log") or "")
    print("log saved")
