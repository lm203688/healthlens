# Synthetic Data Boundary Statement（合成数据边界声明）

> 生成：2026-11-20（Asia/Shanghai） · 扫描执行：HealthLens v0.40.0
> 目的：明确 HealthLens 当前健康/因果结论中，哪些建立在 **in-silico 合成数据**之上，哪些结论因此**不可外推**到真实人群，以及要外推需要哪些真实数据、如何获取。
> 原则：本声明只陈述可验证的事实，**不虚构**任何比例或数据；凡未能验证者，如实标注「未验证」。

---

## 1. 结论的构成（证据分层）

HealthLens 的健康结论在代码上分为两层：

| 层 | 载体 | 数据来源 | 是否真实数据 |
|---|---|---|---|
| **证据锚定层**（知识图谱/文献） | `knowledge/evidence/case_evidence_db.json`（证据库）、`data/classical_books.json`（701 部古籍）、`app/lib/fusion_engine.py`（融合引擎） | 已发表论文/古籍文献（`HealthLens_论文_英文版_全文.md`、`tests/test_paper_claims_match_data.py` 做「论文主张 ↔ 数据」锚定） | ✅ 真实文献数据 |
| **因果推断层**（n-of-1 / 融合权重 / DoWhy） | `app/lib/causal_simulator.py`、`app/lib/nof_one_effect.py`、`app/lib/dowhy_adapter.py`、`app/lib/fusion_engine.py`、`app/lib/feature_baseline.py` | **in-silico 模拟队列**（`causal_simulator` 生成合成队列；`nof_one_effect` 在合成队列上估计个体效应） | ⚠️ 合成（模拟）数据 |

**实测计数**：`app/` 内带 `synthetic / in_silico / in-silico / simulat` 标记的模块 **17 个**；`tests/` 内带 `synthetic / simulate` 标记的测试文件 **7 个**。核心因果模块（`causal_simulator.py`、`nof_one_effect.py`、`dowhy_adapter.py`、`feature_baseline.py`、`fusion_engine.py`、`app/api/timeseries.py`、`app/integrations/sdk/health_check.py`）均以合成/模拟数据为主输入或验证基线。

## 2. 哪些结论**不可**直接外推到真实人群

> 判定标准：结论的输出由「合成队列」计算得到，且仓库内**不存在**对应的真实个体级纵向结局数据来验证 —— 则不可外推。

以下结论**不可**直接外推（理由：仅以 in-silico 合成队列验证，无真实个体级结局数据）：

1. **n-of-1（个体化）效应估计** —— `app/lib/nof_one_effect.py`：在 `causal_simulator` 生成的合成队列上估计个体效应。真实个体纵向随访数据未入库。
2. **因果推断权重/估计** —— `app/lib/dowhy_adapter.py`：基于合成数据结构的因果图估计；无真实混杂变量的个体级数据集验证。
3. **融合引擎权重** —— `app/lib/fusion_engine.py`：读取 `case_evidence_db.json`（真实文献证据）**作为输入**，但融合权重与评分在合成队列上校准；真实结局验证缺失。
4. **时序特征/趋势** —— `app/api/timeseries.py`：依赖模拟时间序列。
5. **SDK 健康检查阈值** —— `app/integrations/sdk/health_check.py`：基于模拟数据阈值。

## 3. 哪些结论**可以**外推（有真实数据支撑）

- **证据锚定/知识图谱**：`knowledge/evidence/case_evidence_db.json` + `tests/test_paper_claims_match_data.py`（论文主张 ↔ 数据锚定）—— 基于真实文献。
- **古籍/方剂分类索引**：`data/classical_books.json`（实测 701 部 = 本经 152 + 别录 153 + 新附 211 + 时珍新附 185）—— 真实古籍书目。
- **机制路径**：`knowledge/evidence/pathway_to_syndrome.json`（通路-证候映射）—— 来自文献综述。

## 4. 需要什么真实数据才能外推

| 结论 | 需要的真实数据 | 关键变量 |
|---|---|---|
| n-of-1 个体效应 | 真实个体纵向随访队列（≥数百人，多次测量） | 暴露、结局、时间协变量、个体 ID |
| 因果推断 | 真实观察性队列 + 混杂变量集 | 混杂（年龄/性别/合并症/用药依从性）、结局事件 |
| 融合权重校准 | 真实「暴露-结局」配对的金标准样本 | 真阳性/真阴性、AUC/校准曲线 |
| 时序趋势 | 真实连续时间序列（≥ 数年尺度） | 时间戳、测量值、缺失模式 |

## 5. 如何获取这些真实数据（不虚构，仅列可行途径）

1. **已有真实数据源接入**：`app/core/clinpgx_client.py`（ClinPGx 客户端）、`app/integrations/sdk/client.py` —— 需凭据与真实人群数据许可。
2. **公开队列/注册库**：UK Biobank、NHANES、CN 慢病随访库等 —— 需数据使用协议（DUA），仓库内未见已接入。
3. **医院/药房真实处方-结局**：接入真实 EMR/EHR 数据流 —— 需合规（HIPAA/个保法）与伦理审批，仓库内未见。
4. **临床合作验证**：将合成队列结论交由真实临床队列做外部验证（外部验证为最高级证据，当前未完成）。

> **诚实声明**：以上 4 条均为**可行途径**，仓库内**当前均未实现真实数据接入**（仅 `clinpgx_client` 为客户端壳，无真实人群数据回填）。故外推验证现状 = **未完成**。

## 6. 当前「合成数据依赖」的量化边界

- **不能给出「X% 结论来自合成数据」的精确百分比**，因为：结论单元未统一（症状/机制/风险/处方），且合成/真实两层在 `fusion_engine` 中交织。
- 可给出的**可验证事实**：
  - 核心因果结论（n-of-1、DoWhy 估计、融合校准）—— **全部**建立在合成队列之上（对应 `app/lib/causal_simulator.py` 生成队列）。
  - 证据锚定结论 —— **全部**建立在真实文献之上（`case_evidence_db.json`）。
  - 两层中「结论输出未经真实个体级结局验证」的比例，仓库内无法量化，标注为 **未验证**。

## 7. 引用文件（证据）

- `app/lib/causal_simulator.py`、`app/lib/nof_one_effect.py`、`app/lib/dowhy_adapter.py`、`app/lib/fusion_engine.py`、`app/lib/feature_baseline.py`
- `app/api/timeseries.py`、`app/integrations/sdk/health_check.py`
- `knowledge/evidence/case_evidence_db.json`、`knowledge/evidence/pathway_to_syndrome.json`
- `data/classical_books.json`、`tests/test_paper_claims_match_data.py`
