# Advisory reach in fixed npm lockfiles

This release contains study-derived counts and code for checking how the choice of denominator affects measured advisory reach. It also covers changes in scanner findings, package standardization and historical version evidence. The unit of analysis varies by table.

## Run offline

Use Python 3.8 or later with only its standard library. Keep the seven core CSV files next to the script. From this directory, run either command.

```sh
python3 reproduce.py
python3 reproduce.py --tables derived
```

The first command prints the estimates and runs consistency checks. The second also writes six CSVs under `derived/`. Repeated runs replace those output files. No network connection, secret, package installation or scanner is needed.

| Derived file | Contents |
| --- | --- |
| `rates.csv` | Window lengths and raw, active-name and conditional percentages |
| `adjacent.csv` | Paired 92-day windows, percentage-point changes and direction indicators |
| `contributions.csv` | Two- and three-factor accounting for the change in raw reach |
| `standardized.csv` | Shared and full stratum totals, standardized rates and change components |
| `audit_totals.csv` | Scanner-specific totals for all, post-collection and earlier or crossing comparisons |
| `stock_ratios.csv` | Closing stock divided by opening stock, blank when the opening count is zero |

The program uses exact fractions for contrasts, standardization and factor accounting. It rounds reported percentages and changes only for display. A failed check raises an error. A successful run ends with `All aggregate checks passed.`

## Reading the main contrasts

All window boundaries are UTC dates. The opening date is excluded and the closing date included. For example, the first equal-length window covers March 29 through June 29, 2026. The two analyses share the later window. Never add their rows together.

| September 2025 panel | Earlier window | Later window |
| --- | --- | --- |
| Equal 93-day windows | (2026-03-28, 2026-06-29] | (2026-06-29, 2026-09-30] |
| Raw reach | 239/1,199 (19.93%) | 239/816 (29.29%) |
| Conditional reach | 239/267 (89.51%) | 239/297 (80.47%) |
| Selected 180- and 93-day windows | (2025-12-31, 2026-06-29] | (2026-06-29, 2026-09-30] |
| Raw reach | 392/2,134 (18.37%) | 239/816 (29.29%) |
| Conditional reach | 392/441 (88.89%) | 239/297 (80.47%) |
| Standardized matching on 46 common single-name strata | 89.58% | 77.20% |

For the same panel, raw reach increased while conditional reach fell in 8 of the 33 eligible pairs of adjacent 92-day windows. In a separate audit pooling the three September panels after collection, OSV-Scanner reported different advisory sets in 43 of 4,943 file comparisons where the advisory count was unchanged. Trivy did so in 46 of 4,941. These are different denominators from the advisory-level reach calculations.

## Data dictionary and provenance

The study used fixed npm lockfiles and dated GitHub Advisory Database catalogues. The original measurements used OSV-Scanner 2.7.1 (`osv`) and Trivy 0.69.3 (`trivy`). Reach uses the union of findings from the two engines. Audit and stock rows keep the engines separate. The npm registry supplied publication dates for the lower-bound diagnostic. Historical evidence used the CVE List, GitHub repository security advisory metadata and earlier public-notice dates, including National Vulnerability Database dates.

Panel names describe groups of file observations. `sep2023`, `sep2024` and `sep2025` contain 195, 194 and 193 files collected in September of the indicated year. A repository can occur in more than one year. `pooled` takes the union of advisory IDs across all 582 files. Summing panel-level ID counts would double-count shared IDs. The separate February/May `validation` panel contains 77 files.

### reach.csv

One row represents a series, panel and interval. The study's calendar tables supplied the rolling and selected counts. The validation rows came from the range analysis stage totals. The two equal-length rows came from the earlier reach-sensitivity analysis with both engines, no ranking and no omissions.

- `C` counts distinct advisory IDs first admitted to the reviewed npm catalogue in the interval. Re-entries and edits bringing previously reviewed records into npm scope are excluded.
- `A` counts those still active at the close.
- `MA` counts active IDs naming at least one installed package in the panel at the close.
- `H` counts IDs reported by at least one engine on at least one panel file at the close.

Raw reach is `H/C`. Conditional reach is `H/MA`. The product `(A/C) × (MA/A) × (H/MA)` equals raw reach. The program averages marginal changes over all possible orders of factor replacement, first combining the first two terms and then keeping all three separate. Changes are later minus earlier, in percentage points (pp).

`equal` contains the two 93-day rows. `selected` includes the 180/93-day comparison and additional study intervals. `rolling` contains 58 month ends from February 2022 to November 2026 for each September panel and their union. Each rolling window spans 92 days. The program joins windows when one closes on the other's opening boundary. For these pairs, post-collection means the first opening boundary falls on or after September 29 of the collection year, using 2025 for the union. Some retrospective windows apply a later file to earlier information. Windows and pairs overlap, so the 33 pairs do not represent independent trials.

