# ThumbTitle AI — Backend

Chhota sa Python (FastAPI) server. Flutter app isi ko call karta hai, aur ye
server Google Gemini ko call karta hai.

**Sabse zaroori baat:** Gemini API key SIRF server par rehti hai (environment
variable mein). App ke code mein key kabhi nahi jaati — warna koi bhi APK se
key nikaal kar bill badha sakta hai.

## Files

```
backend/
├── app.py               # FastAPI app — POST /v1/generate, GET /health, daily-limit stub
├── gemini_client.py     # Gemini API call (key env var se, 503 par ek retry)
├── free_image_client.py # Pollinations free image model (thumbnail URLs) — abhi ACTIVE source
├── prompts.py           # Titles / description / thumbnail ke prompt builders
├── requirements.txt     # fastapi, uvicorn, httpx
└── README.md            # Ye file
```

## Local Chalana

```bash
cd ~/workspace/thumbtitle-ai/backend
pip install -r requirements.txt
export GEMINI_API_KEY="apni-ai-studio-wali-key"   # key code mein kabhi mat likho
uvicorn app:app --host 0.0.0.0 --port 8000
```

Phir Flutter app ke `lib/services/gemini_service.dart` mein `_endpoint` ko
`https://api.thumbtitle.example/v1/generate` se badal kar apne server ka
asal URL (`http://<server-ip>:8000/v1/generate`) karna hoga — bas wahi ek
line, baaki app code same rahega.

## Endpoint

### GET /health
`{"ok": true}` — server zinda hai ya nahi, check karne ke liye.

### POST /v1/generate
Request (JSON):

```json
{
  "type": "titles",
  "topic": "Saas ne bahu ko chor kyun kaha",
  "language": "Hindi",
  "tone": "Shocking",
  "category": "Family Drama",
  "platform": "YouTube",
  "user_id": "optional-user-id"
}
```

| Field | Lazmi? | Matlab |
|---|---|---|
| `type` | Haan | `titles`, `description` ya `thumbnail` (`mode` naam se bhi bhej sakte ho, dono chalte hain) |
| `topic` | Haan | Video ka topic |
| `language` | Nahi (default Hinglish) | `Hindi` (Devanagari), `Hinglish` (Roman) ya `English` |
| `tone` | Nahi (default Curiosity) | Shocking / Emotional / Funny / Curiosity |
| `category` | Nahi | Family Drama, Comedy, Vlog, Gaming, Tech, News, Motivation, Other |
| `platform` | Nahi (default YouTube) | YouTube / Facebook (16:9), Shorts/Reels (9:16) |
| `photo_ref` | Nahi | User ki photo ka reference — abhi sirf accept hota hai, istemaal V2 (face lock) mein hoga |
| `user_id` | Nahi | Daily limit ke liye; na ho to client IP use hota hai |

Response:

- **titles** → `{"titles": ["...", ...]}` — 10 titles ki list
- **description** → `{"description": "...", "hashtags": [...], "tags": [...]}`
- **thumbnail** → `{"thumbnails": [...3 image strings], "thumbnail_texts": ["2-4 shabd", ...], "image_prompt": "..."}`
  - **Default (free model):** `thumbnails` mein 3 **Pollinations image URLs**
    aate hain (har variant ka alag prompt + alag seed). Server image download
    nahi karta — image app ke URL load karne par banti hai.
  - `THUMBNAIL_IMAGE_SOURCE=gemini` set ho to purana Nano Banana Pro path
    chalta hai aur `thumbnails` mein `data:image/png;base64,...` strings
    aati hain (iske liye billing chahiye — neeche Models dekho).
  - Image mein text NAHI hota — bold text app khud editor mein lagata hai.
  - `thumbnail_texts` = image par lagane ke liye 3 chhote bold text sujhav.

Errors: galat `type` par **400**, free limit khatm hone par **429**, Gemini
fail hone par **502**.

## Models

