"""Free-tier AI text providers for AKRAM AI COMEDY STUDIO.

Providers are opt-in and require the user's own API key. ChatGPT Free website
access is not an API and is deliberately not automated here.
"""
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request


class FreeAIError(RuntimeError):
    pass


def provider_status():
    return {
        "groq": {
            "configured": bool(os.getenv("GROQ_API_KEY", "").strip()),
            "model": os.getenv("GROQ_MODEL", "openai/gpt-oss-20b"),
            "kind": "free-tier API; account limits apply",
        },
        "gemini": {
            "configured": bool(os.getenv("GEMINI_API_KEY", "").strip()),
            "model": os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
            "kind": "free-tier API where account/project eligible",
        },
        "offline": {"configured": True, "model": "local template", "kind": "runs without API key"},
    }


def _post_json(url, payload, headers, timeout=120):
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", **headers}, method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")
        raise FreeAIError(f"Provider returned HTTP {exc.code}: {detail[:500]}")
    except Exception as exc:
        raise FreeAIError(f"Provider connection failed: {exc}")


def _extract_json(text):
    text = (text or "").strip()
    text = re.sub(r"^\x60{3}(?:json)?\s*|\s*\x60{3}$", "", text, flags=re.I)
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end <= start:
        raise FreeAIError("AI response did not contain a JSON script.")
    try:
        return json.loads(text[start:end + 1])
    except json.JSONDecodeError as exc:
        raise FreeAIError(f"AI returned invalid JSON: {exc}")


def _prompt(topic, language, duration_seconds):
    return (
        "Write an original, family-friendly comedy video script. "
        f"Topic: {topic}. Language: {language}. Target duration: {duration_seconds} seconds. "
        "Return only JSON with this exact shape: "
        '{"title":"...","scenes":[{"dialogue":"Character: spoken words","visual_prompt":"visual direction","duration_seconds":8}]}. '
        "Create 3 to 18 scenes, keep dialogue speakable, keep characters consistent, "
        "and make total scene duration reasonably close to the target."
    )


def _groq(prompt):
    key = os.getenv("GROQ_API_KEY", "").strip()
    if not key:
        raise FreeAIError("GROQ_API_KEY is not configured.")
    data = _post_json(
        "https://api.groq.com/openai/v1/chat/completions",
        {
            "model": os.getenv("GROQ_MODEL", "openai/gpt-oss-20b"),
            "messages": [
                {"role": "system", "content": "You are a comedy screenplay writer. Return valid JSON only."},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.8,
            "response_format": {"type": "json_object"},
        },
        {"Authorization": "Bearer " + key},
    )
    return _extract_json(data["choices"][0]["message"]["content"])


def _gemini(prompt):
    key = os.getenv("GEMINI_API_KEY", "").strip()
    if not key:
        raise FreeAIError("GEMINI_API_KEY is not configured.")
    model = urllib.parse.quote(os.getenv("GEMINI_MODEL", "gemini-2.5-flash"), safe="-.")
    data = _post_json(
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={urllib.parse.quote(key)}",
        {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.8, "responseMimeType": "application/json"},
        },
        {},
    )
    candidates = data.get("candidates") or []
    parts = candidates[0].get("content", {}).get("parts", []) if candidates else []
    return _extract_json("\n".join(p.get("text", "") for p in parts))


def _normalize(data):
    if not isinstance(data, dict) or not isinstance(data.get("scenes"), list):
        raise FreeAIError("AI response is missing its scenes list.")
    scenes = []
    for index, item in enumerate(data["scenes"][:18], 1):
        if not isinstance(item, dict):
            continue
        dialogue = item.get("dialogue", "")
        if isinstance(dialogue, list):
            dialogue = "\n".join(
                f"{d.get('character', 'Character')}: {d.get('text', '')}"
                for d in dialogue if isinstance(d, dict)
            )
        dialogue = str(dialogue).strip()[:12000]
        visual = str(item.get("visual_prompt", item.get("visual", ""))).strip()[:2000]
        try:
            duration = int(item.get("duration_seconds", item.get("duration", 8)))
        except (TypeError, ValueError):
            duration = 8
        if dialogue:
            scenes.append({
                "scene_number": len(scenes) + 1,
                "dialogue": dialogue,
                "visual_prompt": visual,
                "duration_seconds": max(1, min(duration, 600)),
            })
    if not scenes:
        raise FreeAIError("AI returned no usable dialogue scenes.")
    return {"title": str(data.get("title", "AI Comedy Script"))[:120], "scenes": scenes}


def generate_script(topic, language="Hindi", duration_seconds=60, provider="auto"):
    prompt = _prompt(topic, language, duration_seconds)
    available = provider_status()
    if provider == "auto":
        choices = [name for name in ("groq", "gemini") if available[name]["configured"]]
    elif provider in ("groq", "gemini"):
        choices = [provider]
    else:
        raise FreeAIError("Choose Auto, Groq, or Gemini for AI generation.")
    if not choices:
        raise FreeAIError("No free-tier AI API key is configured. Use Offline Draft or add a provider key.")
    errors = []
    for name in choices:
        try:
            data = _groq(prompt) if name == "groq" else _gemini(prompt)
            result = _normalize(data)
            result["provider"] = name
            result["notice"] = "Generated with a free-tier provider; usage and quotas depend on your provider account."
            return result
        except Exception as exc:
            errors.append(f"{name}: {str(exc)[:300]}")
    raise FreeAIError("All selected free-tier providers failed. " + " | ".join(errors))
