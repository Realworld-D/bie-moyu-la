"""Floating editor for local UTF-8 Markdown task lists."""
import codecs
import os
from pathlib import Path
import re
import tempfile
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from style import Pill, face, paper, berry, ink, muted, plum

DEFAULT_FILE=Path.home()/'Workspace'/'日常记录'/'TODO.md'

def read_document(path):
    raw=path.read_bytes()
    text=raw.decode('utf-8-sig').replace('\r\n','\n')
    if '\0' in text:raise ValueError('请选择 UTF-8 Markdown 文本。')
    return raw,text

def save_document(path,original,text):
    data=text.replace('\n','\r\n' if b'\r\n' in original else '\n').encode('utf-8')
    if original.startswith(codecs.BOM_UTF8):data=codecs.BOM_UTF8+data
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as tmp:
        staging=Path(tmp.name)
    try:
        staging.write_bytes(data)
        if path.read_bytes()!=original:
            raise ValueError('文件已被其他程序修改，未覆盖。请先复制你的改动，再重新载入。')
        os.replace(staging,path)
    finally:
        staging.unlink(missing_ok=True)
    return data

class TaskBoard:
    def __init__(self,root,cfg,persist):
        self.root=root
        self.cfg=cfg.setdefault('board',{})
        self.persist=persist
        self.win=None
        self.path=Path(self.cfg.get('path') or DEFAULT_FILE)
        self.locked=self.cfg.get('locked',False)
        self.pinned=self.cfg.get('pinned',False)
        self.timer=None
        self.button=None
        self.anchor=None

    def toggle(self):
        if self.win is None:self.open()
        else:self.close()

    def open(self):
        if self.win is not None:return
        w=self.win=tk.Toplevel(self.root,bg=paper,highlightthickness=2,highlightbackground='#ecc4d2')
        w.withdraw()
        w.title('别摸鱼啦 · 任务板')
        w.overrideredirect(True)
        sw,sh=w.winfo_screenwidth(),w.winfo_screenheight()
        width,height,x,y=self.cfg.get('position',[446,530,self.root.winfo_rootx()+470,self.root.winfo_rooty()])
        width,height=min(width,sw),min(height,sh-55)
        if x+width>sw:x=max(0,self.root.winfo_rootx()-width-10)
        w.geometry(f'{width}x{height}+{max(0,x)}+{max(0,min(y,sh-height-50))}')
        w.protocol('WM_DELETE_WINDOW',self.close)
        def line():
            f=tk.Frame(w,bg=paper)
            f.pack(fill='x',padx=10,pady=4)
            return f
        top=line()
        title=tk.Label(top,text='  ✦  任务板',fg=berry,bg=paper,font=face(18))
        title.pack(side='left',fill='x',expand=True,anchor='w')
        title.config(anchor='w')
        for item in (title,top):
            item.bind('<ButtonPress-1>',self.begin)
            item.bind('<B1-Motion>',self.move)
        self.title=title
        self.pin=Pill(top,'置顶',self.pin_toggle,w=76)
        self.pin.pack(side='left',padx=3)
        self.lock=Pill(top,'锁定',self.lock_toggle,True,w=68)
        self.lock.pack(side='left',padx=3)
        Pill(top,'×',self.close,w=34).pack(side='right')
        tools=line()
        self.pick=Pill(tools,'选择文件',self.choose,w=84,h=30)
        self.pick.pack(side='right')
        self.name=tk.Label(tools,bg=paper,fg=ink,font=face(13),anchor='w')
        self.name.pack(side='left',fill='x',expand=True)
        footer=line()
        footer.pack_configure(side='bottom')
        self.grip=tk.Label(footer,text='◢',fg=muted,bg=paper,font=face(14))
        self.grip.pack(side='right',anchor='s')
        self.grip.bind('<ButtonPress-1>',self.begin)
        self.grip.bind('<B1-Motion>',self.resize)
        self.save_btn=Pill(footer,'保存',self.save,True,w=68)
        self.save_btn.pack(side='right',padx=4)
        self.refresh=Pill(footer,'重载',self.reload,w=58)
        self.refresh.pack(side='right')
        self.status=tk.Label(footer,bg=paper,fg=muted,font=face(12,False),anchor='w')
        self.status.pack(side='left',fill='x',expand=True)
        content=tk.Frame(w,bg='white',highlightthickness=1,highlightbackground='#f2dce4')
        content.pack(fill='both',expand=True,padx=12,pady=3)
        scroll=ttk.Scrollbar(content)
        scroll.pack(side='right',fill='y')
        e=self.editor=tk.Text(content,wrap='char',undo=True,maxundo=160,bd=0,highlightthickness=0,
            padx=14,pady=10,bg='white',fg=ink,font=face(14,False),insertbackground=berry,
            selectbackground='#ffd7e2',selectforeground=ink,spacing1=3,spacing3=4,
            yscrollcommand=scroll.set,width=1,height=1)
        scroll.config(command=e.yview)
        e.pack(fill='both',expand=True)
        e.tag_configure('h1',font=face(21),foreground=berry,spacing3=6)
        e.tag_configure('h2',font=face(16),foreground=plum,spacing1=7)
        e.tag_configure('done',foreground='#347967',lmargin2=14)
        e.tag_configure('item',lmargin2=14)
        e.tag_configure('bullet',foreground=berry,font=face(15))
        e.bind('<<Modified>>',self.modified)
        e.bind('<Button-1>',lambda event:e.focus_force())
        w.bind('<Control-s>',lambda event:self.save())
        w.bind('<Alt-F4>',lambda event:self.close())
        self.raw=None
        self.original=''
        self.dirty=False
        self.conflict=False
        self.load(self.path,quiet=True)
        self.apply_controls()
        w.deiconify()
        w.lift()
        e.focus_force()
        if self.button:self.button.config(text='关闭任务板')
        self.timer=w.after(2000,self.poll)

    def begin(self,e):
        if self.locked:return
        w=self.win
        self.anchor=(e.x_root,e.y_root,w.winfo_x(),w.winfo_y(),w.winfo_width(),w.winfo_height())

    def move(self,e):
        if self.locked or not self.anchor:return
        a,b,x,y,width,height=self.anchor
        w=self.win
        x=max(0,min(x+e.x_root-a,w.winfo_screenwidth()-width))
        y=max(0,min(y+e.y_root-b,w.winfo_screenheight()-55))
        w.geometry(f'+{x}+{y}')

    def resize(self,e):
        if self.locked or not self.anchor:return
        a,b,x,y,width,height=self.anchor
        self.win.geometry(f'{max(390,width+e.x_root-a)}x{max(245,height+e.y_root-b)}')

    def apply_controls(self):
        self.anchor=None
        self.win.attributes('-topmost',self.pinned)
        self.pin.config(text='取消置顶' if self.pinned else '置顶')
        self.lock.config(text='解锁' if self.locked else '锁定')
        self.title.config(cursor='arrow' if self.locked else 'fleur')
        self.grip.config(text='' if self.locked else '◢',cursor='arrow' if self.locked else 'size_nw_se')
        self.pick.config(state='disabled' if self.locked else 'normal')
        disabled=self.locked or self.raw is None
        self.editor.config(state='disabled' if disabled else 'normal')
        self.save_btn.config(state='disabled' if disabled else 'normal')
        self.refresh.config(state='disabled' if self.locked else 'normal')
        self.name.config(text=self.path.name if len(self.path.name)<=28 else self.path.name[:22]+'… .md')
        self.update_status()

    def update_status(self):
        msg='已锁定 · 只读' if self.locked else '可编辑 · Ctrl+S 保存'
        if self.dirty:msg='有未保存的修改'
        if self.conflict:msg='磁盘文件有变化，未覆盖'
        if self.raw is None:msg='无法读取，请选择文件'
        self.status.config(text=msg,fg=berry if self.conflict or self.dirty else muted)

    def remember(self):
        w=self.win
        self.cfg.update(path=str(self.path),locked=self.locked,pinned=self.pinned,
                        position=[w.winfo_width(),w.winfo_height(),w.winfo_x(),w.winfo_y()])
        self.persist()

    def pin_toggle(self):
        self.pinned=not self.pinned
        self.apply_controls()
        self.remember()

    def lock_toggle(self):
        if not self.locked and self.dirty and not self.save():return
        self.locked=not self.locked
        self.apply_controls()
        self.remember()

    def highlight(self):
        e=self.editor
        for tag in ('h1','h2','item','bullet','done'):e.tag_remove(tag,'1.0','end')
        for i,line in enumerate(e.get('1.0','end-1c').split('\n'),1):
            a,b=f'{i}.0',f'{i}.end'
            if line.startswith('# '):e.tag_add('h1',a,b)
            elif re.match(r'^#{2,6}\s',line):e.tag_add('h2',a,b)
            elif re.match(r'^\s*[-*+]\s',line):
                if re.match(r'^\s*[-*+]\s+(✅|\[[xX]\])',line):e.tag_add('done',a,b)
                else:
                    e.tag_add('item',a,b)
                    e.tag_add('bullet',a,a+' +1c')

    def modified(self,event):
        if not self.win or not self.editor.edit_modified():return
        self.editor.edit_modified(False)
        self.dirty=self.editor.get('1.0','end-1c')!=self.original
        self.highlight()
        self.update_status()

    def load(self,path,quiet=False):
        try:raw,text=read_document(path)
        except (OSError,ValueError) as exc:
            if not quiet:messagebox.showerror('读取失败',str(exc),parent=self.win)
            return False
        e=self.editor
        pos=e.yview()[0] if self.path==path and self.raw is not None else 0
        self.path,self.raw,self.original=path,raw,text
        self.dirty=self.conflict=False
        e.config(state='normal')
        e.delete('1.0','end')
        e.insert('1.0',text)
        e.edit_reset()
        e.edit_modified(False)
        self.highlight()
        e.yview_moveto(pos)
        self.apply_controls()
        return True

    def poll(self):
        try:
            if self.path.read_bytes()!=self.raw:
                if self.dirty or not self.load(self.path,quiet=True):self.conflict=True
            else:self.conflict=False
        except OSError:self.conflict=True
        self.update_status()
        self.timer=self.win.after(2000,self.poll)

    def save(self):
        if self.locked or self.raw is None:return False
        text=self.editor.get('1.0','end-1c')
        if text==self.original:return True
        try:self.raw=save_document(self.path,self.raw,text)
        except (OSError,ValueError) as exc:
            messagebox.showerror('保存失败',str(exc),parent=self.win)
            return False
        self.original=text
        self.dirty=self.conflict=False
        self.update_status()
        self.status.config(text='已保存')
        return True

    def can_leave(self):
        if self.editor.get('1.0','end-1c')==self.original:return True
        answer=messagebox.askyesnocancel('任务板','要保存当前文件的修改吗？',parent=self.win)
        return answer is not None and (not answer or self.save())

    def reload(self):
        if not self.locked and self.can_leave():self.load(self.path)

    def choose(self):
        if self.locked:return
        name=filedialog.askopenfilename(parent=self.win,title='选择任务清单',initialdir=str(self.path.parent),
                                        filetypes=[('Markdown','*.md *.markdown')])
        if name and self.can_leave() and self.load(Path(name).resolve()):self.remember()

    def close(self):
        if self.win is None:return True
        if not self.can_leave():return False
        self.remember()
        self.win.after_cancel(self.timer)
        self.win.destroy()
        self.win=None
        if self.button:self.button.config(text='任务板')
        return True


