from src.renderer import render_transactions, render_summary
from src.processor import DocumentResult, Transaction


def _base_result(**kwargs) -> DocumentResult:
    defaults = dict(
        type="statement", issuer="HSBC", date="2026-04-01",
        currency="HKD", total=1500.00, language="English",
    )
    return DocumentResult(**{**defaults, **kwargs})


def test_render_returns_png_bytes():
    result = _base_result(transactions=[
        Transaction(date="2026-04-01", merchant="Starbucks", amount=45.0, currency="HKD"),
        Transaction(date="2026-04-02", merchant="7-Eleven", amount=12.5, currency="HKD"),
    ])
    data = render_transactions(result)
    assert data[:8] == b"\x89PNG\r\n\x1a\n"


def test_render_empty_transactions():
    result = _base_result(transactions=[])
    data = render_transactions(result)
    assert len(data) > 0


def test_render_with_foreign_currency():
    result = _base_result(transactions=[
        Transaction(date="2026-04-01", merchant="Amazon", amount=780.0, currency="HKD",
                    foreign_amount=99.99, foreign_currency="USD"),
    ])
    data = render_transactions(result)
    assert data[:8] == b"\x89PNG\r\n\x1a\n"


def test_render_long_merchant_name():
    result = _base_result(transactions=[
        Transaction(date="2026-04-01",
                    merchant="A Very Long Merchant Name That Should Be Truncated In The Table",
                    amount=100.0, currency="HKD"),
    ])
    data = render_transactions(result)
    assert len(data) > 0


def test_render_summary_returns_png():
    data = render_summary(
        prefix="2026-04",
        currency="HKD",
        by_type={"statement": (3, 45678.90), "receipt": (12, 1234.56)},
        merchants=[("HSBC Bank", 45678.90), ("7-Eleven", 500.00), ("Starbucks", 234.56)],
        grand_count=15,
        grand_total=46913.46,
    )
    assert data[:8] == b"\x89PNG\r\n\x1a\n"


def test_render_summary_single_type():
    data = render_summary(
        prefix="2026-03",
        currency="USD",
        by_type={"receipt": (1, 99.99)},
        merchants=[("Amazon", 99.99)],
        grand_count=1,
        grand_total=99.99,
    )
    assert len(data) > 0


def test_render_summary_many_merchants():
    merchants = [(f"Merchant {i}", 100.0 - i * 10) for i in range(10)]
    data = render_summary(
        prefix="2026-04",
        currency="HKD",
        by_type={"receipt": (10, 550.0)},
        merchants=merchants,
        grand_count=10,
        grand_total=550.0,
    )
    assert len(data) > 0
