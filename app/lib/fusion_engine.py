"""
HealthLens 个性化融合引擎 v0.6（moat 脚手架 + LLM 增强 + 代谢-炎症轴 + 轴间桥接网络）
============================================
v0.6 新增（2026-09-19，前沿机制嫁接）：
  - AXIS_BRIDGES 由 3 条扩到 5 条，补上 H（先天-肾精）作为上游枢纽的两条出边：
      H → A（表观遗传信息完整性 / 部分重编程 → 自噬相关基因转录程序）
      H → F（剪接体稳态 → 异常蛋白亚型与炎症负荷）
    两条均为 Tier-3 假说级，锚点来自 2026 年前沿（RNA 剪接体可成药依赖、
    OSK 部分重编程进入首个 FDA 批准的人体安全性试验）。
  - 【红线】桥接只解释机制，不引入任何干预承诺。"不涉及任何重编程/剪接
    靶向干预"写进 intervention_link，内容层不得据此声称可"逆转衰老"。

v0.5 新增（2026-09-15，gasdermin/焦亡范式借鉴）：
  - 轴间桥接网络 AXIS_BRIDGES：把"单轴偏弱"的解释升级为"轴间因果链条"。
    头条条目：A(自噬)↑ → 自噬-溶酶体选择性降解 NLRP3 / GSDMD → F(正邪-炎症)轴
    焦亡性炎症↓。锚点生物学为 Tier-2/3 证据，标注为假说级、非临床结论。
  - axis_bridges_for(weak_axes) 供 API / 前端把机制解释直接呈现给用户。

v0.4 新增（2026-09-10，研发路线三期 P2-1）：
  - 接入 bioage_engine 的「代谢-炎症轴」（PhenoAge 借鉴，透明体检指标代理）
  - 轴分低于阈值时，把该轴映射到既有八轴 F(正邪-炎症)/A(气化-自噬 AMPK-mTOR) 参与匹配
  - 体检指标驱动的个性化与基因驱动的个性化分别标注（is_demo 三态不被污染）
  - 任何异常静默回退到规则引擎，永不阻断主流程

v0.3 新增（2026-08-27）：
  - USE_LLM=1 时调用本地 Ollama 模型对处方文本做语义增强（个人化、自然化）
  - 失败静默回退到规则引擎，永不阻断主流程
  - LLM 模型名通过 HEALTHLENS_LLM_MODEL 环境变量配置（默认 qwen3.8）
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import sys
import urllib.request
from dataclasses import asdict, dataclass, field

# 【关键约束】这里绝不能写成 `from app.core.bioage_engine import ...`。
#
# 那样会触发 app/__init__.py，后者在 import 时构建整个 FastAPI 应用
# （fastapi / loguru / slowapi / 全部路由模块），导致本模块在「无重型依赖的
# 精简环境」里根本无法导入。受影响的具体场景：
#   · CI 作业 "Agent Library Test (no FastAPI deps)"（只装 pytest+ruff）
#     —— 2026-09-15 run 34938135916 即因此 ImportError，作业已连续红。
#   · healthlens_agent/_loader.py 用 importlib 按文件路径加载本模块，
#     本模块再回头 import app 包，等于把精简环境的设计破坏掉。
# bioage_engine.py 自身只依赖标准库（dataclasses），按文件路径加载即可，
# 与 healthlens_agent/_loader.py 的手法一致。
_BIOAGE_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "core", "bioage_engine.py",
)


def _load_bioage():
    """按文件路径加载 bioage_engine，绕过 app 包的 FastAPI 依赖。"""
    mod = sys.modules.get("bioage_engine")
    if mod is not None and hasattr(mod, "BioAgeEngine"):
        return mod
    spec = importlib.util.spec_from_file_location("bioage_engine", _BIOAGE_PATH)
    if spec is None or spec.loader is None:
        raise FileNotFoundError(_BIOAGE_PATH)
    module = importlib.util.module_from_spec(spec)
    sys.modules["bioage_engine"] = module  # 预注册，避免内部相对导入问题
    spec.loader.exec_module(module)
    return module


# 八轴打分器（P0-1）：同样按文件路径加载，避免触发 app 包的 FastAPI 依赖。
_AXIS_SCORERS_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "core", "axis_scorers.py",
)


def _load_axis_scorers():
    """按文件路径加载 axis_scorers（纯标准库模块，无 FastAPI 依赖）。"""
    mod = sys.modules.get("axis_scorers")
    if mod is not None and hasattr(mod, "score_all_axes"):
        return mod
    spec = importlib.util.spec_from_file_location("axis_scorers", _AXIS_SCORERS_PATH)
    if spec is None or spec.loader is None:
        raise FileNotFoundError(_AXIS_SCORERS_PATH)
    module = importlib.util.module_from_spec(spec)
    sys.modules["axis_scorers"] = module
    spec.loader.exec_module(module)
    return module


try:
    _axis_scorers = _load_axis_scorers()
    score_all_axes = _axis_scorers.score_all_axes
    # M06 P0-2：fail-loud 变体（带错误报告，不吞异常）
    score_all_axes_report = getattr(_axis_scorers, "score_all_axes_report", None)
    axis_scores_to_dict = _axis_scorers.axis_scores_to_dict
    ALL_AXES = _axis_scorers.ALL_AXES
except Exception:  # noqa: BLE001
    score_all_axes = None  # type: ignore[assignment]
    score_all_axes_report = None  # type: ignore[assignment]
    axis_scores_to_dict = None  # type: ignore[assignment]
    ALL_AXES = ["A", "B", "C", "D", "E", "F", "G", "H"]

_HAS_AXIS_SCORERS = score_all_axes is not None


def _log_axis_scoring_errors(errors: list[dict]) -> None:
    """M06 P0-2：把单轴打分失败记为 ERROR 级日志（而非 WARNING）。

    原实现在 warning 级静默吞掉异常，导致 N1（H 轴签名回归）在运行期
    完全不可见——八轴可测量命题失效但无任何信号。现在强制 ERROR 级，
    并把结构化错误写入响应体，前端/API 可见。
    """
    if not errors:
        return
    try:
        from loguru import logger as _logger
        for e in errors:
            _logger.error(
                "fusion_engine: 八轴打分失败 axis={} error_type={} error={}",
                e.get("axis", "?"), e.get("error_type"), e.get("error"),
            )
    except Exception:
        import logging as _logging
        for e in errors:
            _logging.getLogger(__name__).error(
                "fusion_engine: axis scoring failed axis=%s type=%s err=%s",
                e.get("axis", "?"), e.get("error_type"), e.get("error"),
            )


try:
    _bioage = _load_bioage()
    BioAgeEngine = _bioage.BioAgeEngine
    AXIS_KEY = _bioage.AXIS_KEY
    AXIS_LABEL = _bioage.AXIS_LABEL
except Exception:  # noqa: BLE001 —— 精简环境缺文件时降级，见下方 _HAS_BIOAGE
    BioAgeEngine = None  # type: ignore[assignment]
    AXIS_KEY = "metabolic_inflammatory"
    AXIS_LABEL = "代谢-炎症轴"

_HAS_BIOAGE = BioAgeEngine is not None

# 代谢-炎症轴 → 既有八轴落点（假说级映射，非临床结论）：
#   F = 正邪-炎症（CRP 等炎症负荷）；A = 气化/自噬(AMPK-mTOR)（糖脂代谢底物感应）
BIOAGE_AXIS_MAP: set[str] = {"F", "A"}
# 轴分低于该阈值视为该轴偏弱，参与个性化匹配
BIOAGE_WEAK_THRESHOLD: float = 60.0
# assess() 接受的标志物字段（用于过滤用户传入的未知键）
_BIOAGE_FIELDS = (
    "glucose", "hba1c", "hs_crp", "waist_cm",
    "hdl", "triglycerides", "sbp", "bmi",
)

# v0.5/v0.6：轴间桥接网络（机制级映射，假说级结论，非临床）
# 把"单轴偏弱"的解释升级为"轴间因果链条"。头条条目：
#   A(自噬)↑ → 自噬-溶酶体选择性降解 NLRP3 / GSDMD → F(正邪-炎症)轴焦亡性炎症↓
# 锚点生物学：自噬选择性降解炎症小体组分（细胞与动物证据 Tier-2/3），
# 属合理机制推演，非已验证的干预结论，内容层须写"可能/相关"而非"导致/改善"。
# v0.6 补 H 轴出边后，H 成为机制网络的上游枢纽（先天为本 → 影响 A/F 两轴）。
#
# v0.6.1 机制深化（2026-11-18，来源：2026 未来科学大奖·张宏）：
#   高等生物的选择性自噬由**多细胞生物特异**的 EPG 家族基因参与
#   （线虫→哺乳动物保守），机制层级深于酵母保守自噬。仅作机制层证据
#   补充进 A→F 条目的机制文字；不新增可干预杠杆、不改变任何评分输入，
#   EPG 本身不是临床可测健康指标。
AXIS_BRIDGES: list[dict] = [
    {
        "from": "A", "to": "F",
        "direction": "negative",  # from 增强 → to 减弱
        "mechanism": (
            "自噬-溶酶体选择性降解 NLRP3 炎症小体组分与 GSDMD 成孔蛋白，"
            "降低炎症小体活化与焦亡性炎症（IL-1β / IL-18 释放）。"
            "机制深化：高等生物的选择性自噬清除由多细胞生物特异的 EPG 家族基因"
            "（线虫→哺乳动物保守；2026 未来科学大奖，张宏）参与，机制层级深于"
            "酵母保守自噬，属机制层证据、非临床可干预结论。"
        ),
        "molecules": ["NLRP3", "GSDMD", "caspase-1", "IL-1β", "IL-18"],
        "evidence": "Tier-2/3（自噬选择性降解炎症小体；细胞与动物证据）",
        "hypothesis_level": True,
        "intervention_link": "间歇性限食、规律运动、充足睡眠（AMPK→自噬流）",
    },
    {
        "from": "A", "to": "H",
        "direction": "positive",
        "mechanism": "自噬/线粒体更新支持先天之本（肾精 H 轴）相关能量稳态与清除效率",
        "molecules": ["PGC-1α", "AMPK", "mitophagy"],
        "evidence": "Tier-2（线粒体自噬与能量稳态）",
        "hypothesis_level": True,
        "intervention_link": "有氧训练、冷热应激、限食",
    },
    {
        "from": "F", "to": "D",
        "direction": "negative",
        "mechanism": "慢性低度炎症（正邪失衡）削弱阴阳互根的动态平衡；炎症状态下行利于 D 轴稳态",
        "molecules": ["CRP", "IL-6", "TNF-α"],
        "evidence": "Tier-2/3（炎症与整体稳态关联，群体与机制证据）",
        "hypothesis_level": True,
        "intervention_link": "抗炎饮食、压力管理、规律运动",
    },
    # ── v0.6 增补（2026-09-19）──
    # 锚点：RNA 剪接体功能稳态属转录后调控核心；剪接失调产生异常蛋白亚型并
    # 触发未折叠蛋白反应与炎症信号。2026 Nat Commun 证实剪接体是 RAS 驱动
    # 衰老与肿瘤的可成药依赖（细胞+动物证据），故列 Tier-2/3。
    # 【边界】该锚点是"疾病靶点研究"，不是健康管理手段；intervention_link
    # 只写生活方式，任何剪接靶向药物都不得出现在用户可见输出里。
    {
        "from": "H", "to": "F",
        "direction": "negative",  # H 完整性增强 → F 炎症负荷减弱
        "mechanism": (
            "先天之本（H 轴，表观遗传信息完整性）维持剪接体功能稳态；"
            "剪接失调（异常外显子跳跃 / 内含子滞留）会产生异常蛋白亚型，"
            "进而触发未折叠蛋白反应与炎症信号。H 轴信息完整性越好，"
            "异常亚型与伴随的炎症负荷可能越低。"
        ),
        "molecules": ["SF3B1", "U2AF2", "SRSF", "RBM20", "IL-6"],
        "evidence": "Tier-3（剪接失调与炎症/衰老的关联有细胞与群体证据；尚无人体干预结论）",
        "hypothesis_level": True,
        "intervention_link": "规律作息、充足睡眠、均衡蛋白摄入（不涉及任何剪接靶向药物）",
    },
    # 锚点：2020《Nature》封面（吕垣澄 / Sinclair 实验室）用 OSK 三因子
    # （去掉致癌的 c-Myc）实现活体部分重编程，恢复青光眼小鼠视力；2026 年
    # 该路线进入首个 FDA 批准的人体安全性试验。属活体动物+细胞证据，
    # 且明确未到人体干预阶段，故列 Tier-3。
    # 【红线】内容层严禁据此写"逆转衰老 / 返老还童"——Phase 5 门禁已把
    # 这两类表述列为 HIGH 级 fail 词。此处只解释机制，不承诺任何干预效果。
    {
        "from": "H", "to": "A",
        "direction": "positive",  # H 完整性增强 → A 轴转录程序支持增强
        "mechanism": (
            "表观遗传信息完整性（H 轴）支持自噬相关基因的正常转录程序；"
            "部分重编程研究提示，衰老细胞的表观遗传标记状态可能影响自噬通量"
            "与组织修复能力（属机制假说，非临床结论）。"
        ),
        "molecules": ["Oct4", "Sox2", "Klf4", "DNA甲基化", "LC3", "p16"],
        "evidence": "Tier-3（部分重编程为活体动物与细胞证据；2026 年才进入首个 FDA 批准的人体安全性试验）",
        "hypothesis_level": True,
        "intervention_link": "睡眠、限食、规律运动（不涉及任何重编程干预）",
    },
]

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "data", "case_evidence_db.json")
MAP_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "data", "tcm_pathway_map.json")
EVIDENCE_WEIGHT = {"L1": 3, "L2": 2, "L3": 1, "S": 0.5}

# ─────────────────────────────────────────────────────────────────────
# S7 口径修复（2026-10-18 科学性复评 D1）：
#
# case_evidence_db.json 里 120 条案例的 citation_status 分布：
#   synthetic_validation            91 (76%)
#   unverified_no_publication       14 (12%)
#   traditional (古籍)               8 (7%)
#   verified_crossref                7 (6%)
#
# 关键范畴错误：L1 定义（≥2 项独立人体 RCT 一致）**在定义上不可能由
# 合成夹具满足**——48 条 synthetic 被标 L1 是分级口径的范畴错误。
#
# 因此本函数对每条 case 做「证据等级归一」：
#   verified_crossref  → 保留声明的 L1/L2/L3（真证据）
#   traditional        → L3（古籍经验，本就在定义内）
#   unverified_no_publication → 一律降到 L3（未发表 = 不可引用）
#   synthetic_validation      → 一律降到 S（"合成验证"，独立分级，
#                               与 L1-L3 不同维度、不同权重）
#
# 这样 L1-coverage 指标只统计真证据，S 类不再冒充 L1。
# 保留 case.evidence_level 原值不动（供审计与可视化）；归一结果
# 写入 case["_evidence_grade_normalized"] 与 Recommendation.evidence_level。
# ─────────────────────────────────────────────────────────────────────
def normalize_evidence_grade(case: dict) -> str:
    """按 citation_status 归一证据等级，防 synthetic 冒充 L1。"""
    status = (case.get("citation_status") or "").strip().lower()
    if status == "verified_crossref":
        lvl = (case.get("evidence_level") or "L3").upper()
        return lvl if lvl in ("L1", "L2", "L3") else "L3"
    if status == "traditional":
        return "L3"
    if status == "unverified_no_publication":
        return "L3"
    if status == "synthetic_validation":
        return "S"
    # 未标注状态：保守归 L3
    return "L3"


def attach_normalized_grade(cases: list[dict]) -> list[dict]:
    """给每个 case dict 写入 `_evidence_grade_normalized`。原地修改。"""
    for c in cases:
        c["_evidence_grade_normalized"] = normalize_evidence_grade(c)
    return cases

# 载入规范化映射
with open(MAP_PATH, encoding="utf-8") as _f:
    _MAP = json.load(_f)
_AXIS_LABEL = _MAP.get("axis_labels", {})
_ALIASES = _MAP.get("aliases", {})
_AXIS_PATHWAYS = _MAP.get("axis_pathways", {})
# 规范通路 → 轴
_CANON_TO_AXIS = {}
for _ax, _paths in _AXIS_PATHWAYS.items():
    for _p in _paths:
        _CANON_TO_AXIS[_p] = _ax


def _norm(s: str) -> str:
    """归一化：去非字母数字、转小写。'Circadian_CLOCK_BMAL1' → 'circadianclockbmal1'。"""
    return re.sub(r"[^a-z0-9]", "", s.lower())


def canon(token: str) -> str:
    """token → 规范通路键（自带别名回退）。未知 token 原样返回归一化串。"""
    n = _norm(token)
    return _ALIASES.get(n, n)


def canon_to_axis(canonical: str) -> str | None:
    return _CANON_TO_AXIS.get(canonical)


def axis_bridges_for(weak_axes: set[str]) -> list[dict]:
    """返回与弱项轴相关的轴间桥接（机制解释线索，非临床结论）。

    例：弱项含 F 或 A 时返回 A→F 焦亡抑制桥接，可在前端/API 直接呈现
    「自噬增强 → 炎症小体降解 → 焦亡性炎症下降」的因果链条。
    """
    return [b for b in AXIS_BRIDGES if b["from"] in weak_axes or b["to"] in weak_axes]


@dataclass
class UserProfile:
    # 基因/组学：通路级得分（0-1），<0.5 视为弱项；禁 SNP 级
    pathway_scores: dict[str, float] = field(default_factory=dict)
    # 弱项轴字母（A-H）——来源可能是基因通路反查、也可能是 Planner 关键词推断。
    # 语义上属"轴假设"而非"基因证据"，见 gene_axes 与 has_axis_hypothesis。
    weak_axes: set[str] = field(default_factory=set)
    # P0-1（2026-10-23）：显式标记"来自真实基因/组学数据"的轴。
    # 之前 profile.weak_axes 混合了通路反查 + 关键词推断，导致
    # has_gene 被误置 True（把"疲劳→A 轴"当成"基因证据"），推荐条目里的
    # gene_relevance 也会跟着冒充"基因交集"。现在把这一维度独立出来。
    gene_axes: set[str] = field(default_factory=set)
    # 个体禁忌（命中即排除相关建议）
    contraindications: set[str] = field(default_factory=set)
    # v0.4：体检指标驱动的「代谢-炎症轴」（PhenoAge 代理，非临床）
    chrono_age: int | None = None
    is_male: bool = True
    biomarkers: dict[str, float] = field(default_factory=dict)
    # P0-1：八轴打分器的真实输入。缺字段即对应轴 unmeasured（绝不填 0）。
    wearable: dict = field(default_factory=dict)   # hrv_rmssd/resting_hr/sleep_* 等
    symptoms: list[str] = field(default_factory=list)  # 中医症状文本（用于 E 轴等）
    bioage_delta: float | None = None  # 表观遗传年龄偏移，供 H 轴（可由后端算后传入）


@dataclass
class Recommendation:
    case_id: str
    targeted_pathway: str        # ⑦字段①
    tcm_source: str              # ⑦字段②
    gene_relevance: str          # ⑦字段③
    evidence_level: str          # ⑦字段④
    contraindication: str        # ⑦字段⑤
    monitor_markers: str         # ⑦字段⑥
    prescription: str            # ⑦字段⑦
    mode: str = "personalized"   # personalized / general
    score: float = 0.0


def load_cases(path: str = DB_PATH) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return json.load(f)["cases"]


def _pathway_tokens(case: dict) -> set[str]:
    return {canon(t) for t in case.get("gene_pathway", [])}


def _axes(case: dict) -> set[str]:
    axes = case.get("axes", []) or []
    ax = case.get("axis")
    if ax and ax not in axes:
        axes.append(ax)
    return {a.upper() for a in axes}


def _contra_hit(case: dict, user_contra: set[str]) -> str | None:
    blob = " ".join([case.get("gene_link", ""), case.get("mechanism", "")])
    for kw in user_contra:
        if kw in blob:
            return kw
    return None


def _llm_enhance_prescription(text: str, context: str) -> str:
    """用本地 LLM 对处方文本做个人化语义增强。失败返回原文。

    配置（均可用环境变量覆盖）：
      - USE_LLM=1                       启用本增强，否则完全走规则引擎
      - HEALTHLENS_LLM_URL               Ollama 根地址，默认 http://127.0.0.1:11434
      - HEALTHLENS_LLM_MODEL             模型名

    诚实标注：默认模型原为 `qwen3.8`，该模型已于 2026-09-04 从本机 Ollama
    删除，故默认值改为当前实际存在的 `ornith-1.5:35b`。另需注意
    `127.0.0.1` 是**应用所在进程**的视角 —— ECS 的 web 容器内并没有 Ollama，
    所以生产环境 USE_LLM 保持关闭（未设置即关闭），此处只会静默回退规则引擎。
    若要把 LLM 增强真正用于生产，需把 URL 指向可达的推理服务（如宿主机
    Docker gateway IP 或独立推理网关）并显式设置 USE_LLM=1。
    """
    try:
        model = os.environ.get("HEALTHLENS_LLM_MODEL", "ornith-1.5:35b")
        base = os.environ.get("HEALTHLENS_LLM_URL", "http://127.0.0.1:11434").rstrip("/")
        url = f"{base}/api/generate"
        # 出站脱敏：这段文本会离开本进程，送出去之前先摘掉 PII（手机号/身份证/
        # 邮箱/银行卡/护照/社交账号等）。脱敏失败也不阻断（sanitize 自身不抛异常）。
        try:
            from app.utils.pii_sanitizer import sanitize as _sanitize

            context = _sanitize(context)
            text = _sanitize(text)
        except Exception:
            pass
        prompt = (
            f"你是一个中医健康顾问。用户的健康背景：{context}\n"
            f"请基于以下建议，生成一段更自然、更个人化的表述（不超过 80 字），"
            f"不要医疗化语言，不要诊断用语，只说生活方式建议：\n\n{text}"
        )
        payload = json.dumps({"model": model, "prompt": prompt, "stream": False}).encode()
        req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read())
        return data.get("response", text).strip()
    except Exception:
        return text  # 静默回退


def _llm_enhance(recommendations: list[dict], user_context: str) -> list[dict]:
    """对每条建议的 prescription 做 LLM 增强。"""
    if os.environ.get("USE_LLM", "").lower() not in ("1", "true", "yes"):
        return recommendations
    enhanced = []
    for r in recommendations:
        rx = r.get("prescription", "")
        if rx:
            r["prescription"] = _llm_enhance_prescription(rx, user_context)
            r["llm_enhanced"] = True
        enhanced.append(r)
    return enhanced


def recommend(profile: UserProfile, cases: list[dict] | None = None,
              include_general: bool = True, top_k: int = 8,
              evidence_gate: bool = True) -> dict:
    """evidence_gate=True（默认，2026-10-18 D1 修复）时：
    - 应用 normalize_evidence_grade，把 synthetic/unverified 从 L1-L3 拆出去
    - synthetic_validation 归 S 类（低权重 0.5），unverified_no_publication 降 L3
    - 保证"论文声称的 L1 数"与运行时推荐里的 L1 数一致
    evidence_gate=False 时走旧行为（保留 DB 原始 evidence_level），
    仅供回归对比与历史基线。
    """
    cases = cases or load_cases()
    if evidence_gate:
        attach_normalized_grade(cases)

    # 弱项规范通路集合 + 原始键（用于展示）
    weak_canon: set[str] = set()
    weak_display: list[str] = []
    for k, v in (profile.pathway_scores or {}).items():
        if v < 0.5:
            weak_canon.add(canon(k))
            weak_display.append(k)
    # 弱项轴集合：直接给的轴 + 由弱项通路反查的轴
    weak_axes: set[str] = {a.upper() for a in (profile.weak_axes or set())}
    for c in weak_canon:
        ax = canon_to_axis(c)
        if ax:
            weak_axes.add(ax)

    # v0.4：代谢-炎症轴（体检指标代理，PhenoAge 借鉴）。
    # 轴分偏低 → 映射到 F(正邪-炎症)/A(气化-自噬) 参与个性化匹配。
    # S0-2（2026-10-12）：bioage_block 计算必须早于 axis_scores 打分——H 轴（先天-肾精）
    # 打分器需要 bioage_delta 作为主输入。此前 score_all_axes 引用 bioage_block 时其尚未赋值，
    # 触发 UnboundLocalError 被静默 except 吞掉；本次改造同时暴露并修复该隐藏缺陷。
    bioage_block: dict | None = None
    has_bioage = False
    _bioage_axes_added: set[str] = set()  # 记录 bioage 对 weak_axes 的贡献，供 has_gene 判定排除
    bm = {
        k: v for k, v in (profile.biomarkers or {}).items()
        if k in _BIOAGE_FIELDS and v is not None
    }
    if bm and profile.chrono_age is not None:
        try:
            engine = BioAgeEngine()
            ba = engine.assess(profile.chrono_age, is_male=profile.is_male, **bm)
            has_bioage = True
            axis_weak = ba.axis_score < BIOAGE_WEAK_THRESHOLD
            if axis_weak:
                weak_axes |= BIOAGE_AXIS_MAP
                _bioage_axes_added = set(BIOAGE_AXIS_MAP)
            bioage_block = {
                "axis_key": AXIS_KEY,
                "axis_label": AXIS_LABEL,
                "chrono_age": ba.chrono_age,
                "bio_age": ba.bio_age,
                "delta": ba.delta,
                "axis_score": ba.axis_score,
                "axis_weak": axis_weak,
                "band": engine.delta_band(ba.delta),
                "mapped_axes": sorted(BIOAGE_AXIS_MAP),
                "not_clinical": ba.not_clinical,
                "method": ba.method,
                "markers": [asdict(m) for m in ba.markers],
            }
        except Exception as _e:  # noqa: BLE001
            # bioage 引擎失败时 fail-loud：至少留一条 warning，便于定位降级。
            try:
                from loguru import logger as _logger
                _logger.warning("fusion_engine: BioAgeEngine.assess failed: {!r}", _e)
            except Exception:
                import logging as _logging
                _logging.getLogger(__name__).warning(
                    "fusion_engine: BioAgeEngine.assess failed: %r", _e
                )
            bioage_block = None
            has_bioage = False

    # 供 H 轴打分器使用：优先 profile.bioage_delta（显式传入），否则回落 bioage_block.delta
    _bioage_delta_for_axis = (
        profile.bioage_delta if profile.bioage_delta is not None
        else (bioage_block.get("delta") if bioage_block else None)
    )

    # P0-1：八轴真实打分（缺数据轴标 unmeasured）。measured 且低于阈值的轴并入弱项集合，
    # 使融合引擎真正"算"出弱项，而非只靠调用方传入。
    # M06 P0-2（2026-10-14）：单轴打分失败不再静默吞掉，而是记录为结构化错误
    # 并写入响应体 `axis_scoring_errors`，前端/API/日志三者可见。
    axis_scores_block: dict = {}
    measured_weak_axes: set[str] = set()
    axis_scoring_errors: list[dict] = []
    if _HAS_AXIS_SCORERS:
        try:
            if score_all_axes_report is not None:
                # M06 P0-2：带错误报告的变体——单轴崩溃不抛，而是结构化返回
                _scores, axis_scoring_errors = score_all_axes_report(
                    biomarkers=profile.biomarkers,
                    wearable=profile.wearable,
                    symptoms=profile.symptoms,
                    bioage_delta=_bioage_delta_for_axis,
                    is_male=profile.is_male,
                )
                if axis_scoring_errors:
                    _log_axis_scoring_errors(axis_scoring_errors)
            else:
                _scores = score_all_axes(
                    biomarkers=profile.biomarkers,
                    wearable=profile.wearable,
                    symptoms=profile.symptoms,
                    bioage_delta=_bioage_delta_for_axis,
                    is_male=profile.is_male,
                )
            # S0-2：只输出 measured 的轴——无数据轴不再污染 axis_scores 结构，
            # 与 test_no_data_still_demo_banner 的 `axis_scores == {}` 断言一致。
            _all_scores_dict = axis_scores_to_dict(_scores)
            axis_scores_block = {
                ax: d for ax, d in _all_scores_dict.items()
                if d.get("measured")
            }
            # 把代谢-炎症轴（体检指标代理）也纳入 axis_scores 视图，供前端/API 统一消费。
            if bioage_block is not None:
                axis_scores_block[AXIS_KEY] = {
                    "axis": AXIS_KEY,
                    "label": AXIS_LABEL,
                    "score": bioage_block["axis_score"],
                    "measured": True,
                    "status": "measured_risk" if bioage_block["axis_weak"] else "measured_normal",
                    "sources": ["bioage_proxy"],
                    "note": "非临床诊断，仅生活方式参考",
                }
            for ax, sc in _scores.items():
                if sc.measured and sc.score < BIOAGE_WEAK_THRESHOLD:
                    measured_weak_axes.add(ax)
        except Exception as _e:  # noqa: BLE001
            # M06 P0-2：fail-loud —— 原实现静默吞异常导致八轴可测量命题失效。
            # 现在记 ERROR 级日志，并把结构化错误写进响应体，前端可显式提示。
            _axis_scoring_err = {
                "error_type": type(_e).__name__,
                "error": str(_e),
                "input_summary": {
                    "biomarkers": profile.biomarkers,
                    "wearable_keys": list((profile.wearable or {}).keys()) if profile.wearable else [],
                    "symptoms_count": len(profile.symptoms) if profile.symptoms else 0,
                    "bioage_delta": _bioage_delta_for_axis,
                    "is_male": profile.is_male,
                },
            }
            axis_scoring_errors.append(_axis_scoring_err)
            _log_axis_scoring_errors(axis_scoring_errors)
            axis_scores_block = {}
    weak_axes |= measured_weak_axes

    # has_gene 仅由真实基因/组学来源判定。
    # S0-3（2026-10-12）：明确排除 bioage（代谢-炎症代理轴）与体检-可穿戴
    # 驱动的 measured_weak_axes 对 has_gene 的污染，保证"体检指标驱动的
    # 个性化"不会被误报为"基因/组学个性化"——即 test_bioage_does_not_pollute_has_gene
    # 的核心断言。
    # P0-1（2026-10-23）：进一步收紧——基因来源仅限 (a) 通路得分 <0.5 的通路
    # (weak_canon)、(b) 调用方显式标注为基因来源的 gene_axes。profile.weak_axes
    # 不再参与 has_gene 判定：它在上游（healthlens_agent.flow / team 的 Planner）
    # 由关键词/用户输入推断而来，属"轴假设"而非"基因证据"。此前 has_gene 会被
    # 关键词推断出的轴污染，导致 (i) banner 不显示"未提供基因数据"的免责、
    # (ii) 推荐条目的 gene_relevance 冒充"基因交集"。这一改动的验收断言见
    # tests/core/test_fusion_engine_honesty.py::test_keyword_axes_do_not_claim_gene。
    _gene_source_weak = weak_canon | set(profile.gene_axes or ())
    has_gene = bool(_gene_source_weak)
    # 轴假设（关键词/Planner 推断的弱轴，未附基因/组学证据）：单独暴露给前端，
    # 让 UI 能如实呈现"这些轴是基于症状关键词推断，非基因证据"。
    has_axis_hypothesis = bool(
        set(profile.weak_axes or ()) - _bioage_axes_added - measured_weak_axes
        - set(profile.gene_axes or ())
    )

    recs: list[Recommendation] = []
    rec_gene_sources: list[bool] = []  # 与 recs 平行，标记每条推荐的 gene_source
    for c in cases:
        case_canon = _pathway_tokens(c)
        case_axes = _axes(c)
        # 交集：① 规范通路命中；② 弱项轴字母命中（双保险，修复原字面不匹配）
        hit_path = case_canon & weak_canon
        hit_axis = case_axes & weak_axes
        overlap = len(hit_path) + len(hit_axis)
        # S7 口径修复：优先用归一后的等级（把 synthetic 从 L1 拆出来）
        grade = c.get("_evidence_grade_normalized") or c.get("evidence_level", "L3")
        ew = EVIDENCE_WEIGHT.get(grade, 1)

        if overlap > 0:
            mode = "personalized"
            score = overlap * ew
        elif include_general:
            mode = "general"
            score = ew * 0.3  # 通用建议权重低
        else:
            continue

        # 禁忌排除
        contra = _contra_hit(c, profile.contraindications)
        if contra:
            continue

        # P0-1（2026-10-23）：gene_source 显式标注——True 仅当这条推荐的匹配
        # 通路/轴确实来自 gene_axes 或 pathway_scores 通路反查。若匹配纯粹来自
        # profile.weak_axes（Planner 关键词推断），gene_source=False，前端应把
        # gene_relevance 显示为"轴/通路匹配"而非"基因交集"，避免语义错位。
        rec_gene_source = bool(hit_path) or bool(hit_axis & _gene_source_weak)
        recs.append(Recommendation(
            case_id=c.get("id", c.get("case_id", "")),
            targeted_pathway="; ".join(_AXIS_LABEL.get(a, a) for a in sorted(case_axes)),
            tcm_source=c.get("tcm_source", c.get("tcm_concept", "")),
            gene_relevance=(
                "交集弱项: " + ", ".join(sorted(hit_path)) +
                (("; 轴 " + ",".join(sorted(hit_axis))) if hit_axis and hit_path else (",".join(sorted(hit_axis)) if hit_axis else ""))
            ) if overlap else "无基因交集→通用建议",
            evidence_level=grade,
            contraindication=(
                c.get("gene_link", "").split("；")[-1]
                if ("慎用" in c.get("gene_link", "") or "禁用" in c.get("gene_link", "")) else "无特别禁忌"
            ),
            monitor_markers="; ".join(m.get("marker", "") for m in c.get("primary_outcomes", [])[:3]),
            prescription=c.get("intervention", ""),
            mode=mode, score=score,
        ))
        rec_gene_sources.append(rec_gene_source)

    recs.sort(key=lambda r: r.score, reverse=True)
    recs = recs[:top_k]
    rec_gene_sources = rec_gene_sources[:top_k]

    rec_dicts = [asdict(r) for r in recs]

    # P0-1：把 gene_source 显式挂回每条推荐 dict，前端据此区分
    # 「基因/组学个性化」与「关键词推断的轴匹配」，避免语义错位。
    for r, gs in zip(rec_dicts, rec_gene_sources):
        r["gene_source"] = bool(gs)
        # 保留原有 gene_relevance 文案供调试；前端渲染时应先看 gene_source。
        if not gs and r.get("gene_relevance", "").startswith("交集弱项"):
            r["gene_relevance_display"] = r["gene_relevance"].replace(
                "交集弱项", "匹配弱项"
            )
        else:
            r["gene_relevance_display"] = r.get("gene_relevance", "")

    # 证据链可视化：把每条推荐挂上完整证据来源（来源/机制/设计/人群/结局/等级）
    case_by_id = {c.get("id", c.get("case_id")): c for c in cases}
    for r in rec_dicts:
        r["evidence_detail"] = evidence_detail(case_by_id.get(r.get("case_id")))
        # A1 证据等级单一权威来源：正文 evidence_detail 跟随顶层 evidence_level，
        # 消除同一推荐"顶层等级 vs 正文等级"自相矛盾（如顶层 L3 / 正文 L1）。
        _ed = r.get("evidence_detail")
        if isinstance(_ed, dict) and isinstance(r.get("evidence_level"), str):
            _ed["evidence_level"] = r["evidence_level"]
        # A3 证据可追溯性：DOI 缺失或未验证 → 标记"证据待复核"（供 UI 标注）。
        _cid = r.get("case_id")
        _cc = case_by_id.get(_cid)
        if isinstance(_cc, dict):
            _doi = _cc.get("doi")
            _ver = _cc.get("doi_verified", False)
            r["evidence_review_pending"] = bool(not _doi or not _ver)
        else:
            r["evidence_review_pending"] = False

    # LLM 增强（USE_LLM=1 时启用，失败静默回退）
    user_context = "; ".join((profile.pathway_scores or {}).keys())
    rec_dicts = _llm_enhance(rec_dicts, user_context)

    # is_demo 三态：基因/组学 与 体检指标 两条个性化来源分别标注。
    # P0-1（2026-10-23）：轴假设（关键词推断）不算基因证据，只要没有真实
    # 基因/组学输入就必须在 banner 里明说，避免用户以为拿到了"基因定制"。
    banner = None
    if not has_gene and not has_bioage:
        banner = "is_demo：未提供基因/组学数据，以下为「通用健康建议」示例，非为你定制。"
    elif not has_gene and has_bioage:
        banner = (
            "未提供基因/组学数据；已按体检指标（代谢-炎症轴）做个性化匹配，"
            "属生活方式参考，非基因定制、非临床结论。"
        )
    elif any(r["mode"] == "general" for r in rec_dicts):
        banner = "部分条目无基因交集，标记为通用建议；个性化条目已标 personalized。"

    return {
        "banner": banner,
        "has_gene": has_gene,
        "has_bioage": has_bioage,
        "has_axis_hypothesis": has_axis_hypothesis,
        "weak_pathways": sorted(weak_display),
        "weak_axes": sorted(weak_axes),
        "axis_bridges": axis_bridges_for(weak_axes),
        "axis_scores": axis_scores_block,
        # M06 P0-2：单轴打分失败必须可见（前端可据此提示"部分轴打分失败"）
        "axis_scoring_errors": axis_scoring_errors,
        "axis_scoring_ok": len(axis_scoring_errors) == 0,
        "axis_measured_weak": sorted(measured_weak_axes),
        "bioage": bioage_block,
        "recommendations": rec_dicts,
        "llm_enabled": os.environ.get("USE_LLM", "0"),
    }


def get_case_by_id(case_id: str, path: str = DB_PATH) -> dict | None:
    """按 case_id 取完整案例证据记录（供证据链可视化用）。"""
    for c in load_cases(path):
        if c.get("id") == case_id:
            return c
    return None


def evidence_detail(case: dict | None) -> dict | None:
    """从案例记录抽取「证据链」字段，供前端点推荐弹出证据卡。

    纯 wellness 定位：仅展示古籍经验 + 现代稳态生物学证据（来源/机制/设计/
    人群/主要结局/证据等级），不添加任何医疗诊断或治疗结论。
    """
    if not case:
        return None
    src = case.get("source") or {}
    outcomes = case.get("primary_outcomes") or []
    return {
        "case_id": case.get("id"),
        "intervention": case.get("intervention"),
        "tcm_concept": case.get("tcm_concept"),
        "mechanism": case.get("mechanism"),
        "design": case.get("design"),
        "population": case.get("population"),
        "effect_size": case.get("effect_size"),
        "evidence_level": case.get("evidence_level"),
        "fusion_note": case.get("fusion_note"),
        "source": {
            "journal": src.get("journal") if isinstance(src, dict) else None,
            "year": src.get("year") if isinstance(src, dict) else None,
            "doi": src.get("doi") if isinstance(src, dict) else None,
        },
        "primary_outcomes": [
            {
                "marker": o.get("marker"),
                "change": o.get("change"),
                "note": o.get("note"),
            }
            for o in outcomes[:5]
        ],
    }


def disclaimer() -> str:
    """去医疗化免责（产品层统一注入）。"""
    return (
        "【免责声明】HealthLens 提供基于古籍经验与现代稳态生物学证据的养生/修复参考，"
        "不构成医疗诊断、处方或治疗建议。个体差异显著，涉及疾病、用药、孕期及特殊体质请遵医嘱。"
        "基因相关建议仅基于通路级群体证据，禁单 SNP 决定个人方案。"
    )


if __name__ == "__main__":
    print("HealthLens fusion_engine v0.6 — 个性化融合引擎（+ LLM 增强 + 代谢-炎症轴 + 轴间桥接）")
    print("载入案例库:", len(load_cases()), "条 | 映射通路:", len(_CANON_TO_AXIS), "条")
    print("LLM:", "已启用" if os.environ.get("USE_LLM", "").lower() in ("1", "true") else "规则模式（USE_LLM=1 开启）")
    print(f"代谢-炎症轴: {AXIS_LABEL}（{AXIS_KEY}）→ 落点轴 {sorted(BIOAGE_AXIS_MAP)}，弱轴阈值 {BIOAGE_WEAK_THRESHOLD}")
    print("轴间桥接网络:", len(AXIS_BRIDGES), "条 | 头条 A→F 焦亡抑制:",
          any(b["from"] == "A" and b["to"] == "F" for b in AXIS_BRIDGES))
