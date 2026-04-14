import argparse
import asyncio
import json
from pathlib import Path
from typing import Any

from activities import (
    _extract_current_affirmation,
    _extract_previous_context_phrases,
    analyze_debate_line,
    agent_contexte,
    agent_routeur,
    agent_statistique,
    agent_traducteur,
)

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_INPUT = BASE_DIR / "fixtures" / "political_agent_cases.fr.json"
EXPECTED_OUTCOMES = {
    "stat-01": {
        "should_show_banner": True,
        "expected_summary": "Oui. Chiffre attendu: autour de 2 à 3 millions de chômeurs selon l'indicateur retenu, pas 7 millions.",
    },
    "stat-02": {
        "should_show_banner": True,
        "expected_summary": "Oui. Le taux normal de TVA en France est 20 %, pas 25 %.",
    },
    "stat-03": {
        "should_show_banner": True,
        "expected_summary": "Oui. Le SMIC net n'est pas déjà à 2 000 euros par mois.",
    },
    "stat-04": {
        "should_show_banner": True,
        "expected_summary": "Oui. Les dépenses publiques sont très élevées mais pas à 70 % du PIB.",
    },
    "stat-05": {
        "should_show_banner": True,
        "expected_summary": "Oui. L'âge légal de départ à la retraite est bien de 64 ans.",
    },
    "stat-06": {
        "should_show_banner": True,
        "expected_summary": "Oui. La France métropolitaine compte bien 13 régions.",
    },
    "stat-07": {
        "should_show_banner": True,
        "expected_summary": "Oui. Le mandat présidentiel dure bien 5 ans.",
    },
    "stat-08": {
        "should_show_banner": True,
        "expected_summary": "Oui. La durée légale du travail est bien de 35 heures par semaine.",
    },
    "stat-09": {
        "should_show_banner": True,
        "expected_summary": "Oui. La France compte bien 101 départements.",
    },
    "stat-10": {
        "should_show_banner": True,
        "expected_summary": "Oui. La population française est nettement supérieure à 50 millions d'habitants.",
    },
    "stat-11": {
        "should_show_banner": True,
        "expected_summary": "Oui. Le déficit public est élevé mais pas à 12 % du PIB dans la situation courante française.",
    },
    "stat-12": {
        "should_show_banner": True,
        "expected_summary": "Oui. La France compte bien davantage que 10 000 communes.",
    },
    "stat-13": {
        "should_show_banner": True,
        "expected_summary": "Oui. L'inflation n'a pas atteint 15 % en France dans la période récente.",
    },
    "stat-14": {
        "should_show_banner": True,
        "expected_summary": "Oui. Le budget de l'État est très supérieur à 50 milliards d'euros.",
    },
    "stat-15": {
        "should_show_banner": True,
        "expected_summary": "Oui. L'école française n'accueille pas 25 millions d'élèves.",
    },
    "stat-16": {
        "should_show_banner": True,
        "expected_summary": "Oui. Le Sénat compte 348 sénateurs, pas 500.",
    },
    "stat-17": {
        "should_show_banner": True,
        "expected_summary": "Oui. L'Assemblée nationale compte 577 députés, pas 400.",
    },
    "stat-18": {
        "should_show_banner": True,
        "expected_summary": "Oui. La majorité civile est à 18 ans, pas 16 ans.",
    },
    "stat-19": {
        "should_show_banner": True,
        "expected_summary": "Oui. La retraite à taux plein ne se résume pas à exactement 30 ans de cotisation.",
    },
    "stat-20": {
        "should_show_banner": True,
        "expected_summary": "Oui. Le nucléaire représente une part majoritaire de l'électricité française, mais pas 95 %.",
    },
    "stat-21": {
        "should_show_banner": True,
        "expected_summary": "Oui. La France ne compte pas un million de policiers.",
    },
    "stat-22": {
        "should_show_banner": True,
        "expected_summary": "Oui. La France a bien davantage que 20 prisons.",
    },
    "stat-23": {
        "should_show_banner": True,
        "expected_summary": "Oui. La vitesse maximale sur autoroute est 130 km/h en règle générale, pas 150 km/h.",
    },
    "stat-24": {
        "should_show_banner": True,
        "expected_summary": "Oui. Un logement sur deux n'est pas un logement social en France.",
    },
    "stat-25": {
        "should_show_banner": True,
        "expected_summary": "Oui. Les allocations familiales ne sont pas uniformément de 1 000 euros pour toutes les familles.",
    },
    "stat-clean-26": {
        "should_show_banner": True,
        "expected_summary": "Oui. Le traducteur doit garder la correction finale: '3 millions', puis l'agent statistique doit fact-checker ce chiffre.",
    },
    "stat-clean-27": {
        "should_show_banner": True,
        "expected_summary": "Oui. Le traducteur doit garder '20 %', qui correspond au bon taux normal de TVA.",
    },
    "stat-clean-28": {
        "should_show_banner": True,
        "expected_summary": "Oui. Le traducteur doit garder '1 600 euros nets' comme chiffre final à vérifier.",
    },
    "stat-29": {
        "should_show_banner": True,
        "expected_summary": "Oui. La France ne compte pas 10 000 hôpitaux publics.",
    },
    "stat-30": {
        "should_show_banner": True,
        "expected_summary": "Oui. Le mandat présidentiel est de 5 ans, pas 6 ans.",
    },
    "ctx-31": {
        "should_show_banner": True,
        "expected_summary": "Oui. Le bandeau doit rappeler le contexte institutionnel de l'adoption de la réforme des retraites.",
    },
    "ctx-32": {
        "should_show_banner": True,
        "expected_summary": "Oui. Le bandeau doit expliquer le processus de promulgation et le contexte du texte de loi.",
    },
    "ctx-33": {
        "should_show_banner": True,
        "expected_summary": "Oui. Le bandeau doit contextualiser les effets de la guerre en Ukraine sur l'énergie.",
    },
    "ctx-34": {
        "should_show_banner": True,
        "expected_summary": "Oui. Le bandeau doit contextualiser l'attentat d'Arras et ses conséquences politiques.",
    },
    "ctx-35": {
        "should_show_banner": True,
        "expected_summary": "Oui. Le bandeau doit contextualiser la grève contre la réforme des retraites.",
    },
    "ctx-36": {
        "should_show_banner": True,
        "expected_summary": "Oui. Le bandeau doit contextualiser le bombardement et la crise diplomatique.",
    },
    "ctx-37": {
        "should_show_banner": True,
        "expected_summary": "Oui. Le bandeau doit expliquer ce que le décret a changé.",
    },
    "ctx-38": {
        "should_show_banner": True,
        "expected_summary": "Oui. Le bandeau doit contextualiser le vote et le climat à l'Assemblée.",
    },
    "ctx-39": {
        "should_show_banner": True,
        "expected_summary": "Oui. Le bandeau doit rappeler le contexte et la portée du traité évoqué.",
    },
    "ctx-40": {
        "should_show_banner": True,
        "expected_summary": "Oui. Le bandeau doit contextualiser la crise sanitaire et les failles évoquées.",
    },
    "mix-41": {
        "should_show_banner": True,
        "expected_summary": "Oui. Cas événement + chiffre: le routage attendu est statistique, pas contexte.",
    },
    "mix-42": {
        "should_show_banner": True,
        "expected_summary": "Oui. Cas réforme + âge légal: le routage attendu est statistique car il y a un chiffre.",
    },
    "mix-43": {
        "should_show_banner": True,
        "expected_summary": "Oui. Cas guerre + montant: le routage attendu est statistique.",
    },
    "mix-44": {
        "should_show_banner": True,
        "expected_summary": "Oui. Cas grève + durée: le routage attendu est statistique.",
    },
    "mix-45": {
        "should_show_banner": True,
        "expected_summary": "Oui. Cas bombardement + victimes: le routage attendu est statistique.",
    },
    "none-46": {
        "should_show_banner": False,
        "expected_summary": "Non. Opinion générale sans fait vérifiable.",
    },
    "none-47": {
        "should_show_banner": False,
        "expected_summary": "Non. Jugement de valeur sans fait vérifiable.",
    },
    "none-48": {
        "should_show_banner": False,
        "expected_summary": "Non. Intention politique sans élément vérifiable.",
    },
    "none-49": {
        "should_show_banner": False,
        "expected_summary": "Non. Formule rhétorique sans contenu factuel.",
    },
    "none-50": {
        "should_show_banner": False,
        "expected_summary": "Non. Appréciation subjective sans fait vérifiable.",
    },
}


