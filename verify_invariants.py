#!/usr/bin/env python3
"""Master Invariant Verifier & True Shadow Oracle Fuzzer v7 for Hasan Laith's
Complete 12-File Sovereign Decision Engine:
  1. decision_office.py
  2. agent_pipeline.py
  3. hasan_hall.py
  4. citadel_hall.py
  5. quant_room.py
  6. nabu_hall.py
  7. commercial_hall.py
  8. diwan_hall.py
  9. agent_evolution.py
  10. cortex.py
  11. bridge.py
  12. chief_of_staff.py

Standard library only. Zero external dependencies.
"""
import argparse
import json
import random
import sys
import unittest
from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

import agent_evolution
import agent_pipeline as ap
import bridge
import chief_of_staff
import citadel_hall
import commercial_hall
import cortex
import decision_office as do
import diwan_hall
import hasan_hall
import nabu_hall
import quant_room


class InvariantViolation(AssertionError):
    pass


class ShadowLedgerOracle:
    """Independent reference oracle that predicts whether each decide/outcome/review must succeed or fail."""

    def __init__(self):
        self.seq = 0
        self.decisions = {}
        self.outcomes = {}
        self.reviews_by_item = {}
        self.outcomes_by_item = {}

    @staticmethod
    def _valid_id(val) -> bool:
        return type(val) is str and do.ID.fullmatch(val) is not None

    @staticmethod
    def _valid_text(val) -> bool:
        return type(val) is str and bool(val.strip())

    @staticmethod
    def _parse_day(val):
        if type(val) is not str:
            return None
        try:
            return date.fromisoformat(val)
        except ValueError:
            return None

    def _is_retired(self, item_id: str) -> bool:
        return any(r["action"] == "RETIRE" for r in self.reviews_by_item.get(item_id, []))

    def predict_and_apply(self, op: dict) -> bool:
        kind = op["op"]
        if kind == "decide":
            item = op.get("item")
            if type(item) is not dict:
                return False
            iid = item.get("item_id")
            hall = item.get("hall")
            opened = self._parse_day(item.get("opened_on"))
            if (not self._valid_id(iid) or hall not in do.HALLS or opened is None
                    or not self._valid_text(item.get("source"))
                    or not self._valid_text(item.get("question"))):
                return False
            verdict = op.get("verdict")
            ev = op.get("evidence")
            rev = op.get("reversal")
            decided = self._parse_day(op.get("decided_on"))
            if (verdict not in do.VERDICTS
                    or type(ev) is not list or not all(self._valid_text(x) for x in ev)
                    or not self._valid_text(rev) or decided is None or decided < opened):
                return False
            if verdict in {"PURSUE", "CULL", "REPEAT_CANDIDATE"} and len(ev) < 1:
                return False
            if iid in self.decisions:
                return False
            if verdict == "REPEAT_CANDIDATE":
                oid = op.get("repeat_of_outcome")
                prior = self.outcomes.get(oid)
                if (prior is None or prior["outcome"] != "VERIFIED_POSITIVE"
                        or prior["hall"] != hall or prior["item_id"] == iid):
                    return False
                prior_dec = self.decisions.get(prior["item_id"])
                if (prior_dec is None
                        or prior_dec["verdict"] not in {"PURSUE", "REPEAT_CANDIDATE", "PARK"}
                        or self._is_retired(prior["item_id"])):
                    return False
                if any(o["outcome"] == "VERIFIED_NEGATIVE"
                       for o in self.outcomes_by_item.get(prior["item_id"], [])):
                    return False

            self.seq += 1
            self.decisions[iid] = {
                "item_id": iid, "hall": hall, "verdict": verdict,
                "decided_on": decided.isoformat(),
            }
            return True

        if kind == "outcome":
            iid = op.get("item_id")
            oid = op.get("outcome_id")
            out_val = op.get("outcome")
            hall = op.get("hall")
            v_on = self._parse_day(op.get("verified_on"))
            if (out_val not in do.OUTCOMES or hall not in do.HALLS
                    or not self._valid_text(op.get("verifier"))
                    or not self._valid_text(op.get("source_ref"))
                    or not self._valid_id(oid) or not self._valid_id(iid) or v_on is None):
                return False
            dec = self.decisions.get(iid)
            if dec is None or self._is_retired(iid):
                return False
            if dec["verdict"] == "CULL" and out_val == "VERIFIED_POSITIVE":
                return False
            if out_val in {"COUNTERFACTUAL_POSITIVE", "COUNTERFACTUAL_NEGATIVE"} and dec["verdict"] not in {"CULL", "PARK"}:
                return False
            if hall != dec["hall"] or v_on < self._parse_day(dec["decided_on"]) or oid in self.outcomes:
                return False
            prior_outs = self.outcomes_by_item.get(iid, [])
            if prior_outs:
                last_out = prior_outs[-1]
                if v_on < self._parse_day(last_out["verified_on"]):
                    return False
                if last_out["outcome"] in {"VERIFIED_NEGATIVE", "COUNTERFACTUAL_POSITIVE", "COUNTERFACTUAL_NEGATIVE"}:
                    return False
                if last_out["outcome"] == "VERIFIED_POSITIVE" and out_val != "VERIFIED_NEGATIVE":
                    return False

            self.seq += 1
            rec = {"outcome_id": oid, "item_id": iid, "hall": hall,
                   "outcome": out_val, "verified_on": v_on.isoformat()}
            self.outcomes[oid] = rec
            self.outcomes_by_item.setdefault(iid, []).append(rec)
            return True

        if kind == "review":
            iid = op.get("item_id")
            action = op.get("action")
            reason = op.get("reason")
            r_on = self._parse_day(op.get("reviewed_on"))
            dec = self.decisions.get(iid)
            if dec is None or self._is_retired(iid):
                return False
            if action not in do.REVIEW_ACTIONS or not self._valid_text(reason) or r_on is None:
                return False
            if r_on < self._parse_day(dec["decided_on"]):
                return False
            if action == "RETIRE" and dec["verdict"] not in do.RETIREABLE:
                return False
            prior_revs = self.reviews_by_item.get(iid, [])
            if prior_revs and r_on < self._parse_day(prior_revs[-1]["reviewed_on"]):
                return False

            self.seq += 1
            self.reviews_by_item.setdefault(iid, []).append({
                "item_id": iid, "action": action, "reviewed_on": r_on.isoformat(),
            })
            return True

        return False


