# Phase 2 · Contribution calendar

**Ready for local review.** The original Phase 1 branch now includes a generated calendar in the first README section. The four SVGs are a snapshot. No automatic refresh, deployment, merge, profile change or Phase 3 work was performed.

## Data and privacy

On 28 December 2026, the authenticated GitHub CLI queried GitHub GraphQL for AtharvaPatil7967. The query reads only the contribution collection boundaries, calendar palette, months, weeks and day fields. No repository lists, private metadata or token values are stored. A separate unauthenticated request to the [public calendar](https://github.com/users/AtharvaPatil7967/contributions) checked the output against public activity.

| Snapshot | Value |
| --- | --- |
| First and last dates, inclusive | 28 December 2025 – 28 December 2026 |
| Calendar | 366 days across 53 weeks, Sunday first |
| Last week | Sunday and Monday only |
| Contributions | 446 in both views |
| Active / empty dates | 55 / 311 |
| Days by level, 0 through 4 | 311, 29, 18, 6, 2 |

**Two daily counts differ.** GraphQL and the public tooltips disagree on 19 and 20 September 2026. An explicit UTC query also showed a discrepancy. The cause is unconfirmed. The date set, zero status of every day, all intensity levels and summed counts agree. GraphQL records stay unchanged in memory. No per-day counts are written to files. Resolve the discrepancy before adding any daily numerical breakdown. A mismatch in anything displayed or used for navigation prevents regeneration. The public HTML check depends on GitHub's table and tooltip markup and fails closed if it cannot read them.

Light cells use the actual GraphQL color for each level, including the neutral #ebedf0. GitHub returns a single palette, so dark cells use the same level indices with the default contribution tokens from [GitHub's dark stylesheet](https://github.githubassets.com/assets/dark-501a487bcb1eb636.css) captured during review. No custom thresholds are applied. The short opening December shares label space with January, so January takes priority. Narrow screens show alternating month names.

## Local preview

Open **phase2-preview.html** in the parent workspace for both live SVGs and six captured frames. **phase2-profile.html** shows the local README approximation. The PNGs named phase2-dark-* and phase2-light-* are local review evidence. These files stay outside Git and the Phase 1 previews remain intact.

| Time | Visible result |
| --- | --- |
| 0–0.28 s | Labels, total, legend and faint valid-day cells |
| 0.28–3.26 s | Column delays spread over 2.55 s with 430 ms eased scale and opacity transitions |
| 3.26–3.85 s | Completed grid, no moving overlay |
| 3.85–4.25 s | Snake fades in |
| Thereafter | 34.385 s repeating route, no further grid animation |

The browser uses a CSS motion path inside a self-contained SVG. A bright or deep green head, two eyes and ten tapered body segments share one trajectory. A high-contrast outline keeps the body visible as its fill follows nearby occupied cells by Manhattan distance. The base grid remains separate. No SVG scripts, tracking, remote resources or font downloads are needed.

## Route and verification

The graph contains exactly the dates with zero counts. Edges join orthogonal neighbors only. Twelve deterministic DFS traversal orders examine back edges in all components. The longest simple cycle found visits **162 distinct empty dates**. This is a heuristic, with no claim of a globally longest circuit. The snake stays on one circuit. It cannot visit disconnected components continuously.

Rounded turns use control points confined to four units of the empty cell center. The pitch is 18 units. Corners are rounded inside the turn cell before entering the next orthogonal edge. The maximum segment radius is seven units. On a forest, two BFS sweeps per tree find a longest corridor. The creature fades at the endpoint and reappears at the beginning after the tail clears. Isolated empty cells and full calendars produce no snake.

Chrome 159.0.8154.108 sampled each segment's SVG transform at 1,801 instants over one full loop per theme, including both endpoints. All 39,622 segment samples landed on valid zero dates. The measured minimum clearance from occupied cell bounding boxes after subtracting a seven-unit radius was 3.5 viewBox units. The maximum distance between consecutive segment centers was 6.16 units. All segment centers returned to their starting coordinates with zero measured seam error.

The README picture selected the expected source in all 12 combinations of 320, 390 and 960 CSS pixels, dark and light appearance, and normal and reduced motion. Embedded images changed between captures after the reveal. With reduced motion, both animated files also showed 366 cells, zero animations and a hidden snake when opened directly. Both static files contain no keyframes. The animation needs CSS motion path support. Unsupported browsers retain the grid. No GIF is required for the tested browser. GitHub's production rendering, proxy behavior and other browsers remain unverified.

## Validation and cost

Run from the repository root with Python 3.11 and an authenticated GitHub CLI. No additional Python packages are required.

```shell
python -m unittest discover -s tests
python -m scripts.generate_contribution_svg
```

The first command runs offline. The second contacts GitHub and replaces the four files after validation. A fresh fetch reproduced all four local SVGs. The query uses GitHub CLI authentication and inherits supported token environment variables. Do not include tokens on the command line.

All 17 tests passed. Coverage includes empty and occupied grids, sparse and dense histories, islands, a singleton, thin corridors, all 512 masks of a 3×3 grid, leap day, partial weeks, a 54-column year, malformed and missing records, boundary errors, API outages, rate limits, public visibility, immutable counts, both palettes, XML validity, animation timing and static fallbacks. Synthetic records exist only in isolated tests.

| File under assets/contributions | UTF-8 bytes at generation |
| --- | ---: |
| contribution-dark.svg | 61,694 |
| contribution-light.svg | 61,694 |
| contribution-static-dark.svg | 34,492 |
| contribution-static-light.svg | 34,492 |

One local run measured 1.371 s for collection and verification, 25.5 ms for route selection and 15.7 ms to render, parse and write all four assets. These are single-run timings. Browser sampling verifies geometry, not frame rate.

## Change scope and handoff

Branch **dev/ai-command-center-phase-1** continues from 36f86bf. Only the README calendar placeholder changed in existing files. Added four Python modules, six test and fixture files, four SVGs, this report and Python cache exclusions. The avatar, original banner, previous placeholders, Phase 1 documentation, project content and analytics section are unchanged.

Phase 3 can proceed after review and explicit approval. Keep the two-date discrepancy in mind if Phase 3 needs numerical daily analytics. No live GitHub behavior has been certified and no workflow runs automatically.
