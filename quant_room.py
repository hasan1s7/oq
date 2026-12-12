#!/usr/bin/env python3
"""Quant Room ('quant_room.py') v7: Direct High-Speed Hotline between Ken Griffin's
Citadel/Mossad Desk ('citadel') and the Quantitative Council (Hassan Hammoud,
Nassim Nicholas Taleb, Jim Simons & Ed Thorp), serving Commander Hasan Laith.

Standard library only. Zero external dependencies or network sockets.
"""
import argparse
import json
import sys
import unittest
from dataclasses import asdict, dataclass
from typing import Dict, Tuple

import agent_pipeline as ap
import citadel_hall


@dataclass(frozen=True)
class QuantConsultationSpec:
    case_id: str
    question: str
    verified_upside_cents: int
    max_downside_loss_cents: int
    is_short_volatility_or_uncapped: bool
    raw_dirty_rows_count: int
    corrupt_rows_dropped: int
    pareto_ii_alpha_bps: int               # alpha * 1000 (e.g. 1600 => alpha = 1.60)
    pareto_ii_scale_days: int              # Lomax scale parameter sigma > 0
    active_enterprise_whales: int          # Surviving high-value enterprise customers
    monthly_arpu_cents: int                # Revenue per surviving enterprise customer
    senior_debt_to_cover_cents: int        # Total debt obligation to value against CBCV
    submodel_max_weight_drift_bps: int     # 'One Bad Model Spoils the Bunch' L2 drift check (cull if > 3000 bps)


def compute_pareto_ii_cbcv(alpha_bps: int, scale_days: int, whales: int,
                           monthly_arpu_cents: int) -> Tuple[float, int]:
    """Closed-form Pareto II (Lomax) Customer-Based Corporate Valuation (CBCV):
    For T ~ Pareto-II(alpha, sigma) with alpha > 1, unconditional expected customer
    lifetime is E[T] = sigma / (alpha - 1) days.
    """
    alpha = alpha_bps / 1000.0
    if alpha <= 1.05 or scale_days <= 0 or whales <= 0 or monthly_arpu_cents <= 0:
        return alpha, 0
    expected_lifetime_months = (scale_days / 30.0) / (alpha - 1.0)
    total_cbcv_cents = int(whales * monthly_arpu_cents * expected_lifetime_months)
    return round(alpha, 3), total_cbcv_cents


def hassan_hammoud_pareto_cbcv_check(spec: QuantConsultationSpec) -> Tuple[str, str, dict]:
    if spec.raw_dirty_rows_count < 100 or spec.corrupt_rows_dropped < 0:
        return "HOLD", "[HASSAN HAMMOUD]: Insufficient raw rows for pipeline scrubbing! HOLD!", {}
    corrupt_bps = (spec.corrupt_rows_dropped * 10000) // spec.raw_dirty_rows_count
    if corrupt_bps > 6000:
        return (
            "HOLD",
            f"[HASSAN HAMMOUD - DATA SCRUBBING VETO]: {corrupt_bps / 100:.1f}% of raw rows are corrupt! HOLD!",
            {"clean_rows": 0, "cbcv_coverage_x": 0.0, "pareto_alpha": 0.0},
        )

    if spec.submodel_max_weight_drift_bps > 3000:
        return (
            "CULL",
            f"[HASSAN HAMMOUD - MODEL MERGING VETO]: ONE BAD MODEL SPOILS THE BUNCH! Sub-ledger adapter "
            f"weight drift is {spec.submodel_max_weight_drift_bps} bps (> 3000 bps limit)! CULL!",
            {"clean_rows": 0, "cbcv_coverage_x": 0.0, "pareto_alpha": 0.0},
        )

    clean_rows = spec.raw_dirty_rows_count - spec.corrupt_rows_dropped
    alpha, total_cbcv_cents = compute_pareto_ii_cbcv(
        spec.pareto_ii_alpha_bps, spec.pareto_ii_scale_days,
        spec.active_enterprise_whales, spec.monthly_arpu_cents,
    )
    coverage_x = round(total_cbcv_cents / max(1, spec.senior_debt_to_cover_cents), 2)

    if coverage_x < 1.50:
        return (
            "CULL",
            f"[HASSAN HAMMOUD - PARETO-II CBCV VETO]: Computed Pareto-II CBCV is {total_cbcv_cents}c "
            f"against {spec.senior_debt_to_cover_cents}c debt ({coverage_x}x < 1.50x minimum)! CULL!",
            {"clean_rows": clean_rows, "cbcv_coverage_x": coverage_x, "pareto_alpha": alpha},
        )

    msg = (
        f"[HASSAN HAMMOUD - PARETO-II & CBCV CLEARANCE]: Scrubbed {spec.raw_dirty_rows_count} rows to "
        f"{clean_rows} clean records (submodel drift {spec.submodel_max_weight_drift_bps} bps <= 3000). "
        f"Closed-form STAT/MKTG 476/776 Pareto II (alpha={alpha}, scale={spec.pareto_ii_scale_days}d) "
        f"CBCV across {spec.active_enterprise_whales} enterprise whales is {total_cbcv_cents}c, covering "
        f"debt {coverage_x}x over! PASS!"
    )
    return "PASS", msg, {
        "clean_rows": clean_rows,
        "total_cbcv_cents": total_cbcv_cents,
        "cbcv_coverage_x": coverage_x,
        "pareto_alpha": alpha,
    }


