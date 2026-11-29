# Methodology

## Microenvironment Dose Model

**Formula:**
```
Dose_ug = SUM_e_i ( C_e,i [ug/m3] × IR_(age,activity) [m3/h] × t_i [h] )
```

**Indoor concentration (steady-state mass balance):**
```
C_in = (P × a × C_out + S/V) / (a + k + CADR/V)
```

| Symbol | Meaning | Unit |
|--------|---------|------|
| P | Penetration factor | dimensionless |
| a | Air exchange rate | 1/h |
| C_out | Outdoor PM2.5 | µg/m³ |
| S | Indoor source emission | µg/h |
| V | Room volume | m³ |
| k | Deposition rate | 1/h |
| CADR | Clean Air Delivery Rate | m³/h |

**Assumptions:** Steady-state (actual equilibration takes ~1/a hours). Single-zone model. Uniform mixing. See `config/parameters.yaml` for all parameter values and sources.

## Ventilation Window

**Scoring:** `Score = blh_w*(BLH/BLH_max) + wind_w*(wind/wind_max) + pm25_w*(1 - PM2.5/PM2.5_max)`

Weights: BLH 0.4, wind 0.2, PM2.5 0.4 (all marked assumption in config).

**Gate criteria:** Recommend only if outdoor PM2.5 < current indoor AND >= 15% improvement below daily mean AND < safe threshold (60 µg/m³).

## ACH Computation

`ACH = CADR_m3_per_h / room_volume_m3`

## Emission Factors

All in kg CO2 per passenger-km. See `config/parameters.yaml`. All marked `assumption`; sources cited where available (MoEFCC, IPCC 2006, DMRC approximation).

## Known Limitations

- Single-zone model; real homes have room-to-room transport.
- Inhalation rates from US EPA EFH; not India-specific.
- Emission factors are approximate; Indian road fleet composition varies.
- Ventilation scoring weights are expert assumption, not calibrated.
- IDW interpolation (Phase 3) will introduce spatial uncertainty.
