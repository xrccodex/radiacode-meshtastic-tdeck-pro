"""Draw the one-bit Shoebill sprites used on T-Deck Pro. Run in the source package."""
from high_moods import high_pose
from pathlib import Path
from PIL import Image, ImageDraw

def bird(mood):
    im = Image.new("L", (72, 70), 255)
    d = ImageDraw.Draw(im)
    def shape(coords):
        d.polygon(coords, fill=255)
        d.line(coords + [coords[0]], fill=0, width=2, joint="curve")
    def ink(coords, width=1):
        d.line(coords, fill=0, width=width)
    # Shoulders, folded wing and long heron neck.
    shape([(8,68),(11,58),(19,51),(22,44),(20,36),(24,30),(42,31),(48,40),(46,50),(43,57),
           (51,62),(54,68),(46,67),(42,69),(32,68),(23,69),(18,67)])
    ink([(14,64),(18,58),(23,55),(19,63)],2)
    ink([(26,55),(29,61),(30,58),(34,65),(37,60)],2)
    ink([(38,50),(36,55),(40,53)])
    # Angular skull, swept-back crest and feathered cheek.
    shape([(10,19),(14,14),(6,13),(16,10),(9,5),(20,8),(18,2),(26,7),(36,6),(45,9),(51,15),
           (54,23),(51,32),(45,39),(35,43),(28,42),(26,48),(22,42),(17,44),(18,38),(13,39),
           (15,32),(10,32),(13,25),(8,26)])
    ink([(15,23),(19,18),(25,16)])
    ink([(18,34),(22,30),(26,30)])
    # Far eye sits just behind the tall upper bill.
    if mood=="happy":
        ink([(44,22),(47,19),(50,19),(52,21)],2)
    else:
        d.ellipse((44,16,52,25),fill=0);d.ellipse((46,18,51,24),fill=255);d.rectangle((48,20,50,23),fill=0)
    if mood in ("alert","startled"):
        d.ellipse((26,14,40,28),fill=0);d.ellipse((28,16,38,26),fill=255)
        d.rectangle((33,19,35,23),fill=0)
        ink([(24,14),(28,11),(36,11)],2)
    elif mood == "happy":
        ink([(26,23),(30,19),(35,18),(40,22)],3)
    elif mood == "sleep":
        ink([(25,22),(29,24),(36,24),(40,21)],2)
    else:
        d.ellipse((26,16,40,28),fill=0);d.ellipse((28,18,38,26),fill=255)
        d.rectangle((33,19,36,24),fill=0)
        ink([(24,16 if mood=="neutral" else 18),(31,18),(41,19 if mood=="neutral" else 16)],3)
    # Oversized wooden-shoe bill with hooked nail, nostril and asymmetric gape.
    shape([(24,33),(28,28),(34,27),(40,23),(45,21),(50,23),(54,28),(61,32),(66,37),
           (68,43),(66,49),(62,54),(58,51),(49,53),(41,51),(33,47),(27,42)])
    ink([(42,26),(46,25),(49,27),(46,28),(43,28)],2)
    ink([(51,30),(58,33),(62,37)])
    corner={"neutral":40,"smirk":37,"happy":34,"curious":35,"alert":39,"startled":36,"sleep":41}[mood]
    ink([(28,corner),(33,42),(42,45),(50,46),(58,45),(63,43),(65,40)],2)
    ink([(61,46),(62,49),(62,52)])
    if mood in ("alert","startled"):
        ink([(32,42),(41,47),(50,49),(56,47)],2)
    if mood=="curious":
        ink([(20,14),(22,11),(30,10)],2)
    if mood=="startled":
        ink([(58,14),(59,9)],2);ink([(62,17),(66,13)],2)
    return im

def bits(im, size):
    im = im.resize(size, Image.Resampling.LANCZOS).point(lambda x: x < 175)
    return bytes(sum(int(im.getpixel((x+i,y))) << i for i in range(min(8,im.width-x)))
                 for y in range(im.height) for x in range(0,im.width,8))
def main():
    moods = ["neutral","smirk","curious","alert","startled","glance","tense","hide","range","sleep"]
    lines = ["#pragma once","#include <cstdint>","namespace graphics::shoebill {","enum Mood { Neutral, Smirk, Curious, Alert, Startled, Glance, Tense, Hide, Range, Sleep };"]
    for name,size,states in [("portrait",(112,108),moods),("mini",(40,38),moods),("glyph",(22,22),["neutral"])]:
        lines.append(f"inline constexpr uint8_t {name}[][{((size[0]+7)//8)*size[1]}] = {{")
        for state in states:
            im=high_pose(bird,"shoebill",state) if state in ("glance","tense","hide","range") else bird(state)
            data=bits(im,size);lines.append("    { // "+state)
            lines.extend("        "+", ".join(f"0x{x:02x}" for x in data[i:i+16])+"," for i in range(0,len(data),16))
            lines.append("    },")
        lines.append("};")
    lines.append("} // namespace graphics::shoebill")
    Path("meshtastic-radiacode/src/graphics/ShoebillSprites.h").write_text("\n".join(lines)+"\n")
if __name__ == "__main__":
    main()
