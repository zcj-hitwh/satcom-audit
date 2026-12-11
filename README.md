# satcom-audit

[简体中文](README_CN.md) · [Skill](skills/satcom-audit/SKILL.md) · [Worked audit](examples/sample_audit_report.md) · [MIT](LICENSE)

A read-only Agent Skill for reviewing satellite communications papers, technical reports and simulation results. It traces a claim from the manuscript to the physical model, the comparison population and the recorded result. It covers LEO, non-terrestrial networks (NTN), direct-to-device links and multi-satellite cooperation.

A two-satellite curve can sit above a three-satellite curve for good reasons. Before challenging its shape, check whether both points used the same terminal layouts, orbital epochs, power policy and visibility window. The skill reports which checks passed, where the evidence differs and which questions the supplied files cannot answer.

## Install

**From a checkout**, run the following in the project that should receive the skill. Replace the example path with the actual path to this repository. Install for whichever agents you use.

~~~sh
npx skills add "/path/to/satcom-audit" --list
npx skills add "/path/to/satcom-audit" --skill satcom-audit -a claude-code cursor codex gemini-cli
~~~

**From GitHub**, run this command in your project.

~~~sh
npx skills add zcj-hitwh/satcom-audit --skill satcom-audit
~~~

The [skills CLI](https://github.com/vercel-labs/skills) handles agent-specific discovery. For manual project installation, copy the entire `skills/satcom-audit` folder into `.claude/skills/` for Claude Code, or `.agents/skills/` for Cursor, Codex and Gemini CLI on clients supporting the shared location. Preserve the references and scripts alongside SKILL.md. The skill itself needs no API keys, services, Python packages or MATLAB license. The optional CLI requires Python 3.9+. The installer uses Node/npm. Once installed, the checker runs offline.

## Try it

- “Audit the claim that our LEO link is frequency-flat. Distinguish total propagation delay from residual inter-path delay. Show the calculation and its assumptions.”
- “Our three-satellite curve drops. Compare the two CSVs by network, slot, realization and visibility policy before attributing the drop to interference.”
- “Read this NTN manuscript and its timing log. Which real-time claims follow from the measured critical path, and which need a latency distribution?”

### Before and after

| Draft claim | Evidence-backed replacement |
|---|---|
| “Both transmitters satisfy 10 W each, so the 14 W cluster cap is respected.” | “Each transmitter used 9 W. Their simultaneous total was 18 W, exceeding the cluster cap by 4 W.” |
| “The effective rate was 5 Mbit/s.” | “Under the defined per-draw metric, (4 × 1 + 12 × 0.25)/2 = 3.5 Mbit/s.” |
| “Two satellites are globally optimal.” | “At the tested constellation size, the means were 3.4 and 3.1 Mbit/s for two and three cooperating satellites. Other densities and cluster sizes were not tested.” |

All numbers in these comparisons are synthetic. Read the [complete LaTeX fixture](examples/synthetic_draft_snippet.tex) alongside the [review with evidence anchors](examples/sample_audit_report.md).

## Run the checker

From the repository root, the following one-command check reproduces the metric finding.

~~~sh
python -B skills/satcom-audit/scripts/satcom_physics_check.py --json metric --raw-mbps 4 12 --completion 1 0.25 --claimed-mbps 5
~~~

Expected: rule `M1` returns `FAIL`, with `mean_product_mbps = 3.5` and `product_means_mbps = 5`. Exit 1 is intentional. To exercise a passing control, change the claim to `--claimed-mbps 3.5`. Use `--help` for all six subcommands. Place `--json` before the subcommand.

| Subcommand | What it checks |
|---|---|
| `geometry` | One-way light time from slant range and a declared rounding tolerance |
| `power` | Simultaneous power against per-satellite and cluster caps at a common reference plane |
| `waveform` | Full-band phase swing, CP margin and normalized residual carrier offset |
| `pairs` | Missing or duplicate sample keys and mismatched geometry or visibility-policy labels |
| `metric` | Mean of within-realization products for a specified equal-weight effective-rate metric |
| `timing` | Serial compute time relative to the observation-to-command deadline |

The agent reviews the manuscript and follows the [six-dimension checklist](skills/satcom-audit/references/audit_checklist.md). The CLI checks only explicit numerical inputs and CSVs. A pass on a declared bound gives no general certification of 3GPP compliance, RF performance or a deployed system. The [versioned 3GPP reference](skills/satcom-audit/references/ntn_3gpp_cheatsheet.md) links each table to its source.

**Exit codes.** 0 = PASS or INFO only, 1 = at least one falsified claim, 2 = invalid input, 3 = unresolved evidence or policy difference without a FAIL. For a manuscript without raw data, the report distinguishes verifiable arithmetic from missing evidence.

## Test and contribute

~~~sh
python -B -m unittest discover -s skills/satcom-audit/scripts -p "test_*.py" -v
~~~

If pytest is already installed, run `python -m pytest skills/satcom-audit/scripts/test_physics_check.py -q`. The tests include both counterexamples and legitimate cases that should pass, plus a replay of the sample CSVs.

For a new rule, contribute the physical assumption, units, a counterexample, a valid control and the minimum evidence needed for a decision. Share synthetic or openly licensed data. Keep private manuscripts, reviewer correspondence, raw unpublished results and identifying paths out of issues and pull requests.
