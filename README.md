# 商户准入周报看板

内部周报看板：商户准入 / 禁止准入 / 二级户审核的系统与人工通过情况，按周、按人统计并出趋势图。

- 线上地址：https://yes653.github.io/merchant-weekly-report/dashboard/index.html
- 管理后台：https://yes653.github.io/merchant-weekly-report/dashboard/admin.html

## 结构

| 文件 | 说明 |
|---|---|
| `dashboard/index.html` | 看板展示页（只读） |
| `dashboard/admin.html` | 管理后台，录入 / 修改数据，导出 CSV |
| `dashboard/supabase-config.js` | 数据库地址与匿名 key，前后台共用 |
| `dashboard/supabase-migration.sql` | 建表语句（重建数据库时用） |
| `scripts/export_supabase.py` | 全量导出脚本，产出 JSON + CSV |
| `scripts/restore_supabase.py` | 回灌脚本，按 id 覆盖写回（默认只比对） |
| `备份数据.cmd` | 双击即导出一份备份到 `D:\商户周报备份\<时间戳>\` |
| `.github/workflows/supabase-keepalive.yml` | 每日保活，避免免费项目被暂停 |
| `.github/workflows/supabase-backup.yml` | 每天 20:37 自动备份，产物保留 90 天 |

数据存在 Supabase（项目 ref `kwweziavzfjavfrntqfr`），网页只是读它。后台提交即刻入库，不需要发版。

## 日常维护

**录入数据**：打开 admin.html → 选周次 / 填写人 → 填数字 → 提交，看板刷新即是新数据。

**备份（三种方式，任选一种）**：

1. 双击仓库根目录的 `备份数据.cmd`，导出到 `D:\商户周报备份\<时间戳>\`，一次一个目录；
2. 命令行跑 `python scripts/export_supabase.py backup`；
3. 什么都不做——Actions 里的 `Supabase 备份` 每天 20:37 自动跑一次，产物保留 90 天。

每次导出产生 4 个文件：原始 JSON（含 id，可用于回灌）、两份 CSV（Excel 可直接打开）、一份快照 JSON。

## 数据安全

| 防线 | 说明 |
|---|---|
| 自动备份 | 每天 20:37 一次，产物留 90 天；误删或改错，最多丢一天的数据 |
| 本地副本 | 双击 `备份数据.cmd` 随时导出到 `D:\商户周报备份\`，整个目录拷到移动硬盘或网盘就是异地副本 |
| 可回灌 | `scripts/restore_supabase.py` 按 id 覆盖写回，默认只比对不写入 |
| 防重复录入 | `dashboard/supabase-migration.sql` 里有唯一约束脚本，启用后同周同人无法重复入库 |

### 回滚到某一份备份

```bash
# 1. 先比对，不动数据（不加 --apply 就是 dry-run）
python scripts/restore_supabase.py "D:\商户周报备份\20261207_1642\supabase_export_20261207_1642.json"

# 2. 确认差异无误后写入
python scripts/restore_supabase.py "D:\商户周报备份\20261207_1642\supabase_export_20261207_1642.json" --apply
```

写入按主键 `id` 覆盖，可重复执行；库里有、备份里没有的行不会被删掉（确实要删再加 `--prune`，谨慎使用）。

2026-12-07 已实际演练：改掉一行数值 → 回灌 → 复核，库里数据与备份逐行一致，脚本可用。

## 故障处理

### 页面显示「数据同步失败」

1. 先刷新一次，看是否恢复。
2. 打开 https://supabase.com/dashboard/project/kwweziavzfjavfrntqfr ，若顶部提示 `Project is paused`，点 **Resume project**。
3. 恢复需要 1–5 分钟，期间接口会返回 521，属正常。
4. 恢复后项目会回到暂停那一刻的数据，暂停期间没有写入，不会丢数据。

免费版 7 天低活跃就会自动暂停，恢复窗口 1 年（本项目可恢复至 2028-01-08）。仓库里的保活任务每天会发一次查询，正常情况下不会再被暂停。

### 数据要挪到新项目

1. 新项目里执行 `dashboard/supabase-migration.sql` 建表。
2. 用旧项目导出的 `supabase_export_*.json` 回灌，或直接用 admin.html 重新录入。
3. 改 `dashboard/supabase-config.js` 里的 URL 与 anon key，提交即可。
