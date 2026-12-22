# README 断言实测核验记录

- 核验日期：2026-11-24
- 对象：`README.md`（411 行）中所有可机器实测的量化断言
- 口径：以工作树当前代码为准，不以 git 历史为准
- 执行人：核实型只读核验（除已确认的测试数一行外，未改动任何产品代码）

---

## 一、逐条核验结果

| # | README 行 | 断言 | 实测命令/文件 | 实测值 | 结论 |
|---|---|---|---|---|---|
| 1 | L22 | `2087` tests / `107` files | `pytest --collect-only -q` 尾行 | 2087 tests / 107 files | **属实**（原写 2048，已改为 2087） |
| 2 | L24 | `701` 部古籍 / `488` 部分类目 | `tools/seeded_db/classical_books.sql` 计数 | 701 条 book 记录 / 488 种 part_key | **属实** |
| 3 | L98 | `15` 个经典食疗方 | `app/core/tcm_food_therapy.py` `CLASSICAL_FOOD_RECIPES` 内 `"name"` 计数 | **16** 条 | **不符**（README 少 1） |
| 4 | L186 | `75+` API 端点 | `app/api/*.py` 中 `@router.(get\|post\|put\|patch\|delete)` 装饰器计数 | **315** 个 | **属实但不精确**（"75+" 为真，严重低估） |
| 5 | L192 | `8` 题问卷 | `frontend/src/pages/TCMConstitution.jsx` `QUESTIONNAIRE` 数组长度 | **10** 题（q0–q9） | **不符**（README 少 2） |
| 6 | L255 | 全部 `8` 阶段 | `healthlens_agent/auto_pipeline.py` `PHASE_DESCRIPTIONS` 键数 | 8 阶段（1–8） | **属实** |
| 7 | L259 | `5` 个外部数据源连接器 | `app/connectors/*.py` 非 base/__init__ 文件数 | **9** 个 | **不符**（README 少 4） |
| 8 | L293 | `4` 个 job | `.github/workflows/ci.yml` `jobs:` 下二级键数 | **7** 个 | **不符**（README 少 3） |
| 9 | L313 | `15` 个索引 | 全 `app/` 树 `Index(` 出现次数 | **18** 个 | **不符**（README 少 3） |

### 第 3 条明细：食疗方 16 条（`CLASSICAL_FOOD_RECIPES` 实测清单）

1. 山药粥　2. 莲子粥　3. 黄精蒸食　4. 姜汁地黄饮　5. 花椒姜馄饨　6. 地黄煎　7. 甘菊羹
8. 萝卜粥　9. 马齿菜粥　10. 决明子饮　11. 白蒿菹　12. 荆芥粥　13. 葛粉羹　14. 麻子粥
15. 鸡头粥　16. 天门冬蜜煎

### 第 7 条明细：连接器 9 个（`app/connectors/`）

| 文件 | 连接器类 | README 是否提及 |
|---|---|---|
| `apple_health.py` | `AppleHealthConnector` | ✅ Apple Health |
| `huawei_health.py` | `HuaweiHealthConnector` | ✅ 华为健康 |
| `xiaomi_health.py` | `XiaomiHealthConnector` | ✅ 小米运动健康 |
| `withings.py` | `WithingsConnector` | ✅ Withings |
| `hospital_lis.py` | `HospitalLISConnector` | ✅ 医院 LIS |
| `google_health.py` | `GoogleHealthConnector` | ❌ 未提及 |
| `open_wearables.py` | `OpenWearablesConnector` | ❌ 未提及 |
| `edge_gateway.py` | `EdgeGatewayConnector` | ❌ 未提及 |
| `pulse_gateway.py` | `PulseGatewayConnector` | ❌ 未提及 |

注：`app/connectors/__init__.py` 的 `__all__` 只导出 7 个（不含 `xiaomi_health`、`hospital_lis`），
但两个文件与连接器类均真实存在，且 `connections.py` 中 `ALLOWED_SOURCE_TYPES` 明确包含
`xiaomi_health` 与 `hospital_lis`，故计为生效连接器。

### 第 8 条明细：ci.yml 7 个 job

`lint-and-test`、`windows-subprocess-test`、`docker-build`、`heavy-lib-test`、
`agent-lib-test`、`skills-test`、`frontend-test`

README 表格只列了前 4 个。

