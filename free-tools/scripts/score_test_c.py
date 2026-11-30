import sys,json,re,pathlib,jiwer
sys.path.insert(0,"scripts"); import transcription_metrics as tm
man=json.load(open("test-c/test_c_manifest.json",encoding="utf-8"))["files"]
key,path=sys.argv[1],sys.argv[2]
ref=tm.normalize_text(" ".join(u["raw_transcription"] for u in man[key]["utterances"]))
srt=pathlib.Path(path,"export.srt").read_text(encoding="utf-8")
hyp=tm.normalize_text(" ".join(l for l in srt.splitlines() if l.strip() and not re.fullmatch(r"\d+",l.strip()) and "-->" not in l))
o=jiwer.process_words(ref,hyp)
r=dict(wer=round(o.wer,4),S=o.substitutions,D=o.deletions,I=o.insertions,N=len(ref.split()),hyp_words=len(hyp.split()))
print(r); json.dump(r,open(path+"/score.json","w"))