def execute_ledger_ops(ops: list, stats: dict):
    with TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        ledger = tmp_dir / "fuzz.jsonl"
        oracle = ShadowLedgerOracle()

        for step_idx, op in enumerate(ops):
            expected_ok = oracle.predict_and_apply(op)
            kind = op["op"]
            actual_ok = False
            try:
                if kind == "decide":
                    item = do.intake(op["item"])
                    prior = None
                    if op.get("repeat_of_outcome") and ledger.exists():
                        _, outcomes, _, _ = do.index_ledger(do.read_ledger(ledger))
                        prior = outcomes.get(op["repeat_of_outcome"])
                    rec = do.decide(
                        item, op["verdict"], op["evidence"],
                        op["reversal"], op["decided_on"], prior,
                    )
                    do.add_decision(ledger, rec)
                elif kind == "outcome":
                    rec = do.outcome_record(
                        op["item_id"], op["outcome"], op["verifier"],
                        op["source_ref"], op["verified_on"], op["hall"], op["outcome_id"],
                    )
                    do.add_outcome(ledger, rec)
                elif kind == "review":
                    do.add_review(ledger, op["item_id"], op["action"], op["reason"], op["reviewed_on"])
                actual_ok = True
                stats[f"accepted_{kind}"] = stats.get(f"accepted_{kind}", 0) + 1
            except do.Rejected:
                actual_ok = False
                stats[f"rejected_{kind}"] = stats.get(f"rejected_{kind}", 0) + 1

            for p in tmp_dir.iterdir():
                if p.name.endswith(".lock") or p.name.endswith(".tmp"):
                    raise InvariantViolation(f"leftover lock or tmp file found: {p.name}")

            if actual_ok != expected_ok:
                raise InvariantViolation(f"Oracle mismatch at step {step_idx}: expected={expected_ok}, actual={actual_ok}, op={op}")

        if ledger.exists():
            if do.verify_chain(ledger) != oracle.seq:
                raise InvariantViolation("chain length mismatch against ShadowLedgerOracle")


