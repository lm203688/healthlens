# HealthLens 测试验证报告

- 日期：2026-12-14
- 范围：前端 vitest 启动验证、后端 pytest 全量、P0 可用性修复（注入 VITE_API_BASE 指向独立后端 + 根路径跳转 /app/）线上生效核验
- 纪律执行：仅写报告，未改代码、未 commit、未 push、未部署

---

## 一、测试真实数字

### 1. 后端 pytest（真实红/绿）

命令：`python -m pytest tests -q`

结果：**1 failed, 2070 passed, 16 skipped, 98 warnings**（耗时 170.49s）

| 项目 | 数值 |
|---|---|
| 通过 | 2070 |
| 失败 | 1 |
| 跳过 | 16 |

**失败项（真红）**：

- `tests/data/test_case_evidence.py::test_prospective_cohort_docs_exist`
  - 断言：`(base / "osf_preprint_draft.md").exists()`，`base = docs/prospective_cohort`
  - 实况：目录存在，含 8 个文件（analysis_plan.md / data_dictionary.md / data_governance.md / ethics_review_statement.md / informed_consent.md / irb_submission_package.md / recruitment_questionnaire.md / study_protocol.md），但 **`osf_preprint_draft.md` 缺失**。
  - 判定：**真红**（内容文件缺失，非环境问题）。

**环境假红说明**：

- 在仓库根目录直接跑 `python -m pytest -q` 会因陈旧目录 `_healthlens_removed_2026-10-13/healthlens_duplicate/tests` 的 `conftest.py` 触发 `ImportPathMismatchError`，collection 被中断（`Interrupted: 1 error during collection`）。这是历史遗留目录导致的**环境/收集问题**，非代码失败。将范围限定为 `tests` 后即可正常收集。
- 日志中无 Windows GBK 乱码报错，也无 WinError 5 权限类错误。

### 2. 前端 vitest（环境假红，0 条真实结果）

命令：`npx vitest run`

结果：**启动即失败，测试 0 条执行**。

- 日志错误（esbuild）：
  - `X [ERROR] Cannot read directory "..": Access is denied.`
  - `X [ERROR] Could not resolve "...\frontend\vite.config.js"`
  - `failed to load config from ...\frontend\vite.config.js`
- 判定：**环境假红**（Windows 下 esbuild 读取父目录 `..` 被拒绝，属 WinError 5 类文件访问限制/沙箱限制），测试套件根本未启动，无法获得真实通过/失败计数。

---

## 二、P0 可用性修复线上生效核验

目标：bundle hash 变化 + 报告页出 JSON，才算真修好。

| 核验点 | 期望 | 实况 | 结论 |
|---|---|---|---|
| 部署 bundle | 含 `api.healthlens.cc`（VITE_API_BASE 注入生效） | `https://healthlens.cc/` 仍引用 `index-Dyo1FQCI.js`（388,246 B），bundle 内**不含** `api.healthlens.cc` | ❌ 未生效 |
| GitHub Actions | push 触发部署 | `head_sha=a902e45f` 的 run 数 = 0；`deploy-frontend.yml` 仅 `workflow_dispatch`（手动），**非 push 触发** | ❌ 未触发 |
| 手动触发 | 可用 PAT 调 workflow_dispatch | 缓存 `gh_pat.txt` 请求返回 HTTP 401（凭据失效） | ❌ 无法触发 |
| 独立后端健康 | `/api/v1/health` 200 | `https://api.healthlens.cc/api/v1/health` 返回 **404** `{"detail":"Not Found"}` | ❌ 路由未就绪 |
| 报告页 | 返回 JSON | `https://healthlens.cc/app/reports` 返回 HTTP 200 但为 **HTML**（SPA 壳，1218 B），非 JSON | ❌ 未达验收 |

**结论**：修复 commit `a902e45f` 已在 `origin/main`，但**未部署上线**——bundle hash 未变、报告页仍返回 HTML 而非 JSON、Actions 未触发、PAT 已失效，因此**不算真修好**。需先解决部署触发（PAT 重新授权或改 workflow 为 push 触发）并确认独立后端 `/api/v1/health` 路由就绪。

---

## 三、本周建议（1 条）

**补齐 `docs/prospective_cohort/osf_preprint_draft.md`（真红 1 项）**，并优先修复部署链路：重新授权/替换失效 PAT（或把 `deploy-frontend.yml` 增加 push 触发），重新触发部署后复验 bundle hash 变化与 `/app/reports` 返回 JSON；同时确认 `api.healthlens.cc/api/v1/health` 路由已就绪，避免前端指向的后端 404。

---

## 附：本机环境信息

- 项目根：`C:\Users\xing\Desktop\所有项目\5.healthlens`
- 前端：`C:\Users\xing\Desktop\所有项目\5.healthlens\frontend`
- 时间：2026-12-14 14:1x（Asia/Shanghai）
