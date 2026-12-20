import subprocess,psutil,time,sys,os,statistics,json
from pathlib import Path
stage=Path('bench-stage.tmp')
stage.write_text('')
exe=Path(sys.argv[1]).absolute()
t0=time.perf_counter()
proc=subprocess.Popen([str(exe),'--benchmark'],cwd=Path.cwd())
parent=psutil.Process(proc.pid)
seen={}
data={}
while proc.poll() is None and time.perf_counter()-t0<65:
    try:
        now=time.perf_counter()
        name=stage.read_text().strip()
        if name and name not in seen:
            seen[name]=now
            print(name,round(now-t0,2),flush=True)
        if name and not name.startswith('ready') and now-seen[name]<6.7:
            processes=[parent]+parent.children(recursive=True)
            ws=sum(p.memory_info().rss for p in processes)/1048576
            private=sum(p.memory_info().private for p in processes)/1048576
            cpu=sum(sum(p.cpu_times()[:2]) for p in processes)
            data.setdefault(name,[]).append((now,cpu,ws,private))
    except (psutil.Error,OSError):pass
    time.sleep(.16)
assert proc.poll()==0 and len(data)==5
summary=dict(start=round(seen['ready -']-t0,2),size=exe.stat().st_size)
for name,a in data.items():
    summary[name]=[round((a[-1][1]-a[0][1])/(a[-1][0]-a[0][0])*100/os.cpu_count(),3),round(statistics.mean(i[2] for i in a),1),round(max(i[2] for i in a),1),round(statistics.mean(i[3] for i in a),1)]
print(summary,flush=True)
Path(sys.argv[2]).write_text(json.dumps(summary))