def taleb_antifragile_barbell_check(spec: QuantConsultationSpec) -> Tuple[str, str, dict]:
    if spec.is_short_volatility_or_uncapped or spec.max_downside_loss_cents <= 0:
        return (
            "CULL",
            "[NASSIM TALEB - THROWING KETTLEBELL]: Uncapped left-tail steamroller in Extremistan! CULL!",
            {"convexity_multiple": 0.0, "antifragile": False},
        )

    convexity = round(spec.verified_upside_cents / spec.max_downside_loss_cents, 2)
    alpha = round(spec.pareto_ii_alpha_bps / 1000.0, 2)
    if convexity < 5.0:
        return (
            "CULL",
            f"[NASSIM TALEB]: Convexity is only {convexity}x (< 5.0x Barbell minimum)! CULL!",
            {"convexity_multiple": convexity, "antifragile": False},
        )

    return (
        "PASS",
        f"[NASSIM TALEB - BOOMING LAUGH]: Pareto II alpha={alpha} with {convexity}x right-tail convexity "
        f"and hard loss cap at {spec.max_downside_loss_cents}c! Pure Antifragile Barbell! PASS!",
        {"convexity_multiple": convexity, "antifragile": True},
    )


def simons_thorp_kelly_sizing(spec: QuantConsultationSpec, cbcv_coverage_x: float) -> Tuple[str, str, dict]:
    if spec.max_downside_loss_cents <= 0 or spec.verified_upside_cents <= 0 or cbcv_coverage_x <= 0:
        return "CULL", "[SIMONS & THORP]: Nonpositive payoff or coverage; Kelly is zero. CULL.", {"half_kelly_bps": 0}

    p = min(0.90, max(0.10, 1.0 - (1.0 / (1.0 + (cbcv_coverage_x / 2.0)))))
    q = 1.0 - p
    b = spec.verified_upside_cents / spec.max_downside_loss_cents
    full_kelly = p - (q / b)
    if full_kelly <= 0:
        return "CULL", f"[SIMONS & THORP]: Negative Kelly edge ({full_kelly:.4f}). CULL.", {"half_kelly_bps": 0}

    tail_dampener = min(1.0, spec.pareto_ii_alpha_bps / 3000.0)
    half_kelly_bps = max(100, min(2500, int(full_kelly * 0.5 * tail_dampener * 10000)))
    return (
        "PASS",
        f"[JIM SIMONS & ED THORP]: CBCV-derived win probability p={p:.3f}, odds b={b:.1f}x. "
        f"Pareto-Adjusted Half-Kelly allocation is {half_kelly_bps} bps ({half_kelly_bps / 100:.2f}%). PASS.",
        {"half_kelly_bps": half_kelly_bps, "derived_win_prob": round(p, 3)},
    )


