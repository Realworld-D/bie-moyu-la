"""Local recording, enabled explicitly per application run."""
import tempfile
import os
import subprocess
from pathlib import Path
import numpy as np
import datetime
import shutil
import time
import wave
import cv2
import miniaudio

FPS=10
SEGMENT=600

def check_folder(folder):
    folder.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=folder) as file:
        file.write(b'check')
        file.flush()
    if shutil.disk_usage(folder).free<256*1024*1024:
        raise OSError('录制目录可用空间不足 256 MiB')

def open_video(folder,name,size):
    # OpenCV's narrow Windows path API needs a relative ASCII filename.
    # The UI thread opens the writer synchronously. Restore cwd immediately.
    previous=Path.cwd()
    try:
        os.chdir(folder)
        return cv2.VideoWriter(name,cv2.CAP_MSMF,cv2.VideoWriter_fourcc(*'H264'),FPS,size)
    finally:
        os.chdir(previous)

def microphones():
    return miniaudio.Devices().get_captures()

def mux(video,audio):
    # Replace only our own silent video, after successful encoding.
    ffmpeg=Path(r'C:\ffmpeg\bin\ffmpeg.exe')
    if not ffmpeg.is_file():
        ffmpeg=shutil.which('ffmpeg.exe')
    if not ffmpeg:raise RuntimeError('未找到 FFmpeg，音视频已分开保存。')
    tmp=video.with_suffix('.joining.mp4')
    subprocess.run([str(ffmpeg),'-nostdin','-n','-v','error','-i',str(video),'-i',str(audio),
        '-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-b:a','128k',
        '-movflags','+faststart',str(tmp)],check=True,timeout=90,
        creationflags=subprocess.CREATE_NO_WINDOW,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
    # Decode the whole audio track and compare its timeline to the source.
    with wave.open(str(audio),'rb') as source:
        duration=source.getnframes()/source.getframerate()
    result=subprocess.run([str(ffmpeg),'-nostdin','-v','error','-xerror','-i',str(tmp),
        '-map','0:a:0','-vn','-progress','pipe:1','-f','null','-'],check=True,timeout=90,
        creationflags=subprocess.CREATE_NO_WINDOW,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    lengths=[int(line[12:])/1e6 for line in result.stdout.splitlines()
             if line.startswith(b'out_time_us=') and line[12:].isdigit()]
    if not lengths or duration<=0 or lengths[-1]<=0 or abs(lengths[-1]-duration)>.08:
        raise RuntimeError('合成音轨时长校验失败')
    os.replace(tmp,video)

class Recorder:
    def __init__(self,folder):
        self.folder=folder
        self.device_name=''
        self.warning=''
        self.peak=0
        self.pair=None
        self.input_device=miniaudio.CaptureDevice
        self.video=self.wav=self.mic=None
        self.failed=''
        self.active=False
        self.audio_error=False
    def start(self,img,video,audio,now):
        self.folder.mkdir(parents=True,exist_ok=True)
        self.check_space(now)
        tag=datetime.datetime.now().strftime('%Y-%m-%d_%H-%M-%S_%f')
        self.peak=0
        if video:
            name=tag+'.mp4'
            self.video=open_video(self.folder,name,(img.shape[1],img.shape[0]))
            if not self.video.isOpened():raise RuntimeError('视频编码器不可用')
        if audio:
            device_id=None
            if self.device_name:
                device_id=next((d['id'] for d in microphones() if d['name']==self.device_name),None)
                if device_id is None:raise RuntimeError('所选麦克风已断开，请重新选择。')
            self.mic=self.input_device(device_id=device_id,nchannels=1,sample_rate=44100,buffersize_msec=80)
            self.wav=wave.open(str(self.folder/(tag+'.wav')),'wb')
            self.wav.setparams((1,2,44100,0,'NONE','NONE'))
            self.audio_error=False
            self.stream=self.samples()
            next(self.stream)
            self.mic.start(self.stream)
            if video:self.pair=(self.folder/name,self.folder/(tag+'.wav'))
        self.frames=0
        self.start_time=time.monotonic()
        self.active=True
    def samples(self):
        while True:
            chunk=yield
            if chunk:
                samples=np.frombuffer(chunk,dtype='<i2')
                self.peak=max(abs(int(samples.min())),abs(int(samples.max())))
            try:self.wav.writeframes(chunk)
            except (OSError,wave.Error):
                self.audio_error=True
                return
    def check_space(self,now):
        if shutil.disk_usage(self.folder).free<256*1024*1024:
            raise RuntimeError('磁盘空间不足')
        self.check_at=now+3
    def update(self,img,video,audio,now):
        if self.failed or not (video or audio):return
        try:
            if self.active and now-self.start_time>=SEGMENT:
                self.close()
                if self.failed:return
            if not self.active:self.start(img,video,audio,now)
            if self.audio_error:raise RuntimeError('录音写入失败')
            if now>=self.check_at:self.check_space(now)
            if self.video is not None:
                target=max(1,int((now-self.start_time)*FPS)+1)
                if target-self.frames>FPS*4:
                    self.close()
                    return
                while self.frames<target:
                    self.video.write(img)
                    self.frames+=1
        except Exception as exc:
            self.close()
            self.failed=str(exc) if type(exc) is RuntimeError else '请检查麦克风权限、编码器和保存位置'
    def close(self):
        for attr in ('mic','wav','video'):
            obj=getattr(self,attr)
            if obj is None:continue
            try:
                if attr=='video':obj.release()
                else:obj.close()
            except Exception:self.failed='文件保存异常，请检查录制文件夹'
            setattr(self,attr,None)
        self.active=False
        if self.pair:
            pair,self.pair=self.pair,None
            if self.failed or self.audio_error:return
            try:mux(*pair)
            except (OSError,subprocess.SubprocessError,RuntimeError,wave.Error,EOFError):
                self.warning='合成或校验未通过，原始 MP4 和 WAV 已分别保留。'
            else:
                try:pair[1].unlink()
                except OSError:self.warning='有声视频已保存，独立 WAV 未能删除。'

def test_recording():
    """Synthetic AV round trip. Never touches a real microphone or camera."""
    import tempfile
    from pathlib import Path
    import numpy as np
    class FakeMic:
        def __init__(self,**kw):pass
        def start(self,stream):
            stream.send((np.sin(np.arange(4410)*.08)*4000).astype('<i2').tobytes())
        def close(self):pass
    with tempfile.TemporaryDirectory() as tmp:
        frame=np.zeros((240,320,3),np.uint8)
        frame[:,:,1]=150
        for video,audio in [(False,False),(True,False),(False,True),(True,True)]:
            folder=Path(tmp)/str(int(video)*2+int(audio))
            rec=Recorder(folder)
            rec.input_device=FakeMic
            rec.update(frame,video,audio,time.monotonic())
            assert not rec.failed,rec.failed
            if video:rec.update(frame,video,audio,rec.start_time+1.01)
            rec.close()
            assert not rec.active and not rec.failed,rec.failed
            movies=list(folder.glob('*.mp4'))
            sounds=list(folder.glob('*.wav'))
            assert len(movies)==int(video) and len(sounds)==int(audio and (not video or bool(rec.warning)))
            if sounds:
                with wave.open(str(sounds[0]),'rb') as f:
                    assert f.getnframes()==4410
            if video:
                reader=cv2.VideoCapture(str(movies[0]),cv2.CAP_MSMF)
                try:
                    ok,img=reader.read()
                    assert ok and img.shape==frame.shape and img[:,:,1].mean()>100
                finally:reader.release()
            if video and audio:
                assert rec.peak>0
                if Path(r'C:\ffmpeg\bin\ffmpeg.exe').is_file() or shutil.which('ffmpeg.exe'):
                    assert not rec.warning and b'mp4a' in movies[0].read_bytes()
        folder=Path(tmp)/'中文 录制测试'
        check_folder(folder)
        rec=Recorder(folder)
        rec.input_device=FakeMic
        rec.update(frame,True,True,time.monotonic())
        assert rec.active,rec.failed
        # Simulate verification failure without modifying any personal files.
        rec.audio_error=True
        rec.close()
        assert next(folder.glob('*.wav')).stat().st_size>44
        assert next(folder.glob('*.mp4')).stat().st_size>0