def test_board(board):
    from types import SimpleNamespace
    with tempfile.TemporaryDirectory() as folder:
        p=Path(folder)/'测试清单.md'
        p.write_bytes(codecs.BOM_UTF8+'# TODO\r\n- ✅ 完成\r\n'.encode())
        board.path=p
        assert board.win is None
        board.button.invoke()
        board.root.update()
        assert board.raw==p.read_bytes()
        board.editor.insert('end-1c','- 任务')
        board.root.update()
        assert board.dirty
        board.lock.invoke()
        board.root.update()
        assert p.read_bytes()==codecs.BOM_UTF8+'# TODO\r\n- ✅ 完成\r\n- 任务'.encode()
        assert board.editor.cget('state')=='disabled' and board.pick.disabled
        pos=board.win.geometry()
        board.editor.insert('1.0','fail')
        event=SimpleNamespace(x_root=40,y_root=40)
        board.begin(event)
        event.x_root+=30
        board.move(event)
        board.resize(event)
        board.root.update()
        assert board.win.geometry()==pos and board.editor.get('1.0','end-1c')==board.original
        board.pin.invoke()
        board.root.update()
        assert board.win.attributes('-topmost')
        board.root.withdraw()
        board.root.update()
        assert board.win.winfo_ismapped()
        board.root.deiconify()
        board.lock.invoke()
        assert board.editor.cget('state')=='normal'
        board.pin.invoke()
        board.root.update()
        assert not board.win.attributes('-topmost')
        board.close()
        assert board.win is None
        try:save_document(p,b'outdated','overwritten')
        except ValueError:pass
        else:raise AssertionError('external changes overwritten')
        assert p.read_bytes().startswith(codecs.BOM_UTF8)
