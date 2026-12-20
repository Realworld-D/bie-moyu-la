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
# A confirmed transition arms a fresh alert, a short glance does not.
t=Timer(defaults,{})
sequence=[D]*100+[F]*4+[D]*90+[A]*80+[D]*100+[F]+[D]*80
hits=[]
for i,raw in enumerate(sequence):
    event=t.tick(i,'today',raw)
    if event is not None:hits.append((i,event))
assert hits==[(65,D),(169,D),(262,A),(339,D)],hits
prefs={'alerts':{D:'shared',A:'old'}}
role_audio(prefs,0)[D]='Doro'
role_audio(prefs,1)[A]='Guga'
assert role_audio(prefs,0)=={D:'Doro',A:'old'}
assert role_audio(prefs,1)=={D:'shared',A:'Guga'}
neutral=np.array([100,50,90,100,120,80,170,80,145,100,130,120,165,120,.9])
center=features(neutral)
deep=neutral.copy()
deep[9]+=6
assert pose(deep)==D and pose(deep,center)==D
mild=neutral.copy()
mild[[5,7,9,11,13]]+=6
mild[9]+=2
assert distinct_nod(center,features(mild))
assert pose(mild,center,features(mild))==D
assert pose(neutral,center,features(mild),True)==F
assert not distinct_nod(center,center)
for event,p,expected in [(D,0,.72),(D,1,.54),(A,0,.54),(A,1,.54)]:
    with wave.open(io.BytesIO(melody(event,p))) as w:
        assert abs(w.getnframes()/w.getframerate()-expected)<.001
t=Timer(dict(defaults,delay=[0,10,10]),{})
for i in range(16):
    event=t.tick(i,'today',D)
    if i<5:assert t.status_text(i).startswith('正在判断')
    elif i<15:assert t.status_text(i)==f'走神 · {15-i} 秒后响'
    assert event==(D if i==15 else None)
assert t.status_text(15)=='走神 · 已提醒'
with patch('winsound.PlaySound',side_effect=RuntimeError('no device')):
    result=play(D,1)
    assert result.wait(2) and not result.success
with patch('winsound.PlaySound') as speaker:
    result=play(D,1)
    assert result.wait(2) and result.success
    speaker.assert_called_once_with(builtin_voice(D,1),winsound.SND_MEMORY)
    for p in (0,1):
        for event in (D,A):
            for prefs,expected in [({},voice_path(event,p).read_bytes()),({event:ELECTRONIC},melody(event,p)),({event:'missing.wav'},builtin_voice(event,p))]:
                speaker.reset_mock()
                result=play(event,p,prefs)
                assert result.wait(2) and result.success
                speaker.assert_called_once_with(expected,winsound.SND_MEMORY)
assert len({builtin_voice(e,p) for e in (A,D) for p in (0,1)})==4
assert builtin_voice(0,1)==melody(0,1)
from types import SimpleNamespace
from unittest.mock import MagicMock
cancel=threading.Event()
devices=[SimpleNamespace(index=0,name='busy'),SimpleNamespace(index=4,name='USB')]
with patch('core.enumerate_cameras',return_value=[]),patch('cv2.VideoCapture') as opening:
    assert scan_devices(cancel)[0]==[]
    opening.assert_not_called()
busy,usb=MagicMock(),MagicMock()
busy.isOpened.return_value=False
usb.read.return_value=(True,np.zeros((240,320,3),np.uint8))
with patch('core.enumerate_cameras',return_value=devices),patch('cv2.VideoCapture',side_effect=[busy,usb]):
    assert scan_devices(cancel)[0]==[(4,'USB',cv2.CAP_DSHOW)]
    busy.release.assert_called_once()
    usb.release.assert_called_once()
with patch('core.enumerate_cameras',return_value=devices[:1]),patch('cv2.VideoCapture',return_value=busy):
    assert '权限' in scan_devices(cancel)[1]
with patch('core.enumerate_cameras',side_effect=[[],devices[1:]]),patch('cv2.VideoCapture',return_value=usb):
    assert scan_devices(cancel)[0]==[(4,'USB',cv2.CAP_MSMF)]
with patch('cv2.VideoCapture',return_value=usb) as opening,patch('core.detector') as model,patch('core.Presence'):
    def frame():
        cancel.set()
        return True,np.zeros((240,320,3),np.uint8)
    usb.read.side_effect=frame
    model.return_value.detect.return_value=(1,None)
    box=[None]
    camera(cancel,box,4,cv2.CAP_MSMF)
    opening.assert_called_once_with(4,cv2.CAP_MSMF)
    assert box[0][2].shape==(240,320,3)
import json
legacy={'day':'2026-12-30','total':[91.1,2.2,3.3]}
history_timer=Timer(defaults,legacy)
history_timer.tick(1,'2026-12-31',None)
assert history_timer.records()=={'2026-12-30':legacy['total']}
history_timer.total=[50,9,0]
history_timer.tick(2,'2027-01-01',None)
history_timer.tick(3,'2027-01-02',None)
history_timer.total=[5,4,3]
restored=Timer(defaults,json.loads(json.dumps(history_timer.snapshot())))
assert restored.records()=={'2026-12-30':legacy['total'],'2026-12-31':[50,9,0],'2027-01-02':[5,4,3]}
restored.tick(4,'2026-12-31',None)
assert restored.total==[50,9,0] and len(restored.records())==3
print('OK')
