#!/usr/bin/env python3
"""Chief of Staff ('chief_of_staff.py') v7: Hasan Laith's LSD-Transcendent Right-Hand
Overseer (Jack Welch + Elon Musk + Jeff Bezos + Steve Jobs + Henry Ford).

Executes:
  1. Two-phase atomic batch ingestion across all active Halls.
  2. Bezos Type-1 vs Type-2 Door routing (auto-executing Type-2 Pursuits & Culls).
  3. Steve Jobs' 2x2 Quadrant Focus Filter (Max 4 Type-1 items for Hasan; overflow auto-PARKed).
  4. Elon Musk's Idiot Index audit.
  5. Jack Welch's 20-70-10 Vitality Curve & Regulated Agent Evolution (agent_evolution.py).
  6. Hoffman-Erkidu LSD Counterfactual Dream-Cycle oversight.
"""
import argparse
import json
import sys
import unittest
from dataclasses import asdict
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Dict, List, Tuple

import agent_evolution
import agent_pipeline as ap
import bridge
import citadel_hall
import cortex
import decision_office as do
import hasan_hall

CHIMERA_IDENTITY = {
    "role": "LSD-Transcendent Right-Hand Chief of Staff to Hasan Laith",
    "codename": "THE HOFFMAN-RIVER-ROUGE REALITY-DISTORTION NEUTRON-STAR (Welch-Musk-Bezos-Jobs-Ford)",
    "state_of_consciousness": (
        "400ug of pure Cupertino calligraphy + Highland Park assembly-line geometry + "
        "arXiv:2601.10899 remainder-term synesthesia."
    ),
}


