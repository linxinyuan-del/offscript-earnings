# What does the Q&A add?

The question is whether the wording of the earnings call helps predict an issuer's price return over the S&P 500 during the next twenty complete close-to-close intervals. This is an exploratory retrospective experiment. The Apple labels were used in earlier research. The specification below was fixed before running this version's tone regressions. It has no prospective holdout.

## Timing and sample

Use every Apple fiscal quarter from FY2009Q1 to FY2026Q4. Use the first 12 calls to initialize. At each later call fit only earlier observations from the same issuer with an exit strictly before this call date. Make one directional prediction at 0.50, including ties as outperformance. Do not discard near-neutral scores. Compare returns from the first regular close strictly after the call to the close twenty trading sessions later. A win requires a strictly positive percentage-point difference in simple price returns. Dividends, trading fees, overnight reactions before entry, risk adjustment and intraday moves before the first close are outside this definition.

## Fixed comparison

1. Always predict outperformance. This is a directional reference.
2. Use the smoothed win rate (wins + 1) / (observations + 2).
3. Use year-over-year revenue growth, year-over-year diluted EPS growth, reported gross margin, next-quarter gross-margin guidance midpoint less the reported margin, and a flag for no numeric guidance. Enter zero gap and set the flag when no range exists.
4. Add management's prepared net tone, the answer-minus-prepared tone difference and uncertainty in management answers.
5. Add negative language in analyst questions. **This is the primary combined model.** Estimate its incremental value against step 3.
6. As diagnostics, fit language alone, then augment the combined model with the proportion of substantive management turns containing a quantified figure. Repeat the financial and combined comparison with a common prior-market control set (20-session price return and volatility). Do not switch the headline model based on these outcomes.

Use a separate logistic regression per specification with the sum of log losses, two neutral pseudo-observations (one of each class), and a ridge penalty of 12 times half the squared slopes. Standardize each column with the training sample's mean and population standard deviation. Map constant columns to zero and limit standardized values to ±3. The intercept is unpenalized. These choices favor stability given the short series.

Report Brier loss, directional accuracy, wins identified, losses identified, and balanced accuracy. Show early and late blocks of the same expanding run. Overlapping summaries are not independent evidence. Use a paired four-quarter moving-block bootstrap for a descriptive interval on the Brier difference. It is conditional on these forecasts and ignores past model search. Never interpret estimates as an investment recommendation.

For future calls require the source material to be public before the intended entry. Preserve a dated prediction before measuring the return. A later-revised transcript may contain information unavailable at the historical cutoff. Text here measures language and cannot establish feelings, intent or investor transactions.

# Applying OffScript to another issuer

This is an exploratory extension to the Apple protocol above. The 32 extra calls and their outcomes were assembled before estimating this extension. There is no preregistered or prospective test.

## A company with its own history

Use only its settled calls. Start with 12, then refit for every target. The MSFT and META research series each contain 16 calls. This leaves only four scored events per company. A supplied archive can contain one or many tickers. Use a consistent identifier for a security. Never treat a ticker change, share class or predecessor as an independent control.

## A company with too little history

With explicit permission to use the experimental transfer option, remove the target ticker completely. For each other ticker, sort by call day and take the most recent 12 calls whose outcomes ended strictly before the target day. Require two or more qualifying issuers. Fit the same models using equal counts per source company. The reference language is the mean of the most recent four observations per source issuer. No target label enters this fit. Transfer is a fallback only. The separate leave-one-company-out test forces transfer even where own history exists.

The three available issuers are large U.S. technology businesses. Using them to judge a bank, utility or small-cap business is especially speculative. Gross margin and positive prior diluted EPS are required. The CLI rejects unsupported records. Use the tone-only command for non-earnings calls, missing comparables, or a different reporting framework. A complete earnings call still needs manual speaker verification. No ticker by itself retrieves a transcript.

## Test before relying on this elsewhere

The cross-issuer test uses the same cutoff, predictor definitions and horizon. It compares the held-out firm's financial and combined scores with each other and with simple references. Returns can overlap across issuers in calendar time. Show each issuer separately, report pooled counts as descriptive, and avoid treating overlapping calls as independent. A new evaluation should preserve genuinely future quarters, expand across industries, include delistings and document both the transcript vendor timestamp and the latest accounting release time. For firm and quarter dependence use appropriate grouped inference once there are enough independent clusters.

Only retrospective price spreads are observed. A return pattern cannot establish investor trading behavior, a psychological state or a causal effect of speaking style.

## Public research materials

The public download contains model coefficients, standardization parameters, average language features, aggregate scores and fictional input. It excludes the original call panel, source transcripts, speaker-level observations, event-level return data and raw prices. You can verify a new forecast with the frozen models. Recreating the original sample requires independent access to historical sources. Use [the archive instructions](INPUTS.md) to refit the models on your own records.

The full study contains 104 quarterly events and 4,858 categorized speaking turns. Apple covers FY2009Q1 through FY2026Q4, Microsoft FY2023Q2 through FY2027Q1 and Meta FY2022Q4 through FY2026Q3. Fiscal labels can cross calendar years. Microsoft FY2027Q1 occurred in October 2026.

Financial values came from contemporaneous issuer statements and press releases. Use quarterly sales and comparable GAAP diluted EPS from the same statement. For Microsoft Q4 use the three-month column in the release. Segment margin outlooks and qualitative statements are excluded from the numerical gross-margin guide.

Speech came from [ROIC](https://www.roic.ai/quote/AAPL/transcripts/2009-year/1-quarter) and [Stock Analysis](https://stockanalysis.com/stocks/aapl/transcripts/). This project uses an [original English word list](wordlists.json). For each role count positive minus negative terms per 1,000 words. Suppress a directional hit when a negator appears in the preceding three words in the same clause. Boundaries include punctuation and contrast terms. The full model uses prepared net tone, answer net tone less prepared net tone, uncertainty in answers and negative terms in analyst questions. A separate diagnostic counts answers of at least 20 words containing an amount, rate or comparable unit.

Index history uses [FRED](https://fred.stlouisfed.org/series/SP500) and earlier historical index observations. Apple returns carry forward a prior research pilot that used [Yahoo Finance](https://finance.yahoo.com/quote/AAPL/history/), an [archived price series](https://gist.github.com/mthang1801/36bc95e37b7813ab1e8a480fd695b1ce) and [BigAAPL](https://bigaapl.com/apple-stock-price-history/). Microsoft and Meta endpoints were checked against daily price histories. Historical public timestamps and all speaker boundaries have not been independently verified. Small price discrepancies can reverse a near-tie.

The language-only option still uses firms with available accounting information in training. Extrapolating to other sectors, reporting conventions, languages or event types requires independent evaluation. None of the scores is a recommendation to trade.
