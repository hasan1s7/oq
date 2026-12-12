#!/usr/bin/env python3
"""Deterministic review pipeline v7: Every Hall and Gate Office is wired into GATES,
including 'hasan', 'citadel', 'nabu', 'consulting'/'money', and 'cross' (The Diwan),
and scales expected_net_cents by evolved capital_multiplier_bps.

No model calls, network access, or external actions.
"""
import argparse
import hashlib
import json
import os
import re
import sys
import time
import unittest
from dataclasses import asdict, dataclass, field, replace
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Callable, Dict, List, Optional, Set, Tuple

HALLS = frozenset({
    "money", "nabu", "exchange", "consulting",
    "startup", "hasan", "citadel", "cross",
})
VERDICTS = frozenset({"PASS", "HOLD", "CULL"})
VALID_STATUSES = frozenset({"OPEN", "HELD", "CULLED", "FOR_HUMAN_REVIEW"})
EVIDENCE_URI = re.compile(
    r"ev://(?P<source>[a-z0-9][a-z0-9_-]{0,31})/(?P<artifact>[A-Za-z0-9._-]{1,64})#sha256=(?P<sha256>[0-9a-f]{64})"
)

DEFAULT_POLICY = {
    "max_tolerance_bps": 0,
    "min_net_value_cents": 0,
    "blocked_entities": [],
    "hall_win_priors": {},
    "hall_capital_multipliers_bps": {},
}


def _cents(value, name):
    if value is None:
        return None
    if type(value) is not int or value < 0:
        raise ValueError(f"{name} must be a nonnegative integer of cents, or null")
    return value


def parse_evidence_ref(ref_str: str) -> Optional[Dict[str, str]]:
    if type(ref_str) is not str:
        return None
    m = EVIDENCE_URI.fullmatch(ref_str.strip())
    return m.groupdict() if m else None


class _ManifestLock:
    __slots__ = ("path", "timeout", "token")

    def __init__(self, path: Path, timeout: float = 5.0):
        self.path = Path(f"{path}.lock")
        self.timeout = timeout
        self.token = f"{os.getpid()}:{time.monotonic_ns()}".encode("ascii")

    def __enter__(self):
        deadline = time.monotonic() + self.timeout
        while True:
            try:
                fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                try:
                    os.write(fd, self.token)
                    os.fsync(fd)
                finally:
                    os.close(fd)
                return self
            except FileExistsError:
                if time.monotonic() >= deadline:
                    raise ValueError(f"manifest is locked: {self.path.name}") from None
                time.sleep(0.05)

    def __exit__(self, *exc):
        try:
            if self.path.exists() and self.path.read_bytes() == self.token:
                self.path.unlink()
        except OSError:
            pass
        return False


def register_artifact(file_path: Path, source_type: str, artifact_id: str,
                      manifest_path: Optional[Path] = None) -> Tuple[str, dict]:
    file_path = Path(file_path)
    raw = file_path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    uri = f"ev://{source_type}/{artifact_id}#sha256={digest}"
    if parse_evidence_ref(uri) is None:
        raise ValueError(f"invalid source_type or artifact_id for URI: {uri!r}")
    entry = {
        "uri": uri,
        "source_type": source_type,
        "artifact_id": artifact_id,
        "sha256": digest,
        "byte_size": len(raw),
        "path": str(file_path),
    }
    if manifest_path is not None:
        manifest_path = Path(manifest_path)
        with _ManifestLock(manifest_path):
            manifest = (
                json.loads(manifest_path.read_text(encoding="utf-8"))
                if manifest_path.exists()
                else {}
            )
            manifest[uri] = entry
            tmp = manifest_path.with_name(f"{manifest_path.name}.tmp")
            payload = json.dumps(manifest, indent=2, sort_keys=True) + "\n"
            with open(tmp, "w", encoding="utf-8") as f:
                f.write(payload)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, manifest_path)
    return uri, entry


