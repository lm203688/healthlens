"""推荐引擎证据完整性回归测试（A1/A2/A3）。

背景（2026-12-21 全面扫描 → A 组修复）：
- A1：顶层 evidence_level（经 _CANON_TO_AXIS→_AXIS_ORDER→GRADE_MAP 规范化）与正文
  evidence_detail.evidence_level（数据源 evidence_level 原值）可能自相矛盾
  （观测到 顶层 L3 / 正文 L1）。修复后正文等级跟随顶层。
- A2：CASE-024 在数据源重复（110 vs 112 KB 两副本），load_cases 不去重 →
  同一 case_id 在推荐中重复。已去重，本测试锁死"全库 case_id 唯一"。
- A3：无 DOI / DOI 未验证的案例缺少可信度门槛。修复后这类推荐带
  evidence_review_pending=True，UI 可标注"证据待复核"。

另外修复的根因：case_by_id 原本以 c.get("id") 为键，但 91/119 案例无 id 键
（用 case_id 字段），导致 rec.case_id 查不到 → 正文等级 None、A3 标记失效。
"""
from __future__ import annotations

from collections import Counter
from typing import Any

import pytest

from app.lib.fusion_engine import UserProfile, load_cases, recommend


@pytest.fixture(scope="module")
def cases() -> list[dict]:
    return load_cases()


def _profiles() -> list[tuple[str, UserProfile]]:
    """多组画像覆盖不同轴组合，提升 case_id 覆盖面。"""
    return [
        (
            "neutral",
            UserProfile(
                pathway_scores={}, weak_axes=[], gene_axes=[], contraindications=[],
                chrono_age=45, is_male=True, biomarkers={}, wearable={},
                symptoms=[], bioage_delta=0.0,
            ),
        ),
        (
            "autophagy-high",
            UserProfile(
                pathway_scores={"A": 0.95, "B": 0.2, "C": 0.1, "D": 0.1,
                                 "E": 0.1, "F": 0.1, "G": 0.1, "H": 0.1},
                weak_axes=["B"], gene_axes=[], contraindications=[],
                chrono_age=45, is_male=True, biomarkers={}, wearable={},
                symptoms=[], bioage_delta=2.0,
            ),
        ),
        (
            "gut-high",
            UserProfile(
                pathway_scores={"G": 0.9, "A": 0.1, "B": 0.1, "C": 0.1, "D": 0.1,
                                "E": 0.1, "F": 0.1, "H": 0.1},
                weak_axes=["D"], gene_axes=[], contraindications=[],
                chrono_age=40, is_male=False, biomarkers={}, wearable={},
                symptoms=[], bioage_delta=-1.0,
            ),
        ),
    ]


def _recommendations(profile: UserProfile, cases: list[dict]) -> list[dict[str, Any]]:
    res = recommend(profile, cases=cases, include_general=True,
                    top_k=119, evidence_gate=True)
    return res.get("recommendations") or res.get("data", {}).get("recommendations") or []


def _find_case(cases: list[dict], case_id: Any) -> dict | None:
    return next((c for c in cases
                 if (c.get("id") or c.get("case_id")) == case_id), None)


# ---------------------------------------------------------------------------
# A2：数据源 case_id 唯一（去重后锁死）
# ---------------------------------------------------------------------------
def test_case_ids_unique_in_db(cases: list[dict]) -> None:
    ids = [c.get("id") or c.get("case_id") for c in cases]
    dups = {k: v for k, v in Counter(ids).items() if v > 1}
    assert not dups, f"数据源存在重复 case_id: {dups}"


# ---------------------------------------------------------------------------
# A2：推荐中不出现重复 case_id（多画像 × 全量 top_k）
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("name,profile", _profiles(), ids=[p[0] for p in _profiles()])
def test_no_duplicate_recommendations(name: str, profile: UserProfile,
                                     cases: list[dict]) -> None:
    recs = _recommendations(profile, cases)
    dups = {k: v for k, v in Counter(r.get("case_id") for r in recs).items() if v > 1}
    assert not dups, f"画像 {name} 的推荐中 case_id 重复: {dups}"


# ---------------------------------------------------------------------------
# A1：顶层 evidence_level 与正文 evidence_detail.evidence_level 一致
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("name,profile", _profiles(), ids=[p[0] for p in _profiles()])
def test_evidence_level_consistent(name: str, profile: UserProfile,
                                  cases: list[dict]) -> None:
    conflicts = []
    for r in _recommendations(profile, cases):
        top = r.get("evidence_level")
        body = (r.get("evidence_detail") or {}).get("evidence_level")
        if top != body:
            conflicts.append((r.get("case_id"), top, body))
    assert not conflicts, f"画像 {name} 顶层/正文证据等级不一致: {conflicts}"


# ---------------------------------------------------------------------------
# A3：DOI 缺失或未验证的推荐必须带 evidence_review_pending=True
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("name,profile", _profiles(), ids=[p[0] for p in _profiles()])
def test_evidence_review_pending_flag(name: str, profile: UserProfile,
                                      cases: list[dict]) -> None:
    mismatches = []
    for r in _recommendations(profile, cases):
        cc = _find_case(cases, r.get("case_id"))
        if not isinstance(cc, dict):
            continue
        doi = cc.get("doi")
        verified = cc.get("doi_verified", False)
        expected = bool(not doi or not verified)
        if bool(r.get("evidence_review_pending")) != expected:
            mismatches.append((r.get("case_id"), str(doi)[:20], verified,
                               r.get("evidence_review_pending"), expected))
    assert not mismatches, f"画像 {name} evidence_review_pending 标记错位: {mismatches}"


# ---------------------------------------------------------------------------
# A3：全库无验证 DOI 的推荐比例不高于数据源无验证 DOI 案例比例（可信度门槛未被绕过）
# ---------------------------------------------------------------------------
def test_no_verified_doi_flagged(cases: list[dict]) -> None:
    """数据源中无 DOI 或 DOI 未验证的案例，在推荐出现时必须被标记。"""
    profile = _profiles()[0][1]
    recs = _recommendations(profile, cases)
    flagged = 0
    total = 0
    for r in recs:
        cc = _find_case(cases, r.get("case_id"))
        if not isinstance(cc, dict):
            continue
        doi = cc.get("doi")
        verified = cc.get("doi_verified", False)
        if not doi or not verified:
            total += 1
            if r.get("evidence_review_pending"):
                flagged += 1
    assert flagged == total, f"无验证 DOI 推荐应全部标记: 标记 {flagged}/{total}"