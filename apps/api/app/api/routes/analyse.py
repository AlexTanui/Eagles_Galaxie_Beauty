from typing import Optional

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from pydantic import ValidationError

from app.core.config import MAX_UPLOAD_BYTES
from app.pipeline.color import lab_to_hex
from app.pipeline.matcher import COMPATIBLE, Match, match_confidence, rank_shades
from app.pipeline.skin import ImageQualityError, sample_skin
from app.pipeline.undertone import build_profile
from app.schemas.session import AnalyseResponse, Questionnaire
from app.services.assistant import template_summary
from app.utils import store

router = APIRouter(prefix="/analyse", tags=["analyse"])

ALLOWED_TYPES = {"image/jpeg", "image/png", "image/webp"}


def _shade_out(m: Match, rank: int) -> dict:
    return {
        "rank": rank,
        "brand": m.shade.brand,
        "product": m.shade.product,
        "shade_name": m.shade.shade_name,
        "shade_code": m.shade.shade_code,
        "undertone": m.shade.undertone,
        "hex": m.shade.hex,
        "delta_e": m.delta_e,
        "verified": m.shade.verified,
        "colour_source": m.shade.colour_source,
        "description": m.shade.description,
    }


@router.post("", response_model=AnalyseResponse)
async def analyse(
    image: UploadFile = File(..., description="Selfie in natural light, no makeup"),
    session_id: Optional[str] = Form(None),
    sample_x: Optional[float] = Form(None, ge=0, le=1, description="Tapped skin point, 0..1 from left"),
    sample_y: Optional[float] = Form(None, ge=0, le=1, description="Tapped skin point, 0..1 from top"),
    vein_colour: Optional[str] = Form(None),
    jewellery: Optional[str] = Form(None),
    sun_reaction: Optional[str] = Form(None),
    skin_looks_greyish: Optional[str] = Form(None),
):
    if session_id is None:
        session_id = store.create_session()
    elif not store.session_exists(session_id):
        raise HTTPException(status_code=404, detail="session_id not found")

    if image.content_type and image.content_type not in ALLOWED_TYPES:
        raise HTTPException(status_code=415, detail="Please upload a JPG, PNG or WebP photo.")
    data = await image.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="Photo is too large (max 10 MB).")

    try:
        quiz = Questionnaire(
            vein_colour=vein_colour or None,
            jewellery=jewellery or None,
            sun_reaction=sun_reaction or None,
            skin_looks_greyish=skin_looks_greyish or None,
        )
    except ValidationError as exc:
        raise HTTPException(status_code=422, detail=exc.errors()) from exc

    point = (sample_x, sample_y) if sample_x is not None and sample_y is not None else None
    try:
        # CPU-bound (decode + face detection): keep it off the event loop.
        sample = await run_in_threadpool(sample_skin, data, point)
    except ImageQualityError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    # The photo is not stored: only the derived colour numbers below are kept.
    del data

    profile = build_profile(sample.lab, quiz.model_dump(), sample.colour_reliability)
    matches = rank_shades(sample.lab, profile.undertone, limit=5)
    confidence = match_confidence(matches[0].delta_e, sample.quality_score, profile.agreement)

    warnings = list(sample.warnings)
    alternative = None
    # An unreliable photo already has its own warning, and its undertone isn't worth offering.
    if not profile.agreement and profile.photo_reliable:
        warnings.append(
            f"Your photo suggests a {profile.image_undertone} undertone but your answers suggest "
            f"{profile.questionnaire_undertone}. Try a retake in daylight to confirm."
        )
        if profile.image_undertone not in COMPATIBLE[profile.undertone]:
            alt = rank_shades(sample.lab, profile.image_undertone, limit=1)[0]
            if all(alt.shade != m.shade for m in matches):
                alternative = _shade_out(alt, rank=1)

    result = {
        "session_id": session_id,
        "confidence": confidence,
        "profile": {
            "depth": profile.depth,
            "depth_level": profile.depth_level,
            "undertone": profile.undertone,
            "image_undertone": profile.image_undertone,
            "questionnaire_undertone": profile.questionnaire_undertone,
            "agreement": profile.agreement,
            "photo_reliable": profile.photo_reliable,
            "ita": profile.ita,
            "hue": profile.hue,
            "chroma": profile.chroma,
        },
        "skin": {"lab": list(sample.lab), "hex": lab_to_hex(sample.lab)},
        "sampling": {
            "method": sample.method,
            "regions": [[round(v, 4) for v in r] for r in sample.regions],
            "cast": sample.cast,
        },
        "recommendations": [_shade_out(m, rank=i + 1) for i, m in enumerate(matches)],
        "alternative": alternative,
        "warnings": warnings,
    }
    result["summary"] = template_summary(result)

    store.save_result(session_id, result)
    return result
