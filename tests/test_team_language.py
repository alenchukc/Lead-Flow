"""TEAM_LANGUAGE: the team reads alerts in its own language, the client gets a reply in theirs."""

import re

from app.config import get_settings

from .conftest import SALES, SALES_TEXT

LATIN = re.compile(r"[A-Za-z]")
CYRILLIC = re.compile(r"[А-Яа-яЁё]")

# An English lead, analysed for a Russian-speaking team
SALES_FOR_RU_TEAM = {
    **SALES,
    "summary": "Владелец пекарни хочет сайт с онлайн-заказом тортов до марта.",
}

# A Russian lead, analysed for an English-speaking team
SUPPORT_RU = {
    "category": "support", "urgency": "high", "name": "Ольга", "email": None,
    "phone": "+7 701 555 12 34", "company": "магазин «Цветы на Абая»", "budget": None, "language": "ru",
    "summary": "Olga reports that the website is down and customers cannot place orders.",
    "suggested_reply": "Здравствуйте, Ольга! Мы уже проверяем сайт и скоро вернёмся с ответом.",
}
SUPPORT_RU_TEXT = (
    "Здравствуйте! Сайт со вчерашнего вечера не открывается, клиенты не могут оформить заказ. "
    "Срочно помогите! Ольга, магазин «Цветы на Абая», +7 701 555 12 34"
)


def split_alert(alert: str, reply_label: str) -> tuple[str, str]:
    """The team-facing part of an alert and the reply draft."""
    team_part, _, reply = alert.partition(f"\n\n{reply_label}:\n")
    return team_part, reply


def without(text: str, *client_values: str) -> str:
    for value in client_values:
        text = text.replace(value, "")
    return text


def test_ru_team_gets_russian_alert_and_english_reply_draft(pipeline_factory):
    pipeline, llm, notifier, _ = pipeline_factory(SALES_FOR_RU_TEAM, team_language="ru")
    pipeline.process(SALES_TEXT, "website form")

    assert "summary\": one or two sentences in Russian" in llm.calls[0][0]["content"]
    team_part, reply = split_alert(notifier.sent[0], "Черновик ответа")
    assert team_part.startswith("Новая заявка: продажа (форма на сайте)")
    assert "От: Mark Evans" in team_part and "Кратко:" in team_part and "Бюджет: $3,000" in team_part
    # everything except the client's own name, company and email is Russian
    assert not LATIN.search(without(team_part, "Mark Evans", "Evans Bakery", "mark@evansbakery.com"))
    assert reply == SALES["suggested_reply"] and not CYRILLIC.search(reply)


def test_en_team_gets_english_alert_and_russian_reply_draft(pipeline_factory):
    pipeline, llm, notifier, _ = pipeline_factory(SUPPORT_RU, team_language="en")
    pipeline.process(SUPPORT_RU_TEXT, "email")

    assert "summary\": one or two sentences in English" in llm.calls[0][0]["content"]
    team_part, reply = split_alert(notifier.sent[0], "Suggested reply")
    assert team_part.startswith("[URGENT] New support lead (email)")
    # the client's name stays as written, not transliterated
    assert "From: Ольга | магазин «Цветы на Абая» | +7 701 555 12 34" in team_part
    assert not CYRILLIC.search(without(team_part, "Ольга", "магазин «Цветы на Абая»"))
    assert reply == SUPPORT_RU["suggested_reply"] and CYRILLIC.search(reply)


def test_ru_urgency_marker(pipeline_factory):
    urgent = {**SALES_FOR_RU_TEAM, "category": "support", "urgency": "high"}
    pipeline, _, notifier, _ = pipeline_factory(urgent, team_language="ru")
    pipeline.process(SALES_TEXT, "email")
    assert notifier.sent[0].startswith("[СРОЧНО] Новая заявка: поддержка (почта)")


def test_team_language_setting(monkeypatch):
    monkeypatch.delenv("TEAM_LANGUAGE", raising=False)
    assert get_settings().team_language == "en"
    monkeypatch.setenv("TEAM_LANGUAGE", " RU ")
    assert get_settings().team_language == "ru"
    monkeypatch.setenv("TEAM_LANGUAGE", "de")  # unsupported: fall back to English
    assert get_settings().team_language == "en"
