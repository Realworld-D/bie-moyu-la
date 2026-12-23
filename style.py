"""Shared drawing primitives for the desktop and settings windows."""
import tkinter as tk
from tkinter import font as tkfont
from pet import pet

paper='#fff8f5'
ink='#443148'
muted='#806878'
berry='#bd3967'
pink='#f88da7'
plum='#7461a8'
font='Microsoft YaHei UI'
def face(size,bold=True):
    return (font,-size,'bold' if bold else 'normal')

def roundbox(c,x,y,r,b,radius,fill,edge='',width=1,**kw):
    d=radius
    return c.create_polygon(x+d,y,r-d,y,r,y,r,y+d,r,b-d,r,b,r-d,b,x+d,b,x,b,x,b-d,x,y+d,x,y,
                            smooth=True,splinesteps=18,fill=fill,outline=edge,width=width,**kw)

def star(c,x,y,r,col):
    v=[]
    for u,w in [(0,-1),(.28,-.25),(.87,0),(.28,.25),(0,1),(-.28,.25),(-.87,0),(-.28,-.25)]:
        v.extend([x+u*r,y+w*r])
    c.create_polygon(v,fill=col,outline='')

def dot(c,x,y,r,col):
    c.create_oval(x-r,y-r,x+r,y+r,fill=col,outline='')

