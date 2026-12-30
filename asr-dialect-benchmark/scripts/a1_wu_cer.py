import sys, re, random, json
from pathlib import Path
from collections import defaultdict
sys.path.insert(0, r"C:/Users/Admin/.claude-worktrees/hygiene-1229/docs/public-release/asr-dialect-benchmark")
import benchmarking.dialect_benchmark as b
from benchmarking.transcription_metrics import character_error_stats
from zhconv import convert
SP = Path(r"C:/Users/Admin/AppData/Local/Temp/claude/s/315404417464/scratchpad")
M=["di-whisper-turbo","di-whisper-v3","scribe-v2","scribe-v3"]
norm=lambda t: re.sub(r"\s+","",convert(b.clean_text(t,"zh"),"zh-cn"))
clips=b.load_manifest(SP/"packA1/data/manifest_wu.jsonl")
out={}
for mode in ["auto","forced"]:
    S={}
    for m in M:
        rows=[]
        for c in clips:
            h,f,_=b.load_hypothesis(SP/"resA1/cache-wu",b.MODELS[m],c,mode)
            st=character_error_stats(norm(c.reference),norm(h))
            rows.append((st.errors,st.reference_units))
        S[m]=rows
    res={"cer":{m:sum(e for e,_ in S[m])/sum(n for _,n in S[m]) for m in M},"pairs":{}}
    for base in M:
        for ch in M:
            if base==ch: continue
            rng=random.Random(20261229); n=len(clips); d=[]
            for _ in range(10000):
                idx=[rng.randrange(n) for _ in range(n)]
                T=sum(S[base][i][1] for i in idx)
                d.append((sum(S[base][i][0] for i in idx)-sum(S[ch][i][0] for i in idx))/T)
            d.sort()
            p=res["cer"][base]-res["cer"][ch]
            res["pairs"][f"{base}>{ch}"]=[p,d[249],d[9749]]
    out[mode]=res
json.dump(out,open(SP/"wu_a1.json","w"),indent=1)
for mode in out:
    print(mode,{m:round(v*100,1) for m,v in out[mode]["cer"].items()})
    for k in ["di-whisper-v3>scribe-v2","di-whisper-v3>scribe-v3","di-whisper-turbo>scribe-v3"]:
        v=out[mode]["pairs"][k]; print("  ",k,[round(x*100,1) for x in v])
