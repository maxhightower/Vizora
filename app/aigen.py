"""AI image-generation pipeline.

This is a STUB. It writes an SVG placeholder so the feed works end-to-end with
no external dependencies. To make it real, replace `generate()` with a call to
an image-gen API (Flux / SDXL / DALL-E) or a local Stable Diffusion backend
(ComfyUI / Automatic1111) and write the returned bytes to IMAGES_DIR.
"""
import hashlib
import uuid
from datetime import datetime, timezone

from .config import IMAGES_DIR


def _color_from(text: str, salt: str) -> str:
    digest = hashlib.sha256((salt + text).encode()).hexdigest()
    return f"#{digest[:6]}"


def _placeholder_svg(prompt: str) -> str:
    c1 = _color_from(prompt, "a")
    c2 = _color_from(prompt, "b")
    safe = (prompt or "untitled").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="768" height="768" viewBox="0 0 768 768">
  <defs>
    <linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="{c1}"/>
      <stop offset="1" stop-color="{c2}"/>
    </linearGradient>
  </defs>
  <rect width="768" height="768" fill="url(#g)"/>
  <text x="50%" y="48%" fill="#ffffff" font-family="sans-serif" font-size="28"
        text-anchor="middle" opacity="0.9">stub generation</text>
  <text x="50%" y="55%" fill="#ffffff" font-family="sans-serif" font-size="20"
        text-anchor="middle" opacity="0.75">{safe}</text>
</svg>"""


async def generate(prompt: str) -> str:
    """Generate an image for `prompt` and return its filename under IMAGES_DIR."""
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    filename = f"gen-{stamp}-{uuid.uuid4().hex[:8]}.svg"
    (IMAGES_DIR / filename).write_text(_placeholder_svg(prompt), encoding="utf-8")
    return filename
