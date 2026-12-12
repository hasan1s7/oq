#!/usr/bin/env python3
"""Citadel Hall ('citadel') v7: THE INSTITUTE (Hasan Laith's Personal Mossad).

Five Clandestine Directorates:
  1. KESHET (Edward Snowden)        -> SIGINT, Optical Air-Gap Diode & BGP Counter-Surveillance
  2. TZOMET (KGB Rezident Putin)    -> HUMINT Double-Game, Two-Channel Verification & Anti-Maskirovka
  3. KIDON (Che Guevara)            -> Asymmetric Direct Action (>= 10x Foco Leverage)
  4. KOMEMIUT (Jensen Huang)        -> Silicon Skunkworks & Speed-of-Light Compute
  5. LOHAMAH KALKALIT (Ken Griffin) -> Economic Warfare & L3 Liquidity Kill-Switches
"""
import argparse
import hashlib
import json
import math
import sys
import unittest
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import agent_pipeline as ap
import decision_office as do


@dataclass(frozen=True)
class TweetSignal:
    tweet_id: str
    author_handle: str
    text: str
    velocity_per_min: int
    bot_probability_bps: int
    verified_hardware_sig: bool


@dataclass(frozen=True)
class WorldMonitorSnapshot:
    timestamp_utc: str
    defcon_level: int
    bgp_hijack_alerts: int
    adsb_ghost_flights: int
    vix_bps: int
    tsmc_cowos_utilization_bps: int
    darkpool_toxicity_bps: int
    supply_chain_chokepoint_index: int
    twitter_firehose: Tuple[TweetSignal, ...] = field(default_factory=tuple)


DEFAULT_WORLD_SNAPSHOT = WorldMonitorSnapshot(
    timestamp_utc="2026-12-12T15:57:00Z",
    defcon_level=2,
    bgp_hijack_alerts=0,
    adsb_ghost_flights=5,
    vix_bps=3180,
    tsmc_cowos_utilization_bps=9940,
    darkpool_toxicity_bps=6400,
    supply_chain_chokepoint_index=68,
    twitter_firehose=(
        TweetSignal(
            tweet_id="TW-MOSSAD-1",
            author_handle="@quant_leak_bot",
            text="URGENT: Clearinghouse flash solvency rumor spreading across European desks!",
            velocity_per_min=1400,
            bot_probability_bps=4200,
            verified_hardware_sig=True,
        ),
    ),
)


def world_snapshot_from_dict(data: dict) -> WorldMonitorSnapshot:
    tweets = tuple(
        TweetSignal(
            tweet_id=str(t.get("tweet_id", "TW-0")),
            author_handle=str(t.get("author_handle", "@anon")),
            text=str(t.get("text", "")),
            velocity_per_min=int(t.get("velocity_per_min", 0)),
            bot_probability_bps=int(t.get("bot_probability_bps", 0)),
            verified_hardware_sig=bool(t.get("verified_hardware_sig", False)),
        )
        for t in data.get("twitter_firehose", [])
    )
    return WorldMonitorSnapshot(
        timestamp_utc=str(data.get("timestamp_utc", "2026-12-12T15:57:00Z")),
        defcon_level=int(data.get("defcon_level", 2)),
        bgp_hijack_alerts=int(data.get("bgp_hijack_alerts", 0)),
        adsb_ghost_flights=int(data.get("adsb_ghost_flights", 0)),
        vix_bps=int(data.get("vix_bps", 2000)),
        tsmc_cowos_utilization_bps=int(data.get("tsmc_cowos_utilization_bps", 9500)),
        darkpool_toxicity_bps=int(data.get("darkpool_toxicity_bps", 2000)),
        supply_chain_chokepoint_index=int(data.get("supply_chain_chokepoint_index", 25)),
        twitter_firehose=tweets,
    )


def shannon_entropy_bits(s: str) -> float:
    if not s:
        return 0.0
    counts: Dict[str, int] = {}
    for ch in s:
        counts[ch] = counts.get(ch, 0) + 1
    n = len(s)
    return -sum((c / n) * math.log2(c / n) for c in counts.values())


