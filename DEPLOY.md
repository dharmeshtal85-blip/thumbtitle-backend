# ThumbTitle Backend ko Render par Live Karna — Simple Steps

Ye backend Render ke **free plan** par chalega. Card nahi lagega.
Poora kaam 10-15 minute ka hai.

## Step 1: GitHub par repo banao

1. github.com par login karo (account nahi hai to free bana lo).
2. **New repository** banao, naam rakho: `thumbtitle-backend`
3. Is folder ki saari files wahan upload kar do:
   `app.py`, `gemini_client.py`, `free_image_client.py`, `prompts.py`,
   `requirements.txt`, `render.yaml`, `README.md`, `DEPLOY.md`

## Step 2: Render mein Web Service banao

1. dashboard.render.com par login karo.
2. **New +** → **Web Service** dabao.
3. Apna GitHub account connect karo aur `thumbtitle-backend` repo chuno.
4. Settings aisi rakho:
   - **Name:** thumbtitle-backend
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `uvicorn app:app --host 0.0.0.0 --port $PORT`
   - **Plan:** Free
   (Repo mein `render.yaml` hai, to zyada settings khud aa jayengi.)

## Step 3: GEMINI_API_KEY daalo (sabse zaroori)

1. Render dashboard mein apni service kholo → **Environment** tab.
2. **Add Environment Variable** dabao:
   - Key: `GEMINI_API_KEY`
   - Value: apni Gemini API key — ye tumhe Google AI Studio
     (aistudio.google.com → API Keys) mein apni key ke saamne milegi,
     wahan se copy karke yahan paste kar do.
3. Ek aur variable pehle se hona chahiye:
   - Key: `THUMBNAIL_IMAGE_SOURCE`, Value: `free`

⚠️ **Dhyaan do:** Apni API key **kabhi chat, WhatsApp ya kisi aur ko mat bhejo.**
Key sirf AI Studio se copy karke seedha Render ke Environment box mein paste karni hai.

## Step 4: Deploy karo

1. **Create Web Service / Deploy** dabao.
2. 2-5 minute wait karo, "Live" likha aayega.
3. Upar tumhari service ka address dikhega, kuch is tarah:
   `https://thumbtitle-backend.onrender.com`

## Step 5: Link wapas bhejo

Wo `https://...onrender.com` wala address copy karke Muse ko WhatsApp par bhej do.
Uske baad app ko is backend se jod kar naya APK ban jayega.

## Ek baat yaad rakho

Free plan par server 15 minute khaali rehne par so jata hai.
Pehli baar app kholne par generation mein ~1 minute extra lag sakta hai,
uske baad normal speed rahegi.
