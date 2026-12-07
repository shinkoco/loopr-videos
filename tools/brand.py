"""Charte LOOPR : palette + wordmark (L, P, R en Montserrat 800 ; les deux O sont de vrais cercles)."""
import os, math
from PIL import Image, ImageDraw, ImageFont
BLUE=(22,84,255); NAVY=(11,19,48); WHITE=(255,255,255); ICE=(201,219,255); DEEP=(14,62,214)
RATIO=0.444   # rayon intérieur / extérieur de l'anneau (identique avatar, bannière, wordmark)
M=os.path.join(os.path.dirname(__file__),"fonts","Montserrat.ttf")
def mont(sz,w=800):
    f=ImageFont.truetype(M,sz)
    try: f.set_variation_by_axes([w])
    except Exception: pass
    return f
def stem(sz):
    f=mont(sz); im=Image.new("L",(sz*2,sz*2),0); d=ImageDraw.Draw(im); d.text((10,10),"L",font=f,fill=255)
    bb=im.getbbox(); y=bb[1]+(bb[3]-bb[1])//3
    r=im.crop((bb[0],y,bb[2],y+1)).getbbox()
    return r[2]-r[0], bb[3]-bb[1]
def ringlayer(size,cx,cy,D,stroke,col,ss=4):
    L=Image.new("RGBA",(size[0]*ss,size[1]*ss),(0,0,0,0)); d=ImageDraw.Draw(L)
    R=D*ss/2; r=R-stroke*ss; X,Y=cx*ss,cy*ss
    d.ellipse([X-R,Y-R,X+R,Y+R],fill=col); d.ellipse([X-r,Y-r,X+r,Y+r],fill=(0,0,0,0))
    return L.resize(size,Image.LANCZOS)
def wordmark(sz,col=WHITE,gap=None):
    st,cap=stem(sz); D=int(cap*1.03); gap=gap if gap is not None else int(sz*0.05)
    f=mont(sz); pad=sz//2; W=sz*6; H=sz*2
    img=Image.new("RGBA",(W,H),(0,0,0,0)); base=int(H*0.75)
    def glyph(ch,x):
        t=Image.new("L",(sz*2,sz*2),0); ImageDraw.Draw(t).text((10,10),ch,font=f,fill=255); bb=t.getbbox()
        g=t.crop(bb); layer=Image.new("RGBA",(W,H),(0,0,0,0))
        layer.paste(Image.new("RGBA",g.size,tuple(col)+(255,)),(int(x),base-g.height),g)
        img.alpha_composite(layer); return x+g.width
    x=pad; x=glyph("L",x)+gap
    for _ in range(2):
        img.alpha_composite(ringlayer((W,H),x+D/2,base-cap/2,D,st,tuple(col)+(255,))); x+=D+gap
    x=glyph("P",x)+gap; x=glyph("R",x)
    return img.crop(img.getbbox())
