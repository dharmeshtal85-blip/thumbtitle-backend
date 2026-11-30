"""Gemini API client for the ThumbTitle AI backend.

Security rule: the Gemini API key is read ONLY from the GEMINI_API_KEY
environment variable, at call time. It is never hardcoded, never stored in
this file, and never printed or logged.
"""

import asyncio
import base64
import os

import httpx

API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"
TEXT_MODEL = "gemini-3.5-flash"
IMAGE_MODEL = "gemini-3-pro-image"

_TIMEOUT_SECONDS = 120.0
_RETRY_BACKOFF_SECONDS = 2.0


class GeminiError(RuntimeError):
    """Raised when a Gemini call fails (after the single 503 retry)."""


def _api_key() -> str:
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        raise GeminiError(
            "GEMINI_API_KEY environment variable is not set on the server."
        )
    return key


async def _generate_content(model: str, payload: dict) -> dict:
    """POST one generateContent request; retry exactly once on HTTP 503."""
    url = f"{API_BASE}/{model}:generateContent"
    headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": _api_key(),
    }
    last_error: Exception | None = None
    for attempt in range(2):  # first try + one retry
        try:
            async with httpx.AsyncClient(timeout=_TIMEOUT_SECONDS) as client:
                response = await client.post(url, json=payload, headers=headers)
            if response.status_code == 503 and attempt == 0:
                await asyncio.sleep(_RETRY_BACKOFF_SECONDS)
                continue
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as exc:
            last_error = GeminiError(
                f"Gemini HTTP {exc.response.status_code}: {exc.response.text[:300]}"
            )
        except httpx.HTTPError as exc:
            last_error = GeminiError(f"Gemini request failed: {exc}")
        break
    raise last_error or GeminiError("Gemini call failed for an unknown reason.")


def _extract_text(data: dict) -> str:
    """Pull the text out of a generateContent response."""
    parts = data["candidates"][0]["content"]["parts"]
    return "".join(part.get("text", "") for part in parts).strip()


async def generate_text(prompt: str, model: str = TEXT_MODEL) -> str:
    """Generate plain text (titles / description) with the Flash text model."""
    payload = {"contents": [{"parts": [{"text": prompt}]}]}
    data = await _generate_content(model, payload)
    try:
        return _extract_text(data)
    except (KeyError, IndexError, TypeError) as exc:
        raise GeminiError(f"Unexpected Gemini text response shape: {exc}") from exc


async def generate_image_base64(prompt: str, model: str = IMAGE_MODEL) -> str:
    """Generate one image and return it as a base64 string (no data: prefix)."""
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"responseModalities": ["IMAGE"]},
    }
    data = await _generate_content(model, payload)
    try:
        parts = data["candidates"][0]["content"]["parts"]
        for part in parts:
            inline = part.get("inlineData") or part.get("inline_data") or {}
            if inline.get("data"):
                return inline["data"]
    except (KeyError, IndexError, TypeError) as exc:
        raise GeminiError(f"Unexpected Gemini image response shape: {exc}") from exc
    raise GeminiError("Gemini image response contained no image data.")


def image_data_uri(base64_data: str, mime_type: str = "image/png") -> str:
    """Wrap raw base64 image bytes as a data URI string.

    The Flutter app currently expects `thumbnails` to be a list of strings,
    so a data URI keeps the contract working without a file host. See the
    backend README for the production note (upload to storage, return URLs).
    """
    # Validate it really is base64 before handing it to the app.
    base64.b64decode(base64_data, validate=True)
    return f"data:{mime_type};base64,{base64_data}"
