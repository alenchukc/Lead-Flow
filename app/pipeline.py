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


def format_alert(a: LeadAnalysis, source: str) -> str:
    marker = {Urgency.high: "[URGENT] ", Urgency.normal: "", Urgency.low: "[low] "}[a.urgency]
    contacts = " | ".join(x for x in (a.name, a.company, a.email, a.phone) if x) or "no contacts"
    lines = [
        f"{marker}New {a.category.value.replace('_', ' ')} lead ({source})",
        f"From: {contacts}",
        f"Summary: {a.summary}",
    ]
    if a.budget:
        lines.append(f"Budget: {a.budget}")
    if a.suggested_reply:
        lines += ["", "Suggested reply:", a.suggested_reply]
    return "\n".join(lines)


class LeadPipeline:
    def __init__(self, extractor: LeadExtractor, storage: Storage, notifier: TelegramNotifier):
        self.extractor = extractor
        self.storage = storage
        self.notifier = notifier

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
            notified = self.notifier.send(format_alert(analysis, source)) is not False
        return ProcessedLead(analysis=analysis, received_at=received_at, notified=notified)
