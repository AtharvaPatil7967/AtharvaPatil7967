# Contribution calendar feasibility

Design only. No credentials, collection job, renderer or workflow are part of Phase 1.

1. After approval, use Python and GitHub GraphQL with minimal read access. Request public calendar weeks for the profile through contributionsCollection.contributionCalendar. Read date, weekday, contributionCount, contributionLevel and color from each day. Check the returned range and completeness. Exclude unknown and future dates from routing. Never infer zero from an API error or include private repository metadata.
2. Render static cells first. Map GitHub levels to corresponding theme colors and retain the returned intensity for each date. Reveal columns from left to right using a temporary mask, then pause with the complete grid visible. Leave the base layer fully visible if motion is unsupported.
3. Build a graph of confirmed zero days with orthogonal edges only. Choose a closed path long enough for the snake, including its tail. Offset segments along that path using contribution shades. Constrain segment bounds to the empty corridor and avoid diagonal shortcuts at turns. Loop the overlay alone with equal timing across the seam. Never recolor, cover or remove a contribution.
4. Continuous motion is conditional. A dense calendar can lack a usable cycle. Try a shorter snake, then a single point moving back and forth on an empty edge. With no edge, display a static grid. A disconnected region cannot be reached by crossing occupied cells.
5. Generate self-contained dark and light SVGs. Use picture sources and a static fallback for reduced motion. Verify actual GitHub rendering and caching before release. Browser support alone cannot establish behavior through GitHub's image proxy.
6. Test partial weeks, leap dates, uniform intensities, full and disconnected grids, segment collisions, seam continuity and the final settled image. Preserve the last valid output on retrieval failure. Review a local render before considering any scheduled updates or write access.

## References

- [Octokit copy of the GitHub GraphQL schema](https://github.com/octokit/graphql-schema/blob/master/schema.graphql) — ContributionCalendarDay and ContributionCalendarWeek.
- [GitHub theme-aware pictures](https://docs.github.com/en/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github/quickstart-for-writing-on-github) — selecting sources for each theme.
- [MDN SVG animation](https://developer.mozilla.org/en-US/docs/Web/SVG/Reference/Element/animate) — timing and accessibility considerations.
