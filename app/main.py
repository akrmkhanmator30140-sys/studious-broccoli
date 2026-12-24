import base64
import json
import os
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, Request, UploadFile, File
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse, FileResponse, Response
from fastapi.templating import Jinja2Templates
from starlette.concurrency import run_in_threadpool

from app.services.comedy import make_script, render_video
from app.services.storage import upload_object, download_object, StorageError

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

app = FastAPI(title="AKRAM AI COMEDY STUDIO", version="2.0.0")
templates = Jinja2Templates(directory=str(BASE_DIR / "app" / "templates"))

SUPABASE_URL = os.getenv("SUPABASE_URL", "").rstrip("/")
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "")

AI_WEBSITES = [
    {"name": "ChatGPT Free", "url": "https://chatgpt.com", "category": "Free Web AI"},
    {"name": "Google AI Studio (Gemini API Key)", "url": "https://aistudio.google.com/app/apikey", "category": "Free API Key"},
    {"name": "Groq Console (API Key)", "url": "https://console.groq.com/keys", "category": "Free API Key"},
    {"name": "Gemini", "url": "https://gemini.google.com", "category": "Script"},
    {"name": "Microsoft Copilot", "url": "https://copilot.microsoft.com", "category": "Script"},
    {"name": "DeepSeek", "url": "https://chat.deepseek.com", "category": "Script"},
    {"name": "Perplexity", "url": "https://www.perplexity.ai", "category": "Research"},
    {"name": "Google Flow", "url": "https://labs.google/fx/tools/flow", "category": "Video"},
    {"name": "PixVerse", "url": "https://pixverse.ai", "category": "Video"},
    {"name": "Pika", "url": "https://pika.art", "category": "Video"},
    {"name": "Runway", "url": "https://runwayml.com", "category": "Video"},
    {"name": "LTX Studio", "url": "https://ltx.studio", "category": "Video"},
    {"name": "Leonardo AI", "url": "https://leonardo.ai", "category": "Image"},
    {"name": "Ideogram", "url": "https://ideogram.ai", "category": "Image"},
    {"name": "Speechma", "url": "https://speechma.com", "category": "Voice"},
    {"name": "ElevenLabs", "url": "https://elevenlabs.io", "category": "Voice"},
    {"name": "Fliki", "url": "https://fliki.ai", "category": "Video"},
    {"name": "HeyGen", "url": "https://www.heygen.com", "category": "Video"},
    {"name": "VEED", "url": "https://www.veed.io", "category": "Video"},
    {"name": "Clipchamp", "url": "https://clipchamp.com", "category": "Video"},
    {"name": "Canva", "url": "https://www.canva.com", "category": "Design"},
    {"name": "CapCut", "url": "https://www.capcut.com", "category": "Editing"},
]


def sb_request(path: str, token: str, method="GET", payload=None):
    if not SUPABASE_URL or not SUPABASE_KEY:
        raise RuntimeError("Supabase configuration .env में नहीं मिली।")
    body = None if payload is None else json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        f"{SUPABASE_URL}{path}", data=body, method=method,
        headers={
            "apikey": SUPABASE_KEY,
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Prefer": "return=representation",
        },
    )
    with urllib.request.urlopen(request, timeout=25) as response:
        raw = response.read().decode("utf-8")
        return json.loads(raw) if raw else None


def is_browser_safe_key(key: str) -> bool:
    # Only expose a publishable key or a legacy JWT whose role is anon.
    if key.startswith("sb_publishable_"):
        return True
    if key.startswith("sb_secret_"):
        return False
    try:
        parts = key.split(".")
        if len(parts) != 3:
            return False
        payload = parts[1] + "=" * (-len(parts[1]) % 4)
        claims = json.loads(base64.urlsafe_b64decode(payload.encode("ascii")))
        return claims.get("role") == "anon"
    except Exception:
        return False


