"""Draw four additional one-bit poses for the radiation pets."""
from PIL import Image, ImageDraw

def high_pose(draw, species, pose):
    img = Image.new("L",(84,78),255)
    p = ImageDraw.Draw(img)
    base = draw("curious" if pose=="glance" else "alert")
    if pose=="glance":
        # Tilt the head towards the handheld meter at lower right.
        base=base.resize((58,58),Image.Resampling.LANCZOS).rotate(-12,Image.Resampling.BICUBIC,fillcolor=255)
        img.paste(base,(1,5))
        p.rounded_rectangle((57,44,76,75),radius=3,outline=0,width=3)
        p.rectangle((61,50,72,59),outline=0,width=2)
        p.line([(63,56),(66,55),(68,52),(70,54)],fill=0,width=1)
        p.ellipse((64,64,69,69),fill=0)
        p.line([(48,39),(52,41)],fill=0,width=1)
        return img
    if pose=="tense":
        img.paste(base.resize((66,69),Image.Resampling.LANCZOS),(9,6))
        p.line([(6,28),(3,33),(7,37),(3,42)],fill=0,width=2)
        p.line([(78,32),(81,37),(77,42),(81,46)],fill=0,width=2)
        # Sweat bead above the temple.
        p.polygon([(69,5),(65,12),(66,16),(71,16),(73,13)],fill=0)
        p.point((69,13),fill=255)
        return img
    if pose=="hide":
        img.paste(base.resize((52,50),Image.Resampling.LANCZOS),(13,19))
        p.rounded_rectangle((4,38,73,75),radius=3,fill=255,outline=0,width=3)
        p.line([(8,42),(69,42)],fill=0,width=1)
        if species=="shoebill":
            p.polygon([(51,38),(66,37),(78,41),(74,47),(70,44),(56,43)],fill=255,outline=0,width=2)
        elif species=="gecko":
            p.arc((61,41,81,65),255,115,fill=0,width=4)
        else:
            for x in [19,48]:
                p.rounded_rectangle((x,36,x+9,44),radius=3,fill=255,outline=0,width=2)
        return img
    # The same placard is carried by all four characters. Large block letters survive downsampling.
    img.paste(base.resize((53,52),Image.Resampling.LANCZOS),(15,0))
    p.rectangle((4,42,80,72),fill=255,outline=0,width=3)
    glyphs=["110 101 110 101 101","010 101 111 101 101","101 111 111 111 101","111 100 101 101 111","111 100 110 100 111"]
    for i,letter in enumerate(glyphs):
        for row,line in enumerate(letter.split()):
            for col,bit in enumerate(line):
                if bit=="1":
                    x=10+i*14+col*3;y=49+row*3
                    p.rectangle((x,y,x+2,y+2),fill=0)
    return img
