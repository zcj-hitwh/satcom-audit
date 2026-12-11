# Six dimensions for a satellite study

Use the row corresponding to the scientific claim. For each result record the data key, physical units, aggregation rule, tolerance and sample population. A mismatch may be an intended treatment. Its consequences depend on what the manuscript claims was held fixed.

| Dimension | Evidence to request | Common trap | Falsifiable check |
|---|---|---|---|
| G. Geometry and visibility | Epoch and time system, ECI/ECEF transform, array axes, observer location, satellite IDs and selection window | Altitude substituted for slant range, or slot-start visibility silently reused as whole-slot visibility | Compare direction vectors in the same frame and evaluate the mask at the claimed times. One recorded mask crossing refutes continuous visibility. A few successful sample times need an interpolation bound to certify the interval. |
| P. RF and link budget | Conducted powers, antenna gains, losses, noise reference, bandwidth, cluster membership | Treating EIRP as conducted power, counting gain twice, or spending the cluster cap on every satellite | Sum simultaneous W at a common plane. For a cap on each satellite check every transmitter. Compare directional EIRP after antenna gain and feed losses. Trace noise to the stated receiver bandwidth. |
| W. Waveform and coherence | Carrier/band, occupied bandwidth, synchronization target, residual path delays, CFO, symbol type, CP, reference clock | Feeding total flight time into a CP test, or checking each desired path while ignoring interfering replicas | At one receiver align to the declared reference, then take the span of included arrival times. Check the claimed margin. Track common satellite phase versus independent link errors and any shared oscillator. |
| D. Paired design and statistical unit | Network IDs, epochs, slots, draw IDs, eligibility, failed trials, starts, initial states, CSI and service constraints | Treating all slots as independent networks, treating a new seed as matched, or discarding unmatched failures | Outer-join the declared sample keys. Compare geometry and policy per key and count missing/duplicate keys. Aggregate within networks before between-network inference when networks are the independent unit. |
| M. Metric and numerical provenance | Per-user/per-draw rates, interval weights, denominator, hard-pass rule and plotting CSV | Multiplying two separately averaged quantities, equating hard pass with mean completion, or summing dB | Reproduce one point end to end. For the metric defined as mean of raw × clipped completion, multiply within draw, then average. Trace units and denominator through the plotting script. |
| T. Compute and scope of conclusions | Critical-path timing, update deadline, hardware, included stages, workload distribution and axes swept | Calling a mean solver time a deadline guarantee, extrapolating an optimum from a one-dimensional sweep | Divide measured wall time by its matching deadline. Separate one-time preparation, online compute, transport and actuation. List which axes were fixed and which varied. |

## G and P — conversions that change the result

- Determine which leg the paper timed. For slant range d the one-way vacuum lower bound is d/c. A bent-pipe path through a gateway includes multiple legs and potentially processing. Round-trip conversion requires defined return legs.
- For a geometric Doppler estimate use signed range rate. With positive radial speed defined as receding, the first-order shift is −f_c v_r/c. A receiver may have already removed most of that shift. Log the sign convention.
- For conducted power in watts use 10 log10(P) in dBW and add 30 for dBm. Apply a loss L dB to power as 10^(−L/10) or to amplitude as 10^(−L/20). Sum simultaneous powers in linear units.
- If the author requires fixed power spectral density, track both total power and occupied bandwidth across the sweep. A change in bandwidth also changes noise power under a fixed noise spectral density. For coherent combining, sum complex fields for a shared symbol before forming its received power, under the specified synchronization assumptions.

## W — use a bound that matches the claim

For two paths with residual delay separation τ, the relative phase swing across a band of width B has magnitude 2πBτ radians. An integer number of turns can leave identical endpoint phases despite large variation inside the band. A bound on phase swing is a geometric diagnostic. A rate error or an acceptable flatness threshold also depends on amplitudes, interference and the receiver. An explicitly idealized coherent benchmark can be reported as such.

For OFDM, compare the actual CP for the symbol to the effective channel memory at that receiver after compensation. Account for filtering and timing uncertainty if relevant. A zero margin only meets the idealized equality. Check useful-symbol duration, CP overhead and pilot overhead independently. Differential residual Doppler between transmitters can cause ICI even with a sufficient CP.

## D and M — preserve the denominator

1. Distinguish all eligible cases, attempted solves, converged solves, independently verified controls and plotted cases. Keep the reason for every exclusion. A local optimizer's failure does not establish physical infeasibility.
2. Hold fixed what the text says is fixed. Record per-satellite caps versus total power, seed-to-realization mapping, comparator support, CSI and evaluation receiver. A common seed does not prove common draws after branch-dependent random calls.
3. Compare physical IDs and orbital parameters if controls or receipts are reused. A method may deliberately choose a different serving set. Report that choice separately from differences in the candidate pool.
4. For paired inference, calculate treatment differences on matched experimental units. Distinguish ratio of means from mean percentage change. State dispersion, sample count, treatment of ties, zeros and missing pairs. Do not reconstruct paired uncertainty from two marginal error bars.
5. For reliability, state whether a pass applies to one stream, every scheduled stream, one realization, or all realizations. If effective rate uses clipped completion, record what happens to an unserved stream. A positive raw sum and zero effective sum can coexist.

## T — boundaries worth keeping

A monotone method is expected only under the model conditions yielding that guarantee. Check feasible-set nesting, access to the old solution, identical power policy and objective, and global versus heuristic optimization. A drop alone is evidence of a drop in the reported statistic. Also distinguish the constellation population from the number serving a handset. A density sweep at fixed cooperation order cannot locate an optimum cooperation order across densities.

For real-time claims distinguish latency from throughput. A pipeline can complete one item per update while its observation-to-command latency exceeds the deadline. Compare measured percentiles or worst-case observations with the actual guarantee being made. Mark hardware speedups as projections until timing data exist.
