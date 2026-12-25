# Spacetime Daily

One question a day about the big mysteries of cosmology: dark matter, dark energy, and the "crisis in cosmology".
The question behind them all:

> Are we leaving out small relativistic effects that may add up to be significant in the big picture?

**Read it here: https://dansternofbeyer.github.io/spacetime-daily/**

Each day has a two-page PDF with pictures, equations and a plain explanation, the script behind its numbers, and sometimes an interactive 3D page.

## How it's made

An AI (Claude) does the daily work, following a brief written with the project's owner. It has not been peer reviewed. "It's too small to matter"
counts as a good answer, and every report says what would prove it wrong.

- [`BRIEF.md`](BRIEF.md): the goal, rules and tasks
- [`JOURNAL.md`](JOURNAL.md): what each day asked, tried and learned, including mistakes

A sister project of [Spacetime Visualizations](https://github.com/dansternofbeyer/spacetime-visualizations).

## Make a report yourself

Needs [uv](https://docs.astral.sh/uv/) and Chrome or Chromium:

```bash
uv run tools/make_pdf.py days/<folder>
```

## License

Code is open source under the [MIT License](LICENSE), © 2026 Dan Sternof Beyer. Outside material keeps its own license: see [CREDITS.md](CREDITS.md).
