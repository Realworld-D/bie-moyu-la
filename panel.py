import tkinter as tk
from collections import deque
from style import Pill, paper, berry, ink, face as ui_font, roundbox
from core import cv2,F,D,A

class Panel:
    def __init__(self,win,hide,calibrate):
        self.anchor=win
        self.window=w=tk.Toplevel(win)
        w.withdraw()
        w.overrideredirect(True)
        w.attributes('-topmost',True)
        w.configure(bg=paper,padx=7,pady=6)
        self.canvas=c=tk.Canvas(w,width=320,height=240,bg='#15212a',highlightthickness=0)
        c.pack()
        bar=tk.Frame(w,bg=paper)
        bar.pack(fill='x',pady=3)
        self.trace=tk.BooleanVar(value=False)
        tk.Checkbutton(bar,text='显示轨迹',variable=self.trace,bg=paper,fg=ink,selectcolor='white',
                       font=ui_font(12),activebackground=paper,cursor='hand2').pack(side='left')
        Pill(bar,'收起预览',hide,True,w=76,h=30).pack(side='right')
        Pill(bar,'校准正视',lambda:calibrate(False),w=76,h=30).pack(side='left',padx=2)
        Pill(bar,'校准低头',lambda:calibrate(True),w=76,h=30).pack(side='left')
        self.hint=tk.Label(w,text='本地识别 · 仅保存勾选的内容',bg=paper,fg=berry,font=ui_font(12))
        self.hint.pack()
        self.points=deque(maxlen=20)
        self.visible=False
        self.clear()
    def clear(self):
        self.canvas.delete('all')
        self.photo=None
        self.previous=None
        self.points.clear()
    def place(self):
        if not self.visible:return
        w=self.window
        a=self.anchor
        x=a.winfo_x()+(a.winfo_width()-w.winfo_reqwidth())//2
        y=a.winfo_y()-w.winfo_reqheight()-5
        if y<0:y=a.winfo_y()+a.winfo_height()+5
        x=max(0,min(x,a.winfo_screenwidth()-w.winfo_reqwidth()))
        y=max(0,min(y,a.winfo_screenheight()-w.winfo_reqheight()))
        w.geometry(f'+{x}+{y}')
    def toggle(self,on):
        self.visible=on
        if on:
            self.window.update_idletasks()
            self.place()
            self.window.deiconify()
            self.window.lift()
        else:
            self.window.withdraw()
            self.clear()
    def render(self,stamp,raw,img,face,state,nodding=False):
        if not self.visible:return
        trace=self.trace.get()
        signature=(stamp,trace,state,raw)
        if signature==self.previous:return
        self.previous=signature
        c=self.canvas
        c.delete('all')
        if img is not None:
            rgb=cv2.cvtColor(cv2.flip(img,1),cv2.COLOR_BGR2RGB)
            self.photo=tk.PhotoImage(data=b'P6\n320 240\n255\n'+rgb.tobytes(),format='PPM')
            c.create_image(0,0,anchor='nw',image=self.photo)
        else:self.photo=None
        if trace and face is not None and img is not None:
            x,y,w,h=face[:4]
            c.create_rectangle(319-x-w,y,319-x,y+h,outline='#50ffbf',width=2)
            pts=[(319-float(u),float(v)) for u,v in face[4:14].reshape(5,2)]
            self.points.append(pts[2])
            if len(self.points)>1:c.create_line(*list(self.points),fill='#ffbd42',width=2)
            for i in (0,1,3,4):c.create_line(*pts[i],*pts[2],fill='#76edff')
            for u,v in pts:c.create_oval(u-3,v-3,u+3,v+3,fill='#fff497',outline='#183e43')
        else:self.points.clear()
        label=raw or '正在连接'
        if raw in (F,D,A):label+='  ·  '+('已确认' if state==raw else '确认中')
        if nodding and raw==D:label+=' · 低头'
        if face is None and raw==D:label+=' · 检测到人体'
        roundbox(c,6,6,26+len(label)*14,34,12,ink)
        c.create_text(12,19,anchor='w',text=label,fill='#ffb2cc' if raw==D else '#fff4f7',font=('Microsoft YaHei UI',10,'bold'))
