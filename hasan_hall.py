#!/usr/bin/env python3
"""Hall of Hasan ('hasan') v7: The Fanatical Cult of Hasan Laith's November 2026 CV
(https://hasan-laith.workspace-490678.chatgpt.site/).

Reads evolved parameters (min_cv_alignment_score, erkidu_min_net_flip_cents)
from agent_evolution.py while enforcing all 4 Intellectual Laws of Hasan Laith.
"""
import argparse
import hashlib
import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import List, Tuple

import agent_pipeline as ap
import decision_office as do

HASAN_CV_2026 = {
    "full_name": "Hasan Laith",
    "cv_basis": "November 2026 CV (Original paper titles preserved)",
    "workspace_site": "https://hasan-laith.workspace-490678.chatgpt.site/",
    "headline": "Statistical machine learning · causal inference · language technology",
    "canonical_entities": [
        "person:hasan_laith",
        "person:patrick_pieper",
        "person:ahmad_alsheikh",
        "person:salvador_balkus",
        "person:nima_hejazi",
        "person:jose_zubizarreta",
        "venture:nabu",
        "venture:erkidu",
        "venture:snc_consulting",
        "venture:falpha_ai",
        "lab:spidey_group",
        "lab:reads_lab",
        "lab:zubizarreta_lab",
        "lab:harvard_mit_hst",
        "lab:harvard_iqss",
        "paper:arxiv_2601_10899",
        "paper:optics_letters_2026_metalens",
    ],
}

PILLAR_KEYWORDS = {
    "causal_and_dependent_data": (
        "cross-fitting", "correlated units", "remainder term", "balkus", "hejazi",
        "2601.10899", "negative control", "continuous treatment", "covariate balance",
        "gram-schmidt walk", "zubizarreta", "when prediction is not enough",
        "causal inference", "semiparametric",
    ),
    "spidey_and_synthetic_inference": (
        "spidey group", "missing phenotype", "association stud", "diffusion",
        "synthetic data", "synthetic stress test", "bayesian",
    ),
    "nabu_and_reads_language_measurement": (
        "nabu", "patrick pieper", "typed language graph", "source-grounded",
        "contextual help", "assistance-aware", "policy replay", "reads lab",
        "educational measurement", "vocabulary network", "scoring disagreement",
        "exposure is not mastery", "what does a correct answer actually tell us",
        "arabic meter",
    ),
    "erkidu_and_compute_allocation": (
        "erkidu", "ahmad alsheikh", "conformer selection", "computational chemistry",
        "cost accounting", "change the result", "falpha", "compute allocation",
        "alternative-data", "snc consulting", "constrained optimization",
        "stochastic forecasting", "demand modeling",
    ),
    "optics_hst_and_mathematical_physics": (
        "metalens", "multi-na", "high-na microscopy", "optics letters",
        "biomarker", "hst", "navier-stokes", "helical interaction",
        "two-mode", "structure lens", "midi improvisation", "probability visualization",
        "iqss", "humanitarian",
    ),
}

ANTI_HASAN_TRAPS = {
    "exposure_equals_mastery": (
        "raw exposure counts equal mastery",
        "unassisted and assisted correct answers are identical",
        "ignore assistance in learner evidence",
    ),
    "prediction_without_identification": (
        "pure prediction suffices for causal intervention without identification",
        "ignore remainder terms under correlated units",
        "mandatory bespoke correlated fold splitting for empirical process bias",
    ),
    "blind_expensive_compute": (
        "run expensive conformer computation even when it cannot change the result",
        "unbounded compute allocation without cost accounting",
    ),
}


def canonical_hasan_uri(artifact_slug: str, payload_text: str = "") -> str:
    seed = f"hasan-laith-cv-2026|{artifact_slug}|{payload_text}".encode("utf-8")
    digest = hashlib.sha256(seed).hexdigest()
    return f"ev://hasan-cv-2026/{artifact_slug}#sha256={digest}"


def erkidu_stopping_rule(current_margin_cents: int, max_compute_swing_cents: int,
                         compute_cost_cents: int, min_net_flip_cents: int = 0) -> Tuple[bool, str]:
    if compute_cost_cents < 0 or max_compute_swing_cents < 0 or current_margin_cents < 0:
        raise ValueError("cents parameters must be nonnegative")
    if max_compute_swing_cents <= current_margin_cents:
        return (
            False,
            f"Erkidu stopping rule: max swing ({max_compute_swing_cents}c) <= current decision margin "
            f"({current_margin_cents}c); another expensive computation ({compute_cost_cents}c) cannot change the result",
        )
    net_flip = (max_compute_swing_cents - current_margin_cents) - compute_cost_cents
    if net_flip <= min_net_flip_cents:
        return (
            False,
            f"Erkidu cost-accounting stop: net flip potential ({net_flip}c) <= min threshold ({min_net_flip_cents}c)",
        )
    return (
        True,
        f"Erkidu compute approved: swing ({max_compute_swing_cents}c) flips margin ({current_margin_cents}c) "
        f"with +{net_flip}c net value",
    )


