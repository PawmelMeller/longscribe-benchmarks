# Limitations

1. **Small sample.** Wave 1 has 6 recordings (about 21 minutes of audio, 3 controlled and 3 natural). With 6
   recordings no difference between products can be called statistically established; results are descriptive.
   Bootstrap intervals over 6 recordings are wide and themselves unstable.
2. **Controlled mixtures are not conversations.** C recordings place read audiobook utterances on a timeline. Turn
   taking, prosody and overlap are artificial; they test the mechanics (speaker change, count, level, noise, return)
   but not conversational behaviour. They are always labelled "controlled synthetic mixture of real speech".
3. **Natural recordings are meetings.** N recordings are AMI/ICSI headset-mix meeting excerpts recorded around
   2000-2005, not podcasts or interviews. Headset mixes are cleaner than a single room microphone.
4. **Reference boundaries.** C references count pauses inside an utterance as speech; N references are word
   intervals merged over gaps <= 0.25 s, with interpolated times for about 11% of ICSI words. DER at collar 0 is
   sensitive to these conventions; the 0.25 s collar and no-overlap variants are reported for that reason.
5. **Speaker count definition.** A participant with a single word in the window counts as a speaker. Products may
   reasonably ignore a one-word speaker; the secondary count (speakers with >= 5 s) is reported alongside.
6. **Approximate segments.** Products that export paragraph or subtitle times (T2) get `DER_approx`, which mixes
   diarization errors with coarse timing. It is never compared with T1 DER.
7. **Access, not quality, decides who is tested.** Free-plan limits, export locks, reserved allowances and the ban on
   new accounts and payments exclude several well-known products (statuses in `eligibility_matrix.csv`). A missing
   product says nothing about its quality.
8. **Plans.** Results describe the plan and date tested. They are not transferred to other plans of the same product.
9. **Training-data contamination** cannot be excluded for any system (PRIOR_KNOWLEDGE.md item 5).
10. **Local reference class on CPU.** Open-source tools ran with default settings on CPU; GPU builds or tuned
    settings can give different results. These tools are not consumer apps and are never ranked with them.
11. **Conflict of interest.** LongScribe publishes the study and uses pyannote and NVIDIA Sortformer models in its
    product. LongScribe has no wave-1 consumer result.
12. **English only.** Polish, Spanish and German are not covered in wave 1.
13. **Second implementation scope.** pyannote.metrics and MeetEval recompute only published hypotheses (local
    tools, C-recording text). Consumer exports are not redistributed, so their scores can be re-checked only by
    re-running the products or on request.
14. **Word-timed meeting references (observed 2026-12-06, after the first outputs; no rule changed).** Meeting
    references are built from word times (ICSI partly interpolated) with gaps above 0.25 s left as non-speech. On the
    ICSI recordings most "false alarm" time of the first pyannote outputs lies within 0.5 s of reference speech
    (N2-1: 34.0 of 37.2 s; N56-2: 29.5 of 30.2 s), i.e. at turn edges and short pauses, not in unannotated talk. This
    raises collar-0 DER on N recordings for every product alike; the collar-0.25 s figures are reported beside it.
15. **Withdrawn recording.** N56-1 was withdrawn after the freeze because its source audio is silent for most of the
    window (DEVIATIONS.md D-6); the 5-6 speaker natural slot is N56-2 (5 speakers), so wave 1 has no natural
    recording with 6 speakers.
16. **WhisperX is scored at segment level (found in review 2026-12-07).** The runner saved one speaker label per
    WhisperX segment (a sentence, sometimes more than 20 s) and did not save the word-level speaker labels that
    WhisperX also produces. A segment that spans two speakers is therefore charged to one of them. WhisperX DER, JER
    and cpWER here describe segment-level output; word-level output may score differently. It was not re-run.
17. **Speaker count and one-word speakers.** N4-1 has 4 speakers with at least one word and 3 with at least 5 s of
    speech (`n_ref_speakers_5s` in `results/scores.csv`).
