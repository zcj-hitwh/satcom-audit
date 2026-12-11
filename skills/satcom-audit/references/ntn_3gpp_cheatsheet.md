# NTN parameters for reviewing a manuscript

Record the exact document version and clause used by the author. This note uses a Release 15 study and two Release 17 specifications. It covers selected FR1 satellite-access examples. Later releases, other bands, NB-IoT and terrestrial NR profiles require their own tables.

## Pick the right document

| Source | Appropriate question | Limit |
|---|---|---|
| [3GPP TR 38.811 V15.4.0, study record and version history](https://portal.3gpp.org/desktopmodules/Specifications/SpecificationDetails.aspx?specificationId=3234), §5 reference deployments and propagation, §6 channel modelling | What scenario, propagation assumptions or channel components motivated this model? | A TR provides study assumptions. Citing it alone does not establish shadowing, Doppler tracking, scheduler behaviour or radio conformance. |
| [3GPP TS 38.101-5 V17.9.0, ETSI copy](https://www.etsi.org/deliver/etsi_ts/138100_138199/13810105/17.09.00_60/ts_13810105v170900p.pdf), Tables 5.2.2-1, 5.3.2-1 and 5.3.5-1 | What uplink/downlink ranges and UE channel bandwidth/SCS combinations apply to n255 and n256 in this edition? | These are satellite-access **UE RF** parameters. They do not define a particular operator's channel plan, gateway feeder band or multi-satellite synchronization. |
| [3GPP TS 38.211 V17.6.0, ETSI copy](https://www.etsi.org/deliver/etsi_ts/138200_138299/138211/17.06.00_60/ts_138211v170600p.pdf), §§4.2, 4.3.2 and 5.3.1 | How do NR numerology, slots, useful symbol time and cyclic prefix relate? | Combine the general waveform rules with the radio-band restrictions. The symbol formulas below concern ordinary OFDM data symbols. PRACH has separate rules. |

## Frequencies at the UE

| FDD band | UE transmits (uplink, MHz) | UE receives (downlink, MHz) |
|---|---:|---:|
| n255 | 1626.5–1660.5 | 1525–1559 |
| n256 | 1980–2010 | 2170–2200 |

Source: TS 38.101-5 V17.9.0, Table 5.2.2-1. For example, 1640 MHz is inside n255 uplink. Using it as an illustrative downlink carrier is possible in a custom study, but calling that link an n255 downlink conflicts with this table. Band membership alone does not verify an RF channel, raster or licensed deployment.

## Subcarrier spacing, channel bandwidth and CP

| SCS | UE channel bandwidths in the n255/n256 table | Useful time 1/SCS | Ordinary short normal CP (approx.) |
|---:|---|---:|---:|
| 15 kHz | 5, 10, 15, 20 MHz | 66.67 µs | 4.688 µs |
| 30 kHz | 10, 15, 20 MHz | 33.33 µs | 2.344 µs |
| 60 kHz | 10, 15, 20 MHz | 16.67 µs | 1.172 µs |

Bandwidth entries use **Table 5.3.5-1** of TS 38.101-5. The generic resource-block table 5.3.2-1 has a 30 kHz/5 MHz entry. That entry alone does not put the combination into either satellite band's operating table. Report total RF channel bandwidth, occupied bandwidth, tone spacing and usable payload bandwidth separately.

The times are derived from TS 38.211 §§4.2 and 5.3.1. At SCS = 15 × 2^μ kHz the regular short normal CP is approximately 4.6875/2^μ µs. Selected symbols receive an additional approximately 0.520833 µs under the normal-CP indexing rule. At 60 kHz the general numerology table also defines extended CP, approximately 4.167 µs. For general NR, a normal-CP slot has 14 symbols and an extended-CP slot has 12. Check symbol index, CP mode, band and UE capability for any particular compliance claim. A multi-symbol control interval may span many NR slots.

## Worked physics check

Two hypothetical, nonzero paths arrive 1.5 µs apart **after** the indicated timing compensation. Across 4 MHz their unwrapped relative phase changes by 4 × 1.5 = 6 cycles. With 1 µs of CP, the ideal margin is −0.5 µs. Whole-link flight time may be milliseconds and may be compensated at the timing reference. It does not enter either calculation in place of the residual spread. Neither calculation gives a rate penalty in dB or Mbit/s.

If the paper deliberately uses 25 kHz SCS as an experimental waveform, describe it as custom. Quantify the relative phase and CP margin on its own terms. Only test compliance with a release-specific configuration when the work claims it.
