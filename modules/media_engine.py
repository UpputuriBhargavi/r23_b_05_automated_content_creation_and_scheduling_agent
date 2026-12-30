
import os
import re
import json
import time
import subprocess
from pathlib import Path
from io import BytesIO
from urllib.parse import quote
from html import unescape

import requests
from dotenv import load_dotenv
from gtts import gTTS
from PIL import Image

from google import genai
from google.genai import types


# ============================================================
# CONFIGURATION
# ============================================================

ROOT = Path(__file__).resolve().parents[1]

MEDIA_DIR = ROOT / "generated_media"
MEDIA_DIR.mkdir(parents=True, exist_ok=True)

load_dotenv(ROOT / ".env")

# Gemini configuration
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

GEMINI_IMAGE_MODEL = os.getenv(
    "GEMINI_IMAGE_MODEL",
    "gemini-2.5-flash-image"
)

# Pollinations configuration
POLLINATIONS_API_KEY = os.getenv(
    "POLLINATIONS_API_KEY", ""
)

POLLINATIONS_IMAGE_MODEL = os.getenv(
    "POLLINATIONS_IMAGE_MODEL",
    "flux"
)

# Magic Hour configuration
MAGIC_HOUR_API_KEY = os.getenv(
    "MAGIC_HOUR_API_KEY", ""
)

MAGIC_HOUR_BASE_URL = "https://api.magichour.ai"

MAGIC_HOUR_MODEL = os.getenv(
    "MAGIC_HOUR_MODEL",
    "ltx-2.5"
)

MAGIC_HOUR_DURATION = int(
    os.getenv("MAGIC_HOUR_DURATION", "10")
)

MAGIC_HOUR_RESOLUTION = os.getenv(
    "MAGIC_HOUR_RESOLUTION",
    "480p"
)

MAGIC_HOUR_ASPECT_RATIO = os.getenv(
    "MAGIC_HOUR_ASPECT_RATIO",
    "16:9"
)

POLL_INTERVAL = 10
MAX_POLL_ATTEMPTS = 60


# ============================================================
# GENERAL HELPERS
# ============================================================

def _safe(value):

    value = str(value or "content")

    value = re.sub(
        r"[^a-zA-Z0-9_-]+",
        "_",
        value
    )

    return value.strip("_")[:60] or "content"


def _write_error(content_id, message):

    error_file = MEDIA_DIR / (
        f"{_safe(content_id)}_video_error.txt"
    )

    error_file.write_text(
        str(message),
        encoding="utf-8"
    )


def _language_code(language):

    mapping = {
        "english": "en",
        "telugu": "te",
        "hindi": "hi",
        "tamil": "ta",
        "kannada": "kn"
    }

    return mapping.get(
        str(language).strip().lower(),
        "en"
    )


def _get_ffmpeg():

    try:

        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()

    except Exception as exc:

        raise RuntimeError(
            "FFmpeg is unavailable. Run: "
            "python -m pip install imageio-ffmpeg"
        ) from exc


def _save_image_bytes(image_bytes, destination):

    try:

        image = Image.open(
            BytesIO(image_bytes)
        ).convert("RGB")

        if image.width < 256 or image.height < 256:

            raise RuntimeError(
                "Image resolution is too small."
            )

        image.save(
            str(destination),
            format="JPEG",
            quality=92
        )

        if (
            not destination.exists()
            or destination.stat().st_size < 1000
        ):

            raise RuntimeError(
                "Image file is invalid."
            )

        return str(destination)

    except Exception as exc:

        raise RuntimeError(
            f"Could not save image: {exc}"
        ) from exc


# ============================================================
# 1. GEMINI AI IMAGE GENERATION
# ============================================================

