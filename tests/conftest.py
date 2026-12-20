import json

import pytest

from app.extractor import LeadExtractor
from app.pipeline import LeadPipeline
from app.storage import CsvStorage


class ScriptedLLM:
    def __init__(self, *outputs):
        self.outputs = list(outputs)
        self.calls: list[list[dict]] = []

    def complete_json(self, messages):
        self.calls.append([dict(m) for m in messages])
        out = self.outputs.pop(0)
        return out if isinstance(out, str) else json.dumps(out)


class FakeNotifier:
    def __init__(self):
        self.sent: list[str] = []

    def send(self, text: str) -> bool:
        self.sent.append(text)
        return True


SALES = {
    "category": "sales", "urgency": "normal", "name": "Mark Evans", "email": "mark@evansbakery.com",
    "phone": None, "company": "Evans Bakery", "budget": "$3,000", "language": "en",
    "summary": "Bakery owner wants a website with online cake ordering before March.",
    "suggested_reply": "Hi Mark, thanks for reaching out! Could we schedule a call next week?",
}

SALES_TEXT = (
    "Hi! We run a family bakery and want a website with online ordering. "
    "Budget around $3,000, before March. Mark Evans, mark@evansbakery.com"
)


def make_pipeline(tmp_path, *outputs, team_language="en"):
    llm = ScriptedLLM(*outputs)
    notifier = FakeNotifier()
    storage = CsvStorage(str(tmp_path / "leads.csv"))
    extractor = LeadExtractor(llm, "Test Studio", "a web studio", team_language)
    pipeline = LeadPipeline(extractor, storage, notifier, team_language)
    return pipeline, llm, notifier, storage


@pytest.fixture
def pipeline_factory(tmp_path):
    return lambda *outputs, team_language="en": make_pipeline(tmp_path, *outputs, team_language=team_language)