- **Text (titles/description/thumbnail texts):** `gemini-3.5-flash`
- **Thumbnail image (ABHI ACTIVE):** **Pollinations free model** (`flux`,
  `free_image_client.py`) — Dharmesh ne 2026-11-30 ko free model chuna.
  Koi API key / billing nahi. Trade-offs (live test 2026-11-30 se):
  image par `pollinations.ai` watermark rehta hai, faces lock nahi hote
  (serial characters consistent nahi rahenge), asal size 1280x720 ki
  jagah ~1024x576 aata hai, aur free anonymous limit ~45 second mein
  1 image per IP hai.
- **Thumbnail image (Premium path, band hai):** `gemini-3-pro-image`
  (Nano Banana Pro) — code `app.py`/`gemini_client.py` mein maujood hai,
  lekin is key par image ka free quota **0** hai, isliye billing enable
  kiye bina chalega nahi. Billing on hone ke baad server par
  `THUMBNAIL_IMAGE_SOURCE=gemini` set karte hi ye path active ho jayega,
  code badalne ki zaroorat nahi.
- Gemini 503 (server busy) de to client ek baar thoda ruk kar dobara try karta hai.

## Daily Free Limit (abhi STUB hai)

`app.py` mein in-memory dict se har user ke roz **3 free generations** ginay
jate hain. Ye sirf stub hai — server restart hote hi reset, aur asal user
account se juda nahi hai. Production mein database lagega.

## App Se Mismatch — Dhyaan Do (Flutter code badla NAHI gaya hai)

1. **Field ka naam:** Task/spec mein `mode` kaha gaya tha, lekin app asal
   mein `type` bhejta hai. Backend dono accept karta hai, isliye koi
   problem nahi.
2. **App kam fields bhejta hai:** Abhi ke `gemini_service.dart` ke methods
   sirf `type`, `topic`, `language`, `tone`, `platform` bhejte hain —
   `category`, `photo_ref`, `user_id` app se abhi NAHI aate (backend inhe
   optional rakhta hai). Description wali call mein app sirf `topic` bhejta
   hai, isliye description default Hinglish mein banta hai.
3. **Description ka shape:** App sirf `description` (ek string) padhta hai.
   Backend alag se `hashtags` aur `tags` bhi deta hai jo app abhi ignore
   karega — isliye hashtags ko description string ke aakhir mein bhi jod
   diya gaya hai, taaki app mein woh dikhein to sahi.
4. **Thumbnail URLs vs data URI:** App `thumbnails` ko image **URLs** ki
   list samajhta hai. **Free model (default) ke saath ye mismatch khatm
   ho gaya hai** — backend ab asal Pollinations URLs deta hai jo
   `Image.network` se khul sakti hain. Do baatein phir bhi dhyaan do:
   (a) app teeno URLs ek saath load karega to Pollinations ki per-IP
   free limit (~45s mein 1 image) se kuch images 402 de sakti hain —
   app side par retry/sequential load lagega (Flutter change, abhi
   pending); (b) `THUMBNAIL_IMAGE_SOURCE=gemini` wala purana path abhi
   bhi data URI deta hai, uske liye ya to images ko storage (Firebase/S3)
   par upload karke URLs dene honge ya app mein `Image.memory` lagega.

## Production Ke Liye Kya Baki Hai

1. **Hosting** — server ko asal jagah chalana (Render / Railway / VPS /
   Cloud Run) HTTPS ke saath, aur app mein wahi URL dalna.
2. **Asal database** — users, unke projects aur daily-limit ke liye
   (in-memory stub ki jagah).
3. **Auth/Login** — user account (Google/phone login), taaki limit aur
   Premium sahi user se judein; abhi koi login nahi hai.
4. **Image storage** — free model khud URLs deta hai, isliye abhi lazmi
   nahi; Gemini (Premium) path ke liye file hosting + asal URLs chahiye
   (upar mismatch #4 dekho).
5. **Premium payment** — Play Store billing jodna; Premium users ke liye
   limit hatani hai.
6. **Rate limit / suraksha** — endpoint ko public karne se pehle API key
   rotation, request size limit aur abuse rokne ke upay.
