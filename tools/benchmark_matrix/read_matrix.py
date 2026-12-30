# Copyright (c) 2026, i2kiselev
# BSD 3-Clause License: see LICENSE in the repository root.
import csv
import json
import re
import sys
from pathlib import Path
from statistics import median,mean
root=Path(__file__).resolve().parent
base=Path(sys.argv[1]).resolve() if __name__=='__main__' and len(sys.argv)>1 else root.parents[1]/'.local/matrix'
sys.path.insert(0,str(root.parent))
import benchmark_live as live

configs={
'B01':('720p DLSS',1,60),
'B02':('720p native',1,240),
'B03':('1440p',2,240),
'B04':('2160p',3,240),
'B05':('720p DLSS',1,240),
}

def read(code,n):
    b=base/code
    path=b/f'run-{n}'
    meta=live.load(b/'metadata.json')
    s=meta['settings']
    label,scale,fps=configs[code]
    expected='dlss' if code in ['B01','B05'] else 'bilinear'
    assert set(s['overrides'])=={f'--fm4_frame_rate={fps}',f'--resolution_scale={scale}',f'--present_effect={expected}','--vulkan_present_mode=immediate'}
    # Keep the original CSV untouched. Only the actual DXGI chain contributes.
    with (path/'capture.csv').open(encoding='utf-8-sig') as f:
        reader=csv.DictReader(f)
        raw=list(reader)
    rows=[x for x in raw if x['Runtime']=='DXGI' and int(x['SwapChainAddress'],16)]
    assert len(raw)-len(rows)<=2 and len(rows)>100
    assert all(x['Runtime']=='Other' and int(x['SwapChainAddress'],16)==0 and float(x['TimeInSeconds'])<.05 for x in raw if x['Runtime']!='DXGI' or not int(x['SwapChainAddress'],16))
    dest=base/'verified'/code/f'run-{n}'
    dest.mkdir(parents=True,exist_ok=True)
    with (dest/'capture.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=reader.fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    window=live.load(path/'window.json')
    log='\n'.join(p.read_text(errors='replace',encoding='utf-8') for p in (path/'state/logs').glob('runtime*.log'))
    gpu,warmup=live.check_game(log,window,s)
    column,r=live.bench.read_csv(dest/'capture.csv')
    assert column=='MsBetweenPresents' and abs(r['duration_s']-s['seconds'])<.35
    assert all(int(x['ProcessID'])==window['pid'] and x['Application']=='fm4_static_recomp.exe' for x in raw)
    rows=rows[-r['frames']:]
    series={'ms':[float(x['msBetweenPresents']) for x in rows]}
    r.update(warmup_s=warmup,dropped=sum(int(x['Dropped']) for x in rows),over_33ms=sum(t>1000/30 for t in series['ms']))
    modes=set(re.findall(r'Created \d+x\d+ swapchain .*?presentation mode (\d+)',log))
    assert modes=={'0'},modes
    assert 'fm4_frame_rate lowered' not in log
    for field in ('present_effect','resolution_scale','vulkan_present_mode'):
        assert field+' comes from the command line' in log
    assert ('DLSS: feature for' in log)==(expected=='dlss')
    sync=sorted(set(row['SyncInterval'] for row in rows))
    present=sorted(set(row['PresentMode'] for row in rows))
    times=series['ms']
    assert abs(1000/mean(times)-r['metrics']['avg_fps'])<1e-6
    assert abs(1000/mean(sorted(times,reverse=True)[:len(times)//100])-r['metrics']['low_1_fps'])<1e-6
    gt=[float(row['msGPUActive']) for row in rows if row.get('msGPUActive','') not in ('NA','','N/A')]
    start=live.load(path/'window.json')['started']
    row=dict(code=code,run=n,start=start,label=label,scale=scale,target=fps,excluded=len(raw)-len(rows),frames=len(times),seconds=r['duration_s'],warmup=r['warmup_s'],
        **r['metrics'],dropped=r['dropped'],over16=sum(t>1000/60 for t in times),over33=r['over_33ms'],sync='/'.join(sync),mode='/'.join(present),gpu=gpu,
        gpu_ms=median(gt) if gt else None,display_hz=s['display_hz'])
    return row,series

if __name__=='__main__':
    for code in configs:
        for n in range(1,6):
            if (base/code/f'run-{n}/window.json').exists():
                try:
                    r,_=read(code,n)
                    print(code,n,' '.join(f'{k}={round(r[k],2) if isinstance(r[k],float) else r[k]}' for k in ['avg_fps','low_1_fps','p99_ms','sync','mode','dropped','gpu_ms']))
                except Exception as e:
                    print(code,n,'ERROR',repr(e))
                    raise
