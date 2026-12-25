# Report outline (target 14-18 pages without appendix)

| # | Section | Content | Pages | Figures / tables (from results/) |
|---|---|---|---|---|
| 1 | Introduction | Problem (students forget links), objectives, contributions, what we do NOT claim | 1 | |
| 2 | Related work | Concept graphs, curriculum KGs, association rules in education; positioning paragraph (docs/RELATED_WORK_AND_LICENSE_TEXT.md) | 1 | |
| 3 | Theory | Association rules (support, confidence, lift, conviction), Apriori / FP-Growth / H-Mine, PMI and NPMI, graph (PageRank, betweenness, participation coefficient, Adamic-Adar, shortest path), weak supervision. One formula and one worked example each | 2.5 | |
| 4 | Data | Mendeley corpus, fields, confounds (editions, disclosure cohort, partial graphs), filtering, deduplication, ESI | 1.5 | Fig 1, 2; audit table |
| 5 | Preprocessing | Boilerplate cleaning, dictionary concept extraction, transactions, French; before/after | 2 | Fig 3, 4, 5; cleaning log; extraction examples (good AND bad) |
| 6 | Method | Pipeline figure, cross-module definition, pair statistics, graph, final link score | 1.5 | pipeline diagram |
| 7 | Experimental setup | Runs, baselines, reference definition, metrics, leave-one-university-out, leakage controls, model-selection criteria (DECISIONS #12-14) | 1.5 | table of the 8 scoring methods |
| 8 | Results | Algorithms; association rules; comparison of methods; leave-one-university-out; ablations; sensitivity; temporal stability; human rating | 3 | Fig 6-9, 11, 12; tables from results/ |
| 9 | Application | Pages, user flow, new-description example (EN + FR), ESI case study, deployment | 1.5 | Fig 10; app screenshots |
| 10 | Discussion and limits | Honest findings (lift/NPMI vs random), limits, ethics | 1 | | all |
| 11 | Conclusion | Contributions, future work | 0.5 | |
| | References | Only references you opened | 1 | | all |
| | Appendix | Full config (model_card.json), dictionary excerpt, extra figures | free | |
Rules: every number comes from a cell; every figure has title, axes, units and a caption that states the finding; the limits section is not optional; check every fact before citing it.
