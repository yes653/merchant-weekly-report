#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把导出的备份回灌到 Supabase（按主键 id 覆盖，不改动备份里没有的行）。

用法：
  python scripts/restore_supabase.py                      # 用 backup/ 下最新的 supabase_export_*.json，先比对不写入
  python scripts/restore_supabase.py --apply              # 真正写入
  python scripts/restore_supabase.py 路径.json --apply     # 指定备份文件写入
  python scripts/restore_supabase.py 路径.json --apply --prune   # 额外删除库里多出来的行（危险）

默认是 dry-run，只报告差异。写入按 id 覆盖，幂等，可以重复执行。
"""

import glob
import json
import os
import re
import sys
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG = os.path.join(ROOT, "dashboard", "supabase-config.js")
CHUNK = 200

TABLES = {
    "merchant_weekly": ["week", "person", "merch_approve", "merch_reject"],
    "audit_weekly": ["week", "sys_approve", "sys_reject", "man_approve", "man_reject"],
}


def read_config():
    with open(CONFIG, encoding="utf-8") as f:
        text = f.read()
    url = re.search(r"SUPABASE_URL\s*=\s*'([^']+)'", text).group(1).rstrip("/")
    key = re.search(r"SUPABASE_ANON_KEY\s*=\s*'([^']+)'", text).group(1)
    return url, key


def request(url, key, method="GET", payload=None, prefer=None):
    headers = {
        "apikey": key,
        "Authorization": "Bearer " + key,
        "Accept": "application/json",
    }
    data = None
    if payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json"
    if prefer:
        headers["Prefer"] = prefer
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=90) as resp:
        body = resp.read().decode("utf-8")
    return json.loads(body) if body.strip() else []


def fetch_all(base, key, table):
    rows, offset, page = [], 0, 1000
    while True:
        api = f"{base}/rest/v1/{table}?select=*&limit={page}&offset={offset}"
        batch = request(api, key)
        rows.extend(batch)
        if len(batch) < page:
            return rows
        offset += page


def signature(row, fields):
    return tuple(row.get(f) for f in fields)


def pick_file(argv):
    for arg in argv:
        if arg.endswith(".json"):
            return arg
    files = glob.glob(os.path.join(ROOT, "backup", "supabase_export_*.json"))
    if not files:
        files = glob.glob(os.path.join(os.path.dirname(ROOT), "_backup", "**", "supabase_export_*.json"),
                           recursive=True)
    if not files:
        raise SystemExit("没有找到备份文件，请先运行 export_supabase.py 或手动指定路径")
    return max(files, key=os.path.getmtime)


def main():
    argv = sys.argv[1:]
    apply = "--apply" in argv
    prune = "--prune" in argv
    path = pick_file(argv)
    print("备份文件:", path)

    with open(path, encoding="utf-8") as f:
        backup = json.load(f)
    base, key = read_config()
    print("目标项目:", base)
    print("模式:", "写入" if apply else "只比对（dry-run）")

    for table, fields in TABLES.items():
        want = backup.get("tables", {}).get(table, [])
        have = fetch_all(base, key, table)
        have_by_id = {r["id"]: r for r in have}
        want_by_id = {r["id"]: r for r in want}

        to_insert = [r for i, r in want_by_id.items() if i not in have_by_id]
        to_update = [r for i, r in want_by_id.items()
                     if i in have_by_id and signature(have_by_id[i], fields) != signature(r, fields)]
        same = len(want_by_id) - len(to_insert) - len(to_update)
        extra = [r for i, r in have_by_id.items() if i not in want_by_id]

        print(f"\n[{table}] 备份 {len(want)} 行 / 库中 {len(have)} 行")
        print(f"  新增 {len(to_insert)} | 有差异待覆盖 {len(to_update)} | 一致 {same} | 库中多出 {len(extra)}")
        for r in to_update[:5]:
            i = r["id"]
            old = signature(have_by_id[i], fields)
            print(f"    id={i}: {old} -> {signature(r, fields)}")
        for r in extra[:5]:
            print(f"    库中多出 id={r['id']}: {signature(r, fields)}")

        if not apply:
            continue

        payload = [{k: v for k, v in r.items() if k in ("id",) + tuple(fields)} for r in to_insert + to_update]
        for start in range(0, len(payload), CHUNK):
            batch = payload[start:start + CHUNK]
            request(f"{base}/rest/v1/{table}?on_conflict=id", key, method="POST",
                    payload=batch, prefer="resolution=merge-duplicates,return=minimal")
            print(f"  已写入 {start + len(batch)}/{len(payload)} 行")

        if prune and extra:
            ids = ",".join(str(r["id"]) for r in extra)
            request(f"{base}/rest/v1/{table}?id=in.({ids})", key, method="DELETE",
                    prefer="return=minimal")
            print(f"  已删除库中多出的 {len(extra)} 行")

    if not apply:
        print("\n以上为比对结果，加 --apply 才会真正写入。")
        return

    print("\n写入完成，复核中…")
    for table, fields in TABLES.items():
        want = backup.get("tables", {}).get(table, [])
        have = fetch_all(base, key, table)
        have_by_id = {r["id"]: r for r in have}
        bad = [r["id"] for r in want
               if r["id"] not in have_by_id or signature(have_by_id[r["id"]], fields) != signature(r, fields)]
        print(f"[{table}] 库中 {len(have)} 行，与备份不一致 {len(bad)} 行" + (f"：{bad[:10]}" if bad else " ✅"))


if __name__ == "__main__":
    main()