SNOWDEN_OPSEC_BREACHES = ("unencrypted telemetry", "third-party cloud logging", "leak metadata")
PUTIN_HUMINT_BREACHES = ("single unverified informant", "uncorroborated rumor", "expose internal topology")
HUANG_SILICON_BREACHES = ("sequential cpu bottleneck", "unbounded latency", "idle silicon")
GRIFFIN_RISK_BREACHES = ("uncapped downside", "ignore drawdown limit", "unhedged tail risk")


def citadel_uri(source_channel: str, artifact_slug: str, payload: str = "") -> str:
    digest = hashlib.sha256(f"mossad|{source_channel}|{artifact_slug}|{payload}".encode("utf-8")).hexdigest()
    return f"ev://{source_channel}/{artifact_slug}#sha256={digest}"


def evaluate_citadel_politburo(
    c: ap.Case,
    world: Optional[WorldMonitorSnapshot] = None,
    min_foco_multiplier: int = 10,
    require_two_channel: bool = True,
) -> Tuple[str, str, dict]:
    w = world or DEFAULT_WORLD_SNAPSHOT
    combined = f"{c.question.lower()} {' '.join(c.evidence).lower()}"
    dispatches: Dict[str, str] = {}
    entropy = round(shannon_entropy_bits(c.question), 2)

    for phrase in SNOWDEN_OPSEC_BREACHES:
        if phrase in combined:
            dispatches["keshet_snowden"] = f"[KESHET / SNOWDEN - EMERGENCY OPSEC ABORT]: {phrase!r}! CULL!"
            return "CULL", dispatches["keshet_snowden"], {"dispatches": dispatches}

    if w.bgp_hijack_alerts > 0:
        dispatches["keshet_snowden"] = f"[KESHET / SNOWDEN]: {w.bgp_hijack_alerts} active BGP hijacks! HOLD!"
        return "HOLD", dispatches["keshet_snowden"], {"dispatches": dispatches}

    parsed_refs = [ap.parse_evidence_ref(ref) for ref in c.evidence]
    if not parsed_refs or any(p is None for p in parsed_refs):
        dispatches["keshet_snowden"] = "[KESHET / SNOWDEN]: Unhashed plaintext intelligence rejected! HOLD!"
        return "HOLD", dispatches["keshet_snowden"], {"dispatches": dispatches}
    dispatches["keshet_snowden"] = f"[KESHET / SNOWDEN]: OPSEC clean (entropy {entropy}b). PASS."

    for phrase in PUTIN_HUMINT_BREACHES:
        if phrase in combined:
            dispatches["tzomet_putin"] = f"[TZOMET / PUTIN]: Counterintel breach ({phrase!r})! CULL!"
            return "CULL", dispatches["tzomet_putin"], {"dispatches": dispatches}

    if w.twitter_firehose:
        avg_bot_bps = sum(t.bot_probability_bps for t in w.twitter_firehose) // len(w.twitter_firehose)
        unverified_tweets = [t for t in w.twitter_firehose if not t.verified_hardware_sig]
        if avg_bot_bps >= 7500 or len(unverified_tweets) == len(w.twitter_firehose):
            dispatches["tzomet_putin"] = f"[TZOMET / PUTIN]: Twitter bot-swarm Maskirovka ({avg_bot_bps} bps)! HOLD!"
            return "HOLD", dispatches["tzomet_putin"], {"dispatches": dispatches}

    distinct_sources = {p["source"] for p in parsed_refs if p is not None}
    if require_two_channel and len(distinct_sources) < 2:
        dispatches["tzomet_putin"] = "[TZOMET / PUTIN]: Single channel vulnerable to Maskirovka; need 2 channels! HOLD!"
        return "HOLD", dispatches["tzomet_putin"], {"dispatches": dispatches}
    dispatches["tzomet_putin"] = f"[TZOMET / PUTIN]: Two-channel corroboration across {sorted(distinct_sources)}. PASS."

    verified = c.verified_cents or 0
    cost = c.review_cost_cents
    effective_foco = min_foco_multiplier + (5 if w.supply_chain_chokepoint_index >= 75 else 0)
    if cost > 0 and verified < cost * effective_foco:
        dispatches["kidon_guevara"] = f"[KIDON / GUEVARA]: Payoff {verified}c < {effective_foco}x cost ({cost}c)! CULL!"
        return "CULL", dispatches["kidon_guevara"], {"dispatches": dispatches}
    dispatches["kidon_guevara"] = f"[KIDON / GUEVARA]: Asymmetric Foco strike >= {effective_foco}x ready! PASS!"

    for phrase in HUANG_SILICON_BREACHES:
        if phrase in combined:
            dispatches["komemiut_huang"] = f"[KOMEMIUT / HUANG]: Violates Speed-of-Light ({phrase!r})! CULL!"
            return "CULL", dispatches["komemiut_huang"], {"dispatches": dispatches}
    dispatches["komemiut_huang"] = "[KOMEMIUT / HUANG]: Speed-of-Light FP8 execution ready. PASS!"

    for phrase in GRIFFIN_RISK_BREACHES:
        if phrase in combined:
            dispatches["kalkalit_griffin"] = f"[LOHAMAH KALKALIT / GRIFFIN]: Uncapped tail risk ({phrase!r})! CULL!"
            return "CULL", dispatches["kalkalit_griffin"], {"dispatches": dispatches}

    max_haircut_pct = 5 if (w.vix_bps >= 3500 or w.darkpool_toxicity_bps >= 7000) else 15
    if c.claimed_cents is not None and c.claimed_cents > 0:
        if verified * 100 < c.claimed_cents * (100 - max_haircut_pct):
            dispatches["kalkalit_griffin"] = f"[LOHAMAH KALKALIT / GRIFFIN]: Haircut > {max_haircut_pct}% at VIX {w.vix_bps / 100:.2f}! CULL!"
            return "CULL", dispatches["kalkalit_griffin"], {"dispatches": dispatches}
    dispatches["kalkalit_griffin"] = "[LOHAMAH KALKALIT / GRIFFIN]: Dark-pool trap armed. PASS."

    return (
        "PASS",
        "All 5 Mossad Directorates Green for Commander Hasan Laith (Keshet/Tzomet/Kidon/Komemiut/Kalkalit)",
        {"dispatches": dispatches, "entropy_bits": entropy, "world": asdict(w)},
    )


