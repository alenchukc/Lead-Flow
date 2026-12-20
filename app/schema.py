"""The structured result we want from every lead."""

from enum import Enum

from pydantic import BaseModel, Field, field_validator


class Category(str, Enum):
    sales = "sales"                  # wants to buy / asks for a quote
    support = "support"              # existing client with a problem
    partnership = "partnership"
    job_application = "job_application"
    spam = "spam"                    # ads, SEO offers, scams, gibberish
    other = "other"


class Urgency(str, Enum):
    low = "low"
    normal = "normal"
    high = "high"


class LeadAnalysis(BaseModel):
    category: Category
    urgency: Urgency
    name: str | None = None
    email: str | None = None
    phone: str | None = None
    company: str | None = None
    budget: str | None = None
    language: str = Field(default="en", description="ISO 639-1 code of the message language")
    summary: str
    suggested_reply: str = ""

    @field_validator("category", "urgency", mode="before")
    @classmethod
    def lowercase_enums(cls, value):
        return value.strip().lower().replace(" ", "_") if isinstance(value, str) else value

    @field_validator("language", mode="before")
    @classmethod
    def default_language(cls, value):
        return value.strip().lower()[:5] if isinstance(value, str) and value.strip() else "en"

    @field_validator("suggested_reply", mode="before")
    @classmethod
    def none_to_empty(cls, value):
        return "" if value is None else value

    @field_validator("summary", "suggested_reply")
    @classmethod
    def limit_length(cls, value: str, info):
        limit = 400 if info.field_name == "summary" else 2000
        return value.strip()[:limit]

    @field_validator("name", "email", "phone", "company", "budget", mode="before")
    @classmethod
    def empty_to_none(cls, value):
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            value = str(value)  # e.g. "budget": 3000
        if isinstance(value, str) and value.strip().lower() in {"", "null", "none", "n/a", "unknown"}:
            return None
        return value.strip() if isinstance(value, str) else value