def current_user(request: Request):
    token = request.cookies.get("akram_session")
    if not token:
        return None
    try:
        user = sb_request("/auth/v1/user", token)
        if not user.get("email_confirmed_at"):
            return None
        uid = user.get("id")
        profiles = sb_request(
            "/rest/v1/user_profiles?user_id=eq." + urllib.parse.quote(uid) +
            "&select=user_id,email,full_name,role,approval_status",
            token,
        )
        if not profiles or profiles[0].get("approval_status") != "approved":
            return None
        return {"id": uid, "email": user.get("email"), **profiles[0]}
    except Exception:
        return None


def require_user(request: Request):
    user = current_user(request)
    if not user:
        return None, JSONResponse({"success": False, "message": "Login या Owner Approval जरूरी है।"}, status_code=401)
    return user, None


@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    user = current_user(request)
    if not user:
        return RedirectResponse("/login", status_code=303)
    return templates.TemplateResponse(request=request, name="index.html", context={"studio_name": "AKRAM AI COMEDY STUDIO", "user": user})


@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    if current_user(request):
        return RedirectResponse("/", status_code=303)
    public_key = SUPABASE_KEY if is_browser_safe_key(SUPABASE_KEY) else ""
    return templates.TemplateResponse(
        request=request, name="login.html",
        context={"studio_name": "AKRAM AI COMEDY STUDIO", "supabase_url": SUPABASE_URL, "supabase_key": public_key},
    )


@app.post("/session")
async def create_session(request: Request):
    try:
        data = await request.json()
        token = data.get("access_token", "")
        if not token:
            return JSONResponse({"success": False, "message": "Access token नहीं मिला।"}, status_code=400)
        user = sb_request("/auth/v1/user", token)
        if not user.get("email_confirmed_at"):
            return JSONResponse({"success": False, "message": "पहले Gmail verify करें।"}, status_code=401)
        profiles = sb_request(
            "/rest/v1/user_profiles?user_id=eq." + urllib.parse.quote(user["id"]) + "&select=role,approval_status",
            token,
        )
        if not profiles or profiles[0].get("approval_status") != "approved":
            return JSONResponse({"success": False, "message": "Owner Approval अभी बाकी है।"}, status_code=403)
        response = JSONResponse({"success": True, "role": profiles[0].get("role")})
        response.set_cookie("akram_session", token, httponly=True, secure=False, samesite="lax", max_age=3600, path="/")
        return response
    except urllib.error.HTTPError as exc:
        return JSONResponse({"success": False, "message": "Supabase Login सत्यापन विफल हुआ।"}, status_code=401)
    except Exception:
        return JSONResponse({"success": False, "message": "Session बनाने में समस्या हुई।"}, status_code=400)


@app.post("/logout")
async def logout():
    response = JSONResponse({"success": True})
    response.delete_cookie("akram_session", path="/")
    return response


@app.get("/api/me")
async def me(request: Request):
    user, error = require_user(request)
    if error:
        return error
    return {"success": True, "user": {"name": user.get("full_name") or user.get("email"), "email": user.get("email"), "role": user.get("role")}}


@app.get("/api/websites")
async def websites(request: Request):
    user, error = require_user(request)
    if error:
        return error
    return {"success": True, "websites": AI_WEBSITES}


@app.get("/api/projects")
async def list_projects(request: Request):
    user, error = require_user(request)
    if error:
        return error
    try:
        rows = sb_request(
            "/rest/v1/comedy_projects?user_id=eq." + urllib.parse.quote(user["id"]) +
            "&select=id,title,topic,language,duration_seconds,quality,status,created_at&order=created_at.desc",
            request.cookies.get("akram_session"),
        )
        return {"success": True, "projects": rows or []}
    except Exception:
        return JSONResponse({"success": False, "message": "Projects लोड नहीं हुए। Supabase RLS policies जाँचें।"}, status_code=400)


