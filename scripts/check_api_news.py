#!/usr/bin/env python3
"""
Monitora lançamento de API oficial do Google Pomelli.
Roda semanalmente via cron. Salva relatório em reports/.
"""

import subprocess
import sys
import json
from datetime import datetime
from pathlib import Path

REPORTS_DIR = Path(__file__).parent.parent / "reports"
REPORTS_DIR.mkdir(exist_ok=True)

QUERIES = [
    "Google Pomelli API official release 2026",
    "labs.google.com/pomelli API endpoint documentation",
    "Pomelli MCP server Google Labs",
    "Pomelli programmatic access API key",
]

def search_with_gemini(query: str) -> str:
    try:
        result = subprocess.run(
            ["gemini", "-p", f"Pesquise na web: {query}. Retorne apenas fatos concretos encontrados, sem especulação. Se não houver novidade, diga 'sem novidade'."],
            capture_output=True, text=True, timeout=60
        )
        return result.stdout.strip() or result.stderr.strip()
    except Exception as e:
        return f"Erro: {e}"

def main():
    today = datetime.now().strftime("%Y-%m-%d")
    report_file = REPORTS_DIR / f"api_check_{today}.md"

    lines = [
        f"# Monitoramento API Pomelli — {today}\n",
        "Verificação semanal automática de lançamento de API oficial do Google Pomelli.\n",
    ]

    found_something = False

    for query in QUERIES:
        print(f"Pesquisando: {query}", flush=True)
        result = search_with_gemini(query)

        lines.append(f"\n## Query: `{query}`\n")
        lines.append(f"{result}\n")

        if any(kw in result.lower() for kw in ["api", "endpoint", "release", "available", "documentation", "key"]):
            found_something = True

    # Resumo executivo
    status = "🔴 SEM NOVIDADE" if not found_something else "🟢 POSSÍVEL NOVIDADE — REVISAR"
    lines.insert(2, f"**Status:** {status}\n")

    report_content = "\n".join(lines)
    report_file.write_text(report_content)
    print(f"\nRelatório salvo: {report_file}", flush=True)

    # Se encontrou algo relevante, notifica via arquivo de alerta
    if found_something:
        alert_file = REPORTS_DIR / "ALERT_api_found.md"
        alert_file.write_text(
            f"# ALERTA: Possível novidade sobre API do Pomelli\n\n"
            f"Data: {today}\n\n"
            f"Ver relatório completo: {report_file}\n"
        )
        print("⚠️  ALERTA: Possível novidade encontrada. Ver reports/ALERT_api_found.md", flush=True)

    # Mantém apenas últimos 12 relatórios
    all_reports = sorted(REPORTS_DIR.glob("api_check_*.md"))
    for old in all_reports[:-12]:
        old.unlink()

    return 0 if not found_something else 1

if __name__ == "__main__":
    sys.exit(main())
