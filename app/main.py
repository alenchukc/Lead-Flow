"""FastAPI app: a JSON endpoint for integrations and a demo contact form."""

import hmac
import logging

from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from .config import Settings, get_settings
from .demo_page import DEMO_HTML
from .extractor import ExtractionError, LeadExtractor
from .llm import LLMUnavailableError, OpenAICompatibleLLM
from .logging_setup import setup_logging
from .notifier import TelegramNotifier
from .pipeline import LeadPipeline
from .storage import CsvStorage, GoogleSheetsStorage

setup_logging()


class LeadIn(BaseModel):
    text: str = Field(min_length=1, max_length=5000)
    source: str = Field(default="api", max_length=50)


class FormIn(BaseModel):
    name: str = Field(default="", max_length=100)
    contact: str = Field(default="", max_length=200)
    message: str = Field(min_length=1, max_length=5000)


def build_pipeline(settings: Settings) -> LeadPipeline:
    if not settings.llm_api_key:
        raise RuntimeError("LLM_API_KEY is not set. Copy .env.example to .env and fill it in.")
    llm = OpenAICompatibleLLM(settings.llm_api_key, settings.llm_model, settings.llm_base_url)
    if settings.storage == "sheets":
        storage = GoogleSheetsStorage(
            settings.google_credentials_file, settings.google_sheet_id, settings.google_worksheet
        )
    else:
        storage = CsvStorage(settings.csv_path)
    return LeadPipeline(
        extractor=LeadExtractor(llm, settings.company_name, settings.company_description, settings.team_language),
        storage=storage,
        notifier=TelegramNotifier(settings.telegram_bot_token, settings.telegram_chat_id),
        team_language=settings.team_language,
    )


def create_app(settings: Settings | None = None, pipeline: LeadPipeline | None = None) -> FastAPI:
    settings = settings or get_settings()
    pipeline = pipeline or build_pipeline(settings)
    app = FastAPI(title="LeadFlow", version="1.0")

    def run(text: str, source: str) -> dict:
        try:
            result = pipeline.process(text, source)
        except ExtractionError:
            raise HTTPException(status_code=502, detail="The AI model returned an invalid answer, try again.")
        except LLMUnavailableError as e:
            logging.getLogger(__name__).error("LLM unavailable: %s", e)
            raise HTTPException(status_code=503, detail="The AI service is busy right now, try again in a few minutes.")
        return {
            "received_at": result.received_at,
            "analysis": result.analysis.model_dump(mode="json"),
            "notified": result.notified,
        }

    @app.get("/", response_class=HTMLResponse)
    def demo_page() -> str:
        return DEMO_HTML

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok"}

    @app.post("/leads")
    def create_lead(lead: LeadIn, x_api_key: str | None = Header(default=None)) -> dict:
        """For integrations: Zapier/Make, email forwarding, CRM webhooks."""
        if settings.api_key and not hmac.compare_digest((x_api_key or "").encode(), settings.api_key.encode()):
            raise HTTPException(status_code=401, detail="Invalid API key")
        return run(lead.text, lead.source)

    @app.post("/leads/form")
    def create_lead_from_form(form: FormIn) -> dict:
        """Public website contact form."""
        parts = [f"Name: {form.name}" if form.name else "", f"Contact: {form.contact}" if form.contact else "",
                 form.message]
        return run("\n".join(p for p in parts if p), "website form")

    return app
