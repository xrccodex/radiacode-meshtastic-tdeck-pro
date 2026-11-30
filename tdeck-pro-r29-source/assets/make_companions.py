"""Render original monochrome field companions to XBM, LSB first."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageChops
import sys
from field_faces import face
from make_characters import marine, alien, gecko
from make_shoebill import bird
from avatar_poses import cover_face, crouch_portrait, home_posture

def sprite(kind, mood, step):
    image = Image.new("1", (56, 54))
    d = ImageDraw.Draw(image)
    def shape(points, fill=1):
        d.polygon(points, fill=fill, outline=1)
    def line(points, fill=1, width=1):
        d.line(points, fill=fill, width=width)
    def oval(box, fill=1):
        d.ellipse(box, fill=fill, outline=1)
    def eye(x,y):
        if mood == 9:
            line([(x-2,y),(x,y+1),(x+2,y)])
        elif mood >= 3 or mood == 2:
            oval((x-2,y-2,x+2,y+2),0)
            d.point((x+1,y),1)
            if mood == 3:
                line([(x-3,y-2),(x,y-1),(x+3,y-2)])
            if mood >= 4: line([(x-2,y-4),(x+1,y-5)])
        else:
            oval((x-1,y-1,x+1,y+1))
            if mood==1: d.point((x-1,y-1),0)
    def meter(x,y):
        d.rounded_rectangle((x,y,x+6,y+12), radius=2, fill=0, outline=1)
        d.rectangle((x+2,y+2,x+4,y+5),fill=1)
        line([(x+2,y+8),(x+4,y+8)])
        d.point((x+3,y+10),1)
    if kind=='terrier':
        # Brindle saddle, blaze, a short square muzzle and upright bat ears.
        if step in (1,2):
            offset=4 if step==1 else -4
            for x,delta in ((18,-offset),(35,offset)):
                shape([(x-2,36),(x+2,36),(x+delta+1,43),(x+delta+5,44),(x+delta+5,46),(x+delta,46)],0)
            for x,delta in ((15,offset),(32,-offset)):
                shape([(x-2,36),(x+3,36),(x+delta+2,46),(x+delta+4,47),(x+delta+4,49),(x+delta-1,49)])
        else:
            shape([(14,34),(25,34),(27,47),(31,47),(31,50),(13,50),(9,46)])
            if step==3:
                shape([(31,33),(36,32),(40,38),(45,36),(46,38),(39,42),(35,40)])
            else:
                shape([(32,32),(37,31),(38,46),(41,47),(41,50),(34,50)])
        shape([(10,34),(6,33),(7,36),(11,39),(12,44),(27,44),(36,38),(40,27),(30,23),(18,29)])
        shape([(23,28),(36,24),(39,28),(36,40),(31,44),(26,39)],0)
        # Show the broad, short muzzle from the front so both eye patches and blaze survive at 1 bit.
        head=face('terrier',mood).crop((6,0,73,66)).resize((30,29),Image.Resampling.NEAREST)
        image.paste(head,(20,2))
        line([(19,29),(25,42)],0,2)
        meter(19,30)
    elif kind=='bat':
        # Each membrane stretches from the shoulder to three wing fingers.
        tip, elbow = {1:(3,9), 2:(29,24)}.get(step,(12,15))
        for mirror in (False,True):
            def wing(points):
                return [(55-x if mirror else x,y) for x,y in points]
            shape(wing([(23,27),(14,elbow),(1,tip),(2,tip+10),(5,tip+9),
                        (9,tip+12),(11,tip+18),(15,tip+17),(19,tip+20),(23,40)]))
            for finger in ((4,tip+8),(11,tip+17),(20,37)):
                line(wing([(14,elbow+3),finger]),0)
        oval((21,25,34,44))
        shape([(23,41),(26,42),(26,47),(23,49),(23,46)],0)
        shape([(30,42),(33,41),(34,46),(31,48)],0)
        head=face('bat',mood).crop((5,0,74,63)).resize((24,23),Image.Resampling.NEAREST)
        image.paste(head,(16,6))
        meter(26,30)
    elif kind=='raccoon':
        # Ringed tail and a white-bordered mask distinguish the silhouette.
        shape([(24,36),(18,36),(12,32),(8,24),(4,22),(2,26),(3,35),(9,43),(17,46),(26,43)])
        for pts in [[(5,26),(8,25),(10,29),(5,32)],[(7,36),(13,32),(15,35),(10,40)],[(15,42),(18,36),(21,37),(19,44)]]:
            shape(pts,0)
        offset=3 if step==1 else -3 if step==2 else 0
        for x,dx in [(24,-offset),(34,offset)]:
            shape([(x-3,38),(x+2,38),(x+dx+1,46),(x+dx+5,47),(x+dx+4,50),(x+dx-3,50)])
        oval((18,25,39,45))
        oval((24,27,37,40),0)
        shape([(18,17),(18,7),(21,5),(27,12),(35,12),(42,6),(44,8),(42,19),(47,23),(44,28),(35,32),(27,31),(19,26),(15,25)])
        shape([(20,9),(24,13),(20,14)],0);shape([(40,10),(40,15),(36,15)],0)
        shape([(17,22),(24,17),(30,19),(34,18),(41,16),(44,21),(40,25),(35,25),(32,28),(27,25),(22,25)],0)
        line([(21,22),(25,20),(29,22)],1,2);line([(35,21),(39,19),(42,20)],1,2)
        if mood!=9: d.point((25,21),0);d.point((39,20),0)
        if mood==2:
            line([(35,19),(38,17),(41,18)],1)
        elif mood==3:
            for ex,ey in ((25,21),(39,20)):
                line([(ex-3,ey-2),(ex+3,ey-1)],1,2)
                d.point((ex,ey),0)
        elif mood==4:
            for ex,ey in ((25,21),(39,20)):
                oval((ex-3,ey-3,ex+3,ey+3),0)
                oval((ex-1,ey-1,ex+1,ey+1))
        elif mood==9:
            for ex,ey in ((25,21),(39,20)):
                d.rectangle((ex-3,ey-2,ex+3,ey+2),fill=0)
                line([(ex-3,ey),(ex,ey+1),(ex+3,ey)])
        oval((29,23,37,29),0);oval((32,23,36,25))
        meter(33,30);line([(22,32),(29,37),(34,35)],1,3)
    elif kind=='robot':
        dy=1 if step==2 else 0
        delta=4 if step==1 else -4 if step==2 else 0
        for x,dx in [(21,delta),(33,-delta)]:
            line([(x,38),(x+dx,46)],1,3)
            d.rounded_rectangle((x+dx-3,45,x+dx+5,49),1,fill=1)
        line([(27,10+dy),(25,5+dy),(29,3+dy)],1,2);oval((28,1+dy,31,4+dy))
        d.rounded_rectangle((12,10+dy,41,27+dy),4,fill=1)
        d.rounded_rectangle((15,13+dy,38,24+dy),2,fill=0)
        for x in (21,32): eye(x,18+dy)
        line([(25,23+dy),(28,23+dy)])
        d.rectangle((9,15+dy,11,21+dy),fill=1);d.rectangle((42,15+dy,44,21+dy),fill=1)
        shape([(17,28),(37,28),(36,40),(20,40)],0)
        for y in (32,35):line([(21,y),(27,y)])
        line([(17,31),(13,35),(15,40)],1,3);oval((12,38,17,42))
        line([(37,31),(39,36),(43,34)],1,3);meter(41,25+dy)
    elif kind in ('marine','alien','gecko'):
        stride = 4 if step==1 else -4 if step==2 else 0
        for x,dx in ((22,stride),(34,-stride)):
            line([(x,37),(x+dx,43),(x+dx,48),(x+dx+4,48)],1,3 if kind!='gecko' else 2)
        if kind!='gecko':
            shape([(18,24),(35,24),(38,35),(33,40),(22,40),(17,34)],0)
            if kind=='marine':
                shape([(16,26),(21,22),(35,22),(40,27),(35,30),(20,30)],1)
            line([(18,28),(14,34),(19,35)],1,3)
            meter(34,26)
        draw={'marine':marine,'alien':alien,'gecko':gecko}[kind]
        source=draw({0:'neutral',2:'curious',3:'alert',4:'startled',9:'sleep'}[mood])
        if kind=='gecko':
            source=source.resize((49,40),Image.Resampling.LANCZOS)
            offset=(3,3 if step!=2 else 4)
        else:
            source=source.crop((4,0,71,60)).resize((30,26),Image.Resampling.LANCZOS)
            offset=(12,1 if step!=2 else 2)
        ink=source.point(lambda n:255 if n<155 else 0,'1')
        image.paste(1,offset,ink)
        if kind=='gecko':meter(36,27)
    else:
        # Thick shoe-shaped bill, raised crest, tucked wing and long jointed legs.
        delta=5 if step==1 else -5 if step==2 else 0
        for x,dx in [(22,delta),(29,-delta)]:
            line([(x,34),(x+dx,40),(x+dx*2,48),(x+dx*2+5,48)],1,2)
            line([(x+dx*2,48),(x+dx*2-2,50)])
        shape([(5,34),(13,27),(22,24),(24,16),(23,12),(20,9),(25,10),(24,6),(28,9),(30,5),(32,8),(39,8),(43,12),(43,18),(36,22),(33,30),(27,37),(18,38),(13,35)],0)
        shape([(7,33),(18,27),(25,26),(23,31),(18,35),(10,35)],1)
        line([(14,32),(21,29)],0)
        shape([(36,16),(44,13),(50,15),(53,19),(52,22),(46,24),(37,22),(34,20)],0)
        line([(38,19),(46,20),(52,19)]);eye(36,13)
        line([(28,20),(32,25),(29,30)]);meter(27,27)
    return image

kinds=('shoebill','terrier','raccoon','robot','marine','alien','gecko','bat')
# Frame order matches radiacode::avatar::Stage.
ordinary_moods = (0,2,3,4)
ordinary_names = ("neutral","curious","alert","startled")

def home_frames(kind):
    frames=[sprite(kind,mood,0) for mood in ordinary_moods]
    sleeping=sprite(kind,9,0)
    return frames+[home_posture(frames[2],kind,False),home_posture(sleeping,kind,True),sleeping]

def portraits(kind):
    legacy_draw={"shoebill":bird,"gecko":gecko,"marine":marine,"alien":alien}.get(kind)
    def portrait(mood, name, size):
        if legacy_draw:
            return legacy_draw(name).resize(size,Image.Resampling.LANCZOS).point(lambda n:255 if n<175 else 0,"1")
        return face(kind,mood).resize(size,Image.Resampling.NEAREST)
    size=(112,108)
    small=(80,78)
    regular=[portrait(m,n,size) for m,n in zip(ordinary_moods,ordinary_names)]
    crouched=crouch_portrait(sprite(kind,3,0),kind)
    covered=cover_face(portrait(9,"sleep",small),kind).resize(size,Image.Resampling.NEAREST)
    return regular+[crouched,covered,portrait(9,"sleep",size),portrait(1,"happy",size)]

def bitmap(im, size):
    im=im.resize(size,Image.Resampling.NEAREST)
    return bytes(sum((1<<i) for i in range(8) if x+i<im.width and im.getpixel((x+i,y))) for y in range(im.height) for x in range(0,im.width,8))

def write_array(f,name,frames,size, flat=False):
    rows=[bitmap(im,size) for im in frames]
    dimensions = '[]' if flat else f'[][{len(rows[0])}]'
    f.write(f'inline constexpr uint8_t {name}{dimensions} = {{\n')
    for row in rows:
        if not flat: f.write('  {\n')
        for n in range(0,len(row),24):
            f.write('    '+', '.join(f'0x{x:02x}' for x in row[n:n+24])+',\n')
        if not flat: f.write('  },\n')
    f.write('};\n')

if __name__=='__main__':
    with Path(sys.argv[1]).open('w') as f:
        f.write('#pragma once\n#include <cstdint>\nnamespace graphics::fieldArt {\n')
        for kind in kinds:
            frames=home_frames(kind)
            home=frames[0]
            write_array(f,kind+'Home',[home],(112,108))
            # Only store pixels that change in the face, in a shared rectangle for each character.
            changes=[ImageChops.logical_xor(home,frame).resize((112,108),Image.Resampling.NEAREST) for frame in frames[1:]]
            assert len({frame.tobytes() for frame in frames})==7,kind
            box=changes[0].copy()
            for change in changes[1:]: box=ImageChops.logical_or(box,change)
            x,y,right,bottom=box.getbbox()
            size=(right-x,bottom-y)
            write_array(f,kind+'Expressions',[c.crop((x,y,right,bottom)) for c in changes],size,flat=True)
            f.write(f'inline constexpr uint8_t {kind}FaceBox[] = {{{x}, {y}, {size[0]}, {size[1]}}};\n')
            write_array(f,kind+'Portrait',portraits(kind),(112,108))
            write_array(f,kind+'Steps',[sprite(kind,0,s) for s in (1,2)],(112,108))
            write_array(f,kind+'Mini',[home],(40,38))
            write_array(f,kind+'Icon',[home],(22,22))
        f.write('}\n')
