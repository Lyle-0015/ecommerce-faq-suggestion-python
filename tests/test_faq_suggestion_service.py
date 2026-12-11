from src.faq_suggestion_service import FaqEntry, choose_suggestions


def test_receipt_words_put_receipt_answer_first() -> None:
    entries = [
        FaqEntry("Where is my order?", "track", "fulfillment"),
        FaqEntry("How do I get a receipt?", "email", "receipts"),
    ]

    result = choose_suggestions("I need my receipt", entries, top_k=1)

    assert result[0].area == "receipts"