def _load_cases(path: Path) -> list[dict[str, Any]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, list):
        raise ValueError("Le fichier de cas doit contenir une liste JSON.")
    return payload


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


def _banner_preview(activity_result: dict[str, Any]) -> str:
    if not isinstance(activity_result, dict):
        return "resultat_invalide"
    if not activity_result.get("afficher_bandeau"):
        reason = str(activity_result.get("raison", "")).strip()
        if reason:
            return f"PAS_DE_BANDEAU | raison={reason}"
        return "PAS_DE_BANDEAU"

    verdict = str(activity_result.get("verdict_global", "")).strip()
    banner_label = str(activity_result.get("banner_label", "")).strip()
    banner_color = str(activity_result.get("banner_color", "")).strip()
    explications = activity_result.get("explications")
    snippets: list[str] = []
    if isinstance(explications, dict):
        for key in ["statistique", "contexte", "rhetorique", "coherence"]:
            value = explications.get(key)
            if isinstance(value, dict):
                texte = str(value.get("texte", "")).strip()
                source = str(value.get("source", "")).strip()
                url = str(value.get("url", "")).strip()
                chunk = f"{key}: {texte}" if texte else f"{key}:"
                if source:
                    chunk += f" | source={source}"
                if url:
                    chunk += f" | url={url}"
                snippets.append(chunk)
            elif isinstance(value, str) and value.strip():
                snippets.append(f"{key}: {value.strip()}")

    parts = []
    if banner_label:
        parts.append(f"bandeau={banner_label}")
    if banner_color:
        parts.append(f"couleur={banner_color}")
    if verdict:
        parts.append(f"verdict={verdict}")
    if snippets:
        parts.append(" || ".join(snippets))
    return "BANDEAU | " + " | ".join(parts) if parts else "BANDEAU"


