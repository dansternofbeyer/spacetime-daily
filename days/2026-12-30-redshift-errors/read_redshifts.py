# /// script
# requires-python = ">=3.10"
# dependencies = ["pymupdf==1.24.14", "numpy"]
# ///
"""
read_redshifts.py — reads the real supernova redshifts off a published figure and saves how many fall in each bin.

The Pantheon+ team's own table isn't reachable from the cloud computer. But figure 3 of Carr et al. 2022 (arXiv:2112.01471)
plots every redshift as a point in a vector drawing, so the points' positions can be read exactly, and the axis marks turn them into redshifts.
Only counts per bin are saved here: the full list belongs to its authors.

Usage:  uv run days/2026-12-30-redshift-errors/read_redshifts.py     (writes redshift-counts.json; needs the web)
"""

import io
import json
import tarfile
import urllib.request
from pathlib import Path

import fitz  # PyMuPDF
import numpy as np

HERE = Path(__file__).resolve().parent
SOURCE = "https://arxiv.org/e-print/2112.01471v2"
FIGURE = "err_vs_z.pdf"
POINT_SIZE = 3.9                                # width of one drawn point; nothing else in the figure has this size
MARK_VALUES = [1e-3, 1e-2, 1e-1, 1.0]
BINS = np.geomspace(0.0233, 0.15, 25)           # the range used to measure the Hubble constant
FAR_BINS = np.geomspace(0.15, 0.59, 13)         # farther supernovae, for the test of a shared shift


def main():
    with tarfile.open(fileobj=io.BytesIO(urllib.request.urlopen(SOURCE, timeout=120).read())) as archive:
        figure = archive.extractfile(FIGURE).read()
    shapes = [(shape["rect"], shape.get("fill")) for shape in fitz.open(stream=figure, filetype="pdf")[0].get_drawings()]
    # The four long marks along the bottom are the powers of ten
    marks = sorted({round(box.x0, 2) for box, _ in shapes if box.width < 0.1 and abs(box.height - 3.5) < 0.1})
    if len(marks) != len(MARK_VALUES):
        raise SystemExit(f"Expected four axis marks, found {marks}")
    slope, start = np.polyfit(marks, np.log10(MARK_VALUES), 1)
    points = {(round((box.x0 + box.x1) / 2, 3), round((box.y0 + box.y1) / 2, 3), colour) for box, colour in shapes
              if abs(box.width - POINT_SIZE) < 0.15 and abs(box.height - POINT_SIZE) < 0.15}
    redshifts = 10 ** (start + slope * np.array([x for x, _, _ in points]))
    inside = redshifts[(redshifts > BINS[0]) & (redshifts < BINS[-1])]
    counts, _ = np.histogram(inside, BINS)
    result = {"source": "Carr et al. 2022, arXiv:2112.01471, figure 3, points read from the vector drawing",
              "points_in_figure": len(points), "points_in_range": int(inside.size), "mean_redshift": float(inside.mean()),
              "median_redshift": float(np.median(inside)), "bin_edges": [round(float(b), 6) for b in BINS], "counts": counts.tolist(),
              "far_bin_edges": [round(float(b), 6) for b in FAR_BINS], "far_counts": np.histogram(redshifts, FAR_BINS)[0].tolist()}
    (HERE / "redshift-counts.json").write_text(json.dumps(result, indent=1) + "\n")
    print(json.dumps(result))


if __name__ == "__main__":
    main()
