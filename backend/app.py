"""
Auto Product Description Generator — FastAPI Backend
Entry point: initialises the FastAPI app and registers all routes.
"""

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from dotenv import load_dotenv
from routes.description import router as description_router
from routes.health import router as health_router
from routes.vision import router as vision_router
from pydantic import BaseModel
from typing import List, Optional
from pathlib import Path
import httpx
from bs4 import BeautifulSoup

# Load environment variables from project root (.env)
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

app = FastAPI(
    title="Auto Product Description Generator",
    description=(
        "A FastAPI service backed by a local LLM (Ollama) + Claude Vision API that accepts "
        "product specs or images and generates SEO-friendly product descriptions."
    ),
    version="2.0.0",
)

# ─── CORS ─────────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Routers ───────────────────────────────────────────────────────────────────
app.include_router(health_router, tags=["Health"])
app.include_router(description_router, prefix="/api", tags=["Description"])
app.include_router(vision_router, prefix="/api", tags=["Vision"])
app.mount("/frontend", StaticFiles(directory=str(Path(__file__).resolve().parent.parent / "frontend")), name="frontend")


# ─── Models ────────────────────────────────────────────────────────────────────
class ProductSpecs(BaseModel):
    name: str
    features: List[str]
    price: float
    seller: str
    ratings: float
    reviews: Optional[str] = None
    category: str
    audience: str
    tone: str
    length: Optional[int] = 300
    keywords: List[str]
    cta: str


class ProductLink(BaseModel):
    url: str


# ─── /generate (legacy endpoint kept for compatibility) ────────────────────────
OLLAMA_URL = "http://localhost:11434/api/generate"
DEFAULT_MODEL = "llama3"


@app.post("/generate")
async def generate_description(product: ProductSpecs):
    """
    Legacy endpoint: accepts full product specs and calls the local Ollama API.
    Prefer /api/generateDescription for new integrations.
    """
    prompt = (
        f"Write an SEO-friendly product description.\n"
        f"Product Name: {product.name}\n"
        f"Features: {', '.join(product.features)}\n"
        f"Price: {product.price}\n"
        f"Seller: {product.seller}\n"
        f"Ratings: {product.ratings}\n"
        f"Reviews: {product.reviews or 'N/A'}\n"
        f"Category: {product.category}\n"
        f"Audience: {product.audience}\n"
        f"Tone: {product.tone}\n"
        f"Length: approximately {product.length} words\n"
        f"Keywords: {', '.join(product.keywords)}\n"
        f"Call to Action: {product.cta}\n"
        f"\nReturn ONLY the product description, no preamble."
    )

    payload = {
        "model": DEFAULT_MODEL,
        "prompt": prompt,
        "stream": False,
        "options": {"num_predict": product.length * 2, "temperature": 0.75},
    }

    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(OLLAMA_URL, json=payload)
            response.raise_for_status()

        llm_output = response.json()
        description = llm_output.get("response", "").strip()
        if not description:
            raise HTTPException(status_code=500, detail="Ollama returned an empty response.")

        return {"description": description}

    except httpx.ConnectError:
        raise HTTPException(
            status_code=503,
            detail="Cannot connect to Ollama. Run `ollama serve` in a terminal first.",
        )
    except httpx.HTTPStatusError as e:
        raise HTTPException(status_code=e.response.status_code, detail=f"Ollama error: {e.response.text}")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ─── /extract ──────────────────────────────────────────────────────────────────
@app.post("/extract")
async def extract_product_details(link: ProductLink):
    """
    Scrape basic product details from an Amazon product page.
    """
    try:
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0 Safari/537.36"
            )
        }
        async with httpx.AsyncClient(timeout=20.0, headers=headers, follow_redirects=True) as client:
            response = await client.get(link.url)
            response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")

        page_title = soup.title.get_text(" ", strip=True) if soup.title else ""
        if "/s?" in link.url or "search" in link.url.lower() or "results for" in page_title.lower():
            raise HTTPException(
                status_code=400,
                detail="Please paste a product detail URL (Amazon/Flipkart item page), not a search-results URL.",
            )

        name_tag = (
            soup.find("span", {"id": "productTitle"})
            or soup.find("h1", {"id": "title"})
            or soup.find("h1")
        )
        name = name_tag.get_text(strip=True) if name_tag else (page_title or "Unknown Product")

        price_tag = (
            soup.find("span", {"id": "priceblock_ourprice"})
            or soup.find("span", {"class": "a-price-whole"})
            or soup.find("span", {"id": "price_inside_buybox"})
        )
        raw_price = price_tag.get_text(strip=True) if price_tag else "0"
        try:
            price = float(raw_price.replace("₹", "").replace("$", "").replace(",", "").strip())
        except ValueError:
            price = 0.0

        feature_items = (
            soup.select("#feature-bullets ul li span.a-list-item")
            or soup.select("#feature-bullets li")
            or soup.select("li.a-spacing-mini")
            or soup.select("li.feature-item")
        )
        features = []
        for item in feature_items:
            txt = item.get_text(" ", strip=True)
            if txt and txt.lower() not in {"", "see more", "see less"}:
                features.append(txt)
        features = features[:8]

        rating_tag = soup.find("span", {"class": "a-icon-alt"})
        try:
            ratings = float(rating_tag.get_text(strip=True).split()[0]) if rating_tag else 0.0
        except (ValueError, IndexError):
            ratings = 0.0

        review_tag = (
            soup.find("div", {"id": "customerReviews"})
            or soup.find("div", {"id": "cm-cr-dp-review-list"})
            or soup.find("div", {"data-hook": "review"})
        )
        reviews = review_tag.get_text(" ", strip=True)[:500] if review_tag else ""

        seller_tag = (
            soup.find("a", {"id": "bylineInfo"})
            or soup.select_one("#merchant-info")
            or soup.select_one("a#sellerProfileTriggerId")
        )
        seller = seller_tag.get_text(" ", strip=True) if seller_tag else ""

        crumb_nodes = soup.select("#wayfinding-breadcrumbs_feature_div ul li a")
        breadcrumb = [n.get_text(" ", strip=True) for n in crumb_nodes if n.get_text(" ", strip=True)]
        category = breadcrumb[-1] if breadcrumb else ""

        return {
            "name": name,
            "features": features,
            "price": price,
            "ratings": ratings,
            "reviews": reviews,
            "seller": seller,
            "category": category,
            "audience": "general consumers",
        }

    except httpx.HTTPStatusError as e:
        raise HTTPException(
            status_code=e.response.status_code,
            detail=f"Failed to fetch page (HTTP {e.response.status_code}). The site may block scrapers.",
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error extracting product details: {str(e)}")


@app.get("/", include_in_schema=False)
async def root():
    frontend_file = Path(__file__).resolve().parent.parent / "frontend" / "index.html"
    if frontend_file.exists():
        return FileResponse(frontend_file)
    return {"message": "Welcome to the Auto Product Description Generator API v2.0!"}


@app.get("/site", include_in_schema=False)
async def site():
    frontend_file = Path(__file__).resolve().parent.parent / "frontend" / "index.html"
    if frontend_file.exists():
        return FileResponse(frontend_file)
    raise HTTPException(status_code=404, detail="Frontend file not found.")
