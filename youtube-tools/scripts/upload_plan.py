#!/usr/bin/env python3
"""Write upload_plan.csv: what to upload to the dedicated channel and how to set captions (PROTOCOL §4-5).

Usage: python upload_plan.py <dataset_manifest.json> <upload_plan.csv>
"""
from __future__ import annotations

import csv
import json
import sys

CAPTION_ACTION = {
    "none": "After YouTube finishes processing: Subtitles > delete/unpublish the automatic track; verify with caption_state.py that manual=[] and auto=[]",
    "auto": "Leave YouTube automatic captions as generated; upload nothing; verify auto track exists and manual=[]",
    "human": "Upload <id>.srt as English/Spanish/... subtitles (language = video language); unpublish automatic track; verify manual=[lang]",
}
CREDIT = {
    "LibriSpeech ASR corpus": "LibriSpeech ASR corpus (Panayotov et al., 2015), https://www.openslr.org/12, licence CC BY 4.0",
    "AMI Meeting Corpus": "AMI Meeting Corpus (University of Edinburgh et al.), https://groups.inf.ed.ac.uk/ami/corpus/, licence CC BY 4.0",
    "FLEURS": "FLEURS (Conneau et al., 2022, Google), https://huggingface.co/datasets/google/fleurs, licence CC BY 4.0",
}


def main(src: str, dst: str) -> int:
    videos = json.loads(open(src, encoding="utf-8").read())["videos"]
    with open(dst, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["video_id", "file", "title", "description", "visibility", "made_for_kids", "caption_state",
                    "caption_action", "srt_file", "mp4_sha256"])
        for v in videos:
            vid = v["video_id"]
            title = f"{vid}: LongScribe YouTube transcription benchmark 2026 (test video)"
            desc = (f"Test video {vid} for the LongScribe YouTube Transcription Tools Benchmark 2026. Not original "
                    f"content. Audio: {CREDIT[v['source']['corpus']]}. Changes: excerpts concatenated or cut, "
                    "converted to video with a static title card. Protocol and data: "
                    "https://github.com/PawmelMeller/longscribe-benchmarks/tree/main/youtube-tools")
            w.writerow([vid, f"{vid}.mp4", title, desc, "unlisted", "no", v["caption_state"],
                        CAPTION_ACTION[v["caption_state"]], f"{vid}.srt" if v["caption_state"] == "human" else "",
                        v.get("mp4_sha256", "")])
    return 0


if __name__ == "__main__":
    raise SystemExit(main(*sys.argv[1:3]))