@app.post("/api/projects")
async def create_project(request: Request):
    user, error = require_user(request)
    if error:
        return error
    try:
        data = await request.json()
        topic = str(data.get("topic", "")).strip()
        language = str(data.get("language", "Hindi"))
        quality = str(data.get("quality", "1080p"))
        duration_value = data.get("duration", 60)
        duration = int(duration_value)
        if not topic:
            return JSONResponse({"success": False, "message": "वीडियो का विषय लिखें।"}, status_code=400)
        if duration < 10 or duration > 1800:
            return JSONResponse({"success": False, "message": "अवधि 10 से 1800 सेकंड के बीच रखें।"}, status_code=400)
        payload = {
            "user_id": user["id"], "title": topic[:70], "topic": topic,
            "language": language, "duration_seconds": duration, "quality": quality, "status": "draft",
        }
        rows = sb_request("/rest/v1/comedy_projects", request.cookies.get("akram_session"), "POST", payload)
        return {"success": True, "project": rows[0]}
    except Exception:
        return JSONResponse({"success": False, "message": "Project सेव नहीं हुआ। Supabase comedy_projects RLS/columns जाँचें।"}, status_code=400)


@app.post("/api/projects/{project_id}/script")
async def generate_script(project_id: str, request: Request):
    user, error = require_user(request)
    if error:
        return error
    token = request.cookies.get("akram_session")
    from app.services.free_ai import FreeAIError
    try:
        projects = sb_request(
            f"/rest/v1/comedy_projects?id=eq.{urllib.parse.quote(project_id)}&user_id=eq.{urllib.parse.quote(user['id'])}&select=id,title,topic,language,duration_seconds",
            token,
        )
        if not projects:
            return JSONResponse({"success": False, "message": "Project नहीं मिला या अनुमति नहीं है।"}, status_code=404)
        project = projects[0]
        body = await request.json()
        provider = str(body.get("provider", "auto")).lower()
        if provider == "offline":
            draft = make_script(project.get("topic") or project["title"], project.get("language") or "Hindi", project.get("duration_seconds") or 60)
            scenes = draft["scenes"]
            source = "offline"
        else:
            from app.services.free_ai import generate_script as generate_free_script
            draft = generate_free_script(
                project.get("topic") or project["title"],
                project.get("language") or "Hindi",
                project.get("duration_seconds") or 60,
                provider,
            )
            scenes = draft["scenes"]
            source = draft.get("provider", provider)
            draft["script"] = "\\n\\n".join(
                f"Scene {scene['scene_number']}: {scene['dialogue']}" for scene in scenes
            )
        clean_scenes = [
            {"project_id": project_id, "scene_number": i,
             "dialogue": str(scene.get("dialogue", "")),
             "visual_prompt": str(scene.get("visual_prompt", "")),
             "duration_seconds": int(scene.get("duration_seconds", 8))}
            for i, scene in enumerate(scenes, 1)
        ]
        if not clean_scenes:
            return JSONResponse({"success": False, "message": "AI ने कोई usable scene नहीं बनाया।"}, status_code=502)
        sb_request(f"/rest/v1/comedy_scenes?project_id=eq.{urllib.parse.quote(project_id)}", token, "DELETE")
        sb_request("/rest/v1/comedy_scenes", token, "POST", clean_scenes)
        draft["provider"] = source
        return {"success": True, "script": draft}
    except FreeAIError as exc:
        return JSONResponse({"success": False, "message": str(exc)}, status_code=503)
    except Exception:
        return JSONResponse({"success": False, "message": "Script सेव नहीं हुई। comedy_scenes की RLS और permissions जाँचें।"}, status_code=400)


@app.get("/api/projects/{project_id}/script")
async def get_project_script(project_id: str, request: Request):
    user, error = require_user(request)
    if error:
        return error
    token = request.cookies.get("akram_session")
    try:
        projects = sb_request(
            f"/rest/v1/comedy_projects?id=eq.{urllib.parse.quote(project_id)}&user_id=eq.{urllib.parse.quote(user['id'])}&select=id,title,topic,language,duration_seconds",
            token,
        )
        if not projects:
            return JSONResponse({"success": False, "message": "Project नहीं मिला या अनुमति नहीं है।"}, status_code=404)
        scenes = sb_request(
            f"/rest/v1/comedy_scenes?project_id=eq.{urllib.parse.quote(project_id)}&select=scene_number,dialogue,visual_prompt,duration_seconds&order=scene_number.asc",
            token,
        )
        return {"success": True, "project": projects[0], "scenes": scenes or []}
    except Exception:
        return JSONResponse({"success": False, "message": "Saved script लोड नहीं हुई।"}, status_code=400)


