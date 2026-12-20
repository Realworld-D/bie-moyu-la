"""Offline, no device I/O. Feed the production capture loop deterministic frames."""
import time
from pathlib import Path
import cv2
import numpy as np

def run(app):
    root=app.root
    for w in (root,app.win,app.panel.window):w.attributes('-alpha',0.0)
    # Simulate a camera source without querying the user's hardware.
    face=cv2.imdecode(np.frombuffer((Path(__file__).parent/'poses/0.png').read_bytes(),np.uint8),1)
    target=cv2.resize(face,(640,480))
    empty=np.full_like(target,90)
    class Source:
        frame=target
        def __init__(self,*args):pass
        def isOpened(self):return True
        def read(self):return True,self.frame
        def release(self):pass
    cv2.VideoCapture=Source
    app.sound.set(False)
    def live():
        app.settings()
        app.display_devices([(0,'Simulation',cv2.CAP_DSHOW)],'')
        app.live()
    def no_face():Source.frame=empty
    stages=iter([('idle',lambda:None),('demo',app.preview),('preview',live),
                 ('hidden',app.toggle_preview),('empty',no_face)])
    def step():
        try:name,action=next(stages)
        except StopIteration:
            app.close()
            return
        action()
        root.update_idletasks()
        def report():
            state='-'
            if name in ('preview','hidden','empty'):
                state='face' if app.box[0][3] is not None else 'none' if app.box[0][2] is not None else 'error'
            Path('bench-stage.tmp').write_text(name+' '+state)
        root.after(1200,report)
        root.after(8600,step)
    def ready():
        root.update_idletasks()
        Path('bench-stage.tmp').write_text('ready -')
        step()
    root.after(1,ready)
    root.mainloop()