@dataclass
class Case:
    case_id: str
    hall: str
    question: str
    evidence: List[str] = field(default_factory=list)
    claimed_cents: Optional[int] = None
    verified_cents: Optional[int] = None
    review_cost_cents: int = 0
    entities: List[str] = field(default_factory=list)
    trail: List[dict] = field(default_factory=list)
    status: str = "OPEN"
    expected_net_cents: int = 0

    def __post_init__(self):
        if type(self.case_id) is not str or not self.case_id.strip():
            raise ValueError("case_id is required")
        if self.hall not in HALLS:
            raise ValueError(f"unknown hall: {self.hall!r}")
        if type(self.question) is not str:
            raise ValueError("question must be text")
        if type(self.evidence) is not list or not all(type(x) is str and bool(x.strip()) for x in self.evidence):
            raise ValueError("evidence must be a list of nonempty text references")
        if type(self.entities) is not list or not all(type(x) is str and bool(x.strip()) for x in self.entities):
            raise ValueError("entities must be a list of nonempty strings")
        if type(self.trail) is not list or not all(type(t) is dict for t in self.trail):
            raise ValueError("trail must be a list of dicts")
        if self.status not in VALID_STATUSES:
            raise ValueError(f"invalid status: {self.status!r}")
        self.claimed_cents = _cents(self.claimed_cents, "claimed_cents")
        self.verified_cents = _cents(self.verified_cents, "verified_cents")
        self.review_cost_cents = _cents(self.review_cost_cents, "review_cost_cents")


Rule = Callable[[Case], Tuple[str, str]]


@dataclass(frozen=True)
class Office:
    name: str
    halls: frozenset
    rule: Rule


def intake(c: Case) -> Tuple[str, str]:
    if not c.question.strip():
        return (
            "CULL",
            "[FRONT DESK - SLAMMING IRON GRATE]: YOU SLID A BLANK SHEET OF PAPER UNDER MY WINDOW?! "
            "no question; nothing to decide! CULL!",
        )
    return (
        "PASS",
        f"[FRONT DESK - STAMPING IN BLOOD-RED INK]: question recorded for {c.case_id}.",
    )


def evidence(c: Case, manifest: Optional[Dict[str, dict]] = None,
             strict_uri: bool = False, verify_files: bool = False,
             conflicted_keys: Optional[Set[Tuple[str, str]]] = None) -> Tuple[str, str]:
    if not c.evidence:
        return "HOLD", "[RECORDS OFFICE - SHRIEKING IN THE STACKS]: no evidence references! HOLD!"
    if strict_uri or manifest is not None or verify_files:
        for ref in c.evidence:
            parsed = parse_evidence_ref(ref)
            if parsed is None:
                return "HOLD", f"[RECORDS OFFICE]: malformed evidence URI: {ref}"
            if manifest is not None or verify_files:
                if manifest is None or ref not in manifest:
                    return "HOLD", f"[RECORDS OFFICE]: evidence URI not found in manifest: {ref}"
                entry = manifest[ref]
                if entry.get("sha256") != parsed["sha256"]:
                    return "HOLD", f"[RECORDS OFFICE]: manifest sha256 mismatch for: {ref}"
                if verify_files:
                    fpath = Path(entry.get("path", ""))
                    if not fpath.exists():
                        return "HOLD", f"[RECORDS OFFICE]: artifact file missing on disk: {fpath}"
                    raw = fpath.read_bytes()
                    if len(raw) != entry.get("byte_size") or hashlib.sha256(raw).hexdigest() != parsed["sha256"]:
                        return "HOLD", f"[RECORDS OFFICE]: on-disk artifact bytes modified since registration: {ref}"
    if c.verified_cents is None:
        return "HOLD", "[RECORDS OFFICE]: no verified amount; claim cannot advance"
    if conflicted_keys and any((c.case_id, ref) in conflicted_keys for ref in c.evidence):
        return "HOLD", "[RECORDS OFFICE]: conflicting verified_cents across batch for identical evidence reference"
    return "PASS", f"[RECORDS OFFICE]: {len(c.evidence)} evidence reference(s) canonized."


def hasan_observatory(c: Case) -> Tuple[str, str]:
    import hasan_hall
    verdict, reason, _ = hasan_hall.evaluate_hasan_alignment(c.question, c.evidence)
    return verdict, reason