def ken_griffin_consult_quant_room(
    spec: QuantConsultationSpec,
    world: citadel_hall.WorldMonitorSnapshot = None,
) -> dict:
    transcript: Dict[str, str] = {}
    v_hh, msg_hh, meta_hh = hassan_hammoud_pareto_cbcv_check(spec)
    transcript["hassan_hammoud"] = msg_hh
    if v_hh != "PASS":
        return {"verdict": v_hh, "stopped_by": "Hassan Hammoud", "transcript": transcript}

    v_taleb, msg_taleb, meta_taleb = taleb_antifragile_barbell_check(spec)
    transcript["nassim_taleb"] = msg_taleb
    if v_taleb != "PASS":
        return {"verdict": v_taleb, "stopped_by": "Nassim Taleb", "transcript": transcript}

    v_kelly, msg_kelly, meta_kelly = simons_thorp_kelly_sizing(spec, meta_hh["cbcv_coverage_x"])
    transcript["simons_thorp"] = msg_kelly
    if v_kelly != "PASS":
        return {"verdict": v_kelly, "stopped_by": "Simons & Thorp", "transcript": transcript}

    ev1 = citadel_hall.citadel_uri("keshet-sigint", f"cbcv-{spec.case_id}", spec.question)
    ev2 = citadel_hall.citadel_uri("tzomet-humint", f"escrow-{spec.case_id}", spec.question)
    mossad_case = ap.Case(
        case_id=spec.case_id,
        hall="citadel",
        question=f"{spec.question} [CBCV {meta_hh['cbcv_coverage_x']}x | Kelly {meta_kelly['half_kelly_bps']}bps]",
        evidence=[ev1, ev2],
        claimed_cents=spec.verified_upside_cents,
        verified_cents=spec.verified_upside_cents,
        review_cost_cents=spec.max_downside_loss_cents,
        entities=["person:hasan_laith", "person:hassan_hammoud", "person:nassim_taleb", "mossad:kalkalit_griffin"],
    )
    v_mossad, msg_mossad, mossad_details = citadel_hall.evaluate_citadel_politburo(mossad_case, world=world)
    transcript["ken_execution_closing"] = f"[KEN GRIFFIN]: Executed. {msg_mossad}"

    return {
        "verdict": v_mossad,
        "case_id": spec.case_id,
        "quant_metrics": {**meta_hh, **meta_taleb, **meta_kelly},
        "transcript": transcript,
        "mossad_dispatches": mossad_details.get("dispatches", {}),
    }


def self_test() -> bool:
    class T(unittest.TestCase):
        def setUp(self):
            self.good_spec = QuantConsultationSpec(
                case_id="QUANT-CBCV-88",
                question="Buy distressed European SaaS clearing notes on false churn panic?",
                verified_upside_cents=650000,
                max_downside_loss_cents=15000,
                is_short_volatility_or_uncapped=False,
                raw_dirty_rows_count=4200000,
                corrupt_rows_dropped=756000,
                pareto_ii_alpha_bps=1600,
                pareto_ii_scale_days=180,
                active_enterprise_whales=120,
                monthly_arpu_cents=25000,
                senior_debt_to_cover_cents=8000000,
                submodel_max_weight_drift_bps=450,
            )

        def test_closed_form_pareto_ii_cbcv_and_dynamic_kelly(self):
            res = ken_griffin_consult_quant_room(self.good_spec)
            self.assertEqual(res["verdict"], "PASS")
            self.assertEqual(res["quant_metrics"]["cbcv_coverage_x"], 3.75)
            self.assertGreater(res["quant_metrics"]["derived_win_prob"], 0.60)
            self.assertGreater(res["quant_metrics"]["half_kelly_bps"], 0)

        def test_submodel_drift_and_low_cbcv_rejected(self):
            poisoned = QuantConsultationSpec(**{**asdict(self.good_spec), "submodel_max_weight_drift_bps": 4500})
            self.assertEqual(ken_griffin_consult_quant_room(poisoned)["verdict"], "CULL")

            insolvent = QuantConsultationSpec(**{**asdict(self.good_spec), "active_enterprise_whales": 10})
            self.assertEqual(ken_griffin_consult_quant_room(insolvent)["verdict"], "CULL")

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
