#!/usr/bin/env python3
"""Diwan Hall ('diwan_hall.py') v7: The 5-Chair Philosophical & Epistemic Supreme Court
for hall='cross' (Imam Al-Ghazali, René Descartes, Tamim al-Barghouti, Slavoj Žižek,
and Ibn Khaldun).

Standard library only. Zero self-certifying booleans.
"""
import argparse
import hashlib
import json
import sys
import unittest
from dataclasses import asdict, dataclass
from typing import Dict, Tuple

import agent_pipeline as ap
import hasan_hall

VALID_IDENTIFICATION_STRATEGIES = frozenset({
    "gram_schmidt_walk",
    "cross_fitted_double_ml",
    "negative_control_design",
    "instrumental_variable",
    "randomized_experiment",
    "difference_in_differences",
})

PHILOSOPHICAL_HERESIES = {
    "tahafut_causal_naivety": (
        "correlation proves causal necessity",
        "past trend guarantees future continuation without mechanism",
        "cotton burns by nature of fire alone",
    ),
    "evil_demon_credulity": (
        "trust raw sensor feed without adversarial doubt",
        "assume zero spoofing by evil demon",
    ),
    "undignified_capitulation": (
        "surrender core sovereignty for short-term convenience",
        "erase historical memory for quick profit",
    ),
    "ideological_fetishism": (
        "fetishize the kpi while ignoring the real contradiction",
        "pretend the proxy metric is the thing itself",
    ),
    "khaldunian_senility": (
        "bloated luxury overhead with zero frontier asabiyyah",
        "accept sycophantic exaggerated numbers without structural check",
    ),
}


@dataclass(frozen=True)
class PhilosophicalAuditSpec:
    case_id: str
    question: str
    identification_strategy: str
    negative_control_uri: str
    evidence_uris: Tuple[str, ...]
    claimed_cents: int
    verified_cents: int
    assistance_bps: int
    max_loss_cap_cents: int
    sovereign_ip_retained_bps: int
    horizon_days: int
    bureaucratic_overhead_cents: int


def diwan_uri(source: str, slug: str, payload: str = "") -> str:
    digest = hashlib.sha256(f"diwan|{source}|{slug}|{payload}".encode("utf-8")).hexdigest()
    return f"ev://{source}/{slug}#sha256={digest}"


def evaluate_diwan_synod(c: ap.Case) -> Tuple[str, str, dict]:
    combined = f"{c.question.lower()} {' '.join(c.evidence).lower()}"
    for heresy_name, phrases in PHILOSOPHICAL_HERESIES.items():
        for phrase in phrases:
            if phrase in combined:
                return (
                    "CULL",
                    f"[DIWAN OF PHILOSOPHERS VETO ({heresy_name})]: {phrase!r}! CULL!",
                    {"diwan_verdict": "CULL", "heresy": heresy_name},
                )
    return (
        "PASS",
        "[DIWAN OF PHILOSOPHERS]: Cleared by Al-Ghazali, Descartes, Tamim al-Barghouti, Žižek, and Ibn Khaldun.",
        {"diwan_verdict": "PASS", "heresy": None},
    )


