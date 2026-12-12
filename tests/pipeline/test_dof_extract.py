from datetime import date

from arancel_mx.pipeline.dof_extract import extract, grounded_suggestions, review_prompt


def test_distinguishes_suppression_and_requires_a_grounded_model_quote():
    raw = b"""<table><tr><th>NICO</th><th>Descripcion</th></tr>
    <tr><td>3917.22.03</td><td>01</td><td>SUPRIMIDO</td></tr></table>
    TRANSITORIO Entra en vigor al dia siguiente de su publicacion."""
    evidence = extract(12, date(2026, 11, 24), "NICO", raw)
    assert evidence["rows"][0]["operation"] == "suppress"
    assert "3917220301" in review_prompt(evidence)
    assert grounded_suggestions(evidence, '{"operations":[{"code":"3917220301","quote":"inventado 50%"}]}') == []
    assert grounded_suggestions(evidence, '{"operations":[{"code":"3917220301","quote":"3917.22.03 01 SUPRIMIDO"}]}')


def test_trade_remedy_is_never_an_ordinary_rate():
    raw = b"""<table><tr><th>IGI</th><th>IGE</th></tr>
    <tr><td>7200.00.01</td><td>producto</td><td>kg</td><td>10</td><td>Ex.</td></tr>
    </table>TRANSITORIO Vigor inmediato."""
    evidence = extract(1, date.today(), "Cuota compensatoria", raw)
    assert evidence["rows"][0]["operation"] == "review"
    assert "trade_remedy" in evidence["flags"]