@app.put("/api/projects/{project_id}/script")
async def update_project_script(project_id: str, request: Request):
    user, error = require_user(request)
    if error:
        return error
    token = request.cookies.get("akram_session")
    try:
        projects = sb_request(
            f"/rest/v1/comedy_projects?id=eq.{urllib.parse.quote(project_id)}&user_id=eq.{urllib.parse.quote(user['id'])}&select=id",
            token,
        )
        if not projects:
            return JSONResponse({"success": False, "message": "Project नहीं मिला या अनुमति नहीं है।"}, status_code=404)
        body = await request.json()
        scenes = body.get("scenes")
        if not isinstance(scenes, list) or not scenes or len(scenes) > 100:
            return JSONResponse({"success": False, "message": "कम से कम 1 और अधिकतम 100 scenes रखें।"}, status_code=400)
        clean_scenes = []
        for index, scene in enumerate(scenes, start=1):
            if not isinstance(scene, dict):
                return JSONResponse({"success": False, "message": f"Scene {index} गलत है।"}, status_code=400)
            dialogue = str(scene.get("dialogue", "")).strip()[:12000]
            visual_prompt = str(scene.get("visual_prompt", "")).strip()[:2000]
            try:
                duration = int(scene.get("duration_seconds", 5))
            except (TypeError, ValueError):
                duration = 5
            if not dialogue or duration < 1 or duration > 600:
                return JSONResponse({"success": False, "message": f"Scene {index} में dialogue और 1–600 सेकंड की अवधि जरूरी है।"}, status_code=400)
            clean_scenes.append({
                "project_id": project_id,
                "scene_number": index,
                "dialogue": dialogue,
                "visual_prompt": visual_prompt,
                "duration_seconds": duration,
            })
        sb_request(f"/rest/v1/comedy_scenes?project_id=eq.{urllib.parse.quote(project_id)}", token, "DELETE")
        saved = sb_request("/rest/v1/comedy_scenes", token, "POST", clean_scenes)
        return {"success": True, "scenes_saved": len(saved or clean_scenes), "scenes": clean_scenes}
    except Exception:
        return JSONResponse({"success": False, "message": "Script सेव नहीं हुई। Supabase comedy_scenes की RLS और permissions जाँचें।"}, status_code=400)


@app.get("/api/projects/{project_id}/characters")
async def list_project_characters(project_id: str, request: Request):
    user, error = require_user(request)
    if error:
        return error
    token = request.cookies.get("akram_session")
    try:
        projects = sb_request(
            f"/rest/v1/comedy_projects?id=eq.{urllib.parse.quote(project_id)}&user_id=eq.{urllib.parse.quote(user['id'])}&select=id",
            token,
        )
        if not projects:
            return JSONResponse({"success": False, "message": "Project नहीं मिला या अनुमति नहीं है।"}, status_code=404)
        rows = sb_request(
            f"/rest/v1/comedy_characters?project_id=eq.{urllib.parse.quote(project_id)}&user_id=eq.{urllib.parse.quote(user['id'])}&select=id,name,role,description,voice,image_url,created_at&order=created_at.asc",
            token,
        )
        return {"success": True, "characters": rows or []}
    except Exception:
        return JSONResponse({"success": False, "message": "Characters लोड नहीं हुए। Supabase migration लागू करें।"}, status_code=400)


