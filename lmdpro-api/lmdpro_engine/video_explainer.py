"""Open-Source Video Explainer Storyboard & MP4 Renderer Engine for LMDpro.

Produces:
- Structured multi-scene Storyboard JSON (narration, on-screen bullets, layout cues, timing)
- Synchronized WebVTT (.vtt) subtitles
- Real 1280×720 H.264 MP4 explainer videos rendered with Pillow + ffmpeg (zero cloud fees!)
"""

from __future__ import annotations

import math
import re
import shutil
import subprocess
import tempfile
import textwrap
from pathlib import Path
from typing import Any, Dict, List, Optional

from PIL import Image, ImageDraw, ImageFont

from .pedagogy import analyze_source_material, extract_key_concepts
from .providers import FreeAgenticAIRouter

FONT_BOLD = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"
FONT_MONO = "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf"


def _load_font(path: str, size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default()


def generate_video_storyboard(
    title: str,
    source_text: str,
    target_seconds: int = 60,
    router: Optional[FreeAgenticAIRouter] = None,
) -> Dict[str, Any]:
    """Generate a crisp multi-scene explainer video storyboard + WebVTT captions."""
    router = router or FreeAgenticAIRouter()
    analysis = analyze_source_material(source_text)
    concepts = extract_key_concepts(source_text, limit=8) or ["Foundations", "Workflow", "Governance"]
    headings = analysis["detected_sections"][:3]

    ai_prompt = (
        f"Create a concise 5-scene educational explainer video storyboard for '{title}' (~{target_seconds}s).\n"
        f"Source excerpt:\n{source_text[:2800]}\n\n"
        "Return strict JSON: {title, scenes: [{scene_number, kind, headline, bullets (2-4 short strings), narration, duration_sec}]}"
    )
    ai_data = router.generate_json(
        prompt=ai_prompt,
        system="You are an educational motion-graphics director. Return ONLY valid JSON.",
    )
    if ai_data and isinstance(ai_data.get("scenes"), list) and ai_data["scenes"]:
        mode = "agentic_ai"
        scenes = ai_data["scenes"]
    else:
        mode = "deterministic_fallback"
        per = max(5, round(target_seconds / 5))
        scenes = [
            {
                "scene_number": 1,
                "kind": "hook",
                "headline": title,
                "bullets": [
                    f"Academic Tier: Level {analysis['metrics']['recommended_tier']}",
                    f"Core Focus: {', '.join(c.title() for c in concepts[:3])}",
                ],
                "narration": f"Welcome to LMDpro. In the next minute, you will master the core pillars of {title}.",
                "duration_sec": per,
            },
            {
                "scene_number": 2,
                "kind": "concept",
                "headline": headings[0] if headings else "Core Foundations",
                "bullets": [
                    f"Master key term: {concepts[0].title()}",
                    f"Connect theory to {', '.join(c.title() for c in concepts[1:3])}",
                    "Build structured mental models first",
                ],
                "narration": f"Start with {headings[0] if headings else 'the core foundations'}, focusing on how {concepts[0]} connects directly to real decisions.",
                "duration_sec": per,
            },
            {
                "scene_number": 3,
                "kind": "framework",
                "headline": "Structured Execution Framework",
                "bullets": [
                    "1. Assess current baseline & goals",
                    "2. Apply evidence-based methods",
                    "3. Verify outcomes with 80%+ mastery",
                ],
                "narration": "Follow a repeatable three-step loop: assess your baseline, apply proven frameworks, and verify measurable outcomes.",
                "duration_sec": per,
            },
            {
                "scene_number": 4,
                "kind": "practice",
                "headline": "Applied Workplace Scenario",
                "bullets": [
                    f"Primary Bloom focus: {', '.join(analysis['bloom_alignment']['primary_levels'][:2])}",
                    "Complete the guided lab & self-check",
                    "Discuss takeaways in the LMDpro Forum",
                ],
                "narration": "Now turn insight into habit with hands-on practice and peer discussion inside LMDpro.",
                "duration_sec": per,
            },
            {
                "scene_number": 5,
                "kind": "cta",
                "headline": "Ready to Go Deeper?",
                "bullets": [
                    "lmdpro.app/slides — 61 Tiered Courses",
                    "lmdpro.app/docs — Developer MCP / API / CLI / SDK",
                    "lmdpro.app/blog — 60 SEO Study Guides",
                ],
                "narration": "Continue your learning path right now at lmdpro.app.",
                "duration_sec": per,
            },
        ]

    # Build WebVTT captions
    vtt_lines = ["WEBVTT", ""]
    cursor = 0.0
    for idx, sc in enumerate(scenes, 1):
        dur = float(sc.get("duration_sec", 6))
        start_ts = _fmt_vtt(cursor)
        end_ts = _fmt_vtt(cursor + dur)
        vtt_lines.extend([str(idx), f"{start_ts} --> {end_ts}", sc.get("narration", sc.get("headline", "")), ""])
        cursor += dur

    return {
        "status": "success",
        "generation_mode": mode,
        "title": title,
        "total_duration_sec": round(cursor, 1),
        "scene_count": len(scenes),
        "scenes": scenes,
        "webvtt": "\n".join(vtt_lines),
        "ffmpeg_available": bool(shutil.which("ffmpeg")),
    }


def _fmt_vtt(sec: float) -> str:
    hrs = int(sec // 3600)
    mins = int((sec % 3600) // 60)
    rem = sec - hrs * 3600 - mins * 60
    return f"{hrs:02d}:{mins:02d}:{rem:06.3f}"


def _render_scene_frame(scene: Dict[str, Any], index: int, total: int, deck_title: str, out_path: Path) -> None:
    W, H = 1280, 720
    # Smooth teal executive gradient background
    img = Image.new("RGB", (W, H), (11, 29, 34))
    draw = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        r = int(10 + 18 * t)
        g = int(34 + 42 * (1 - abs(t - 0.35)))
        b = int(42 + 48 * (1 - t * 0.6))
        draw.line([(0, y), (W, y)], fill=(r, g, b))

    # Subtle accent bar & card panel
    draw.rectangle([0, 0, W, 8], fill=(79, 209, 197))
    draw.rounded_rectangle([64, 72, W - 64, H - 92], radius=24, fill=(14, 41, 49), outline=(79, 209, 197), width=2)

    f_badge = _load_font(FONT_BOLD, 18)
    f_title = _load_font(FONT_BOLD, 48)
    f_bullet = _load_font(FONT_REG, 30)
    f_foot = _load_font(FONT_MONO, 18)

    # Top pill & deck name
    kind = str(scene.get("kind", "lesson")).upper()
    draw.rounded_rectangle([104, 108, 320, 148], radius=20, fill=(24, 92, 108))
    draw.text((126, 117), f"SCENE {index}/{total} · {kind}", fill=(224, 247, 250), font=f_badge)
    draw.text((W - 460, 118), "LMDPRO EXPLAINER STUDIO", fill=(140, 195, 204), font=f_foot)

    # Wrapped headline
    headline = str(scene.get("headline", deck_title))
    hy = 186
    for ln in textwrap.wrap(headline, width=32)[:2]:
        draw.text((104, hy), ln, fill=(255, 255, 255), font=f_title)
        hy += 58

    # Divider accent line
    draw.rectangle([104, hy + 10, 260, hy + 16], fill=(212, 175, 55))

    # Bullets
    by = hy + 46
    for bullet in (scene.get("bullets") or [])[:4]:
        draw.ellipse([108, by + 11, 122, by + 25], fill=(79, 209, 197))
        for wl in textwrap.wrap(str(bullet), width=52)[:2]:
            draw.text((140, by), wl, fill=(225, 240, 243), font=f_bullet)
            by += 42
        by += 14

    # Footer progress bar + subtitle snippet
    narration = str(scene.get("narration", ""))[:95]
    draw.text((68, H - 68), narration, fill=(195, 222, 227), font=_load_font(FONT_REG, 20))
    prog_w = int((W - 128) * (index / max(1, total)))
    draw.rounded_rectangle([64, H - 28, W - 64, H - 16], radius=6, fill=(25, 58, 66))
    draw.rounded_rectangle([64, H - 28, 64 + prog_w, H - 16], radius=6, fill=(79, 209, 197))

    img.save(out_path, "PNG")


def render_explainer_mp4(
    storyboard: Dict[str, Any],
    output_mp4_path: str | Path,
    vtt_output_path: Optional[str | Path] = None,
) -> Dict[str, Any]:
    """Render a real 1280×720 H.264 MP4 video from a storyboard using Pillow + ffmpeg."""
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg not found in PATH.")

    scenes = storyboard.get("scenes") or []
    if not scenes:
        raise ValueError("Storyboard contains no scenes.")

    out_mp4 = Path(output_mp4_path)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as td:
        tdir = Path(td)
        concat_lines: List[str] = []
        last_img: Optional[Path] = None
        for idx, sc in enumerate(scenes, 1):
            frame_path = tdir / f"scene_{idx:02d}.png"
            _render_scene_frame(sc, idx, len(scenes), storyboard.get("title", "LMDpro"), frame_path)
            dur = max(2.0, float(sc.get("duration_sec", 6)))
            concat_lines.append(f"file '{frame_path}'\n")
            concat_lines.append(f"duration {dur:.2f}\n")
            last_img = frame_path
        if last_img:
            concat_lines.append(f"file '{last_img}'\n")
        concat_file = tdir / "slides.txt"
        concat_file.write_text("".join(concat_lines), encoding="utf-8")

        cmd = [
            ffmpeg, "-y",
            "-f", "concat", "-safe", "0", "-i", str(concat_file),
            "-vsync", "vfr", "-pix_fmt", "yuv420p",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "24",
            "-movflags", "+faststart",
            str(out_mp4),
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    vtt_saved = None
    if vtt_output_path and storyboard.get("webvtt"):
        vp = Path(vtt_output_path)
        vp.parent.mkdir(parents=True, exist_ok=True)
        vp.write_text(storyboard["webvtt"], encoding="utf-8")
        vtt_saved = str(vp)

    return {
        "status": "rendered",
        "output_mp4": str(out_mp4),
        "size_bytes": out_mp4.stat().st_size,
        "resolution": "1280x720",
        "codec": "h264 (yuv420p)",
        "scene_count": len(scenes),
        "duration_sec": storyboard.get("total_duration_sec"),
        "webvtt_path": vtt_saved,
    }
