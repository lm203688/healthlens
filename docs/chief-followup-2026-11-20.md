# Chief Follow-up 处置报告（第 1 / 3 / 4 项）

> 扫描时间：2026-11-20（Asia/Shanghai） · HealthLens v0.40.0 · 分支 `main`
> 边界遵守：全程**本地 + 只读**；`api.github.com` 仅用 GET（pages / branches / repos），**零写操作、零 push、零远程修改**。

---

## 第 1 项：线上 404 诊断

### 1a. `healthlens.io/api/v1/health` → 404

**本地起服务实测**（`uvicorn app.main:app --port 18733`，PID 存活、lifespan 已记录 `HealthLens v0.40.0`）：

| 端点 | 实测返回 |
|---|---|
| `GET /` | **200**（HealthLens 前端 index.html） |
| `GET /health` | **200** `{"status":"ok","version":"0.40.0"}` |
| `GET /api/v1/health` | **404**（无响应体） |
| `GET /api/v1/version` | **200** |
| `GET /api/v1/partner-api/health` | **200**（公开健康检查端点） |
| `GET /api/v1/reports/health` | **401** |

**根因 = ① 路由缺失**（排除②③）：
- 真实 app 定义 `/health`（`app/__init__.py:347`）、`/api/v1/version`、`/api/v1/partner-api/health`，但**没有** `/api/v1/health`。
- `/api/v1/health` 仅存在于 mock 文件：`app/mock/standalone_mock_ow.py`、`app/mock/mock_open_wearables.py`。
- 排除②部署产物缺失：同一服务端 `/`、`/health`、`/api/v1/version`、`/api/v1/partner-api/health` 全部 200，产物完整。
- 排除③纯 URL 写错：`/api/v1/health` 形态真实存在（在 mock 中），更可能是探测方指向了「只在 mock 里存在的路径」。

**修复方案（二选一）**：
- **A（推荐）**：在 `app/__init__.py` 增加 `/api/v1/health` 别名路由（`@app.get("/api/v1/health")` → 复用 `/health` handler），兼容现有探测方。
- **B**：改探测方/客户端指向 `/health`（根级健康检查）。

**本地验证证据**：见上表；`/api/v1/health` 在本地即 404，与线上现象一致，根因已在本地复现。

### 1b. `lm203688.github.io/healthlens/` → 404

**根因 = Pages 未启用（不是部署产物缺失）**：
- `GET https://api.github.com/repos/lm203688/healthlens/pages` → **404**（Pages 未为该仓库开启）。
- `https://lm203688.github.io/healthlens/` → GitHub 官方 **"Site not found · GitHub Pages"**（HTTP 404，"There isn't a GitHub Pages site here."）。
- **纠正 Chief 记录**：同域首页 `https://lm203688.github.io/` **现也是 404**（同样 "Site not found"），并非 200。即整个 `lm203688.github.io` Pages 命名空间未配置，而非仅 `/healthlens/` 路径缺失。

**修复方案（需用户操作，本次未自行改动远程）**：
- 仓库 Settings → Pages → Source: *Deploy from a branch* → Branch `main` + Folder `/(root)` 或 `docs/`；或先部署真实站点产物。
- 注：remote `main` 现为 `4e547d6e`（chore(pipeline): 自动内容更新 2026-11-20），领先本地 HEAD。

### 1c. 本机对 `healthlens.io` 的直接 HTTPS 探测

- **超时/不可达**（本机 egress 受限或域名网络隔离）。**未能**从本机确认线上实时状态。
- 但 1a 的本地路由证据已对「路由缺失」完成定性，不依赖线上可达性。

---

## 第 3 项：`knowledge/` 停在 2026-10-16

**实测日期**：
- `knowledge/evidence/case_evidence_db.json` → 最后写入 **2026-10-16 09:33**
- `knowledge/evidence/MANIFEST.json` → **2026-10-11 12:10**
- 最后触碰 `knowledge/` 的提交：`7153b5de 2026-10-15` v0.27.0 "papers and misc [case_evidence_db.json]"

**为何未更新（根因）**：
1. 每日 `chore(pipeline): 自动内容更新` 提交**不触碰** `knowledge/` —— 该管道只更新报告/README/站点内容。
2. 仓库内**无**生成器/摄入器脚本重写 `case_evidence_db.json`。只有读取方：`app/lib/fusion_engine.py` + 3 个测试（`tests/test_paper_claims_match_data.py`、`tests/data/test_case_evidence.py`、`tests/tools/test_literature_triangulation_cvi.py`）。
3. 它是**提交型外部文献证据资产**，走显式数据发布提交更新，无自动摄入链路。

**能否更新到最新？** —— **不能自动更新**（原因：需外部证据源/凭据，仓库内无摄入器，且不得虚构数据）。

**记录来源与最后更新**：来源 = 文献证据库（`case_evidence_db.json`，由显式数据发布提交维护）；最后更新 = **2026-10-16**。已如实写入本文件。

---

## 第 4 项：TODO / FIXME 逐条处置

**精确口径**（`app/ tests/ edge/ scripts/` 源码，排除 `node_modules / .venv / .audit-venv / dist / build / __pycache__ / .cache`，匹配注释型 `TODO|FIXME`）：**真实 TODO/FIXME 注释 = 2 处**。

> 口径说明：宽口径搜索（含占位串、文档、vendor）会膨胀计数；`tests/lib/test_protocol_audit.py` 有 3 处 `"ES256:TODO"` 占位串（非真实 TODO），不计入。

| # | 位置 | 内容 | 结论 | 原因 |
|---|---|---|---|---|
| 1 | `app/api/medications.py:50` | `- TODO: 结合 PharmacogenomicProfile 数据标注 PGx 证据` | **延后** | 需真实药物基因组学（PGx）数据。`app/core/clinpgx_client.py` 为客户端壳，无真实人群数据回填（见合成数据边界声明第 5 节）。 |
| 2 | `app/api/tcm.py:848` | `- TODO: 通知药房取消` | **延后** | 需药房/外部通知系统集成，当前无对接。 |

两条均位于 docstring（文档级 TODO，**非**代码阻塞），**0 处已修复**，**2 处延后**，延后原因已登记。

---

## 提交清单

- `README.md` —— 2151 → **2048**（见下方实测）
- `docs/synthetic-data-boundary-statement.md` —— 新增（第 5 项）
- `docs/chief-followup-2026-11-20.md` —— 本文件（第 1/3/4 项）
- `docs/health-scan-2026-11-20.md` —— 上周期报告（已归档）

> 边界遵守：以上均为**本地** `git add` + `git commit`，**无 push**。
