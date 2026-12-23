# Choose checks by deliverable

Start with the release contract. Select every relevant row, then add project-specific checks. These examples guide selection and never replace local requirements.

| Surface | Verify | Useful evidence |
| --- | --- | --- |
| Web UI | [Web checklist](web.md), critical flows and recovery | Browser matrix, accessibility report, route measurements, optional tour |
| API or service | Contracts, version compatibility, permissions, validation, timeouts, retries, idempotency and dependency failure | Contract and integration results, latency and error budgets |
| CLI or desktop utility | Install from the built artifact, help, streams, exit codes, paths with spaces, interrupted execution, permissions and supported platforms | Redacted transcript and platform results |
| Library or SDK | Clean install, public interface, types, compatibility with existing consumers, versioned packaging and examples | Consumer fixture results, API diff and package inventory |
| Mobile or native UI | Supported OS and device matrix, upgrades, offline transitions, permissions, resume, accessibility and responsiveness | Device results distinguishing emulators from hardware, optional captures |
| Embedded or firmware | Cross-compile for each board, check flash and RAM budgets, verify boot, update and recovery on authorized test hardware | Binary identity, size report, host tests and separate board results |
| Data or ML | Schema, missing or late inputs, reproducibility, partition boundaries, privacy, drift, leakage and quality against approved baselines | Aggregate metrics, fixture version and reproducible evaluation report |
| Infrastructure or database | Validate definitions, inspect a safe preview, destructive changes, privilege changes, migrations, compatibility and recovery in disposable fixtures | Redacted change plan, migration and restore evidence |
| Documentation or content | Build or render where applicable, examples, navigation, links, accuracy, accessibility, rights and sensitive information | Link report, runnable examples and editorial review |
| Other deliverable | Identify the consumer, expected output, supported targets and unacceptable failure. Exercise the actual artifact under representative and adverse conditions. | Acceptance checklist with observations or test results |

For every relevant surface review dependencies and provenance, handling of sensitive data, access controls, resource use and error behavior. Use repository baselines and comparable conditions. A missing required threshold needs clarification. Never invent a universal target.

**Example** A change to a shared schema can affect a service, an SDK and a data import. Check the producer, old and new consumers, and malformed imports. Use one shared fixture version. A CLI-only change needs no browser or GIF unless a local requirement calls for one.
