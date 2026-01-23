from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any

class SessionCreateResponse(BaseModel):
    session_id: str = Field(..., description="Unique session identifier")

class Questionnaire(BaseModel):
    vein_colour: Optional[str] = None
    jewellery: Optional[str] = None
    sun_reaction: Optional[str] = None

class AnalyseRequest(BaseModel):
    session_id: str
    # For MVP stub we accept an image URL or local path later; keep optional now
    image_ref: Optional[str] = Field(None, description="S3/R2 key or URL reference to selfie")
    questionnaire: Optional[Questionnaire] = None

class ShadeRecommendation(BaseModel):
    brand: str
    shade_name: str
    shade_code: Optional[str] = None
    rank: int

class AnalyseResponse(BaseModel):
    session_id: str
    confidence: float
    recommendations: List[ShadeRecommendation]
    explanation: str
    debug: Dict[str, Any] = {}
