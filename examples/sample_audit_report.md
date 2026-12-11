# Audit of a synthetic two-satellite study

**Decision.** The per-satellite power cap holds on the reported sample. The cluster cap, one-way latency, two waveform bounds, operating-band label, effective mean, serial deadline and identical-pairing claims do not survive checks on the authors' own inputs. The observed two-to-three-satellite decline can stand. Its cause and generality remain unresolved.

**Evidence.** All measurements here are invented. Locations C1–C8 refer to [the teaching fixture](synthetic_draft_snippet.tex). No optimizer or manuscript code was executed. The audit uses the [bundled CLI](../skills/satcom-audit/scripts/satcom_physics_check.py) and the release-specific [parameter reference](../skills/satcom-audit/references/ntn_3gpp_cheatsheet.md). A PASS applies only to its named rule.

| Claim and location | Status | Evidence and implication |
|---|---|---|
| C1, 2.00 ms at 810 km (G1) | FAIL | The minimum is 810,000/299,792,458 s ≈ 2.70187 ms. Even the upper rounding edge of 2.005 ms is too low. Request timing endpoints or correct the range. |
| C2, full-band phase swing ≤45° (W1) | FAIL | 4 MHz × 1.5 µs = 6 cycles = 2160° unwrapped. Equal phases at the two band edges would conceal the intervening rotation. No throughput loss was measured by this check. |
| C2, CP covers the arrivals (W2) | FAIL | 1.0 − 1.5 = −0.5 µs at this receiver. This contradicts the coverage claim under ideal timing. |
| C2, residual offset scale (W3) | INFO | 500/25,000 = 0.02 subcarrier spacings. No bound on acceptable ICI is supplied. The text calls the waveform custom, so its 25 kHz spacing is not a compliance violation. |
| C3, n255 downlink | FAIL | Under TS 38.101-5 V17.9.0, Table 5.2.2-1, 1640 MHz lies in the n255 uplink range. If this is a custom downlink, keep the carrier and remove the n255 downlink attribution. Check the actual link direction before editing. |
| C4, per-satellite and cluster caps (P2, P1) | PASS / FAIL | Each 9 W transmitter is within 10 W. Their simultaneous conducted total is 18 W, which exceeds 14 W by 4 W. Report both limits independently. |
| C5, effective mean is 5 Mbit/s (M1) | FAIL | Per draw the effective rates are 4 × 1 = 4 and 12 × 0.25 = 3. The mean is 3.5 Mbit/s. The reported 5 is 8 × 0.625, the product of separate means. |
| C6, each serial update meets its deadline (T1) | FAIL | This measured update took 18/6 = 3 times its deadline. The fixture provides a counterexample. There is no measurement of an optimized or pipelined implementation. |
| C7, identical sample and visibility policy (D1) | FAIL | One common key, three discrepancies. N1/2/R0 occurs only on the left, N1/3/R0 only on the right. At N1/1/R0 the inputs have the same G1 geometry but use start versus whole-slot visibility. The selected satellite agrees at that key, which does not establish matching eligibility. |
| C8, global optimum across densities | INSUFFICIENT | The reported means fall from 3.4 to 3.1 Mbit/s for orders 2 and 3 at a single constellation size. No other densities or orders were supplied. No per-slot pairing or error bars can be recovered from these two means. |

**Suggested revision for C8.** “In the 840-satellite configuration, the reported mean was 3.4 Mbit/s with two cooperating satellites and 3.1 Mbit/s with three.” To identify the source of the decline, request matched per-slot outcomes and the candidate-set and power policies at both points. A nonmonotone curve alone does not demonstrate an implementation error.

## Replay the arithmetic

Run from the repository root. An exit code of 1 is expected for each example below because the synthetic text makes a false claim. In PowerShell or Bash, run each line as a separate command.

~~~sh
python -B skills/satcom-audit/scripts/satcom_physics_check.py --json geometry --slant-km 810 --one-way-ms 2.00 --atol-ms 0.005
python -B skills/satcom-audit/scripts/satcom_physics_check.py --json waveform --bandwidth-mhz 4 --spread-us 1.5 --phase-budget-deg 45 --cp-us 1 --claim-cp-covers --residual-hz 500 --scs-khz 25
python -B skills/satcom-audit/scripts/satcom_physics_check.py --json power --per-sat-w 9 9 --per-sat-cap-w 10 --cluster-cap-w 14
python -B skills/satcom-audit/scripts/satcom_physics_check.py --json metric --raw-mbps 4 12 --completion 1 0.25 --claimed-mbps 5
python -B skills/satcom-audit/scripts/satcom_physics_check.py --json timing --compute-ms 18 --update-ms 6 --claim-serial-deadline
~~~

For C7, copy the two CSV blocks between their BEGIN and END markers into `left.csv` and `right.csv`, omitting the markers. Run the command below next to those files from the repository root. The unit test `test_example_receipts` performs the same extraction in a temporary directory.

~~~sh
python -B skills/satcom-audit/scripts/satcom_physics_check.py --json pairs --left left.csv --right right.csv --claim-matched
~~~

**Audit limits.** This review verifies the numbers and contrasts explicitly supplied by the fixture. Geometry IDs have not been independently mapped to ephemerides. The evidence does not establish actual interference, statistical significance, rate loss due to CP, or a global optimum.
