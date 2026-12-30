# Limitations

- Two languages, three corpora. Nothing here applies to other languages or dialects.
- Public data: any model may have seen these corpora in training; we cannot tell which did.
- Few speakers in some strata. NB Samtale south-west and west have one speaker each and are
  shown but not interpreted; central has four.
- NPSC is parliamentary speech with regional variety and no dialect label. It is a comparison
  group, not a verified standard-language control.
- SPC_R references are Standard German text, not verbatim dialect. They were produced with Whisper large-v3
  (via WhisperX), corrected with GPT-4o using the official session protocols, and filtered by a
  predicted-BLEU score that itself depends on Whisper. The references may therefore favour Whisper, but the
  size and direction of any bias are unknown. WER here measures agreement with Standard German text, not the
  accuracy of a transcript of the dialect.
- SPC_R unit: the 120 clips come from 120 different parliamentary sittings (84 dates), inferred from the clip
  identifier. The corpus has no speaker identifiers, so one speaker can appear in several sittings and the
  bootstrap interval may be too narrow.
- The two Norwegian corpora differ in topic, style, recording conditions and speakers, so NPSC is not a
  controlled comparison for dialect effects; the benchmark does not show that dialect has no effect.
- Norwegian strata whose reference is written in the other standard (Nynorsk) score worse for
  every model because of spelling; WER measures agreement with the written reference, not
  understanding.
- One run per model and clip. Provider output can change over time.
- Language-detection result (Whisper turbo labels about 15% of short Norwegian clips as another
  language when the language is automatic) was measured on short clips only; the rate on long
  recordings is unmeasured.
- Noise, recording quality and long recordings were not tested (only 20 silence/noise clips).
- Not independent: LongScribe sells a product that uses these models.
- Wave A1: OpenSLR 70-73 and 57 are read speech; OpenSLR 57 speakers were recorded at military courses and exercises (Niger: officers and sergeants; Gabon: a UN exercise) and do not represent a country; Spanish sets repeat prompts (386-425 unique sentences per variety); Wu has no sub-dialect or speaker labels and mixes Wu varieties with Mandarin code-mixing, so it is exploratory and CER-only; public corpora may have been seen in training by any model, possibly to different degrees; resampling speakers does not fully account for repeated prompt sentences; Scribe v2 lower than Whisper large-v3 is an observed difference on these samples, not a general claim; a non-significant difference is not equivalence.
