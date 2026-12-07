#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 Supabase 全量导出看板数据。

产出（写入指定目录）：
  supabase_export_<时间戳>.json   两张表的原始数据
  merchant_weekly_<时间戳>.csv    商户准入（含表头，Excel 可直接打开）
  audit_weekly_<时间戳>.csv       二级户审核
  data_snapshot_<时间戳>.json     与 dashboard/data.json 同结构的快照，可用于重建前端数据

只用标准库，本机与 GitHub Actions 都能直接跑：
  python scripts/export_supabase.py [输出目录]
"""

import csv
import datetime
import json
import os
import re
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG = os.path.join(ROOT, "dashboard", "supabase-config.js")

MERCHANT_FIELDS = ["week", "person", "merch_approve", "merch_reject"]
MERCHANT_HEADERS = ["周次", "填写人", "商户准入数", "禁止准入数"]
AUDIT_FIELDS = ["week", "sys_approve", "sys_reject", "man_approve", "man_reject"]
AUDIT_HEADERS = ["周次", "系统通过", "系统驳回", "人工通过", "人工驳回"]


def read_config():
    with open(CONFIG, encoding="utf-8") as f:
        text = f.read()
    url = re.search(r"SUPABASE_URL\s*=\s*'([^']+)'", text).group(1).rstrip("/")
    key = re.search(r"SUPABASE_ANON_KEY\s*=\s*'([^']+)'", text).group(1)
    return url, key


def fetch(url, key, table, page=1000):
    rows, offset = [], 0
    while True:
        api = (f"{url}/rest/v1/{table}"
               f"?select=*&order=week.asc&limit={page}&offset={offset}")
        req = urllib.request.Request(api, headers={
            "apikey": key,
            "Authorization": "Bearer " + key,
            "Accept": "application/json",
        })
        with urllib.request.urlopen(req, timeout=60) as resp:
            batch = json.loads(resp.read().decode("utf-8"))
        rows.extend(batch)
        if len(batch) < page:
            return rows
        offset += page


def write_csv(path, rows, fields, headers):
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        for row in rows:
            writer.writerow([row.get(k, "") for k in fields])


def normalize(merchant, audit):
    def as_int(v):
        try:
            return int(v or 0)
        except (TypeError, ValueError):
            return 0

    return {
        "lastUpdated": datetime.date.today().isoformat(),
        "persons": sorted({r.get("person") for r in merchant if r.get("person")}),
        "merchant": [
            {
                "week": r.get("week"),
                "person": r.get("person") or "",
                "merchApprove": as_int(r.get("merch_approve")),
                "merchReject": as_int(r.get("merch_reject")),
            }
            for r in sorted(merchant, key=lambda x: (x.get("week") or "", x.get("person") or ""))
        ],
        "audit": [
            {
                "week": r.get("week"),
                "sysApprove": as_int(r.get("sys_approve")),
                "sysReject": as_int(r.get("sys_reject")),
                "manApprove": as_int(r.get("man_approve")),
                "manReject": as_int(r.get("man_reject")),
            }
            for r in sorted(audit, key=lambda x: x.get("week") or "")
        ],
    }


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    flags = {a for a in sys.argv[1:] if a.startswith("--")}
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M")

    outdir = args[0] if args else os.path.join(ROOT, "backup")
    if not os.path.isabs(outdir):
        outdir = os.path.join(ROOT, outdir)
    if "--subdir" in flags:  # 每次导出单独一个时间戳子目录，便于整包拷贝
        outdir = os.path.join(outdir, stamp)
    os.makedirs(outdir, exist_ok=True)

    url, key = read_config()
    print("project:", url)

    merchant = fetch(url, key, "merchant_weekly")
    audit = fetch(url, key, "audit_weekly")
    print("merchant_weekly:", len(merchant), "rows")
    print("audit_weekly:", len(audit), "rows")

    raw = {
        "exportedAt": datetime.datetime.now().isoformat(timespec="seconds"),
        "project": url,
        "tables": {"merchant_weekly": merchant, "audit_weekly": audit},
    }
    with open(os.path.join(outdir, f"supabase_export_{stamp}.json"), "w", encoding="utf-8") as f:
        json.dump(raw, f, ensure_ascii=False, indent=2)

    write_csv(os.path.join(outdir, f"merchant_weekly_{stamp}.csv"), merchant,
              MERCHANT_FIELDS, MERCHANT_HEADERS)
    write_csv(os.path.join(outdir, f"audit_weekly_{stamp}.csv"), audit,
              AUDIT_FIELDS, AUDIT_HEADERS)

    with open(os.path.join(outdir, f"data_snapshot_{stamp}.json"), "w", encoding="utf-8") as f:
        json.dump(normalize(merchant, audit), f, ensure_ascii=False, indent=2)
        f.write("\n")

    print("saved to:", outdir)


if __name__ == "__main__":
    main()