def generate_ops(rng: random.Random, steps: int) -> list:
    ops = []
    known_items = {}
    known_wins = []
    halls = list(do.HALLS)
    for i in range(1, steps + 1):
        valid_bias = rng.random() < 0.80
        kind = rng.choices(["decide", "outcome", "review"], weights=[0.45, 0.30, 0.25])[0]
        if kind == "decide":
            if valid_bias:
                iid = f"ITEM-{i}"
                hall = rng.choice(halls)
                opened_dt = date(2026, 1, 1) + timedelta(days=rng.randint(0, 60))
                decided_dt = opened_dt + timedelta(days=rng.randint(0, 10))
                wins = [w for w in known_wins if w["hall"] == hall and w["item_id"] != iid]
                verdict = "REPEAT_CANDIDATE" if (wins and rng.random() < 0.3) else rng.choice(["PURSUE", "PARK", "CULL"])
                rep_id = rng.choice(wins)["outcome_id"] if verdict == "REPEAT_CANDIDATE" else None
                ops.append({
                    "op": "decide",
                    "item": {"item_id": iid, "hall": hall, "source": "fuzz", "question": "Q?", "opened_on": opened_dt.isoformat()},
                    "verdict": verdict, "evidence": ["ev-1"], "reversal": "rev",
                    "decided_on": decided_dt.isoformat(), "repeat_of_outcome": rep_id,
                })
                known_items[iid] = {"hall": hall, "last_dt": decided_dt}
            else:
                ops.append({
                    "op": "decide",
                    "item": {"item_id": rng.choice(["ITEM-1", "bad!"]), "hall": rng.choice(halls + ["bad"]),
                             "source": "s", "question": rng.choice(["q", " "]), "opened_on": "2026-05-01"},
                    "verdict": rng.choice(["PURSUE", "FAKE"]), "evidence": rng.choice([[], ["ev"]]),
                    "reversal": "rev", "decided_on": "2026-01-01", "repeat_of_outcome": None,
                })
        elif kind == "outcome":
            if valid_bias and known_items:
                iid = rng.choice(list(known_items.keys()))
                info = known_items[iid]
                v_dt = info["last_dt"] + timedelta(days=rng.randint(1, 10))
                info["last_dt"] = v_dt
                oid = f"OUT-{i}"
                otype = rng.choice(["VERIFIED_POSITIVE", "VERIFIED_NEGATIVE", "UNRESOLVED"])
                ops.append({
                    "op": "outcome", "item_id": iid, "outcome": otype, "verifier": "op",
                    "source_ref": "ref", "verified_on": v_dt.isoformat(), "hall": info["hall"], "outcome_id": oid,
                })
                if otype == "VERIFIED_POSITIVE":
                    known_wins.append({"outcome_id": oid, "item_id": iid, "hall": info["hall"]})
            else:
                ops.append({
                    "op": "outcome", "item_id": "NOPE", "outcome": "VERIFIED_POSITIVE",
                    "verifier": "op", "source_ref": "ref", "verified_on": "2026-01-01", "hall": "money", "outcome_id": f"O-{i}",
                })
        else:
            if valid_bias and known_items:
                iid = rng.choice(list(known_items.keys()))
                info = known_items[iid]
                r_dt = info["last_dt"] + timedelta(days=rng.randint(1, 10))
                info["last_dt"] = r_dt
                ops.append({
                    "op": "review", "item_id": iid, "action": rng.choice(["KEEP", "NARROW", "RETIRE"]),
                    "reason": "ok", "reviewed_on": r_dt.isoformat(),
                })
            else:
                ops.append({
                    "op": "review", "item_id": "NOPE", "action": "KEEP", "reason": "", "reviewed_on": "2026-01-01",
                })
    return ops


def shrink_failing_ops(ops: list) -> list:
    current = list(ops)
    i = 0
    while i < len(current):
        candidate = current[:i] + current[i + 1:]
        try:
            execute_ledger_ops(candidate, {})
            i += 1
        except InvariantViolation:
            current = candidate
    return current


def run_fuzzer(seed: int = 42, steps: int = 250) -> dict:
    rng = random.Random(seed)
    stats = {}
    prev_fsync = do._USE_FSYNC
    do._USE_FSYNC = False
    try:
        ops = generate_ops(rng, steps)
        try:
            execute_ledger_ops(ops, stats)
        except InvariantViolation as exc:
            minimal = shrink_failing_ops(ops)
            raise InvariantViolation(f"{exc} | Minimal reproducer: {minimal}") from exc
    finally:
        do._USE_FSYNC = prev_fsync
    return stats


def self_test() -> bool:
    class T(unittest.TestCase):
        def test_all_eleven_modules_and_shadow_oracle_fuzzer(self):
            self.assertTrue(do.self_test())
            self.assertTrue(ap.self_test())
            self.assertTrue(hasan_hall.self_test())
            self.assertTrue(citadel_hall.self_test())
            self.assertTrue(quant_room.self_test())
            self.assertTrue(nabu_hall.self_test())
            self.assertTrue(commercial_hall.self_test())
            self.assertTrue(diwan_hall.self_test())
            self.assertTrue(agent_evolution.self_test())
            self.assertTrue(cortex.self_test())
            self.assertTrue(bridge.self_test())
            self.assertTrue(chief_of_staff.self_test())
            stats = run_fuzzer(seed=42, steps=250)
            self.assertGreater(stats.get("accepted_decide", 0), 20)
            self.assertGreater(stats.get("accepted_outcome", 0), 10)
            self.assertGreater(stats.get("accepted_review", 0), 10)
            self.assertGreater(stats.get("rejected_decide", 0), 5)

    suite = unittest.defaultTestLoader.loadTestsFromTestCase(T)
    return unittest.TextTestRunner(verbosity=1).run(suite).wasSuccessful()


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--steps", type=int, default=250)
    a = p.parse_args()
    if not self_test():
        return 1
    stats = run_fuzzer(seed=a.seed, steps=a.steps)
    print(json.dumps({"status": "ALL_12_MODULES_AND_ORACLE_VERIFIED", "coverage": stats}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
