"""FAQ suggestions for a checkout and order-support search box."""

from __future__ import annotations

import os
import time
from dataclasses import dataclass
from typing import Any

BASE_URL = "https://api.infrai.cc/v1"


@dataclass(frozen=True)
class FaqEntry:
    question: str
    answer: str
    area: str


FAQS = (
    FaqEntry("Where is my order?", "Track the latest carrier scan from your order page.", "fulfillment"),
    FaqEntry("Can I change my delivery address?", "Contact support before the parcel is handed to the carrier.", "fulfillment"),
    FaqEntry("How do I get a receipt?", "Your receipt is available in the confirmation email.", "receipts"),
    FaqEntry("Can I cancel an order?", "Cancellation is available while the order is still being prepared.", "checkout"),
)


class InfraiError(RuntimeError):
    """A business response returned in the Infrai envelope."""


def _request(method: str, path: str, payload: dict[str, Any]) -> dict[str, Any]:
    import requests

    key = os.environ["INFRAI_API_KEY"]
    for attempt in range(3):
        response = requests.request(
            method=method,
            url=f"{BASE_URL}{path}",
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            json=payload,
            timeout=30,
        )
        envelope = response.json()
        if not envelope.get("ok"):
            error = envelope.get("error", {})
            raise InfraiError(error.get("message", "Infrai request rejected"))
        if response.status_code == 429 and attempt < 2:
            delay = int(response.headers.get("Retry-After", str(2**attempt)))
            time.sleep(delay)
            continue
        return envelope["data"]
    raise InfraiError("The request did not complete")


def _embedding(client: OpenAI, text: str) -> list[float]:
    result = client.embeddings.create(input=text, model="text-embedding-3-small")
    return result.data[0].embedding


def choose_suggestions(query: str, candidates: list[FaqEntry], top_k: int = 3) -> list[FaqEntry]:
    """Keep reranked FAQ results relevant to the typed question."""
    words = {word.lower().strip("?!.,") for word in query.split()}
    scored = sorted(
        candidates,
        key=lambda entry: len(words & {word.lower().strip("?!.,") for word in entry.question.split()}),
        reverse=True,
    )
    return scored[:top_k]


def suggest(query: str, collection: str = "shop-faq") -> list[FaqEntry]:
    """Run the hosted retrieval and reranking flow for one search-box value."""
    from openai import OpenAI

    client = OpenAI(api_key=os.environ["INFRAI_API_KEY"], base_url=BASE_URL)
    vector = _embedding(client, query)
    result = _request("POST", "/vector/query", {
        "collection": collection,
        "embedding": vector,
        "top_k": 4,
        "filter": {},
        "include_metadata": True,
    })
    candidates = [FAQS[int(item["metadata"]["index"])] for item in result["matches"]]
    ranked = _request("POST", "/ai/rerank", {
        "query": query,
        "candidates": [entry.question for entry in candidates],
        "top_k": 3,
        "model": "auto",
        "vendor": "qwen",
    })
    order = [item["index"] for item in ranked["results"]]
    return choose_suggestions(query, [candidates[index] for index in order])


def seed_collection(collection: str = "shop-faq") -> None:
    """Create a searchable FAQ collection and publish its current entries."""
    from openai import OpenAI

    client = OpenAI(api_key=os.environ["INFRAI_API_KEY"], base_url=BASE_URL)
    vectors = [{"id": str(index), "values": _embedding(client, entry.question), "metadata": {"index": index}}
               for index, entry in enumerate(FAQS)]
    _request("POST", "/vector/collection/create", {
        "collection": collection,
        "dimension": len(vectors[0]["values"]),
        "metric": "cosine",
        "metadata": {},
    })
    _request("POST", "/vector/upsert", {"collection": collection, "vectors": vectors})