@app.post("/api/projects/{project_id}/characters")
async def create_project_character(project_id: str, request: Request):
    user, error = require_user(request)
    if error:
        return error
    token = request.cookies.get("akram_session")
    try:
        projects = sb_request(
            f"/rest/v1/comedy_projects?id=eq.{urllib.parse.quote(project_id)}&user_id=eq.{urllib.parse.quote(user['id'])}&select=id",
            token,
        )
        if not projects:
            return JSONResponse({"success": False, "message": "Project नहीं मिला या अनुमति नहीं है।"}, status_code=404)
        data = await request.json()
        name = str(data.get("name", "")).strip()[:80]
        if not name:
            return JSONResponse({"success": False, "message": "Character का नाम जरूरी है।"}, status_code=400)
        allowed = {"hi-IN-MadhurNeural", "hi-IN-SwaraNeural", "ur-PK-AsadNeural", "ur-PK-UzmaNeural", "en-IN-PrabhatNeural", "en-IN-NeerjaNeural", "pa-IN-GurpreetNeural", "pa-IN-OjaswiNeural"}
        voice = str(data.get("voice", "hi-IN-MadhurNeural"))
        if voice not in allowed:
            voice = "hi-IN-MadhurNeural"
        payload = {
            "user_id": user["id"], "project_id": project_id, "name": name,
            "role": str(data.get("role", "Supporting"))[:40],
            "description": str(data.get("description", ""))[:3000],
            "voice": voice, "image_url": str(data.get("image_url", ""))[:1500],
        }
        rows = sb_request("/rest/v1/comedy_characters", token, "POST", payload)
        return {"success": True, "character": rows[0]}
    except Exception:
        return JSONResponse({"success": False, "message": "Character सेव नहीं हुआ। Supabase migration और RLS जाँचें।"}, status_code=400)


@app.put("/api/projects/{project_id}/characters/{character_id}")
async def update_project_character(project_id: str, character_id: str, request: Request):
    user, error = require_user(request)
    if error:
        return error
    token = request.cookies.get("akram_session")
    try:
        projects = sb_request(
            f"/rest/v1/comedy_projects?id=eq.{urllib.parse.quote(project_id)}&user_id=eq.{urllib.parse.quote(user['id'])}&select=id",
            token,
        )
        if not projects:
            return JSONResponse({"success": False, "message": "Project नहीं मिला या अनुमति नहीं है।"}, status_code=404)
        data = await request.json()
        name = str(data.get("name", "")).strip()[:80]
        if not name:
            return JSONResponse({"success": False, "message": "Character का नाम जरूरी है।"}, status_code=400)
        allowed = {"hi-IN-MadhurNeural", "hi-IN-SwaraNeural", "ur-PK-AsadNeural", "ur-PK-UzmaNeural", "en-IN-PrabhatNeural", "en-IN-NeerjaNeural", "pa-IN-GurpreetNeural", "pa-IN-OjaswiNeural"}
        voice = str(data.get("voice", "hi-IN-MadhurNeural"))
        if voice not in allowed:
            voice = "hi-IN-MadhurNeural"
        payload = {
            "name": name, "role": str(data.get("role", "Supporting"))[:40],
            "description": str(data.get("description", ""))[:3000],
            "voice": voice, "image_url": str(data.get("image_url", ""))[:1500],
            "updated_at": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(),
        }
        rows = sb_request(
            f"/rest/v1/comedy_characters?id=eq.{urllib.parse.quote(character_id)}&project_id=eq.{urllib.parse.quote(project_id)}&user_id=eq.{urllib.parse.quote(user['id'])}",
            token, "PATCH", payload,
        )
        if not rows:
            return JSONResponse({"success": False, "message": "Character नहीं मिला।"}, status_code=404)
        return {"success": True, "character": rows[0]}
    except Exception:
        return JSONResponse({"success": False, "message": "Character अपडेट नहीं हुआ।"}, status_code=400)


