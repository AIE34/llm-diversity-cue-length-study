# Is It the Cue or the Length? Preregistered Evidence That Directive Framing, Not Semantics, Drives Prompt-Induced Diversity

Replication materials for Chenyan Zhang ([ORCID 0009-0006-4837-2817](https://orcid.org/0009-0006-4837-2817)), Shanghai University of Electric Power.

[OSF preregistration (protocol v2.2 and frozen configuration)](https://osf.io/j5bh7/). Access to the registration may be subject to its embargo. Tier A is the preregistered confirmatory panel; Tier B is a separate boundary panel, not a second confirmatory test. The supplementary analyses are exploratory.

A Zenodo preprint record has been prepared as a draft, with a reserved DOI: [10.5281/zenodo.25290770](https://doi.org/10.5281/zenodo.25290770). **The record is not yet published, so the DOI is not registered/resolvable and the preprint files are not publicly available from Zenodo.** This is not a public preprint citation until the record is published.

## What is in this GitHub snapshot?

- [Study 2 implementation](experiments/study2/): deterministic task definitions, exact enumeration, parsing and scoring, cue and arm definitions, model configuration, and provider transport without author-local credential paths.
- [Protocol guide](experiments/study2/PROTOCOL.md), [frozen task bank](experiments/study2/frozen_task_bank.csv), [selected Study 2 contrasts](experiments/study2/study2_results_excerpt.json), [Study 1 pilot excerpt](experiments/cue_study/pilot_complete/pilot_30_excerpt.json), and [checksums for complete frozen artifacts](FROZEN-ARTIFACTS.sha256).
- [Freeze verifier source](experiments/study2/freeze_study2.py) and [archive provenance record](experiments/study2/public_replica_sha256.json). The full verifier requires the complete archive and its additional source and data dependencies; only the task-bank verifier below is directly executable from this checkout.
- [Figure style guide](figures/study2/style_spec.md) and [archived figure provenance index](figures/study2/final/MANIFEST.md). These describe the archived artwork snapshot, not later manuscript layout revisions.

The published [supplementary information and reproduction materials release](https://github.com/AIE34/llm-diversity-cue-length-study/releases/tag/supplementary-v1) contains the supplementary PDF and audited replication ZIP. This GitHub snapshot is not the complete offline package. The full audited replication ZIP contains full P2/P3 analyses and tests, the frozen `summary.json` files and item-level CSVs, exploratory P6 analysis and summaries, the full Study 1 pilot data used in Fig. S2, and the full SVG, Python and MATLAB figure sources. The raw P2 (19.5 MB) and P3 (168.5 MB) API-response ledgers are not in GitHub or in that ZIP; they are maintained separately by the author. The OSF link is for the preregistration and frozen configuration, not a direct download for these datasets.

## Reproduce the GitHub task bank

From this repository's root with Python 3.13, no provider credentials or extra dependencies are needed:

```sh
python -B -m experiments.study2.verify_task_bank
```

## Verify the freeze and regenerate figures with the complete ZIP

From the extracted complete package's root, in an isolated Python environment:

```sh
python -m pip install -r requirements.txt
python -B -m unittest discover -s experiments/study2/tests -v
python -B -m experiments.study2.freeze_study2 --check
python -B -W error figures/study2/render_study2_figures.py --analysis-dir experiments/study2/runs/p3_confirm_v2_2/analysis_v2_2 --study1-dir experiments/cue_study/pilot_complete --out-dir figures/study2/final/py
matlab -batch "addpath('figures/study2'); render_study2_figures('experiments/study2/runs/p3_confirm_v2_2/analysis_v2_2', 'figures/study2/final/matlab', 'experiments/cue_study/pilot_complete')"
```

The freeze check verifies available frozen outputs, task counts and protocol settings; it does not verify bytes of a missing raw ledger. These offline commands make no paid provider calls. The scripts render Figs. 2–7 and S1–S2 in PDF, SVG and PNG (MATLAB R2026a was used for the archived masters). Export Fig. 1 separately from its hand-authored SVG to vector PDF. Fonts and PDF metadata can differ by environment.

## Build the manuscript (when released)

Manuscript sources and PDFs are not included. With the finalized LaTeX sources and `refs.bib`, put the nine figure PDFs in `manuscript/study2_paper/figures/`. From `manuscript/study2_paper/`, run `latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex` and `latexmk -pdf -interaction=nonstopmode -halt-on-error supplementary.tex` with pdfLaTeX and BibTeX installed.

## License

Source code is available under the [MIT License](LICENSE).
