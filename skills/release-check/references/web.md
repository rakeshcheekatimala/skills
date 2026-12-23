# Web interface checks

Use project policies, route inventory, supported environments and baseline measurements. Record actual evidence for each area. Where a required policy or test is missing, identify the gap. Do not manufacture thresholds or treat a clean scanner result as a security guarantee.

| Area | Evidence to collect |
| --- | --- |
| Source and build | Confirm frozen dependencies, lint, type checks, unit and integration assertions, production build and startup. Check unexpected warnings and generated file drift. Verify no focused tests, zero-test passes or swallowed exit codes. |
| Security and privacy | Review dependency findings and lockfile changes. Inspect client output for exposed secrets without printing values. Check relevant response headers, cookie flags, input handling, output escaping, redirects, session expiry and authorization using controlled test accounts. Confirm consent, storage, third-party requests and deletion behavior. Use local fixtures for writes, payments and email. |
| End-to-end behavior | Inventory public, protected and error routes. Exercise every critical journey and each changed flow, including relevant empty, loading, failure, recovery, refresh, back and persistence states. Assert an observable result after each important interaction. Fail unexpected exceptions, hydration mismatches or failed requests. Account for intentional negative cases explicitly. |
| Compatibility and stability | Use the supported engines, normally Chromium, Firefox and WebKit. Check phone and desktop layouts, touch and keyboard, fast repeated actions, slow responses and navigation mid-load. Inspect layout shifts, scrolling, clipping and motion. Label emulation separately from hardware testing. |
| Accessibility | Run automated checks on representative templates and changed interactive states, including open overlays and errors. Check accessible names, heading order, labels, live updates, contrast, visible focus, tab order, keyboard escape and focus return. Test zoom at 200%, reduced motion, touch targets and relevant screen-reader paths. Report manual gaps explicitly. |
| SEO and content | Inspect initial HTML and responses for indexable pages. Check titles, descriptions, canonical URLs, language, status codes, internal links, sitemap, robots directives and structured data agreement with visible content. Check private routes stay private. Review changed claims and media provenance. Use intended production origin and indexing configuration when assessing staging overrides. |
| Performance | Compare route JS, CSS, images, fonts, request count and timing with budgets and the same baseline environment. Verify responsive sizes, explicit media dimensions, appropriate above-the-fold priority and deferred offscreen or optional assets. Check that new records do not pull an entire catalog into the initial payload. Verify optional media loads on demand and remains usable when unavailable. |
| Evidence | Require fresh test reports and applicable budget results. Include a compact tour when requested or required. Check timestamps, target build and expected frame list. Exclude secrets, account details, location data and production content from captures and traces. |

## Measure without paying for noise

- Run inexpensive route and bundle checks across the inventory. For expensive measurements include entry, busiest, heaviest and changed templates. Keep the full project-required set.
- Use the same build mode, browser, cache state, viewport, hardware and throttling as the baseline. Avoid running CPU-heavy suites during measurements. Track cold loads separately from warm navigation.
- Run a first sample for triage. Where a result is near a limit or noisy, use the project's repeat policy or three comparable samples and report the median and range. Preserve failures and original measurements. Do not keep rerunning to obtain a passing sample.
- Record LCP and CLS when available. For interactions, measure specific actions and label lab results. Distinguish them from real-user INP and field percentiles. Report unavailable field data separately.
- For new projects without budgets, propose initial limits from a representative measured baseline. Record units and scope, for example compressed JS per route in KiB and cold LCP in ms. Flag missing required budgets until agreed.
