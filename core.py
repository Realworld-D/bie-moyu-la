import time, datetime, math, wave, io, struct, winsound, threading
from pathlib import Path
import cv2
from presence import Presence
from cv2_enumerate_cameras import enumerate_cameras
from audio_alert import play_alert,decode

F,D,A='专注','走神','离开'
limits=[3600*h for h in (1,3,5,8,10)]
defaults=dict(pet=0,confirm=[2,5,8],delay=[0,60,60],sound=True,cam=0)

def role_audio(cfg,pet):
    # Copy the old shared preferences once per character.
    return cfg.setdefault('role_alerts',{}).setdefault(str(pet),dict(cfg.get('alerts',{})))

class Timer:
    def __init__(self,cfg,data):
        self.cfg=cfg
        self.history=dict(data.get('history',{}))
        self.day=data.get('day')
        self.total=data.get('total',[0.,0.,0.])
        self.reset()
    def records(self):
        rows=self.history.copy()
        if self.day and any(self.total):
            rows[self.day]=self.total.copy()
        return rows
    def snapshot(self):
        return dict(day=self.day,total=self.total.copy(),history=self.history.copy(),cfg=self.cfg)
    def reset(self):
        self.state=self.raw=None
        self.since=self.start=self.last=None
        self.alerted=False
    def status_text(self,t):
        if self.raw is None:return ''
        if self.state!=self.raw:
            wait=self.cfg['confirm'][[F,D,A].index(self.raw)]
            left=max(1,math.ceil(wait-(t-self.since)))
            return f'正在判断 · {self.raw} {left} 秒'
        if self.state==F:return F
        if not self.cfg['sound']:return self.state+' · 已静音'
        if self.alerted:return self.state+' · 已提醒'
        delay=self.cfg['delay'][[F,D,A].index(self.state)]
        return f'{self.state} · {max(1,math.ceil(delay-(t-self.start)))} 秒后响'

    def tick(self,t,day,raw):
        if day!=self.day:
            if self.day and any(self.total):
                self.history[self.day]=self.total.copy()
            self.day=day
            self.total=self.history.pop(day,[0.,0.,0.])
            self.reset()
        if raw is None:
            self.reset()
            return
        dt=0 if self.last is None else t-self.last
        if dt>3:
            self.reset()
            dt=0
        self.last=t
        if raw!=self.raw:
            self.raw=raw
            self.since=t
        event=None
        if self.state:
            i=[F,D,A].index(self.state)
            old=self.total[i]
            self.total[i]+=dt
            if i==0:
                for n,h in enumerate(limits):
                    if old<h<=self.total[i]: event=n
        if raw!=self.state and t-self.since>=self.cfg['confirm'][[F,D,A].index(raw)]:
            self.state=raw
            self.start=t
            self.alerted=False
        if self.state in (D,A) and self.state==raw and not self.alerted:
            if t-self.start>=self.cfg['delay'][[F,D,A].index(raw)]:
                self.alerted=True
                event=self.state
        return event

def angles(face):
    x,y,w,h,ex,ey,fx,fy,nx,ny,mx,my,kx,ky=face[:14]
    span=max(1,abs(fx-ex))
    pitch=(ny-(ey+fy)/2)/max(1,(my+ky-ey-fy)/2)
    return float((nx-(ex+fx)/2)/span),float(pitch)

def features(face):
    yaw,pitch=angles(face)
    eye_y=float(face[5]+face[7])/2
    height=max(float(face[3]),1)
    return yaw,pitch,(eye_y-face[1])/height,eye_y,height

def nod_vector(sample,center):
    # Scale changes relative to the baseline face, in units of typical movement.
    return ((sample[1]-center[1])/.115,
            (sample[2]-center[2])/.075,
            (sample[3]-center[3])/max(1,center[4])/.18)

def distinct_nod(center,down):
    v=nod_vector(down,center)
    return sum(a*a for a in v)>.55 and (v[0]>.35 or v[1]>.35 or v[2]>.75)

