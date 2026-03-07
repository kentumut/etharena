from __future__ import annotations

from app.api import question as question_api
from app.schemas import AnswerResponse, AnswerType, QuestionResponse


def test_search_questions_route_returns_results(app_client, monkeypatch) -> None:
    async def fake_search(query: str, top_k: int = 5):
        assert query == "graph theory"
        assert top_k == 3
        return [
            QuestionResponse(
                question="A sample question about graph theory",
                aiGen=True,
                answerType=AnswerType.OPENENDED,
                answer=AnswerResponse(
                    id="018f8e82-9d6c-7c3a-b4a4-187d5d25c116",
                    value="Sample answer",
                ),
            )
        ]

    monkeypatch.setattr(question_api, "search_questions_by_text", fake_search)

    response = app_client.post(
        "/question/search",
        json={"query": "graph theory", "top_k": 3},
    )

    assert response.status_code == 200
    body = response.json()
    assert len(body) == 1
    assert body[0]["question"] == "A sample question about graph theory"
