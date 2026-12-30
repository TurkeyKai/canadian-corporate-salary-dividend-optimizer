"""Canadian CCPC Owner-Manager Salary vs. Dividend Compensation Optimizer."""

from .engine import (
    CCPCInputs,
    CompensationScenario,
    OptimizationReport,
    evaluate_compensation_mix,
    optimize_salary_dividend_mix,
)
from .lm_studio import CCPCTaxMemo, build_ccpc_prompt, generate_ccpc_memo
from .report import render_ccpc_report_html

__all__ = [
    "CCPCInputs",
    "CompensationScenario",
    "OptimizationReport",
    "evaluate_compensation_mix",
    "optimize_salary_dividend_mix",
    "CCPCTaxMemo",
    "build_ccpc_prompt",
    "generate_ccpc_memo",
    "render_ccpc_report_html",
]