def looking_down(sample,center,down=None,held=False):
    center=center or (0,.49)
    limit=.78 if held else 1.
    if sample[1]-center[1]>.115*limit:return True
    if len(center)<5:return False
    v=nod_vector(sample,center)
    if v[1]>.85*limit and (v[0]>.25 or v[2]>.45):return True
    if down is not None:
        ref=nod_vector(down,center)
        # Compare with the user's example, limiting the effect of a change in seat height.
        weights=(1,1,.3)
        length=sum(w*r*r for w,r in zip(weights,ref))
        dot=sum(w*r*x for w,r,x in zip(weights,ref,v))
        if length>.12 and dot>limit*.58*length:return True
    return False

def pose(face,center=None,down=None,held=False):
    sample=features(face)
    dx,dy=(center or (0,.49))[:2]
    turned=abs(face[6]-face[4])<face[2]*.26
    return D if (turned or abs(sample[0]-dx)>.29 or sample[1]-dy<-.27
                 or looking_down(sample,center,down,held)) else F

def detector():
    model=Path(__file__).with_name('face.onnx')
    return cv2.FaceDetectorYN.create('onnx',model.read_bytes(),b'',(320,240),.68)

camera_lock=threading.Lock()
def scan_devices(cancel):
    """Keep the native index and backend together, including gaps in the list."""
    with camera_lock:
        present=False
        for api in (cv2.CAP_DSHOW,cv2.CAP_MSMF):
            found=[]
            try:devices=enumerate_cameras(api)
            except (OSError,RuntimeError,cv2.error):continue
            for device in devices:
                if cancel.is_set():return [],''
                present=True
                cap=None
                try:
                    cap=cv2.VideoCapture(device.index,api)
                    if cap.isOpened():
                        ok,frame=cap.read()
                        if ok and frame is not None and frame.size:
                            found.append((device.index,device.name,api))
                        del frame
                except (OSError,RuntimeError,cv2.error):
                    continue
                finally:
                    if cap is not None:cap.release()
            if found:return found,''
        return [],'无法读取画面，请检查占用和权限' if present else '未检测到摄像头，请连接后重试'

def camera(stop,box,index,backend):
    with camera_lock:
        if not stop.is_set(): capture(stop,box,index,backend)

def capture(stop,box,index,backend):
    cap=None
    try:
        cv2.setNumThreads(2)
        net=detector()
        presence=None
        cap=cv2.VideoCapture(index,backend)
        if not cap.isOpened():raise RuntimeError()
        while not stop.is_set():
            started=time.monotonic()
            ok,img=cap.read()
            if not ok: raise RuntimeError()
            img=cv2.resize(img,(320,240))
            faces=net.detect(img)[1]
            face=None if faces is None else max(faces,key=lambda f:f[2]*f[3])
            if face is None:
                if presence is None:presence=Presence()
                raw=D if presence.check(img,time.monotonic()) else A
            else:
                if presence is not None:
                    presence.present=True
                    presence.next_check=0
                raw=pose(face)
            box[0]=(time.monotonic(),raw,img,face)
            stop.wait(max(0,.1-(time.monotonic()-started)))
    except Exception:
        box[0]=(time.monotonic(),'摄像头不可用',None,None)
    finally:
        if cap is not None: cap.release()

def melody(event,pet):
    if event==A: notes=[660,494,392]
    elif event==D: notes=[880,660,880,660] if not pet else [523,659,784]
    else: notes=[523,659,784,1047,988,1175,1319,1568][:4+event]
    b=io.BytesIO()
    with wave.open(b,'wb') as wav:
        wav.setparams((1,2,22050,0,'NONE','NONE'))
        for hz in notes:
            samples=[]
            for i in range(3969):
                t=i/22050
                a=math.sin(2*math.pi*hz*t)
                samples.append(int(9500*a*min(1,t*150)*math.exp(-19*t)*(1-i/3969)))
            wav.writeframes(struct.pack('<3969h',*samples))
    return b.getvalue()

ELECTRONIC=':tone:'
def voice_path(event,pet):
    who='guga' if pet else 'doro'
    kind='distracted' if event==D else 'away'
    return Path(__file__).parent/'voices'/f'{who}-{kind}.wav'

def builtin_voice(event,pet):
    if event in (D,A):
        try:return voice_path(event,pet).read_bytes()
        except OSError:pass
    return melody(event,pet)

def play(event,pet,paths=None):
    if paths and paths.get(event)==ELECTRONIC:
        return play_alert(event,pet,{},melody)
    return play_alert(event,pet,paths or {},builtin_voice)
