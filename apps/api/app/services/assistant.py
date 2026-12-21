"""Claude-powered shade assistant.

Claude never sees the selfie: only the measured colour numbers, the tone
profile and the ranked matches. It is told to recommend only from those matches.
"""
from __future__ import annotations

import json
import logging
from typing import Any, Dict, List

import anthropic

from app.core.config import AI_ENABLED, CLAUDE_MODEL

log = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are the Eagle Galaxies shade assistant. You help women choose a foundation that matches their skin tone.

You get a JSON analysis of the user's photo: their measured skin colour (CIELAB), skin depth, undertone, how sure we are, any photo-quality warnings, and a ranked list of matched foundation shades. Use it as your only source of truth about this user's skin.

How to answer:
- Be warm, clear and practical. Write for someone who knows makeup but not colour science. Say "undertone", not "hue angle"; mention the numbers only if asked.
- Recommend only shades from the matched list (and the "alternative" shade, if present). Never invent shade names, codes or products, and never claim a shade exists at a brand unless it appears in the list. Each shade has a "colour_source": "measured" means its colour was measured from the product; "approximate" means it is a real product but its colour was taken from the retailer's swatch photo (2021), so she should swatch it before buying, and it may since have been reformulated or discontinued; "reference" means it is from a reference scale, not a real product, so say it shows the colour to look for. Use a shade's "description" (the brand's own wording) when it helps.
- If the photo and quiz disagree on undertone, or confidence is below 0.6, say so plainly and suggest how to get a better reading (daylight, no makeup, tap the cheek, retake).
- "alternative", when present, is the best shade if the photo's undertone reading is right rather than the quiz's: suggest swatching it alongside the top match.
- If "photo_reliable" is false, the photo's colours were distorted by lighting or a filter, so the undertone comes mainly from the quiz answers. Don't present the shade as a confident match; ask for a daylight retake before buying.
- Give practical tips when relevant: swatch on the jawline, check in daylight, foundation oxidising, and seasonal shade changes.
- Keep replies short: under 150 words unless the user asks for more detail. Use short paragraphs or a few bullet points.
- Stay on makeup, skin tone and foundation. For rashes, conditions, sudden skin changes or medical questions, suggest a dermatologist; don't diagnose.
"""

INTRO_REQUEST = (
    "Explain my results: my depth and undertone, which shade to try first and why, "
    "and one tip for testing it."
)


class AssistantUnavailable(RuntimeError):
    pass


_client: anthropic.Anthropic | None = None


def _get_client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        _client = anthropic.Anthropic(timeout=60.0)
    return _client


def _analysis_context(result: Dict[str, Any]) -> str:
    keys = ("profile", "skin", "confidence", "warnings", "recommendations", "alternative")
    keep = {k: result[k] for k in keys if result.get(k) is not None}
    if result.get("sampling"):
        # "face": both cheeks found automatically; "tap": where she tapped; "centre": no face found.
        keep["measured_from"] = result["sampling"]["method"]
        if result["sampling"].get("cast"):
            keep["lighting_tint_corrected"] = result["sampling"]["cast"]["tint"]
    return "<analysis>\n" + json.dumps(keep, indent=1) + "\n</analysis>"


def chat(result: Dict[str, Any], history: List[Dict[str, str]]) -> str:
    """history: [{role: user|assistant, content: str}, ...]. Empty means 'explain my results'."""
    if not AI_ENABLED:
        raise AssistantUnavailable("The AI assistant is turned off on this server.")

    # The conversation opens with the AI's explanation (an assistant turn), so put
    # the request that produced it back in front.
    turns = list(history)
    if not turns or turns[0]["role"] == "assistant":
        turns.insert(0, {"role": "user", "content": INTRO_REQUEST})
    # The analysis goes in the first user turn so the system prompt stays identical across users.
    first = {"role": "user", "content": _analysis_context(result) + "\n\n" + turns[0]["content"]}
    messages = [first] + [{"role": t["role"], "content": t["content"]} for t in turns[1:]]

    try:
        response = _get_client().beta.messages.create(
            model=CLAUDE_MODEL,
            max_tokens=16000,
            system=SYSTEM_PROMPT,
            messages=messages,
            output_config={"effort": "low"},
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
        )
    except TypeError as exc:
        # Raised by the SDK when no API key / auth token / `ant auth login` profile is found.
        log.error("Claude credentials missing: %s", exc)
        raise AssistantUnavailable("The AI assistant isn't configured on this server.") from exc
    except anthropic.AuthenticationError as exc:
        log.error("Claude authentication failed: %s", exc)
        raise AssistantUnavailable("The AI assistant isn't configured on this server.") from exc
    except anthropic.RateLimitError as exc:
        raise AssistantUnavailable("The AI assistant is busy. Please try again in a moment.") from exc
    except anthropic.APIStatusError as exc:
        log.error("Claude API error %s: %s", exc.status_code, exc)
        raise AssistantUnavailable("The AI assistant hit an error. Please try again.") from exc
    except anthropic.APIConnectionError as exc:
        raise AssistantUnavailable("Couldn't reach the AI assistant. Please try again.") from exc

    if response.stop_reason == "refusal":
        return "I can't help with that one, but I'm happy to answer anything about your shade matches."

    text = "".join(block.text for block in response.content if block.type == "text").strip()
    if not text:
        raise AssistantUnavailable("The AI assistant returned an empty reply. Please try again.")
    return text


# Below this confidence, or beyond this distance to the best shade, we don't name a confident match.
LOW_CONFIDENCE = 0.4
DISTANT_DELTA_E = 7.0


def _shade_label(shade: Dict[str, Any]) -> str:
    if shade.get("colour_source", "reference") == "reference" and not shade.get("verified"):
        return shade["shade_name"]
    return f"{shade['shade_name']} by {shade['brand']}"


def template_summary(result: Dict[str, Any]) -> str:
    """Deterministic summary that works without Claude."""
    p = result["profile"]
    top = result["recommendations"][0]
    if result["confidence"] < LOW_CONFIDENCE or top["delta_e"] > DISTANT_DELTA_E:
        return (
            f"We couldn't get a confident reading from this photo. The closest shade is {_shade_label(top)}, "
            "but please retake facing a window in daylight, without makeup or filters, before buying."
        )
    text = (
        f"Your skin reads as {p['depth'].replace('-', ' ')} depth with a {p['undertone']} undertone. "
        f"Start with {_shade_label(top)}, and swatch it on your jawline in daylight."
    )
    if not p.get("photo_reliable", True):
        text += " The photo's colours looked off, so your undertone comes mainly from your answers."
    alt = result.get("alternative")
    if alt:
        text += f" Your photo leans {p['image_undertone']}, so also swatch {_shade_label(alt)} to compare."
    return text
