# Study 2 publication visual specification — GitHub guide

This is a condensed index of the archived visual specification. The full rules and renderer sources are in the audited replication package. The published preview identifies an archived figure snapshot, not subsequent manuscript layout edits.

## Canvas, typography and export

Use a pure white canvas, sharp-cornered panels, no shadows or transparency, and editable vector PDF and SVG. Raster delivery is PNG at 600 DPI. Column widths: 88 mm (single), 135 mm (1.5 columns, Fig. 7), 180 mm (double). Use Arial or Helvetica/DejaVu Sans fallback. Axis/tick text uses 6.5–8.0 pt at print size; titles 10.5–11.5 pt. Prefer 0.7 pt left/bottom axes, 0.4 pt light gridlines and 0.6 pt reference lines. Categorical encoding must remain distinguishable without color.

| Role | Hex |
|---|---|
| Ink | `#1A1A1A` |
| Navy | `#1B3A5C` |
| Steel | `#3E6A98` |
| Ice | `#DCE8F2` |
| Dark gray | `#4D4D4D` |
| Mid gray | `#8C8C8C` |
| Light gray | `#D9D9D9` |
| White | `#FFFFFF` |

The Fig. 6 sequential key alone also uses `#EAF1F7`, `#B7CDE2`, and `#5F8AB5`, with the navy endpoint. Keep the ten arm marker/fill combinations distinct. MATLAB `painters` is the master output path; the Matplotlib parity path uses editable SVG text, embedded TrueType PDF fonts, and no rasterized panels. Figure 1 is a separate hand-drawn SVG.

## Statistical display

Never pool Tier A and the non-confirmatory Tier B boundary panel. Read estimates, limits and permutation p-values from frozen data. Render missing monetary cost explicitly as unavailable, not zero. Validity axes use the full planned denominators; held-out quality is undefined without legal candidates. For Fig. 4, the comparative latency unit is the ten-call sum for single-output arms and the two-call mean for batch, not elapsed concurrent wall-clock time. Fig. S2 additionally uses the frozen Study 1 pilot summary. See the [figure manifest](final/MANIFEST.md) and [README](../../README.md) for inputs and reproduction commands.
