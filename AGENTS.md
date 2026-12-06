# LoRaFlex — agent instructions

Read this file before working on the project. Read the relevant documents in `docs/` before changing hardware, firmware or manufacturing outputs.

## Mission and priorities

Build a reusable, affordable, modular bidirectional LoRa controller, initially for a water pump. Identical PCBs serve both ends; firmware, jumpers and optional population define the role. Prioritize safety and electrical reliability, then versatility, manual assembly and repair, then total cost. Size is a secondary constraint; avoid congestion and unnecessary complexity.

## Rules

- Respect the user's requested scope. Review-only tasks must not modify files. Do not silently redesign hardware or change established requirements. Explain trade-offs and obtain approval for material departures.
- Treat the CAD, BOM, pin map and firmware as implementation evidence, not authoritative component specifications. Independently verify manufacturer pinouts, ratings and package geometry. Never infer a breakout socket from the bare radio datasheet.
- Keep the PCB low-voltage only. Never route mains or motor current through it. Preserve the independent external pump interlock, fail-OFF behaviour and no automatic restart requirements in `docs/PUMP_SAFETY.md`.
- Use C3 Super Mini only; prefer replaceable header/socket-mounted modules, THT parts, inexpensive locally available components and optional population. Mandatory power LED must support a sleep-friendly mode.
- Prefer passive remapping jumpers and external peripheral modules to dedicated onboard circuitry. Do not add features solely because they are possible.
- Keep schematic, PCB, custom libraries, pin map, BOM, silkscreen, jumpers, firmware and documentation synchronized. Preserve UUIDs and unrelated routing unless a justified change requires otherwise.
- Do not disable ERC/DRC checks, hide violations or waive meaningful warnings to achieve a passing result. Document any justified rule changes, including their physical effect.
- Never claim a test was run or hardware verified when it was not. Distinguish reference tests, implementation tests, simulation, bench measurements and actual installation tests.
- Do not release fabrication data until the release gates in `docs/VALIDATION.md` and `docs/MANUFACTURING.md` are satisfied. Never reuse stale Gerbers.
- Use stable project filenames (`LoRaFlex.*`) and archive names. Do not embed project version numbers, release identifiers or redundant revision metadata in living documentation. Git commits and tags provide version history. Retain hardware revision identifiers on the PCB silkscreen and in the schematic revision field for physical identification. Historical decision records and release-specific validation reports may identify revisions when necessary. Keep living documentation applicable to the current checkout; avoid historical test counts, temporary status and duplicated implementation data where a canonical source exists. Do not commit temporary reports or KiCad caches. Do not commit, tag or push unless requested.

## Change history

- Git is the authoritative development history. Do not turn the README or living documentation into a changelog.
- Maintain `CHANGELOG.md` for significant release-level changes affecting hardware compatibility, assembly, firmware/protocol compatibility, safety or operation. Record meaningful changes under Unreleased and group them by release when applicable; do not reconstruct pre-Git history. Routine formatting, refactoring and test runs do not belong there.
- Preserve lasting engineering rationale in `docs/DECISIONS.md`; record test evidence in separate release-specific reports. Update operational guidance when the implementation changes.

## Workflow

1. Inspect the current repository and Git status; preserve user changes.
2. Identify applicable requirements, assumptions and open issues. Read current CAD and code instead of relying on historical descriptions.
3. Make the smallest coherent change that meets the request; keep related files synchronized.
4. Run relevant host tests and `./validate_kicad.sh`; inspect reports. Refill copper when required. If tools are unavailable, state the blocker and do not claim native validation.
5. Report changes, evidence, remaining risks and any decisions made without explicit guidance. Update the decision log when architecture changes and the changelog when release-level behaviour or compatibility changes.

## Documentation map

- [Requirements](docs/REQUIREMENTS.md): product scope and priorities.
- [Architecture](docs/ARCHITECTURE.md): system boundaries and population profiles.
- [Hardware](docs/HARDWARE.md): current reference design and electrical review rules.
- [Firmware](docs/FIRMWARE.md): interfaces, protocol, low power and tests.
- [Pump safety](docs/PUMP_SAFETY.md): mandatory application behaviour and interlock.
- [Validation](docs/VALIDATION.md): evidence and release gates.
- [Manufacturing](docs/MANUFACTURING.md): fabrication and hand assembly.
- [Decisions](docs/DECISIONS.md): decisions, rationale and open issues.

The user's latest explicit requirements override historical documents. Resolve contradictions explicitly; do not silently promote a proposal into a requirement. Verify implementation details against the current checkout and keep the README consistent with it.
