from datetime import date, timedelta

from arancel_mx.pipeline.dof_dates import Window, resolve


def test_effective_dates_do_not_depend_on_runner_clock():
    publication = date(2026, 12, 31)
    text = "ÚNICO.- El presente Acuerdo entra en vigor el día siguiente al de su publicación en el Diario Oficial de la Federación."
    assert resolve(publication, text) == Window(date(2027, 1, 1))
    assert resolve(publication, "Entra en vigor el día de su publicación.") == Window(publication)
    assert resolve(publication, "Entrará en vigor el 2 de enero de 2027 y estará vigente hasta el 3 de enero de 2027.") == Window(date(2027, 1, 2), date(2027, 1, 3))


def test_temporary_window_and_ambiguous_terms():
    start = date(2028, 2, 29)
    wording = "Entra en vigor el 29 de febrero de 2028"
    window = resolve(start, wording + " durante 180 días naturales.")
    assert window and window.state(start - timedelta(days=1)) == "scheduled"
    assert window.state(start + timedelta(days=179)) == "active"
    assert window.state(start + timedelta(days=180)) == "expired"
    for suffix in [" salvo excepciones", " durante 180 días hábiles", ". Segundo. Se prorroga"]:
        assert resolve(start, wording + suffix) is None
    assert resolve(start, "Entra en vigor el 31 de febrero de 2028.") is None
