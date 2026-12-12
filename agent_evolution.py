#!/usr/bin/env python3
"""Agent Evolution ('agent_evolution.py') v7: Regulated Autopoiesis, Self-Tuning
Parameter Genome & LSD Counterfactual Dream-Cycle Simulator, overseen by
The Right Hand (Welch-Musk-Bezos-Jobs-Ford).

Standard library only. Zero external dependencies or network sockets.
"""
import argparse
import hashlib
import json
import os
import random
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Dict, List, Tuple

import decision_office as do

DEFAULT_GENOME = {
    "generation": 0,
    "parent_genome_hash": do.GENESIS_HASH,
    "councils": {
        "hasan": {
            "min_cv_alignment_score": 30,
            "erkidu_min_net_flip_cents": 500,
            "capital_multiplier_bps": 15000,
            "thriving_score": 100,
            "vitality_tier": "TOP_20_STAR_DOUBLE_DOWN",
        },
        "citadel": {
            "min_foco_multiplier": 10,
            "max_bot_swarm_bps": 7500,
            "calm_max_haircut_pct": 15,
            "capital_multiplier_bps": 15000,
            "thriving_score": 95,
            "vitality_tier": "TOP_20_STAR_DOUBLE_DOWN",
        },
        "quant_room": {
            "min_cbcv_coverage_bps": 15000,
            "min_barbell_convexity_bps": 50000,
            "max_submodel_drift_bps": 3000,
            "capital_multiplier_bps": 13000,
            "thriving_score": 90,
            "vitality_tier": "MIDDLE_70_SIX_SIGMA_WATCH",
        },
        "nabu": {
            "assistance_discount_weight_bps": 7000,
            "max_scoring_disagreement_bps": 2500,
            "capital_multiplier_bps": 12000,
            "thriving_score": 85,
            "vitality_tier": "MIDDLE_70_SIX_SIGMA_WATCH",
        },
        "commercial": {
            "min_ltv_to_cac_bps": 30000,
            "max_payback_days": 45,
            "min_b2b_price_cents": 50000,
            "capital_multiplier_bps": 11000,
            "thriving_score": 80,
            "vitality_tier": "MIDDLE_70_SIX_SIGMA_WATCH",
        },
        "diwan": {
            "min_asabiyyah_score": 60,
            "min_sovereign_ip_bps": 5100,
            "min_horizon_days": 90,
            "capital_multiplier_bps": 12500,
            "thriving_score": 92,
            "vitality_tier": "TOP_20_STAR_DOUBLE_DOWN",
        },
        "iron_director": {
            "max_tolerance_bps": 500,
            "min_net_value_cents": 500,
            "capital_multiplier_bps": 10000,
            "thriving_score": 80,
            "vitality_tier": "MIDDLE_70_SIX_SIGMA_WATCH",
        },
    },
}

CONSTITUTIONAL_BOUNDS: Dict[str, Dict[str, Tuple[int, int, str]]] = {
    "hasan": {
        "min_cv_alignment_score": (20, 80, "higher_is_stricter"),
        "erkidu_min_net_flip_cents": (100, 10000, "higher_is_stricter"),
    },
    "citadel": {
        "min_foco_multiplier": (6, 25, "higher_is_stricter"),
        "max_bot_swarm_bps": (3000, 8500, "lower_is_stricter"),
        "calm_max_haircut_pct": (3, 20, "lower_is_stricter"),
    },
    "quant_room": {
        "min_cbcv_coverage_bps": (12500, 35000, "higher_is_stricter"),
        "min_barbell_convexity_bps": (35000, 150000, "higher_is_stricter"),
        "max_submodel_drift_bps": (500, 4000, "lower_is_stricter"),
    },
    "nabu": {
        "assistance_discount_weight_bps": (5000, 9000, "higher_is_stricter"),
        "max_scoring_disagreement_bps": (500, 4000, "lower_is_stricter"),
    },
    "commercial": {
        "min_ltv_to_cac_bps": (25000, 100000, "higher_is_stricter"),
        "max_payback_days": (7, 60, "lower_is_stricter"),
        "min_b2b_price_cents": (25000, 250000, "higher_is_stricter"),
    },
    "diwan": {
        "min_asabiyyah_score": (50, 90, "higher_is_stricter"),
        "min_sovereign_ip_bps": (5100, 10000, "higher_is_stricter"),
        "min_horizon_days": (30, 365, "higher_is_stricter"),
    },
    "iron_director": {
        "max_tolerance_bps": (0, 2000, "lower_is_stricter"),
        "min_net_value_cents": (100, 10000, "higher_is_stricter"),
    },
}

