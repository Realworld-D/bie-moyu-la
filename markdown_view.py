"""Render a Markdown document locally, without executing HTML or fetching resources."""
import html
import webbrowser
import mistune
from mistune.plugins.table import table
from mistune.plugins.task_lists import task_lists
from mistune.plugins.formatting import strikethrough
from style import face, ink, muted, berry, plum

parse=mistune.create_markdown(renderer='ast',plugins=[table,task_lists,strikethrough])

def render(view,text):
    view.config(state='normal')
    view.delete('1.0','end')
    for tag in view.tag_names():
        if tag.startswith('url-'):view.tag_delete(tag)
    for i,size in enumerate((25,20,17,16,15,14),1):
        view.tag_configure(f'h{i}',font=face(size),foreground=ink if i==1 else plum,
                           spacing1=12 if i>1 else 3,spacing3=7)
    view.tag_configure('strong',font=face(15))
    view.tag_configure('emphasis',font=('Microsoft YaHei UI',-15,'italic'))
    view.tag_configure('strikethrough',overstrike=True)
    view.tag_configure('block_quote',foreground=muted,background='#faf5fb',lmargin1=14,lmargin2=14)
    view.tag_configure('codespan',font=('Consolas',-15),background='#f4f2f7')
    view.tag_configure('link',foreground='#3264b6',underline=True)
    view.tag_configure('mark',foreground=berry,font=('Segoe UI Symbol',-16))
    view.tag_configure('done',foreground='#34806c')
    view.tag_configure('table_head',background='#f1eef9',font=face(15))
    view.tag_configure('rule',foreground='#dbcfdc',font=face(6))
    view.tag_bind('link','<Enter>',lambda _:view.config(cursor='hand2'))
    view.tag_bind('link','<Leave>',lambda _:view.config(cursor='arrow'))
    def put(value,tags):
        view.insert('end-1c',value,tags)
    def walk(nodes,tags=()):
        for node in nodes:
            kind=node['type']
            attrs=node.get('attrs',{})
            children=node.get('children',[])
            raw=node.get('raw','')
            if kind=='list':
                depth=attrs['depth']
                indent=f'indent{depth}'
                view.tag_configure(indent,lmargin1=depth*22,lmargin2=depth*22+22)
                for number,item in enumerate(children,attrs.get('start',1)):
                    checked=item.get('attrs',{}).get('checked')
                    marker=(f'{number}.' if attrs['ordered'] else '•') if checked is None else ('☑' if checked else '☐')
                    if marker=='•' and item['children']:
                        first=item['children'][0].get('children',[])
                        if first and first[0].get('raw','').startswith(('✅','☑','☐')):
                            marker=''
                            checked=not first[0]['raw'].startswith('☐')
                    row=tags+(indent,)+(('done',) if checked else ())
                    if marker:put(marker+'  ',row+('mark',))
                    walk(item['children'],row)
            elif kind in ('paragraph','block_text','heading','table_head','table_row'):
                line=tags
                if kind=='heading':line+=(f"h{attrs['level']}",)
                if kind=='table_head':line+=(kind,)
                for index,child in enumerate(children):
                    if index and child['type']=='table_cell':put('    │    ',line)
                    walk([child],line)
                put('\n',line)
            elif kind in ('strong','emphasis','strikethrough','block_quote'):
                walk(children,tags+(kind,))
            elif kind in ('link','image'):
                url=attrs.get('url','')
                style=tags
                if url.lower().startswith(('https://','http://')):
                    tag='url-'+view.index('end-1c')
                    view.tag_bind(tag,'<Button-1>',lambda _,u=url:webbrowser.open(u))
                    style+=('link',tag)
                if kind=='image':put('▧ ',style)
                walk(children,style)
            elif kind in ('block_code','codespan'):
                put(raw+('\n' if kind=='block_code' and not raw.endswith('\n') else ''),tags+('codespan',))
            elif kind=='thematic_break':put('━'*42+'\n',('rule',))
            elif kind=='softbreak':put(' ',tags)
            elif kind=='linebreak' or raw.lower() in ('<br>','<br/>','<br />'):put('\n',tags)
            elif children:walk(children,tags)
            elif kind!='inline_html':put(html.unescape(raw),tags)
    walk(parse(text))
    view.config(state='disabled')
