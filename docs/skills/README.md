<!-- © 2026 The MITRE Corporation. All Rights Reserved. -->

# Portable prompt skill

The [cpsa-protocol-repair skill](../../tools/skills/cpsa-protocol-repair/SKILL.md) packages the
project's BASIC, EFP, and ESG repair prompts. The instructions below
describe how to export the skill and add it to ChatGPT.

## Choose a mode

| Mode | Input | Output |
| --- | --- | --- |
| BASIC | Protocol, original goal, full CPSA analysis | Modified full protocol. |
| EFP | Protocol, original goal, full CPSA analysis | Modified full protocol, following the expert-guided repair procedure. |
| ESG | Protocol, original goal, condensed CPSA analysis | Structured message modifications. |

## Export the configured prompts

Run from the project root after installing project dependencies:

```bash
uv run python -m tools.skills.export_prompt_skill
```

This refreshes `tools/skills/cpsa-protocol-repair/references/` from the `[prompts]` paths in
`config/prompts.toml`. Prompt contents are copied byte-for-byte. After editing prompts or
changing their configured paths, rerun the exporter before sharing the skill.
Edit `SKILL.md` to change the skill's routing instructions; edit the original
prompt files to change the prompt references.

To export directly to another location:

```bash
uv run python -m tools.skills.export_prompt_skill --output /path/to/cpsa-protocol-repair
```

## Add to ChatGPT

1. Run the export command above.
2. Compress the entire `tools/skills/cpsa-protocol-repair` folder into a ZIP file,
   including `SKILL.md` and the `references/` folder. On macOS, right-click the
   folder in Finder and choose **Compress**.
3. Open **Skills** in ChatGPT and add the ZIP file using the skill upload option.
4. Use the imported skill in a chat, specify BASIC, EFP, or ESG, and provide the
   protocol, original security goal, and analysis required by that mode.

For example:

```text
Use cpsa-protocol-repair in EFP mode to repair this protocol against the
original goal, using the supplied CPSA analysis.
```

After changing the prompts, export again, compress the refreshed folder, and
update the imported skill in ChatGPT.

## Use with another system

Take the exported bundle to your preferred model or assistant. If that system
supports skills, import the bundle using its instructions. Otherwise, supply
the selected BASIC, EFP, or ESG prompt from `references/` as instructions,
together with your protocol, original goal, and the analysis required by that
mode. Running this repository's evaluation pipeline is optional for using the
prompts. Validate proposed repairs with CPSA against the original goal.
The skill has not been tested with every other model or provider; portability
of the prompt files does not establish repair quality on a new model.

If you want to evaluate that model on the released datasets first, follow the
[model evaluation guide](../evaluation/README.md). It accepts an OpenAI or Claude
API key, Azure deployment, or OpenAI-compatible endpoint and computes reward
and score locally with CPSA.
