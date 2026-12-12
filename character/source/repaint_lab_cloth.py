"""Repaint the stock 1.1.5 Laboratory UV atlas without altering its geometry."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

ASSETS = Path(__file__).resolve().parents[1] / "assets"

def paint():
    # Stock shader maps divided UV into -128..127 and original body rows.
    yy, xx = np.mgrid[:512,:256]
    x, y = xx - 128, yy + 134
    a = abs(x)
    rgb = []
    for front in (True, False):
        # Shallow folds keep native PSX lighting readable, with darker stitch valleys.
        band = .4*(y-260)
        tone = (4*np.cos(a*.11) + 5*np.exp(-((a-45)/28)**2)
                - 5*np.exp(-((a-33)/10)**2) * np.exp(-((y-256)/77)**2)
                + 1.15*np.sin((x*91+y*113)*.885))
        tone += np.where(y>276, 5*np.cos((a-band*.19)*.31), 0)
        tone += np.where(a>45, 5*np.sin(a*.154+.032*y), 0)
        base=np.array([240,232,236]) if front else np.array([236,227,232])
        rgb.append(np.uint8(np.clip(base+tone[...,None],0,255)))
    im = Image.fromarray(np.concatenate(rgb,axis=1),"RGB")
    draw=ImageDraw.Draw(im)
    def chart(back):
        def xy(seq): return [(x+128+back*256,y-134) for x,y in seq]
        def poly(seq,c): draw.polygon(xy(seq),fill=c)
        def line(seq,c,width=1): draw.line(xy(seq),fill=c,width=width)
        def dot(x,y,r,c): draw.ellipse(xy([(x-r,y-r),(x+r,y+r)]),fill=c)
        return poly,line,dot
    for back in (False,True):
        p,l,d=chart(back)
        for s in (-1,1):
            def poly(seq,c):p([(s*x,y) for x,y in seq],c)
            def line(seq,c,w=1):l([(s*x,y) for x,y in seq],c,w)
            # Turned cuff and shoulder bands follow the compact original sleeve chart.
            poly([(55,158),(65,157),(75,175),(69,189),(59,184)],'#e3d8df')
            line([(58,159),(64,158),(74,175),(69,186)],'#f6eff2',2)
            line([(59,184),(69,188),(75,175)],'#c1afbd')
            poly([(115,171),(127,167),(127,205),(117,203),(115,198)],'#e1d4dd')
            line([(115,171),(116,185),(117,203)],'#ad9aa9',1)
            line([(118,170),(120,188),(121,202)],'#f4ecf0')
            line([(72,180),(88,187),(99,184),(108,192)],'#d2c3ce')
            line([(92,182),(103,180),(111,185)],'#f5edf1')
            if not back:
                # Colored planes of a notched lapel align to the existing opening.
                poly([(8,149),(19,151),(28,162),(32,170),(27,175),(33,181),(24,201),(22,218),(19,213),(15,188),(10,164)],'#c8b9c6')
                poly([(9,150),(18,151),(24,163),(28,168),(24,174),(28,181),(21,198),(18,211),(14,192),(9,161)],'#faf3f6')
                line([(17,152),(23,163),(27,168),(23,175),(27,181),(21,199)],'#b3a1b0')
                line([(17,202),(22,225),(21,243),(17,267),(16,281),(20,301),(31,330),(32,346)],'#bdaabb')
                line([(20,207),(25,225),(24,242),(20,267),(19,281),(23,300),(33,328),(35,346)],'#f9f1f5')
                # Slash pocket and lower panel edge.
                poly([(23,282),(35,277),(36,283),(25,289)],'#cbbac6')
                line([(23,282),(35,277)],'#f7eff3',2)
                line([(25,288),(36,283)],'#ad9bab')
                line([(30,304),(34,319),(43,332),(48,343)],'#d1c0cb')
            else:
                # Back shoulder yoke, lightly pressed princess seams and half belt.
                poly([(1,155),(20,157),(38,168),(41,176),(25,170),(1,164)],'#f5edf1')
                line([(0,164),(19,167),(37,174)],'#b8a6b6',2)
                poly([(11,176),(28,184),(33,205),(21,233),(18,261),(24,287),(36,314),(47,345),(32,345),(19,315),(8,289),(10,264),(16,234),(18,204)],'#dcd0d9')
                line([(24,176),(25,197),(22,224),(17,248),(16,272),(23,299),(37,326),(43,345)],'#c0aebc')
                line([(26,176),(27,197),(24,224),(19,248),(18,273),(25,299),(39,326),(45,345)],'#f0e5ed')
            # Correct shade of doubled facing right at the original fixed hem.
            line([(0,343),(20,343),(42,343),(64,343)],'#c7b6c2')
            line([(0,344),(23,344),(42,344),(64,344)],'#f6eff3')
        if back:
            l([(0,166),(0,227),(0,283),(0,325),(2,343)],'#b8a6b6')
            p([(-17,266),(-13,262),(13,262),(17,266),(12,272),(-12,272)],'#e7dce3')
            l([(-17,266),(-12,272),(12,272),(17,266)],'#b09dab')
            l([(-13,262),(13,262)],'#f8eff5')
            for x0 in (-12,12):
                d(x0,267,1.5,'#ad9a9c');d(x0,266,.6,'#f8eef2')
        else:
            # One chest pocket with a small, asymmetrical trio of pens.
            p([(26,191),(37,191),(36,212),(26,212)],'#c0aebb')
            p([(27,194),(36,194),(35,211),(27,211)],'#e7dbe2')
            l([(26,198),(36,198)],'#a28d9e')
            for x0,h,c in [(28,186,'#7b6576'),(31,184,'#536772'),(34,188,'#956970')]:
                l([(x0,h),(x0,203)],c,2)
                d(x0,h,1,'#b3a1ad')
            l([(26,209),(35,209)],'#fbf3f5')
    im.save(ASSETS / 'lab_cloth.png')

if __name__ == '__main__':
    paint()