### strata.csv

The source was the range analysis table of stratum counts for the selected 180/93-day comparison. Each eligible ID contributes once per panel and mode. The `single` mode retains IDs with one installed target name. The `all_name_sets` mode groups by the entire set of installed target names and retains all eligible IDs. The modes overlap.

The two periods have eligible counts `n1`, `n2` and matched counts `h1`, `h2`. All names were dropped. Strata with identical count patterns were collapsed within panel and mode. The multiplicity `frequency` must be applied to all sums. A zero eligible count marks absence in that period.

For a shared stratum, let `N1` and `N2` be the totals across shared strata, including multiplicities. Its weight is `(n1/N1 + n2/N2)/2`. Each standardized percentage is 100 times the sum of `frequency × weight × h/n` across shared strata. The change at these weights is the shared within-stratum component. The mix component uses the mean of the two stratum rates times the change in the stratum share. A separate decomposition uses full-period denominators and adds the net contribution of strata observed in only one period.

### positions.csv and editions.csv

Both tables use the selected 180/93-day windows, labeled by closing date. They summarize the original range classifications and first-edition comparison.

- `positions.csv` covers active named IDs without a closing match. A coordinate is a distinct advisory, installed name and version combination across the panel. `below` and `above` lie outside the affected ranges and explicit points, `gap` lies between affected portions, and `point_list_absent` is absent from an explicit list with no intervals. `mixed` marks multiple classifications for one ID and `unknown` marks unclassified observations. These six fields partition each row. For September 2025 coordinates, `dated_below` counts below-bound observations with a publication date for the earliest boundary version. The last two columns count dates after September 30, 2025 and after the interval opening date, respectively. Blank cells mean this diagnostic was omitted for that unit or panel.
- `editions.csv` counts distinct IDs naming an installed package (`entry_named`, `close_named`) and IDs matched by either scanner (`entry_native_hits`, `close_native_hits`). The four remaining fields count IDs eligible or matched in only one edition. The entry catalogue combines first qualifying editions that may never have coexisted. Trivy excluded one early first-edition record after an import failure. Its target was absent from both panels. OSV-Scanner read the full entry set.

### audit.csv

The source was each engine's full monthly audit. One row aggregates a panel across a pair of successive month ends. The program sums the 57 intervals per panel and engine. A comparison is one file observed at both endpoints. Post-collection comparisons open on or after September 30 of the panel year. The other group includes intervals crossing collection. The outcome categories below can overlap.

| Fields | Counting rule |
| --- | --- |
| `comparisons`, `id_set_changed`, `count_unchanged` | All comparisons, those with different ID sets and those with equal ID counts |
| `count_unchanged_ids_changed`, `both_counts_unchanged_ids_changed` | Different ID sets with the same ID count, then additionally the same number of flagged names |
| `gains_and_losses`, `gain_with_endpoint_withdrawal` | Both a gain and loss, then a gain accompanied by a loss with an explicit withdrawal at close |
| `gained_id_events`, `lost_id_events`, `withdrawn_loss_events` | File-ID events gained, lost or lost with explicit withdrawal |
| `id_count_up_name_count_down` | More IDs and fewer flagged package names |
| `gained_id_on_preflagged_name`, `gained_id_events_on_preflagged_names` | Comparisons with at least one gained ID on an already flagged name, then the number of such file-ID gains |
| `multiversion_continuing_name_changed` | A name flagged at both dates has multiple matched versions across the dates and different ID-version sets |
| `same_id_set_different_coordinates`, `same_names_id_set_changed` | Same IDs but different ID-name-version sets, or the same flagged names but different IDs |
| `coordinates_changed` | Different ID-name-version sets |

### stocks.csv

The calendar scope analysis counted distinct file-ID pairs on December 31, 2025 (`opening`) and June 29, 2026 (`closing`). The `all` scope includes every pair. `high_critical` and `severity_unclassified` use the study's fixed severity labels. `nonexclusive_dev` retains pairs with at least one coordinate not exclusively marked for development, including unmapped metadata. `high_critical_nonexclusive_dev` applies both restrictions. Three scopes partition all pairs by at least one resolved root-direct location, exclusively mapped transitive locations, or indeterminate status. The script checks this partition at both dates.

### prior.csv

The opening-date analysis selected 31 subsequently matched IDs with an earlier public notice by June 29, 2026. The 193-file September panel yielded 673 file-ID pairs for those IDs at the September 30 close. The four rows form separate two-by-two tables for advisories and pairs. A flag of 1 means an eligible version field covered at least one observed matching coordinate for that unit. For an advisory, one supported file suffices.

