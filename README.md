# OffScript

**What happens when management goes off script?**

On an earnings call, a CEO can sound confident in the opening remarks and cautious when an analyst asks about margins. Does that shift tell us anything about the stock's next 20 trading sessions beyond what the financial statements already say?

[Download the toolkit](https://github.com/linxinyuan-del/offscript-earnings/archive/refs/heads/main.zip) · [Input guide](INPUTS.md) · [Research design](METHODS.md) · [Results](results.csv) · [Related work](REFERENCES.md)

**104 earnings calls** · **4,858 speaking turns** · **3 companies** · **Python and R** · **Offline demo**

![Each square shows whether adding language changed a direction forecast. The models tied in Apple's own history. Cross-company gains came from Apple.](decisions.svg)

## Try it in two minutes

Download the toolkit, unzip it and open **OffScript.html** in a browser. Select **Try a fictional company** to compare the accounting and language scores. Choose **Backtest** to see the historical results. Use **Clear** before entering real figures. The dashboard processes the transcript on your device.

For the same example in Python, run these commands from the project directory.

```sh
python3 offscript.py scenario sample.json --text sample.txt --allow-transfer
python3 offscript.py tone sample.txt
python3 -m unittest -v
```

The example is fictional. Its financial score is **65.12%**. Adding language changes the score to **64.52%**. Both estimates lie on the same side of the 50% cutoff. Scores are uncalibrated model outputs.

Python 3.10+ with a system time-zone database is sufficient. No API key is required.

## What the model sees

| Source | Measures |
|---|---|
| Earnings release | Year-over-year sales and diluted EPS growth, gross margin, next-quarter margin guidance gap and missing guidance |
| Prepared remarks | Positive minus negative terms per 1,000 words |
| Management responses | Change in net tone from the opening and frequency of uncertain terms |
| Analyst questions | Negative terms per 1,000 words |
| Diagnostic checks | Quantified answers, prior market return and volatility, language alone |

OffScript estimates whether a stock's simple price return will exceed that of the S&P 500 price index over 20 complete close-to-close intervals. Entry is the first regular close on a trading date after the call. Exit is 20 sessions later. This requires 21 matched closes and excludes dividends, fees and the initial overnight reaction.

## What the study found

The first 12 calls for each company initialize its models. Each later forecast uses only earlier outcomes that had settled before the target call. The evaluation counts every eligible prediction.

| Own-company tests | Always predict outperformance | Accounting only | Accounting + language | Brier loss, accounting → full |
|---|---:|---:|---:|---:|
| Apple | 38/60 | 34/60 | 34/60 | 0.2484 → 0.2569 |
| Microsoft | 2/4 | 2/4 | 2/4 | 0.2865 → 0.3050 |
| Meta | 1/4 | 1/4 | 1/4 | 0.3226 → 0.3097 |

**Adding language did not increase directional accuracy within any company.** For Apple it corrected two forecasts and introduced two new errors. The model caught three of the 22 non-wins. Lower Brier loss means smaller average squared errors.

**Can the model generalize to a different firm?** A separate test excluded the target company from training. Across 12 cases, accounting alone got 5 right, language alone got 6, always predicting outperformance got 7, and the full model got 8. All three net gains over accounting came from Apple. These cases overlap with the 68 tests above. Three technology firms and overlapping windows offer little evidence about other industries.

## Analyze a new call

Supply a complete, lawfully obtained English transcript with speaker labels and verified quarterly figures. The [input guide](INPUTS.md) shows how to prepare the files, handle missing comparables, score a batch, and train on a separate archive.

```sh
python3 offscript.py score private/call.json --text private/call.txt --allow-transfer
python3 offscript.py score private/call.json --text private/call.txt --language-only --allow-transfer
```

- **AAPL, MSFT and META** have frozen company-specific coefficients. Use a later call than the relevant training cutoff.
- **Other tickers** can use experimental transfer with explicit opt-in. Each reference company contributes its 12 most recent settled calls. You can also train on a private history of the target issuer.
- **Incomplete transcripts** support descriptive counts only. Full calls lacking comparable accounting data can use the separate language-only specification.

## Agent skill

[SKILL.md](SKILL.md) describes the workflow for compatible coding agents. Keep this repository together as the skill directory so its Python modules, model parameters and word lists remain available.

> Use OffScript to analyze the attached earnings release and call. Compare the financial score with the full model, separate analyst concerns from management answers, and identify the firms and dates used for training.

## Reproducibility and limits

The public release includes [fitted models](models.json), [aggregate results](results.csv), an [original word list](wordlists.json), fictional inputs and the analysis code. It excludes source transcripts, the event-level research panel and price observations. The examples and tests run locally. Reconstructing the historical backtest requires independent access to the underlying data.

[replicate.R](replicate.R) independently refits the accounting and full specifications from a supplied feature panel. [METHODS.md](METHODS.md) records construction choices, source references and known limitations. [REFERENCES.md](REFERENCES.md) connects the design to earlier research and proposes an analyst follow-up study.

The scores measure textual patterns. They cannot establish a speaker's emotions, investor motives or a trading advantage. This project is for empirical research.