@app.delete("/api/projects/{project_id}/characters/{character_id}")
async def delete_project_character(project_id: str, character_id: str, request: Request):
    user, error = require_user(request)
    if error:
        return error
    token = request.cookies.get("akram_session")
    try:
        rows = sb_request(
            f"/rest/v1/comedy_characters?id=eq.{urllib.parse.quote(character_id)}&project_id=eq.{urllib.parse.quote(project_id)}&user_id=eq.{urllib.parse.quote(user['id'])}",
            token, "DELETE",
        )
        return {"success": True, "deleted": bool(rows)}
    except Exception:
        return JSONResponse({"success": False, "message": "Character हटाया नहीं जा सका।"}, status_code=400)


@app.post("/api/projects/{project_id}/music")
async def upload_project_music(project_id: str, request: Request, music: UploadFile = File(...)):
    user, error = require_user(request)
    if error:
        return error
    token = request.cookies.get("akram_session")
    try:
        projects = sb_request(
            f"/rest/v1/comedy_projects?id=eq.{urllib.parse.quote(project_id)}&user_id=eq.{urllib.parse.quote(user['id'])}&select=id",
            token,
        )
        if not projects:
            return JSONResponse({"success": False, "message": "Project नहीं मिला या अनुमति नहीं है।"}, status_code=404)
        extension = Path(music.filename or "").suffix.lower()
        if extension not in {".mp3", ".wav", ".m4a", ".ogg", ".aac"}:
            return JSONResponse({"success": False, "message": "केवल MP3, WAV, M4A, OGG या AAC music file स्वीकार है।"}, status_code=400)
        content = await music.read()
        if not content or len(content) > 15 * 1024 * 1024:
            return JSONResponse({"success": False, "message": "Music file खाली है या 15 MB से बड़ी है।"}, status_code=400)
        object_path = f"{user['id']}/{project_id}/background_music{extension}"
        upload_object(SUPABASE_URL, SUPABASE_KEY, token, object_path, content, music.content_type or "audio/mpeg")
        folder = BASE_DIR / "output" / project_id
        folder.mkdir(parents=True, exist_ok=True)
        target = folder / ("background_music" + extension)
        for previous in folder.glob("background_music.*"):
            if previous != target and previous.is_file():
                previous.unlink()
        target.write_bytes(content)
        return {"success": True, "filename": target.name, "message": "Background music Supabase Cloud में सुरक्षित सेव हो गया।"}
    except Exception:
        return JSONResponse({"success": False, "message": "Music upload नहीं हो पाया।"}, status_code=400)


@app.post("/api/projects/{project_id}/render")
async def render_project(project_id: str, request: Request):
    user, error = require_user(request)
    if error:
        return error
    token = request.cookies.get("akram_session")
    try:
        projects = sb_request(
            f"/rest/v1/comedy_projects?id=eq.{urllib.parse.quote(project_id)}&user_id=eq.{urllib.parse.quote(user['id'])}&select=id,title,quality,duration_seconds",
            token,
        )
        if not projects:
            return JSONResponse({"success": False, "message": "Project नहीं मिला।"}, status_code=404)
        scenes = sb_request(
            f"/rest/v1/comedy_scenes?project_id=eq.{urllib.parse.quote(project_id)}&select=scene_number,dialogue,visual_prompt,duration_seconds&order=scene_number.asc",
            token,
        )
        if not scenes:
            return JSONResponse({"success": False, "message": "पहले Script Generate करें।"}, status_code=400)
        render_options = await request.json()
        selected_voice = str(render_options.get("voice", "hi-IN-MadhurNeural"))[:80]
        output_folder = BASE_DIR / "output" / project_id
        output_folder.mkdir(parents=True, exist_ok=True)
        music_files = list(output_folder.glob("background_music.*"))
        music_path = str(music_files[0]) if music_files else None
        if not music_path:
            for extension in (".mp3", ".wav", ".m4a", ".ogg", ".aac"):
                object_path = f"{user['id']}/{project_id}/background_music{extension}"
                try:
                    music_bytes = download_object(SUPABASE_URL, SUPABASE_KEY, token, object_path)
                    cached_music = output_folder / ("background_music" + extension)
                    cached_music.write_bytes(music_bytes)
                    music_path = str(cached_music)
                    break
                except StorageError:
                    continue
        character_voices = {}
        try:
            saved_characters = sb_request(
                f"/rest/v1/comedy_characters?project_id=eq.{urllib.parse.quote(project_id)}&user_id=eq.{urllib.parse.quote(user['id'])}&select=name,voice",
                token,
            )
            character_voices = {item["name"]: item["voice"] for item in (saved_characters or [])}
        except Exception:
            # Existing projects can still render if the optional character migration has not been applied.
            character_voices = {}
        path = await run_in_threadpool(
            render_video, project_id, projects[0]["title"], scenes,
            projects[0].get("quality") or "1080p",
            projects[0].get("duration_seconds") or 60,
            selected_voice, music_path, character_voices,
        )
        subtitle_path = path.parent / "subtitles.srt"
        upload_object(SUPABASE_URL, SUPABASE_KEY, token,
                      f"{user['id']}/{project_id}/final_video.mp4",
                      path.read_bytes(), "video/mp4")
        if subtitle_path.is_file():
            upload_object(SUPABASE_URL, SUPABASE_KEY, token,
                          f"{user['id']}/{project_id}/subtitles.srt",
                          subtitle_path.read_bytes(), "application/x-subrip")
        return {"success": True, "download_url": f"/api/projects/{project_id}/download", "subtitle_url": f"/api/projects/{project_id}/subtitles", "filename": path.name, "storage": "Supabase Cloud"}
    except Exception as exc:
        return JSONResponse({"success": False, "message": str(exc)[:700]}, status_code=400)


