# Copyright (c) 2026, i2kiselev
# BSD 3-Clause License: see LICENSE in the repository root.
from read_matrix import *
import zipfile,io,math
import read_matrix
if len(sys.argv)>1:
    base=read_matrix.base=Path(sys.argv[1]).resolve()
out=base/'reports'
out.mkdir(exist_ok=True)
allrows=[]
excluded=[]
data=[]
hw=None
ids=set()
for code,(label,scale,target) in configs.items():
    b=base/code
    meta=live.load(b/'metadata.json')
    if hw is None:
        hw=meta['hardware']
    assert hw==meta['hardware']
    samples=[]
    for n in sorted(int(p.parent.name[4:]) for p in b.glob('run-*/window.json')):
        row,series=read(code,n)
        folder=b/f'run-{n}'
        assert row['sync']=='0'
        rows=list(csv.DictReader((folder/'capture.csv').open(encoding='utf-8-sig')))
        if row['mode']!='Hardware Composed: Independent Flip' or {x['AllowsTearing'] for x in rows if x['Runtime']=='DXGI'}!={'1'}:
            excluded.append(row)
            continue
        assert row['gpu']==hw['adapters'][0]['Name']
        assert row['start'] not in ids
        ids.add(row['start'])
        row['tearing_allowed']=1
        row['fps_below_100_pct']=100*sum(v>10 for v in series['ms'])/row['frames']
        row['median_gpu_active_ms']=row.pop('gpu_ms')
        row['attempt']=n
        row['run']=len(samples)+1
        allrows.append(row)
        samples.append(dict(stats=row,ms=series['ms']))
    assert len(samples)==3,(code,len(samples))
    med={key:median(x['stats'][key] for x in samples) for key in ('avg_fps','low_1_fps','median_ms','p99_ms','median_gpu_active_ms','fps_below_100_pct')}
    for key in ('avg_fps','low_1_fps','p99_ms'):
        values=[x['stats'][key] for x in samples]
        med[key+'_range']=[min(values),max(values)]
        med[key+'_spread']=100*(max(values)-min(values))/med[key]
    data.append(dict(code=code,label=label,target=target,median=med,samples=samples))

def write_csv(rows,filename):
    with (out/filename).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)))
        w.writeheader()
        for r in rows:
            w.writerow({k:round(v,5) if isinstance(v,float) else v for k,v in r.items()})
write_csv(allrows,'FM4-matrix-runs.csv')
summary=[]
for d in data:
    med=d['median']
    summary.append(dict(code=d['code'],label=d['label'],target=d['target'],**{k:v for k,v in med.items() if not isinstance(v,list)}))
    print(d['code'],{k:round(v,2) for k,v in summary[-1].items() if isinstance(v,float)})
print('intervals',sum(r['frames'] for r in allrows),'seconds',sum(r['seconds'] for r in allrows))
payload=json.dumps(dict(hw=hw,configs=data,excluded=excluded),allow_nan=False,separators=(',',':')).replace('<',r'\u003c')
page=(root/'matrix-template.html').read_text(encoding='utf-8')
(out/'FM4-scaling.html').write_text(page.replace('__DATA__',payload),encoding='utf-8')
with zipfile.ZipFile(out/'FM4-matrix-data.zip','w',zipfile.ZIP_DEFLATED) as z:
    z.write(out/'FM4-matrix-runs.csv','runs.csv')
    z.writestr('summary.json',json.dumps(dict(hardware=hw,summary=summary),indent=2))
    for code in configs:
        z.write(base/code/'metadata.json',f'{code}/metadata.json')
        for row in [r for r in allrows if r['code']==code]:
            n=row['attempt']
            z.write(base/code/f'run-{n}/capture.csv',f"{code}/run-{row['run']}.csv")
    z.writestr('excluded.json',json.dumps(excluded,indent=2))
    for row in excluded:
        code,n=row['code'],row['run']
        z.write(base/code/f'run-{n}/capture.csv',f'excluded/{code}-attempt-{n}.csv')
    z.writestr('README.txt','Original PresentMon CSVs for the 15 accepted samples. Keep DXGI rows with nonzero SwapChainAddress. Durations are msBetweenPresents in milliseconds. Run IDs in runs.csv match filenames. Attempt numbers record collection order within each configuration. Metadata graphics entries come from the copied launcher settings. The overrides array takes precedence. Excluded attempts switched to composed presentation. All reported medians use only independent-flip samples. See the interactive report for methods.')