def citadel_politburo(c: Case) -> Tuple[str, str]:
    import citadel_hall
    verdict, reason, _ = citadel_hall.evaluate_citadel_politburo(c)
    return verdict, reason


def nabu_synod_gate(c: Case) -> Tuple[str, str]:
    import nabu_hall
    verdict, reason, _ = nabu_hall.evaluate_nabu_synod(c)
    return verdict, reason


def commercial_syndicate_gate(c: Case) -> Tuple[str, str]:
    import commercial_hall
    verdict, reason, _ = commercial_hall.evaluate_commercial_syndicate(c)
    return verdict, reason


def diwan_philosophers_gate(c: Case) -> Tuple[str, str]:
    import diwan_hall
    verdict, reason, _ = diwan_hall.evaluate_diwan_synod(c)
    return verdict, reason


def red_team(c: Case, policy: Optional[dict] = None) -> Tuple[str, str]:
    pol = {**DEFAULT_POLICY, **(policy or {})}
    blocked = set(pol.get("blocked_entities", []))
    hit_blocked = [e for e in c.entities if e in blocked]
    if hit_blocked:
        return "HOLD", f"[IRON DIRECTOR]: entity quarantined by post-mortem contagion policy: {hit_blocked[0]}"

    if c.verified_cents == 0:
        return "CULL", "[IRON DIRECTOR]: nothing open; no claim has support"
    if c.claimed_cents is None:
        return "PASS", "[IRON DIRECTOR]: no claimed amount supplied; no comparison performed"
    if c.claimed_cents == c.verified_cents:
        return "PASS", "[IRON DIRECTOR]: claimed amount equals verified amount"

    max_bps = pol.get("max_tolerance_bps", 0)
    if max_bps > 0 and c.claimed_cents > 0 and c.verified_cents <= c.claimed_cents:
        diff_bps = ((c.claimed_cents - c.verified_cents) * 10000) // c.claimed_cents
        if diff_bps <= max_bps:
            return "PASS", f"[IRON DIRECTOR]: partial settlement within policy tolerance ({diff_bps} bps <= {max_bps} bps)"

    return "CULL", "[IRON DIRECTOR]: claimed amount differs from verified amount"


