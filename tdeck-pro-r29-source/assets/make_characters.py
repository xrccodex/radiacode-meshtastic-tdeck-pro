"""Generate one-bit character sprites. Run from the source package directory."""
from pathlib import Path
from PIL import Image, ImageDraw
from make_shoebill import bits
from high_moods import high_pose

MOODS = ["neutral", "smirk", "curious", "alert", "startled", "glance", "tense", "hide", "range", "sleep"]

class Sprite:
    def __init__(self):
        self.image = Image.new("L", (76, 72), 255)
        self.pen = ImageDraw.Draw(self.image)
    def line(self, points, width=2):
        self.pen.line(points, fill=0, width=width, joint="curve")
    def shape(self, points, color=255):
        self.pen.polygon(points, fill=color)
        self.line(points+[points[0]])
    def oval(self, bounds, color=255):
        self.pen.ellipse(bounds,fill=color,outline=0,width=2)

def mouth(s, x, y, w, mood):
    if mood == "happy":
        s.line([(x,y-2),(x+w//5,y+1),(x+w//2,y+4),(x+4*w//5,y+2),(x+w,y-3)],2)
    elif mood == "startled":
        s.oval((x+3,y-3,x+w-3,y+5),0)
    elif mood == "alert":
        s.line([(x,y+2),(x+w//2,y),(x+w,y+2)])
    else:
        corner = {"neutral":0,"smirk":-3,"curious":-4,"sleep":1}[mood]
        s.line([(x,y),(x+w//2,y+1),(x+w,y+corner)])

def marine(mood):
    s=Sprite()
    # Angular shoulder plates, crew cut, squared jaw and the heavy HUD brow.
    s.shape([(2,70),(5,60),(19,55),(26,54),(27,48),(48,48),(49,54),(65,57),(72,63),(74,70)],0)
    s.shape([(6,68),(9,61),(21,58),(18,63),(13,68)])
    s.shape([(53,57),(65,60),(70,67),(60,65)])
    s.shape([(22,58),(27,55),(48,55),(54,59),(48,65),(36,69),(27,64)])
    s.line([(29,60),(36,64),(47,59)])
    s.shape([(16,20),(21,10),(36,8),(51,10),(57,19),(58,31),(61,29),(59,40),(56,42),(54,49),(47,57),(30,57),(21,51),(18,43),(14,41),(12,32),(16,32)])
    # Flat military cut with clipped temples and separated ink highlights.
    s.shape([(15,32),(14,19),(16,12),(20,9),(21,6),(27,6),(31,4),(47,4),(54,7),(58,13),(58,27),(54,31),(51,22),(51,16),(45,15),(36,17),(25,15),(21,19),(21,27)],0)
    for x in range(20,49,4):
        y=12 if x<28 else 10
        s.pen.line([(x,y),(x+3,y-4)],fill=255,width=1)
    s.line([(18,36),(23,39),(25,44),(22,42)],2)
    s.line([(55,34),(52,39),(48,42)],2)
    eyebrows = 0 if mood in ("neutral","sleep") else -3 if mood in ("curious","smirk") else -5
    s.line([(19,26),(25,25),(33,29)],4)
    s.line([(39,29+eyebrows),(49,25+eyebrows),(53,25+eyebrows)],4)
    for x in (22,41):
        if mood=="happy":
            s.line([(x,33),(x+3,31),(x+6,30),(x+9,32)])
        elif mood=="sleep":
            s.line([(x,32),(x+4,34),(x+9,32)])
        else:
            h=7 if mood in ("alert","startled") else 4
            s.shape([(x,31),(x+5,30),(x+10,31),(x+8,31+h),(x+2,31+h)])
            s.line([(x+(6 if mood=="curious" else 4),31),(x+(6 if mood=="curious" else 4),32+h//2)],2)
    s.line([(35,30),(32,37),(31,40),(35,41),(37,40),(41,41),(42,39)],2)
    s.line([(23,37),(27,40),(25,43)],1);s.line([(48,37),(46,41),(50,40)],1)
    mouth(s,26,47,20,mood)
    s.line([(30,52),(32,51),(43,51),(46,50)],1)
    s.line([(24,48),(27,52),(30,54)],2)
    s.line([(49,50),(46,54),(42,55)],2)
    return s.image

def alien(mood):
    s=Sprite()
    s.shape([(11,69),(16,63),(29,60),(32,53),(43,53),(46,60),(58,64),(64,69)])
    s.line([(23,65),(34,67),(40,67),(53,64)],1)
    s.shape([(8,27),(9,17),(14,10),(24,5),(36,3),(48,4),(59,9),(65,16),(67,25),(65,36),(59,43),(50,51),(43,57),(36,59),(29,56),(20,48),(13,40)])
    for right in (False,True):
        def mirror(points):
            return [(75-x if right else x,y) for x,y in points]
        rise=-4 if right and mood in ("smirk","curious") else 0
        if mood=="sleep":
            s.line(mirror([(15,31),(22,36),(31,37)]),3)
        else:
            tip=20 if mood in ("alert","startled") else 25+rise
            s.shape(mirror([(14,tip),(20,tip+1),(27,29),(33,35),(32,39),(26,39),(20,36),(16,32)]),0)
            s.pen.line(mirror([(18,tip+3),(22,tip+5)]),fill=255,width=2)
        if mood in ("curious","startled"):
            s.line(mirror([(15,20+rise),(20,19+rise),(24,20+rise)]),1)
    s.line([(35,41),(35,43)],1);s.line([(39,41),(39,43)],1)
    mouth(s,29,49,16,mood)
    return s.image

def gecko(mood):
    s=Sprite()
    # Curled tail, splayed toe pads, round eyes and spotted brow.
    s.shape([(49,56),(57,52),(67,52),(70,47),(67,44),(63,46),(62,49),(60,46),(62,41),(68,40),(73,43),(74,49),(71,55),(65,58),(56,59),(51,64)],0)
    s.shape([(22,43),(17,50),(17,59),(23,65),(38,66),(51,62),(56,55),(52,47),(44,44)])
    for right in (False,True):
        flip=lambda path:[(70-x if right else x,y) for x,y in path]
        s.line(flip([(22,53),(17,56),(12,63),(10,64)]),4)
        for x,y in [(4,62),(5,67),(11,69)]:
            s.line(flip([(11,63),(x,y)]),2)
            xx=70-x if right else x
            s.pen.ellipse((xx-2,y-2,xx+2,y+2),fill=0)
    s.shape([(2,34),(6,29),(9,23),(14,19),(23,18),(29,19),(39,17),(49,15),(57,18),(63,25),(64,33),(62,41),(52,46),(40,49),(25,48),(13,44),(5,41),(2,38)])
    for x,y in [(17,20),(48,18)]:
        up=-2 if x>25 and mood in ("smirk","curious") else 0
        s.oval((x-7,y-8+up,x+8,y+8+up))
        if mood=="sleep":
            s.line([(x-5,y),(x,y+2),(x+5,y)],2)
        else:
            s.pen.ellipse((x-2,y-5+up,x+2,y+5+up),fill=0)
            if mood in ("neutral","smirk","happy"):s.line([(x-6,y-3+up),(x-1,y-2+up),(x+6,y-3+up)],2)
    for x,y,r in [(30,24,1),(36,21,2),(40,25,1),(13,34,1),(53,32,1),(33,54,2),(42,55,1),(35,60,1)]:
        s.pen.ellipse((x-r,y-r,x+r,y+r),fill=0)
    mouth(s,7,39,40,mood)
    if mood=="startled":
        s.line([(37,43),(44,47),(52,46)],2)
    return s.image

def main():
    lines=["#pragma once","#include <cstdint>","namespace graphics::petArt {"]
    for name,draw in [("marine",marine),("alien",alien),("gecko",gecko)]:
        for variant,size,moods in [("Portrait",(112,108),MOODS),("Mini",(40,38),MOODS),("Icon",(22,22),["neutral"])]:
            stride=((size[0]+7)//8)*size[1]
            lines.append(f"inline constexpr uint8_t {name}{variant}[][{stride}] = {{")
            for mood in moods:
                im=high_pose(draw,name,mood) if mood in ("glance","tense","hide","range") else draw(mood)
                data=bits(im,size)
                lines.append("    { // "+mood)
                lines.extend("        "+", ".join(f"0x{x:02x}" for x in data[i:i+16])+"," for i in range(0,len(data),16))
                lines.append("    },")
            lines.append("};")
    lines.append("} // namespace graphics::petArt")
    Path("meshtastic-radiacode/src/graphics/PetSprites.h").write_text("\n".join(lines)+"\n")
if __name__=="__main__":
    main()
