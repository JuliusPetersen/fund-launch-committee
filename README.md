# When is it fair to judge a new fund?

A product committee has to decide at some point whether to wait any longer for a new fund to reach its target size. This project replays that decision on 697 active funds launched in Spain, closed funds included.

The answer is after about one year. Of 266 funds that held less than €5m on their first birthday, one reached €100m within five years. For the same number of mistakes, a review after one year saves about twice as many fund-years as a review after three years. The rising bar with three reviews that I tried did no better than one review at €9m.

An independent work sample by Julius Petersen, December 2026, from public data. Not connected to any fund company or to the CNMV, and not investment advice. Nobody who works at a fund house has checked it yet.

## What is in it

| Output | File |
|---|---|
| Page with the committee game, the rule tester and a check for your own launch | `public/index.html` |
| Five slides for a committee, with editable charts | `public/downloads/first-review-of-new-funds.pptx` |
| The same slides as PDF | `public/downloads/first-review-of-new-funds.pdf` |
| Every number the page and the slides quote | `data/facts.json` |

## Run it

The page is static. `python3 -m http.server 8945 -d public` is enough.

To rebuild the numbers you need Python with numpy, and about 176 monthly files from the CNMV.

```bash
python3 pipeline/download.py   # one file per month into .cache, slow on purpose
python3 pipeline/launches.py   # picks the active launches
python3 pipeline/facts.py      # data/facts.json
python3 pipeline/export.py     # public/data/launches.json
python3 deck/build.py          # slides, needs python-pptx and Google Chrome
npm test                       # Node 22 or newer
```

The tests check three things. The rule functions do what they say, the page's own code gives the same results as the Python pipeline, and every number in the page text matches `data/facts.json`.

## Definitions

- **Launch:** a fund that enters the CNMV register after January 2012 and holds money for the first time. Index funds, ETFs, guaranteed, target-return and money market funds, funds with a fixed end date, conversions and building blocks for a bank's own managed portfolios are left out.
- **Success:** the fund held the target size at any month-end up to month 60. The real targets are not public, so €100m is assumed for all funds.
- **Rule:** at a set age, stop every fund that is alive, has not reached the target yet and holds less than the bar.
- **Fund-year saved:** one year, up to month 60, in which a stopped fund that didn't reach the target would no longer have been run.

## Limits

Spain is a market where banks sell most funds. The data show what happened under past decisions, so they can't show what a small fund could have become with more sales support. Seed money is not marked in the files. Mergers and liquidations look the same.

## Data

CNMV, [individual fund files](https://www.cnmv.es/portal/publicaciones/descarga-informacion-individual.aspx), January 2012 to August 2026, downloaded on 29 December 2026. The CNMV publishes them free of charge. The grouping, the rule and the conclusions are mine. Fonts are Barlow and Barlow Condensed under the SIL Open Font License, see `public/fonts/OFL.txt`.

Built with Claude Code, which loaded the data, wrote the code and ran the replay.
