"""Unit tests for Canadian CCPC Salary vs. Dividend Optimizer."""

from __future__ import annotations

import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from corp_comp_opt import (
    CCPCInputs,
    evaluate_compensation_mix,
    generate_ccpc_memo,
    optimize_salary_dividend_mix,
    render_ccpc_report_html,
)
from corp_comp_opt.cli import main as cli_main


class TestCCPCCompOpt(unittest.TestCase):
    def test_cash_conservation_identity_holds_across_mixes(self) -> None:
        inp = CCPCInputs(corporate_profit=220_000.0, target_after_tax_personal=110_000.0)
        rep = optimize_salary_dividend_mix(inp)
        for s in rep.grid:
            total_accounted = s.personal_net_cash + s.retained_corp_cash + s.total_taxes_and_cpp
            self.assertAlmostEqual(total_accounted, inp.corporate_profit, delta=1.0)

    def test_all_dividend_has_zero_cpp_and_zero_rrsp_room(self) -> None:
        rep = optimize_salary_dividend_mix(CCPCInputs())
        self.assertEqual(rep.all_dividend.employee_cpp, 0.0)
        self.assertEqual(rep.all_dividend.employer_cpp, 0.0)
        self.assertEqual(rep.all_dividend.rrsp_room_created, 0.0)
        self.assertGreater(rep.all_salary.rrsp_room_created, 20_000.0)

    def test_all_salary_triggers_double_sided_cpp_for_owner_manager(self) -> None:
        sc = evaluate_compensation_mix(CCPCInputs(corporate_profit=200_000.0), salary=90_000.0)
        self.assertAlmostEqual(sc.employee_cpp, sc.employer_cpp, places=2)
        self.assertGreater(sc.employee_cpp, 4_000.0)

    def test_invalid_profit_raises_value_error(self) -> None:
        with self.assertRaises(ValueError):
            evaluate_compensation_mix(CCPCInputs(corporate_profit=-1000.0), salary=0.0)

    def test_target_personal_cash_achieved_when_profit_sufficient(self) -> None:
        inp = CCPCInputs(corporate_profit=250_000.0, target_after_tax_personal=100_000.0)
        sc = evaluate_compensation_mix(inp, salary=0.0)
        self.assertAlmostEqual(sc.personal_net_cash, 100_000.0, delta=5.0)

    def test_warm_svg_report_renders(self) -> None:
        rep = optimize_salary_dividend_mix(CCPCInputs())
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "ccpc.html"
            html = render_ccpc_report_html(rep, out)
            self.assertTrue(out.exists())
            self.assertIn("<svg", html)
            self.assertIn("CCPC", html)

    def test_lm_studio_live_mock_and_offline_fallback(self) -> None:
        rep = optimize_salary_dividend_mix(CCPCInputs())
        fake_resp = MagicMock()
        fake_resp.read.return_value = json.dumps(
            {"model": "qwen2.5-14b", "choices": [{"message": {"content": "- Watch the $50k SBD passive-income grind."}}]}
        ).encode("utf-8")
        fake_resp.__enter__.return_value = fake_resp
        with patch("urllib.request.urlopen", return_value=fake_resp):
            live = generate_ccpc_memo(rep, model="qwen2.5-14b")
        self.assertEqual(live.source, "lm_studio")
        self.assertIn("SBD", live.memo_markdown)

        with patch("urllib.request.urlopen", side_effect=OSError("offline")):
            fb = generate_ccpc_memo(rep)
        self.assertEqual(fb.source, "offline_fallback")
        self.assertIn("All-Dividend vs. All-Salary", fb.memo_markdown)

    def test_cli_with_lm_studio_flag(self) -> None:
        buf = io.StringIO()
        with patch("urllib.request.urlopen", side_effect=OSError("offline")), patch("sys.stdout", buf):
            rc = cli_main(["--profit", "200000", "--target-net", "95000", "--lm-studio"])
        self.assertEqual(rc, 0)
        self.assertIn("CCPC CPA Memo [offline_fallback", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
