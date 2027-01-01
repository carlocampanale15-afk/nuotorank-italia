#!/usr/bin/env python3
"""Mappa le pagine pubbliche FIN e individua i form/link da cui partire.
Non inventa risultati e non scrive prestazioni in rankings.json.
"""
from __future__ import annotations
import json
import re
from datetime import datetime, timezone
from urllib.parse import urljoin, urlparse
import requests
from bs4 import BeautifulSoup

SOURCES = [
    {
        "id": "fin_graduatorie_stagionali",
        "kind": "national_rankings",
        "url": "https://www.federnuoto.it/home/nuoto/graduatorie-stagione-2026-2027.html",
    },
    {
        "id": "fin_graduatorie_assolute",
        "kind": "national_all_time_rankings",
        "url": "https://www.federnuoto.it/home/nuoto/graduatorie.html",
    },
    {
        "id": "fin_risultati_classifiche",
        "kind": "national_meet_results",
        "url": "https://www.federnuoto.it/home/nuoto/risultati-e-classifiche-nuoto.html",
    },
    {
        "id": "fin_toscana_archivio",
        "kind": "regional_archive",
        "url": "https://www.federnuoto.toscana.it/Nuoto/Risu_StoricoRicercheForm.asp",
    },
    {
        "id": "fin_toscana_menu_storico",
        "kind": "regional_archive_menu",
        "url": "https://www.federnuoto.toscana.it/Nuoto/Sto_Menu.asp",
    },
    {
        "id": "fin_emilia_romagna",
        "kind": "regional_portal",
        "url": "https://www.finemiliaromagna.it/",
    },
]

HEADERS = {
    "User-Agent": "NuotoRankItalia-source-audit/0.1 (+https://github.com/carlocampanale15-afk/nuotorank-italia)",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}
KEYWORDS = re.compile(r"risultat|graduator|classific|excel|\.csv|\.lxf|export|download|ricerca", re.I)


def clean_text(value: str, limit: int = 180) -> str:
    return re.sub(r"\s+", " ", value or "").strip()[:limit]


def inspect_source(session: requests.Session, source: dict) -> dict:
    result = {**source, "checked_at": datetime.now(timezone.utc).isoformat(), "ok": False}
    try:
        response = session.get(source["url"], timeout=35, headers=HEADERS)
        result["http_status"] = response.status_code
        result["final_url"] = response.url
        result["content_type"] = response.headers.get("content-type", "")
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        result["ok"] = True
        result["title"] = clean_text(soup.title.get_text(" ", strip=True) if soup.title else "")
        result["forms"] = []
        for form in soup.find_all("form"):
            fields = []
            for field in form.find_all(["input", "select", "textarea", "button"]):
                fields.append({
                    "tag": field.name,
                    "type": field.get("type", ""),
                    "name": field.get("name", ""),
                    "id": field.get("id", ""),
                    "value": clean_text(field.get("value", ""), 80),
                    "text": clean_text(field.get_text(" ", strip=True), 80),
                })
            result["forms"].append({
                "method": (form.get("method") or "GET").upper(),
                "action": urljoin(response.url, form.get("action") or response.url),
                "fields": fields,
            })
        result["scripts"] = [urljoin(response.url, s.get("src")) for s in soup.find_all("script", src=True)]
        links = []
        for a in soup.find_all("a", href=True):
            href = urljoin(response.url, a["href"])
            label = clean_text(a.get_text(" ", strip=True), 120)
            if KEYWORDS.search(label + " " + href):
                links.append({"text": label, "url": href})
        result["relevant_links"] = links[:100]
        tables = soup.find_all("table")
        result["table_count"] = len(tables)
        result["table_row_counts"] = [len(t.find_all("tr")) for t in tables[:20]]
        body_text = clean_text(soup.get_text(" ", strip=True), 1000)
        result["page_text_sample"] = body_text
        result["notes"] = (
            "La pagina contiene tabelle HTML; verificare se sono risultati completi."
            if tables else
            "Nessuna tabella HTML statica rilevata: i risultati potrebbero essere caricati dopo la richiesta del browser."
        )
    except Exception as exc:
        result["error"] = f"{type(exc).__name__}: {exc}"
    return result


def main() -> None:
    session = requests.Session()
    session.headers.update(HEADERS)
    results = [inspect_source(session, source) for source in SOURCES]
    output = {
        "project": "NuotoRank Italia",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "purpose": "Ricognizione tecnica delle fonti. Non contiene tempi gara.",
        "sources": results,
    }
    with open("data/source-map.json", "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
        f.write("\n")
    ok = sum(1 for item in results if item.get("ok"))
    print(f"Fonti raggiungibili: {ok}/{len(results)}")
    for item in results:
        print(f"- {item['id']}: HTTP {item.get('http_status', 'ERRORE')} | form={len(item.get('forms', []))} | tabelle={item.get('table_count', 0)}")

if __name__ == "__main__":
    main()
