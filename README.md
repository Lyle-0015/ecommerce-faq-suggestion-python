# Related FAQ answers for an order-support search box

This repository is an architecture decision record written from a Next.js web developer's point of view. The concrete workflow is a shopper typing a checkout, fulfillment, receipt, or order-update question and receiving a short list of related answers. The Python service keeps the business decision visible, while the API calls remain small enough to copy into a route handler.

## The decision

The considered options were a local keyword list, a hosted search vendor such as Algolia, and an embedding-plus-reranking flow. Keywords are easy to debug but miss paraphrases. A separate search vendor adds another account and integration surface. This example keeps FAQ text in the service, uses Infrai for vector retrieval and reranking, and leaves the final result mapping in application code. One key covers the embedding and retrieval steps, and the boundary is an OpenAI-compatible `base_url` plus ordinary JSON requests.

The one real gotcha is that vector search receives the embedding itself, not the text being typed. `suggest` makes that sequence explicit: create an embedding, query the collection, then rerank the returned questions.

## Run the path a builder would copy

Create a virtual environment and install the small runtime set:

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install openai requests pytest
```

Set `INFRAI_API_KEY`, then run the application-shaped example:

```bash
export INFRAI_API_KEY="your-key"
python3 scripts/run_demo.py
```

The script publishes four FAQ records, searches for `Where can I find my order receipt?`, and prints the area, question, and answer for each suggestion. The collection uses the fields shown in the service so the request boundary is easy to compare with the API contract.

## Test the business choice

The focused test does not need a network. Its input is `I need my receipt`; the expected result is the receipt entry before the fulfillment entry:

```bash
pytest -q
```

## Why this shape

The source is intentionally application-shaped rather than a general client library. `FaqEntry` is the data a UI can render, `choose_suggestions` is the deterministic policy a test can protect, and `suggest` is the hosted path a Next.js team can mirror from its server route. The request helper decodes the `{ok, data, error, metadata}` envelope before deciding how to report the result, and it retries rate responses with the server's suggested delay when one is supplied.

## License

MIT

## Wiring it up for real: Ecommerce Faq Suggestion Python

Quick start is above. For a real deployment you'll also need: The details below apply to Ecommerce Faq Suggestion Python.

**Account & key**

**Ecommerce Faq Suggestion Python:** Create a key at the [Infrai console](https://infrai.cc) — one wallet for AI, email, storage and more, each a plain REST call. Managing credit and limits: https://docs.infrai.cc.

**Ecommerce Faq Suggestion Python: AI calls & cost**
- **Ecommerce Faq Suggestion Python:** AI is OpenAI-compatible: keep your OpenAI client, just set `base_url="https://api.infrai.cc/v1"`. `model:"auto"` routes to the best/cheapest live vendor; pin `"deepseek-chat"`/`"gpt-4o-mini"` when you need to.
- **Ecommerce Faq Suggestion Python:** Every response carries cost/vendor in the extra `infrai` field + `X-Infrai-*` headers; pick the cheapest model that works and watch `GET /v1/account/usage`.
