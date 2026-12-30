<<<<<<< HEAD
# r23_b_05_automated_content_creation_and_scheduling_agent
Automated Content Creation and Scheduling Agent using AI , Python and Streamlit
=======
# Automated Content Creation and Scheduling Agent

A Streamlit project that accepts **any topic** and creates:
- AI-written topic-specific introduction, materials, steps, caption and hashtags.
- Topic-relevant images (Gemini Imagen where available; Pexels API fallback).
- Text-to-speech narration (MP3; English, Telugu, Hindi, Tamil and Kannada).
- A narrated step-by-step explainer slideshow video (MP4).
- SQLite content calendar and background scheduler.
- Meta Graph API publishing integration for Instagram image posts and Facebook Page photo posts.

## Important limitations (read before demo)
- You must provide your own API keys. The ZIP cannot contain private API keys.
- Gemini image generation depends on model availability/permissions for your API key. Pexels fallback requires a Pexels API key. If neither returns images, the app creates a clean step-card video and tells you no relevant images were found; it does not pretend those cards are real photos.
- The generated MP4 is a narrated explainer slideshow assembled from relevant images and step cards. It is not a fully animated AI-generated motion video.
- Instagram/Facebook publishing requires approved Meta setup, eligible accounts, correct permissions/tokens, and a publicly accessible HTTPS URL for the media. A local file path is not enough.
- The scheduler runs only while the app process is alive. For reliable 24/7 publishing, deploy on an always-on host with persistent media storage and a public HTTPS media URL.
- This version schedules Instagram single-image posts and Facebook Page photo posts. It does not claim to support every social platform or native Reels/YouTube publishing.

## Windows setup (PowerShell)
1. Extract this ZIP.
2. Open the extracted `Automated_Content_Creation_and_Scheduling_Agent` folder in VS Code.
3. Open Terminal and run:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

4. Open `.env` and add your `GEMINI_API_KEY`. Optional integrations:
   - `PEXELS_API_KEY`
   - `META_ACCESS_TOKEN`
   - `META_INSTAGRAM_ACCOUNT_ID`
   - `META_PAGE_ID`
   - `PUBLIC_MEDIA_BASE_URL`
5. Run:

```powershell
streamlit run app.py
```

## API keys
- Gemini: https://aistudio.google.com/app/apikey
- Meta developer portal: https://developers.facebook.com/
- Pexels API: https://www.pexels.com/api/ (availability of new API keys may vary)

## How to test
Enter `How to cook chicken biryani`, choose English, Instagram, and Generate.
Then try unrelated topics such as `How solar panels work`, `How to prepare for a job interview`, or `How to grow tomatoes`. The prompts are topic-agnostic and the image queries are generated from each topic.

## Project structure
```text
Automated_Content_Creation_and_Scheduling_Agent/
├── app.py
├── requirements.txt
├── .env.example
├── README.md
├── modules/
│   ├── content_engine.py
│   ├── media_engine.py
│   ├── publisher.py
│   ├── scheduler.py
│   └── database.py
└── generated_media/
```

## Security
Never upload `.env` or API keys to GitHub. Keep `.env` private. Do not commit access tokens.


## Advanced dashboard theme
The Streamlit interface now uses a dark navy background, purple/blue neon gradients, sidebar navigation, metric cards, a recent-activity panel, and feature tiles. Existing content generation, media, scheduling, and setup workflows are preserved.
>>>>>>> 7fe0a0c (Initial submission of Automated Content Creation and Scheduling Agent)
