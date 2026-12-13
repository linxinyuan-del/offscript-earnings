# Use a real call

All commands run from the unzipped root under Python 3.10 or later. The CLI has no external packages. This edition includes frozen model coefficients and aggregate study results. A company with no fitted model requires your own history or explicit opt-in to experimental transfer. The browser and CLI work offline. No documents are fetched automatically.

## 1. Score the fictional example

    python3 offscript.py scenario sample.json --text sample.txt --allow-transfer
    python3 offscript.py tone sample.txt

The company's identity, financial numbers and transcript are invented. Use the scenario command for any hypothetical inputs. The transfer fit uses 12 settled observations from each of Apple, Microsoft and Meta. After checking the example, see the steps below to use your own call.

## 2. Prepare a new call

Use inputs available on the call date in New York. For a frozen model, the call must occur strictly after that model’s last training exit. For AAPL and the transfer model use dates after December 2, 2026. For MSFT use dates after November 27, 2026. For META use dates after November 19, 2026. For older calls, build your own chronological archive. Use the ticker of the underlying security. Never present a renamed ticker as a different company to obtain a transfer estimate.

Use a local folder named `private`. Never upload transcripts or quote feeds without the relevant rights. Use the schema in [the example](sample.json) with genuine data, omit the illustrative flag and supply an **available_at** timestamp for the later of the two sources. Format it like `2026-12-10T19:30:00-05:00` with the correct UTC offset. This example shows format only. Review the transcript yourself before marking it complete.

| Key | Required meaning |
|---|---|
| ticker, period, day | Uppercase ticker, FYyyyyQn and the Eastern calendar date of the call. Use a later quarter than the model’s final quarter. Document any gaps. |
| sales_b, prior_sales_b | Quarterly consolidated net sales, billions of USD, current and year-ago, from the same contemporaneous statement. Both must be positive. |
| eps, prior_eps | GAAP diluted EPS in USD from the same share basis. Prior EPS must be positive. This version excludes nonpositive prior EPS. |
| gm | Current consolidated gross margin in percent. Enter 46.5 for 46.5%. |
| low, high | Management's next-quarter consolidated margin range, same units. Repeat a point forecast. Use two JSON nulls when no numerical guide was provided. |
| financial_source, transcript_source | HTTPS provenance for the official release and complete transcript. Links are recorded. Neither is downloaded. |
| language, complete | English `en` and boolean true after a complete review. |
| accounting_checked, guide_checked | Boolean true after verifying the GAAP comparisons and the scope of the guidance. |
| available_at | Timestamp of public availability. This strategy requires confirmation on the Eastern day of the call. Late releases require a redesigned entry. |
| asof, m20, vol | Optional set for market sensitivity only. Use the last S&P 500 session strictly before the call date, its 20-session percentage return and the sample SD of 20 daily simple returns in percent. No annualization. |

Do not use per-segment guidance, non-GAAP adjustments or the following quarter's realization. The timestamp and review flags are user attestations. The code checks the format, date and units where possible. It cannot verify a source's release time or the truth of a statement.

## 3. Tag the speech

If your transcript has speaker headers like `CEO: ...` or names on their own lines, create a roster such as `{"CEO":"management","Analyst A":"analyst","Moderator":"operator"}` with the exact names in the transcript. Assign each name to management, analyst or operator. The first analyst opens Q&A. The converter handles common text layouts only. Review every boundary and remove administrative text before scoring. For vendor formats with mixed speakers, unlabeled dialogue or embedded timestamps, segment the text manually or use the project skill.

```sh
python3 offscript.py prepare private/raw.txt private/roster.json > private/call.txt
python3 offscript.py tone private/call.txt
```

The last command reports descriptive counts even when only one section exists.

Write one speaker turn per header in UTF-8. Use the [fictional example](sample.txt) for syntax. Continue a turn on following lines. Only include the four supported tags. Use [prepared] for management's opening remarks, [analyst] for analyst speech, [answer] for management responses and [operator] for logistics. Remove the participant list and any editorial summaries. Split on speaker changes and preserve full substantive turns. There must be at least 100 English word tokens in each of the three substantive sections and one response of 20 words or more. These are minimum checks, not evidence of completeness.

Alternatively include a JSON `turns` array instead of a text file. Each element has `role`, `speaker` and `text`. Use role names without brackets.

```sh
python3 offscript.py score private/call.json --text private/call.txt
python3 offscript.py score private/call.json --text private/call.txt --json
```

### A new company with no archive

Use the same tags and fields for every issuer. The following commands show the opt-in fallback, followed by a version for firms without reliable financial comparables.

```sh
python3 offscript.py score private/call.json --text private/call.txt --allow-transfer
python3 offscript.py score private/call.json --text private/call.txt --allow-transfer --language-only
```

The language-only route needs just `ticker`, `period`, `day`, `available_at`, `transcript_source`, `language`, `complete` and the reviewed turns. It uses the separate language model, trained on companies that have financial data. The user is responsible for confirming it is an English quarterly earnings call. Treat other event types as descriptive only. The 12 held-out tests used the financial and language specifications as separate diagnostics. They do not establish validity for a bank, a loss-making firm or another sector.

For a file with many new calls, create a JSON array of complete real records, each with its own `turns`. Run `python3 offscript.py batch private/batch.json --allow-transfer > private/reports.json`. The batch uses the same model or archive throughout. It returns one result or one error per index and never learns from the submitted batch. Do not include prices or outcome fields. Batch uses the combined model.

The score is a retrospective-model estimate. Freeze inputs and output in a dated research log before seeing the result. The default score does not need stock prices for the new observation. Market controls are optional and separate. To measure an outcome, use matching, sorted CSV files with columns `date,close`. Provide split-adjusted stock closes excluding dividends and the S&P 500 **price** index. Independently confirm the completeness of both calendars. The program cannot detect every omission shared by both files.

```sh
python3 offscript.py grade 2026-11-02 private/stock.csv private/index.csv
```

Replace the date with the actual call date. Only after 21 subsequent closes are available should this outcome enter a training archive.

## 4. Build another issuer's history

Create a JSON array of historical call objects using the same schema as a real score, embedded turns, and an additional `outcome` object with `entry`, `end` and `delta` (stock minus index, percentage points). Use only authorized materials. The compiler strips the text from the output. The original manifest remains private. Use a new directory for each version.

```sh
python3 offscript.py build private/manifest.json private/history
python3 offscript.py --data private/history backtest --ticker MSFT
python3 offscript.py --data private/history score private/next.json --text private/next.txt
```

With --data, the selected directory replaces the frozen models. Include every desired training issuer in that manifest. Twelve settled calls are the minimum to produce one new score. Thirteen are needed to evaluate even one past forecast. That minimum cannot establish reliability. Ensure fiscal periods refer to the same security across corporate actions. Do not fill missing calls with fabricated observations.

## 5. Audit your own study

    python3 offscript.py --data private/history backtest --ticker MSFT --out private/msft-results
    Rscript --vanilla replicate.R private/history private/msft-results own
    python3 offscript.py --data private/history transfer-test --out private/transfer
    Rscript --vanilla replicate.R private/history private/transfer transfer

The R script independently refits the financial and full specifications on the exported features. The transfer test requires at least two eligible source issuers in addition to the target. Archive read and write operations stay on your machine.