@app.get("/api/projects/{project_id}/subtitles")
async def download_project_subtitles(project_id: str, request: Request):
    user, error = require_user(request)
    if error:
        return error
    token = request.cookies.get("akram_session")
    try:
        projects = sb_request(
            f"/rest/v1/comedy_projects?id=eq.{urllib.parse.quote(project_id)}&user_id=eq.{urllib.parse.quote(user['id'])}&select=id",
            token,
        )
        if not projects:
            return JSONResponse({"success": False, "message": "Subtitles उपलब्ध नहीं हैं।"}, status_code=404)
        content = download_object(SUPABASE_URL, SUPABASE_KEY, token,
                                  f"{user['id']}/{project_id}/subtitles.srt")
        return Response(content, media_type="application/x-subrip",
                        headers={"Content-Disposition": 'attachment; filename="AKRAM-COMEDY.srt"'})
    except Exception:
        return JSONResponse({"success": False, "message": "Subtitles डाउनलोड नहीं हुए।"}, status_code=400)


@app.get("/api/projects/{project_id}/download")
async def download_project(project_id: str, request: Request):
    user, error = require_user(request)
    if error:
        return error
    token = request.cookies.get("akram_session")
    try:
        projects = sb_request(
            f"/rest/v1/comedy_projects?id=eq.{urllib.parse.quote(project_id)}&user_id=eq.{urllib.parse.quote(user['id'])}&select=id",
            token,
        )
        if not projects:
            return JSONResponse({"success": False, "message": "वीडियो उपलब्ध नहीं है।"}, status_code=404)
        content = download_object(SUPABASE_URL, SUPABASE_KEY, token,
                                  f"{user['id']}/{project_id}/final_video.mp4")
        return Response(content, media_type="video/mp4",
                        headers={"Content-Disposition": 'attachment; filename="AKRAM-COMEDY.mp4"'})
    except Exception:
        return JSONResponse({"success": False, "message": "डाउनलोड नहीं हो पाया।"}, status_code=400)


# AKRAM_AI_PROVIDER_ROUTES_V1
from fastapi import HTTPException as _AIHTTPException

async def _ai_auth(request):
    import inspect
    result = current_user(request)
    if inspect.isawaitable(result):
        result = await result
    if not result:
        raise _AIHTTPException(status_code=401, detail="Please log in.")
    return result

