import sys, re, random, json
from pathlib import Path
from collections import defaultdict
sys.path.insert(0, r"C:/Users/Admin/.claude-worktrees/hygiene-1229/docs/public-release/asr-dialect-benchmark")
import benchmarking.dialect_benchmark as b
from num2words import num2words
SP = Path(r"C:/Users/Admin/AppData/Local/Temp/claude/s/315404417464/scratchpad")
M = ["di-whisper-turbo","di-whisper-v3","scribe-v2","scribe-v3"]
LANG = {"en":"en","es":"es","fr":"fr"}
def digits(t, lang):
    def r(m):
        try: return num2words(int(m.group(0)), lang=LANG[lang[:2]])
        except Exception: return m.group(0)
    return re.sub(r"\d+", r, t) if lang[:2] in LANG else t
def run(manifest, cache, mode):
    clips = b.load_manifest(SP/"packA1/data"/manifest)
    out = {}
    for m in M:
        spec = b.MODELS[m]; sc=[]; sc2=[]
        for c in clips:
            h,f,_ = b.load_hypothesis(SP/"resA1"/cache, spec, c, mode)
            sc.append(b.score_clip(c,h,f)); sc2.append(b.score_clip(c,digits(h,c.language),f))
        out[m]=(sc,sc2)
    return clips,out
def boot(base, chal, key, tot, it=10000, seed=20261229):
    cells=defaultdict(lambda:[0,0,0])
    for x,y in zip(base,chal):
        c=cells[x.speaker_key]; c[0]+=getattr(x,key); c[1]+=getattr(y,key); c[2]+=getattr(x,tot)
    sp=list(cells); rng=random.Random(seed)
    def pair(rows):
        T=sum(r[2] for r in rows); return (sum(r[0] for r in rows)/T, sum(r[1] for r in rows)/T)
    p=pair(list(cells.values())); d=[]
    for _ in range(it):
        q=pair([cells[sp[rng.randrange(len(sp))]] for _ in sp]); d.append(q[0]-q[1])
    d.sort(); return p, d[int(.025*(it-1))], d[int(.975*(it-1))]
res={}
clips,o = run("manifest_main.jsonl","cache-main","forced")
strata=sorted({c.stratum for c in clips})
for s in strata:
    for m in M:
        sc,sc2=o[m]; ss=[x for x in sc if x.stratum==s]; s2=[x for x in sc2 if x.stratum==s]
        spk=defaultdict(lambda:[0,0])
        for x in ss: spk[x.speaker_key][0]+=x.word_errors; spk[x.speaker_key][1]+=x.ref_words
        mean_spk=sum(a/t for a,t in spk.values() if t)/len(spk)
        wer=sum(x.word_errors for x in ss)/sum(x.ref_words for x in ss)
        wer2=sum(x.word_errors for x in s2)/sum(x.ref_words for x in s2)
        res[(s,m)]=(wer,wer2,mean_spk,len(spk))
print("STRATUM | model | WER | WER digits->words | mean per-speaker WER | speakers")
for (s,m),v in res.items(): print(f"{s} | {m} | {v[0]*100:.1f} | {v[1]*100:.1f} | {v[2]*100:.1f} | {v[3]}")
print("\nSCRIBE v2 vs WHISPER large-v3 (pp diff, rel, 95% CI)")
for s in strata:
    ss=lambda m:[x for x in o[m][0] if x.stratum==s]
    p,lo,hi=boot(ss("di-whisper-v3"),ss("scribe-v2"),"word_errors","ref_words")
    print(f"{s}: v3 {p[0]*100:.1f} -> scribe2 {p[1]*100:.1f}; diff {(p[0]-p[1])*100:.1f} pp [{lo*100:.1f},{hi*100:.1f}], rel {(p[0]-p[1])/p[0]*100:.0f}%")
print("\nWU CER (recording bootstrap)")
for mode in ["auto","forced"]:
    clips,o = run("manifest_wu.jsonl","cache-wu",mode)
    cer={m:sum(x.char_errors for x in o[m][0])/sum(x.ref_chars for x in o[m][0]) for m in M}
    print(mode,{m:round(v*100,1) for m,v in cer.items()})
    for base in ["di-whisper-v3","di-whisper-turbo"]:
        for ch in ["scribe-v2","scribe-v3"]:
            p,lo,hi=boot(o[base][0],o[ch][0],"char_errors","ref_chars")
            print(f"  {base} -> {ch}: diff {(p[0]-p[1])*100:.1f} pp [{lo*100:.1f},{hi*100:.1f}]")