def _generate_gemini_image(prompt, destination):

    if not GEMINI_API_KEY:

        raise RuntimeError(
            "GEMINI_API_KEY is missing in .env"
        )

    client = genai.Client(
        api_key=GEMINI_API_KEY
    )

    response = client.models.generate_content(

        model=GEMINI_IMAGE_MODEL,

        contents=prompt,

        config=types.GenerateContentConfig(
            response_modalities=["IMAGE"]
        )
    )

    if not response.candidates:

        raise RuntimeError(
            "Gemini returned no image candidates."
        )

    for candidate in response.candidates:

        if not candidate.content:
            continue

        for part in candidate.content.parts:

            if (
                part.inline_data
                and part.inline_data.data
            ):

                return _save_image_bytes(
                    part.inline_data.data,
                    destination
                )

    raise RuntimeError(
        "Gemini returned no image data."
    )


# ============================================================
# 2. POLLINATIONS AI IMAGE GENERATION
# ============================================================

def _pollinations_image(prompt, destination):

    if not POLLINATIONS_API_KEY:

        raise RuntimeError(
            "POLLINATIONS_API_KEY is missing in .env"
        )

    image_url = (
        "https://gen.pollinations.ai/image/"
        + quote(prompt, safe="")
    )

    params = {

        "model": POLLINATIONS_IMAGE_MODEL,

        "width": 1024,

        "height": 1024,

        "seed": int(time.time()) % 1000000
    }

    headers = {

        "Authorization": (
            f"Bearer {POLLINATIONS_API_KEY}"
        ),

        "Accept": "image/*",

        "User-Agent": "GenAIContentAgent/1.0"
    }

    response = requests.get(

        image_url,

        params=params,

        headers=headers,

        timeout=180
    )

    if not response.ok:

        raise RuntimeError(
            f"Pollinations API error "
            f"{response.status_code}: "
            f"{response.text[:500]}"
        )

    content_type = response.headers.get(
        "Content-Type", ""
    ).lower()

    if not content_type.startswith("image/"):

        raise RuntimeError(
            "Pollinations did not return an image. "
            f"Content-Type: {content_type}"
        )

    return _save_image_bytes(
        response.content,
        destination
    )


# ============================================================
# 3. WIKIMEDIA COMMONS IMAGE SEARCH
# ============================================================

def search_wikimedia_photos(
    query,
    content_id,
    limit=3
):

    api_url = "https://commons.wikimedia.org/w/api.php"

    headers = {
        "User-Agent": (
            "GenAIContentAgent/1.0 "
            "(educational project)"
        )
    }

    params = {

        "action": "query",

        "format": "json",

        "generator": "search",

        "gsrsearch": f"filetype:bitmap {query}",

        "gsrnamespace": 6,

        "gsrlimit": limit,

        "prop": "imageinfo",

        "iiprop": "url|extmetadata",

        "iiurlwidth": 1024
    }

    response = requests.get(

        api_url,

        params=params,

        headers=headers,

        timeout=40
    )

    response.raise_for_status()

    data = response.json()

    pages = data.get(
        "query", {}
    ).get(
        "pages", {}
    )

    image_paths = []
    image_credits = []

    for index, page in enumerate(
        pages.values(),
        start=1
    ):

        image_info = page.get(
            "imageinfo", []
        )

        if not image_info:
            continue

        info = image_info[0]

        image_url = (
            info.get("thumburl")
            or info.get("url")
        )

        if not image_url:
            continue

        try:

            image_response = requests.get(

                image_url,

                headers=headers,

                timeout=60
            )

            image_response.raise_for_status()

            destination = MEDIA_DIR / (

                f"{_safe(content_id)}"
                f"_wikimedia_{index}.jpg"

            )

            saved_path = _save_image_bytes(

                image_response.content,

                destination
            )

            metadata = info.get(
                "extmetadata", {}
            )

            def get_metadata(key):

                value = metadata.get(
                    key, {}
                ).get(
                    "value", ""
                )

                return unescape(str(value))

            credit = {

                "title": page.get(
                    "title",
                    "Wikimedia image"
                ),

                "author": (
                    get_metadata("Artist")
                    or "Unknown"
                ),

                "license": (
                    get_metadata("LicenseShortName")
                    or "See source"
                ),

                "source_url": info.get(
                    "descriptionurl",
                    ""
                )
            }

            image_paths.append(saved_path)

            image_credits.append(credit)

        except Exception as exc:

            print(
                "Wikimedia download failed:",
                exc
            )

    return image_paths, image_credits


