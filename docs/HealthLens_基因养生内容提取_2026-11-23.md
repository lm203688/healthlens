# 基因养生 内容提取归档 — 2026-11-23

> 来源：「新项目\基因养生」小型网页应用（Node/单文件HTML），按「提内容」处置并入 HealthLens。
> 处置：只提取内容（概念 + 问卷 + 风险知识库 + 族裔数据 + 数据库），不迁移技术栈；源目录收尾统一清理。

## 1. 项目定位（差异化）

- **产品名**：基因养生
- **核心差异化**：零门槛（问卷代替试剂盒）+ 专业深度 + 行动优先 + 多国基因库族裔精准匹配
- **目标用户**：关注健康长寿的中年人、有家族遗传病风险人群、精准养生追求者
- **痛点**：报告看不懂、缺乏行动指导、用欧洲数据库给亚洲人用（精准性差）
- **市场**：国内 2023 年 6.75 亿元增速稳定；全球 wellness 基因组学 2025 年 62.6 亿美元 CAGR 15%

## 2. 技术栈与架构（v2.0 / 2026-03-28 升级）

- 单文件 HTML 产品（无后端），直接双击或 HTTP 服务器访问；本地 `node server.js` 监听 3456
- 12 题问卷（族裔选择为第一题，8 族裔选项：EAS/SEA/SAS/AFR/EUR/AMR/UNK）
- 族裔感知推理引擎：按族裔调用对应基因库基准
- 15 个健康风险维度知识库（含胃癌/东亚特有风险）
- 族裔特异性行动建议（饮食/运动/补充剂/筛查按族裔优化）
- 智谱 AI GLM-4-Flash API 集成（族裔感知 prompt）
- App 化部署方案（2026-04-01）：Vercel 云端托管 + Capacitor 轻量壳，GLM API Key 存 Vercel 环境变量

## 3. 8 模块问卷结构（12 题）

| 模块 | 题项 | 题型 |
|---|---|---|
| 基本信息 | 年龄段、生理性别 | 单选 |
| 体型与代谢 | 体型描述、脂肪分布（苹果/梨形） | 单选 |
| 家族病史 | 心血管（冠心病/中风/高血压/高血脂）、代谢肿瘤（糖尿病/甲状腺/乳腺/结直肠/胃癌） | 多选 |
| 饮食与代谢 | 乳糖不耐/酒精脸红/咖啡因/面食/红肉反应 | 多选 |
| 运动与体能 | 力量型 vs 耐力型 vs 恢复慢 | 单选 |
| 睡眠与节律 | 早睡早起/晚睡晚起/中间/睡眠质量差 | 单选 |
| 皮肤与特征 | 日晒反应（晒伤/先红后黑/易晒黑/深肤色） | 单选 |
| 当前健康 | 高血压/血糖/血脂/关节炎/焦虑 | 多选 |

## 4. 风险维度知识库（RISK_KB，12 维度）

| 维度 | 关联基因 | 数据来源 |
|---|---|---|
| 心血管疾病 | APOE / LDLR / PCSK9 / LPA | PGS Catalog PGS000018 · Khera 2018 NEJM |
| 2型糖尿病 | TCF7L2 / SLC30A8 / HHEX / FTO | PGS Catalog PGS000036 · Mahajan 2018 NatGenet |
| 乳腺癌/卵巢癌 | BRCA1 / BRCA2 / PALB2 / CHEK2 | ClinVar VCV000055606 · Kuchenbaecker 2017 JAMA |
| 结直肠癌 | APC / MLH1 / MSH2 / MUTYH | PGS Catalog PGS000055 · Law 2019 Gut |
| 高血压 | AGT / ACE / ADD1 / ADRB2 | GWAS Catalog · Evangelou 2018 NatGenet |
| 肥胖易感性 | FTO / MC4R / TMEM18 / GNPDA2 | PGS Catalog PGS000027 · Locke 2015 Nature |
| 维生素D代谢 | VDR / GC / CYP2R1 / DHCR7 | GWAS Catalog · Wang 2010 Lancet |
| 乳糖耐受性 | LCT / MCM6 | ClinVar · Swallow 2003 NatRevGenet |
| 酒精代谢 | ALDH2 / ADH1B | ClinVar VCV000017002 · Brooks 2009 ArchInternMed |
| 咖啡因代谢 | CYP1A2 / ADORA2A | GWAS Catalog · Cornelis 2011 PLOSGenet |
| 运动类型适配 | ACTN3 / ACE / PPARGC1A | Yang 2003 AmJHumGenet |
| 生物钟类型 | PER3 / CLOCK / CRY1 / BMAL1 | GWAS Catalog · Jones 2019 NatCommun |

