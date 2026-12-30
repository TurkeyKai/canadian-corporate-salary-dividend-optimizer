"""Canadian CCPC (Ontario SBD) Salary vs. Non-Eligible Dividend Tax Integration Engine."""

from __future__ import annotations

from dataclasses import dataclass


# 2025/2026 Federal & Ontario reference parameters (educational model)
FED_BRACKETS = [(57_375.0, 0.15), (114_750.0, 0.205), (177_882.0, 0.26), (253_414.0, 0.29), (float("inf"), 0.33)]
ON_BRACKETS = [(52_886.0, 0.0505), (105_775.0, 0.0915), (150_000.0, 0.1116), (220_000.0, 0.1216), (float("inf"), 0.1316)]
FED_BPA = 16_129.0
ON_BPA = 12_747.0
ON_SBD_CORP_RATE = 0.122  # 9% Federal + 3.2% Ontario Small Business Deduction
NON_ELIG_GROSSUP = 0.15
FED_NON_ELIG_DTC = 0.090301  # % of grossed-up dividend
ON_NON_ELIG_DTC = 0.029863   # % of grossed-up dividend
CPP_EXEMPTION = 3_500.0
CPP_YMPE = 71_300.0
CPP2_YAMPE = 81_200.0
CPP_RATE = 0.0595
CPP2_RATE = 0.04
RRSP_MAX_ROOM = 32_490.0


@dataclass(frozen=True)
class CCPCInputs:
    """Corporate pre-tax profit and owner personal spending need."""

    corporate_profit: float = 220_000.0
    target_after_tax_personal: float = 110_000.0
    corp_tax_rate: float = ON_SBD_CORP_RATE
    rrsp_room_value_weight: float = 0.08  # Optional present-value credit for generating RRSP room


@dataclass(frozen=True)
class CompensationScenario:
    """Detailed tax integration breakdown for a specific salary/dividend mix."""

    label: str
    salary: float
    cash_dividend: float
    employer_cpp: float
    employee_cpp: float
    corporate_tax: float
    personal_income_tax: float
    total_taxes_and_cpp: float
    personal_net_cash: float
    retained_corp_cash: float
    combined_net_wealth: float
    rrsp_room_created: float
    effective_total_rate: float


@dataclass(frozen=True)
class OptimizationReport:
    """Grid comparison of All-Salary, All-Dividend, and Optimal Hybrid CCPC mixes."""

    inputs: CCPCInputs
    all_salary: CompensationScenario
    all_dividend: CompensationScenario
    best_wealth_scenario: CompensationScenario
    grid: list[CompensationScenario]


def _progressive_tax(income: float, brackets: list[tuple[float, float]]) -> float:
    tax = 0.0
    prev = 0.0
    for cap, rate in brackets:
        if income <= prev:
            break
        taxable = min(income, cap) - prev
        tax += taxable * rate
        prev = cap
    return tax


def _cpp_contributions(salary: float) -> float:
    if salary <= CPP_EXEMPTION:
        return 0.0
    tier1 = max(0.0, min(salary, CPP_YMPE) - CPP_EXEMPTION) * CPP_RATE
    tier2 = max(0.0, min(salary, CPP2_YAMPE) - CPP_YMPE) * CPP2_RATE
    return tier1 + tier2


def _ontario_health_premium(taxable_income: float) -> float:
    if taxable_income <= 20_000.0:
        return 0.0
    if taxable_income <= 36_000.0:
        return min(300.0, 0.06 * (taxable_income - 20_000.0))
    if taxable_income <= 48_000.0:
        return min(450.0, 300.0 + 0.06 * (taxable_income - 36_000.0))
    if taxable_income <= 72_000.0:
        return min(600.0, 450.0 + 0.25 * (taxable_income - 48_000.0))
    if taxable_income <= 200_000.0:
        return min(750.0, 600.0 + 0.25 * (taxable_income - 72_000.0))
    return min(900.0, 750.0 + 0.25 * (taxable_income - 200_000.0))


def _personal_tax_ontario(salary: float, cash_dividend: float) -> tuple[float, float]:
    """Return (personal_income_tax, employee_cpp) for Ontario resident."""
    emp_cpp = _cpp_contributions(salary)
    # Base CPP (~4.95%) generates credit; enhanced CPP (~1% + CPP2) is a deduction (simplified split)
    enhanced_deduction = emp_cpp * 0.20
    grossed_div = cash_dividend * (1.0 + NON_ELIG_GROSSUP)
    taxable_inc = max(0.0, salary - enhanced_deduction + grossed_div)

    fed_gross = _progressive_tax(taxable_inc, FED_BRACKETS)
    fed_credits = (FED_BPA + emp_cpp * 0.80) * 0.15 + grossed_div * FED_NON_ELIG_DTC
    fed_tax = max(0.0, fed_gross - fed_credits)

    on_gross = _progressive_tax(taxable_inc, ON_BRACKETS)
    on_credits = (ON_BPA + emp_cpp * 0.80) * 0.0505 + grossed_div * ON_NON_ELIG_DTC
    on_basic = max(0.0, on_gross - on_credits)
    # Ontario Surtax (20% over $5,710 + 36% over $7,307)
    surtax = max(0.0, on_basic - 5_710.0) * 0.20 + max(0.0, on_basic - 7_307.0) * 0.36
    ohp = _ontario_health_premium(taxable_inc)
    return fed_tax + on_basic + surtax + ohp, emp_cpp