# ============================================================
# 4. TOPIC-SPECIFIC IMAGE GENERATION
# GEMINI -> POLLINATIONS -> WIKIMEDIA
# ============================================================



def generate_relevant_images(topic, content, content_id):
    """
    Generate or retrieve up to 3 topic-specific images.

    Priority:
    1. Gemini AI
    2. Pollinations AI
    3. Wikimedia Commons

    Returns:
        image_paths, image_credits
    """

    print(f"Starting image generation for: {topic}")

    image_paths = []
    image_credits = []

    queries = []
    seen = set()

    def add_query(value):
        value = str(value or "").strip()

        if value and value.lower() not in seen:
            seen.add(value.lower())
            queries.append(value)

    # Get image queries from generated content
    if isinstance(content, dict):

        for query in content.get("image_queries", []):
            add_query(query)

        for step in content.get("steps", []):
            if isinstance(step, dict):
                add_query(step.get("visual_query", ""))

    # Fallback queries for any topic
    if not queries:
        add_query(f"Realistic photograph about {topic}")
        add_query(f"Important aspects of {topic}")
        add_query(f"Examples related to {topic}")

    queries = queries[:3]

    gemini_unavailable = False

    for index, query in enumerate(queries, start=1):

        destination = MEDIA_DIR / (
            f"{_safe(content_id)}_image_{index}.jpg"
        )

        prompt = f"""
Create a realistic professional photograph.

Main topic: {topic}

Specific scene: {query}

Requirements:
- Show objects and activities directly related to the topic.
- Use realistic photography.
- Use natural lighting.
- Make the subject clear and recognizable.
- Use an attractive composition.
- Do not include text or watermarks.
- Do not include unrelated objects.
- Create a high-quality social media image.
"""

        image_saved = False

        # --------------------------------------
        # 1. GEMINI IMAGE GENERATION
        # --------------------------------------

        if GEMINI_API_KEY and not gemini_unavailable:

            try:

                saved = _generate_gemini_image(
                    prompt,
                    destination
                )

                image_paths.append(saved)

                image_credits.append({
                    "title": f"Gemini AI image: {query}",
                    "author": "Google Gemini",
                    "license": "AI generated",
                    "source_url": ""
                })

                print(f"Gemini image {index} generated.")

                image_saved = True

            except Exception as exc:

                print(f"Gemini image failed: {exc}")

                error_text = str(exc).lower()

                if any(word in error_text for word in [
                    "429",
                    "quota",
                    "resource_exhausted",
                    "rate limit"
                ]):
                    gemini_unavailable = True

        if image_saved:
            continue

        # --------------------------------------
        # 2. POLLINATIONS IMAGE GENERATION
        # --------------------------------------

        if POLLINATIONS_API_KEY:

            try:

                saved = _pollinations_image(
                    prompt,
                    destination
                )

                image_paths.append(saved)

                image_credits.append({
                    "title": f"Pollinations AI image: {query}",
                    "author": "Pollinations AI",
                    "license": "Check provider terms",
                    "source_url": "https://pollinations.ai/"
                })

                print(f"Pollinations image {index} generated.")

                image_saved = True

            except Exception as exc:

                print(f"Pollinations failed: {exc}")

        if image_saved:
            continue

        # --------------------------------------
        # 3. WIKIMEDIA COMMONS FALLBACK
        # --------------------------------------

        try:

            print(f"Searching Wikimedia for: {query}")

            paths, credits = search_wikimedia_photos(
                query=query,
                content_id=f"{content_id}_{index}",
                limit=1
            )

            if paths:

                image_paths.extend(paths)
                image_credits.extend(credits)

                print(f"Wikimedia image {index} retrieved.")

                image_saved = True

        except Exception as exc:

            print(f"Wikimedia search failed: {exc}")

        if not image_saved:

            print(f"All image services failed for: {query}")

    # --------------------------------------
    # FINAL RESULT
    # --------------------------------------

    print("=" * 50)
    print(f"Topic: {topic}")
    print(f"Total images available: {len(image_paths)}")
    print("=" * 50)

    return image_paths, image_credits