`pinned` uses CVE Numbering Authority fields in the final CVE List snapshot before June 30 UTC. `repository` uses weaker evidence from repository advisory fields with publication and last-update timestamps by the cutoff and no withdrawal. Overlap is counted once in the union. Pinned evidence supported 163/673 pairs. Including repository evidence raised support to 230/673 pairs across 21/31 advisories. Missing affirmative evidence does not establish that a notice or affected version was absent.

## Scope of reproduction

These files reproduce arithmetic and cross-check totals from the study's grouped observations. They omit source lockfiles, repository and advisory identifiers, inventories of dependency names and versions, advisory texts, scanner binaries and per-file matches. They cannot reconstruct sample selection, rerun historical scans, verify individual version decisions, recover project-level distributions or repeat resampling that needs file or cluster membership. Two separate plotting scripts recreate the data figures from aggregate observations. Matching describes scanner output for frozen files and historical catalogues. It establishes neither deployment nor exploitability, and the contrasts do not estimate causal effects.


## Additional experiments and article figures

The supplementary group tables are exported from the original experiments. The standard-library tests above read the seven core CSVs. The following ten files retain additional measurements. In these exports, `2023Q4`, `2024Q4` and `2025Q4` denote the three September inventory panels, `all` denotes their union and `validation` or `febmay` denotes the separate February/May sample.

| File | Interpretation |
| --- | --- |
| characteristics.csv | Sample sizes, duplicate digests, lockfile formats, counts of names, version coordinates and dependency-scope quartiles |
| reported-intervals.csv | Selected windows with both entry-name and active-name denominators. M includes inactive targets. MA counts only active targets. |
| file-distributions.csv | Quartiles across individual files, with a separate count of defined measurements |
| subsets.csv | Fixed-size samples without replacement. A single draw denotes the complete panel. |
| project-resample.csv | Quantiles of the paired file bootstrap, with 10,000 draws per panel |
| cluster-resampling.csv | Package and publication-day group bootstrap summaries. Changes are in percentage points. |
| ecosystems.csv | Catalogue entries and stocks for npm, Go, PyPI and Maven. There are no scanner outcomes for the other ecosystems. |
| crossed.csv | Paired scanner stocks and ratios for three fixed samples crossed with three 180-day periods |
| monthly-admissions.csv | Monthly first admissions, matched and unmatched counts for the pooled sample, and counts for the named openclaw category in Fig. 3 |
| file-stocks.csv | Monthly totals of project–advisory pairs by inventory for OSV-Scanner |

The reported interval summaries describe archived resampling experiments. They do not contain the membership matrices needed to rerun the resampling. The monthly series use the actual UTC month ends. The 180-day cutoffs may differ by one or two days from a month end.

To plot Figures 2 and 3, install Matplotlib 3.7.5 with NumPy 1.24.4 in a compatible Python environment, then run the following from this directory. The Python scripts use the original plotting logic with portable aggregate inputs and local fonts. Liberation Serif is preferred, with DejaVu Serif as a fallback. Fonts and PDF metadata can affect layout and binary hashes. Figure 1 is the study-design schematic and is not generated by this code.

```sh
python3 figure2.py
python3 figure3.py
```

Outputs are written to `figures/`. Figure 2 derives the three ratios from rolling counts in `reach.csv`. Figure 3 uses `monthly-admissions.csv` and differences of consecutive totals in `file-stocks.csv`. OpenAI Codex assisted with analysis and plotting code.

## Source acknowledgement and redistribution boundaries

- GitHub, [GitHub Advisory Database](https://github.com/github/advisory-database), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The underlying reviewed records were filtered by date and ecosystem and transformed into counts and scanner-match aggregates. The closing 30 November 2026 Git tree was selected at commit `83a1ca29507ef72e55ee5737b30ee5e177e02229`. No endorsement by GitHub is implied.
- [GH Archive](https://www.gharchive.org/) supplied the public event sampling frame. Individual repository files, raw event rows, account identifiers and original lockfiles are excluded.
- [CVE Program](https://www.cve.org/), [NVD](https://nvd.nist.gov/), GitHub repository advisories and [npm](https://www.npmjs.com/) provided historical context. This release contains grouped observations only, without CVE record text, upstream advisories or registry payloads.
- Tools used for the original measurements were [OSV-Scanner](https://github.com/google/osv-scanner) and [Trivy](https://github.com/aquasecurity/trivy). Neither the tools nor their databases are distributed here.

The upstream licenses apply to their respective materials. No blanket license is granted over third-party works. Preserve the source acknowledgements when citing this release. For a stable reference, use the commit-specific URL and record the SHA-256 digest of the data files. `SHA256SUMS` covers all distributed files except itself.
