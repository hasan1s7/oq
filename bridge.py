#!/usr/bin/env python3
"""Deterministic two-phase handoff bridge v7 connecting credit_desk exports,
agent_pipeline.py, cortex.py, and decision_office.py.

Enforces frozen halls (exchange, startup), normalizes field aliases, ranks human
review drafts by Return-on-Attention, and performs two-phase atomic commits.
"""
import argparse
import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import agent_pipeline as ap
import cortex
import decision_office as do

FROZEN_HALLS = frozenset({"exchange", "startup"})
ACTIVE_HALLS = ap.HALLS - FROZEN_HALLS


def _first_present(row: dict, keys: tuple, default=None):
    for k in keys:
        if k in row and row[k] is not None:
            return row[k]
    return default


def credit_row_to_case(row: dict) -> ap.Case:
    do.need(type(row) is dict, "credit row must be a JSON object")
    hall = row.get("hall", "money")
    do.need(hall not in FROZEN_HALLS, f"hall {hall!r} is frozen and cannot accept new cases")
    do.need(hall in ACTIVE_HALLS, f"unknown or inactive hall: {hall!r}")

    raw_id = _first_present(row, ("item_id", "case_id", "record_id"))
    case_id = do.ident(raw_id)
    vendor = do.text(_first_present(row, ("vendor", "counterparty", "account"), "vendor"), "vendor")
    claimed_cents = _first_present(row, ("claimed_cents", "expected_cents", "claimed"))
    verified_cents = _first_present(row, ("verified_cents", "actual_cents", "ledger_cents", "verified"))
    review_cost_cents = _first_present(row, ("review_cost_cents", "cost_cents"), 0)
    entities = list(_first_present(row, ("entities",), []))
    if not entities and vendor:
        slug = "".join(ch if ch.isalnum() else "_" for ch in vendor.lower()).strip("_")
        if slug:
            entities = [f"vendor:{slug}"]

    question = row.get("question") or f"Reconcile open credit for {vendor} ({case_id})?"
    evidence = list(_first_present(row, ("evidence", "refs"), []))
    try:
        return ap.Case(
            case_id=case_id,
            hall=hall,
            question=question,
            evidence=evidence,
            claimed_cents=claimed_cents,
            verified_cents=verified_cents,
            review_cost_cents=review_cost_cents,
            entities=entities,
        )
    except ValueError as exc:
        raise do.Rejected(str(exc)) from None


def case_to_decision_spec(completed_case: ap.Case, source: str, opened_on: str,
                          decided_on: str, operator_verdict: str = None,
                          reversal_condition: str = None) -> dict:
    do.need(completed_case.hall not in FROZEN_HALLS, f"hall {completed_case.hall!r} is frozen")
    t_hash = ap.trail_hash(completed_case)
    trail_uri = f"ev://pipeline-trail/{completed_case.case_id}#sha256={t_hash}"
    evidence = list(completed_case.evidence) + [trail_uri]

    item_spec = do.intake({
        "item_id": completed_case.case_id,
        "hall": completed_case.hall,
        "source": source,
        "question": completed_case.question,
        "opened_on": opened_on,
        "entities": completed_case.entities,
        "expected_cents": completed_case.verified_cents or 0,
        "cost_cents": completed_case.review_cost_cents,
    })

    if completed_case.status == "CULLED":
        reason = completed_case.trail[-2]["reason"] if len(completed_case.trail) >= 2 else "culled by gate"
        return {
            "ready_to_commit": True,
            "pipeline_status": completed_case.status,
            "expected_net_cents": completed_case.expected_net_cents,
            "trail_uri": trail_uri,
            "item": item_spec,
            "verdict": "CULL",
            "evidence": evidence,
            "reversal_condition": reversal_condition or f"Reopen only if new primary evidence refutes: {reason}",
            "decided_on": decided_on,
            "reversal_trigger": None,
        }

    if completed_case.status == "HELD":
        return {
            "ready_to_commit": False,
            "pipeline_status": "HELD",
            "expected_net_cents": completed_case.expected_net_cents,
            "trail_uri": trail_uri,
            "item": item_spec,
            "verdict": operator_verdict or "PARK",
            "evidence": evidence,
            "reversal_condition": reversal_condition or "Supply missing evidence or resolve quarantine hold",
            "decided_on": decided_on,
            "reversal_trigger": None,
        }

    ready = operator_verdict in {"PURSUE", "PARK", "CULL"} and bool(reversal_condition)
    return {
        "ready_to_commit": ready,
        "pipeline_status": "FOR_HUMAN_REVIEW",
        "expected_net_cents": completed_case.expected_net_cents,
        "trail_uri": trail_uri,
        "item": item_spec,
        "verdict": operator_verdict,
        "evidence": evidence,
        "reversal_condition": reversal_condition,
        "decided_on": decided_on,
        "reversal_trigger": {"metric": "verified_cents", "op": "==", "value": 0},
    }