评分逻辑：起始 85 分，高风险 -8~-12，中风险 -3~-6，夹取 [40, 95]；≥80 较低 / ≥65 中等 / <65 偏高。

## 5. 族裔特异性遗传数据（嵌入产品）

- ALDH2*2 频率：EAS 38%，SEA 12%，EUR 0.01%（gnomAD v4）
- LCT 乳糖耐受：EUR 82%，EAS 25%，AFR 15%
- T2D 终生风险：SAS 55%，EAS 50%，EUR 30%（CKB/BBJ/UK Biobank 对比）
- 胃癌发病率：EAS 28/10万，EUR 8/10万（GLOBOCAN 2022）

## 6. 整合国际基因数据库（17+）

- 🇨🇳 中国：ChinaMAP（10,588 汉族）、CKB（512,000 人）、CNSA、CONVERGE
- 🇯🇵 日本：BBJ（200,000 人，66 种疾病）、JGAS
- 🇬🇧 英国/欧洲：UK Biobank（500,000 人）、FinnGen（500,000 人）、Estonian Biobank
- 🇺🇸 美国：gnomAD v4（807,162 人，多族裔）、PAGE Study、All of Us
- 🌍 非洲/南亚：H3Africa、AWI-Gen、IndiGen（印度）
- 🌐 全球：PGS Catalog（5,296 模型）、GWAS Catalog、ClinVar、1000 Genomes

## 7. 个性化行动方案（4 类建议）

- **饮食**：地中海模式（心血管高风险）、低 GI（糖尿病）、无乳糖替代（乳糖不耐）、严格限酒（ALDH2 缺陷）、膳食纤维 30g+
- **运动**：力量为主（ACTN3 力量型）/ 有氧为主（耐力型）/ 48-72h 恢复（慢恢复型）、8000 步/日
- **营养补充**：维生素 D3（深肤色）、Omega-3（心血管）、镁（糖尿病）、益生菌、辅酶 Q10（40 岁后）
- **定期筛查**：血脂四项+颈动脉超声（心血管）、空腹血糖+HbA1c（糖尿病）、钼靶（乳腺 40 岁后）、结肠镜（家族史 40 岁起）

## 8. 科学依据与边界

数据来源：PGS Catalog（EMBL-EBI & Wellcome Sanger）、ClinVar（NCBI）、GWAS Catalog。
**免责声明**：本报告为健康参考，不构成医疗诊断。表型推断基于已发表基因型-表型相关性研究，属推断而非实测；真实基因检测（VCF/原始数据）可提供 SNP 位点级精准解读——该上传功能为后续规划，未上线。

## 9. 可复用于 HealthLens 的价值点

1. **零门槛问卷→族裔感知推理**范式：HealthLens 现有养生/药食同源体系可借鉴此分层问卷结构。
2. **族裔特异性遗传数据表**（ALDH2/LCT/T2D/胃癌频率）：直接服务于 HealthLens 族裔分层健康分析。
3. **风险维度知识库**（12 维度 × 关联基因 × 权威来源）：与 HealthLens 基因-疾病关联知识库互补，可交叉引用。
4. **17+ 国际基因数据库清单**：扩充 HealthLens 外部数据源索引（bio_sources）。
