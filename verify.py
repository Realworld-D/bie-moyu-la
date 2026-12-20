from core import *
t=Timer(defaults,{})
events=[]
for i,s in enumerate([F]*10+[D]*70+[A]*75+[F]*4):
    e=t.tick(i,'today',s)
    if e is not None:events.append((i,e))
assert events==[(75,D),(148,A)],events
assert sum(t.total)==156
t.tick(160,'next',F)
assert sum(t.total)==0
events=[]
for i in range(36100):
    e=t.tick(161+i,'next',F)
    if e is not None:events.append(e)
assert events==list(range(5))
for e in events+[D,A]:
    assert melody(e,0).startswith(b'RIFF')
t=Timer(dict(defaults,confirm=[1,2,3],delay=[0,0,4]),{})
assert [t.tick(i,'x',D) for i in range(4)]==[None,None,D,None]
assert [t.tick(i,'x',A) for i in range(4,13)]==[None]*7+[A,None]
print('OK')