# ============================================================
# 5. MAGIC HOUR VIDEO PROMPT
# ============================================================

def _build_magic_hour_prompt(content):

    title = content.get(
        "title",
        "Educational video"
    )

    intro = content.get(
        "intro",
        ""
    )

    narration = content.get(
        "narration",
        ""
    )

    steps = content.get(
        "steps",
        []
    )

    scene_descriptions = []

    if isinstance(steps, list):

        for index, step in enumerate(
            steps,
            start=1
        ):

            if isinstance(step, dict):

                heading = step.get(
                    "heading", ""
                )
                description = step.get(
                    "details",
                    step.get("description", "")
                    )
                visual = step.get(
                    "visual_query", ""
                )

                scene_descriptions.append(

                    f"Scene {index}: "
                    f"{heading}. "
                    f"{description}. "
                    f"Visual: {visual}"

                )

    scenes = "\n".join(
        scene_descriptions
    )

    return f"""
Create a cinematic realistic video about: {title}

INTRODUCTION:
{intro}

STORYBOARD:
{scenes}

NARRATION CONTEXT:
{narration}

VIDEO REQUIREMENTS:
- Every scene must relate to the topic.
- Show relevant subjects and activities.
- Use smooth camera movements.
- Maintain a consistent visual style.
- Use realistic lighting.
- Suitable for educational social media.
- Do not add unrelated scenes.
- Do not generate subtitles or watermarks.
- Use landscape 16:9 composition.
"""


# ============================================================
# 6. MAGIC HOUR VIDEO GENERATION
# ============================================================

def generate_magic_hour_video(
    content,
    content_id
):

    if not MAGIC_HOUR_API_KEY:

        raise RuntimeError(
            "MAGIC_HOUR_API_KEY is missing in .env"
        )

    if not 1 <= MAGIC_HOUR_DURATION <= 60:

        raise ValueError(
            "MAGIC_HOUR_DURATION must be between 1 and 60."
        )

    headers = {

        "Authorization": (
            f"Bearer {MAGIC_HOUR_API_KEY}"
        ),

        "Content-Type": "application/json",

        "Accept": "application/json"
    }

    prompt = _build_magic_hour_prompt(
        content
    )

    payload = {

        "model": MAGIC_HOUR_MODEL,

        "name": (
            f"GenAI Content Agent - "
            f"{_safe(content_id)}"
        ),

        "resolution": MAGIC_HOUR_RESOLUTION,

        "aspect_ratio": MAGIC_HOUR_ASPECT_RATIO,

        "end_seconds": MAGIC_HOUR_DURATION,

        "audio": True,

        "style": {
            "prompt": prompt
        }
    }

    create_url = (
        f"{MAGIC_HOUR_BASE_URL}/v1/text-to-video"
    )

    response = requests.post(

        create_url,

        headers=headers,

        json=payload,

        timeout=90
    )

    if not response.ok:

        try:

            error_data = response.json()

        except ValueError:

            error_data = {
                "message": response.text[:1000]
            }

        raise RuntimeError(

            f"Magic Hour error "
            f"({response.status_code}): "
            f"{error_data}"

        )

    result = response.json()

    project_id = result.get("id")

    if not project_id:

        raise RuntimeError(
            f"Magic Hour returned no project ID: {result}"
        )

    project_file = MEDIA_DIR / (

        f"{_safe(content_id)}"
        f"_magic_hour_project.json"

    )

    project_file.write_text(

        json.dumps(

            {
                "project_id": project_id,

                "duration": MAGIC_HOUR_DURATION,

                "model": MAGIC_HOUR_MODEL,

                "credits_charged": result.get(
                    "credits_charged"
                )
            },

            indent=2
        ),

        encoding="utf-8"
    )

    status_url = (

        f"{MAGIC_HOUR_BASE_URL}"
        f"/v1/video-projects/{project_id}"

    )

    project_result = None

    for attempt in range(
        MAX_POLL_ATTEMPTS
    ):

        time.sleep(POLL_INTERVAL)

        status_response = requests.get(

            status_url,

            headers=headers,

            timeout=60
        )

        if not status_response.ok:

            if status_response.status_code in (
                429,
                500,
                502,
                503,
                504
            ):

                print(
                    "Temporary Magic Hour polling error:",
                    status_response.status_code
                )

                continue

            raise RuntimeError(

                "Magic Hour status check failed: "
                f"{status_response.status_code} "
                f"{status_response.text[:500]}"

            )

        project_result = status_response.json()

        status = str(
            project_result.get("status", "")
        ).lower()

        print(
            f"Magic Hour status: {status} "
            f"({attempt + 1}/{MAX_POLL_ATTEMPTS})"
        )

        if status in (
            "complete",
            "completed"
        ):
            break

        if status in (
            "error",
            "failed",
            "canceled",
            "cancelled"
        ):

            raise RuntimeError(

                "Magic Hour video generation failed: "
                f"{json.dumps(project_result)[:1000]}"

            )

    else:

        raise TimeoutError(

            "Magic Hour video generation timed out. "
            f"Project ID: {project_id}"

        )

    downloads = project_result.get(
        "downloads", []
    )

    if isinstance(downloads, dict):
        downloads = [downloads]

    if (
        not downloads
        or not downloads[0].get("url")
    ):

        raise RuntimeError(
            "Video completed but no download URL was returned."
        )

    download_url = downloads[0]["url"]

    video_path = MEDIA_DIR / (

        f"{_safe(content_id)}"
        f"_ai_video.mp4"

    )

    download_response = requests.get(

        download_url,

        timeout=180
    )

    download_response.raise_for_status()

    video_path.write_bytes(
        download_response.content
    )

    if (
        not video_path.exists()
        or video_path.stat().st_size < 1000
    ):

        raise RuntimeError(
            "Downloaded video is empty or invalid."
        )

    return str(video_path)


