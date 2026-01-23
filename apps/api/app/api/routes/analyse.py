from fastapi import APIRouter, HTTPException
from app.schemas.session import AnalyseRequest, AnalyseResponse, ShadeRecommendation
from app.utils.store import SESSIONS, RESULTS

router = APIRouter(prefix="/analyse", tags=["analyse"])

@router.post("", response_model=AnalyseResponse)
def analyse(req: AnalyseRequest):
    if req.session_id not in SESSIONS:
        raise HTTPException(status_code=404, detail="session_id not found")

    # ---- MVP STUB LOGIC ----
    # This will later call:
    # quality_gate -> segmentation -> LAB -> features -> rules -> shade mapping -> confidence
    # For now we return a deterministic placeholder response.
    recs = [
        ShadeRecommendation(brand="Fenty", shade_name="Pro Filt'r 310", shade_code="310", rank=1),
        ShadeRecommendation(brand="MAC", shade_name="NC42", shade_code="NC42", rank=2),
        ShadeRecommendation(brand="NARS", shade_name="Syracuse", shade_code="M1", rank=3),
    ]

    confidence = 0.85  # placeholder capped later
    explanation = "Demo result: pipeline stub running. Real colour science + ML will replace this output."

    payload = AnalyseResponse(
        session_id=req.session_id,
        confidence=confidence,
        recommendations=recs,
        explanation=explanation,
        debug={"image_ref": req.image_ref, "questionnaire": (req.questionnaire.model_dump() if req.questionnaire else None)}
    )

    RESULTS[req.session_id] = payload.model_dump()
    SESSIONS[req.session_id]["status"] = "ANALYSED"
    return payload
