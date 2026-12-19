from fastapi.testclient import TestClient

from app.config import Settings
from app.llm import LLMUnavailableError
from app.main import create_app

from .conftest import SALES, SALES_TEXT, make_pipeline


def client_with(tmp_path, *outputs, api_key="secret"):
    pipeline, llm, notifier, storage = make_pipeline(tmp_path, *outputs)
    return TestClient(create_app(Settings(api_key=api_key), pipeline=pipeline)), llm


def test_api_requires_key(tmp_path):
    client, llm = client_with(tmp_path, SALES)
    assert client.post("/leads", json={"text": SALES_TEXT}).status_code == 401
    assert client.post("/leads", json={"text": SALES_TEXT}, headers={"X-API-Key": "nope"}).status_code == 401
    assert llm.calls == []

    ok = client.post("/leads", json={"text": SALES_TEXT, "source": "zapier"}, headers={"X-API-Key": "secret"})
    assert ok.status_code == 200
    body = ok.json()
    assert body["analysis"]["category"] == "sales" and body["notified"] is True


def test_form_endpoint_builds_the_message(tmp_path):
    client, llm = client_with(tmp_path, SALES)
    res = client.post("/leads/form", json={"name": "Mark", "contact": "mark@evansbakery.com", "message": "Need a site"})
    assert res.status_code == 200
    sent = llm.calls[0][1]["content"]
    assert "Source: website form" in sent and "Name: Mark" in sent and "Contact: mark@evansbakery.com" in sent


def test_validation_limits(tmp_path):
    client, llm = client_with(tmp_path, SALES)
    assert client.post("/leads/form", json={"message": ""}).status_code == 422
    assert client.post("/leads/form", json={"message": "x" * 5001}).status_code == 422
    assert llm.calls == []


def test_bad_model_output_returns_502(tmp_path):
    client, _ = client_with(tmp_path, "oops", "still oops")
    assert client.post("/leads/form", json={"message": "hello"}).status_code == 502


def test_demo_page_and_health(tmp_path):
    client, _ = client_with(tmp_path)
    page = client.get("/")
    assert page.status_code == 200 and "Contact us" in page.text
    assert ".innerHTML" not in page.text  # model output is rendered with textContent only
    assert client.get("/health").json() == {"status": "ok"}


def test_llm_outage_returns_503(tmp_path):
    client, llm = client_with(tmp_path)

    def rate_limited(messages):
        raise LLMUnavailableError("LLM rate limit reached", rate_limited=True)

    llm.complete_json = rate_limited
    res = client.post("/leads/form", json={"message": "hello"})
    assert res.status_code == 503 and "try again" in res.json()["detail"]
