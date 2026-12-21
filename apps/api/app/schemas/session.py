from typing import List, Literal, Optional

from pydantic import BaseModel, Field


class SessionCreateResponse(BaseModel):
    session_id: str = Field(..., description="Unique session identifier")


class Questionnaire(BaseModel):
    vein_colour: Optional[Literal["blue", "purple", "green", "mixed"]] = None
    jewellery: Optional[Literal["silver", "gold", "both"]] = None
    sun_reaction: Optional[Literal["burns", "burns_then_tans", "tans", "rarely_burns"]] = None
    skin_looks_greyish: Optional[Literal["yes", "no"]] = Field(
        None, description="Do warm AND cool foundations look a bit grey/ashy on you? (olive signal)"
    )


class ToneProfileOut(BaseModel):
    depth: str
    depth_level: int
    undertone: str
    image_undertone: str
    questionnaire_undertone: Optional[str]
    agreement: bool
    photo_reliable: bool = True  # False when lighting or a filter distorted the photo's colours
    ita: float
    hue: float
    chroma: float


class SkinColour(BaseModel):
    lab: List[float]
    hex: str


class Sampling(BaseModel):
    method: Literal["face", "tap", "centre"]
    # Measured areas as [x0, y0, x1, y1] fractions of the photo (after EXIF rotation).
    regions: List[List[float]]
    # Lighting cast found and corrected: tint (yellow/orange/blue/pink/green), strength,
    # corrected, reference ("eyes", "scene" or both). None when the photo looked neutral.
    cast: Optional[dict] = None


class ShadeRecommendation(BaseModel):
    rank: int
    brand: str
    product: str
    shade_name: str
    shade_code: Optional[str] = None
    undertone: str
    hex: str
    delta_e: float = Field(..., description="CIEDE2000 distance to your skin; under ~2 is a very close match")
    verified: bool
    # "measured", "approximate" (from retailer swatch images) or "reference" (not a real product)
    colour_source: Literal["measured", "approximate", "reference"] = "reference"
    description: Optional[str] = None  # the brand's own shade description


class AnalyseResponse(BaseModel):
    session_id: str
    confidence: float
    profile: ToneProfileOut
    skin: SkinColour
    sampling: Optional[Sampling] = None  # absent on results saved before face detection
    recommendations: List[ShadeRecommendation]
    # When photo and quiz disagree on undertone: the best shade if the photo is right.
    alternative: Optional[ShadeRecommendation] = None
    warnings: List[str]
    summary: str


class ChatTurn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(..., min_length=1, max_length=2000)


class ChatRequest(BaseModel):
    session_id: str
    messages: List[ChatTurn] = Field(default_factory=list, max_length=30)


class ChatResponse(BaseModel):
    reply: str
