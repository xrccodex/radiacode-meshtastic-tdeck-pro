"""Upper-range portraits and small face gestures for the eight one-bit characters."""
from PIL import Image, ImageChops, ImageDraw

# Head bounds on the 56 × 54 walking character. Keep the eyes and breed markings in the home silhouette.
HEAD = {
    "shoebill": (20, 4, 54, 25), "terrier": (20, 2, 50, 31),
    "raccoon": (15, 5, 48, 32), "robot": (9, 1, 45, 28),
    "marine": (12, 1, 42, 26), "alien": (12, 1, 42, 26),
    "gecko": (3, 4, 45, 29), "bat": (16, 6, 40, 29),
}

def cover_face(image, kind):
    """Silhouette of a paw, wrist, toe pads or wing on an 80 × 78 face."""
    d = ImageDraw.Draw(image)
    def shape(points, ink=0):
        d.polygon(points, fill=ink)
        d.line(points + points[:1], fill=1, width=2, joint="curve")
    def stroke(points, ink=1, width=2):
        d.line(points, fill=ink, width=width, joint="curve")
    def mirror(points):
        return [(79-x, y) for x, y in points]
    if kind == "bat":
        for flip in (False, True):
            side = mirror if flip else list
            shape(side([(7,68),(4,50),(11,30),(16,28),(37,39),(41,48),(39,61),(31,59),(23,69),(18,63)]),1)
            for end in ((9,57),(20,60),(34,55)):
                stroke(side([(15,33),(20,41),end]),0,1)
    elif kind == "shoebill":
        shape([(10,70),(7,55),(13,39),(24,27),(48,22),(51,24),(41,32),(51,29),(51,32),
               (40,40),(47,38),(45,43),(31,52),(22,62),(19,72)])
        for a,b in (((13,59),(36,32)),((16,64),(35,41)),((18,53),(30,38))):
            stroke([a,b],1,1)
    elif kind == "raccoon":
        shape([(8,69),(2,61),(4,52),(13,45),(26,40),(43,33),(62,28),(71,30),(75,35),
               (74,40),(65,46),(49,52),(32,55),(20,62),(15,70)],1)
        for x,y in ((12,49),(29,41),(47,34),(63,30)):
            stroke([(x,y+1),(x+6,y+11)],0,5)
    elif kind in ("robot","marine"):
        shape([(13,65),(6,60),(10,52),(23,41),(51,29),(59,29),(66,32),(65,40),(48,45),(30,52),(23,61)])
        shape([(11,54),(22,43),(33,52),(20,64),(13,66),(7,61)],1)
        stroke([(13,58),(21,49)],0,2)
        if kind == "robot":
            shape([(48,32),(57,26),(68,27),(70,30),(59,31),(71,31),(71,34),(59,35),(69,36),(65,40),(53,42)])
            d.ellipse((25,43,32,50),fill=1)
        else:
            for x,y in ((51,31),(55,30),(59,30)):
                stroke([(x,y),(x+3,y+5)],1,1)
    elif kind in ("alien","gecko"):
        for flip in (False, True):
            axis = 68 if kind == "gecko" else 79
            side = (lambda pts: [(axis-x,y) for x,y in pts]) if flip else list
            palm=(20,39) if kind == "alien" else (17,32)
            end_y=palm[1]-12
            stroke(side([(14,62),(12,53),palm]),1,7)
            stroke(side([(14,62),(12,53),palm]),0,3)
            for dx,dy in ((-4,0),(2,-3),(8,1)):
                tip=(palm[0]+dx,end_y+dy)
                stroke(side([palm,(tip[0]-2,tip[1]+6),tip]),1,3)
                x,y=side([tip])[0]
                d.ellipse((x-2,y-2,x+2,y+2),fill=1)
    else:  # Terrier's two white-tipped forepaws.
        for flip in (False, True):
            side = mirror if flip else list
            shape(side([(12,68),(10,60),(13,47),(16,37),(17,32),(19,30),(21,31),(23,28),
                        (26,28),(28,31),(30,30),(33,32),(33,36),(30,42),(26,49),(25,64),(21,71)]))
            for x in (21,26):
                stroke(side([(x,32),(x+1,36)]),1,1)
    return image

def home_posture(base, kind, cover):
    x0,y0,x1,y1 = HEAD[kind]
    image=base.copy()
    head=image.crop((x0,y0,x1,y1))
    if cover:
        # Apply only the appendage pixels, at the scale of the standing character.
        bare=Image.new("1",(80,78))
        black=cover_face(bare.copy(),kind)
        white=cover_face(Image.new("1",bare.size,1),kind)
        size=(x1-x0,y1-y0)
        black=black.resize(size,Image.Resampling.NEAREST)
        white=white.resize(size,Image.Resampling.NEAREST)
        head=ImageChops.logical_or(ImageChops.logical_and(head,white),black)
        image.paste(head,(x0,y0))
    else:
        h=y1-y0
        image.paste(0,(x0,y0,x1,y1))
        image.paste(head.resize((x1-x0,h-4),Image.Resampling.NEAREST),(x0,y0+4))
    return image

