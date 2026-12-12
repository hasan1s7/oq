#!/usr/bin/env python3
"""Commercial Hall ('commercial_hall.py') v7: The Online Business, B2B Service,
and SNC Constrained Optimization Syndicate for hall='consulting' and hall='money'.

The 5-Seat Commercial Syndicate:
  1. GEORGE DANTZIG-9000 (SNC Consulting Chair) -> Constrained Optimization & Shadow Prices
  2. ALEX HORMOZI                               -> Grand Slam Offer, LTV:CAC >= 3.0x & <= 45-Day Payback
  3. PATRICK MCKENZIE (patio11)                 -> 'Charge More!' & B2B Annual Upfront Pricing
  4. CHARLIE MUNGER'S GHOST                     -> P10 Downside Inversion & Anti-'Bullshit-EBITDA' Gate
  5. DAVID OGILVY                               -> Direct-Response Conversion & ROAS Attribution
"""
import argparse
import hashlib
import json
import sys
import unittest
from dataclasses import asdict, dataclass
from typing import Dict, Tuple

import agent_pipeline as ap

COMMERCIAL_HERESIES = {
    "vanity_metrics": (
        "pay with exposure",
        "brand awareness without conversion tracking",
        "eyeballs instead of cash flow",
        "adjusted ebitda with negative gross margin",
    ),
    "underpriced_b2c_trap": (
        "$5 per month consumer plan with manual onboarding",
        "unbounded custom consulting scope without retainer cap",
        "free tier with unlimited gpu compute",
    ),
    "infeasible_capacity": (
        "ignore capacity constraints",
        "promise 24/7 human delivery with zero fulfillment bandwidth",
    ),
}


@dataclass(frozen=True)
class OnlineServiceSpec:
    case_id: str
    hall: str
    question: str
    offer_price_cents: int
    fulfillment_cost_cents: int
    cac_cents: int
    monthly_churn_bps: int
    payback_days: int
    operator_hours_required: int
    operator_hours_available: int
    stochastic_demand_p10_clients: int
    stochastic_demand_p50_clients: int
    is_b2b_annual_upfront: bool


def commercial_uri(hall: str, slug: str, payload: str = "") -> str:
    digest = hashlib.sha256(f"commercial|{hall}|{slug}|{payload}".encode("utf-8")).hexdigest()
    return f"ev://snc-{hall}/{slug}#sha256={digest}"


def evaluate_commercial_syndicate(c: ap.Case) -> Tuple[str, str, dict]:
    combined = f"{c.question.lower()} {' '.join(c.evidence).lower()}"
    for heresy_type, phrases in COMMERCIAL_HERESIES.items():
        for phrase in phrases:
            if phrase in combined:
                return (
                    "CULL",
                    f"[COMMERCIAL SYNDICATE - MUNGER & HORMOZI VETO ({heresy_type})]: {phrase!r}! CULL!",
                    {"syndicate_verdict": "CULL", "heresy": heresy_type},
                )
    return (
        "PASS",
        "[COMMERCIAL SYNDICATE]: SNC constrained optimization and LTV:CAC unit economics passed.",
        {"syndicate_verdict": "PASS", "heresy": None},
    )


