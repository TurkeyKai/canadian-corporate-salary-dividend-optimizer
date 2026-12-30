"""CLI entrypoint for Canadian CCPC Salary vs. Dividend Optimizer."""

from __future__ import annotations

import argparse
from typing import Sequence

from .engine import CCPCInputs, optimize_salary_dividend_mix
from .lm_studio import generate_ccpc_memo
from .report import render_ccpc_report_html


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="corp-comp-opt", description="Canadian CCPC Salary vs. Dividend Optimizer.")
    parser.add_argument("--profit", type=float, default=220_000.0)
    parser.add_argument("--target-net", type=float, default=110_000.0)
    parser.add_argument("--report", type=str, default=None)
    parser.add_argument("--lm-studio", action="store_true")
    parser.add_argument("--lm-studio-url", type=str, default="http://localhost:1234/v1")
    parser.add_argument("--model", type=str, default="local-model")
    args = parser.parse_args(argv)

    rep = optimize_salary_dividend_mix(CCPCInputs(corporate_profit=args.profit, target_after_tax_personal=args.target_net))
    b = rep.best_wealth_scenario
    print(
        f"CCPC Opt (Profit=C${args.profit:,.0f}): Best={b.label} (Combined=C${b.combined_net_wealth:,.0f}), "
        f"AllDiv=C${rep.all_dividend.combined_net_wealth:,.0f}, AllSal=C${rep.all_salary.combined_net_wealth:,.0f}"
    )
    if args.lm_studio:
        memo = generate_ccpc_memo(rep, base_url=args.lm_studio_url, model=args.model)
        print(f"\n--- CCPC CPA Memo [{memo.source} / {memo.model}] ---\n{memo.memo_markdown}")
    if args.report:
        render_ccpc_report_html(rep, args.report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
