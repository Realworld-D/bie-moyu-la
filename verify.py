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
import numpy as np
from presence import person_in_view
from tempfile import TemporaryDirectory
from unittest.mock import patch
from audio_alert import play_alert
mask=np.zeros((192,192),bool)
assert not person_in_view(mask,False)
mask[:,0:25]=True
assert not person_in_view(mask,False)
mask[80:,65:123]=True
assert person_in_view(mask,False)
face=[0,0,100,100,25,30,75,30,66,50,32,70,68,70]
assert pose(face)==D and pose(face,angles(face))==F
with TemporaryDirectory() as folder:
    paths={}
    for event in (D,A):
        file=Path(folder)/(event+'.wav')
        file.write_bytes(melody(event,0))
        paths[event]=str(file)
    with patch('winsound.PlaySound') as output:
        for event in (D,A):
            done=threading.Event()
            output.side_effect=lambda *args:done.set()
            play_alert(event,0,paths,melody)
            assert done.wait(3)
            assert output.call_args.args[0]==decode(paths[event])
        file.unlink()
        done.clear()
        play_alert(A,0,paths,melody)
        assert done.wait(3) and output.call_args.args[0]==melody(A,0)
print('OK')
