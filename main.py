import os,sys,json,ctypes,tkinter as tk
from tkinter import messagebox,filedialog,ttk
from core import *
from pet import pet,ink
from panel import Panel
import numpy as np

def clock(v):
    v=int(v)
    return '%02d:%02d:%02d'%(v//3600,v//60%60,v%60)
bg='#f8f6f1'
green='#136856'
font='Microsoft YaHei UI'
test='--test' in sys.argv
path=Path(os.environ['LOCALAPPDATA'])/'MoyuTimer'/'today.json'
try: data=json.loads(path.read_text('utf8')) if not test else {}
except Exception: data={}
cfg={**defaults,**data.get('cfg',{})}
downs=cfg.setdefault('down_examples',{})
role_names=['Doro','咕嘎']
centers=cfg.setdefault('centers',{})
timer=Timer(cfg,data)
def today(): return datetime.date.today().isoformat()
timer.tick(time.monotonic(),today(),None)
def save():
    if test:return
    path.parent.mkdir(exist_ok=True)
    temp=path.with_suffix('.tmp')
    temp.write_text(json.dumps(dict(day=timer.day,total=timer.total,cfg=cfg)),'utf8')
    temp.replace(path)

ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('Moyu.Timer.Desktop')
root=tk.Tk()
root.iconbitmap(default=str(Path(__file__).with_name('moyu.ico')))
root.title('别摸鱼啦')
root.configure(bg=bg,padx=22,pady=14)
root.resizable(False,False)
win=tk.Toplevel(root)
win.withdraw()
win.overrideredirect(True)
win.attributes('-topmost',True)
key='#010203'
win.attributes('-transparentcolor',key)
win.geometry('244x302+%d+%d'%(max(0,root.winfo_screenwidth()-290),max(0,root.winfo_screenheight()-380)))
c=tk.Canvas(win,width=244,height=302,bg=key,highlightthickness=0,cursor='fleur')
c.pack()
def drag(e):win.geometry('+%d+%d'%(max(0,e.x_root-offset[0]),max(0,e.y_root-offset[1])))
def down(e):
    global offset
    offset=e.x,e.y
c.bind('<ButtonPress-1>',down)
c.bind('<B1-Motion>',drag)
stop=None
box=[(0,None,None,None)]
demo=False
playback=None
notice=''
until=0
def settings(e=None):
    global demo
    power(False)
    demo=False
    timer.reset()
    save()
    win.withdraw()
    root.deiconify()
    root.lift()
def close():
    scan_cancel.set()
    settings()
    root.destroy()
root.protocol('WM_DELETE_WINDOW',close)
c.bind('<Button-3>',settings)
c.bind('<Double-Button-1>',settings)
def button(parent,title,fn,primary=False):
    return tk.Button(parent,text=title,command=fn,font=(font,10,'bold'),bg=green if primary else '#e6ebe6',fg='white' if primary else ink,relief='flat',padx=10,pady=6,cursor='hand2')
def label(parent,title,size=10,col=ink):
    return tk.Label(parent,text=title,bg=bg,fg=col,font=(font,size,'bold'))
def row():
    f=tk.Frame(root,bg=bg)
    f.pack(fill='x',pady=3)
    return f
label(root,'别摸鱼啦',18).pack(anchor='w')
stats=label(root,'',10,green)
stats.pack(anchor='w',pady=5)
pick=row()
choice=tk.IntVar(value=cfg['pet'])
cards=[]
def select(i):
    choice.set(i)
    for j,v in enumerate(cards): v.config(highlightbackground=green if j==i else '#ece8df')
for i,title in enumerate(role_names):
    v=tk.Canvas(pick,width=178,height=213,bg='white',highlightthickness=2,cursor='hand2')
    v.pack(side='left',padx=4,expand=True,fill='x')
    cards.append(v)
    v.bind('<Button-1>',lambda e,i=i:select(i))
    pet(v,89,91,i,F,0.14)
    v.create_text(89,194,text=title,fill=ink,font=(font,10,'bold'))
select(choice.get())
fields=[]
f=row()
for j,title in enumerate(['状态','持续几秒算入','判定后几秒提醒']):
    label(f,title,9,green).grid(row=0,column=j,padx=11)
for i,title in enumerate(['走神','离开'],1):
    label(f,title).grid(row=i,column=0)
    for j,k in enumerate(['confirm','delay'],1):
        val=tk.StringVar(value=str(cfg[k][i]))
        tk.Spinbox(f,from_=1 if j==1 else 0,to=86400,textvariable=val,width=9,font=(font,11),justify='center').grid(row=i,column=j,pady=4)
        fields.append((k,i,val))
f=row()
sound=tk.BooleanVar(value=cfg['sound'])
tk.Checkbutton(f,text='开启声音',variable=sound,bg=bg,font=(font,10)).pack(side='left')
def audio_settings():
    dialog=tk.Toplevel(root)
    selected=choice.get()
    sounds=role_audio(cfg,selected)
    dialog.title(role_names[selected]+' · 提示音设置')
    dialog.configure(bg=bg,padx=16,pady=12)
    dialog.resizable(False,False)
    dialog.transient(root)
    dialog.grab_set()
    label(dialog,role_names[selected]+' · 独立提示音',12).pack(anchor='w')
    def section(event):
        line=tk.Frame(dialog,bg=bg)
        line.pack(fill='x',pady=8)
        name=label(line,'',10,green)
        name.pack(anchor='w',pady=4)
        def refresh():
            file=sounds.get(event)
            if file==ELECTRONIC:title='电子音'
            elif file:title=Path(file).name if Path(file).is_file() else '文件失效，将使用角色原声'
            else:
                call=('Doro Doro！','Doro？') if selected==0 else ('咕咕嘎嘎！','咕嘎？')
                title='角色原声 · '+call[event==A]
            name.config(text=event+'  ·  '+title[:30])
        def update(file):
            sounds[event]=file
            save()
            refresh()
        def choose():
            file=filedialog.askopenfilename(parent=dialog,title='选择'+event+'提示音',
                 filetypes=[('音频文件','*.mp3 *.wav *.flac *.ogg')])
            if not file:return
            try:decode(file)
            except Exception:
                messagebox.showerror('无法读取音频','请换一个有效的 MP3、WAV、FLAC 或 OGG 文件。',parent=dialog)
                return
            update(file)
        refresh()
        button(line,'选择音频',choose,True).pack(side='left')
        button(line,'试听',lambda:play(event,choice.get(),sounds)).pack(side='left',padx=6)
        button(line,'角色原声',lambda:update('')).pack(side='left')
        button(line,'电子音',lambda:update(ELECTRONIC)).pack(side='left',padx=5)
    for event in (D,A):section(event)
    label(dialog,'切换角色后可单独设置。自选音频最多播放 10 秒。',9).pack(anchor='w')
    label(dialog,'移动或删除音频后将使用角色原声。',9).pack(anchor='w')
    button(dialog,'完成',dialog.destroy,True).pack(fill='x',pady=6)
button(f,'设置提示音',audio_settings).pack(side='left',padx=3)
camera_row=row()
scan_cancel=threading.Event()
devices=[]
device_box=ttk.Combobox(camera_row,state='readonly',width=27,font=(font,10))
scan_status=label(camera_row,'尚未检测',9,'#696576')
def display_devices(items,reason):
    devices[:]=items
    device_box.pack_forget()
    device_box.set('')
    device_box.configure(values=[f'摄像头 {i} · {name}' for i,name,_ in items])
    if items:
        scan_status.pack_forget()
        device_box.pack(side='left',fill='x',expand=True,padx=6)
        preferred=next((n for n,item in enumerate(items) if item[0]==cfg['cam']),0)
        device_box.current(preferred)
    else:
        scan_status.config(text=reason)
        scan_status.pack(side='left',padx=6)
def scan(auto_start=False):
    display_devices([],'正在检测…')
    for b in (detect_button,start_button,demo_button):b.config(state='disabled')
    results=[]
    def worker():
        try:results.append(scan_devices(scan_cancel))
        except Exception:results.append(([],'检测失败，请重试'))
    def poll():
        if not results:
            root.after(80,poll)
            return
        display_devices(*results[0])
        for b in (detect_button,start_button,demo_button):b.config(state='normal')
        if auto_start and len(devices)==1:live()
        elif auto_start and len(devices)>1:
            messagebox.showinfo('选择摄像头','请选择要使用的摄像头，再点击开始监督。')
    threading.Thread(target=worker,daemon=True).start()
    poll()
detect_button=button(camera_row,'检测摄像头',scan)
detect_button.pack(side='left')
scan_status.pack(side='left',padx=6)
def apply():
    try:
        vals=[int(v.get()) for k,i,v in fields]
        if any(not (int(k=='confirm')<=n<=86400) for (k,i,v),n in zip(fields,vals)):raise ValueError
    except ValueError:
        messagebox.showerror('请检查时间','判定为 1–86400 秒，提醒为 0–86400 秒。')
        return False
    for (k,i,v),n in zip(fields,vals):cfg[k][i]=n
    cfg.update(sound=sound.get(),pet=choice.get())
    if device_box.current()>=0:
        cfg['cam'],_,cfg['backend']=devices[device_box.current()]
    save()
    return True
def start(preview=False):
    global demo,stop,box,until
    if not apply():return
    demo=preview
    until=0
    timer.reset()
    box=[(time.monotonic(),None,None,None)]
    if not preview:power(True)
    else:controls.place_forget()
    root.withdraw()
    win.deiconify()
    win.lift()
def show(s):
    box[0]=(time.monotonic(),s,None,None)
    if s!=F and cfg['sound']:play(s,cfg['pet'],role_audio(cfg,cfg['pet']))
bar=tk.Frame(win,bg=ink)
for s in [F,D,A]:
    button(bar,s,lambda s=s:show(s)).pack(side='left')
button(bar,'返回',settings,True).pack(side='left')
def preview():
    start(True)
    if demo:
        show(F)
        bar.place(relx=.5,y=243,anchor='n')
def live():
    if device_box.current()<0:
        scan(True)
        return
    bar.place_forget()
    start()
f=row()
demo_button=button(f,'  演示动作与声音  ',preview)
demo_button.pack(side='left',fill='x',expand=True,padx=3)
start_button=button(f,'   开始监督   ',live,True)
start_button.pack(side='right',fill='x',expand=True,padx=3)
label(root,'检测时短暂读取画面 · 本地识别 · 不保存画面',9,'#696576').pack(pady=3)
label(root,'拖动桌宠移动，右键或双击暂停并返回设置',9,'#696576').pack()
label(root,'创作者：@真界realworld',9,green).pack(pady=(4,0))
controls=tk.Frame(win,bg=ink)
def toggle_preview():
    panel.toggle(not panel.visible)
    view.config(text='收起预览' if panel.visible else '打开预览')
samples=[]
calibration_end=0
last_sample=None
nod_mode=False
nodding=False
def calibrate(down=False):
    global calibration_end,last_sample,nod_mode
    if down and len(centers.get(str(cfg['cam']),[]))<5:
        panel.hint.config(text='请先校准正视，再校准低头')
        return
    samples.clear()
    last_sample=None
    nod_mode=down
    calibration_end=time.monotonic()+2.6
    panel.hint.config(text='现在低头看手机，保持约 3 秒' if down else '请坐好，看屏幕中央约 3 秒')
def calibrated_status(stamp,now,raw,face):
    global calibration_end,last_sample,nodding
    key=str(cfg['cam'])
    if calibration_end:
        if now>=calibration_end-1.8 and face is not None and stamp!=last_sample:
            samples.append(features(face))
            last_sample=stamp
        if now>=calibration_end:
            calibration_end=0
            if len(samples)<5:
                panel.hint.config(text='人脸不够清晰，请重新校准')
            else:
                sample=np.median(samples,axis=0).tolist()
                if not nod_mode:
                    centers[key]=sample
                    downs.pop(key,None)
                    panel.hint.config(text='正视已保存，可继续校准低头')
                elif distinct_nod(centers[key],sample):
                    downs[key]=sample
                    panel.hint.config(text='低头已保存 · 请恢复正视')
                else:panel.hint.config(text='两次姿势接近，请重新校准低头')
                save()
        nodding=False
        return '校准中'
    if face is None:
        nodding=False
        return raw
    center,down=centers.get(key),downs.get(key)
    nodding=looking_down(features(face),center,down,nodding)
    return pose(face,center,down,nodding)
panel=Panel(win,toggle_preview,calibrate)
win.bind('<Configure>',lambda e:panel.place() if e.widget==win else None)
def power(on):
    global stop,box,until,calibration_end,nodding,playback
    playback=None
    nodding=False
    calibration_end=0
    panel.hint.config(text="本地识别 · 不录像")
    if stop is not None:stop.set()
    stop=None
    until=0
    timer.reset()
    panel.toggle(False)
    box=[(time.monotonic(),None if on else '已暂停',None,None)]
    switch.config(text='关闭摄像头' if on else '开启摄像头')
    view.config(text='打开预览',state='normal' if on else 'disabled')
    controls.place(relx=.5,y=264,anchor='n')
    if on:
        stop=threading.Event()
        if not test:
            threading.Thread(target=camera,args=(stop,box,cfg['cam'],cfg['backend']),daemon=True).start()
        toggle_preview()
def toggle_camera():
    turning_on=stop is None
    power(turning_on)
    if not turning_on and cfg['sound']:
        selected=cfg['pet']
        play(A,selected,role_audio(cfg,selected))
switch=button(controls,'开启摄像头',toggle_camera,True)
switch.pack(side='left')
view=button(controls,'打开预览',toggle_preview)
view.pack(side='left')
saved=0
def loop():
    global saved,notice,until,playback
    now=time.monotonic()
    stamp,raw,img,face=box[0]
    if win.state()=='withdrawn':
        timer.tick(now,today(),None)
        stats.config(text='今日    '+'    '.join(a+' '+clock(b) for a,b in zip([F,D,A],timer.total)))
    else:
        if not demo:
            if stop is not None and now-stamp>4 and raw!='摄像头不可用':
                raw,img,face='摄像头无响应',None,None
                face=None
            raw=calibrated_status(stamp,now,raw,face)
            old_state=timer.state
            event=timer.tick(now,today(),raw if raw in (F,D,A) else None)
            if old_state!=timer.state:
                playback=None
                until=0
            panel.render(stamp,raw,img,face,timer.state,nodding)
            if event is not None:
                if cfg['sound']:playback=play(event,cfg['pet'],role_audio(cfg,cfg['pet']))
                notice=('回来啦？' if cfg['pet'] else '该回来啦！') if event==A else ('一起加油呀' if cfg['pet'] else '别摸鱼啦！') if event==D else '★  专注奖励  ★'
                until=now+3
            if now-saved>10:save();saved=now
        state=raw if demo else timer.state
        msg=raw if demo else timer.status_text(now) or raw or '正在连接'
        judging=not demo and raw in (F,D,A) and raw!=state
        if not demo and not judging and state:
            if playback and playback.is_set() and not playback.success:
                msg=state+' · 提示音播放失败'
            elif playback and not playback.is_set():msg=state+' · 正在播放'
            elif now<until and cfg['sound']:msg=notice
            elif playback and timer.alerted:msg=state+' · 提示音已播放'
        c.delete('all')
        pet(c,122,91,cfg['pet'],'已暂停' if raw=='已暂停' else None if judging else state,now)
        c.create_rectangle(4,182,240,241,fill=ink,outline='')
        c.create_text(122,198,text=('演示 · ' if demo else '')+msg,fill='#ffbc8c' if state==D else '#acf1d9',font=(font,11,'bold'))
        c.create_text(122,224,text='专注 '+clock(timer.total[0])+'    走神 '+clock(timer.total[1]),fill='white',font=(font,9))
        if not demo:
            c.create_rectangle(28,241,216,264,fill='#51485c',outline='')
            c.create_text(122,252,text='离开 '+clock(timer.total[2])+'  ·  右键暂停',fill='white',font=(font,9))
    root.after(70,loop)
if test:
    detector().detect(np.zeros((240,320,3),np.uint8))
    assert not Presence().check(np.zeros((240,320,3),np.uint8),1)
    if len(sys.argv)>3:assert decode(sys.argv[3])[:4]==b'RIFF'
    for p in (0,1):
        for event in (D,A):
            with wave.open(str(voice_path(event,p))) as w:
                assert w.getframerate()==44100 and w.getnframes()>30000
    sound.set(False)
    audio_settings()
    root.update()
    root.grab_current().destroy()
    for p in range(2):
        for s in [F,D,A,None,'已暂停']:pet(c,122,91,p,s,1)
    preview()
    loop()
    root.update()
    for s in (D,A,F):show(s);loop();root.update()
    settings()
    assert device_box.current()==-1 and not device_box.winfo_manager()
    display_devices([(2,'USB',cv2.CAP_DSHOW),(7,'OBS',cv2.CAP_DSHOW)],'')
    device_box.current(1)
    assert device_box.get()=='摄像头 7 · OBS'
    display_devices([],'未检测到摄像头')
    assert device_box.current()==-1 and not device_box.winfo_manager()
    display_devices([(3,'USB',cv2.CAP_DSHOW)],'')
    live()
    assert cfg['cam']==3 and cfg['backend']==cv2.CAP_DSHOW
    root.update()
    assert panel.visible
    calibrate()
    neutral=np.array([100,50,90,100,120,80,170,80,150,100,130,125,165,125,.9])
    for i in range(7):calibrated_status(i,calibration_end-1+i/5,F,neutral)
    assert str(cfg['cam']) in centers
    calibrate(True)
    low=neutral.copy()
    low[9]+=4
    for i in range(7):calibrated_status(i,calibration_end-1+i/5,F,low)
    assert str(cfg['cam']) in downs
    assert calibrated_status(9,10,F,low)==D
    assert calibrated_status(10,11,F,neutral)==F
    panel.trace.set(True)
    for i in range(3):
        face=np.array([100,50,90,100,120,80,170,80,150+i,100,130,125,165,125,.9])
        box[0]=(time.monotonic()-3+i,F,np.zeros((240,320,3),np.uint8),face)
        loop()
        root.update()
    assert any(c.itemcget(k,'text').startswith('正在判断') for k in c.find_all() if c.type(k)=='text')
    from pet import frames
    assert any(c.itemcget(k,'image')==str(frames['poses/6']) for k in c.find_all() if c.type(k)=='image')
    assert len(panel.points)==3 and panel.photo.width()==320
    toggle_preview()
    assert not panel.visible and stop is not None
    calls=[]
    play=lambda *args:calls.append(args)
    switch.invoke()
    assert not calls
    loop()
    assert any(c.itemcget(k,'text')=='人呢？' for k in c.find_all() if c.type(k)=='text')
    assert stop is None and timer.state is None and box[0][2] is None
    cfg['sound']=True
    for p in (0,1):
        cfg['pet']=p
        alerts=role_audio(cfg,p)
        if p:alerts[A]=ELECTRONIC
        switch.invoke()
        assert panel.visible and not calls
        switch.invoke()
        assert calls==[(A,p,alerts)] and stop is None
        calls.clear()
    switch.invoke()
    settings()
    assert not calls
    root.destroy()
    Path(sys.argv[2]).write_text('OK')
else:
    loop()
    root.mainloop()