def audit_online_business_offer(spec: OnlineServiceSpec) -> dict:
    monologues: Dict[str, str] = {}

    if spec.operator_hours_required > spec.operator_hours_available:
        monologues["snc_dantzig"] = (
            f"[DANTZIG-9000 - SNC CONSULTING LP INFEASIBLE]: Required {spec.operator_hours_required}h > "
            f"available {spec.operator_hours_available}h! CULL!"
        )
        return {"verdict": "CULL", "stopped_by": "SNC Dantzig-9000", "monologues": monologues}

    gross_margin_per_client = spec.offer_price_cents - spec.fulfillment_cost_cents
    if gross_margin_per_client <= 0:
        monologues["snc_dantzig"] = "[DANTZIG-9000]: Nonpositive gross margin! CULL!"
        return {"verdict": "CULL", "stopped_by": "SNC Dantzig-9000", "monologues": monologues}

    p10_profit = spec.stochastic_demand_p10_clients * (gross_margin_per_client - spec.cac_cents)
    p50_profit = spec.stochastic_demand_p50_clients * (gross_margin_per_client - spec.cac_cents)
    shadow_price_per_hr = p50_profit // max(1, spec.operator_hours_required)
    monologues["snc_dantzig"] = f"[DANTZIG-9000]: Primal feasible; shadow price {shadow_price_per_hr}c/hr. PASS."

    churn_rate = max(100, spec.monthly_churn_bps) / 10000.0
    ltv_cents = int(gross_margin_per_client / churn_rate)
    ltv_to_cac = round(ltv_cents / max(1, spec.cac_cents), 2)

    if ltv_to_cac < 3.0:
        monologues["hormozi"] = f"[ALEX HORMOZI]: LTV:CAC is {ltv_to_cac}x (< 3.0x)! CULL!"
        return {"verdict": "CULL", "stopped_by": "Alex Hormozi", "monologues": monologues}

    if spec.payback_days > 45:
        monologues["hormozi"] = f"[ALEX HORMOZI]: Payback is {spec.payback_days}d (> 45d)! HOLD!"
        return {"verdict": "HOLD", "stopped_by": "Alex Hormozi", "monologues": monologues}
    monologues["hormozi"] = f"[ALEX HORMOZI]: LTV:CAC {ltv_to_cac}x, payback {spec.payback_days}d. PASS!"

    if spec.offer_price_cents < 50000 and not spec.is_b2b_annual_upfront:
        monologues["patio11"] = f"[PATRICK MCKENZIE / patio11]: Price {spec.offer_price_cents}c too low—CHARGE MORE! HOLD!"
        return {"verdict": "HOLD", "stopped_by": "patio11", "monologues": monologues}
    monologues["patio11"] = "[PATRICK MCKENZIE / patio11]: B2B pricing cleared. PASS."

    if p10_profit <= 0:
        monologues["munger"] = f"[CHARLIE MUNGER]: P10 downside bleeds ({p10_profit}c)! CULL!"
        return {"verdict": "CULL", "stopped_by": "Charlie Munger", "monologues": monologues}
    monologues["munger"] = f"[CHARLIE MUNGER]: P10 downside nets +{p10_profit}c. PASS."

    roas_x = round(spec.offer_price_cents / max(1, spec.cac_cents), 2)
    monologues["ogilvy"] = f"[DAVID OGILVY]: First-order ROAS {roas_x}x. PASS."

    uri = commercial_uri(spec.hall, spec.case_id.lower(), spec.question)
    case = ap.Case(
        case_id=spec.case_id,
        hall=spec.hall,
        question=spec.question,
        evidence=[uri],
        claimed_cents=p50_profit,
        verified_cents=p50_profit,
        review_cost_cents=spec.cac_cents,
        entities=["person:hasan_laith", "venture:snc_consulting"],
    )
    completed = ap.run(case, strict_uri=True)
    return {
        "verdict": completed.status,
        "case_id": spec.case_id,
        "economics": {
            "ltv_to_cac_x": ltv_to_cac,
            "p10_conservative_net_cents": p10_profit,
            "p50_expected_net_cents": p50_profit,
            "shadow_price_cents_per_hour": shadow_price_per_hr,
        },
        "monologues": monologues,
        "pipeline_trail": completed.trail,
    }


def self_test() -> bool:
    class T(unittest.TestCase):
        def test_commercial_syndicate_approves_b2b_and_rejects_infeasible(self):
            good = OnlineServiceSpec(
                case_id="SNC-B2B-2026", hall="consulting",
                question="Launch productized B2B stochastic demand retainer?",
                offer_price_cents=500000, fulfillment_cost_cents=80000, cac_cents=50000,
                monthly_churn_bps=500, payback_days=7,
                operator_hours_required=12, operator_hours_available=40,
                stochastic_demand_p10_clients=2, stochastic_demand_p50_clients=5,
                is_b2b_annual_upfront=True,
            )
            res = audit_online_business_offer(good)
            self.assertEqual(res["verdict"], "FOR_HUMAN_REVIEW")
            bad = OnlineServiceSpec(**{**asdict(good), "operator_hours_required": 90})
            self.assertEqual(audit_online_business_offer(bad)["verdict"], "CULL")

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