def evaluate_compensation_mix(inputs: CCPCInputs, salary: float, label: str = "Mix") -> CompensationScenario:
    """Given corporate profit and a chosen salary, solve minimum dividend to meet target after-tax cash."""
    if inputs.corporate_profit <= 0 or inputs.target_after_tax_personal <= 0:
        raise ValueError("Corporate profit and personal cash target must be positive.")
    if salary < 0:
        raise ValueError("Salary must be non-negative.")

    emp_cpp = _cpp_contributions(salary)
    er_cpp = emp_cpp  # Employer matches CPP1 + CPP2 (owner-manager is EI-exempt)
    max_salary_total = inputs.corporate_profit
    if salary + er_cpp > max_salary_total:
        salary = max(0.0, max_salary_total / (1.0 + CPP_RATE))
        emp_cpp = _cpp_contributions(salary)
        er_cpp = emp_cpp

    corp_taxable = max(0.0, inputs.corporate_profit - salary - er_cpp)
    corp_tax = corp_taxable * inputs.corp_tax_rate
    after_tax_corp_pool = corp_taxable - corp_tax

    # Bisection for minimum cash dividend that achieves target_after_tax_personal (capped by corporate pool)
    def net_personal(div: float) -> float:
        p_tax, e_cpp = _personal_tax_ontario(salary, div)
        return salary + div - p_tax - e_cpp

    if net_personal(0.0) >= inputs.target_after_tax_personal:
        div = 0.0
    elif net_personal(after_tax_corp_pool) <= inputs.target_after_tax_personal:
        div = after_tax_corp_pool
    else:
        lo, hi = 0.0, after_tax_corp_pool
        for _ in range(45):
            mid = 0.5 * (lo + hi)
            if net_personal(mid) < inputs.target_after_tax_personal:
                lo = mid
            else:
                hi = mid
        div = 0.5 * (lo + hi)

    p_tax, e_cpp = _personal_tax_ontario(salary, div)
    personal_net = salary + div - p_tax - e_cpp
    retained = max(0.0, after_tax_corp_pool - div)
    total_leak = corp_tax + p_tax + e_cpp + er_cpp
    rrsp_room = min(RRSP_MAX_ROOM, salary * 0.18)
    combined = personal_net + retained

    return CompensationScenario(
        label=label,
        salary=round(salary, 2),
        cash_dividend=round(div, 2),
        employer_cpp=round(er_cpp, 2),
        employee_cpp=round(e_cpp, 2),
        corporate_tax=round(corp_tax, 2),
        personal_income_tax=round(p_tax, 2),
        total_taxes_and_cpp=round(total_leak, 2),
        personal_net_cash=round(personal_net, 2),
        retained_corp_cash=round(retained, 2),
        combined_net_wealth=round(combined, 2),
        rrsp_room_created=round(rrsp_room, 2),
        effective_total_rate=round(total_leak / inputs.corporate_profit, 4),
    )


def optimize_salary_dividend_mix(inputs: CCPCInputs) -> OptimizationReport:
    """Evaluate All-Dividend, All-Salary, and intermediate salary levels."""
    all_div = evaluate_compensation_mix(inputs, 0.0, label="100% Non-Eligible Dividend")
    # Find salary needed for 0 dividend
    lo, hi = 0.0, inputs.corporate_profit
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        s = evaluate_compensation_mix(inputs, mid)
        if s.cash_dividend > 1.0:
            lo = mid
        else:
            hi = mid
    all_sal = evaluate_compensation_mix(inputs, min(hi, inputs.corporate_profit * 0.94), label="100% Salary")

    candidates = [0.0, 40_000.0, 71_300.0, 95_000.0, 125_000.0, 155_000.0, 180_500.0, all_sal.salary]
    seen: set[int] = set()
    grid: list[CompensationScenario] = []
    for sal in candidates:
        key = int(round(sal))
        if key in seen or sal > inputs.corporate_profit * 0.94:
            continue
        seen.add(key)
        lbl = "All Dividend" if key == 0 else (f"Salary C${key:,}")
        grid.append(evaluate_compensation_mix(inputs, sal, label=lbl))
    grid.sort(key=lambda sc: sc.salary)
    best = max(grid, key=lambda sc: sc.combined_net_wealth)
    return OptimizationReport(
        inputs=inputs,
        all_salary=all_sal,
        all_dividend=all_div,
        best_wealth_scenario=best,
        grid=grid,
    )
