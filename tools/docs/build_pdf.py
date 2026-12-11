# © 2026 The MITRE Corporation. All Rights Reserved.

"""Build one PDF from the existing Quarto website pages, in sidebar order."""

import argparse
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

import yaml


ROOT = Path(__file__).resolve().parents[2]


def build(output: Path) -> None:
    site = yaml.safe_load((ROOT / "_quarto.yml").read_text())
    with tempfile.TemporaryDirectory(prefix="cpsa-docs-pdf-") as temporary:
        project = Path(temporary)
        pages = []

        def chapters(items):
            result = []
            for item in items:
                if "href" in item:
                    source = Path(item["href"])
                    destination = Path("index.qmd") if source == Path("README.md") else source
                    pages.append((source, destination))
                    result.append(destination.as_posix())
                elif "section" in item:
                    result.extend(chapters(item["contents"]))
            return result

        contents = chapters(site["website"]["sidebar"]["contents"])
        for source, destination in pages:
            target = project / destination
            target.parent.mkdir(parents=True, exist_ok=True)
            text = (ROOT / source).read_text()
            text = re.sub(r"\A---\n.*?\n---\n", "", text, count=1, flags=re.S)
            if destination == Path("index.qmd"):
                text = re.sub(r"^# .*$", "# Overview {.unnumbered}", text, count=1, flags=re.M)
            # Links to chapters are resolved by Quarto; root links now target index.qmd.
            def root_link(match):
                target = match.group(1)
                name, separator, fragment = target.partition("#")
                if "://" not in name and name and (ROOT / source.parent / name).resolve() == ROOT / "README.md":
                    target = name[:-len("README.md")] + "index.qmd" + (separator + fragment if separator else "")
                return "](" + target + ")"

            text = re.sub(r"\]\(([^)]+)\)", root_link, text)
            target.write_text(text)

        # Preserve the relative locations of the website's figures and bibliography.
        for source in (ROOT / "docs").rglob("*"):
            if source.is_file() and source.suffix.lower() in {".png", ".jpg", ".jpeg", ".svg", ".bib"}:
                target = project / source.relative_to(ROOT)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, target)

        configuration = {
            "project": {"type": "book", "output-dir": "_book"},
            "book": {
                "title": "CPSA Assistant Documentation",
                "subtitle": "©2026 The MITRE Corporation. All Rights Reserved. Approved for Public release. Distribution unlimited. Case 26-2464.",
                "output-file": "cpsa-assistant-documentation",
                "chapters": contents,
            },
            "bibliography": "docs/ai_techniques/references.bib",
            "filters": ["wrap-inline-code.lua"],
            "execute": {"enabled": False},
            "format": {"pdf": {
                "documentclass": "scrreprt",
                "papersize": "letter",
                "fontsize": "10pt",
                "geometry": ["margin=0.75in"],
                "pdf-engine": "xelatex",
                "mainfont": "lmroman10-regular.otf",
                "mainfontoptions": ["BoldFont=lmroman10-bold.otf", "ItalicFont=lmroman10-italic.otf", "BoldItalicFont=lmroman10-bolditalic.otf"],
                "sansfont": "lmsans10-regular.otf",
                "sansfontoptions": ["BoldFont=lmsans10-bold.otf", "ItalicFont=lmsans10-oblique.otf", "BoldItalicFont=lmsans10-boldoblique.otf"],
                "monofont": "Menlo" if sys.platform == "darwin" else "DejaVu Sans Mono",
                "toc": True,
                "toc-depth": 2,
                "colorlinks": True,
                "keep-tex": True,
                "latex-auto-install": False,
                "include-in-header": {"text": r"""
\usepackage{fvextra}
\usepackage{etoolbox}
\AtBeginEnvironment{longtable}{\footnotesize}
\AtBeginDocument{\RecustomVerbatimEnvironment{Highlighting}{Verbatim}{commandchars=\\\{\},breaklines=true,breakanywhere=true,fontsize=\scriptsize}}
\setlength{\emergencystretch}{3em}
"""},
            }},
        }
        (project / "wrap-inline-code.lua").write_text(r'''
function Code(element)
  if FORMAT:match("latex") then
    local text = pandoc.write(pandoc.Pandoc({pandoc.Para({element})}), "latex"):gsub("\n+$", "")
    for _, separator in ipairs({",", "=", "/", "-"}) do
      text = text:gsub(separator, separator .. "\\allowbreak{}")
    end
    text = text:gsub("\\_", "\\_\\allowbreak{}")
    return pandoc.RawInline("latex", text)
  end
end
''')
        (project / "_quarto.yml").write_text(yaml.safe_dump(configuration, sort_keys=False))
        subprocess.run(["quarto", "render", "--profile", "docs", "--to", "pdf"], cwd=project, check=True)
        output.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(project / "_book/cpsa-assistant-documentation.pdf", output)
        print(f"Created {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "output/pdf/cpsa-assistant-documentation.pdf")
    build(parser.parse_args().output.resolve())