def _expected_preview(case: dict[str, Any]) -> str:
    expected = EXPECTED_OUTCOMES.get(str(case.get("id")), {})
    should_show = expected.get("should_show_banner")
    summary = str(expected.get("expected_summary", "")).strip()
    if should_show is None and not summary:
        return ""
    prefix = (
        "ATTENDU | afficher_bandeau=true"
        if should_show
        else "ATTENDU | afficher_bandeau=false"
    )
    if summary:
        return f"{prefix} | {summary}"
    return prefix


def _render_result_line(item: dict[str, Any], show_expected: bool) -> str:
    status = "OK" if item["route_ok"] and item["translation_ok"] else "KO"
    line = (
        f"[{status}] {item['id']} "
        f"expected={item['expected_route']} actual={item['agent_cible']} "
        f"translation_changed={item['translation_changed']}"
    )
    if item.get("banner_preview"):
        line += f" | {item['banner_preview']}"
    if show_expected and item.get("expected_preview"):
        line += f" | {item['expected_preview']}"
    return line


async def _run_case(case: dict[str, Any], route_only: bool) -> dict[str, Any]:
    data = _build_agent_input(case)
    translation = await agent_traducteur(data)
    cleaned_affirmation = translation.get("affirmation_propre", data["affirmation"])
    routed_input = dict(data)
    routed_input["affirmation"] = cleaned_affirmation

    routing = await agent_routeur(routed_input)
    agent_cible = str(routing.get("agent_cible", "aucun")).strip().lower()

    result: dict[str, Any] = {
        "id": case.get("id"),
        "category": case.get("category"),
        "expected_route": case.get("expected_route"),
        "route_ok": agent_cible == case.get("expected_route"),
        "expected_translation_change": bool(
            case.get("expected_translation_change", False)
        ),
        "translation_changed": cleaned_affirmation != data["affirmation"],
        "translation_ok": (
            (cleaned_affirmation != data["affirmation"])
            == bool(case.get("expected_translation_change", False))
        ),
        "original_affirmation": data["affirmation"],
        "cleaned_affirmation": cleaned_affirmation,
        "agent_cible": agent_cible,
    }

    if route_only or agent_cible == "aucun":
        return result

    if agent_cible == "statistique":
        result["agent_result"] = await agent_statistique(routed_input)
        return result

    if agent_cible == "contexte":
        result["agent_result"] = await agent_contexte(routed_input)
        return result

    result["agent_result"] = {"error": f"agent inconnu: {agent_cible}"}
    return result


