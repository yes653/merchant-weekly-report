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
| `.github/workflows/supabase-keepalive.yml` | 每日保活，避免免费项目被暂停 |
| `.github/workflows/supabase-backup.yml` | 每日自动备份，产物保留 90 天 |

数据存在 Supabase（项目 ref `kwweziavzfjavfrntqfr`），网页只是读它。后台提交即刻入库，不需要发版。

## 日常维护

**录入数据**：打开 admin.html → 选周次 / 填写人 → 填数字 → 提交，看板刷新即是新数据。

**手动备份**（随时可做）：

```bash
python scripts/export_supabase.py backup
```

在 `backup/` 下生成两份 CSV、一份原始 JSON、一份与 `dashboard/data.json` 同结构的快照。

**自动备份**：GitHub 仓库 → Actions → `Supabase 每日备份` → 选一次运行，下载 artifact 即为当天全量数据。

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