class Pill(tk.Canvas):
    def __init__(self,parent,title,fn,primary=False,w=0,h=34):
        self.title=title.strip()
        self.fn=fn
        self.primary=primary
        self.hover=False
        self.disabled=False
        self.font=face(15 if h>=40 else 13)
        w=w or tkfont.Font(font=self.font).measure(self.title)+22
        super().__init__(parent,width=w,height=h,bg=parent.cget('bg'),highlightthickness=0,
                         bd=0,cursor='hand2',takefocus=1)
        self.bind('<Configure>',self.paint)
        for k in ('<FocusIn>','<FocusOut>'):self.bind(k,self.paint)
        self.bind('<Enter>',lambda e:self.highlight(True))
        self.bind('<Leave>',lambda e:self.highlight(False))
        for k in ('<ButtonRelease-1>','<Return>','<space>'):self.bind(k,lambda e:self.invoke())
        self.paint()
    def invoke(self):
        if not self.disabled:return self.fn()
    def highlight(self,on):
        self.hover=on
        self.paint()
    def config(self,**kw):
        self.title=kw.pop('text',self.title)
        self.disabled=kw.pop('state','disabled' if self.disabled else 'normal')=='disabled'
        super().configure(cursor='arrow' if self.disabled else 'hand2',**kw)
        self.paint()
    def paint(self,e=None):
        self.delete('all')
        w,h=self.winfo_width(),self.winfo_height()
        if w<=1:return
        active=self.hover or self.focus_get()==self
        color=('#aa305b' if active else berry) if self.primary else ('#f9d6e1' if active else '#ffe7ee')
        if self.disabled:color='#f3e9ed'
        roundbox(self,1,1,w-1,h-1,min(h//2,16),color,plum if self.focus_get()==self else '')
        self.create_text(w/2,h/2,text=self.title,font=self.font,fill='#988c92' if self.disabled else 'white' if self.primary else '#963959')

def header(root,open_history,board):
    c=tk.Canvas(root,width=452,height=120,bg=paper,highlightthickness=0)
    c.pack()
    # A smiling fish with a clock hand and two bubbles.
    c.create_polygon(26,29,13,19,13,39,fill='#f39786',smooth=True)
    c.create_oval(22,13,60,44,fill='#ff9d98',outline='')
    c.create_arc(27,20,53,41,start=180,extent=180,fill='#ffddd1',outline='')
    dot(c,48,25,2.3,ink)
    c.create_line(34,20,34,28,40,31,fill='#fff8ec',width=3,capstyle='round')
    dot(c,62,14,3,'#78c9bf');dot(c,69,8,2,'#78c9bf')
    c.create_text(77,28,anchor='w',text='别摸鱼啦',font=face(24),fill=ink)
    star(c,191,20,8,'#ffa53f')
    board.button=Pill(c,'任务板',board.toggle,True,w=89,h=34)
    c.create_window(245,29,window=board.button)
    history_button=Pill(c,'每日记录',open_history,w=78,h=34)
    c.create_window(332,29,window=history_button)
    c.create_text(433,30,anchor='e',text='今日记录',font=face(13),fill=muted)
    roundbox(c,16,55,436,117,19,'#fff','#f3dfe3')
    values=[]
    for i,(name,color) in enumerate(zip(('专注','走神','离开'),('#208578','#c34c6f',plum))):
        x=86+140*i
        if i:c.create_line(x-70,68,x-70,104,fill='#f2e4e8')
        dot(c,x-22,73,4,color)
        c.create_text(x+4,73,text=name,font=face(12),fill=color)
        values.append(c.create_text(x,95,text='00:00:00',font=('Consolas',-20,'bold'),fill=ink))
    def update(times):
        for k,t in zip(values,times):c.itemconfig(k,text=t)
    return update

def roles(root,choice,names):
    panel=tk.Frame(root,bg=paper)
    panel.pack(pady=(7,5))
    cards=[]
    def select(i):
        choice.set(i)
        for j,c in enumerate(cards):
            on=i==j
            edge=[berry,plum][j]
            c.itemconfigure('border',outline=edge if on else ['#f6ced8','#e4d9f7'][j],width=2 if on else 1)
            c.itemconfigure('check',fill=edge if on else 'white',outline=edge if on else '#d6c5d2')
            c.itemconfigure('tick',state='normal' if on else 'hidden')
    for j,name in enumerate(names):
        c=tk.Canvas(panel,width=208,height=204,bg=paper,highlightthickness=0,cursor='hand2',takefocus=1)
        c.pack(side='left',padx=2)
        cards.append(c)
        roundbox(c,2,2,206,201,24,['#ffe5eb','#efeaff'][j],tags='border')
        for x,y,r in [(29,49,10),(180,110,7),(23,131,5),(158,20,5)]:
            star(c,x,y,r,'#fff')
        c.create_oval(44,152,164,172,fill=['#f8cbd7','#dcd3f5'][j],outline='')
        pet(c,104,86,j,'专注',0)
        c.create_text(104,183,text=name,font=face(16),fill=ink)
        c.create_oval(171,13,194,36,width=1,tags='check')
        c.create_line(177,24,181,28,189,20,fill='white',width=2,capstyle='round',tags='tick')
        for k in ('<Button-1>','<Return>','<space>'):c.bind(k,lambda e,j=j:select(j))
        c.bind('<FocusIn>',lambda e,j=j:select(j))
    select(choice.get())

def timing(root,cfg):
    c=tk.Canvas(root,width=424,height=124,bg=paper,highlightthickness=0)
    c.pack()
    roundbox(c,2,1,422,122,18,'white','#f0dfe3')
    fields=[]
    for x,text in [(54,'提醒设置'),(177,'持续几秒判定'),(334,'判定后几秒提醒')]:
        c.create_text(x,20,text=text,font=face(13),fill=muted)
    def adjust(var,minimum,step):
        try:n=int(var.get())
        except ValueError:n=minimum
        var.set(str(max(minimum,min(86400,n+step))))
    for i,name in enumerate(['走神','离开'],1):
        y=13+41*i
        dot(c,29,y,5,berry if i==1 else plum)
        c.create_text(59,y,text=name,font=face(14),fill=ink)
        for x,k in [(177,'confirm'),(334,'delay')]:
            val=tk.StringVar(value=str(cfg[k][i]))
            fields.append((k,i,val))
            roundbox(c,x-67,y-16,x+67,y+16,14,'#faf3f5')
            entry=tk.Entry(c,width=6,highlightthickness=0,relief='flat',justify='center',
                           font=('Consolas',-16,'bold'),textvariable=val,fg=ink,bg='#faf3f5')
            c.create_window(x,y,window=entry)
            for offset,sign in [(-1,'−'),(1,'+')]:
                b=tk.Button(c,text=sign,font=face(16),bg='#faf3f5',fg=berry,relief='flat',bd=0,
                            activebackground='#ffddea',cursor='hand2',repeatdelay=450,repeatinterval=95,
                            command=lambda v=val,m=int(k=='confirm'),d=offset:adjust(v,m,d))
                c.create_window(x+offset*48,y,window=b,width=29,height=28)
    return fields
