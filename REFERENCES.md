# Research and design references

OffScript is an independent implementation. Links credit design ideas and enable comparison. The model parameters come from this study. Vendor transcripts, proprietary dictionaries and third-party code are excluded.

## Projects worth studying

| Reference | Design idea | Decision in this project |
|---|---|---|
| [Anthropic financial-services](https://github.com/anthropics/financial-services) and its [earnings workflow](https://github.com/anthropics/financial-services/blob/main/plugins/vertical-plugins/equity-research/skills/earnings-analysis/references/workflow.md) | Resolve the period and inspect contemporaneous earnings materials | Retain sources per call and verify quarterly GAAP comparisons |
| [TauricResearch TradingAgents](https://github.com/TauricResearch/TradingAgents) | User-facing quick start and distinct research perspectives | Provide a browser entry point, CLI and separate evidence panels |
| [davidwang95 analyze-earnings-calls](https://github.com/davidwang95/analyze-earnings-calls) | Compare several calls, operating metrics and cautious language | Compare the target with four earlier observations per training company |
| [HimanshuJ16 transcript signal research](https://github.com/HimanshuJ16/Algo-Trading-Skills/blob/main/skills/earnings-call-transcript-nlp-signal-research/SKILL.md) | Separate prepared remarks and Q&A, normalize counts and check negation | Compute management answer shift and analyst negativity independently |
| [Defeat Beta earnings extraction](https://github.com/defeat-beta/defeatbeta-api/blob/main/skills/defeatbeta-earnings-key-data/SKILL.md) | Keep sources and the scope of forward guidance clear | Store consolidated next-quarter ranges separately from reported gross margin |
| [SubjECTive-QA](https://github.com/gtfintechlab/SubjECTive-QA) | Distinguish different properties of management answers | Retain answer-level counts and leave answer quality for independent validation |

A repository's popularity measures attention. It cannot establish forecast performance.

## Accounting and finance literature

- Matsumoto, D., Pronk, M., & Roelofsen, E. (2011). [What makes conference calls useful? The information content of managers’ presentations and analysts’ discussion sessions](https://doi.org/10.2308/accr-10034). *The Accounting Review*. Motivates separating prepared disclosure from discussion.
- Price, S. M., Doran, J. S., Peterson, D. R., & Bliss, B. A. (2012). [Earnings conference calls and stock returns: The incremental informativeness of textual tone](https://doi.org/10.1016/j.jbankfin.2011.10.013). *Journal of Banking & Finance*. Motivates comparing language with accounting variables. The return definition and simple lexicon here differ from the paper.

## A research extension

Does an analyst’s follow-up to a peer’s unresolved accounting question elicit a more specific answer? Code the original question, initial answer, remaining uncertainty, later speaker and exact location of any substantive follow-up. Allow a follow-up anywhere in the turn. Assign the later response a change in specificity only after two independent readers verify the link and direction. Record the opportunity to ask, including speaking order and remaining time. Test agreement before adding this variable to a future locked specification.

The current quantified-answer count is a coarse proxy. A percentage may address a different topic and a useful answer may contain no number. None of the included forecasts uses a verified peer-follow-up label.
