from core import F,D,A
from pathlib import Path
import tkinter as tk
import math
ink='#30253a'
frames={}
def pet(c,x,y,p,s,t):
    if s==A:
        n=584
        y+=round(2*math.sin(t*2.5))
        c.create_text(x+62,y-60+round(4*math.sin(t*2)),text='Z z',fill='#9980ed',font=('Arial',14,'bold'))
    else:
        seq=range(566,584,2) if s==D else range(588,606,2)
        tick=int(t*(15 if s==D else 8))%16
        n=seq[min(tick,16-tick)]
        if s==D:
            c.create_text(x+65,y-58+round(4*math.sin(t*8)),text='?' if p else '!',fill='#ff704a',font=('Arial',22,'bold'))
    idx=f'{p}_{n}'
    if idx not in frames:
        frames[idx]=tk.PhotoImage(file=str(Path(__file__).parent/'roles'/(idx+'.png')))
    c.create_image(x,y,image=frames[idx])

