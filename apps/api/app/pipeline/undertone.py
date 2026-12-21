"""Depth + undertone classification from the measured skin colour and the questionnaire.

Thresholds are heuristics from the skin-colour literature (ITA bands from
Chardon et al. 1991; hue-angle ranges typical of measured facial skin) and
should be recalibrated once labelled data exists (see ml/).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional

from app.pipeline.color import chroma, hue_angle, ita_degrees

UNDERTONES = ("cool", "neutral", "warm", "olive")

# (min ITA, label), checked from lightest to deepest.
_DEPTH_BANDS = [
    (55, "fair"),
    (41, "light"),
    (28, "light-medium"),
    (10, "medium"),
    (-30, "tan"),
    (-90, "deep"),
]
_DEPTH_LEVEL = {label: i + 1 for i, (_, label) in enumerate(_DEPTH_BANDS)}


@dataclass
class ToneProfile:
    ita: float
    hue: float
    chroma: float
    depth: str
    depth_level: int  # 1 (fair) .. 6 (deep)
    undertone: str
    undertone_scores: Dict[str, float]
    image_undertone: str
    questionnaire_undertone: Optional[str]
    agreement: bool
    photo_reliable: bool  # False when lighting or a filter distorted the colours


def classify_depth(L: float, b: float) -> tuple[str, float]:
    ita = ita_degrees(L, b)
    for threshold, label in _DEPTH_BANDS:
        if ita > threshold:
            return label, ita
    return "deep", ita


def _image_undertone_scores(a: float, b: float) -> Dict[str, float]:
    h = hue_angle(a, b)
    scores = {u: 0.0 for u in UNDERTONES}
    # Redder (lower hue angle) skin reads cool; yellower reads warm.
    if h < 50:
        scores["cool"] += 1.0
    elif h < 58:
        scores["neutral"] += 1.0
        scores["cool" if h < 54 else "warm"] += 0.3
    else:
        scores["warm"] += 1.0
    # Olive: a muted, yellow-green cast (very high hue angle at modest chroma).
    if h >= 66 and chroma(a, b) < 26:
        scores["olive"] += 1.2
    return scores


def _questionnaire_scores(q: Optional[dict]) -> Dict[str, float]:
    scores = {u: 0.0 for u in UNDERTONES}
    if not q:
        return scores
    votes = {
        "vein_colour": {"blue": "cool", "purple": "cool", "green": "warm", "mixed": "neutral"},
        "jewellery": {"silver": "cool", "gold": "warm", "both": "neutral"},
        "sun_reaction": {"burns": "cool", "burns_then_tans": "neutral", "tans": "warm", "rarely_burns": "warm"},
    }
    for key, mapping in votes.items():
        answer = (q.get(key) or "").lower()
        if answer in mapping:
            scores[mapping[answer]] += 1.0
    if (q.get("skin_looks_greyish") or "").lower() == "yes":
        scores["olive"] += 1.5
    return scores


def _top(scores: Dict[str, float]) -> Optional[str]:
    best = max(scores, key=scores.get)
    return best if scores[best] > 0 else None


def build_profile(lab, questionnaire: Optional[dict] = None, image_reliability: float = 1.0) -> ToneProfile:
    """image_reliability: 0..1 from the skin sampler; lower means trust the quiz more."""
    L, a, b = lab
    depth, ita = classify_depth(L, b)
    img = _image_undertone_scores(a, b)
    quiz = _questionnaire_scores(questionnaire)

    answered = sum(1 for v in (questionnaire or {}).values() if v)
    # Camera colour is affected by lighting; lean more on the quiz the more of it is answered.
    quiz_weight = 0.0 if answered == 0 else min(0.5 + 0.1 * answered, 0.8)
    if answered:
        # A distorted photo hands its share of the vote to the quiz.
        quiz_weight = 1 - (1 - quiz_weight) * max(min(image_reliability, 1.0), 0.0)
    quiz_total = sum(quiz.values()) or 1.0
    combined = {
        u: (1 - quiz_weight) * img[u] + quiz_weight * (quiz[u] / quiz_total) * 2
        for u in UNDERTONES
    }

    image_u = _top(img) or "neutral"
    quiz_u = _top(quiz)
    return ToneProfile(
        ita=round(ita, 1),
        hue=round(hue_angle(a, b), 1),
        chroma=round(chroma(a, b), 1),
        depth=depth,
        depth_level=_DEPTH_LEVEL[depth],
        undertone=_top(combined) or "neutral",
        undertone_scores={k: round(v, 2) for k, v in combined.items()},
        image_undertone=image_u,
        questionnaire_undertone=quiz_u,
        agreement=quiz_u is None or quiz_u == image_u,
        photo_reliable=image_reliability >= 0.5,
    )