def convene_philosophical_diwan(spec: PhilosophicalAuditSpec) -> dict:
    disputations: Dict[str, str] = {}

    nc_parsed = ap.parse_evidence_ref(spec.negative_control_uri)
    if spec.identification_strategy not in VALID_IDENTIFICATION_STRATEGIES or nc_parsed is None:
        disputations["al_ghazali"] = (
            f"[IMAM AL-GHAZALI - TAHAFUT VETO]: Invalid identification_strategy ({spec.identification_strategy!r}) "
            "or negative_control_uri! Correlation is habit ('adah), not causation! CULL!"
        )
        return {"verdict": "CULL", "stopped_by": "Imam Al-Ghazali", "disputations": disputations}
    disputations["al_ghazali"] = "[IMAM AL-GHAZALI]: Causal identification & negative control verified. PASS."

    parsed_evs = [ap.parse_evidence_ref(u) for u in spec.evidence_uris]
    distinct_sources = {p["source"] for p in parsed_evs if p is not None}
    if (len(parsed_evs) < 2 or any(p is None for p in parsed_evs) or len(distinct_sources) < 2
            or spec.max_loss_cap_cents <= 0 or spec.max_loss_cap_cents * 4 > spec.verified_cents):
        disputations["descartes"] = "[RENÉ DESCARTES - EVIL DEMON VETO]: Need >= 2 orthogonal channels & bounded loss! HOLD!"
        return {"verdict": "HOLD", "stopped_by": "René Descartes", "disputations": disputations}
    disputations["descartes"] = "[RENÉ DESCARTES]: Two-channel invariant survives Genius Malignus. PASS."

    if spec.sovereign_ip_retained_bps < 5100 or spec.horizon_days < 90:
        disputations["tamim_al_barghouti"] = "[TAMIM AL-BARGHOUTI]: Refusing short-term surrender of sovereignty! CULL!"
        return {"verdict": "CULL", "stopped_by": "Tamim al-Barghouti", "disputations": disputations}
    disputations["tamim_al_barghouti"] = "[TAMIM AL-BARGHOUTI]: Sovereignty and long-horizon dignity preserved. PASS."

    honest_cents = hasan_hall.nabu_assistance_adjusted_score(spec.verified_cents, spec.assistance_bps, 0)
    if spec.claimed_cents > honest_cents:
        disputations["zizek"] = (
            f"[SLAVOJ ŽIŽEK]: Caught fetishistic disavowal! Claimed {spec.claimed_cents}c > "
            f"assistance-discounted Real ({honest_cents}c)! CULL!"
        )
        return {"verdict": "CULL", "stopped_by": "Slavoj Žižek", "disputations": disputations}
    disputations["zizek"] = "[SLAVOJ ŽIŽEK]: Zero fetishistic disavowal. PASS."

    overhead_bps = (spec.bureaucratic_overhead_cents * 10000) // max(1, spec.verified_cents)
    asabiyyah = max(0, 100 - (overhead_bps // 100))
    if asabiyyah < 60:
        disputations["ibn_khaldun"] = f"[IBN KHALDUN]: Computed 'Asabiyyah is {asabiyyah}/100 (< 60)! Senile luxury! CULL!"
        return {"verdict": "CULL", "stopped_by": "Ibn Khaldun", "disputations": disputations}
    disputations["ibn_khaldun"] = f"[IBN KHALDUN]: Computed 'Asabiyyah {asabiyyah}/100 verified. PASS."

    case = ap.Case(
        case_id=spec.case_id,
        hall="cross",
        question=spec.question,
        evidence=list(spec.evidence_uris) + [spec.negative_control_uri],
        claimed_cents=spec.claimed_cents,
        verified_cents=honest_cents,
        review_cost_cents=spec.bureaucratic_overhead_cents,
        entities=["person:hasan_laith", "philosopher:al_ghazali", "philosopher:ibn_khaldun"],
    )
    completed = ap.run(case, strict_uri=True)
    return {
        "verdict": completed.status,
        "case_id": spec.case_id,
        "computed_asabiyyah": asabiyyah,
        "honest_discounted_cents": honest_cents,
        "disputations": disputations,
        "pipeline_trail": completed.trail,
    }


def self_test() -> bool:
    class T(unittest.TestCase):
        def test_diwan_structural_checks(self):
            ev1 = diwan_uri("ch-a", "p1", "1")
            ev2 = diwan_uri("ch-b", "p2", "2")
            nc = diwan_uri("neg-ctrl", "nc", "3")
            spec = PhilosophicalAuditSpec(
                case_id="DIWAN-1", question="Cross-hall causal doctrine?",
                identification_strategy="gram_schmidt_walk", negative_control_uri=nc,
                evidence_uris=(ev1, ev2), claimed_cents=250000, verified_cents=250000,
                assistance_bps=0, max_loss_cap_cents=20000, sovereign_ip_retained_bps=10000,
                horizon_days=365, bureaucratic_overhead_cents=5000,
            )
            res = convene_philosophical_diwan(spec)
            self.assertEqual(res["verdict"], "FOR_HUMAN_REVIEW")
            self.assertEqual(res["computed_asabiyyah"], 98)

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