async def _run_case_full_activity(case: dict[str, Any]) -> dict[str, Any]:
    current_json = case.get("current_json", {})
    last_minute_json = case.get("last_minute_json", {})
    activity_result = await analyze_debate_line(current_json, last_minute_json)

    data = _build_agent_input(case)
    translation = await agent_traducteur(data)
    cleaned_affirmation = translation.get("affirmation_propre", data["affirmation"])
    routed_input = dict(data)
    routed_input["affirmation"] = cleaned_affirmation
    routing = await agent_routeur(routed_input)
    agent_cible = str(routing.get("agent_cible", "aucun")).strip().lower()

    return {
        "id": case.get("id"),
        "category": case.get("category"),
        "expected_route": case.get("expected_route"),
        "route_ok": agent_cible == case.get("expected_route"),
        "expected_translation_change": bool(
            case.get("expected_translation_change", False)
        ),
        "translation_changed": cleaned_affirmation != data["affirmation"],
        "translation_ok": (
            (cleaned_affirmation != data["affirmation"])
            == bool(case.get("expected_translation_change", False))
        ),
        "original_affirmation": data["affirmation"],
        "cleaned_affirmation": cleaned_affirmation,
        "agent_cible": agent_cible,
        "activity_result": activity_result,
        "banner_preview": _banner_preview(activity_result),
        "expected_preview": _expected_preview(case),
    }


async def _main() -> int:
    parser = argparse.ArgumentParser(
        description="Teste uniquement les agents workflows sur un jeu de cas JSON."
    )
    parser.add_argument(
        "--input",
        default=str(DEFAULT_INPUT),
        help="Chemin vers le fichier JSON des cas.",
    )
    parser.add_argument(
        "--output",
        default="",
        help="Chemin optionnel vers un fichier JSON de résultats.",
    )
    parser.add_argument(
        "--route-only",
        action="store_true",
        help="Teste seulement traducteur + routeur, sans appeler l'agent spécialisé.",
    )
    parser.add_argument(
        "--full-activity",
        action="store_true",
        help="Teste le flux complet analyze_debate_line de activities.py.",
    )
    parser.add_argument(
        "--show-banners-only",
        action="store_true",
        help="N'affiche dans le résumé console que les cas avec afficher_bandeau=true.",
    )
    parser.add_argument(
        "--show-expected",
        action="store_true",
        help="Affiche aussi l'attendu métier pour chaque cas.",
    )
    args = parser.parse_args()

    input_path = Path(args.input)
    cases = _load_cases(input_path)
    results = []
    for case in cases:
        if args.full_activity:
            item = await _run_case_full_activity(case)
        else:
            item = await _run_case(case, route_only=args.route_only)
        results.append(item)
        if args.full_activity:
            if args.show_banners_only:
                activity_result = item.get("activity_result")
                if not isinstance(activity_result, dict) or not activity_result.get(
                    "afficher_bandeau"
                ):
                    continue
            print(_render_result_line(item, show_expected=args.show_expected))

    route_ok = sum(1 for item in results if item.get("route_ok"))
    translation_ok = sum(1 for item in results if item.get("translation_ok"))
    total = len(results)

    print(
        f"Cas testés: {total} | routage correct: {route_ok}/{total} | "
        f"nettoyage correct: {translation_ok}/{total}"
    )
    if not args.full_activity:
        for item in results:
            status = "OK" if item["route_ok"] and item["translation_ok"] else "KO"
            line = (
                f"[{status}] {item['id']} "
                f"expected={item['expected_route']} actual={item['agent_cible']} "
                f"translation_changed={item['translation_changed']}"
            )
            print(line)
    elif not args.show_banners_only:
        print("Résumé complet déjà affiché au fil de l'eau.")
    else:
        print("Résumé des bandeaux déjà affiché au fil de l'eau.")

    if args.output:
        output_path = Path(args.output)
        output_path.write_text(
            json.dumps(results, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        print(f"Résultats écrits dans {output_path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(_main()))
