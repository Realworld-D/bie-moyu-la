"""Calendar-day summaries for the main window."""
import tkinter as tk
from pathlib import Path
from style import Pill,paper,ink,muted,berry,plum,face,roundbox,dot,star

PAGE_SIZE=8

class HistoryView(tk.Frame):
    def __init__(self,root,home,timer,clock):
        super().__init__(root,bg=paper)
        self.home=home
        self.timer=timer
        self.clock=clock
        self.page=0
        self.c=c=tk.Canvas(self,width=452,height=642,bg=paper,highlightthickness=0)
        c.pack()
        self.back=Pill(c,'‹  返回首页',self.hide,w=98,h=34)
        c.create_window(65,28,window=self.back)
        c.create_text(226,28,text='每日记录',font=face(22),fill=ink)
        star(c,164,26,8,'#f3ae54')
        star(c,287,26,8,'#f3ae54')
        self.images=[]
        for i in (0,3):
            img=tk.PhotoImage(file=str(Path(__file__).parent/'poses'/f'{i}.png')).subsample(2)
            self.images.append(img)
        roundbox(c,16,56,436,136,21,'#ffe8ed')
        c.create_image(71,94,image=self.images[0])
        c.create_image(381,94,image=self.images[1])
        for x,y in [(119,82),(327,108),(107,116),(343,73)]:star(c,x,y,6,'white')
        c.create_text(226,83,text='累计专注',fill=berry,font=face(13))
        self.summary=c.create_text(226,110,font=('Consolas',-24,'bold'),fill=ink)
        roundbox(c,16,150,436,554,20,'white','#f2dce4')
        roundbox(c,23,158,429,196,13,'#f9eff6')
        self.xs=(84,195,287,378)
        self.colors=(ink,'#17776a',berry,plum)
        for i,title in enumerate(('日期','专注','走神','离开')):
            if i:dot(c,self.xs[i]-24,177,4,self.colors[i])
            c.create_text(self.xs[i],177,text=title,font=face(14),fill=self.colors[i])
        self.prev=Pill(c,'‹  上一页',lambda:self.draw(self.page-1),w=103,h=38)
        self.next=Pill(c,'下一页  ›',lambda:self.draw(self.page+1),w=103,h=38)
        c.create_window(69,586,window=self.prev)
        c.create_window(383,586,window=self.next)
        self.indicator=c.create_text(226,586,font=face(14),fill=ink)
        self.footer=c.create_text(226,622,font=face(12,False),fill=muted)
        for key,fn in [('<Escape>',self.hide),('<Left>',self.prev.invoke),('<Right>',self.next.invoke)]:
            root.winfo_toplevel().bind(key,lambda e,action=fn:action() if self.winfo_manager() else None)

    def show(self):
        self.home.pack_forget()
        self.pack()
        self.draw(0)
        self.back.focus_set()

    def hide(self):
        self.pack_forget()
        self.home.pack()
        self.home.focus_set()

    def draw(self,page):
        c=self.c
        c.delete('day')
        by_day=self.timer.records()
        days=sorted(by_day,reverse=True)
        count=max(1,(len(days)+PAGE_SIZE-1)//PAGE_SIZE)
        self.page=max(0,min(page,count-1))
        start=self.page*PAGE_SIZE
        self.visible=days[start:start+PAGE_SIZE]
        c.itemconfig(self.summary,text=self.clock(sum(t[0] for t in by_day.values())))
        for i,day in enumerate(self.visible):
            y=220+i*43
            current=day==self.timer.day
            if current or i%2:
                roundbox(c,23,y-19,429,y+19,11,'#fff0f3' if current else '#fbf8fe',tags='day')
            if current:
                c.create_text(37,y,text='★',font=face(12),fill='#ce587b',tags='day')
            c.create_text(84,y,text=day,font=('Consolas',-14,'bold' if current else 'normal'),
                          fill=berry if current else ink,tags='day')
            for j,v in enumerate(by_day[day],1):
                c.create_text(self.xs[j],y,text=self.clock(v),font=('Consolas',-15,'bold'),
                              fill=self.colors[j] if int(v) else '#9a8c9c',tags='day')
        if len(self.visible)<=2:
            c.create_image(226,372,image=self.images[0],tags='day')
            c.create_text(226,437,text='每天的专注时光，都会记在这里',font=face(13,False),fill=muted,tags='day')
        self.prev.config(state='normal' if self.page else 'disabled')
        self.next.config(state='normal' if self.page+1<count else 'disabled')
        c.itemconfig(self.indicator,text=f'第 {self.page+1} / {count} 页')
        c.itemconfig(self.footer,text=f'共 {len(days)} 天    ·    每页 {PAGE_SIZE} 天    ·    ★ 今天')