# ============================================================
# 7. VOICE-OVER GENERATION
# ============================================================

def generate_voice_over(
    content,
    content_id,
    language="English"
):

    narration = str(
        content.get("narration", "")
    ).strip()

    if not narration:

        raise RuntimeError(
            "AI narration is empty."
        )

    audio_path = MEDIA_DIR / (

        f"{_safe(content_id)}"
        f"_voice.mp3"

    )

    tts = gTTS(

        text=narration,

        lang=_language_code(language),

        slow=False
    )

    tts.save(
        str(audio_path)
    )

    if (
        not audio_path.exists()
        or audio_path.stat().st_size == 0
    ):

        raise RuntimeError(
            "Voice-over audio could not be saved."
        )

    return str(audio_path)


# ============================================================
# 8. COMBINE VIDEO AND VOICE
# ============================================================

def combine_video_and_voice(
    video_path,
    audio_path,
    content_id
):

    video_path = Path(video_path)

    audio_path = Path(audio_path)

    if not video_path.exists():

        raise FileNotFoundError(
            f"Video not found: {video_path}"
        )

    if not audio_path.exists():

        raise FileNotFoundError(
            f"Audio not found: {audio_path}"
        )

    ffmpeg = _get_ffmpeg()

    output_path = MEDIA_DIR / (

        f"{_safe(content_id)}"
        f"_final_video.mp4"

    )

    command = [

        ffmpeg,

        "-y",

        "-stream_loop", "-1",

        "-i", str(video_path),

        "-i", str(audio_path),

        "-map", "0:v:0",

        "-map", "1:a:0",

        "-vf",

        "scale=1280:720:"
        "force_original_aspect_ratio=decrease,"
        "pad=1280:720:(ow-iw)/2:(oh-ih)/2",

        "-af", "apad",

        "-c:v", "libx264",

        "-preset", "veryfast",

        "-pix_fmt", "yuv420p",

        "-c:a", "aac",

        "-b:a", "128k",

        "-shortest",

        "-movflags", "+faststart",

        str(output_path)
    ]

    result = subprocess.run(

        command,

        capture_output=True,

        text=True,

        timeout=900
    )

    if result.returncode != 0:

        raise RuntimeError(

            "Could not combine video and voice-over: "
            + result.stderr[-1500:]

        )

    if (
        not output_path.exists()
        or output_path.stat().st_size < 1000
    ):

        raise RuntimeError(
            "Final video file was not created."
        )

    return str(output_path)