def economics_gate(c: Case, policy: Optional[dict] = None) -> Tuple[str, str]:
    pol = {**DEFAULT_POLICY,pol = {**DEFAULT_POLICY, **(policy or {})}
    priors = pol.get("hall_win_priors", {}).get(c.hall, {"alpha": 1, "beta": 0})
    alpha = max(1, int(priors.get("alpha", 1)))
    beta = max(0, int(priors.get("beta", 0)))
    cap_mult_bps = int(pol.get("hall_capital_multipliers_bps", {}).get(c.hall, 10000))
    expected_gross = (c.verified_cents * alpha) // (alpha + beta)
    raw_net = expected_gross - c.review_cost_cents
    c.expected_net_cents = (raw_net * cap_mult_bps) // 10000 if raw_net > 0 else raw_net

    min_net = int(pol.get("min_net_value_cents", 0))
    if c.review_cost_cents > 0 and raw_net < min_net:
        return "CULL", f"[CHRONO-VAMPIRE ALLOCATOR]: negative return on attention: expected net {raw_net}c < min {min_net}c"
    return "PASS", f"[CHRONO-VAMPIRE ALLOCATOR]: expected net value {c.expected_net_cents}c (prior {alpha}/{alpha + beta})"


def lantern(c: Case) -> Tuple[str, str]:
    if c.status in {"CULLED", "HELD"} and c.evidence:
        return "PASS", "[LANTERN NECROMANCER]: note: evidence references retained in this case record"
    return "PASS", "[LANTERN NECROMANCER]: note: no status change recorded"


GATES = (
    ("intake", Office("Front Desk", HALLS, intake)),
    ("evidence", Office("Records Office", HALLS, evidence)),
    ("hasan_observatory", Office("Hasan Laith Observatory", frozenset({"hasan"}), hasan_observatory)),
    ("citadel_politburo", Office("The Institute (Hasan's Mossad)", frozenset({"citadel"}), citadel_politburo)),
    ("nabu_synod", Office("Nabu 12-Seat UN Language Synod", frozenset({"nabu"}), nabu_synod_gate)),
    ("commercial_syndicate", Office("SNC & Online Business Syndicate", frozenset({"consulting", "money"}), commercial_syndicate_gate)),
    ("diwan_philosophers", Office("The Diwan of Philosophers", frozenset({"cross"}), diwan_philosophers_gate)),
    ("red_team", Office("Iron Director's Office", HALLS, red_team)),
    ("economics", Office("Capital & Attention Allocator", HALLS, economics_gate)),
)
LANTERN = Office("Lantern's Office", HALLS, lantern)


def trail_hash(case: Case) -> str:
    payload = json.dumps(case.trail, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def run(case: Case, manifest: Optional[Dict[str, dict]] = None,
        strict_uri: bool = False, verify_files: bool = False,
        conflicted_keys: Optional[Set[Tuple[str, str]]] = None,
        policy: Optional[dict] = None) -> Case:
    work = replace(
        case,
        evidence=list(case.evidence),
        entities=list(case.entities),
        trail=[],
        status="OPEN",
        expected_net_cents=0,
    )
    for key, office in GATES:
        if work.hall not in office.halls:
            continue
        if key == "evidence":
            verdict, reason = evidence(
                work, manifest=manifest, strict_uri=strict_uri,
                verify_files=verify_files, conflicted_keys=conflicted_keys,
            )
        elif key == "red_team":
            verdict, reason = red_team(work, policy=policy)
        elif key == "economics":
            verdict, reason = economics_gate(work, policy=policy)
        else:
            verdict, reason = office.rule(work)
        if verdict not in VERDICTS:
            raise ValueError(f"office {office.name} returned unknown verdict {verdict!r}")
        work.trail.append({"stage": key, "office": office.name, "verdict": verdict, "reason": reason})
        if verdict != "PASS":
            work.status = "CULLED" if verdict == "CULL" else "HELD"
            break
    else:
        work.status = "FOR_HUMAN_REVIEW"
    verdict, reason = LANTERN.rule(work)
    if verdict not in VERDICTS:
        raise ValueError("Lantern returned an unknown verdict")
    work.trail.append({"stage": "lantern", "office": LANTERN.name, "verdict": verdict, "reason": reason})
    return work


def run_batch(cases: List[Case], manifest: Optional[Dict[str, dict]] = None,
              strict_uri: bool = False, verify_files: bool = False,
              policy: Optional[dict] = None) -> List[Case]:
    seen_amounts: Dict[Tuple[str, str], int] = {}
    conflicted_keys: Set[Tuple[str, str]] = set()
    for c in cases:
        if intake(c)[0] == "PASS" and c.verified_cents is not None:
            for ref in c.evidence:
                key = (c.case_id, ref)
                if key in seen_amounts and seen_amounts[key] != c.verified_cents:
                    conflicted_keys.add(key)
                seen_amounts[key] = c.verified_cents

    return [
        run(c, manifest=manifest, strict_uri=strict_uri,
            verify_files=verify_files, conflicted_keys=conflicted_keys, policy=policy)
        for c in cases
    ]


def case_from_dict(data: dict) -> Case:
    if type(data) is not dict:
        raise ValueError("case payload must be a JSON object")
    return Case(
        case_id=data.get("case_id"),
        hall=data.get("hall"),
        question=data.get("question"),
        evidence=data.get("evidence", []),
        claimed_cents=data.get("claimed_cents"),
        verified_cents=data.get("verified_cents"),
        review_cost_cents=data.get("review_cost_cents", 0),
        entities=data.get("entities", []),
    )


def self_test() -> bool:
    class T(unittest.TestCase):
        def test_all_specialized_halls_wired_and_deterministic(self):
            c_cross = run(Case(
                case_id="CR-1", hall="cross", question="Sound epistemic doctrine?",
                evidence=["ref-1"], claimed_cents=1000, verified_cents=1000,
            ))
            self.assertEqual(c_cross.status, "FOR_HUMAN_REVIEW")
            self.assertTrue(any(t["stage"] == "diwan_philosophers" for t in c_cross.trail))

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
