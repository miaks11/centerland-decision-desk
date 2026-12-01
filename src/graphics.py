"""Render the presentation and technical appendix from the solver output."""
from __future__ import annotations
import csv
import json
from pathlib import Path
from collections import Counter, defaultdict
from xml.sax.saxutils import escape
import numpy as np
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import reportlab
from model import ROOT, OUT, DATA

font_dir=Path(reportlab.__file__).parent/'fonts'
for face,file in [('Body','Vera.ttf'),('Bold','VeraBd.ttf'),('Italic','VeraIt.ttf')]:
    if face not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont(face,str(font_dir/file)))
INK='#15363C'; TEAL='#086E65'; LIGHT='#D8ECE2'; MUTED='#48655F'; SAND='#F6F3E9'
PAPER='#FFFEF9'; WHITE='#FFFFFF'; LINE='#CFDAD2'; GOLD='#E8BC75'; RUST='#924C34'; FAINT='#F0F2E9'; SKY='#9DBBC5'
LAND={'Industrial':'#765341','Capital':'#C59533','City':'#D3BE84','Rural':'#B2BEB0','Bridge':'#DC7544','Forest':'#66816B','Airport':'#A39AB4','Mountain':'#8B9DAA','Reservoir':'#315B78','River':'#7CA9C3'}
ZONES={'Very low':'#D1DDD4','Low':'#E5D69C','Medium':'#E5AC70','High':'#C97551','Very high':'#983F3A','Water overlay':'#80A7BD'}
def color(c):return colors.HexColor(c)
def fmt(n,d=2):return f'{n:,.{d}f}'
def money(n,d=2):return f'${fmt(n,d)}bn'
def per(n,d=2):return f'{n*100:.{d}f}%'
def width(s,f,z):return pdfmetrics.stringWidth(str(s),f,z)
def lines(s,w,f,z):
    acc=[]
    for para in str(s).split('\n'):
        buffer=''
        for word in para.split():
            test=f'{buffer} {word}'.strip()
            if buffer and width(test,f,z)>w:
                acc.append(buffer);buffer=word
            else:buffer=test
        acc.append(buffer)
    return acc
class Page:
    def __init__(self,path,w,h,title,trace=False):
        self.w=w;self.h=h;self.c=canvas.Canvas(str(path),pagesize=(w,h),invariant=1,pageCompression=1)
        self.c.setTitle(title);self.c.setAuthor('Bartley & Associates | Centerland case analysis');self.trace=trace;self.pages=[];self.scene=[];self.num=0
    def new(self,bg=PAPER):
        if self.num:self.pages.append(self.scene);self.c.showPage()
        self.num+=1;self.scene=[];self.rect(0,0,self.w,self.h,bg)
    def rect(self,x,y,w,h,fill):
        self.c.setFillColor(color(fill));self.c.rect(x,self.h-y-h,w,h,fill=1,stroke=0)
        if self.trace:self.scene.append(dict(kind='rect',x=x,y=y,w=w,h=h,fill=fill))
    def rule(self,x,y,x2,y2,fill=LINE,lw=1):
        self.c.setStrokeColor(color(fill));self.c.setLineWidth(lw);self.c.line(x,self.h-y,x2,self.h-y2)
        if self.trace:self.scene.append(dict(kind='line',x=x,y=y,x2=x2,y2=y2,fill=fill,lw=lw))
    def txt(self,x,y,s,z=14,f='Body',fill=INK,align='left'):
        s=str(s); self.c.setFillColor(color(fill));self.c.setFont(f,z)
        n=width(s,f,z);tx=x if align=='left' else x-n if align=='right' else x-n/2
        self.c.drawString(tx,self.h-y,s)
        if self.trace:self.scene.append(dict(kind='text',x=tx,y=y,text=s,size=z,face=f,fill=fill,w=n))
    def para(self,x,y,s,w,z=14,lead=None,f='Body',fill=INK):
        lead=lead or z*1.44
        for line in lines(s,w,f,z):
            self.txt(x,y,line,z,f,fill);y+=lead
        return y
    def table(self,x,y,headers,rows,colwidths,rowh=34,fs=15,highlight=(),right=()):
        w=sum(colwidths);off=np.cumsum([0]+colwidths[:-1]);self.rect(x,y,w,rowh,INK)
        for j,h in enumerate(headers):
            self.txt(x+off[j]+(colwidths[j]-9 if j in right else 9),y+rowh*.65,h,fs*.83,'Bold',WHITE,'right' if j in right else 'left')
        for i,row in enumerate(rows):
            pos=y+(i+1)*rowh
            if i in highlight:self.rect(x,pos,w,rowh,LIGHT)
            elif i%2==1:self.rect(x,pos,w,rowh,FAINT)
            for j,s in enumerate(row):
                self.txt(x+off[j]+(colwidths[j]-9 if j in right else 9),pos+rowh*.66,s,fs,'Bold' if i in highlight else 'Body',INK,'right' if j in right else 'left')
            self.rule(x,pos+rowh,x+w,pos+rowh,LINE,.5)
        return y+(len(rows)+1)*rowh
    def footer(self,ref):
        self.rule(43,self.h-36,self.w-43,self.h-36)
        self.txt(43,self.h-17,ref,9,'Body',MUTED)
        self.txt(self.w-43,self.h-17,f'{self.num:02d}',10,'Bold',MUTED,'right')
    def finish(self):
        self.pages.append(self.scene);self.c.save()