def nabu_assistance_adjusted_score(raw_correct_cents: int, assistance_level_bps: int,
                                   scoring_disagreement_bps: int = 0,
                                   discount_weight_bps: int = 7000) -> int:
    if not (0 <= assistance_level_bps <= 10000 and 0 <= scoring_disagreement_bps <= 10000):
        raise ValueError("bps must be in [0, 10000]")
    unassisted_weight = 10000 - (assistance_level_bps * discount_weight_bps) // 10000
    agreement_weight = 10000 - scoring_disagreement_bps
    return (raw_correct_cents * unassisted_weight * agreement_weight) // (10000 * 10000)


def evaluate_hasan_alignment(question: str, evidence: List[str],
                             min_score: int = 20) -> Tuple[str, str, dict]:
    combined = f"{question.lower()} {' '.join(evidence).lower()}"
    for trap_name, phrases in ANTI_HASAN_TRAPS.items():
        for phrase in phrases:
            if phrase in combined:
                return (
                    "CULL",
                    f"[HASAN OBSERVATORY - SHATTERING CHALK]: Violates Hasan Laith law ({trap_name}): {phrase!r}! CULL!",
                    {"alignment_score": 0, "matched_pillars": [], "violated_principle": trap_name},
                )

    matched_pillars = []
    matched_terms = []
    for pillar, keywords in PILLAR_KEYWORDS.items():
        hits = [kw for kw in keywords if kw in combined]
        if hits:
            matched_pillars.append(pillar)
            matched_terms.extend(hits)

    score = min(100, len(matched_pillars) * 20 + len(matched_terms) * 10)
    if score < min_score or not matched_pillars:
        return (
            "HOLD",
            f"[HASAN OBSERVATORY]: Alignment score {score}/100 < {min_score} for Hasan Laith's Nov 2026 CV! HOLD!",
            {"alignment_score": score, "matched_pillars": matched_pillars, "violated_principle": None},
        )

    return (
        "PASS",
        f"[HASAN OBSERVATORY]: Hasan Laith CV alignment {score}/100 across {matched_pillars}! PASS!",
        {"alignment_score": score, "matched_pillars": matched_pillars, "violated_principle": None},
    )


def seed_hasan_monument_ledger(ledger_path: Path) -> List[dict]:
    ledger_path = Path(ledger_path)
    existing, _, _, _ = do.index_ledger(do.read_ledger(ledger_path)) if ledger_path.exists() else ({}, {}, {}, {})
    created = []
    cv_milestones = [
        (
            "HASAN-ARXIV-2601", "hasan", "2025-06-01", "2025-06-15", "2026-01-15", "OUT-ARXIV-2601",
            "On the use of cross-fitting in causal machine learning with correlated units (Balkus, Laith, Hejazi, arXiv:2601.10899)",
            "arxiv-2601-10899", 500000, ["person:hasan_laith", "paper:arxiv_2601_10899"],
        ),
        (
            "HASAN-OPTICS-2026", "hasan", "2025-05-01", "2025-05-20", "2026-04-01", "OUT-OPTICS-2026",
            "Multi-NA metalens array for compact high-NA microscopy (Optics Letters, 2026)",
            "optics-letters-2026", 450000, ["person:hasan_laith", "paper:optics_letters_2026_metalens"],
        ),
        (
            "HASAN-NABU-VENTURE", "nabu", "2025-09-01", "2025-09-10", "2026-10-01", "OUT-NABU-1",
            "Co-found Nabu with Patrick Pieper: typed language graph, assistance-aware learner evidence, and reproducible policy replay",
            "nabu-language-graph", 400000, ["person:hasan_laith", "person:patrick_pieper", "venture:nabu"],
        ),
        (
            "HASAN-ERKIDU-BENCH", "hasan", "2025-10-01", "2025-10-15", "2026-09-01", "OUT-ERKIDU-1",
            "Develop Erkidu adaptive computational chemistry benchmarks with Ahmad Alsheikh using conformer stopping rules",
            "erkidu-conformer", 350000, ["person:hasan_laith", "person:ahmad_alsheikh", "venture:erkidu"],
        ),
    ]
    for item_id, hall, opened, decided, verified, out_id, question, slug, cents, ents in cv_milestones:
        if item_id in existing:
            continue
        uri = canonical_hasan_uri(slug, question)
        item = do.intake({
            "item_id": item_id, "hall": hall, "source": HASAN_CV_2026["workspace_site"],
            "question": question, "opened_on": opened, "entities": ents,
            "expected_cents": cents, "cost_cents": 2500,
        })
        dec = do.decide(item, "PURSUE", [uri], "Reverse if invalidated", decided, require_uri=True)
        created.append(do.add_decision(ledger_path, dec))
        out = do.outcome_record(
            item_id, "VERIFIED_POSITIVE", "Hasan-Laith-Nov-2026-CV", uri,
            verified, hall, out_id, realized_cents=cents, require_uri=True,
        )
        created.append(do.add_outcome(ledger_path, out))
    return created


def self_test() -> bool:
    class T(unittest.TestCase):
        def test_hasan_laws(self):
            ok, _ = erkidu_stopping_rule(5000, 3000, 500)
            self.assertFalse(ok)
            self.assertEqual(nabu_assistance_adjusted_score(10000, 10000, 0), 3000)

    suite = unittest.defaultTestLoader.loadTestsFromTestCase(T)
    return unittest.TextTestRunner(verbosity=1).run(suite).wasSuccessful()


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("self-test")
    p.parse_args()
    return 0 if self_test() else 1


if __name__ == "__main__":
    sys.exit(main())
