# HealthLens 健康度扫描报告 · 2026-12-09

> 按《统一健康度扫描模板 v1》（`C:\Users\xing\.dsh\bot\workspace\intel\_boards\健康度扫描模板-v1.md`）执行，固定 7 项 + §0 核心目标锚点。
> 扫描时间：2026-12-09 11:00（Asia/Shanghai）· 工作区：`C:\Users\xing\Desktop\所有项目\5.healthlens`
> 本次仅新增本报告文件，未改动项目代码/文档/测试/数据。

---

## §0 核心目标锚点（P0/P1）

- **P0 · 核心科学结论可证伪、可复现**：证据等级 ≥3 档、DOI 可核验、评估产物可再生（本次 2151 测试中证据/DOI 类断言全绿）。
- **P0 · 诚实边界**：当前全部为 in-silico 合成数据，**无真实人群数据验证**（11-20 报告登记，本次未消除）。
- **P1 · 定位重构成果可用**：诊断门控 fail-closed + 三档精度 + PRS AUC 0.6–0.7（11-20 报告核实为 4/4 锚点绿）。
- **P1 · 可分发**：`build --sdist --wheel` 已进 CI 闸门（与 11-20 报告"待补"相比已补齐）。
- 判断基准：核心结论有证据/DOI 支撑；真实人群验证与线上可访问性是最大短板。

---

### 1. Git 状态
- 分支 `main`，HEAD `81a88b2a`「docs: P0/P1 fixes report (2026-11-21)」→ **HEAD 距今 18 天未推进**。
- **工作树脏 31 项**：13 modified + 7 deleted + 11 untracked。7 个删除中含 `docs/prospective_cohort/osf_preprint_draft.md`（HEAD 中仍存在，`git cat-file -e` 确认）。
- 未提交的 P0 修复仍在工作树里（`evidence.py` / `integrate.py` / `health_scoring.py` / `integrations/sdk/auth.py` / `webapi.py` + 2 个测试 + 前端 4 文件 + `.gitignore`），**已 18 天未入库**。
- 远端 `origin = https://github.com/lm203688/healthlens.git`；ahead/behind **未核实**（本次未联网比对）。

### 2. CI 闸门
- 共 **10 个 workflow**：`ci.yml`、`deploy.yml`、`deploy-frontend.yml`、`deploy-pages.yml`、`docker-publish.yml`、`mcp-publish.yml`、`mcp-test.yml`、`publish-dataset.yml`、`scheduled-pipeline.yml`、`uptime-watchdog.yml`。
- 闸门构成（读 `ci.yml`）：lint → `pytest` → `python -m build --sdist --wheel`。**打包步骤已在闸门内**（11-20 登记的缺口已补齐）；`npm run build` 在部署类 workflow 中，带 `NODE_ENV=production`。
- **最近一次有效运行时间未核实**：本地 `.workbuddy/cache/ci_logs/` 缓存时间戳已失效，本次未联网查 Actions 记录。

### 3. 文档完备度
- 存在且新鲜：`README.md`✅（11-25，v0.40.0）、`AGENTS.md`✅（11-26）。
- 陈旧：`CHANGELOG.md`❌（2026-11-05，**34 天未更新**）。
- 仍缺（连续 ≥2 次登记）：`CONTRIBUTING.md`、`PROJECT_VISION.md`、`ARCHITECTURE.md`、`docs/README.md`。
- `docs/` 现存扫描报告 3 份（11-11、11-15、11-20），本次为第 4 份。

### 4. 数据/资产新鲜度
- `data/` 最新一批 2026-12-09 10:59–11:02（CVI 三角验证、内容效度、checklist、反馈库）→ **新鲜，今日刚生成**。
- `knowledge/case_evidence_db.json` 更新于 **2026-10-16，距今 54 天**（11-20 报告登记 35 天，此后未刷新）→ **过期**。

### 5. 未决问题
- **1 个测试失败**：`tests/data/test_case_evidence.py::test_prospective_cohort_docs_exist`。根因是工作树里 `osf_preprint_draft.md` 被本地删除（该文件在 HEAD 中存在），**属工作区脏状态导致，非代码缺陷**；干净检出下应为绿。
- 待修复标记：`app/` + `tests/` 下 TODO/FIXME 共 **8 处 / 5 个文件**。
- 线上 `/api/v1/health` 不可达（11-20 登记）**未核实**：本次未联网探测。
- 18 天未 commit/push，P0 修复悬空在工作树，随时可能被误覆盖。

### 6. 能力边界自评
- **有证据的绿**：本地 2151 项测试 **1 failed / 2134 passed / 16 skipped**（181s）；今日 4 项评估产物已再生成；打包已入 CI。
- **未达成**：真实人群数据验证❌；线上 API 可达性❌未核实；CI 有效运行日志❌未核实；HEAD 落后 18 天❌。
- **与目标差距**：结论层已被测试与产物锁定，短板全在"入库纪律 + 线上可访问 + 真实数据"三处。

### 7. 本周建议动作（≤3 项）
- **建议1：[P0] 立即提交工作树并推送** — 31 项未入库、HEAD 18 天未动，其中 7 项是删除、5 项是 P0 修复；先 `git add -A && commit && push`，再评估那 7 个删除是否有意。
- **建议2：[P1] 恢复线上 API 并留 CI 有效日志** — `/api/v1/health` 不可达直接影响用户信任；同时把 Actions 最近运行时间/结论归档，替代失效的本地缓存。
- **建议3：[P1] 刷新 `knowledge/case_evidence_db.json`（54 天）** — 它是证据等级 ≥3 档与 DOI 断言的数据底座，过期会直接削弱 P0 核心结论的可复现性。

---

> 报告状态：待 commit 归档（本报告为唯一新增文件）。生成于 2026-12-09 11:00（Asia/Shanghai）。
