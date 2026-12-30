# Wave A1 addendum to dialect-bench-v1 (frozen 2026-12-30, before any model call)

Same models, scorer and statistics as dialect-bench-v1. Decisions fixed here, after a critical review
(ChatGPT, 2026-12-30) and before the run:

1. Material: 7 varieties (OpenSLR 70/71/72/73 read assistant prompts; OpenSLR 57 French Niger and Gabon;
   WenetSpeech-Wu-Bench). Rule: >= 10 speakers and >= 30 min, otherwise not run (Cameroon, Chad, Congo
   French fall out; no extra clips are drawn from training data to rescue them). Gabon (31.8 min) qualifies.
2. Manifests are hashed before the first call: manifest_main.jsonl sha256
   5b3d948f3cb47c3b56c39af07731eb3fb51bc039954a77f9122aa7d35f422359 (3154 clips),
   manifest_wu.jsonl sha256 08db33b3135a9aa4fd5ab65233082244e2d837a7552748caa358c68e20e2a89f (358 clips).
3. Language mode: forced language for en/es/fr (primary). Wu: both modes on all four models; **auto-detection
   is primary, forced Mandarin is supplementary**; no per-model choice after seeing results. CER only for Wu.
4. Provider settings unchanged from dialect-bench-v1: Scribe tag_audio_events=false, diarize=false,
   no_verbatim=false, no extra parameters; Whisper temperature 0, no prompt; no LongScribe production filters.
5. Text normalisation identical for references and hypotheses (NFKC, casefold, punctuation removal);
   diacritics kept. Digits vs spelled-out numbers are NOT mapped in the primary WER. Secondary metric, rule frozen
   now: hypotheses with digits are converted to words (num2words: en, es, fr) before scoring; reported next to
   the primary WER, never replacing it.
6. Statistics: same bootstrap (seed 20261229 family), speaker-level resampling (recording-level for Wu, where
   speaker ids do not exist; Wu is a separate exploratory analysis and its unit is not speakers). Holm over all
   pairs and strata of this run (6 model pairs per variety). Report percentage-point difference, relative
   reduction and 95% CI. CIs are not Holm-adjusted; p-values are.
7. Supplementary: mean WER per speaker; number of unique reference sentences per OpenSLR variety.
8. OpenSLR 70-73 are labelled "read speech, regional variety" in all output, never mixed with spontaneous
   dialect conversation in one sentence. Population of OpenSLR 57 (military-related recruitment) is not
   representative of a country.
9. FLEURS standard-speech controls (en_us, es_419, fr_fr, cmn_hans_cn) are a separate follow-up
   ("Wave A1-Control") with its own comparison family; the A1 run is not delayed for it.
10. Wording rule: no "best for dialects" claims; results are specific to the recordings, API configurations and
    protocol; a non-significant difference is not equivalence; all results are published whichever model wins.

## Erratum (added at publication, 2026-12-30)
Item 8 above says OpenSLR 57 was recruited for a military-related project. The OpenSLR 57 page instead says the Niger speakers were students in a course for officers and sergeants run by US Army trainers, and the Gabon/CA16 part was recorded during a UN military exercise; the published wording uses that. Wu references are described by the dataset card as manually curated, not ASR-generated; the Wu set mixes Shanghainese, Suzhounese and Mandarin code-mixed speech and has no sub-dialect labels. The rules and results are unchanged.
