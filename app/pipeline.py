"""One lead in: analyse -> save -> alert the team."""

from dataclasses import dataclass
from datetime import datetime, timezone

from .extractor import LeadExtractor
from .notifier import TelegramNotifier
from .schema import Category, LeadAnalysis, Urgency
from .storage import Storage


@dataclass
class ProcessedLead:
    analysis: LeadAnalysis
    received_at: str
    notified: bool


# Everything the team reads in an alert, per TEAM_LANGUAGE. Client data and the reply draft are not translated.
ALERT_TEXT = {
    "en": {
        "title": "New {category} lead ({source})",
        "categories": {Category.sales: "sales", Category.support: "support", Category.partnership: "partnership",
                       Category.job_application: "job application", Category.spam: "spam", Category.other: "other"},
        "markers": {Urgency.high: "[URGENT] ", Urgency.normal: "", Urgency.low: "[low urgency] "},
        "sources": {},
        "from": "From", "no_contacts": "no contacts", "summary": "Summary", "budget": "Budget",
        "reply": "Suggested reply",
    },
    "ru": {
        "title": "Новая заявка: {category} ({source})",
        "categories": {Category.sales: "продажа", Category.support: "поддержка", Category.partnership: "партнёрство",
                       Category.job_application: "отклик на вакансию", Category.spam: "спам", Category.other: "другое"},
        "markers": {Urgency.high: "[СРОЧНО] ", Urgency.normal: "", Urgency.low: "[низкая срочность] "},
        "sources": {"website form": "форма на сайте", "email": "почта", "api": "API", "cli": "терминал"},
        "from": "От", "no_contacts": "контактов нет", "summary": "Кратко", "budget": "Бюджет",
        "reply": "Черновик ответа",
    },
}


def format_alert(a: LeadAnalysis, source: str, team_language: str = "en") -> str:
    t = ALERT_TEXT.get(team_language, ALERT_TEXT["en"])
    contacts = " | ".join(x for x in (a.name, a.company, a.email, a.phone) if x) or t["no_contacts"]
    title = t["title"].format(category=t["categories"][a.category], source=t["sources"].get(source, source))
    lines = [
        t["markers"][a.urgency] + title,
        f"{t['from']}: {contacts}",
        f"{t['summary']}: {a.summary}",
    ]
    if a.budget:
        lines.append(f"{t['budget']}: {a.budget}")
    if a.suggested_reply:
        lines += ["", f"{t['reply']}:", a.suggested_reply]
    return "\n".join(lines)


class LeadPipeline:
    def __init__(self, extractor: LeadExtractor, storage: Storage, notifier: TelegramNotifier,
                 team_language: str = "en"):
        self.extractor = extractor
        self.storage = storage
        self.notifier = notifier
        self.team_language = team_language

    def process(self, text: str, source: str = "form") -> ProcessedLead:
        analysis = self.extractor.analyze(text, source)
        received_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        self.storage.append({
            "received_at": received_at,
            "source": source,
            **analysis.model_dump(mode="json"),
            "original_message": text.strip(),
        })
        notified = False
        if analysis.category != Category.spam:  # spam is saved, but nobody gets pinged
            notified = self.notifier.send(format_alert(analysis, source, self.team_language)) is not False
        return ProcessedLead(analysis=analysis, received_at=received_at, notified=notified)
