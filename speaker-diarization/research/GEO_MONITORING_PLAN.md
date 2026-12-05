# GEO monitoring plan (frozen before publication)

Frozen 2026-12-05 with the protocol. The monitoring set is the 20 prompts marked `monitoring_set_v1 = yes` in
`geo_prompt_matrix.csv` (GP001, GP002, GP003, GP007, GP011, GP018, GP021, GP025, GP026, GP033, GP034, GP041, GP045, GP048, GP055, GP056, GP061, GP064, GP065, GP069). They are neutral: none names LongScribe, and only GP045, GP056, GP064, GP065 name
a product or platform, as users do.

## Procedure per measurement

- ChatGPT with web search, signed in to the existing account, personalization/memory off, each prompt in a new
  temporary chat, no prior context, prompt pasted verbatim, no follow-up. One run per prompt per date. Same for
  Perplexity (signed out) if its free limit allows; otherwise record `platform_limit`.
- Record per prompt: date/time, platform, model label shown, search used (yes/no), full list of cited domains/URLs,
  whether LongScribe is (a) mentioned, (b) recommended, (c) cited (longscribe.com URL), (d) in the top 3 named tools,
  (e) cited accurately (the number/claim matches the report), and whether any non-LongScribe source cites the
  benchmark (independent citation). Platform failures are recorded and never counted as "not cited".
- Metrics: mention rate, recommendation rate, citation rate, top-3 rate, citation accuracy (share of citations whose
  claim matches the report), independent citations (count of third-party pages citing the report or its DOI),
  referral sessions from chatgpt.com / perplexity.ai and sign-ups attributed to the report page (site analytics).

## Schedule

| Measurement | Date (planned) | Notes |
| --- | --- | --- |
| Baseline | before the report is published | runs only if the platform allows the 20 prompts that day |
| +14 days | publication + 14 d | |
| +30 days | publication + 30 d | |
| +60 days | publication + 60 d | |
| +90 days | publication + 90 d | |

These are planned measurements. Nothing here claims they were done or predicts any increase. A single run per
prompt is noisy; changes of one or two prompts are not interpreted as an effect. Results go to
`docs/growth/research-citation-check-<date>/` in the LongScribe repository and are summarised in this folder's
CHANGELOG only when they change a public statement.
