"""Fallback when the camera loses the face. No frame is written to disk."""
from pathlib import Path
import cv2
import numpy as np

class Presence:
    def __init__(self):
        weights=Path(__file__).with_name('person.onnx').read_bytes()
        self.net=cv2.dnn.readNetFromONNX(np.frombuffer(weights,dtype=np.uint8))
        self.present=False
        self.next_check=0

    def check(self,image,now):
        if now<self.next_check:
            return self.present
        blob=cv2.dnn.blobFromImage(image,1/127.5,(192,192),(127.5,)*3,swapRB=True)
        self.net.setInput(blob)
        bg,human=self.net.forward()[0]
        self.present=person_in_view(human>bg,self.present)
        self.next_check=now+0.23
        return self.present

def person_in_view(mask,was_present):
    # Ignore people at the very edge. Hysteresis avoids toggling at the boundary.
    h,w=mask.shape
    center=mask[h//8:,w//6:w-w//6]
    return bool(center.mean() > (.045 if was_present else .075))
