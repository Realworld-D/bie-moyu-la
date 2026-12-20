from core import F,D,A
from pathlib import Path
import tkinter as tk
import math
ink='#30253a'
frames={}
def pet(c,x,y,p,s,t):
    if s is None:
        tick=int(t*12)%16
        idx=f'roles/{p}_{566+2*min(tick,16-tick)}'
    else:
        idx=f'poses/{3*p+[F,D,A].index(s)}'
    if idx not in frames:
        frames[idx]=tk.PhotoImage(file=str(Path(__file__).parent/(idx+'.png')))
    if s==A:
        y+=round(2*math.sin(t*2.5))
        for j in range(2):
            phase=(t*.55+j/2)%1
            c.create_text(x+49+round(14*phase),y-42-round(32*phase),text='z' if not j else 'Z',fill='#9980ed',font=('Arial',10+j*4,'bold'))
    elif s==D:
        x+=round(3*math.sin(t*33)) if t%1.7<.4 else 0
        y-=round(5*abs(math.sin(t*7))) if t%1.7<.45 else 0
    elif s==F:
        for j in range(3):
            u=x+52+j*10
            v=y+7-round(5*max(0,math.sin(t*9-j)))
            c.create_oval(u-3,v-3,u+3,v+3,fill='#47c0a9',outline='')
    c.create_image(x,y,image=frames[idx])

