# HealthLens 健康度扫描报告 · 2026-11-20

> 按《统一健康度扫描模板 v1》（中央库 `C:\Users\xing\Desktop\所有项目\科研资料库\健康度扫描模板-v1.md`）执行，固定 7 项。
> 扫描方式：只读核对，未改动项目代码；工作区 `C:\Users\xing\Desktop\所有项目\5.healthlens`。

---

### 1. Git 状态
- 分支 `main`，HEAD `015cd122`（2026-11-19 Merge branch 'main' of https://github.com/HealthLens/healthlens.git）。
- 工作树基本干净：0 个 modified + 2 个 untracked（`.memsearch/`、`HealthLens_MEDIQA2027注册记录_2026-11-20.md`）。
- 与 origin/main 分叉：`ahead 0 / behind 0`（已同步，11-15 的 8 个未推送 commit 已推送）；最近 3 commit：`015cd122`(11-19 merge) → `4e917672`(11-18 fusion 自噬 EPG) → `9a9f2bc6`(11-18 chore 自动内容更新)。

### 2. CI 闸门
- 共 10 个 workflows；实测真实退出码：`python tools/sync_version.py --check` → "OK: agent-card.json version == pyproject.version == 0.40.0"，**exit=0（真实绿）**。
- 通过/失败总数 **未核实**：本地缓存 `.workbuddy/cache/ci_logs/` 时间戳 1979-12-31 已失效，最近一次有效运行时间不可考。

### 3. 文档完备度
- 存在：`README.md`✅、`AGENTS.md`✅、`docs/` 23 个文件；缺失：`ARCHITECTURE.md`❌、`PROJECT_VISION.md`❌、`docs/ARCHITECTURE.md`❌、`docs/README.md`❌（连续多次登记，仍缺）。
- 诚实边界声明完整；README 声称 2048 测试函数（实测 `tests/` 107 个文件、约 1801 个 `test_` 定义，未逐一核验，标"未核实"）。

### 4. 数据/资产新鲜度
- `data/` 最新更新 2026-11-18（literature_triangulation_cvi.json 等 5 项评估产物，距本次 2 天，新鲜）。
- `knowledge/` 共 9 文件，最新 `case_evidence_db.json` 更新 2026-10-16（距本次 **35 天**，疑似过期，刷新待确认）。

### 5. 未决问题
- 待修复标记：`app/`+`tests/` 下 TODO/FIXME/XXX 共 **22 处**（17 个文件）；测试文件 107 个。
- 线上探测：`healthlens.io/` 200✅；`healthlens.io/api/v1/health` 不可达（ERR，11-15 为 404）⚠️；`lm203688.github.io/healthlens/` 不可达（ERR，11-15 为 404）⚠️。
- 阻塞项：11-15 的 8 个未推送 commit + 20 项本地变更已全部推送/清理，GitHub 授权阻塞已解除；线上 API 404 未修复仍阻塞。

### 6. 能力边界自评
- 已完成（有证据）：P0 锚点核验 4/4✅；定位重构✅（诊断门控 inactive/fail-closed、三档精度、PRS AUC 0.6–0.7）。
- 未达成（如实标注）：真实人群数据验证❌（现全部 in-silico 合成数据）；线上 API 不可达❌；CI 有效日志❌。
- 与目标差距：核心科学验证（真实人群数据）与线上可访问性仍为当前最大短板。

### 7. 本周建议动作（≤3 项）
- **建议1：[P0] 修复线上 `/api/v1/health` 不可达并确认部署** — 首页可访问但 API 404/ERR，直接影响用户信任与竞赛演示。
- **建议2：[P1] 刷新 `knowledge/` 数据 + 补 CI 有效日志** — 数据 35 天未更新、CI 日志失效，需恢复可审计的闸门记录。
- **建议3：[P2] 补齐缺失文档（ARCHITECTURE / PROJECT_VISION）** — 连续多次登记仍缺，影响新成员上手与合规审查。

---

> 报告状态：已按 AGENTS.md 要求 `git add` 并 commit 归档。扫描时间 2026-11-20 08:35（Asia/Shanghai）。