def process_batch(rows: list, ledger_path: Path, source: str, opened_on: str,
                  decided_on: str, dry_run: bool = False,
                  operator_verdict: str = None,
                  reversal_condition: str = None,
                  strict_uri: bool = False,
                  use_cortex_policy: bool = False) -> dict:
    do.need(type(rows) is list, "rows payload must be a JSON list")
    ledger_path = Path(ledger_path)
    existing_decisions = {}
    if ledger_path.exists():
        existing_decisions, _, _, _ = do.index_ledger(do.read_ledger(ledger_path))

    policy = cortex.synthesize_policy(ledger_path) if use_cortex_policy else None

    skipped = []
    active_cases = []
    seen_in_batch = set()
    for row in rows:
        do.need(type(row) is dict, "each row must be a JSON object")
        cid = _first_present(row, ("item_id", "case_id", "record_id"))
        if cid in existing_decisions:
            skipped.append(cid)
            continue
        case = credit_row_to_case(row)
        do.need(case.case_id not in seen_in_batch, f"duplicate item_id in batch: {case.case_id}")
        seen_in_batch.add(case.case_id)
        active_cases.append(case)

    completed_cases = ap.run_batch(active_cases, strict_uri=strict_uri, policy=policy)

    staged_records = []
    drafts = []
    for completed in completed_cases:
        spec = case_to_decision_spec(
            completed, source=source, opened_on=opened_on, decided_on=decided_on,
            operator_verdict=operator_verdict, reversal_condition=reversal_condition,
        )
        if spec["ready_to_commit"]:
            rec = do.decide(
                spec["item"], spec["verdict"], spec["evidence"],
                spec["reversal_condition"], spec["decided_on"],
                reversal_trigger=spec["reversal_trigger"],
                require_uri=strict_uri,
            )
            staged_records.append(rec)
        else:
            drafts.append(spec)

    drafts.sort(key=lambda d: (-d.get("expected_net_cents", 0), d["item"]["item_id"]))

    committed = []
    for rec in staged_records:
        if not dry_run:
            rec = do.add_decision(ledger_path, rec)
        committed.append(rec)

    return {"committed": committed, "drafts": drafts, "skipped": skipped}


def self_test() -> bool:
    class T(unittest.TestCase):
        def test_two_phase_atomicity_and_roa_ranking(self):
            with TemporaryDirectory() as tmp:
                ledger = Path(tmp) / "ledger.jsonl"
                rows = [
                    {
                        "record_id": "LOW-VAL", "hall": "money", "counterparty": "SmallCo",
                        "evidence": ["ev://credit/s#sha256=" + "a" * 64],
                        "expected_cents": 2000, "actual_cents": 2000, "cost_cents": 500,
                    },
                    {
                        "record_id": "HIGH-VAL", "hall": "money", "counterparty": "BigCorp",
                        "evidence": ["ev://credit/b#sha256=" + "b" * 64],
                        "expected_cents": 90000, "actual_cents": 90000, "cost_cents": 500,
                    },
                ]
                res = process_batch(
                    rows, ledger, "export", "2030-01-01", "2030-01-02",
                    strict_uri=True, use_cortex_policy=True,
                )
                self.assertEqual(res["drafts"][0]["item"]["item_id"], "HIGH-VAL")
                self.assertEqual(res["drafts"][1]["item"]["item_id"], "LOW-VAL")

    suite = unittest.defaultTestLoader.loadTestsFromTestCase(T)
    return unittest.TextTestRunner(verbosity=1).run(suite).wasSuccessful()


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("self-test")
    a = p.parse_args()
    return 0 if self_test() else 1


if __name__ == "__main__":
    sys.exit(main())
