import os, json, base64, urllib.request, urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "output" / "characters"
OUTPUT.mkdir(parents=True, exist_ok=True)

class AIProviderError(RuntimeError):
    pass

def _call(url, payload, api_key, timeout=180):
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data,
        headers={"Authorization": "Bearer " + api_key, "Content-Type": "application/json"},
        method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")
        raise AIProviderError(f"OpenAI API error {exc.code}: {detail[:1200]}")
    except Exception as exc:
        raise AIProviderError(f"AI service connection failed: {exc}")

def _key():
    key = os.getenv("OPENAI_API_KEY", "").strip()
    if not key:
        raise AIProviderError("OPENAI_API_KEY is not configured in .env")
    return key

def generate_script(topic, language="Hindi", duration_seconds=60):
    prompt = ("Create an original, family-friendly comedy video script. "
        f"Topic: {topic}. Language: {language}. Target duration: {duration_seconds} seconds. "
        "Return ONLY valid JSON with this schema: "
        '{"title":"...","scenes":[{"scene_number":1,"visual":"...","dialogue":[{"character":"Character 1","text":"..."}],"duration":8}]} '
        "Use 3 to 18 scenes, short speakable dialogue, clear visual directions, "
        "and consistent character names. Do not include markdown fences.")
    result = _call("https://api.openai.com/v1/responses",
        {"model": os.getenv("OPENAI_TEXT_MODEL", "gpt-6.2-astra"), "input": prompt}, _key())
    text = result.get("output_text")
    if not text:
        pieces = []
        for item in result.get("output", []):
            for part in item.get("content", []):
                if part.get("type") == "output_text":
                    pieces.append(part.get("text", ""))
        text = "\\n".join(pieces)
    try:
        data = json.loads(text)
    except Exception:
        raise AIProviderError("AI returned an unexpected script format. Please try again.")
    if not isinstance(data, dict) or not isinstance(data.get("scenes"), list):
        raise AIProviderError("AI script response is missing scenes.")
    return data

def generate_character_image(prompt):
    result = _call("https://api.openai.com/v1/images/generations",
        {"model": os.getenv("OPENAI_IMAGE_MODEL", "gpt-image-2.5-flare"),
         "prompt": prompt, "size": "1024x1024", "quality": "medium", "n": 1},
        _key(), timeout=300)
    items = result.get("data") or []
    if not items or not items[0].get("b64_json"):
        raise AIProviderError("Image API returned no image data.")
    raw = base64.b64decode(items[0]["b64_json"])
    filename = "character_" + __import__("time").strftime("%Y%m%d_%H%M%S") + ".png"
    path = OUTPUT / filename
    path.write_bytes(raw)
    return {"filename": filename, "path": str(path), "url": "/api/ai/character-image-file/" + filename}
