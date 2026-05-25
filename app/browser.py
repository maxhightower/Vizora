"""Headed Playwright browser the user drives manually; Vizora harvests on demand.

The browser runs as a real, visible Chromium window. You navigate it yourself
(scroll, click, log in); when you hit "Capture" in the Vizora UI the backend
screenshots whatever page is active and extracts the image URLs it loaded.
"""
import asyncio
import uuid
from datetime import datetime, timezone
from typing import Any, Optional

from .config import BROWSER_PROFILE_DIR, IMAGES_DIR

# Collect images at least this large (px) to skip icons/spacers/tracking pixels.
MIN_IMAGE_DIM = 200

_EXTRACT_JS = """
(min) => Array.from(document.images)
    .filter(img => img.naturalWidth >= min && img.naturalHeight >= min)
    .map(img => ({
        src: img.currentSrc || img.src,
        width: img.naturalWidth,
        height: img.naturalHeight,
        alt: img.alt || null,
    }))
"""


class BrowserNotOpen(Exception):
    pass


class BrowserController:
    """Owns a single persistent, headed Chromium context for the session."""

    def __init__(self) -> None:
        self._pw = None
        self._context = None
        self._page = None
        self._lock = asyncio.Lock()

    @property
    def is_open(self) -> bool:
        return self._context is not None

    async def _ensure(self) -> None:
        if self._context is not None:
            return
        # Imported lazily so the rest of the app runs before `playwright install`.
        from playwright.async_api import async_playwright

        self._pw = await async_playwright().start()
        # launch_persistent_context keeps cookies/logins in BROWSER_PROFILE_DIR.
        # Pass channel="chrome" instead of bundled Chromium to reuse a local Chrome.
        self._context = await self._pw.chromium.launch_persistent_context(
            user_data_dir=str(BROWSER_PROFILE_DIR),
            headless=False,
            viewport={"width": 1280, "height": 900},
        )
        self._context.on("page", self._on_page)
        pages = self._context.pages
        self._page = pages[0] if pages else await self._context.new_page()

    def _on_page(self, page) -> None:
        # Track the most recently opened tab as the active capture target.
        self._page = page
        page.on("close", lambda _: self._forget(page))

    def _forget(self, page) -> None:
        if self._page is page:
            remaining = [p for p in (self._context.pages if self._context else []) if p is not page]
            self._page = remaining[-1] if remaining else None

    def _active_page(self):
        if self._context is None:
            raise BrowserNotOpen("Browser is not open. Open it first.")
        if self._page is None or self._page.is_closed():
            pages = [p for p in self._context.pages if not p.is_closed()]
            if not pages:
                raise BrowserNotOpen("No open pages to capture.")
            self._page = pages[-1]
        return self._page

    async def open(self, url: str) -> dict[str, Any]:
        async with self._lock:
            await self._ensure()
            page = self._page or await self._context.new_page()
            await page.goto(url, wait_until="domcontentloaded")
            self._page = page
            return {"url": page.url, "title": await page.title()}

    async def capture(self, full_page: bool = True) -> dict[str, Any]:
        async with self._lock:
            page = self._active_page()
            stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
            filename = f"capture-{stamp}-{uuid.uuid4().hex[:8]}.png"
            await page.screenshot(path=str(IMAGES_DIR / filename), full_page=full_page)
            try:
                images = await page.evaluate(_EXTRACT_JS, MIN_IMAGE_DIM)
            except Exception:
                images = []
            return {
                "image_file": filename,
                "title": await page.title(),
                "source_url": page.url,
                "images": images,
            }

    async def close(self) -> None:
        async with self._lock:
            if self._context is not None:
                await self._context.close()
                self._context = None
                self._page = None
            if self._pw is not None:
                await self._pw.stop()
                self._pw = None


controller = BrowserController()
