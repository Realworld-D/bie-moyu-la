"""Floating editor for local UTF-8 Markdown task lists."""
import codecs
import os
from pathlib import Path
from markdown_view import render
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
    return replace_document(path,original,data)

def replace_document(path,original,data):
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
        footer=line()
        footer.pack_configure(side='bottom')
        self.grip=tk.Label(footer,text='◢',fg=muted,bg=paper,font=face(14))
        self.grip.pack(side='right',anchor='s')
        self.grip.bind('<ButtonPress-1>',self.begin)
        self.grip.bind('<B1-Motion>',self.resize)
        self.save_btn=Pill(footer,'编辑',self.edit_or_save,True,w=68)
        self.save_btn.pack(side='right',padx=4)
        self.refresh=Pill(footer,'重载',self.reload,w=58)
        self.refresh.pack(side='right')
        self.pick=Pill(footer,'选择文件',self.choose,w=84)
        self.pick.pack(side='right',padx=4)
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
        self.scroll=scroll
        self.preview=tk.Text(content,wrap='char',bd=0,highlightthickness=0,padx=20,pady=12,
            bg='white',fg=ink,font=face(15,False),spacing1=3,spacing2=3,spacing3=4,
            selectbackground='#ffd7e2',selectforeground=ink,width=1,height=1,cursor='arrow',state='disabled')
        self.preview.bind('<Button-1>',self.click_box)
        self.preview.bind('<Motion>',self.hover_box)
        self.editing=False
        self.switch_view(False)
        self.edge=''
        w.bind('<Motion>',self.hover_edge)
        w.bind('<ButtonPress-1>',self.start_edge)
        w.bind('<B1-Motion>',self.drag_edge)
        w.bind('<ButtonRelease-1>',lambda _:setattr(self,'edge',''))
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
        self.preview.focus_force()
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

    def edges(self,event):
        w=self.win
        if self.locked or event.widget!=w:return ''
        return ('n' if event.y<6 else 's' if event.y>=w.winfo_height()-6 else '')+(
                'w' if event.x<8 else 'e' if event.x>=w.winfo_width()-8 else '')

    def hover_edge(self,event):
        edge=self.edges(event)
        self.win.config(cursor={'n':'size_ns','s':'size_ns','w':'size_we','e':'size_we',
            'nw':'size_nw_se','se':'size_nw_se','ne':'size_ne_sw','sw':'size_ne_sw'}.get(edge,'arrow'))

    def start_edge(self,event):
        self.edge=self.edges(event)
        if self.edge:self.begin(event)

    def drag_edge(self,event):
        if self.locked or not self.edge or not self.anchor:return
        a,b,x,y,width,height=self.anchor
        dx,dy=event.x_root-a,event.y_root-b
        right,bottom=x+width,y+height
        if 'w' in self.edge:x=max(0,min(x+dx,right-390))
        if 'n' in self.edge:y=max(0,min(y+dy,bottom-245))
        if 'e' in self.edge:right=max(x+390,right+dx)
        if 's' in self.edge:bottom=max(y+245,bottom+dy)
        self.win.geometry(f'{right-x}x{bottom-y}+{x}+{y}')

    def apply_controls(self):
        self.anchor=None
        self.win.attributes('-alpha',.72 if self.locked else 1.0)
        self.win.attributes('-topmost',self.pinned)
        self.pin.config(text='取消置顶' if self.pinned else '置顶')
        self.lock.config(text='解锁' if self.locked else '锁定')
        self.title.config(cursor='arrow' if self.locked else 'fleur')
        self.grip.config(text='' if self.locked else '◢',cursor='arrow' if self.locked else 'size_nw_se')
        self.pick.config(state='disabled' if self.locked else 'normal')
        disabled=self.locked or self.raw is None
        self.editor.config(state='normal' if self.editing and not disabled else 'disabled')
        self.save_btn.config(text='保存' if self.editing else '编辑',state='disabled' if disabled else 'normal')
        self.refresh.config(state='disabled' if self.locked else 'normal')
        self.update_status()

    def update_status(self):
        msg='已锁定 · 只读' if self.locked else ('编辑中 · Ctrl+S' if self.editing else '阅读模式')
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
        if not self.locked and self.editing and not self.save():return
        self.locked=not self.locked
        self.apply_controls()
        self.remember()

    def switch_view(self,editing,pos=0):
        self.editing=editing
        current,other=(self.editor,self.preview) if editing else (self.preview,self.editor)
        other.config(yscrollcommand='')
        other.pack_forget()
        self.scroll.config(command=current.yview)
        current.config(yscrollcommand=self.scroll.set)
        current.pack(fill='both',expand=True)
        current.update_idletasks()
        current.yview_moveto(pos)

    def box_at(self,event):
        if self.locked or self.editing or self.raw is None:return None
        view=self.preview
        index=view.index(f'@{event.x},{event.y}')
        bounds=view.bbox(index)
        if not bounds:return None
        x,y,width,height=bounds
        if x<=event.x<x+width and y<=event.y<y+height:
            for tag in view.tag_names(index):
                if tag in view.boxes:return view.boxes[tag]

    def hover_box(self,event):
        view=self.preview
        link='link' in view.tag_names(f'@{event.x},{event.y}')
        view.config(cursor='hand2' if link or self.box_at(event) else 'arrow')

    def click_box(self,event):
        span=self.box_at(event)
        if not span:return
        start,end=span
        old=self.original[start:end]
        new={'[ ]':'[x]','[x]':'[ ]','[X]':'[ ]','☐':'☑','☑':'☐','✅':'[ ]'}[old.rstrip('\ufe0f')]
        if old.startswith('✅') and end<len(self.original) and not self.original[end].isspace():
            new+=' '
        text=self.original[:start]+new+self.original[end:]
        # Map the normalized character offset back to the exact original line
        # so a single click preserves even mixed CRLF/LF and the UTF-8 BOM.
        source=self.raw.decode('utf-8')
        lines=source.split('\n')
        line=self.original.count('\n',0,start)
        column=start-self.original.rfind('\n',0,start)-1
        if line==0 and source.startswith('\ufeff'):column+=1
        current=lines[line]
        if current[column:column+len(old)]!=old:return 'break'
        lines[line]=current[:column]+new+current[column+len(old):]
        try:
            self.raw=replace_document(self.path,self.raw,'\n'.join(lines).encode('utf-8'))
        except (OSError,ValueError) as exc:
            messagebox.showerror('任务未更新',str(exc),parent=self.win)
            return 'break'
        self.original=text
        self.conflict=False
        pos=self.preview.yview()[0]
        render(self.preview,text)
        self.preview.yview_moveto(pos)
        self.status.config(text='已保存',fg=muted)
        return 'break'

    def edit_or_save(self):
        if self.locked or self.raw is None:return
        if self.editing:return self.save()
        e=self.editor
        e.config(state='normal')
        e.delete('1.0','end')
        e.insert('1.0',self.original)
        e.edit_reset()
        e.edit_modified(False)
        self.switch_view(True,self.preview.yview()[0])
        self.apply_controls()
        e.mark_set('insert','@0,0')
        e.focus_force()

    def modified(self,event):
        if not self.win or not self.editing or not self.editor.edit_modified():return
        self.editor.edit_modified(False)
        self.dirty=self.editor.get('1.0','end-1c')!=self.original
        self.update_status()

    def load(self,path,quiet=False):
        try:raw,text=read_document(path)
        except (OSError,ValueError) as exc:
            if not quiet:messagebox.showerror('读取失败',str(exc),parent=self.win)
            return False
        current=self.editor if self.editing else self.preview
        pos=current.yview()[0] if self.path==path and self.raw is not None else 0
        self.path,self.raw,self.original=path,raw,text
        self.dirty=self.conflict=False
        render(self.preview,text)
        self.switch_view(False,pos)
        self.apply_controls()
        return True

    def poll(self):
        try:
            if self.path.read_bytes()!=self.raw:
                if self.editing or not self.load(self.path,quiet=True):self.conflict=True
            else:self.conflict=False
        except OSError:self.conflict=True
        self.update_status()
        self.timer=self.win.after(2000,self.poll)

    def save(self):
        if self.locked or not self.editing or self.raw is None:return False
        text=self.editor.get('1.0','end-1c')
        try:
            if text!=self.original:self.raw=save_document(self.path,self.raw,text)
            elif self.path.read_bytes()!=self.raw:return self.load(self.path)
        except (OSError,ValueError) as exc:
            messagebox.showerror('保存失败',str(exc),parent=self.win)
            return False
        self.original=text
        self.dirty=self.conflict=False
        render(self.preview,text)
        self.switch_view(False,self.editor.yview()[0])
        self.apply_controls()
        self.preview.focus_force()
        self.status.config(text='已保存')
        return True

    def can_leave(self):
        if not self.editing or self.editor.get('1.0','end-1c')==self.original:return True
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
        assert board.raw==p.read_bytes() and not board.editing
        assert board.preview.get('1.0','1.end')=='TODO' and board.preview.tag_ranges('h1')
        assert board.preview.cget('state')=='disabled'
        height=board.win.winfo_height()
        event=SimpleNamespace(widget=board.win,x=80,y=height-2,x_root=80,y_root=height)
        board.start_edge(event)
        event.y_root+=70
        board.drag_edge(event)
        board.root.update()
        assert board.win.winfo_height()==height+70
        board.save_btn.invoke()
        assert board.editing and board.editor.get('1.0','end-1c')==board.original
        board.editor.insert('end-1c','- 任务')
        board.root.update()
        assert board.dirty
        board.save_btn.invoke()
        assert not board.editing and '任务' in board.preview.get('1.0','end')
        board.save_btn.invoke()
        board.lock.invoke()
        board.root.update()
        assert p.read_bytes()==codecs.BOM_UTF8+'# TODO\r\n- ✅ 完成\r\n- 任务'.encode()
        assert board.editor.cget('state')=='disabled' and board.pick.disabled
        assert not board.editing and 0.7<board.win.attributes('-alpha')<0.74
        pos=board.win.geometry()
        board.editor.insert('1.0','fail')
        event=SimpleNamespace(x_root=40,y_root=40)
        board.begin(event)
        event.x_root+=30
        board.move(event)
        board.resize(event)
        board.root.update()
        assert board.win.geometry()==pos and board.preview.get('1.0','1.end')=='TODO'
        board.pin.invoke()
        board.root.update()
        assert board.win.attributes('-topmost')
        board.root.withdraw()
        board.root.update()
        assert board.win.winfo_ismapped()
        board.root.deiconify()
        board.lock.invoke()
        assert board.win.attributes('-alpha')==1 and not board.editing
        board.pin.invoke()
        board.root.update()
        assert not board.win.attributes('-topmost')
        sample='~~~\r\n- [ ] 同名\r\n~~~\r\n\r\n- [ ] 同名\r\n  - [x] 同名\r\n- ✅ 完成\r\n'
        initial=codecs.BOM_UTF8+sample.encode()
        p.write_bytes(initial)
        board.reload()
        board.root.update()
        view=board.preview
        assert len(view.boxes)==3
        def click(n):
            tag=list(view.boxes)[n]
            x,y,w,h=view.bbox(view.tag_ranges(tag)[0])
            for action in ('<ButtonPress-1>','<ButtonRelease-1>'):
                view.event_generate(action,x=x+w//2,y=y+h//2)
            board.root.update()
        board.lock.invoke()
        click(0)
        assert p.read_bytes()==initial
        board.lock.invoke()
        click(0)
        assert p.read_bytes()==initial.replace(b'\r\n\r\n- [ ]',b'\r\n\r\n- [x]')
        click(0)
        assert p.read_bytes()==initial
        click(1)
        assert p.read_bytes()==initial.replace(b'[x]',b'[ ]')
        click(2)
        assert p.read_bytes()==initial.replace(b'[x]',b'[ ]').replace('✅'.encode(),b'[ ]')
        long_list=codecs.BOM_UTF8+b'- [ ] a\n'+b'- [ ] b\r\n'*99
        p.write_bytes(long_list)
        board.reload()
        board.root.update()
        view.yview_moveto(.5)
        board.root.update()
        pos=view.yview()[0]
        click(52)
        assert abs(view.yview()[0]-pos)<.01
        offset=long_list.index(b'- [ ] b')+51*len(b'- [ ] b\r\n')
        assert p.read_bytes()==long_list[:offset]+long_list[offset:].replace(b'[ ]',b'[x]',1)
        board.close()
        assert board.win is None
        try:save_document(p,b'outdated','overwritten')
        except ValueError:pass
        else:raise AssertionError('external changes overwritten')
        assert p.read_bytes().startswith(codecs.BOM_UTF8)
