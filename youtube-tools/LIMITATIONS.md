# Limitations (known before testing)

1. **Not independent.** LongScribe designed, ran and published the study and is a participant. Mitigations: public
   registration before ranked runs, fixed award criteria, public raw outputs and scoring code, external AI review of
   the method (not peer review).
2. **Read speech only in the accuracy ranking.** The controlled videos are a static title card plus read speech
   (LibriSpeech audiobooks, FLEURS sentences). Meeting corpora were kept off YouTube for participant privacy, so WER
   says nothing about spontaneous conversation, overlap or noisy rooms. Real conversation (three US government
   videos) is tested for function only, without WER. Real YouTube content also has music, effects and mixed
   languages. Results describe these videos.
3. **Corpora may be in training data.** LibriSpeech and FLEURS are public and widely used to train speech
   models, which can make WER look better than on new audio, possibly unequally across products.
4. **Small sample.** 10 no-caption videos (7 English, 3 of them long; 7 in the main ~10-minute accuracy set). Bootstrap intervals over videos are wide; close results are
   reported as ties.
5. **Unlisted videos on a new channel.** Some tools may treat unlisted or new-channel videos differently from popular
   public videos. The pilot used public videos to check the workflow, but not this effect systematically.
6. **One tester, one country (Poland), one browser, one account per product.** Free limits, prices and paywalls can
   differ by region, account age and time. Every observation is dated.
7. **Mechanism is inferred, not seen.** "Returned a transcript for a video with no caption track" does not say
   which speech model was used. Products can change models without notice.
8. **Timing is an upper bound** where a product polls or the browser throttles background tabs.
9. **Free quotas shape coverage.** Products with small free limits will have fewer runs; this is a finding about
   the free plan, not a failure of accuracy. No extra accounts are created to work around limits.
10. **Tester-side blocks.** Bot checks and popup-based sign-in that the automated tester cannot complete are
    recorded as `blocked_tester_action`, not as product failures; such products may be under-tested.
11. **References.** LibriSpeech references are upper-case without punctuation; FLEURS references are the raw
    sentence text. Normalization removes
    case and punctuation; English number words are normalized by the Whisper English normalizer.