def crouch_portrait(base, kind):
    """Draw the character braced against the ground and reuse its own head markings."""
    image=Image.new("1",(64,54))
    d=ImageDraw.Draw(image)
    def shape(points,ink=0):
        d.polygon(points,fill=ink)
        d.line(points+points[:1],fill=1,width=2,joint="curve")
    def line(points,ink=1,width=2):
        d.line(points,fill=ink,width=width,joint="curve")
    def oval(box,ink=0):
        d.ellipse(box,fill=ink,outline=1,width=2)
    def toes(x,y):
        for dx,dy in ((-5,0),(-3,3),(2,3)):
            line([(x,y),(x+dx,y+dy)],1,1)
            oval((x+dx-1,y+dy-1,x+dx+1,y+dy+1),1)
    if kind=="terrier":
        shape([(4,35),(7,37),(10,38),(16,32),(25,29),(38,30),(44,35),(41,43),
               (31,45),(21,45),(14,43),(10,40),(6,39)],1)
        oval((10,34,24,46),1)
        shape([(28,32),(35,30),(44,34),(43,41),(37,44),(31,43)])
        line([(15,42),(18,46),(27,46)],1,3)
        shape([(35,39),(39,39),(40,43),(50,43),(52,45),(50,46),(36,46),(34,43)])
        shape([(43,39),(46,39),(48,41),(54,41),(55,43),(46,44),(43,42)])
        head_box=(29,12,58,40)
    elif kind=="shoebill":
        line([(23,38),(15,42),(23,46),(35,46)])
        line([(33,37),(25,41),(36,45),(48,45)])
        for x,y in ((33,46),(46,45)):
            line([(x-1,y),(x+4,y-1)],1,1)
        shape([(3,37),(10,33),(18,28),(30,27),(36,23),(40,21),(44,26),(42,30),
               (35,36),(28,40),(15,41),(10,39)])
        shape([(5,37),(15,31),(27,30),(25,34),(17,38),(10,39)],1)
        line([(11,36),(20,32)],0,1)
        head_box=(26,16,62,38)
    elif kind=="raccoon":
        shape([(20,43),(15,45),(9,45),(4,42),(2,38),(2,33),(6,30),(11,30),(14,33),
               (12,36),(9,35),(9,39),(14,40),(20,36)],1)
        for x,y in ((5,32),(4,38),(12,41)):line([(x,y),(x+3,y+3)],0,2)
        oval((14,31,43,45),1)
        line([(19,40),(23,45),(28,45)],0,1)
        shape([(29,38),(34,38),(36,43),(43,44),(44,46),(31,46),(28,43)])
        shape([(40,37),(43,37),(46,41),(51,42),(52,44),(43,44)])
        head_box=(26,12,58,39)
    elif kind=="bat":
        for flip in (False,True):
            side=(lambda pts:[(63-x,y) for x,y in pts]) if flip else list
            shape(side([(30,34),(20,28),(12,29),(3,42),(4,45),(10,42),(12,45),
                        (18,41),(21,44),(27,40),(31,42)]),1)
            for end in ((5,42),(12,42),(20,40)):
                line(side([(16,31),end]),0,1)
        oval((23,31,40,45),1)
        line([(26,43),(22,46),(19,45)])
        line([(37,43),(41,46),(44,45)])
        head_box=(18,11,47,39)
    elif kind=="gecko":
        shape([(30,38),(37,35),(45,35),(54,30),(57,28),(56,26),(53,26),(51,28),
               (50,25),(53,22),(58,22),(61,25),(61,30),(56,35),(46,40),(33,43)],1)
        oval((17,31,46,43))
        for x,y in ((30,34),(35,36),(39,34)):oval((x,y,x+1,y+1),1)
        for a,b,c in (((19,35),(12,39),(8,43)),((32,39),(36,44),(31,46)),((43,36),(51,39),(53,42))):
            line([a,b,c],1,3);toes(*c)
        head_box=(3,17,42,40)
    else:
        robot=kind=="robot"
        marine=kind=="marine"
        for flip in (False,True):
            side=(lambda pts:[(63-x,y) for x,y in pts]) if flip else list
            shape(side([(28,34),(31,39),(25,43),(19,43),(18,45),(25,45),(26,47),
                        (14,47),(13,44),(16,36),(20,34)]),1 if marine else 0)
            if robot:
                oval(tuple([39,36,44,41] if flip else [19,36,24,41]),1)
            elif marine:
                line(side([(17,39),(20,37),(25,37)]),0,1)
        if robot:
            shape([(23,31),(40,31),(39,40),(25,40)])
            line([(27,36),(32,36)],1,1)
            for a,b,c in (((24,31),(19,34),(20,38)),((39,31),(43,33),(43,38))):
                line([a,b,c],1,3);oval((c[0]-2,c[1]-2,c[0]+2,c[1]+2))
            head_box=(12,8,50,36)
        elif marine:
            shape([(20,26),(27,24),(37,24),(44,27),(44,33),(37,39),(27,39),(20,34)],1)
            shape([(23,29),(31,32),(40,28),(37,35),(32,36),(27,34)])
            for flip in (False,True):
                side=(lambda pts:[(63-x,y) for x,y in pts]) if flip else list
                shape(side([(20,28),(24,30),(22,34),(17,37),(14,35),(16,31)]))
                line(side([(16,35),(20,37),(26,35)]),1,3)
            head_box=(18,9,45,33)
        else:
            shape([(26,28),(35,28),(38,32),(35,39),(29,41),(24,36)])
            for flip in (False,True):
                side=(lambda pts:[(63-x,y) for x,y in pts]) if flip else list
                line(side([(26,30),(19,33),(15,40),(12,43)]))
                for dx in (0,3,6):line(side([(12,42),(8+dx,46)]),1,1)
            head_box=(16,8,48,36)
    x,y,right,bottom=head_box
    head=base.crop(HEAD[kind]).resize((right-x,bottom-y),Image.Resampling.NEAREST)
    mask=Image.new("L",(head.width+2,head.height+2))
    mask.paste(head.convert('L'),(1,1))
    ImageDraw.floodfill(mask,(0,0),128)
    mask=mask.crop((1,1,head.width+1,head.height+1)).point(lambda v:0 if v==128 else 255)
    image.paste(head,(x,y),mask)
    line([(9,49),(54,49)],1,1)
    return image.crop((0,2,64,54)).resize((112,108),Image.Resampling.NEAREST)
