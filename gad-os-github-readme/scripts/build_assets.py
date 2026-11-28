from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]; out=root/'assets'; out.mkdir(exist_ok=True)
im=Image.open(sys.argv[1]).convert('RGB'); s=im.width/1024

def crop(box): return im.crop(tuple(round(x*s) for x in box))
def save(name,box): crop(box).save(out/(name+'.png'))
save('hero',(216,147,1012,526))
save('projects-heading',(216,527,1012,575))
save('now-and-stack',(216,797,1012,997))
save('telemetry-heading',(216,999,1012,1044))
save('connect-heading',(216,1236,1012,1280))
# Reuse the original project imagery but correct generated copy and unsupported status claims.
font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'; bold='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
def f(n,b=False): return ImageFont.truetype(bold if b else font,n)
items=[('neighborly','Neighborly',['Local marketplace and','community exchange.'],'#cb8cff',(238,580,419,789)),('kynovar','Kynovar',['AI-driven physics and','scientific discovery.'],'#64e7e4',(431,580,613,789)),('soe','SOE',['Autonomous AI video','clipping pipeline.'],'#ffd178',(624,580,807,789)),('andy8','Andy-8',['Multi-drone mesh and','telemetry research.'],'#cb8cff',(818,580,1002,789))]
for name,title,lines,color,box in items:
    card=crop(box).resize((360,420),Image.Resampling.LANCZOS); d=ImageDraw.Draw(card)
    d.rounded_rectangle((5,5,354,415),radius=18,outline=color,width=3)
    # keep original 3D artwork below, replace the misleading text and badges
    d.rectangle((14,13,346,153),fill='#111925'); d.text((22,24),title,font=f(32,True),fill=color)
    for i,line in enumerate(lines): d.text((22,75+i*29),line,font=f(23),fill='#e2e8f0')
    if name=='andy8':
        # Original mockup robot is misleading for a drone project; retain palette, draw quadcopter silhouette.
        d.rounded_rectangle((24,154,336,342),radius=18,fill='#171b32');
        for x,y in [(94,198),(266,198),(94,295),(266,295)]:
            d.line((180,246,x,y),fill='#a78bfa',width=12); d.ellipse((x-39,y-12,x+39,y+12),outline='#c4b5fd',width=4); d.ellipse((x-9,y-9,x+9,y+9),fill='#d8b4fe')
        d.rounded_rectangle((145,218,215,275),radius=15,fill='#38436a',outline='#7dd3fc',width=3); d.ellipse((170,237,190,257),fill='#67e8f9')
    d.rectangle((12,350,348,407),fill='#111925'); d.text((23,366),'VIEW PROJECT  ↗',font=f(21,True),fill=color)
    card.save(out/(name+'.png'))
# Use actual link button artwork, separately clickable.
for name,box in [('portfolio',(253,1288,423,1340)),('linkedin',(439,1288,609,1340)),('github',(627,1288,800,1340)),('email',(819,1288,988,1340))]: save(name,box)
