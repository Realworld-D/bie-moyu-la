import os,sys,json,ctypes,tkinter as tk
from tkinter import messagebox,filedialog,ttk
# Tiny landmark arrays don't benefit from a per-core BLAS thread pool.
os.environ['OPENBLAS_NUM_THREADS']='1'
from core import *
from pet import pet
from style import Pill as button, paper as bg, berry as green, ink, muted, face as ui_font, roundbox, header, roles, timing
from panel import Panel
from recording import Recorder,microphones,check_folder
from history_view import HistoryView
from task_board import TaskBoard
import numpy as np

def clock(v):
    v=int(v)
    return '%02d:%02d:%02d'%(v//3600,v//60%60,v%60)
font='Microsoft YaHei UI'
benchmarking='--benchmark' in sys.argv
test='--test' in sys.argv
path=Path(os.environ['LOCALAPPDATA'])/'MoyuTimer'/'today.json'
try: data=json.loads(path.read_text('utf8')) if not (test or benchmarking) else {}
except Exception: data={}
cfg={**defaults,**data.get('cfg',{})}
recorder=Recorder(Path(cfg.get('recording_folder') or path.parent/'Recordings'))
downs=cfg.setdefault('down_examples',{})
role_names=['Doro','咕嘎']
centers=cfg.setdefault('centers',{})
timer=Timer(cfg,data)
def today(): return datetime.date.today().isoformat()
timer.tick(time.monotonic(),today(),None)
def save():
    if test or benchmarking:return
    path.parent.mkdir(exist_ok=True)
    temp=path.with_suffix('.tmp')
    temp.write_text(json.dumps(timer.snapshot()),'utf8')
    temp.replace(path)

ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('Moyu.Timer.Desktop')
root=tk.Tk()
root.iconbitmap(default=str(Path(__file__).with_name('moyu.ico')))
root.title('别摸鱼啦')
root.configure(bg=bg,padx=0,pady=5)
root.resizable(True,True)
root.minsize(328,310)
win=tk.Toplevel(root)
win.withdraw()
win.overrideredirect(True)
win.attributes('-topmost',True)
key='#010203'
win.attributes('-transparentcolor',key)
win.geometry('244x334+%d+%d'%(max(0,root.winfo_screenwidth()-290),max(0,root.winfo_screenheight()-414)))
c=tk.Canvas(win,width=244,height=334,bg=key,highlightthickness=0,cursor='fleur')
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
    if not board.close():return
    scan_cancel.set()
    settings()
    root.destroy()
root.protocol('WM_DELETE_WINDOW',close)
c.bind('<Button-3>',settings)
c.bind('<Double-Button-1>',settings)
def label(parent,title,size=10,col=ink):
    return tk.Label(parent,text=title,bg=bg,fg=col,font=ui_font(size+3,size>9))
def row():
    f=tk.Frame(home,bg=bg)
    f.pack(fill='x',padx=18,pady=3)
    return f
viewport=tk.Canvas(root,bg=bg,highlightthickness=0,width=472,height=680)
viewport.grid(row=0,column=0,sticky='nsew')
root.rowconfigure(0,weight=1)
root.columnconfigure(0,weight=1)
horizontal=ttk.Scrollbar(root,orient='horizontal',command=viewport.xview)
viewport.config(xscrollcommand=horizontal.set)
scrollbar=ttk.Scrollbar(root,command=viewport.yview)
viewport.configure(yscrollcommand=scrollbar.set,yscrollincrement=18)
pages=tk.Frame(viewport,bg=bg)
page_id=viewport.create_window(236,0,anchor='n',window=pages)
def layout_pages(event):
    height=pages.winfo_reqheight()
    width=max(pages.winfo_reqwidth(),viewport.winfo_width())
    viewport.config(scrollregion=(0,0,width,height+16),
                    height=min(height,root.winfo_screenheight()-110))
    viewport.coords(page_id,width//2,0)
    if width>viewport.winfo_width():
        horizontal.grid(row=1,column=0,sticky='ew')
    else:
        horizontal.grid_remove()
        viewport.xview_moveto(0)
    if viewport.winfo_height()<height:
        scrollbar.grid(row=0,column=1,sticky='ns')
    else:
        scrollbar.grid_remove()
        viewport.yview_moveto(0)
pages.bind('<Configure>',layout_pages)
viewport.bind('<Configure>',layout_pages)
def scroll_page(event):
    if scrollbar.winfo_manager() and not isinstance(event.widget,(ttk.Combobox,tk.Spinbox)):
        viewport.yview_scroll(-int(event.delta/120)*3,'units')
root.bind('<MouseWheel>',scroll_page)
home=tk.Frame(pages,bg=bg)
home.pack()
history=HistoryView(pages,home,timer,clock)
for page in (home,history):
    page.bind('<Map>',lambda _:viewport.yview_moveto(0))
board=TaskBoard(root,cfg,save)
stats=header(home,history.show,board)
choice=tk.IntVar(value=cfg['pet'])
roles(home,choice,role_names)
fields=timing(home,cfg)
f=row()
sound=tk.BooleanVar(value=cfg['sound'])
tk.Checkbutton(f,text='开启声音',variable=sound,bg=bg,activebackground=bg,selectcolor='white',fg=ink,font=ui_font(14),cursor='hand2').pack(side='left')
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
button(f,'设置提示音',audio_settings,w=114).pack(side='right')
video_opt=tk.BooleanVar(value=False)
audio_opt=tk.BooleanVar(value=False)
def open_recordings():
    try:
        recorder.folder.mkdir(parents=True,exist_ok=True)
        os.startfile(str(recorder.folder))
    except OSError:messagebox.showerror('录制文件','无法打开录制文件夹，请检查磁盘权限。')
def change_folder():
    folder=filedialog.askdirectory(parent=root,title='选择录像和录音的保存文件夹',
        initialdir=str(recorder.folder if recorder.folder.is_dir() else Path.home()))
    if not folder:return
    destination=Path(folder).resolve()
    try:check_folder(destination)
    except OSError as exc:
        messagebox.showerror('无法保存到此目录',str(exc))
        return
    cfg['recording_folder']=str(destination)
    recorder.folder=destination
    save()
    messagebox.showinfo('保存位置已更新',f'新录制的文件将保存在\n{destination}\n原有文件不会移动。')
record_row=row()
for title,opt in [('录像',video_opt),('录音',audio_opt)]:
    tk.Checkbutton(record_row,text=title,variable=opt,bg=bg,activebackground=bg,
                   selectcolor='white',fg=ink,font=ui_font(14),cursor='hand2').pack(side='left',padx=(0,10))
button(record_row,'打开文件夹',open_recordings,w=114).pack(side='right')
button(record_row,'更改路径',change_folder,w=94).pack(side='right',padx=6)
mic_row=tk.Frame(home,bg=bg)
label(mic_row,'录音输入',10,ink).pack(side='left')
mic_box=ttk.Combobox(mic_row,state='readonly',width=34,font=ui_font(13,False))
mic_box.pack(side='right',expand=True,fill='x',padx=(12,0))
def refresh_mics():
    try:names=[d['name'] for d in microphones()]
    except Exception:names=[]
    choice=mic_box.get() or cfg.get('microphone','')
    mic_box.config(values=names)
    default=next((name for name in names if 'C270' in name),names[0] if names else '')
    mic_box.set(choice if choice in names else default)
def mic_options(*args):
    if audio_opt.get():
        refresh_mics()
        mic_row.pack(before=camera_row,fill='x',padx=18,pady=3)
    else:mic_row.pack_forget()
mic_box.config(postcommand=refresh_mics)
audio_opt.trace_add('write',mic_options)
camera_row=row()
scan_cancel=threading.Event()
devices=[]
device_box=ttk.Combobox(camera_row,state='readonly',width=24,font=ui_font(13,False))
scan_status=label(camera_row,'尚未检测',9,muted)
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
        if history.winfo_manager():return
        if auto_start and len(devices)==1:live()
        elif auto_start and len(devices)>1:
            messagebox.showinfo('选择摄像头','请选择要使用的摄像头，再点击开始监督。')
    threading.Thread(target=worker,daemon=True).start()
    poll()
detect_button=button(camera_row,'检测摄像头',scan,w=114)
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
    if not preview and (video_opt.get() or audio_opt.get()):
        try:check_folder(recorder.folder)
        except OSError as exc:
            messagebox.showerror('请更改录制路径',str(exc))
            return
    if not preview and audio_opt.get():
        if not mic_box.get():
            messagebox.showwarning('没有麦克风','请连接麦克风后重新选择录音输入。')
            return
        recorder.device_name=cfg['microphone']=mic_box.get()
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
bar=tk.Frame(win,bg=key)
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
demo_button=button(f,'演示动作与声音',preview,w=160,h=44)
demo_button.pack(side='left',padx=(0,8))
start_button=button(f,'开始监督   ›',live,True,w=230,h=44)
start_button.pack(side='right',fill='x',expand=True)
label(home,'勾选后监督时录制，收起预览仍录制 · 右键桌宠暂停',9,muted).pack(pady=(3,0))
label(home,'创作者：@真界realworld',9,green).pack(pady=(0,3))
controls=tk.Frame(win,bg=key)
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
    if stop is not None:stop.set()
    recorder.close()
    if recorder.warning:
        messagebox.showwarning('录制提示',recorder.warning)
        recorder.warning=''
    if recorder.failed:
        messagebox.showwarning('录制提示','录制已停止。'+recorder.failed)
        recorder.failed=''
    panel.hint.config(text="本地识别 · 仅保存勾选的内容")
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
switch=button(controls,'开启摄像头',toggle_camera,True,w=112)
switch.pack(side='left')
view=button(controls,'打开预览',toggle_preview,w=104)
view.pack(side='left')
saved=0
def loop():
    global saved,notice,until,playback
    now=time.monotonic()
    stamp,raw,img,face=box[0]
    previous_day=timer.day
    if win.state()=='withdrawn':
        timer.tick(now,today(),None)
        stats([clock(b) for b in timer.total])
    else:
        if not demo:
            if stop is not None and now-stamp>4 and raw!='摄像头不可用':
                raw,img,face='摄像头无响应',None,None
                face=None
            if img is None:
                if recorder.active:recorder.close()
            elif stop is not None:
                recorder.update(img,video_opt.get(),audio_opt.get(),now)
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
        if not demo and (recorder.active or recorder.failed):
            mode='录像 + 录音' if video_opt.get() and audio_opt.get() else '录像' if video_opt.get() else '录音'
            text='录制失败' if recorder.failed else '● '+mode+'中'
            roundbox(c,15,301,125,327,12,'#b5224e')
            c.create_text(70,314,text=text,font=ui_font(13),fill='white')
            if recorder.mic is not None:
                roundbox(c,130,301,228,327,12,bg)
                c.create_text(152,314,text='麦克风',font=ui_font(11),fill=ink)
                level=min(7,round(7*(recorder.peak/32768)**.34))
                for j in range(7):
                    x=175+j*7
                    c.create_rectangle(x,319-j*2,x+4,321,fill='#208578' if j<level else '#e6d5dc',outline='')
        roundbox(c,4,181,240,241 if demo else 263,19,bg,'#f4bbce',2)
        c.create_text(122,198,text=('演示 · ' if demo else '')+msg,fill=green if state==D else '#705890',font=ui_font(15))
        c.create_text(122,222,text='专注 '+clock(timer.total[0])+'    走神 '+clock(timer.total[1]),fill=ink,font=ui_font(13))
        if not demo:
            c.create_line(25,235,219,235,fill='#eed9df')
            c.create_text(122,248,text='离开 '+clock(timer.total[2])+'    ·    右键暂停',fill=muted,font=ui_font(12,False))
    if timer.day!=previous_day:
        save()
        if history.winfo_manager():history.draw(0)
    root.after(300 if win.state()=='withdrawn' else 85,loop)
if benchmarking:
    import benchmark
    loop()
    benchmark.run(sys.modules[__name__])
elif test:
    from task_board import test_board
    test_board(board)
    root.geometry('380x400')
    root.update()
    assert horizontal.winfo_ismapped() and scrollbar.winfo_ismapped()
    viewport.yview_moveto(1)
    root.update()
    assert viewport.yview()[0]>0
    root.geometry('630x800')
    root.update()
    assert not horizontal.winfo_ismapped() and not scrollbar.winfo_ismapped()
    root.geometry('')
    detector().detect(np.zeros((240,320,3),np.uint8))
    assert not Presence().check(np.zeros((240,320,3),np.uint8),1)
    if len(sys.argv)>3:assert decode(sys.argv[3])[:4]==b'RIFF'
    for p in (0,1):
        for event in (D,A):
            with wave.open(str(voice_path(event,p))) as w:
                assert w.getframerate()==44100 and w.getnframes()>30000
    history.show()
    assert history.prev.disabled and history.next.disabled and not history.visible
    timer.total=[11.,2.,3.]
    timer.history={(datetime.date.today()-datetime.timedelta(days=n)).isoformat():[n,0,0] for n in range(1,17)}
    history.show()
    assert len(history.visible)==8 and history.visible[0]==today()
    history.next.invoke()
    assert len(history.visible)==8 and history.page==1
    history.next.invoke()
    assert len(history.visible)==1 and history.next.disabled
    history.prev.invoke()
    assert history.page==1
    history.back.invoke()
    assert not history.winfo_manager() and home.winfo_manager()
    timer.history.clear()
    timer.total=[0.,0.,0.]
    assert not video_opt.get() and not audio_opt.get()
    from recording import test_recording
    test_recording()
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
