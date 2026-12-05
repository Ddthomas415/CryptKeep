# R3: single BTC breakout paper account, offline delta only

Bot relation: BOT_RULES. Host and runtime configuration not inspected. Do not stage, arm or start this bundle. R2 is preserved separately.

Changes: bind release paths, types and executable flags before and after copying; enforce canonical installed permissions; check rollback intent/receipt pairs and stage handoff inventory; report ambiguous timer-arm residuals without issuing a stop by name. Offline tests exercise these guards. They do not establish effective polkit permissions or systemd behavior. Run `python3 -B -m unittest discover` for the self-check, and `shasum -a 256 -c SHA256SUMS` for file integrity.

The frozen cutoff command and proof are unchanged. A stopped service and even a completed job are not proof that this cutoff originated that stop. The proof therefore cannot return a positive operational verdict. Do not substitute a timer timestamp or job ID alone. A proposed next investigation is invocation-scoped diagnostics on a disposable systemd fixture, including a concurrent, already queued stop. No unit modification or host test is approved by this document.

What do I know that could change the owner's decision that I have not yet said? Starting the account today would not establish the missing causal evidence, even if the processes stopped on time.
