"""One-bit head-and-shoulder portraits. Ink is 1, paper is 0."""
from PIL import Image, ImageDraw

def face(kind, mood):
    im=Image.new("1",(80,78))
    d=ImageDraw.Draw(im)
    def poly(pts,fill): d.polygon(pts,fill=fill,outline=1,width=2)
    def stroke(pts, ink=1, width=2): d.line(pts,fill=ink,width=width,joint="curve")
    def ellipse(box,fill,width=2): d.ellipse(box,fill=fill,outline=1,width=width)
    # Left and right eyes respond independently when puzzled or glancing.
    def eyes(xs,y):
        for i,x in enumerate(xs):
            cy=y-(3 if mood==2 and i==1 else 0)
            if mood == 1:
                stroke([(x-6,cy+2),(x-3,cy-1),(x,cy-2),(x+3,cy-1),(x+6,cy+2)],0,3)
                continue
            if mood in (7,9):
                dy=-4 if mood==7 else 3
                stroke([(x-6,cy),(x,cy+dy),(x+6,cy)],0,5)
                continue
            r=(6,5,7,6,8,6,5,5,8,4)[mood]
            if kind=='terrier' and mood in (0,1,2,3,5,6):
                # A narrow lower eyelid and a catchlight keep dark Boston eyes out of white rings.
                d.arc((x-r-1,cy-r,x+r+1,cy+r),12,171,fill=0,width=2)
                if mood in (2,5): d.arc((x-r,cy-r,x+r,cy+r),195,335,fill=0,width=1)
                dx=-3 if mood==5 else 1 if mood==2 else 0
                d.ellipse((x+dx-2,cy-3,x+dx,cy-1),fill=0)
                if mood in (2,3,6):
                    rise=3 if mood==2 and i==1 else 0
                    stroke([(x-5,cy-r-1-rise),(x,cy-r-3-rise),(x+4,cy-r-2)],0)
                continue
            d.ellipse((x-r-1,cy-r-1,x+r+1,cy+r+1),fill=0,outline=1,width=1)
            dx=-3 if mood==5 else 1 if mood==2 else 0
            dy=2 if mood==5 else 0
            pupil=2 if mood in (4,8) else 4
            d.ellipse((x+dx-pupil,cy+dy-pupil,x+dx+pupil,cy+dy+pupil),fill=1)
            d.point((x+dx-1,cy+dy-2),fill=0)
            tilt=(-1 if i else 1)*(3 if mood in (3,6) else -2 if mood==2 else 0)
            stroke([(x-6,cy-r-3-tilt),(x+6,cy-r-3+tilt)],0,2)
    def mouth(x,y):
        if mood in (4,8):
            ellipse((x-5,y-3,x+5,y+5),1)
            if mood==8:stroke([(x-2,y+2),(x+2,y+2)],0)
        else:
            curve=[1,5,2,-3,0,1,-4,-2,0,1][mood]
            stroke([(x-8,y),(x-3,y+curve),(x+3,y+curve),(x+8,y-(2 if mood==1 else 0))])
    if kind=='terrier':
        # Frontal square skull, short broad muzzle, round eyes and uninterrupted blaze.
        poly([(12,77),(15,70),(25,61),(55,61),(65,70),(68,77)],1)
        poly([(21,63),(33,65),(47,64),(55,61),(52,73),(46,77),(31,77)],0)
        poly([(13,34),(9,20),(9,4),(12,2),(19,8),(26,18),(33,17),(47,17),(54,18),(62,7),(68,2),(70,4),(69,21),(66,32),(66,50),(61,58),(53,64),(27,64),(18,58),(13,50)],1)
        poly([(12,8),(19,16),(22,22),(15,21)],0);poly([(66,8),(64,22),(58,21)],0)
        d.polygon([(37,18),(43,18),(42,30),(44,37),(49,43),(45,47),(33,47),(35,37),(38,31)],fill=0)
        eyes((25,53),34)
        d.ellipse((19,42,43,59),fill=0)
        d.ellipse((36,42,60,59),fill=0)
        d.ellipse((26,48,53,63),fill=0)
        poly([(32,43),(35,41),(44,41),(47,43),(45,47),(40,50),(36,48)],1)
        d.point((36,45),fill=0);d.point((43,45),fill=0)
        stroke([(39,49),(39,53)]);mouth(39,54)
        if mood == 1:
            d.ellipse((36,56,43,62),fill=0,outline=1,width=2)
            stroke([(39,57),(39,59)],1,1)
        for x in (25,28,50,53):d.point((x,52+x%2),fill=1)
    elif kind=='bat':
        poly([(7,74),(14,59),(27,52),(52,52),(66,59),(73,74),(58,68),(54,76),(40,70),(28,76),(23,68)],1)
        poly([(13,36),(6,15),(8,2),(15,4),(26,14),(29,24),(39,22),(50,24),(53,14),(65,3),(72,2),(73,14),(66,36),(68,42),(59,55),(44,61),(35,61),(19,54),(11,44)],1)
        poly([(10,7),(21,16),(25,26),(17,24)],0)
        poly([(69,7),(66,24),(54,27),(58,17)],0)
        eyes((26,53),39)
        ellipse((23,45,56,62),0)
        poly([(32,47),(39,43),(47,47),(40,52)],1)
        mouth(40,54)
        poly([(29,54),(33,55),(31,60)],0)
        poly([(47,55),(51,54),(49,60)],0)
    elif kind=='raccoon':
        poly([(8,77),(16,63),(30,58),(49,58),(65,65),(73,77)],1)
        poly([(6,38),(8,8),(12,6),(25,17),(39,13),(53,17),(68,6),(72,8),(72,37),(77,47),(70,49),(72,54),(61,55),(54,63),(40,69),(25,62),(18,55),(7,54),(10,49),(3,48)],0)
        poly([(11,12),(21,21),(12,25)],1);poly([(67,12),(66,25),(57,21)],1)
        poly([(7,36),(19,27),(29,26),(38,33),(40,36),(45,31),(53,26),(63,27),(73,35),(66,46),(55,49),(46,44),(40,47),(32,44),(24,49),(14,45)],1)
        eyes((24,56),37)
        ellipse((31,46,47,54),1);stroke([(39,53),(39,56)]);mouth(39,57)
        for x in (15,19,60,65):stroke([(x,53),(x-4 if x<30 else x+4,56)],1,1)
    elif kind=='robot':
        stroke([(38,19),(38,11),(33,7)],1,3);ellipse((29,3,36,10),0)
        d.rounded_rectangle((7,18,71,62),radius=7,fill=1)
        d.rounded_rectangle((12,24,66,53),radius=5,fill=1,outline=0,width=2)
        d.rectangle((2,29,6,48),fill=1);d.rectangle((72,29,76,48),fill=1)
        eyes((25,53),37)
        d.rectangle((30,52,49,59),fill=0);mouth(40,54)
        poly([(17,76),(20,65),(33,60),(47,60),(61,65),(66,76)],0)
        for x in (29,34,39,44,49):stroke([(x,67),(x-2,72)])
    if mood==6:
        poly([(72,16),(69,23),(70,26),(74,26),(76,23)],0)
    if mood==7:
        # Peek over the casing, retaining the ears and the squeezed eyes.
        d.rounded_rectangle((7,48,71,74),radius=4,fill=0,outline=1,width=3)
        stroke([(12,54),(64,54)])
        for x in (20,51):d.rounded_rectangle((x,45,x+8,52),radius=2,fill=0,outline=1,width=2)
    if mood==5:
        d.rounded_rectangle((58,50,73,76),radius=3,fill=0,outline=1,width=2)
        d.rectangle((61,54,69,62),outline=1,width=2);d.ellipse((63,66,67,70),fill=1)
    if mood==8:
        for x in (4,73):stroke([(x,28),(x-2,32),(x+1,36),(x-2,39)])
    if mood==1:
        im=im.rotate(-5,resample=Image.Resampling.NEAREST,fillcolor=0)
    return im