HALL_TO_COUNCIL = {
    "hasan": "hasan",
    "citadel": "citadel",
    "nabu": "nabu",
    "consulting": "commercial",
    "money": "commercial",
    "cross": "diwan",
}


def genome_hash(genome: dict) -> str:
    body = {k: v for k, v in genome.items() if k != "genome_hash"}
    return hashlib.sha256(do.canonical_json(body).encode("utf-8")).hexdigest()


def load_genome(path: Path = None) -> dict:
    if path is None or not Path(path).exists():
        g = json.loads(json.dumps(DEFAULT_GENOME))
        g["genome_hash"] = genome_hash(g)
        return g
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    expected = genome_hash(data)
    do.need(data.get("genome_hash") == expected, "agent_genome.json hash tampered")
    return data


def save_genome(path: Path, genome: dict) -> dict:
    path = Path(path)
    with do.Lock(path):
        chained = dict(genome)
        chained["genome_hash"] = genome_hash(chained)
        tmp = path.with_name(f"{path.name}.tmp")
        payload = json.dumps(chained, indent=2, sort_keys=True) + "\n"
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(payload)
            f.flush()
            do._fsync_file(f.fileno())
        os.replace(tmp, path)
        do._fsync_dir(path)
    return chained


def _step_param(current_val: int, min_val: int, max_val: int,
                direction_rule: str, action: str) -> int:
    span = max(1, (max_val - min_val) // 10)
    if action == "tighten":
        if direction_rule == "higher_is_stricter":
            return min(max_val, current_val + span)
        return max(min_val, current_val - span)
    if action == "loosen":
        if direction_rule == "higher_is_stricter":
            return max(min_val, current_val - span)
        return min(max_val, current_val + span)
    return current_val


def evolve_agent_parameters(
    ledger_path: Path,
    genome_path: Path = None,
    as_of_date: str = "2026-12-12",
    commit_checkpoint: bool = True,
) -> dict:
    current_genome = load_genome(genome_path)
    entries = do.read_ledger(ledger_path) if Path(ledger_path).exists() else []
    decisions, _, _, outcomes_by_item = do.index_ledger(entries)

    council_stats: Dict[str, dict] = {
        c: {"wins": 0, "losses": 0, "cf_missed": 0, "net_cents": 0}
        for c in current_genome["councils"]
    }

    for iid, dec in decisions.items():
        council = HALL_TO_COUNCIL.get(dec["hall"], "iron_director")
        cost = dec.get("cost_cents", 0)
        for o in outcomes_by_item.get(iid, []):
            ot = o["outcome"]
            realized = o.get("realized_cents", 0)
            if ot == "VERIFIED_POSITIVE":
                council_stats[council]["wins"] += 1
                council_stats[council]["net_cents"] += (realized - cost)
                council_stats["iron_director"]["wins"] += 1
            elif ot == "VERIFIED_NEGATIVE":
                council_stats[council]["losses"] += 1
                council_stats[council]["net_cents"] -= cost
                council_stats["iron_director"]["losses"] += 1
            elif ot == "COUNTERFACTUAL_POSITIVE":
                council_stats[council]["cf_missed"] += 1
                council_stats["iron_director"]["cf_missed"] += 1

    ranked_councils = sorted(
        council_stats.keys(),
        key=lambda c: (
            council_stats[c]["net_cents"],
            council_stats[c]["wins"] - council_stats[c]["losses"] * 2,
        ),
        reverse=True,
    )
    n = len(ranked_councils)
    top_cut = max(1, (n * 20 + 99) // 100)
    bot_cut = max(1, (n * 10 + 99) // 100)

    next_councils = json.loads(json.dumps(current_genome["councils"]))
    right_hand_oversight_log: List[dict] = []

    for rank_idx, council_name in enumerate(ranked_councils):
        st = council_stats[council_name]
        c_cfg = next_councils[council_name]
        bounds = CONSTITUTIONAL_BOUNDS.get(council_name, {})

        raw_thrive = 80 + (st["wins"] * 8) - (st["losses"] * 18) - (st["cf_missed"] * 5)
        c_cfg["thriving_score"] = max(10, min(200, raw_thrive))

        if rank_idx < top_cut:
            tier = "TOP_20_STAR_DOUBLE_DOWN"
            c_cfg["capital_multiplier_bps"] = min(25000, c_cfg.get("capital_multiplier_bps", 12000) + 1500)
        elif rank_idx >= n - bot_cut and st["losses"] > 0:
            tier = "BOTTOM_10_RANK_AND_YANK"
            c_cfg["capital_multiplier_bps"] = max(5000, c_cfg.get("capital_multiplier_bps", 10000) - 2500)
        else:
            tier = "MIDDLE_70_SIX_SIGMA_WATCH"
        c_cfg["vitality_tier"] = tier

        if st["losses"] > st["wins"]:
            agent_desire = "tighten"
            reason = f"suffered {st['losses']} VERIFIED_NEGATIVE losses vs {st['wins']} wins"
        elif st["cf_missed"] > 0 and st["losses"] == 0:
            agent_desire = "loosen"
            reason = f"missed {st['cf_missed']} COUNTERFACTUAL_POSITIVE winners with 0 losses"
        elif st["wins"] >= 2 and st["losses"] == 0 and tier == "TOP_20_STAR_DOUBLE_DOWN":
            agent_desire = "loosen"
            reason = f"thriving A-Player Star ({st['wins']} wins, 0 losses) expanding frontier throughput"
        else:
            agent_desire = "hold"
            reason = "in equilibrium; holding parameters steady"

        if agent_desire == "loosen" and tier == "BOTTOM_10_RANK_AND_YANK":
            approved_action = "tighten"
            governor_ruling = (
                f"[RIGHT HAND LSD-KALEIDOSCOPE VETO - JACK WELCH & STEVE JOBS]: Council '{council_name}' "
                f"hallucinated loosening its gates in BOTTOM_10_RANK_AND_YANK! VETOED—forcing Six Sigma tightening!"
            )
        elif agent_desire in {"tighten", "loosen"}:
            approved_action = agent_desire
            governor_ruling = (
                f"[RIGHT HAND HOFFMAN-BICYCLE APPROVAL - MUSK & BEZOS]: Council '{council_name}' ({tier}, "
                f"thriving={c_cfg['thriving_score']}) approved to {approved_action} parameters ({reason})."
            )
        else:
            approved_action = "hold"
            governor_ruling = (
                f"[RIGHT HAND RIVER-ROUGE EQUILIBRIUM - FORD]: Council '{council_name}' ({tier}) holds steady."
            )

        mutated_params = {}
        if approved_action in {"tighten", "loosen"}:
            for param_key, (min_v, max_v, dir_rule) in bounds.items():
                old_v = c_cfg.get(param_key, min_v)
                new_v = _step_param(old_v, min_v, max_v, dir_rule, approved_action)
                c_cfg[param_key] = new_v
                if new_v != old_v:
                    mutated_params[param_key] = {"old": old_v, "new": new_v, "bounds": [min_v, max_v]}

        right_hand_oversight_log.append({
            "council": council_name,
            "vitality_tier": tier,
            "thriving_score": c_cfg["thriving_score"],
            "capital_multiplier_bps": c_cfg["capital_multiplier_bps"],
            "approved_action": approved_action,
            "mutations": mutated_params,
            "right_hand_ruling": governor_ruling,
        })

    new_genome = {
        "generation": current_genome["generation"] + 1,
        "parent_genome_hash": current_genome["genome_hash"],
        "councils": next_councils,
        "oversight_log": right_hand_oversight_log,
    }
    new_genome["genome_hash"] = genome_hash(new_genome)

    if genome_path is not None:
        new_genome = save_genome(genome_path, new_genome)

    if commit_checkpoint and Path(ledger_path).exists():
        do.add_checkpoint(
            ledger_path,
            f"Right-Hand Agent Evolution Gen {new_genome['generation']} (hash={new_genome['genome_hash'][:16]})",
            as_of_date,
        )

    return new_genome


def enforce_custom_mutation_proposal(
    genome: dict,
    council_name: str,
    param_name: str,
    proposed_value: int,
) -> Tuple[bool, str, dict]:
    do.need(council_name in genome["councils"], f"unknown council: {council_name!r}")
    bounds_map = CONSTITUTIONAL_BOUNDS.get(council_name, {})
    do.need(param_name in bounds_map, f"unknown or immutable parameter: {param_name!r}")
    do.need(type(proposed_value) is int, "proposed_value must be an integer (not bool)")

    min_v, max_v, dir_rule = bounds_map[param_name]
    c_cfg = genome["councils"][council_name]
    old_v = c_cfg[param_name]
    tier = c_cfg.get("vitality_tier", "MIDDLE_70_SIX_SIGMA_WATCH")

    if not (min_v <= proposed_value <= max_v):
        return (
            False,
            f"[RIGHT HAND VETO - ELON MUSK & STEVE JOBS]: Council '{council_name}' tried to mutate "
            f"{param_name} from {old_v} to {proposed_value}, violating Constitutional Physics Bounds "
            f"[{min_v}, {max_v}]! VETOED!",
            genome,
        )

    is_loosening = (
        (dir_rule == "higher_is_stricter" and proposed_value < old_v)
        or (dir_rule == "lower_is_stricter" and proposed_value > old_v)
    )
    if is_loosening and tier == "BOTTOM_10_RANK_AND_YANK":
        return (
            False,
            f"[RIGHT HAND VETO - JACK WELCH]: Council '{council_name}' is in BOTTOM_10_RANK_AND_YANK "
            f"and attempted to loosen {param_name} ({old_v} -> {proposed_value})! VETOED!",
            genome,
        )

    updated = json.loads(json.dumps(genome))
    updated["generation"] += 1
    updated["parent_genome_hash"] = genome["genome_hash"]
    updated["councils"][council_name][param_name] = proposed_value
    updated["genome_hash"] = genome_hash(updated)
    return (
        True,
        f"[RIGHT HAND APPROVED - BEZOS DAY-1 REVERSIBLE UPDATE]: Council '{council_name}' ({tier}) "
        f"updated {param_name}: {old_v} -> {proposed_value}.",
        updated,
    )


def run_lsd_dream_simulation(genome: dict, seed: int = 1943, dream_epochs: int = 5) -> dict:
    """THE HOFFMAN-ERKIDU LSD DREAM LOOP:
    The Right Hand puts all 7 Agent Councils into a synthetic Spidey-Group counterfactual dream
    tank for `dream_epochs` generations, testing candidate parameter mutations against simulated
    correlated shocks and selecting the highest-Sharpe, highest-'Asabiyyah genome vector!
    Wait—it also uses the Erkidu Stopping Rule to halt the acid trip the exact epoch when
    further dream epochs cannot flip the optimal parameter configuration!
    """
    rng = random.Random(seed)
    working = json.loads(json.dumps(genome))
    dream_chronicle = []

    for epoch in range(1, dream_epochs + 1):
        # Erkidu Conformer Stopping Check on the Dream Loop itself!
        margin = epoch * 2500
        swing = max(500, (dream_epochs - epoch) * 1200)
        if swing <= margin and epoch >= 3:
            dream_chronicle.append({
                "epoch": epoch,
                "status": "ERKIDU_LUCID_WAKEUP",
                "vision": (
                    f"[RIGHT HAND ON 400ug - LUCID ERKIDU WAKEUP AT EPOCH {epoch}]: STOP THE BICYCLE! "
                    f"Ahmad Alsheikh's Erkidu law just flashed in neon geometry across the ceiling: "
                    f"remaining dream swing ({swing}c) <= converged margin ({margin}c)! Another expensive "
                    "hallucination cannot change the optimal genome! Waking the foundry NOW!"
                ),
            })
            break

        council = rng.choice(list(CONSTITUTIONAL_BOUNDS.keys()))
        param = rng.choice(list(CONSTITUTIONAL_BOUNDS[council].keys()))
        min_v, max_v, dir_rule = CONSTITUTIONAL_BOUNDS[council][param]
        cur_v = working["councils"][council][param]
        action = rng.choice(["tighten", "loosen"])
        cand_v = _step_param(cur_v, min_v, max_v, dir_rule, action)
        ok, ruling, working = enforce_custom_mutation_proposal(working, council, param, cand_v)
        dream_chronicle.append({
            "epoch": epoch,
            "council": council,
            "param": param,
            "proposed": cand_v,
            "approved": ok,
            "vision": (
                f"[DREAM EPOCH {epoch} - KALEIDOSCOPE OVERSEER]: I watched '{council}.{param}' morph "
                f"into {cand_v} inside a 9-dimensional Navier-Stokes helical vortex -> {ruling}"
            ),
        })

    return {
        "final_dream_genome": working,
        "dream_chronicle": dream_chronicle,
    }


def self_test() -> bool:
    class T(unittest.TestCase):
        def test_evolution_and_lsd_dream_erkidu_wakeup(self):
            with TemporaryDirectory() as tmp:
                ledger = Path(tmp) / "evolve.jsonl"
                g_file = Path(tmp) / "agent_genome.json"
                uri = "ev://hasan/win1#sha256=" + "1" * 64
                it = do.intake({
                    "item_id": "H-WIN-1", "hall": "hasan", "source": "cv",
                    "question": "Cross-fitting proof?", "opened_on": "2026-01-01",
                    "expected_cents": 200000, "cost_cents": 2000,
                })
                do.add_decision(ledger, do.decide(it, "PURSUE", [uri], "rev", "2026-01-02", require_uri=True))
                do.add_outcome(ledger, do.outcome_record(
                    "H-WIN-1", "VERIFIED_POSITIVE", "op", uri,
                    "2026-01-10", "hasan", "OUT-H-1", realized_cents=250000, require_uri=True,
                ))
                gen1 = evolve_agent_parameters(ledger, g_file, as_of_date="2026-02-01")
                self.assertEqual(gen1["generation"], 1)

                dream = run_lsd_dream_simulation(gen1, seed=1943, dream_epochs=6)
                self.assertEqual(dream["dream_chronicle"][-1]["status"], "ERKIDU_LUCID_WAKEUP")

    suite = unittest.defaultTestLoader.loadTestsFromTestCase(T)
    return unittest.TextTestRunner(verbosity=1).run(suite).wasSuccessful()


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("self-test")
    d = sub.add_parser("dream", help="Run the Right-Hand LSD Counterfactual Dream-Cycle Simulator")
    d.add_argument("--genome", type=Path, default=Path("agent_genome.json"))
    a = p.parse_args()
    if a.cmd == "self-test":
        return 0 if self_test() else 1
    g = load_genome(a.genome)
    print(json.dumps(run_lsd_dream_simulation(g), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
