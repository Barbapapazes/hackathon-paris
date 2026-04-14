import argparse
import asyncio
import json
import math
import statistics
import time
from pathlib import Path
from typing import Any

from activities import (
    _enrich_editor_result_with_sources,
    _extract_current_affirmation,
    _extract_previous_context_phrases,
    agent_contexte,
    agent_editeur,
    agent_routeur,
    agent_statistique,
    agent_traducteur,
)


BASE_DIR = Path(__file__).resolve().parent
DEFAULT_INPUT = BASE_DIR / "fixtures" / "political_agent_cases.fr.json"


def _load_cases(path: Path) -> list[dict[str, Any]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, list):
        raise ValueError("Le fichier de cas doit contenir une liste JSON.")
    return payload


def _percentile(values: list[float], q: float) -> float:
    if not values:
        return 0.0
    if len(values) == 1:
        return values[0]
    ordered = sorted(values)
    pos = (len(ordered) - 1) * q
    lower = math.floor(pos)
    upper = math.ceil(pos)
    if lower == upper:
        return ordered[lower]
    frac = pos - lower
    return ordered[lower] * (1.0 - frac) + ordered[upper] * frac


def _ms(start: float, end: float) -> float:
    return round((end - start) * 1000.0, 1)


def _build_agent_input(case: dict[str, Any]) -> dict[str, Any]:
    current_json = case.get("current_json", {})
    last_minute_json = case.get("last_minute_json", {})
    affirmation = _extract_current_affirmation(current_json)
    contexte_precedent = " ".join(
        _extract_previous_context_phrases(last_minute_json, affirmation)
    )
    return {
        "personne": current_json.get("personne", "Intervenant inconnu"),
        "question_posee": current_json.get("question_posee", ""),
        "affirmation": affirmation,
        "contexte_precedent": contexte_precedent,
    }


async def _measure_case(case: dict[str, Any], deadline_ms: int) -> dict[str, Any]:
    data = _build_agent_input(case)

    total_start = time.perf_counter()

    t0 = time.perf_counter()
    traduction = await agent_traducteur(data)
    t1 = time.perf_counter()
    affirmation_propre = traduction.get("affirmation_propre", data["affirmation"])

    routed_input = dict(data)
    routed_input["affirmation"] = affirmation_propre

    t2 = time.perf_counter()
    routage = await agent_routeur(routed_input)
    t3 = time.perf_counter()
    agent_cible = str(routage.get("agent_cible", "aucun")).strip().lower()
    affirmation_finale = routage.get("affirmation_propre", affirmation_propre)

    agent_input = dict(data)
    agent_input["affirmation"] = affirmation_finale

    rapports_bruts: list[dict[str, Any]] = []
    agent_stage_ms = 0.0
    search_and_agent_label = "aucun"

    if agent_cible == "statistique":
        a0 = time.perf_counter()
        rapports_bruts = [await agent_statistique(agent_input)]
        a1 = time.perf_counter()
        agent_stage_ms = _ms(a0, a1)
        search_and_agent_label = "statistique"
    elif agent_cible == "contexte":
        a0 = time.perf_counter()
        rapports_bruts = [await agent_contexte(agent_input)]
        a1 = time.perf_counter()
        agent_stage_ms = _ms(a0, a1)
        search_and_agent_label = "contexte"

    e0 = time.perf_counter()
    resultat_final = await agent_editeur(
        contexte_precedent=data["contexte_precedent"],
        affirmation_actuelle=data["affirmation"],
        rapports_agents=rapports_bruts,
    )
    e1 = time.perf_counter()

    if isinstance(resultat_final, dict):
        resultat_final = _enrich_editor_result_with_sources(resultat_final, rapports_bruts)

    total_end = time.perf_counter()

    total_ms = _ms(total_start, total_end)
    margin_ms = round(deadline_ms - total_ms, 1)

    return {
        "id": case.get("id"),
        "category": case.get("category"),
        "agent_cible": agent_cible,
        "expected_route": case.get("expected_route"),
        "route_ok": agent_cible == case.get("expected_route"),
        "translation_changed": affirmation_propre != data["affirmation"],
        "timings_ms": {
            "traducteur": _ms(t0, t1),
            "routeur": _ms(t2, t3),
            "agent_specialise": agent_stage_ms,
            "editeur": _ms(e0, e1),
            "total": total_ms,
        },
        "deadline_ms": deadline_ms,
        "margin_ms": margin_ms,
        "deadline_respected": total_ms <= deadline_ms,
        "specialized_stage": search_and_agent_label,
        "resultat_final": resultat_final,
    }


def _print_summary(results: list[dict[str, Any]], deadline_ms: int) -> None:
    totals = [float(item["timings_ms"]["total"]) for item in results]
    respected = sum(1 for item in results if item["deadline_respected"])
    by_agent: dict[str, list[float]] = {}
    for item in results:
        by_agent.setdefault(str(item["agent_cible"]), []).append(
            float(item["timings_ms"]["total"])
        )

    print(
        f"Claims: {len(results)} | deadline={deadline_ms} ms | "
        f"deadline respectee: {respected}/{len(results)}"
    )
    print(
        "Latence totale ms | "
        f"p50={_percentile(totals, 0.50):.1f} | "
        f"p95={_percentile(totals, 0.95):.1f} | "
        f"max={max(totals) if totals else 0.0:.1f} | "
        f"moyenne={statistics.mean(totals) if totals else 0.0:.1f}"
    )
    for agent_name, values in sorted(by_agent.items()):
        print(
            f"Agent={agent_name} | n={len(values)} | "
            f"moyenne={statistics.mean(values):.1f} ms | "
            f"p95={_percentile(values, 0.95):.1f} ms | "
            f"max={max(values):.1f} ms"
        )


def _print_case(item: dict[str, Any]) -> None:
    final = item.get("resultat_final", {})
    banner = bool(isinstance(final, dict) and final.get("afficher_bandeau"))
    reason = ""
    if isinstance(final, dict) and not banner:
        reason = str(final.get("raison", "")).strip()

    print(
        f"{item['id']} | agent={item['agent_cible']} | total={item['timings_ms']['total']} ms | "
        f"traducteur={item['timings_ms']['traducteur']} | "
        f"routeur={item['timings_ms']['routeur']} | "
        f"{item['specialized_stage']}={item['timings_ms']['agent_specialise']} | "
        f"editeur={item['timings_ms']['editeur']} | "
        f"marge={item['margin_ms']} | ok_deadline={item['deadline_respected']} | "
        f"bandeau={banner}"
        + (f" | raison={reason}" if reason else "")
    )


async def _main() -> int:
    parser = argparse.ArgumentParser(
        description="Mesure les temps d'execution par claim pour Veristral."
    )
    parser.add_argument(
        "--input",
        default=str(DEFAULT_INPUT),
        help="Chemin du fichier JSON de cas.",
    )
    parser.add_argument(
        "--deadline-ms",
        type=int,
        default=60000,
        help="Deadline cible par claim en millisecondes.",
    )
    parser.add_argument(
        "--output",
        default="",
        help="Fichier JSON optionnel pour ecrire les mesures.",
    )
    args = parser.parse_args()

    cases = _load_cases(Path(args.input))
    results = []
    for case in cases:
        item = await _measure_case(case, deadline_ms=args.deadline_ms)
        results.append(item)
        _print_case(item)

    _print_summary(results, deadline_ms=args.deadline_ms)

    if args.output:
        out = Path(args.output)
        out.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Mesures ecrites dans {out}")

    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(_main()))
