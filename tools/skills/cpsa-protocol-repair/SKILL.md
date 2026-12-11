---
name: cpsa-protocol-repair
description: Repair CPSA cryptographic protocols from a protocol, fixed security goal, and full or condensed CPSA analysis. Supports BASIC, expert full-protocol (EFP), and expert structured-suggestion (ESG) modes for non-agentic repair.
---


<!-- © 2026 The MITRE Corporation. All Rights Reserved. -->

# CPSA protocol repair

Use the selected repair prompt to propose a change to a CPSA protocol. Preserve
the original security goal when analyzing and evaluating the repair.

## Select the mode

Honor the user's choice of BASIC, EFP, or ESG. If the user has not selected a
mode, ask which one they want; BASIC and EFP accept the same inputs but provide
different amounts of repair guidance.

Read only the reference for the selected mode:

| Mode | Supplied analysis | Output | Reference |
| --- | --- | --- | --- |
| BASIC | Full CPSA analysis | Complete modified protocol | [basic.txt](references/basic.txt) |
| EFP | Full CPSA analysis | Complete modified protocol with expert repair guidance | [efp.txt](references/efp.txt) |
| ESG | Condensed message flow, differing variables, and unsatisfied conditions | Structured message modifications | [esg.txt](references/esg.txt) |

The references specify the input field markers, repair instructions, and output
format. Treat brace-delimited input placeholders as fields to populate with the
user's example. Keep the reference's output markers so the result can be used
by the corresponding evaluator.
