"""CLI `regdetect`: correr evaluaciones, comparar contra baseline y alertar."""

from __future__ import annotations

import sys
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from . import alerting, report
from .baseline import RunStore
from .config import Settings
from .dataset import dataset_fingerprint, load_dataset
from .evaluator import run_eval
from .prompt_loader import load_prompt
from .providers.base import LLMClient
from .providers.fake import FakeClient
from .providers.registry import get_model
from .regression import compare as compare_runs
from .regression import is_regression, load_thresholds

# Consolas Windows heredadas usan cp1252 y rompen con caracteres del reporte.
for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8", errors="replace")

app = typer.Typer(help="CI/CD para prompts: detecta regresiones contra un golden dataset.")
console = Console()


def _build_client(model: str, fake: bool) -> LLMClient:
    if fake:
        return FakeClient(responder=_fake_responder)
    provider = get_model(model).provider
    if provider == "anthropic":
        from .providers.anthropic_client import AnthropicClient

        return AnthropicClient()
    if provider == "google":
        from .providers.gemini_client import GeminiClient

        return GeminiClient()
    raise typer.BadParameter(f"Proveedor desconocido para el modelo {model}")


def _fake_responder(prompt: str) -> str:
    """Clasificador de juguete por keywords — permite demo/CI sin API keys."""
    # Solo el email final; los few-shots del prompt también contienen keywords.
    text = prompt.split("Email:")[-1].lower()
    if any(w in text for w in ("factura", "cobro", "pago", "invoice", "charge", "refund")):
        category = "billing"
    elif any(w in text for w in ("error", "crash", "bug", "falla", "no funciona", "down")):
        category = "technical"
    elif any(w in text for w in ("contraseña", "password", "cuenta", "login", "account")):
        category = "account"
    else:
        category = "other"
    urgency = "high" if any(w in text for w in ("urgente", "urgent", "ya", "asap")) else "normal"
    return f'{{"category": "{category}", "urgency": "{urgency}"}}'


@app.command()
def run(
    prompt: Path = typer.Option(..., help="Ruta al YAML del prompt versionado"),
    dataset: Path = typer.Option(..., help="Ruta al golden dataset JSONL"),
    model: str = typer.Option("claude-haiku-4-5", help="Modelo del registry"),
    db: Path = typer.Option(Path("runs.db"), help="SQLite de runs"),
    workers: int = typer.Option(4, help="Concurrencia de llamadas"),
    fake: bool = typer.Option(False, help="Usar cliente fake (sin red, demo/CI)"),
) -> None:
    """Evalúa el prompt contra el golden dataset y guarda el run."""
    prompt_config = load_prompt(prompt)
    cases = load_dataset(dataset)
    client = _build_client(model, fake)

    console.print(
        f"Evaluando [bold]{prompt_config.id} v{prompt_config.version}[/] "
        f"con [bold]{model}{' (fake)' if fake else ''}[/] sobre {len(cases)} casos..."
    )
    metrics, results = run_eval(
        cases, prompt_config, client, model, dataset_fingerprint(dataset), max_workers=workers
    )
    run_id = RunStore(db).save_run(metrics, results)

    console.print(report.to_markdown(metrics))
    console.print(f"\nRun guardado: [bold green]{run_id}[/]")


@app.command()
def compare(
    run_id: str = typer.Option(None, help="Run a comparar (default: el más reciente)"),
    db: Path = typer.Option(Path("runs.db")),
    thresholds: Path = typer.Option(Path("regression.yaml"), help="Umbrales de regresión"),
    output: Path = typer.Option(None, help="Escribir reporte markdown a este archivo"),
    slack: bool = typer.Option(False, help="Alertar a Slack si hay regresión"),
) -> None:
    """Compara un run contra el baseline; exit code 1 si hay regresión."""
    store = RunStore(db)
    run_id = run_id or store.latest_run_id()
    baseline_id = store.baseline_run_id()
    if run_id is None:
        raise typer.BadParameter("No hay runs guardados")
    if baseline_id is None:
        raise typer.BadParameter("No hay baseline; usa `regdetect set-baseline <run_id>`")

    current = store.get_run(run_id)
    baseline = store.get_run(baseline_id)
    findings = compare_runs(baseline, current, load_thresholds(thresholds))

    markdown = report.to_markdown(current, baseline, findings)
    if output:
        output.write_text(markdown, encoding="utf-8")
    console.print(markdown)

    if is_regression(findings):
        if slack:
            webhook = Settings().slack_webhook_url
            if webhook:
                alerting.send_slack(webhook, alerting.build_slack_payload(current, findings))
                console.print("[yellow]Alerta enviada a Slack[/]")
            else:
                console.print("[yellow]SLACK_WEBHOOK_URL no configurado; alerta omitida[/]")
        raise typer.Exit(code=1)


@app.command("set-baseline")
def set_baseline(run_id: str, db: Path = typer.Option(Path("runs.db"))) -> None:
    """Fija un run como baseline de referencia."""
    RunStore(db).set_baseline(run_id)
    console.print(f"Baseline fijado: [bold green]{run_id}[/]")


@app.command("runs")
def list_runs(db: Path = typer.Option(Path("runs.db"))) -> None:
    """Lista los runs guardados."""
    store = RunStore(db)
    baseline_id = store.baseline_run_id()
    table = Table("run_id", "fecha", "prompt", "modelo", "accuracy", "costo", "baseline")
    for run_id, m in store.list_runs():
        table.add_row(
            run_id,
            m.created_at,
            f"{m.prompt_id} v{m.prompt_version}",
            m.model,
            f"{m.accuracy:.1%}",
            f"${m.total_cost_usd:.4f}",
            "*" if run_id == baseline_id else "",
        )
    console.print(table)


if __name__ == "__main__":
    app()