@app.get("/api/ai/status")
async def ai_status(request: Request):
    await _ai_auth(request)
    from app.services.free_ai import provider_status
    return {"configured": bool(os.getenv("OPENAI_API_KEY", "").strip()),
            "text_model": os.getenv("OPENAI_TEXT_MODEL", "not_verified"),
            "image_model": os.getenv("OPENAI_IMAGE_MODEL", "not_verified"),
            "free_providers": provider_status(),
            "features": {"script": True, "character_image": True,
                         "voice": "local_edge_tts_existing",
                         "lipsync": False, "cinematic_video": False}}

@app.post("/api/ai/script")
async def ai_script(request: Request):
    await _ai_auth(request)
    try:
        body = await request.json()
        topic = str(body.get("topic", "")).strip()[:1000]
        language = str(body.get("language", "Hindi")).strip()[:40]
        duration = int(body.get("duration_seconds", 60))
        if not topic:
            raise _AIHTTPException(status_code=400, detail="Topic is required.")
        if duration < 15 or duration > 1800:
            raise _AIHTTPException(status_code=400, detail="Duration must be 15 to 1800 seconds.")
        from app.services.ai_engine import generate_script
        return generate_script(topic, language, duration)
    except _AIHTTPException:
        raise
    except Exception as exc:
        raise _AIHTTPException(status_code=503, detail=str(exc))

@app.get("/api/projects/{project_id}/character-image/{filename}")
async def project_character_image(project_id: str, filename: str, request: Request):
    user, error = require_user(request)
    if error:
        return error
    token = request.cookies.get("akram_session")
    safe = Path(filename).name
    if safe != filename or not safe.lower().endswith(".png"):
        raise _AIHTTPException(status_code=400, detail="Invalid image name.")
    projects = sb_request(
        f"/rest/v1/comedy_projects?id=eq.{urllib.parse.quote(project_id)}&user_id=eq.{urllib.parse.quote(user['id'])}&select=id",
        token,
    )
    if not projects:
        raise _AIHTTPException(status_code=404, detail="Project not found.")
    try:
        content = download_object(SUPABASE_URL, SUPABASE_KEY, token,
                                  f"{user['id']}/{project_id}/characters/{safe}")
        return Response(content, media_type="image/png",
                        headers={"Cache-Control": "private, max-age=3600"})
    except StorageError as exc:
        raise _AIHTTPException(status_code=404, detail=str(exc))

@app.post("/api/ai/character-image")
async def ai_character_image(request: Request):
    user, error = require_user(request)
    if error:
        return error
    token = request.cookies.get("akram_session")
    try:
        body = await request.json()
        project_id = str(body.get("project_id", "")).strip()
        prompt = str(body.get("prompt", "")).strip()[:2000]
        if len(prompt) < 5:
            raise _AIHTTPException(status_code=400, detail="Character description is required.")
        if not project_id:
            raise _AIHTTPException(status_code=400, detail="Please select a project first.")
        projects = sb_request(
            f"/rest/v1/comedy_projects?id=eq.{urllib.parse.quote(project_id)}&user_id=eq.{urllib.parse.quote(user['id'])}&select=id",
            token,
        )
        if not projects:
            raise _AIHTTPException(status_code=404, detail="Project not found or not owned by you.")
        from app.services.ai_engine import generate_character_image
        generated = generate_character_image(prompt)
        image_bytes = Path(generated["path"]).read_bytes()
        filename = Path(generated["filename"]).name
        object_path = f"{user['id']}/{project_id}/characters/{filename}"
        upload_object(SUPABASE_URL, SUPABASE_KEY, token, object_path, image_bytes, "image/png")
        image_url = f"/api/projects/{project_id}/character-image/{filename}"
        return {"success": True, "filename": filename, "url": image_url,
                "storage": "Supabase Cloud",
                "message": "Image Cloud में सेव है। Character Form में URL भरकर Save Character करें।"}
    except _AIHTTPException:
        raise
    except Exception as exc:
        raise _AIHTTPException(status_code=503, detail=str(exc))

