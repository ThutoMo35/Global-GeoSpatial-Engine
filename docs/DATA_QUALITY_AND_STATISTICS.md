# GGE Data Quality, Evidence Gaps and Statistical Analysis

Copyright © 2026 ACM Studios Botswana. All Rights Reserved.

## Backend-first principle
Quality control, evidence-gap classification, outlier screening, statistical diagnostics, provenance and model monitoring run in backend services. The default operator dashboard exposes only essential actions and service health. Detailed diagnostics belong in restricted drill-down reports and audit records.

## Outliers
GGE supports modified z-score using median absolute deviation (MAD) and Tukey IQR fences. These flag candidate anomalies, not errors. Extreme observations may be genuine floods, droughts, disease outbreaks, sensor events or rare species records. Never automatically delete or winsorize observations. Preserve raw values, record flags and require documented disposition. Spatial and temporal datasets also require context, calibration, physical bounds and neighbouring-observation checks.

## Evidence gaps
- Virgin gap: no usable observation or evidence exists for the expected scope.
- Grey gap: an observation exists but quality, reliability, provenance or interpretation is uncertain.
- Knowledge gap: evidence exists but its meaning, mechanism or implications are not sufficiently understood.
- Data gap: expected observations are missing although a collection route may exist.
- Covered: observations and minimum evidence metadata exist; this is not a universal truth guarantee.

Gap filling is controlled research, not fabricated completion. Candidate sources must be assessed for authority, scale, time, resolution, licence, CRS, units, bias and fitness. Estimates must be labelled as estimated and include method, assumptions, uncertainty and source lineage. Never label synthetic estimates as observed measurements.

## Verification pipeline
1. Schema, type, range, null and duplicate checks.
2. Source identity, licence, collection date, version, lineage and checksum.
3. CRS, coordinate order, units, datum and geometry validity.
4. Temporal consistency, spatial coverage, scale and resolution.
5. Physical/domain constraints and independent reference comparison.
6. Outlier review without automatic deletion.
7. Missingness and evidence-gap classification.
8. Independent replication, sensitivity and uncertainty analysis.
9. Reviewer, disposition, code/model version and audit record.

Dataset states: received, quarantined, validated, verified, rejected or provisional. Verified means passing a defined source-specific checklist, not guaranteed truth.

## Hypothesis testing
Pre-specify research question, estimand, null/alternative, sampling unit, inclusion rules, assumptions and significance level. Report effect size and confidence interval with p-value. Address multiple comparisons, power, missingness, dependence, spatial/temporal autocorrelation and sampling bias. A small p-value does not prove causality or practical importance. Disclose exploratory analyses.

Backend helpers support Welch independent t-test, paired t-test, Mann–Whitney U and Kruskal–Wallis via optional SciPy dependency. Test choice follows design and assumptions.

## Cronbach's alpha
The helper calculates raw alpha on complete respondent cases. Reverse-code negatively keyed items first. Inspect item-total relationships and dimensionality; alpha does not prove unidimensionality or validity, and high alpha can reflect redundancy. Report item count, sample size, excluded cases and rationale. Avoid mechanical universal cutoffs.

## Minimal dashboard
Default controls only:
- System status / health
- Start or resume workflow
- Upload/import data
- Open map/workspace
- Generate/export report
- Alerts requiring operator action

Quality checks and statistical analysis run in the background. Show actionable alerts and concise status summaries. Detailed evidence, assumptions and audit history are available on demand to authorised users. Hide internal model scores and technical concepts by default.