# ============================================================
# 9. MAIN FUNCTION USED BY app.py
# ============================================================


def create_local_slideshow_video(
    image_paths,
    audio_path,
    content_id,
    duration_seconds=30
):
    """
    Creates a narrated slideshow MP4 using generated images and voice.
    """

    import imageio_ffmpeg

    MEDIA_DIR.mkdir(parents=True, exist_ok=True)

    valid_images = []

    for image in image_paths:
        image_file = Path(image)

        if not image_file.is_absolute():
            image_file = ROOT / image_file

        if image_file.exists():
            valid_images.append(image_file)

    if not valid_images:
        raise ValueError("No valid images available for video.")

    audio_file = Path(audio_path)

    if not audio_file.is_absolute():
        audio_file = ROOT / audio_file

    if not audio_file.exists() or audio_file.stat().st_size < 1000:
        raise ValueError("Voice narration file is missing or empty.")

    video_path = MEDIA_DIR / f"{content_id}_final_video.mp4"
    concat_file = MEDIA_DIR / f"{content_id}_images.txt"

    image_duration = duration_seconds / len(valid_images)

    with open(concat_file, "w", encoding="utf-8") as file:
        for image in valid_images:
            image_name = str(image.resolve()).replace("\\", "/")
            image_name = image_name.replace("'", "'\\''")

            file.write(f"file '{image_name}'\n")
            file.write(f"duration {image_duration}\n")

        # Repeat the final image so FFmpeg applies its duration.
        last_image = str(valid_images[-1].resolve()).replace("\\", "/")
        last_image = last_image.replace("'", "'\\''")
        file.write(f"file '{last_image}'\n")

    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()

    command = [
        ffmpeg,
        "-y",
        "-f", "concat",
        "-safe", "0",
        "-i", str(concat_file),
        "-i", str(audio_file),
        "-vf",
        "scale=1280:720:force_original_aspect_ratio=decrease,"
        "pad=1280:720:(ow-iw)/2:(oh-ih)/2",
        "-af", "apad",
        "-t", str(duration_seconds),
        "-r", "24",
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "128k",
        "-movflags", "+faststart",
        str(video_path)
    ]

    subprocess.run(
        command,
        check=True,
        capture_output=True,
        text=True
    )

    if not video_path.exists() or video_path.stat().st_size < 1000:
        raise RuntimeError("Local video creation failed.")

    print(f"Local slideshow video created: {video_path}")

    return str(video_path)


def create_voice_and_video(
    content,
    image_paths,
    content_id,
    language="English",
    duration_seconds=30
):

    audio_path = generate_voice_over(
        content,
        content_id,
        language
    )

    # First, try AI video generation.
    try:

        raw_video_path = generate_magic_hour_video(
            content,
            content_id
        )

        final_video_path = combine_video_and_voice(
            raw_video_path,
            audio_path,
            content_id
        )

        if final_video_path and Path(final_video_path).exists():
            return audio_path, final_video_path

    except Exception as exc:

        print(f"Magic Hour video unavailable: {exc}")

    # Fallback: create a video from images and voice.
    try:

        print("Creating local narrated slideshow video...")

        final_video_path = create_local_slideshow_video(
            image_paths,
            audio_path,
            content_id,
            duration_seconds
        )

        return audio_path, final_video_path

    except Exception as exc:

        _write_error(content_id, exc)

        print(f"Local video generation failed: {exc}")

        return audio_path, ""
