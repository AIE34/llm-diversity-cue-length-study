# Is It the Cue or the Length? Preregistered Evidence That Directive Framing, Not Semantics, Drives Prompt-Induced Diversity

Replication materials for Chenyan Zhang ([ORCID 0009-0006-4837-2817](https://orcid.org/0009-0006-4837-2817)), Shanghai University of Electric Power.

[OSF preregistration (protocol v2.2 and frozen configuration)](https://osf.io/j5bh7/). Access to the registration may be subject to its embargo. The preregistered confirmatory panel (Tier A), independent boundary panel (Tier B), and exploratory supplementary analyses are reported separately.

## Release status

This GitHub snapshot is a partial release. It does not yet contain the complete offline reproduction package. In particular, the frozen item-level tables and large JSON summaries are not directly available from this repository at present. Contact the author for the complete audited replication package. The raw P2 (19.5 MB) and P3 (168.5 MB) API-response ledgers are maintained by the author; the OSF preregistration is not a direct download for them.

## Verify the freeze and regenerate figures

Run the following from the root of the **complete replication package** with Python 3.13. No provider credentials or paid calls are needed to verify published inputs or regenerate plots.

```sh
python -m pip install -r requirements.txt
python -B -m unittest discover -s experiments/study2/tests -v
python -B -m experiments.study2.freeze_study2 --check
python -B -W error figures/study2/render_study2_figures.py --analysis-dir experiments/study2/runs/p3_confirm_v2_2/analysis_v2_2 --study1-dir experiments/cue_study/pilot_complete --out-dir figures/study2/final/py
matlab -batch "addpath('figures/study2'); render_study2_figures('experiments/study2/runs/p3_confirm_v2_2/analysis_v2_2', 'figures/study2/final/matlab', 'experiments/cue_study/pilot_complete')"
```

The public freeze check compares task counts and protocol settings with the unchanged archived manifest, checks available P2 summaries, and distinguishes the adapted public transport and verifier from their archival versions. Without the raw P2 ledger only the registered hash can be cross-checked against the summary; the ledger bytes cannot be verified. The MATLAB and Python commands render Figs. 2–7 and S1–S2; export Figure 1 separately from its source SVG to vector PDF. The complete package includes task definitions in `experiments/study2/domains/`, frozen development and confirmatory summaries under `experiments/study2/runs/`, the Study 1 pilot summary, and renderers and style specifications under `figures/study2/`.

## Build the manuscript (when released)

The manuscript sources and PDFs are not included. With the finalized LaTeX sources and `refs.bib`, put the nine figure PDFs in `manuscript/study2_paper/figures/`. From `manuscript/study2_paper/`, run `latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex` and `latexmk -pdf -interaction=nonstopmode -halt-on-error supplementary.tex` in an installation that provides pdfLaTeX and BibTeX.

## License

Source code is available under the [MIT License](LICENSE).