---

## 二、实测命令（可复现）

```powershell
$root='C:\Users\xing\Desktop\所有项目\5.healthlens'

# 1) 测试数 / 文件数
cd $root; python -m pytest --collect-only -q 2>&1 | Select-Object -Last 3

# 3) 食疗方条目数
$c=[System.IO.File]::ReadAllText("$root\app\core\tcm_food_therapy.py",[System.Text.Encoding]::UTF8)
$s=$c.IndexOf('CLASSICAL_FOOD_RECIPES'); $e=$c.IndexOf('NON_PHARMA_TREATMENTS')
([regex]::Matches($c.Substring($s,$e-$s),'"name"')).Count        # → 16

# 4) API 端点数
Get-ChildItem "$root\app\api" -Filter *.py -File | ForEach-Object {
  $t=[System.IO.File]::ReadAllText($_.FullName,[System.Text.Encoding]::UTF8)
  ([regex]::Matches($t,'@\w+\.(get|post|put|patch|delete)\b')).Count
} | Measure-Object -Sum | Select-Object -ExpandProperty Sum      # → 315

# 5) 问卷题数：人工数 QUESTIONNAIRE 数组元素（q0..q9）→ 10

# 7) 连接器数
(Get-ChildItem "$root\app\connectors" -Filter *.py -File |
   Where-Object { $_.Name -ne 'base.py' -and $_.Name -ne '__init__.py' }).Count   # → 9

# 8) CI job 数：读 ci.yml 中 jobs: 下的二级键 → 7

# 9) 索引数
Get-ChildItem "$root\app" -Recurse -Filter *.py -File | ForEach-Object {
  $t=[System.IO.File]::ReadAllText($_.FullName,[System.Text.Encoding]::UTF8)
  ([regex]::Matches($t,'Index\(')).Count
} | Measure-Object -Sum | Select-Object -ExpandProperty Sum      # → 18
```

---

## 三、修改建议

### 建议改（4 处，均为 README 滞后于代码，非代码缺陷）

| 行 | 现值 → 建议值 | 理由 |
|---|---|---|
| L98 | `15` → `16` | 食疗方实测 16 条，README 少 1 |
| L192 | `8` 题 → `10` 题 | `QUESTIONNAIRE` 实测 10 题 |
| L259 | `5` 个 → `9` 个（并补 4 个名字） | 连接器实测 9 个，README 少 4 |
| L293 | `4` 个 job → `7` 个 job（表格补 3 行） | ci.yml 实测 7 个 job |

### 建议改（1 处，可选但推荐）

| 行 | 现值 → 建议值 | 理由 |
|---|---|---|
| L313 | `15` 个索引 → `18` 个索引 | 全 `app/` 树 `Index(` 实测 18 个 |

### 建议保留或改写措辞（1 处）

| 行 | 现状 | 建议 |
|---|---|---|
| L186 | `75+` API 端点 | 实测 315，"75+" 为真但严重低估。建议直接写 `315` 个，或保留"75+"但删除具体数字以免误导 |

### 无需改动（3 处）

| 行 | 断言 | 实测 |
|---|---|---|
| L22 | 2087 tests / 107 files | 一致（已修） |
| L24 / L101 | 701 部古籍 / 488 部分类目 | 一致 |
| L255 | 全部 8 阶段 | 一致（`PHASE_DESCRIPTIONS` 1–8） |

### 不改代码的理由

以上 9 条全部是 **README 文档滞后** 或 **文档措辞不精确**，
没有任何一条指向功能缺陷、逻辑错误或安全问题。
食疗方 16 条、连接器 9 个、索引 18 个、问卷 10 题均为代码中真实存在的完整实现，
删减代码以迁就 README 反而会损失功能。因此建议只改 README。

---

## 四、风险与边界

- 本报告所有计数均为工作树当前状态，若后续提交新增文件/索引/job，数字需同步更新。
- `pytest` 计数依赖 `pytest --collect-only`，在 Windows 沙箱下个别子进程会卡住，
  需加 `timeout` 且重定向到文件；建议 CI 中固化一条自动核对 README 数字的检查。
- `75+` 与 `315` 的口径差异源于装饰器计数含所有 HTTP 方法；若只计 `@router.get` 等
  对外公开端点，数字会小。落盘前建议明确口径后一次性写入。