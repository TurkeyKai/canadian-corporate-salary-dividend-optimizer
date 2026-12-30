# Canadian CCPC Salary vs. Dividend Optimizer (+ Local LM Studio CPA Copilot)

[![CI](https://github.com/TurkeyKai/canadian-corporate-salary-dividend-optimizer/actions/workflows/ci.yml/badge.svg)](https://github.com/TurkeyKai/canadian-corporate-salary-dividend-optimizer/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-Zero-15803d.svg)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/License-MIT-orange.svg)](LICENSE)

> **Ontario CCPC Tax Integration, CPP1/CPP2, RRSP Room & Corporate Retention Engine (EN + 中文详解)**  
> Zero-dependency Python optimizer for Canadian small-business owners, consultants, and incorporated professionals comparing **100% Salary**, **100% Non-Eligible Dividends**, and **Hybrid Compensation Mixes** under Ontario Small Business Deduction (12.2%), 15% dividend gross-up & DTC, Ontario Surtax + Health Premium, double-sided CPP1/CPP2, and local **LM Studio** CPA memos.  
> 加拿大 CCPC 有限责任公司老板“发工资 vs. 发分红”税务整合优化器：精准对比安省小企业税率（12.2%）、双边 CPP1+CPP2、RRSP 额度生成、分红税务抵免（DTC）与公司留存现金，并接入本地 LM Studio 生成 CPA 规划建议。

---

## 1. Quick Start | 快速开始

```bash
PYTHONPATH=src python3 -m corp_comp_opt --profit 220000 --target-net 110000 --report docs/sample_report.html
PYTHONPATH=src python3 -m corp_comp_opt --profit 220000 --target-net 110000 --lm-studio
PYTHONPATH=src python3 -m unittest discover -s tests -v
```
