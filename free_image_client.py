"""Free-model thumbnail client for the ThumbTitle AI backend.

Status: WIRED IN (2026-11-30 — Dharmesh ne free model chuna). app.py ka
thumbnail branch default roop se is module ke `build_image_url` se 3
Pollinations URLs banata hai (har variant ka alag prompt + alag seed) —
server image bytes download NAHI karta; image tab banti hai jab app URL
load karta hai. Gemini image path (Nano Banana Pro) app.py mein rakha
hai, lekin sirf THUMBNAIL_IMAGE_SOURCE=gemini par chalega (uske liye
Google project par billing chahiye). `generate_free_image_bytes`
server-side fetch / verification ke liye rakha hai; app.py use nahi
karta.

Provider: Pollinations Classic image API (image.pollinations.ai).
No API key / no signup needed for anonymous use. Verified 2026-11-30 by a
live call from this workspace on Dharmesh's real serial topic
("Savitri pointing toward Neha's room"): HTTP 200, JPEG returned in ~4s,
saved at ~/workspace/your_files/free-thumbnail-serial-test.jpg.

What the live test showed (honest trade-offs, not marketing):
- Realistic look IS possible — the test came back photographic, not the
  cartoon look of the earlier tiger demo. But the scene was wrong (one
  woman in a doorway, second figure blurred in the background) and the
  faces do NOT match the locked Savitri/Neha reference photos. Pollinations
  has no face-lock / reference-image mode on the free tier, so serial
  thumbnails will not keep the characters consistent.
- Watermark stays for anonymous calls: the returned image carries a
  "pollinations.ai" logo bottom-right even with nologo=true. The docs say
  nologo / watermark removal needs a registered account.
- Size: asked 1280x720, got 1024x576. Classic API caps the image area
  (docs: at most 768x768 in area, aspect kept), so full 1280x720 HD is not
  what comes back.
- Speed limit: free anonymous requests are one image at a time, at least
  45 seconds apart per IP (402 + Retry-After when over the limit). Three
  thumbnail variants therefore take ~2-3 minutes sequentially, not seconds.
  A registered free Seed account raises this to ~5s, per the docs.
- Prompts appear in Pollinations' public feed by default unless private
  is set; there is no uptime guarantee and limits can change.

Cost: free, no card. Nano Banana Pro stays the Premium path (needs billing
on Dharmesh's Google project; ~Rs 4-12 per image as already told to him).

Dhyaan dene wali baat (URL wale approach ki limit): URLs lautana fast
hai, lekin image asal mein tab banti hai jab app teeno URLs load karta
hai. Teeno ek saath load hongi to Pollinations ki per-IP free limit
(45s mein 1 image) ki wajah se kuch images 402 de sakti hain — app side
par retry / ek-ek karke load karna iska ilaaj hai (Flutter change,
abhi nahi kiya gaya).
"""

import urllib.parse

import httpx

_TIMEOUT_SECONDS = 120.0


class FreeImageError(RuntimeError):
    """Raised when the free image call fails; retry_after may be set."""

    def __init__(self, message: str, retry_after: int | None = None):
        super().__init__(message)
        self.retry_after = retry_after


async def generate_free_image_bytes(
    prompt: str,
    width: int = 1280,
    height: int = 720,
    seed: int | None = None,
    model: str = "flux",
    token: str | None = None,
) -> bytes:
    """Generate one thumbnail image via Pollinations Classic (free, no key).

    Returns raw JPEG bytes. Raises FreeImageError on rate-limit (HTTP 402
    over the free limit — honour retry_after before retrying), other HTTP
    errors, or a non-image response. `token` is optional: only pass a
    registered Pollinations token if Dharmesh creates one (it is what
    unlocks nologo / higher limits); never hardcode a token here.
    """
    params: dict[str, str | int] = {
        "width": width,
        "height": height,
        "model": model,
        "nologo": "true",  # anonymous: logo still appears; needs an account
        "safe": "true",
    }
    if seed is not None:
        params["seed"] = seed
    if token:
        params["token"] = token

    # The prompt goes in the URL path; httpx URL-encodes it when built this way.
    url = str(httpx.URL(f"https://image.pollinations.ai/prompt/{prompt}"))
    async with httpx.AsyncClient(timeout=_TIMEOUT_SECONDS, follow_redirects=True) as client:
        response = await client.get(url, params=params)
    if response.status_code == 402:
        retry_after = response.headers.get("Retry-After")
        raise FreeImageError(
            "Pollinations free limit hit (402): wait before the next image.",
            retry_after=int(retry_after) if retry_after and retry_after.isdigit() else None,
        )
    if response.status_code == 429:
        retry_after = response.headers.get("Retry-After")
        raise FreeImageError(
            "Pollinations rate-limited (429).",
            retry_after=int(retry_after) if retry_after and retry_after.isdigit() else None,
        )
    try:
        response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        raise FreeImageError(f"Pollinations HTTP {exc.response.status_code}") from exc
    content_type = response.headers.get("content-type", "")
    if "image" not in content_type or not response.content:
        raise FreeImageError(
            f"Pollinations returned no image (content-type: {content_type})."
        )
    return response.content


_IMAGE_BASE = "https://image.pollinations.ai/prompt"


def size_for_platform(platform: str | None) -> tuple[int, int]:
    """Platform ke hisaab se (width, height): Shorts/Reels 9:16, baaki 16:9."""
    if (platform or "").strip().lower() in ("shorts", "reels", "shorts/reels"):
        return 720, 1280
    return 1280, 720


def build_image_url(
    prompt: str,
    width: int = 1280,
    height: int = 720,
    seed: int | None = None,
    model: str = "flux",
) -> str:
    """Ek thumbnail ke liye Pollinations image URL banao (koi call nahi hoti).

    Image tab generate hoti hai jab koi is URL ko fetch karta hai (app ka
    image loader). Prompt URL path mein jaata hai, isliye pehle uske
    newlines/fazool spaces single space mein badle jate hain, phir poora
    prompt percent-encode hota hai.
    """
    clean_prompt = " ".join(prompt.split())
    encoded = urllib.parse.quote(clean_prompt, safe="")
    params: dict[str, str | int] = {
        "width": width,
        "height": height,
        "model": model,
        "nologo": "true",  # anonymous par logo phir bhi aata hai; account chahiye
        "safe": "true",
    }
    if seed is not None:
        params["seed"] = seed
    query = urllib.parse.urlencode(params)
    return f"{_IMAGE_BASE}/{encoded}?{query}"
