"""Zero-dependency local LM Studio CCPC Tax Integration Copilot."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass

from .engine import OptimizationReport


@dataclass(frozen=True)
class CCPCTaxMemo:
    """Structured Canadian CCPC compensation memo from LM Studio or offline fallback."""

    source: str
    model: str
    memo_markdown: str


def build_ccpc_prompt(report: OptimizationReport) -> str:
    """Build a concise Canadian CCPC owner-manager compensation prompt."""
    b = report.best_wealth_scenario
    return (
        "You are a Canadian CPA Tax Specialist advising an Ontario CCPC owner-manager.\n"
        f"Corporate Profit: C${report.inputs.corporate_profit:,.0f} | Target Personal Net Cash: C${report.inputs.target_after_tax_personal:,.0f}.\n"
        f"All-Dividend -> Combined Net Wealth C${report.all_dividend.combined_net_wealth:,.0f}, RRSP Room C$0, CPP C$0.\n"
        f"All-Salary -> Combined Net Wealth C${report.all_salary.combined_net_wealth:,.0f}, RRSP Room C${report.all_salary.rrsp_room_created:,.0f}, "
        f"Total CPP C${report.all_salary.employee_cpp + report.all_salary.employer_cpp:,.0f}.\n"
        f"Top Cash-Retention Mix ({b.label}) -> Salary C${b.salary:,.0f}, Dividend C${b.cash_dividend:,.0f}, "
        f"Combined Net Wealth C${b.combined_net_wealth:,.0f}, Retained Corp C${b.retained_corp_cash:,.0f}.\n\n"
        "Provide 3 crisp bullets comparing: (1) immediate corporate tax deferral vs CPP/RRSP room trade-off, "
        "(2) CRA passive-income $50k SBD grind rule, and (3) recommended compensation strategy."
    )


def _offline_memo(report: OptimizationReport, model: str, reason: str) -> CCPCTaxMemo:
    b = report.best_wealth_scenario
    diff = report.all_dividend.combined_net_wealth - report.all_salary.combined_net_wealth
    md = (
        "### Canadian CCPC Compensation & Integration Memo (Offline Fallback)\n"
        f"- **Highest Immediate Net Wealth (`{b.label}`)**: Retains **C${b.retained_corp_cash:,.0f}** inside the CCPC "
        f"(total combined wealth **C${b.combined_net_wealth:,.0f}**, effective total tax+CPP rate **{b.effective_total_rate:.1%}**).\n"
        f"- **All-Dividend vs. All-Salary Spread**: Pure dividends preserve **C${diff:+,.0f}** more immediate cash than "
        f"100% salary (avoiding **C${report.all_salary.employee_cpp + report.all_salary.employer_cpp:,.0f}** combined CPP1/CPP2), "
        f"at the trade-off of forfeiting **C${report.all_salary.rrsp_room_created:,.0f}** in annual RRSP contribution room.\n"
        "- **Planning Tip**: Watch the CRA $50,000 passive-investment income threshold (which grinds down the 12.2% Small Business Deduction) "
        "and consider paying enough salary (~$71k–$180k) only when RRSP tax-sheltered compounding outweighs double-sided CPP cost.\n"
        f"- *Note: Local LM Studio server unavailable ({reason}); deterministic CPA integration note used.*"
    )
    return CCPCTaxMemo(source="offline_fallback", model=model, memo_markdown=md)


def generate_ccpc_memo(
    report: OptimizationReport,
    base_url: str = "http://localhost:1234/v1",
    model: str = "local-model",
    timeout: float = 15.0,
) -> CCPCTaxMemo:
    """Query local LM Studio server for a CCPC compensation memo with offline fallback."""
    endpoint = base_url.rstrip("/") + "/chat/completions"
    payload = {
        "model": model,
        "temperature": 0.2,
        "max_tokens": 380,
        "messages": [
            {"role": "system", "content": "You are an expert Canadian corporate tax strategist (CPA). Be concise."},
            {"role": "user", "content": build_ccpc_prompt(report)},
        ],
    }
    req = urllib.request.Request(
        endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": "Bearer lm-studio"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        content = body["choices"][0]["message"]["content"].strip()
        if not content:
            return _offline_memo(report, model, "empty completion")
        return CCPCTaxMemo(source="lm_studio", model=str(body.get("model") or model), memo_markdown=content)
    except (urllib.error.URLError, TimeoutError, KeyError, IndexError, ValueError, OSError) as exc:
        return _offline_memo(report, model, str(exc))
