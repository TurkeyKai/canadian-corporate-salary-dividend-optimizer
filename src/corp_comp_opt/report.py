"""Warm editorial HTML + inline SVG report for Canadian CCPC Salary vs. Dividend Optimizer."""

from __future__ import annotations

from pathlib import Path

from .engine import OptimizationReport


def render_ccpc_report_html(report: OptimizationReport, output_path: str | Path | None = None) -> str:
    """Render standalone warm SVG comparison dashboard."""
    grid = report.grid
    w, h, pad_l, pad_r, pad_t, pad_b = 760, 270, 56, 24, 28, 56
    max_w = max(s.combined_net_wealth for s in grid) * 1.12
    bar_w = (w - pad_l - pad_r) / max(len(grid), 1)
    bars = []
    for i, s in enumerate(grid):
        x = pad_l + i * bar_w + 10
        bw = max(18.0, bar_w - 20)
        bh = (s.combined_net_wealth / max_w) * (h - pad_t - pad_b)
        y = h - pad_b - bh
        color = "#15803d" if s.label == report.best_wealth_scenario.label else "#c2410c"
        bars.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="5" fill="{color}"/>'
            f'<text x="{x+bw/2:.1f}" y="{y-6:.1f}" font-size="11" text-anchor="middle" fill="#2c1d13">C${s.combined_net_wealth/1000:.1f}k</text>'
            f'<text x="{x+bw/2:.1f}" y="{h-pad_b+18:.1f}" font-size="10" text-anchor="middle" fill="#6b4c3b">{s.label}</text>'
        )
    rows = "\n".join(
        f"<tr><td>{s.label}</td><td>C${s.salary:,.0f}</td><td>C${s.cash_dividend:,.0f}</td>"
        f"<td>C${s.corporate_tax:,.0f}</td><td>C${s.personal_income_tax:,.0f}</td>"
        f"<td>C${s.employee_cpp + s.employer_cpp:,.0f}</td><td>C${s.rrsp_room_created:,.0f}</td>"
        f"<td><strong>C${s.combined_net_wealth:,.0f}</strong></td></tr>"
        for s in grid
    )
    html = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>Canadian CCPC Salary vs Dividend Report</title>
<style>
body{{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;background:#fffaf4;color:#2c1d13;margin:0;padding:32px}}
.wrap{{max-width:940px;margin:0 auto;background:#fffdf9;border:1px solid #efd8c2;border-radius:16px;padding:28px}}
h1{{margin:0 0 6px;color:#7c2d12}} .sub{{color:#6b4c3b;margin:0 0 20px}}
.grid{{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-bottom:20px}}
.kpi{{background:#fff7ed;border:1px solid #fed7aa;border-radius:12px;padding:14px}}
.kpi .lbl{{font-size:12px;color:#9a3412;text-transform:uppercase}} .kpi .val{{font-size:19px;font-weight:700;margin-top:4px}}
table{{width:100%;border-collapse:collapse;font-size:13px;margin-top:18px}}
th,td{{padding:8px 10px;border-bottom:1px solid #f1dfce;text-align:right}} th:first-child,td:first-child{{text-align:left}}
th{{background:#fff4e6;color:#7c2d12}}
</style></head><body><div class="wrap">
<h1>Canadian CCPC Salary vs. Non-Eligible Dividend Optimizer</h1>
<p class="sub">Ontario SBD (12.2%) · Corporate Profit C${report.inputs.corporate_profit:,.0f} · Target Net Personal Cash C${report.inputs.target_after_tax_personal:,.0f}</p>
<div class="grid">
  <div class="kpi"><div class="lbl">Best Retention Mix</div><div class="val">{report.best_wealth_scenario.label}</div></div>
  <div class="kpi"><div class="lbl">Combined Net Wealth</div><div class="val">C${report.best_wealth_scenario.combined_net_wealth:,.0f}</div></div>
  <div class="kpi"><div class="lbl">All-Div vs All-Sal</div><div class="val">C${report.all_dividend.combined_net_wealth - report.all_salary.combined_net_wealth:+,.0f}</div></div>
  <div class="kpi"><div class="lbl">All-Salary RRSP Room</div><div class="val">C${report.all_salary.rrsp_room_created:,.0f}</div></div>
</div>
<svg viewBox="0 0 {w} {h}" width="100%" style="background:#fffaf2;border:1px solid #f1dfce;border-radius:12px">
  {"".join(bars)}
</svg>
<table><thead><tr><th>Mix</th><th>Salary</th><th>Dividend</th><th>Corp Tax</th><th>Personal Tax</th><th>Total CPP</th><th>RRSP Room</th><th>Combined Wealth</th></tr></thead>
<tbody>{rows}</tbody></table>
</div></body></html>
"""
    if output_path is not None:
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(html, encoding="utf-8")
    return html