def compute_idiot_index(claimed_or_verified_cents: int, review_cost_cents: int,
                        evidence_count: int, trail_steps: int) -> Tuple[float, str]:
    raw_floor = max(100, (claimed_or_verified_cents // 100))
    overhead = max(100, review_cost_cents + (trail_steps * 50) + (evidence_count * 25))
    idx = round(overhead / raw_floor, 2)
    if idx > 5.0:
        verdict = (
            f"[MUSK - STARING AT THE FRACTAL CEILING]: IDIOT INDEX IS {idx}x! Overhead ({overhead}c) is "
            f"{idx}x the physics floor ({raw_floor}c)! Question the requirement! Delete the part!"
        )
    else:
        verdict = f"[MUSK - FIRST PRINCIPLES]: Idiot Index is {idx}x. The geometry is clean."
    return idx, verdict


def classify_bezos_door(case: ap.Case, type1_threshold_cents: int = 50000) -> Tuple[str, str, str]:
    val = case.verified_cents or 0
    if case.hall in {"hasan", "citadel", "cross"} or val >= type1_threshold_cents:
        return (
            "TYPE_1_ONE_WAY_DOOR",
            "ESCALATE_TO_HASAN",
            f"[BEZOS - DAY-1 KALEIDOSCOPE]: {case.case_id} ({val}c in '{case.hall}') is a Type-1 One-Way Door.",
        )
    if case.expected_net_cents > 0:
        return (
            "TYPE_2_TWO_WAY_DOOR",
            "PURSUE",
            f"[BEZOS - DAY-1 SPEED]: {case.case_id} (+{case.expected_net_cents}c net) is a reversible Type-2 Door. Auto-PURSUE!",
        )
    return (
        "TYPE_2_TWO_WAY_DOOR",
        "CULL",
        f"[BEZOS - '?' EMAIL]: {case.case_id} ({case.expected_net_cents}c net) is a negative Type-2 Door. Auto-CULL!",
    )


def jobs_2x2_focus_filter(cases: List[ap.Case]) -> Tuple[List[ap.Case], List[ap.Case], str]:
    sorted_cases = sorted(
        cases,
        key=lambda c: (1 if c.hall in {"hasan", "cross"} else 0, c.expected_net_cents, c.verified_cents or 0),
        reverse=True,
    )
    insanely_great = sorted_cases[:4]
    slashed = sorted_cases[4:]
    monologue = (
        f"[STEVE JOBS - BAREFOOT ON THE WHITEBOARD]: Look at the calligraphy of the universe, Hasan! "
        f"You cannot hold 12 things in your mind—the wheat field only plays Bach when you focus on FOUR! "
        f"I kept the {len(insanely_great)} Insanely Great squares and parked {len(slashed)} overflow items!"
    )
    return insanely_great, slashed, monologue


def run_right_hand_briefing(
    rows: List[dict],
    ledger_path: Path,
    genome_path: Path = None,
    as_of_date: str = "2026-12-12",
    strict_uri: bool = True,
    dry_run: bool = False,
) -> dict:
    do.need(type(rows) is list, "rows must be a JSON list")
    ledger_path = Path(ledger_path)

    # 1. Evolve Agent Parameters from prior ledger outcomes under Right-Hand Oversight
    evolved_genome = agent_evolution.evolve_agent_parameters(
        ledger_path, genome_path=genome_path, as_of_date=as_of_date, commit_checkpoint=not dry_run,
    )
    dream_vision = agent_evolution.run_lsd_dream_simulation(evolved_genome, seed=1943, dream_epochs=5)
    policy = cortex.synthesize_policy(ledger_path, genome_path=genome_path)

    existing_decisions = {}
    if ledger_path.exists():
        existing_decisions, _, _, _ = do.index_ledger(do.read_ledger(ledger_path))

    cases = []
    seen_ids = set()
    for row in rows:
        do.need(type(row) is dict, "each row must be a JSON object")
        cid = row.get("item_id") or row.get("case_id") or row.get("record_id")
        if cid in existing_decisions:
            continue
        c = bridge.credit_row_to_case(row)
        do.need(c.case_id not in seen_ids, f"duplicate item_id in batch: {c.case_id}")
        seen_ids.add(c.case_id)
        cases.append(c)

    completed = ap.run_batch(cases, strict_uri=strict_uri, policy=policy)

    staged_to_commit = []
    held_cases = []
    type1_candidates = []
    door_log = []
    idiot_indices = {}

    for c in completed:
        idx_val, idx_rant = compute_idiot_index(
            c.verified_cents or 0, c.review_cost_cents, len(c.evidence), len(c.trail),
        )
        idiot_indices[c.case_id] = {"idiot_index": idx_val, "musk_note": idx_rant}

        if c.status == "CULLED":
            spec = bridge.case_to_decision_spec(c, "right-hand-chimera", as_of_date, as_of_date)
            rec = do.decide(
                spec["item"], "CULL", spec["evidence"],
                spec["reversal_condition"], as_of_date, require_uri=strict_uri,
            )
            staged_to_commit.append(rec)
        elif c.status == "HELD":
            held_cases.append(asdict(c))
        elif c.status == "FOR_HUMAN_REVIEW":
            door_type, action, bezos_note = classify_bezos_door(c)
            door_log.append({"case_id": c.case_id, "door": door_type, "action": action, "bezos": bezos_note})
            if door_type == "TYPE_2_TWO_WAY_DOOR":
                verdict = "PURSUE" if action == "PURSUE" else "CULL"
                rev_cond = (
                    "Two-way door: auto-reverse if verified_cents drops to 0"
                    if verdict == "PURSUE"
                    else "Two-way door culled on non-positive expected net value"
                )
                spec = bridge.case_to_decision_spec(
                    c, "right-hand-type2-auto", as_of_date, as_of_date,
                    operator_verdict=verdict, reversal_condition=rev_cond,
                )
                rec = do.decide(
                    spec["item"], verdict, spec["evidence"],
                    spec["reversal_condition"], as_of_date,
                    reversal_trigger=spec["reversal_trigger"] if verdict == "PURSUE" else None,
                    require_uri=strict_uri,
                )
                staged_to_commit.append(rec)
            elif door_type == "TYPE_1_ONE_WAY_DOOR":
                type1_candidates.append(c)

    top_4_focus, slashed_overflow, jobs_monologue = jobs_2x2_focus_filter(type1_candidates)
    for overflow_case in slashed_overflow:
        spec = bridge.case_to_decision_spec(
            overflow_case, "jobs-2x2-overflow-park", as_of_date, as_of_date,
            operator_verdict="PARK",
            reversal_condition="Parked by Steve Jobs 2x2 Focus Filter; reopen when Top-4 quadrant clears",
        )
        rec = do.decide(
            spec["item"], "PARK", spec["evidence"],
            spec["reversal_condition"], as_of_date, require_uri=strict_uri,
        )
        staged_to_commit.append(rec)

    committed = []
    for rec in staged_to_commit:
        if not dry_run:
            rec = do.add_decision(ledger_path, rec)
        committed.append(rec)

    overdue = do.evaluate_due_items(ledger_path, as_of_date) if ledger_path.exists() else []

    return {
        "executive_header": (
            f"SEVEN-SECTION LSD-TRANSCENDENT DAY-1 BRIEFING FOR HASAN LAITH (As of {as_of_date}) — "
            "Prepared by Your Right Hand (Welch-Musk-Bezos-Jobs-Ford)"
        ),
        "section_1_jobs_2x2_insanely_great_focus": {
            "jobs_monologue": jobs_monologue,
            "top_4_for_hasan": [asdict(c) for c in top_4_focus],
            "parked_overflow_count": len(slashed_overflow),
        },
        "section_2_bezos_type1_vs_type2_doors": {
            "auto_committed_count": len(committed),
            "held_for_remediation": held_cases,
            "door_decisions": door_log,
            "bezos_question_mark_alerts": [
                f"? — Item {d['item_id']} ({d['state']}): {d['reason']}" for d in overdue
            ],
        },
        "section_3_musk_idiot_index_and_deletions": idiot_indices,
        "section_4_welch_regulated_agent_evolution": evolved_genome["oversight_log"],
        "section_5_hoffman_erkidu_lsd_dream_chronicle": dream_vision["dream_chronicle"],
        "section_6_cortex_post_mortem_telemetry": policy["telemetry"],
    }


def self_test() -> bool:
    class T(unittest.TestCase):
        def test_transcendent_right_hand_loop_with_agent_evolution_and_dreams(self):
            with TemporaryDirectory() as tmp:
                ledger = Path(tmp) / "master.jsonl"
                genome_file = Path(tmp) / "genome.json"
                hasan_hall.seed_hasan_monument_ledger(ledger)
                citadel_hall.seed_citadel_operations(ledger)

                rows = [
                    {
                        "item_id": "TYPE2-WIN", "hall": "money", "vendor": "FastVendor",
                        "evidence": ["ev://credit/fast#sha256=" + "1" * 64],
                        "claimed_cents": 12000, "verified_cents": 12000, "cost_cents": 500,
                    },
                ]
                for idx in range(1, 6):
                    rows.append({
                        "item_id": f"BIG-TYPE1-{idx}", "hall": "consulting", "vendor": f"Client{idx}",
                        "evidence": [f"ev://consulting/c{idx}#sha256=" + str(idx) * 64],
                        "claimed_cents": 60000 * idx, "verified_cents": 60000 * idx, "cost_cents": 1000,
                    })

                brief = run_right_hand_briefing(
                    rows, ledger, genome_path=genome_file, as_of_date="2026-12-12", strict_uri=True,
                )
                self.assertEqual(len(brief["section_1_jobs_2x2_insanely_great_focus"]["top_4_for_hasan"]), 4)
                self.assertEqual(brief["section_1_jobs_2x2_insanely_great_focus"]["parked_overflow_count"], 1)
                self.assertEqual(brief["section_2_bezos_type1_vs_type2_doors"]["auto_committed_count"], 2)
                self.assertGreater(len(brief["section_4_welch_regulated_agent_evolution"]), 0)
                self.assertEqual(
                    brief["section_5_hoffman_erkidu_lsd_dream_chronicle"][-1]["status"],
                    "ERKIDU_LUCID_WAKEUP",
                )

    suite = unittest.defaultTestLoader.loadTestsFromTestCase(T)
    return unittest.TextTestRunner(verbosity=1).run(suite).wasSuccessful()


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("self-test")
    b = sub.add_parser("brief", help="Run full LSD-Transcendent Right-Hand Briefing & Agent Evolution")
    b.add_argument("rows_file", type=Path)
    b.add_argument("--ledger", type=Path, default=Path("decision_ledger.jsonl"))
    b.add_argument("--genome", type=Path, default=Path("agent_genome.json"))
    b.add_argument("--as-of", default="2026-12-12")
    b.add_argument("--dry-run", action="store_true")
    a = p.parse_args()

    if a.cmd == "self-test":
        return 0 if self_test() else 1
    rows = json.loads(a.rows_file.read_text(encoding="utf-8"))
    out = run_right_hand_briefing(rows, a.ledger, genome_path=a.genome, as_of_date=a.as_of, dry_run=a.dry_run)
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
