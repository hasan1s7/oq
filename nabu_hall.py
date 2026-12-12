#!/usr/bin/env python3
"""Nabu Hall ('nabu_hall.py') v7: The Asinine 12-Seat UN Language Synod (6 Poets + 6 Linguists)
for Hasan Laith & Patrick Pieper's Nabu Venture.

Structurally verifies:
  1. source_media_uri  -> Valid ev://#sha256= URI.
  2. typed_graph_edges -> Non-empty tuple of (source_node, relation_type, target_node) triples.
  3. policy_replay_uri -> Valid ev://nabu-replay/...#sha256= URI.
"""
import argparse
import hashlib
import json
import sys
import unittest
from dataclasses import dataclass
from typing import Tuple

import agent_pipeline as ap
import hasan_hall

VALID_NABU_EDGE_TYPES = frozenset({
    "DERIVES_FROM_ROOT",
    "MORPH_PATTERN",
    "ASPECT_PAIR",
    "PROSODIC_METER",
    "ZERO_ANAPHORA_ANTECEDENT",
    "CLITIC_SANDHI_BOUNDARY",
    "EPISTEMIC_SUBJUNCTIVE_TRIGGER",
    "PHRASAL_PARTICLE_DEPENDENCY",
})

NABU_PEDAGOGICAL_HERESIES = {
    "exposure_equals_mastery": (
        "raw exposure equals mastery",
        "passive subtitle reading counts as mastery",
        "ignore assistance level",
        "unassisted and assisted answers get equal score",
    ),
    "ungrounded_hallucination": (
        "ungrounded dictionary gloss without media source",
        "detach help from source media",
        "flat word list without typed language graph",
    ),
    "non_reproducible_policy": (
        "non-reproducible hint policy",
        "drop policy replay seed",
        "random unlogged scaffolding",
    ),
}


@dataclass(frozen=True)
class NabuFeatureSpec:
    case_id: str
    question: str
    target_un_lang: str
    source_media_uri: str
    typed_graph_edges: Tuple[Tuple[str, str, str], ...]
    policy_replay_uri: str
    assistance_level_bps: int
    scoring_disagreement_bps: int
    raw_claimed_mastery_cents: int
    review_cost_cents: int


def nabu_uri(lang_code: str, slug: str, payload: str = "") -> str:
    digest = hashlib.sha256(f"nabu|{lang_code}|{slug}|{payload}".encode("utf-8")).hexdigest()
    return f"ev://nabu-{lang_code}/{slug}#sha256={digest}"


def evaluate_nabu_synod(c: ap.Case) -> Tuple[str, str, dict]:
    combined = f"{c.question.lower()} {' '.join(c.evidence).lower()}"
    for heresy_name, phrases in NABU_PEDAGOGICAL_HERESIES.items():
        for phrase in phrases:
            if phrase in combined:
                return (
                    "CULL",
                    f"[NABU UN SYNOD - 6 POETS & 6 LINGUISTS RIOTING ({heresy_name})]: {phrase!r}! CULL!",
                    {"synod_verdict": "CULL", "heresy": heresy_name},
                )
    return (
        "PASS",
        "[NABU UN SYNOD]: Certified by all 6 UN Language Desks for Hasan Laith & Patrick Pieper.",
        {"synod_verdict": "PASS", "heresy": None},
    )


def audit_nabu_feature(spec: NabuFeatureSpec) -> dict:
    media_parsed = ap.parse_evidence_ref(spec.source_media_uri)
    if media_parsed is None:
        return {
            "verdict": "CULL",
            "reason": f"[NABU UN SYNOD]: Invalid or missing source_media_uri ({spec.source_media_uri!r})! CULL!",
        }

    if not spec.typed_graph_edges:
        return {
            "verdict": "HOLD",
            "reason": "[NABU UN SYNOD - SIBAWAYH & JAKOBSON VETO]: Empty typed_graph_edges! HOLD!",
        }
    for edge in spec.typed_graph_edges:
        if (type(edge) is not tuple or len(edge) != 3
                or not all(type(x) is str and bool(x.strip()) for x in edge)
                or edge[1] not in VALID_NABU_EDGE_TYPES):
            return {
                "verdict": "HOLD",
                "reason": f"[NABU UN SYNOD]: Malformed or unrecognized typed graph edge {edge!r}! HOLD!",
            }

    replay_parsed = ap.parse_evidence_ref(spec.policy_replay_uri)
    if replay_parsed is None or not replay_parsed["source"].startswith("nabu-replay"):
        return {
            "verdict": "HOLD",
            "reason": f"[NABU UN SYNOD]: Missing or invalid policy_replay_uri ({spec.policy_replay_uri!r})! HOLD!",
        }

    discounted_cents = hasan_hall.nabu_assistance_adjusted_score(
        spec.raw_claimed_mastery_cents, spec.assistance_level_bps, spec.scoring_disagreement_bps,
    )

    case = ap.Case(
        case_id=spec.case_id,
        hall="nabu",
        question=spec.question,
        evidence=[spec.source_media_uri, spec.policy_replay_uri],
        claimed_cents=discounted_cents,
        verified_cents=discounted_cents,
        review_cost_cents=spec.review_cost_cents,
        entities=["person:hasan_laith", "person:patrick_pieper", "venture:nabu"],
    )
    completed = ap.run(case, strict_uri=True)
    return {
        "verdict": completed.status,
        "case_id": spec.case_id,
        "verified_graph_edges_count": len(spec.typed_graph_edges),
        "raw_claimed_mastery_cents": spec.raw_claimed_mastery_cents,
        "assistance_discounted_mastery_cents": discounted_cents,
        "pipeline_trail": completed.trail,
    }


def self_test() -> bool:
    class T(unittest.TestCase):
        def test_structural_graph_edges_and_replay_uri_verified(self):
            media_uri = nabu_uri("ar", "aljazeera-clip-1", "audio-bytes")
            replay_uri = nabu_uri("replay", "policy-seed-42", "seed-bytes")
            spec = NabuFeatureSpec(
                case_id="NABU-AR-1",
                question="Deploy Arabic & Russian typed language graph clip?",
                target_un_lang="ar",
                source_media_uri=media_uri,
                typed_graph_edges=(
                    ("mustashfi", "DERIVES_FROM_ROOT", "sh-f-y"),
                    ("mustashfi", "MORPH_PATTERN", "FORM_X_ISTAFALA"),
                    ("bayt_1", "PROSODIC_METER", "AL_TAWIL"),
                ),
                policy_replay_uri=replay_uri,
                assistance_level_bps=5000,
                scoring_disagreement_bps=1000,
                raw_claimed_mastery_cents=100000,
                review_cost_cents=1000,
            )
            res = audit_nabu_feature(spec)
            self.assertEqual(res["verdict"], "FOR_HUMAN_REVIEW")
            self.assertEqual(res["assistance_discounted_mastery_cents"], 58500)
            self.assertEqual(res["verified_graph_edges_count"], 3)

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
