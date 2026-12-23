import asyncio
import logging
import os
import secrets
from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from fastapi.responses import JSONResponse

from app.src.scripts.service_handler import ServiceHandler

# Set up logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)
service_handler = ServiceHandler()

SCRAPE_INTERVAL_SECONDS = 3 * 60 * 60

# The API token lives in a file (a Docker secret), never in the code, the image or an env var
TOKEN_FILE_ENV = "MANGA_API_TOKEN_FILE"
DEFAULT_TOKEN_FILE = "/run/secrets/manga_api_token"


def load_api_token() -> str:
    """Reads the token file. Raises RuntimeError if it's missing or empty, so the server won't start without auth."""
    path = os.environ.get(TOKEN_FILE_ENV, DEFAULT_TOKEN_FILE)
    try:
        with open(path, encoding="utf-8") as f:
            token = f.read().strip()
    except OSError as e:
        logger.error("API token file %s can't be read (%s). Refusing to start.", path, e.strerror or e)
        raise RuntimeError(f"API token file {path} can't be read") from e
    if not token:
        logger.error("API token file %s is empty. Refusing to start.", path)
        raise RuntimeError(f"API token file {path} is empty")
    return token


def require_token(request: Request) -> None:
    """Dependency for protected routes: expects 'Authorization: Bearer <token>'."""
    expected: str = request.app.state.api_token
    scheme, _, supplied = request.headers.get("Authorization", "").partition(" ")
    if scheme.lower() != "bearer" or not secrets.compare_digest(
        supplied.strip().encode(), expected.encode()
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid or missing token",
            headers={"WWW-Authenticate": "Bearer"},
        )


async def scheduled_scrape():
    """Scrape all mangas at startup and then every SCRAPE_INTERVAL_SECONDS."""
    while True:
        try:
            await asyncio.to_thread(service_handler.update_all_entries, "schedule")
        except Exception:
            logger.exception("Scheduled scrape failed")
        await asyncio.sleep(SCRAPE_INTERVAL_SECONDS)


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.api_token = load_api_token()
    task = asyncio.create_task(scheduled_scrape())
    yield
    task.cancel()


app = FastAPI(
    title="My Mangas API",
    description="API for all my favourite mangas created to be callable through an API",
    version="1.0.0",
    docs_url="/docs",  # Enable /docs for Swagger UI
    redoc_url=None,    # Disable /redoc (optional)
    lifespan=lifespan
)
origins = [
    "http://localhost",
    "http://192.x.x.x",
    "http://*:80",
    "http://*:8000",
    "http://*:443",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,  # Allows all origins
    allow_credentials=True,
    allow_methods=["*"],  # Allows all HTTP methods
    allow_headers=["*"],  # Allows all headers
)

# Disable the default root route
@app.get("/", include_in_schema=False)
def root():
    return JSONResponse(status_code=404, content={"message": "API Only"})

@app.get("/health", include_in_schema=False)
def health():
    return {"status": "ok"}

@app.get("/mangas", dependencies=[Depends(require_token)])
def get_mangas():
    return service_handler.get_all_entries()


@app.get("/mangas/{manga_name}", dependencies=[Depends(require_token)])
def get_manga(manga_name: str):
    return service_handler.retrieve_manga(manga_name)


@app.post("/mangas/{manga_name}", dependencies=[Depends(require_token)])
def add_manga(manga_name: str):
    return service_handler.create_entry(manga_name)

@app.delete("/mangas/{manga_name}", dependencies=[Depends(require_token)])
def remove_manga(manga_name: str):
    return service_handler.remove_manga(manga_name)

@app.put("/mangas", dependencies=[Depends(require_token)])
def update_mangas():
    return service_handler.update_all_entries("manual")
