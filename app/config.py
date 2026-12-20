"""Settings are read from environment variables (or a .env file)."""

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

# .env lives in the project root, next to cli.py
load_dotenv(Path(__file__).resolve().parent.parent / ".env")


@dataclass(frozen=True)
class Settings:
    llm_api_key: str = ""
    llm_base_url: str = ""
    llm_model: str = "gpt-4o-mini"

    # Business context helps the model classify leads and draft replies
    company_name: str = "Northwind Web Studio"
    company_description: str = "a small studio that builds websites and online stores"

    # Language of everything the team reads (alerts, summary): "en" or "ru".
    # Reply drafts are always in the client's language.
    team_language: str = "en"

    # "csv" (default, no setup) or "sheets" (Google Sheets)
    storage: str = "csv"
    csv_path: str = "leads.csv"
    google_credentials_file: str = "service_account.json"
    google_sheet_id: str = ""
    google_worksheet: str = "Leads"

    telegram_bot_token: str = ""
    telegram_chat_id: str = ""

    # Protects POST /leads (for Zapier, email forwarding, other services)
    api_key: str = ""


TEAM_LANGUAGES = ("en", "ru")


def get_settings() -> Settings:
    env = os.environ.get
    team_language = env("TEAM_LANGUAGE", "en").strip().lower()
    return Settings(
        team_language=team_language if team_language in TEAM_LANGUAGES else "en",
        llm_api_key=env("LLM_API_KEY", ""),
        llm_base_url=env("LLM_BASE_URL", ""),
        llm_model=env("LLM_MODEL", "gpt-4o-mini"),
        company_name=env("COMPANY_NAME", Settings.company_name),
        company_description=env("COMPANY_DESCRIPTION", Settings.company_description),
        storage=env("STORAGE", "csv").lower(),
        csv_path=env("CSV_PATH", "leads.csv"),
        google_credentials_file=env("GOOGLE_CREDENTIALS_FILE", "service_account.json"),
        google_sheet_id=env("GOOGLE_SHEET_ID", ""),
        google_worksheet=env("GOOGLE_WORKSHEET", "Leads"),
        telegram_bot_token=env("TELEGRAM_BOT_TOKEN", ""),
        telegram_chat_id=env("TELEGRAM_CHAT_ID", ""),
        api_key=env("API_KEY", ""),
    )
