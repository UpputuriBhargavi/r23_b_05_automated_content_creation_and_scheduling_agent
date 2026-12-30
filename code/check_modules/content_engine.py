
import json
import os
import re
import time

from google import genai
from google.genai import types


# --------------------------------------------------
# JSON EXTRACTION
# --------------------------------------------------

def _extract_json(text):
    text = (text or "").strip()

    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)

    start = text.find("{")
    end = text.rfind("}")

    if start < 0 or end <= start:
        raise ValueError(
            "AI response was not valid JSON. Please try again."
        )

    return json.loads(text[start:end + 1])


# --------------------------------------------------
# CHECK REQUIRED CONTENT
# --------------------------------------------------

def _validate_content(data):

    required_fields = [
        "title",
        "intro",
        "steps",
        "caption",
        "hashtags",
        "narration"
    ]

    for key in required_fields:
        if key not in data:
            raise ValueError(
                f"AI response is missing required field: {key}"
            )

    if not isinstance(data["steps"], list) or not data["steps"]:
        raise ValueError("AI did not return usable steps.")

    if not isinstance(data["hashtags"], list):
        raise ValueError("Invalid hashtags returned by AI.")

    if not isinstance(data.get("image_queries", []), list):
        raise ValueError("Invalid image queries returned by AI.")

    return data


# --------------------------------------------------
# GEMINI GENERATION WITH AUTOMATIC RETRIES
# --------------------------------------------------


def _generate_with_retry(client, model, prompt):

    max_attempts = 4

    for attempt in range(max_attempts):

        try:
            print(
                f"Gemini model: {model} "
                f"(attempt {attempt + 1}/{max_attempts})"
            )

            response = client.models.generate_content(
                model=model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.7
                )
            )

            if not response.text:
                raise ValueError("Gemini returned an empty response.")

            data = _extract_json(response.text)
            return _validate_content(data)

        except Exception as exc:

            error = str(exc).lower()

            temporary_error = any(
                phrase in error
                for phrase in [
                    "503",
                    "unavailable",
                    "high demand",
                    "429",
                    "resource_exhausted",
                    "rate limit",
                    "too many requests",
                    "500",
                    "502",
                    "504",
                    "timeout",
                    "server disconnected",
                    "connection reset",
                    "connection refused",
                    "connecterror",
                    "readerror",
                    "remoteprotocolerror"
                ]
            )

            print("Gemini request failed:", exc)

            if temporary_error and attempt < max_attempts - 1:

                wait_time = 5 * (attempt + 1)

                print(
                    f"Connection/API interruption. "
                    f"Retrying after {wait_time} seconds..."
                )

                time.sleep(wait_time)
                continue

            raise



# --------------------------------------------------
# MAIN CONTENT GENERATION
# --------------------------------------------------

def generate_content(
    topic: str,
    language: str = "English",
    platform: str = "Instagram"
):

    api_key = os.getenv("GEMINI_API_KEY", "").strip()

    if not api_key:
        raise RuntimeError(
            "GEMINI_API_KEY is missing. "
            "Add it to your .env file."
        )

    if not topic or not topic.strip():
        raise ValueError("Please enter a topic.")

    client = genai.Client(
    api_key=api_key,
    http_options=types.HttpOptions(timeout=120000)
)

    prompt = f"""
You are an expert educational social-media content creator.

Create accurate, safe, engaging, step-by-step content
for this topic:

TOPIC: {topic!r}

LANGUAGE: {language}
PUBLISHING PLATFORM: {platform}

IMPORTANT INSTRUCTIONS:

1. Adapt the content to ANY topic:
   Education, technology, travel, fitness, recipes,
   crafts, science, entertainment and more.

2. Do not assume the topic is food.

3. Use simple, understandable language.

4. Make the content engaging for social media.

5. Include 5 to 8 useful steps.

6. Every visual_query must directly match its step.

7. Do not invent dangerous instructions.

8. For health, legal, financial or safety topics,
   include a short responsible-use disclaimer.

9. Narration must sound natural when spoken aloud.

10. Generate specific image search queries relevant
    to the user's actual topic.

Return ONLY valid JSON with this exact structure:

{{
    "title": "short title",

    "intro": "2-3 sentence introduction",

    "materials": [
        "ingredients, tools or materials"
    ],

    "steps": [
        {{
            "heading": "step heading",
            "details": "clear spoken-friendly explanation",
            "visual_query": "specific relevant visual search phrase"
        }}
    ],

    "caption": "social media caption",

    "hashtags": [
        "#tag1",
        "#tag2"
    ],

    "narration": "complete natural narration suitable for voice-over",

    "image_queries": [
        "specific image prompt 1",
        "specific image prompt 2",
        "specific image prompt 3"
    ],

    "video_description": "one sentence describing the explainer video"
}}
"""

    # --------------------------------------------------
    # PRIMARY AND FALLBACK MODELS
    # --------------------------------------------------

    primary_model = os.getenv(
        "GEMINI_MODEL",
        "gemini-2.5-flash"
    ).strip()

    fallback_models = os.getenv(
        "GEMINI_FALLBACK_MODELS",
        "gemini-2.5-flash-lite"
    ).split(",")

    models = [primary_model]

    for model in fallback_models:
        model = model.strip()

        if model and model not in models:
            models.append(model)

    errors = []

    # --------------------------------------------------
    # TRY EACH MODEL
    # --------------------------------------------------

    for model in models:

        try:
            result = _generate_with_retry(
                client,
                model,
                prompt
            )

            print(
                f"Content successfully generated using {model}"
            )

            return result

        except Exception as exc:

            errors.append(f"{model}: {exc}")

            print(
                f"Model {model} failed. "
                "Trying the next available model..."
            )

    # --------------------------------------------------
    # ALL MODELS FAILED
    # --------------------------------------------------

    raise RuntimeError(
        "Content generation failed with all configured "
        "Gemini models.\n\n"
        + "\n".join(errors)
        + "\n\nPlease check your API quota, model availability "
        "and internet connection."
    )