def seed_citadel_operations(ledger_path: Path) -> List[dict]:
    ledger_path = Path(ledger_path)
    existing, _, _, _ = do.index_ledger(do.read_ledger(ledger_path)) if ledger_path.exists() else ({}, {}, {}, {})
    created = []
    if "MOSSAD-OP-GIDEONS-REMAINDER" not in existing:
        ev1 = citadel_uri("keshet-sigint", "canary-krakow", "signed-l3-book")
        ev2 = citadel_uri("tzomet-humint", "geneva-vault", "custodian-proof")
        item = do.intake({
            "item_id": "MOSSAD-OP-GIDEONS-REMAINDER",
            "hall": "citadel",
            "source": "The-Institute-Mossad-Command",
            "question": "Feed rival scraper Spidey-Group synthetic diffusion decoys while seizing collateral at 25x?",
            "opened_on": "2026-01-10",
            "entities": ["mossad:keshet_snowden", "mossad:tzomet_putin", "mossad:kidon_guevara"],
            "expected_cents": 450000,
            "cost_cents": 18000,
        })
        dec = do.decide(item, "PURSUE", [ev1, ev2], "Extract if drawdown > 5%", "2026-01-12", require_uri=True)
        created.append(do.add_decision(ledger_path, dec))
        out = do.outcome_record(
            "MOSSAD-OP-GIDEONS-REMAINDER", "VERIFIED_POSITIVE", "Mossad-5-Directorate-Consensus",
            ev1, "2026-06-01", "citadel", "OUT-MOSSAD-1", realized_cents=450000, require_uri=True,
        )
        created.append(do.add_outcome(ledger_path, out))
    return created


def self_test() -> bool:
    class T(unittest.TestCase):
        def test_mossad_directorates(self):
            ev1 = citadel_uri("keshet-sigint", "f1", "p1")
            ev2 = citadel_uri("tzomet-humint", "f2", "p2")
            c = ap.Case(
                case_id="M-1", hall="citadel", question="Covert strike?",
                evidence=[ev1, ev2], claimed_cents=450000, verified_cents=430000, review_cost_cents=18000,
            )
            v, _, d = evaluate_citadel_politburo(c)
            self.assertEqual(v, "PASS")
            self.assertEqual(len(d["dispatches"]), 5)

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
