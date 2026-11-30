"""ThumbTitle AI backend.

Ek hi endpoint: POST /v1/generate
Flutter app (lib/services/gemini_service.dart) yahi call karta hai.

Request body (JSON) — app `type` bhejta hai; `mode` bhi alias ke roop mein
accept kiya jata hai:
    {
      "type": "titles" | "description" | "thumbnail",   # ya "mode"
      "topic": "video ka topic",                        # required
      "language": "Hindi" | "Hinglish" | "English",     # default Hinglish
      "tone": "Shocking" | "Emotional" | "Funny" | "Curiosity",
      "category": "Family Drama",                       # optional
      "platform": "YouTube" | "Facebook" | "Shorts/Reels",
      "photo_ref": "user ki photo ka reference",        # optional, abhi stub
      "user_id": "app user id"                          # optional, limit ke liye
    }

Response shapes (app ke GeminiService ki expectation ke hisaab se):
    titles      -> {"titles": ["...", ...]}                       # 10 strings
    description -> {"description": "...", "hashtags": [...], "tags": [...]}
    thumbnail   -> {"thumbnails": [<image string>, x3],
                    "thumbnail_texts": ["...", "...", "..."],
                    "image_prompt": "..."}
                   Default (free model): thumbnails = 3 Pollinations URLs.
                   THUMBNAIL_IMAGE_SOURCE=gemini ho to Nano Banana Pro ki
                   "data:image/png;base64,..." strings (billing wala path).

Run:  GEMINI_API_KEY=<key> uvicorn app:app --host 0.0.0.0 --port 8000
"""

import json
import os
import random
import re
from datetime import date
from typing import Optional

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

import free_image_client
import gemini_client
import prompts

FREE_DAILY_LIMIT = 3

# Thumbnail image ka source (env var THUMBNAIL_IMAGE_SOURCE):
#   "free"   (default) — Pollinations free model; backend 3 image URLs
#            lautata hai, koi billing nahi. Trade-off: watermark rahega,
#            faces lock nahi honge, per-IP rate limit hai.
#   "gemini" — Nano Banana Pro (gemini_client); data URI strings laut-te
#            hain. Iske liye Google project par billing ON hona chahiye,
#            warna image quota 0 hai aur Gemini call 429 degi.
# Billing enable hone ke baad sirf ye env var badalna hai, code nahi.
THUMBNAIL_IMAGE_SOURCE = os.environ.get("THUMBNAIL_IMAGE_SOURCE", "free").strip().lower()

app = FastAPI(title="ThumbTitle AI Backend", version="0.1.0")

# ---------------------------------------------------------------------------
# Daily free-limit STUB.
# Ye sirf in-memory dict hai — server restart hote hi reset ho jata hai aur
# multiple server instances ke beech share nahi hota. Production mein iski
# jagah asal database (aur login ke saath juda user account) lagega.
# Key: (user_key, date) -> aaj ke successful generations ki ginti.
# ---------------------------------------------------------------------------
_usage: dict[tuple[str, str], int] = {}


def _user_key(req: "GenerateRequest", request: Request) -> str:
    if req.user_id:
        return f"user:{req.user_id}"
    client_host = request.client.host if request.client else "unknown"
    return f"ip:{client_host}"


def _limit_reached(key: str) -> bool:
    return _usage.get((key, date.today().isoformat()), 0) >= FREE_DAILY_LIMIT


def _record_use(key: str) -> None:
    today = date.today().isoformat()
    _usage[(key, today)] = _usage.get((key, today), 0) + 1


class GenerateRequest(BaseModel):
    # App "type" bhejta hai; "mode" alias hai taaki dono chal jayein.
    type: Optional[str] = None
    mode: Optional[str] = None
    topic: str = Field(..., min_length=1)
    language: str = "Hinglish"
    tone: str = "Curiosity"
    category: Optional[str] = None
    platform: str = "YouTube"
    photo_ref: Optional[str] = None  # abhi sirf accept hota hai, use V2 mein
    user_id: Optional[str] = None

    @property
    def kind(self) -> str:
        return (self.type or self.mode or "").strip().lower()


def _parse_json_list(text: str) -> list:
    """Model ke jawab se JSON list nikalo; na mile to lines ko list banao."""
    cleaned = re.sub(r"```(?:json)?|```", "", text).strip()
    try:
        data = json.loads(cleaned)
        if isinstance(data, list):
            return [str(item) for item in data]
    except json.JSONDecodeError:
        pass
    lines = [ln.strip(" -\t0123456789.") for ln in cleaned.splitlines() if ln.strip()]
    return lines


