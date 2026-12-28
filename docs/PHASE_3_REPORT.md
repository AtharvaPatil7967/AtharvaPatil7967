# Phase 3 · GitHub intelligence dashboard

**Local review snapshot** · Retrieved 28 December 2026 at 18:34:55 UTC (29 December at 00:04:55 in Pune). The inclusive public calendar runs from **28 December 2025 through 28 December 2026**. These 366 dates match the approved Phase 2 animation.

## Why the September counts differ

The [anonymous GitHub calendar](https://github.com/users/AtharvaPatil7967/contributions) is authoritative for every activity calculation. It shows what visitors can see. The generator reads its dated cells and contribution tooltips, checks for missing or duplicate dates, then queries authenticated GraphQL for exactly that date range. The profile can include anonymized private activity if GitHub exposes it publicly. No attempt was made to identify it.

| Date | Public calendar | GraphQL calendar | GraphQL components |
| --- | ---: | ---: | --- |
| 19 Sep 2026 | 11 | 10 | 10 commits |
| 20 Sep 2026 | 29 | 30 | 29 commits and one repository creation |
| Combined | 40 | 40 | 39 commits and one creation |

The [RoutineOS repository](https://github.com/AtharvaPatil7967/RoutineOS) was created at **2026-09-19 18:54:56 UTC**, which is **2026-09-20 00:24:56 IST**. Its GraphQL repository contribution has that same timestamp. Separate one-day queries put the creation on the 20th. A two-day query with an explicit UTC header still returned 10 and 30. The public figures match assigning the creation to its UTC date. This explains the shift numerically. GitHub's internal bucketing rule was not independently confirmed.

The remaining 364 daily counts agree. The full total and every active/inactive classification agree. The peak **count** differs, so the README names both figures and the dashboard uses the public peak. Both sources identify the same peak date. The shift stays inside September and outside the last 30 days. Weekday bars count active dates, so the shift has no effect on them. There is no averaging or mixing of sources.

At capture, the authenticated default window already included 29 December in India. The anonymous view still ended on 28 December. The generator takes public boundaries first and explicitly requests those dates from GraphQL. It rejects differences in date coverage, total or active status, and reports daily discrepancies separately. The Phase 2 GraphQL records and SVGs remain unchanged.

## Activity metrics

| Metric | Result | Definition |
| --- | ---: | --- |
| Contributions | 446 | Sum of public daily counts in this period |
| Active days | 55 | Count greater than zero |
| Inactive days | 311 | Count equal to zero |
| Active share | 15.03% | 55 divided by 366, shown to one decimal in the ring |
| Current streak | 2 days | 27–28 December 2026 |
| Longest streak in period | 11 days | 18–28 September 2026 |
| Peak | 29 | 20 September 2026, public calendar |
| Per calendar day | 1.22 | 446 divided by 366 |
| Per active day | 8.11 | 446 divided by 55 |

A streak uses consecutive active dates in the window. An active final day counts immediately. An incomplete zero final day matching the retrieval date in UTC does not break yesterday's run. A completed zero day resets it. Averages and activity share include all returned dates, even a partial final day. This snapshot includes a still-open UTC date. Tied peaks use the earliest date. Zero activity produces zero averages and no peak date.

- **Monthly contributions** · December 2025 (partial) through June 2026 each had zero. July had 9, August 0, September 222, October 162, November 30 and December through the 28th had 23. September was strongest. Bars use a zero baseline.
- **Last 30 calendar days** · 29 November through 28 December 2026 inclusive. December 14, 27 and 28 had 8, 6 and 9 respectively, totaling 23. All other dates were zero. Hollow points mark zeros and straight segments connect daily readings.
- **Weekday consistency** · Monday through Sunday had 11, 8, 6, 9, 5, 8 and 8 active dates. Monday led by raw active-day count. The bars do not normalize by weekday frequency. The separate weekly calculation groups contributions into Monday–Sunday weeks and retains partial endpoints.

## Repository and authorship scope

At retrieval, the account owned **9 public repositories** with **0 stars** and **0 forks received** in total. These are sums of current repository counters across all public repositories owned by this account. Authenticated GraphQL search returned **3 publicly authored pull requests** and **0 publicly authored issues** across GitHub, with no date or state filter. Anonymous REST search independently agreed. These are searchable public records at capture, excluding private and deleted items. They are separate from annual contributions and do not measure merged PRs.

Repository and language connections follow end cursors until completion and validate page counts, duplicate IDs and total bytes. Issue and PR queries request aggregate counts directly. The collector uses the existing GitHub CLI credential, requests no token output and suppresses raw errors. Authentication, connectivity, quota or validation errors stop the build before writes. Retry after the applicable rate limit resets.

## Source-code byte distribution

The denominator is **1,558,905 bytes** reported by GitHub across **7 repositories**. Each repository contributes its reported bytes, with no adjustment for author, productivity, proficiency or lines of code.

| Language | Bytes | Share |
| --- | ---: | ---: |
| Jupyter Notebook | 673,794 | 43.22% |
| TypeScript | 614,046 | 39.39% |
| Python | 94,254 | 6.05% |
| HTML | 71,642 | 4.60% |
| C++ | 68,510 | 4.39% |
| Other | 36,659 | 2.35% |

Eligible repositories are public, owned, non-fork, non-mirror, non-archived and not marked as templates. The profile repository is explicitly excluded. The github-badges repository had no language bytes. Repositories created from templates or containing generated scaffolding are included if otherwise eligible. The engine accepts GitHub's language classifications without guessing generated code from names or inspecting private files. Notebook bytes can include substantial non-code content.

The seven contributors were Inventory-Management-System, Commodity-Price-Forecasting, Krishi-Mitra-AI, ECommerce-Customer-Analytics, cracking-the-daily, RoutineOS and atharva-portfolio. The five largest languages above or equal to 1% are shown individually. Other combines JavaScript, CSS, PowerShell, Batchfile and VBScript. Percentages use unrounded byte shares for geometry.

## Review and measurements

Open **phase3-profile.html** one folder above the clone for the local README approximation. The phase3-dark-860.png and phase3-light-860.png previews show every chart. The 390 and 320 variants show the compact layout. Preview files are outside the repository. Standalone SVG links follow. Dark and light byte sizes match.

| Panel | Desktop bytes per theme | Mobile bytes per theme |
| --- | ---: | ---: |
| Statistics · [dark](../assets/statistics/statistics-dark.svg) / [light](../assets/statistics/statistics-light.svg) | 5,781 | 5,745 |
| Monthly · [dark](../assets/statistics/monthly-activity-dark.svg) / [light](../assets/statistics/monthly-activity-light.svg) | 5,657 | 5,428 |
| Recent · [dark](../assets/statistics/recent-activity-dark.svg) / [light](../assets/statistics/recent-activity-light.svg) | 6,832 | 6,723 |
| Languages · [dark](../assets/statistics/languages-dark.svg) / [light](../assets/statistics/languages-light.svg) | 3,479 | 3,480 |
| Consistency · [dark](../assets/statistics/consistency-dark.svg) / [light](../assets/statistics/consistency-light.svg) | 4,239 | 4,150 |
| Selected set | 25,988 | 25,526 |

The extra phone versions use a 500-unit canvas at viewport widths up to 560 CSS pixels. Metrics move to two columns, the language legend stacks and weekday bars move below the ring. Every asset is static, contains a title and description, and has no external dependency. The existing snake retains its separate reduced-motion behavior.

One collection took 2.734 seconds and rendering, XML checking and writing 20 SVGs from that same snapshot took 0.033 seconds. Times are local observations. Chrome selected the intended sources with all 13 README images loaded and no horizontal overflow at 320, 390 and 860 CSS pixels in both themes. A text bounding-box check found no overlapping labels. Rechecking the Phase 2 animation at 1,801 instants per theme showed 162 visited empty cells, no occupied crossings and zero loop seam displacement.

**34 offline tests passed**, including 17 prior tests. New tests cover zero activity, streaks and grace days, ties, large numbers, leap and year boundaries, conflicting records, incomplete connections, pagination, visibility, authentication failures, quota errors, byte aggregation, chart data, accessibility metadata and SVG safety.

## Local maintenance and readiness

From the repository root with Python 3.11 and an authenticated GitHub CLI, run the following commands for offline tests and a manual refresh, respectively.

```shell
python -m unittest discover -s tests
python -m scripts.generate_statistics_svg
```

The generator writes only dashboard SVGs. On future refreshes review dates, daily differences, README text, image alternatives and this report against the new snapshot before publishing. The public calendar parser depends on GitHub's English HTML structure. The production GitHub renderer and its image cache have not been tested.

Branch `dev/ai-command-center-phase-1` continues from `34adc37`. The analytics block in README.md is the only edit to existing files. New files comprise four Python modules, four test modules, 20 SVGs and this report. No scheduled jobs, avatar edits, calendar edits, merges, pushes or public changes were made. Phase 4 is ready for user review and separate approval.
