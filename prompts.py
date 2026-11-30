"""Prompt builders for ThumbTitle AI.

Har builder ek ready-to-send prompt string deta hai. Thumbnail wali image
mein TEXT NAHI aayega — bada bold text app khud editor mein lagata hai,
taaki Hindi (Devanagari) akshar 100% saaf padhein.
"""

LANGUAGE_INSTRUCTIONS = {
    "hindi": "Pure Hindi mein, Devanagari script mein likho (जैसे: सास ने बहू को चोर क्यों कहा?).",
    "hinglish": "Hinglish mein likho — Hindi shabd Roman script mein (jaise: Saas Ne Bahu Ko Chor Kyu Kaha?).",
    "english": "Write in simple, catchy English.",
}

# Thumbnail image ke style variants — 3 alag designs ke liye.
THUMBNAIL_STYLE_VARIANTS = [
    "extreme close-up of expressive faces, strong shock and curiosity emotion",
    "dramatic wide scene with bold contrasting colours and a clear focal subject",
    "split-composition scene, tense confrontation mood, cinematic lighting",
]

_PLATFORM_FRAMING = {
    "youtube": "16:9 landscape composition, main subject big and readable even at small size",
    "facebook": "16:9 landscape composition, main subject big and readable even at small size",
    "shorts": "9:16 vertical composition, subject filling the frame",
    "reels": "9:16 vertical composition, subject filling the frame",
}


def _language_instruction(language: str) -> str:
    return LANGUAGE_INSTRUCTIONS.get(
        (language or "hinglish").strip().lower(),
        LANGUAGE_INSTRUCTIONS["hinglish"],
    )


def titles_prompt(topic: str, language: str, tone: str, category: str | None) -> str:
    category_line = f"Video category: {category}.\n" if category else ""
    return (
        "You are an expert in viral YouTube and Facebook video titles for Indian audiences.\n"
        f"Video topic: {topic}\n"
        f"{category_line}"
        f"Tone/style: {tone} (make titles match this tone).\n"
        f"Language rule: {_language_instruction(language)}\n"
        "Write exactly 10 titles. Har title short, curiosity paida karne wala, "
        "click karne par majboor karne wala ho. Numbers, sawal aur suspense ka "
        "istemaal karo, lekin jhoothe daave mat karo.\n"
        "Reply with ONLY a JSON array of 10 strings. No markdown, no numbering, "
        "no extra text."
    )


def description_prompt(topic: str, language: str, category: str | None) -> str:
    category_line = f"Video category: {category}.\n" if category else ""
    return (
        "You are an expert in YouTube and Facebook video descriptions for Indian audiences.\n"
        f"Video topic: {topic}\n"
        f"{category_line}"
        f"Language rule: {_language_instruction(language)}\n"
        "Ek engaging description likho (120-180 words): pehli 2 lines hook wali "
        "hon, phir video mein kya milega uska short summary, phir subscribe/follow "
        "ke liye ek line call-to-action.\n"
        "Saath mein 10-15 hashtags aur 10 tags (keywords) bhi do.\n"
        'Reply with ONLY a JSON object like '
        '{"description": "...", "hashtags": ["#tag1"], "tags": ["keyword1"]}. '
        "No markdown, no extra text."
    )


def thumbnail_image_prompt(topic: str, platform: str, category: str | None, variant: int = 0) -> str:
    framing = _PLATFORM_FRAMING.get(
        (platform or "youtube").strip().lower(),
        _PLATFORM_FRAMING["youtube"],
    )
    style = THUMBNAIL_STYLE_VARIANTS[variant % len(THUMBNAIL_STYLE_VARIANTS)]
    category_line = f" Category: {category}." if category else ""
    return (
        f"Ultra-realistic Indian live-action style thumbnail background scene "
        f"for a video about: {topic}.{category_line}\n"
        f"Style: {style}.\n"
        f"Framing: {framing}.\n"
        "Leave clean empty space on one side for big bold text that will be "
        "added later by the app.\n"
        "STRICT RULES: absolutely NO text, NO letters, NO words, NO numbers, "
        "NO watermark, NO logo anywhere in the image. No cartoon or anime look. "
        "Natural skin tones, no yellow tint."
    )


def thumbnail_texts_prompt(topic: str, language: str, tone: str) -> str:
    return (
        "You write the big bold text that goes ON YouTube/Facebook thumbnails "
        "for Indian audiences.\n"
        f"Video topic: {topic}\n"
        f"Tone/style: {tone}.\n"
        f"Language rule: {_language_instruction(language)}\n"
        "Give exactly 3 thumbnail text suggestions. Har suggestion sirf 2-4 "
        "shabd ki ho — bahut badi, bold aksharon mein padhne layak, curiosity "
        "ya shock wali (jaise: 'वो चोर नहीं थी!' ya 'Sach Samne Aaya!').\n"
        "Reply with ONLY a JSON array of 3 strings. No markdown, no extra text."
    )
