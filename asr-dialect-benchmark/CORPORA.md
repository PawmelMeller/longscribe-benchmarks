# Corpora

| Corpus | Used for | Licence | Source |
|---|---|---|---|
| NB Samtale (test split) | Norwegian conversations, five dialect areas | CC0 | Norwegian Language Bank (Språkbanken, National Library of Norway) |
| NPSC (Norwegian Parliamentary Speech Corpus) | Norwegian parliamentary speech | CC0 | Norwegian Language Bank (Språkbanken) |
| SPC_R (test split) | Bernese Swiss German | CC BY 4.0 (attribution required) | Swiss Parliaments Corpus Re-Imagined (SPC_R), https://huggingface.co/datasets/i4ds/spc_r |
| OpenSLR 70, 71, 72, 73 (Nigerian English; Chilean, Colombian, Peruvian Spanish) | Wave A1, read speech | CC BY-SA 4.0 | https://www.openslr.org/70/ to /73/ (Google) |
| OpenSLR 57 (African Accented French; Niger and Gabon subsets) | Wave A1, read speech | Apache 2.0 | https://www.openslr.org/57/ |
| WenetSpeech-Wu-Bench (ASR task) | Wave A1, exploratory Wu | Apache 2.0 | WenetSpeech-Wu-Bench release (ASR parquet) |

Audio and reference transcripts are not redistributed in this repository. Cite the original
corpus papers when you use the data. Licences were taken from each corpus's official download
page at the time of the run; verify them before reuse.

## Attribution and changes (SPC_R, CC BY 4.0)
SPC_R ("Swiss Parliaments Corpus Re-Imagined") was curated by Vincenzo Timmel and colleagues at the
Institute for Data Science (I4DS), FHNW, and is released under CC BY 4.0
(https://huggingface.co/datasets/i4ds/spc_r). Its authors ask users to cite the paper (Timmel,
Vogel, Perruchoud and Kakooee, 2025, arXiv:2506.07726) and to acknowledge I4DS FHNW for data
preparation; we do so here.

Changes: we sampled clips from the test split and scored model output against its Standard German
reference transcripts after normalisation (case folding, punctuation removal). No audio or
transcript is redistributed here. According to the dataset card, the references were produced
with Whisper large-v3 (via WhisperX), then corrected with GPT-4o using the official session
protocols and filtered by a predicted-BLEU score. They are therefore Standard German text, not a
verbatim transcript of the dialect, and they favour Whisper; see `LIMITATIONS.md`.

Licence note: the dataset card describes the licence as "CC BY 4.0 ... with attribution & share-alike"; CC BY 4.0 itself has no share-alike clause. We treat the data as CC BY 4.0 (the licence tag on the card) and only aggregate metrics and per-clip error counts are published here. The authors have not been contacted about the inconsistency.
