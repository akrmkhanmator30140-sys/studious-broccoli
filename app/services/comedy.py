import asyncio
import json
import re
import shutil
import subprocess
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

BASE_DIR = Path(__file__).resolve().parents[2]
OUTPUT_DIR = BASE_DIR / "output"
ASSETS_DIR = BASE_DIR / "assets"


def _font(size: int, bold: bool = False):
    candidates = [
        r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for item in candidates:
        try:
            return ImageFont.truetype(item, size)
        except OSError:
            pass
    return ImageFont.load_default()


def make_script(topic: str, language: str, duration_seconds: int):
    # Offline starter script builder. It does not claim to be a cloud LLM.
    topic = topic.strip()
    minutes = max(0.5, duration_seconds / 60)
    scene_count = max(3, min(18, round(minutes * 2)))
    roles = [
        ("दोस्त 1", "सीधा-सादा लेकिन मजेदार"),
        ("दोस्त 2", "जुगाड़ू और हाजिरजवाब"),
    ]
    openings = [
        f"आज की कहानी का विषय है: {topic}.",
        "दोनों दोस्तों ने सोचा कि आज कुछ बड़ा करेंगे।",
        "लेकिन योजना शुरू होते ही गड़बड़ हो गई।",
        "पहला बोला: भाई, यह तो आसान होना था!",
        "दूसरा बोला: आसान था, बस हमने मुश्किल बना दिया।",
        "आखिर में दोनों ने सीखा कि जल्दबाजी से बेहतर है समझदारी।",
    ]
    scenes = []
    for i in range(scene_count):
        line = openings[i % len(openings)]
        if i == 0:
            dialogue = f"दोस्त 1: {line}\nदोस्त 2: चल, आज {topic} पर कुछ नया करते हैं!"
        elif i == scene_count - 1:
            dialogue = "दोस्त 1: आज की सीख क्या मिली?\nदोस्त 2: अगली बार पहले सोचेंगे, फिर जुगाड़ लगाएंगे!"
        else:
            dialogue = (
                f"दोस्त 1: {line}\n"
                f"दोस्त 2: अरे भाई, मेरे पास इसका एक जबरदस्त जुगाड़ है!\n"
                "दोस्त 1: पिछली बार भी तेरे जुगाड़ से ही गड़बड़ हुई थी!"
            )
        scenes.append({
            "scene_number": i + 1,
            "dialogue": dialogue,
            "visual_prompt": f"दो भारतीय दोस्तों की साफ-सुथरी हल्की-फुल्की कॉमेडी, विषय: {topic}, दृश्य {i+1}",
            "duration_seconds": max(5, duration_seconds // scene_count),
        })
    return {
        "title": (topic[:70] or "Comedy Project"),
        "language": language,
        "scenes": scenes,
        "script": "\n\n".join(f"सीन {s['scene_number']}\n{s['dialogue']}" for s in scenes),
        "notice": "यह ऑफलाइन शुरुआती स्क्रिप्ट ड्राफ्ट है। बेहतर AI लेखन के लिए बाद में वैध AI API जोड़ी जा सकती है।",
    }


def _draw_scene(path: Path, title: str, dialogue: str, scene_no: int, total: int):
    image = Image.new("RGB", (1920, 1080), (7, 23, 16))
    draw = ImageDraw.Draw(image)
    gold = (232, 202, 112)
    white = (245, 245, 238)
    draw.rounded_rectangle((70, 65, 1850, 1015), radius=38, fill=(16, 41, 30), outline=(201, 168, 76), width=5)
    draw.text((125, 115), "AKRAM AI COMEDY STUDIO", font=_font(42, True), fill=gold)
    draw.text((125, 210), title[:90], font=_font(54, True), fill=white)
    draw.line((125, 300, 1790, 300), fill=(128, 107, 54), width=3)
    y = 390
    for paragraph in dialogue.splitlines():
        wrapped = textwrap.wrap(paragraph, width=42) or [""]
        for line in wrapped:
            draw.text((145, y), line, font=_font(43), fill=white)
            y += 75
            if y > 830:
                break
        y += 25
        if y > 830:
            break
    draw.text((145, 920), f"SCENE {scene_no} / {total}", font=_font(28, True), fill=gold)
    image.save(path)


async def _make_voice(text: str, path: Path, voice: str):
    import edge_tts
    communicate = edge_tts.Communicate(text=text, voice=voice)
    await communicate.save(str(path))


async def _make_character_voice(lines: list[str], output_path: Path, voice_map: dict, default_voice: str, ffmpeg: str, work_dir: Path):
    import edge_tts
    parts_dir = work_dir / "voice_parts"
    parts_dir.mkdir(parents=True, exist_ok=True)
    part_paths = []
    for index, line in enumerate(lines, start=1):
        line = line.strip()
        if not line:
            continue
        speaker, separator, spoken = line.partition(":")
        selected_voice = voice_map.get(speaker.strip(), default_voice) if separator else default_voice
        text_to_speak = spoken.strip() if separator else line
        if not text_to_speak:
            continue
        part_path = parts_dir / f"line_{index:04d}.mp3"
        await edge_tts.Communicate(text=text_to_speak, voice=selected_voice).save(str(part_path))
        part_paths.append(part_path)
    if not part_paths:
        await edge_tts.Communicate(text="वीडियो में आपका स्वागत है।", voice=default_voice).save(str(output_path))
        return
    concat_file = work_dir / "voice_parts.txt"
    with concat_file.open("w", encoding="utf-8") as handle:
        for part in part_paths:
            handle.write(f"file '{part.as_posix()}'\\n")
    result = subprocess.run(
        [ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_file), "-c", "copy", str(output_path)],
        capture_output=True, text=True,
    )
    if result.returncode != 0:
        raise RuntimeError("Character voice audio merge failed: " + (result.stderr[-800:] or "unknown error"))


def render_video(project_id: str, title: str, scenes: list, quality: str = "1080p", duration_seconds: int = 60, voice: str = "hi-IN-MadhurNeural", background_music: str | None = None, character_voices: dict | None = None):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    project_dir = OUTPUT_DIR / str(project_id)
    project_dir.mkdir(parents=True, exist_ok=True)

    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("FFmpeg नहीं मिला। Windows में FFmpeg install करके PATH में जोड़ें।")
    try:
        import edge_tts  # noqa: F401
    except ImportError:
        raise RuntimeError("Voice बनाने के लिए edge-tts install करें: python -m pip install edge-tts")

    allowed_voices = {"hi-IN-MadhurNeural", "hi-IN-SwaraNeural", "ur-PK-AsadNeural", "ur-PK-UzmaNeural", "en-IN-PrabhatNeural", "en-IN-NeerjaNeural", "pa-IN-GurpreetNeural", "pa-IN-OjaswiNeural"}
    if voice not in allowed_voices:
        voice = "hi-IN-MadhurNeural"
    if not scenes:
        raise RuntimeError("पहले Script में कम से कम एक Scene सेव करें।")
    all_lines = []
    for scene in scenes:
        all_lines.extend(str(scene.get("dialogue", "")).splitlines())
        all_lines.append("")
    audio_path = project_dir / "voice.mp3"
    safe_voice_map = character_voices if isinstance(character_voices, dict) else {}
    asyncio.run(_make_character_voice(all_lines, audio_path, safe_voice_map, voice, ffmpeg, project_dir))

    image_paths = []
    for index, scene in enumerate(scenes, start=1):
        frame = project_dir / f"scene_{index:03d}.png"
        _draw_scene(frame, title, scene.get("dialogue", ""), index, len(scenes))
        image_paths.append(frame)

    concat_path = project_dir / "frames.txt"
    seconds_per_scene = max(2, round(max(10, int(duration_seconds)) / max(1, len(scenes)), 2))
    with concat_path.open("w", encoding="utf-8") as f:
        for frame in image_paths:
            f.write(f"file '{frame.as_posix()}'\n")
            f.write(f"duration {seconds_per_scene}\n")
        f.write(f"file '{image_paths[-1].as_posix()}'\n")

    # Create a sidecar SRT subtitle file using the same scene timing as the slideshow.
    subtitle_path = project_dir / "subtitles.srt"
    def srt_time(value):
        millis = int(round(value * 1000))
        hours, millis = divmod(millis, 3600000)
        minutes, millis = divmod(millis, 60000)
        seconds, millis = divmod(millis, 1000)
        return f"{hours:02d}:{minutes:02d}:{seconds:02d},{millis:03d}"
    cursor = 0.0
    with subtitle_path.open("w", encoding="utf-8") as subtitle_file:
        for number, scene in enumerate(scenes, start=1):
            end = cursor + seconds_per_scene
            subtitle_file.write(f"{number}\\n{srt_time(cursor)} --> {srt_time(end)}\\n{scene.get('dialogue', '').strip()}\\n\\n")
            cursor = end

    output_path = project_dir / "final_video.mp4"
    scale = "3840:2160" if quality.startswith("4K") else ("1280:720" if quality == "720p" else "1920:1080")
    command = [
        ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_path),
        "-i", str(audio_path)
    ]
    if background_music and Path(background_music).is_file():
        command += [
            "-stream_loop", "-1", "-i", str(background_music),
            "-filter_complex", "[1:a]volume=1.0[voice];[2:a]volume=0.14[music];[voice][music]amix=inputs=2:duration=first:dropout_transition=2[audio]",
            "-map", "0:v", "-map", "[audio]"
        ]
    command += [
        "-vf", f"scale={scale}:force_original_aspect_ratio=decrease,pad={scale}:(ow-iw)/2:(oh-ih)/2",
        "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k", "-shortest", str(output_path)
    ]
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError("FFmpeg वीडियो बनाने में विफल रहा: " + (result.stderr[-1200:] or "अज्ञात त्रुटि"))
    return output_path
