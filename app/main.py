from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import aigen, db
from .browser import BrowserNotOpen, controller
from .config import IMAGES_DIR, STATIC_DIR, ensure_dirs


@asynccontextmanager
async def lifespan(app: FastAPI):
    ensure_dirs()
    db.init_db()
    yield
    await controller.close()


app = FastAPI(title="Vizora", lifespan=lifespan)


class OpenRequest(BaseModel):
    url: str


class GenerateRequest(BaseModel):
    prompt: str


@app.get("/api/items")
def get_items():
    return db.list_items()


@app.post("/api/browser/open")
async def open_browser(req: OpenRequest):
    url = req.url if "://" in req.url else f"https://{req.url}"
    try:
        return await controller.open(url)
    except Exception as exc:  # surface Playwright/launch errors to the UI
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/capture")
async def capture():
    try:
        result = await controller.capture()
    except BrowserNotOpen as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
    return db.add_item(
        kind="capture",
        image_file=result["image_file"],
        title=result["title"],
        source_url=result["source_url"],
        metadata={"images": result["images"]},
    )


@app.post("/api/generate")
async def generate(req: GenerateRequest):
    filename = await aigen.generate(req.prompt)
    return db.add_item(
        kind="generated",
        image_file=filename,
        title=req.prompt[:80],
        prompt=req.prompt,
    )


@app.delete("/api/items/{item_id}")
def delete(item_id: int):
    image_file = db.delete_item(item_id)
    if image_file is None:
        raise HTTPException(status_code=404, detail="Item not found")
    (IMAGES_DIR / image_file).unlink(missing_ok=True)
    return {"deleted": item_id}


@app.get("/")
def index():
    return FileResponse(STATIC_DIR / "index.html")


# Serve stored images and the frontend assets.
ensure_dirs()
app.mount("/images", StaticFiles(directory=IMAGES_DIR), name="images")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
