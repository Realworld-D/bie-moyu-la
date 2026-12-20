"""Decode short local alerts without relying on system codecs."""
import io
import threading
import wave
import winsound
import miniaudio

def decode(filename):
    stream=miniaudio.stream_file(str(filename),nchannels=1,sample_rate=44100,frames_to_read=4410)
    buf=io.BytesIO()
    try:
        with wave.open(buf,'wb') as w:
            w.setparams((1,2,44100,0,'NONE','NONE'))
            for _ in range(100):
                chunk=next(stream,None)
                if not chunk:break
                w.writeframesraw(chunk.tobytes())
            if not w.getnframes():raise ValueError('empty audio')
    finally:
        stream.close()
    return buf.getvalue()

def play_alert(event,pet,paths,melody):
    result=threading.Event()
    result.success=False
    def run():
        filename=paths.get(event)
        if filename:
            try:
                winsound.PlaySound(decode(filename),winsound.SND_MEMORY)
                result.success=True
                return
            except (OSError,ValueError,RuntimeError,miniaudio.MiniaudioError):
                pass
        try:
            winsound.PlaySound(melody(event,pet),winsound.SND_MEMORY)
            result.success=True
        except RuntimeError:pass
    def worker():
        try:run()
        finally:result.set()
    threading.Thread(target=worker,daemon=True).start()
    return result
