"""Build the monitor dashboard from public documents, without publication credentials."""
from __future__ import annotations

from datetime import date
import hashlib
import os
from typing import Any

import requests

from arancel_mx.pipeline.dof_amendments import load_amendments
from arancel_mx.pipeline.dof_dates import resolve
from arancel_mx.pipeline.dof_extract import extract, grounded_suggestions, review_prompt
from arancel_mx.sources.http import build_official_session, fetch_official_document


def suggest(evidence: dict[str, Any], token: str) -> list[dict[str, str]]:
    """Only public DOF rows go to GitHub Models. Never forward authorization."""
    response = requests.post(
        "https://models.github.ai/inference/chat/completions",
        headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
        json={"model": os.getenv("DOF_MODEL") or "openai/gpt-4o-mini", "temperature": 0,
              "max_tokens": 1000, "response_format": {"type": "json_object"},
              "messages": [{"role": "user", "content": review_prompt(evidence)}]},
        timeout=25, allow_redirects=False,
    )
    response.raise_for_status()
    return grounded_suggestions(evidence, response.json()["choices"][0]["message"]["content"])


def classify(evidence: dict[str, Any], today: date) -> str:
    """An unreviewed document cannot grant itself authority to alter the tariff."""
    published = date.fromisoformat(evidence["published_at"])
    window = resolve(published, evidence["transitory"])
    if window:
        evidence["proposed_start"] = window.start.isoformat()
        evidence["proposed_end"] = window.last.isoformat() if window.last else None
    _, amendments = load_amendments()
    for law in amendments:
        if law["note"] != evidence["note"]:
            continue
        if (law["sha256"] != evidence["sha256"] or law["published_at"] != evidence["published_at"]
                or (window and law["effective_from"] != window.start.isoformat())):
            return "conflict"
        if law["baseline_kind"] == "nico":
            expected = {code: description for code, description in law["create"]}
            expected.update({code: "SUPRIMIDO" for code in law["suppress"]})
            observed = {row["code"]: row["cells"][-1] for row in evidence["rows"]}
            if len(observed) != len(evidence["rows"]) or expected != observed:
                return "conflict"
        evidence["verified_start"] = law["effective_from"]
        if today < date.fromisoformat(law["effective_from"]):
            return "scheduled"
        if law.get("effective_to") and today > date.fromisoformat(law["effective_to"]):
            return "expired"
        return "registered"
    if "trade_remedy" in evidence["flags"]:
        return "trade_remedy"
    if evidence["flags"] or not window or not evidence["rows"]:
        return "review"
    codes = [row["code"] for row in evidence["rows"]]
    if len(set(codes)) != len(codes):
        return "conflict"
    if any(row["operation"] == "review" for row in evidence["rows"]):
        return "review"
    return "proposal"


def investigate(candidates: list[dict], prior: dict, today: date) -> dict:
    previous = prior.get("documents", {})
    waiting = prior.get("pending_documents", {})
    # Keep unresolved conflicts visible beyond the three-day SIDOF window.
    conflicts = {
        key: {"cod_nota": int(key), "published_on": item["published_at"], "title": item["title"]}
        for key, item in previous.items() if item.get("status") == "conflict"
    }
    notes = {**waiting, **{str(int(n["cod_nota"])): n for n in candidates}, **conflicts}
    result: dict[str, dict] = {}
    pending = {}
    session = build_official_session()
    budget = 3
    batch = list(notes.items())
    pending.update(batch[12:])
    for key, note in batch[:12]:
        number = int(key)
        try:
            response = fetch_official_document(
                session, f"https://sidof.segob.gob.mx/notas/docFuente/{number}",
                ("sidof.segob.gob.mx",), ("text/html",), timeout_s=20, max_bytes=12_000_000,
            )
            old = previous.get(key, {})
            digest = hashlib.sha256(response.content).hexdigest()
            evidence = extract(number, date.fromisoformat(note["published_on"]), note["title"], response.content)
            status = classify(evidence, today)
            if old.get("sha256") and old["sha256"] != digest:
                evidence["changed_from"] = old["sha256"]
            elif old.get("changed_from"):
                evidence["changed_from"] = old["changed_from"]
            if evidence.get("changed_from") and status not in ("registered", "scheduled", "expired"):
                status = "conflict"
            evidence["status"] = status
            token = os.getenv("MODELS_TOKEN")
            if old.get("sha256") == digest and "suggestions" in old:
                evidence["suggestions"] = old["suggestions"]
            elif token and budget and evidence["rows"] and status in ("proposal", "review"):
                budget -= 1
                try:
                    evidence["suggestions"] = suggest(evidence, token)
                except (OSError, ValueError, KeyError, IndexError, TypeError, AttributeError):
                    evidence["model_unavailable"] = True
            result[key] = evidence
        except (OSError, ValueError, RuntimeError):
            pending[key] = note
    # Keep pending starts in the review queue even after the three-day listing window.
    for key, old_item in previous.items():
        start = old_item.get("proposed_start") or old_item.get("verified_start")
        if key not in notes and start and start >= today.isoformat():
            result[key] = {**old_item, "status": classify(old_item, today)}
    # Rotate persistent conflicts behind documents that have not been tried.
    for key, note in batch[:12]:
        if result.get(key, {}).get("status") == "conflict":
            pending[key] = note
    for key in pending:
        if key in previous and key not in result:
            result[key] = previous[key]
    return {"documents": result, "pending_documents": pending}


def dashboard(report: dict) -> str:
    labels = {"review": "Revisión jurídica", "proposal": "Propuesta por validar",
              "trade_remedy": "Cuota compensatoria · revisión separada", "registered": "Registrada",
              "scheduled": "Programada", "expired": "Vencida", "conflict": "Conflicto"}
    lines = ["## Vigilancia arancelaria", "", "| Fuente | Estado | Última lectura |",
             "|---|---|---|"]
    for key in sorted(set(report["sources"]) | set(report["unavailable"])):
        status = "Reintentar" if key in report["unavailable"] else "Cambio" if key in report["changed"] else "Consultada"
        lines.append(f"| {key} | {status} | {report['sources'].get(key, {}).get('checked', '—')} |")
    lines += ["", "| Nota | Publicación | Inicio detectado | Filas | Estado |",
              "|---|---|---|---|---|"]
    for key, item in report["documents"].items():
        start = item.get("verified_start") or item.get("proposed_start", "—")
        label = labels[item["status"]]
        if key in report["pending_documents"] and item["status"] != "conflict":
            label = "Reintentar"
        lines.append(f"| [{key}]({item['url']}) | {item['published_at']} | {start} | {len(item['rows'])} | {label} |")
    lines += ["", f"Documentos por recuperar o volver a verificar: {len(report['pending_documents'])}.",
              "Las propuestas y las citas del modelo no modifican las tasas publicadas."]
    return "\n".join(lines)
