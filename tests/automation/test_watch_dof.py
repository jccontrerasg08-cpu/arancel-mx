from datetime import date

from scripts.watch_dof import watch


def test_untitled_sidof_notes_keep_discovery_degraded():
    today = date(2026, 12, 14)

    def fetch_day(day):
        assert day == today
        return {
            "messageCode": 200,
            "response": "OK",
            "NotasMatutinas": [
                {
                    "codNota": 5806900,
                    "codDiario": 123456,
                    "fecha": "14-12-2026",
                    "codSeccion": "1",
                    "codOrgaDos": "09",
                }
            ],
        }

    result = watch(fetch_day, today=today, days=1, client=None)

    assert result["days_checked"] == ["2026-12-14"]
    assert result["failures"] == []
    assert result["unclassified_untitled_notes"] == [5806900]
    assert result["status"] == "degraded"