def _parse_json_object(text: str) -> dict:
    cleaned = re.sub(r"```(?:json)?|```", "", text).strip()
    try:
        data = json.loads(cleaned)
        if isinstance(data, dict):
            return data
    except json.JSONDecodeError:
        pass
    return {"description": cleaned, "hashtags": [], "tags": []}


@app.get("/health")
async def health():
    return {"ok": True, "service": "thumbtitle-ai-backend"}


@app.post("/v1/generate")
async def generate(req: GenerateRequest, request: Request):
    kind = req.kind
    if kind not in ("titles", "description", "thumbnail"):
        return JSONResponse(
            status_code=400,
            content={"detail": "type/mode must be titles, description or thumbnail"},
        )

    key = _user_key(req, request)
    if _limit_reached(key):
        return JSONResponse(
            status_code=429,
            content={
                "detail": (
                    f"Free daily limit khatm ({FREE_DAILY_LIMIT}/day). "
                    "Kal phir try karo ya Premium lo."
                )
            },
        )

    try:
        if kind == "titles":
            raw = await gemini_client.generate_text(
                prompts.titles_prompt(req.topic, req.language, req.tone, req.category)
            )
            result = {"titles": _parse_json_list(raw)[:10]}

        elif kind == "description":
            raw = await gemini_client.generate_text(
                prompts.description_prompt(req.topic, req.language, req.category)
            )
            parsed = _parse_json_object(raw)
            result = {
                # App abhi sirf "description" string padhta hai — hashtags
                # usi ke aakhir mein jod diye hain taaki app mein dikhein.
                "description": str(parsed.get("description", "")).strip(),
                "hashtags": [str(h) for h in parsed.get("hashtags", [])],
                "tags": [str(t) for t in parsed.get("tags", [])],
            }
            if result["hashtags"]:
                result["description"] = (
                    result["description"] + "\n\n" + " ".join(result["hashtags"])
                ).strip()

        else:  # thumbnail
            base_prompt = prompts.thumbnail_image_prompt(
                req.topic, req.platform, req.category, variant=0
            )
            if THUMBNAIL_IMAGE_SOURCE == "gemini":
                # Nano Banana Pro path (billing chahiye) — code rakha hai,
                # default mein band hai.
                thumbnails = []
                for variant in range(3):
                    image_prompt = prompts.thumbnail_image_prompt(
                        req.topic, req.platform, req.category, variant=variant
                    )
                    b64 = await gemini_client.generate_image_base64(image_prompt)
                    thumbnails.append(gemini_client.image_data_uri(b64))
            else:
                # Free model (Pollinations): server image download NAHI
                # karta — 3 URLs banata hai; image app ke load karne par
                # banti hai. Har variant ka alag prompt + alag seed, taaki
                # teeno designs alag aayein.
                width, height = free_image_client.size_for_platform(req.platform)
                base_seed = random.randint(1, 999_999)
                thumbnails = [
                    free_image_client.build_image_url(
                        prompts.thumbnail_image_prompt(
                            req.topic, req.platform, req.category, variant=variant
                        ),
                        width=width,
                        height=height,
                        seed=base_seed + variant,
                    )
                    for variant in range(3)
                ]
            # Thumbnail texts sirf sujhav hain — inke liye hone wali Gemini
            # text call fail ho (503/timeout) to poora thumbnail result
            # rokna galat hoga, khaas karke free model par jahan images
            # Gemini par nirbhar hi nahi hain. Isliye texts fail hone par
            # khaali list dekar images bhej dete hain.
            try:
                raw_texts = await gemini_client.generate_text(
                    prompts.thumbnail_texts_prompt(req.topic, req.language, req.tone)
                )
                thumbnail_texts = _parse_json_list(raw_texts)[:3]
            except gemini_client.GeminiError:
                thumbnail_texts = []
            result = {
                "thumbnails": thumbnails,
                "thumbnail_texts": thumbnail_texts,
                "image_prompt": base_prompt,
            }

    except gemini_client.GeminiError as exc:
        return JSONResponse(status_code=502, content={"detail": str(exc)})

    _record_use(key)
    return result
