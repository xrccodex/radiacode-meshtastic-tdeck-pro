from pathlib import Path
import subprocess,tempfile,os
source=Path(__file__).resolve().parents[1]/'meshtastic-radiacode/src/graphics/EInkDisplay2.cpp'
s=source.read_text();functions=s[s.index('bool EInkDisplay::forceDisplay'):s.index('// Send a command')]
with tempfile.TemporaryDirectory() as folder:
 p=Path(folder)
 (p/'test.cpp').write_text(r'''
#include <cstdint>
#include <cstring>
#include <memory>
#include <cassert>
#include <algorithm>
#define EINK_FORCE_DISPLAY_THROTTLE_MS 200
#include <cstdio>
#define T_DECK_PRO 1
#define LOG_DEBUG(...) ((void)0)
constexpr int GxEPD_BLACK=0,GxEPD_WHITE=1;
uint32_t now=100;uint32_t millis(){return now;}
struct Config {struct {bool flip_screen=false;} display;} config;
int spiLock=0;bool locked=false;
namespace concurrency {struct LockGuard {LockGuard(int){assert(!locked);locked=true;}~LockGuard(){locked=false;}};}
struct Panel {
 unsigned calls=0;
 int x=0,y=0,w=0,h=0;
 bool pixels[16][32]={}, glass[16][32]={};
 void drawPixel(int col,int row,int color) {
     assert(locked && col>=0 && col<32 && row>=0 && row<16);
     pixels[row][col]=color==GxEPD_BLACK;
 }
 void displayWindow(int a,int b,int c,int d) {
     assert(locked && !(a%8) && !(c%8));
     ++calls;x=a;y=b;w=c;h=d;
     for(int row=y;row<y+h;++row)
         for(int col=x;col<x+w;++col) glass[row][col]=pixels[row][col];
 }
 unsigned full=0;
 void display(bool partial){assert(!partial);++full;displayWindow(0,0,32,16);}
 void hibernate(){assert(locked);}
} panel;
struct EInkDisplay {
 uint8_t buffer[64]={};int displayWidth=32,displayHeight=16,displayBufferSize=64;bool lastFlip=false;
 Panel*adafruitDisplay=&panel;uint32_t lastDrawMsec=0,slowUpdateMsec=300000;
 std::unique_ptr<uint8_t[]> lastFrame;
 bool forceDisplay(uint32_t);void display();void endUpdate();
};
namespace radiacode {void meshFramePresented(){}}
namespace graphics::TouchUI { uint32_t cooldown=15000;uint32_t refreshDelayMs(){return cooldown;}uint8_t battery=78;void drawSystemBar(EInkDisplay*d){d->buffer[15]=battery;}}
'''+functions+r'''
int main(){
 EInkDisplay d;d.display();assert(panel.calls==1 && panel.full==1);assert(!d.forceDisplay(0));
 assert(panel.w==32&&panel.h==16);
 d.buffer[0]=1;
 for(now=200;now<15100;now+=100){d.display();d.forceDisplay(200);}
 assert(panel.calls==1);
 now=15100;d.buffer[0]=3;d.display();
 assert(panel.calls==2&&d.lastFrame[0]==3&&panel.x==0&&panel.y==0&&panel.w==8&&panel.h==8);
 now+=15000;d.display();assert(!d.forceDisplay(0)&&panel.calls==2);
 graphics::TouchUI::battery=42;d.display();
 assert(panel.calls==3&&panel.x==8&&panel.w==8&&d.lastFrame[15]==42);
 graphics::TouchUI::cooldown=200;d.buffer[48]=1;now+=199;d.display();assert(panel.calls==3);
 ++now;d.display();assert(panel.calls==4&&panel.x==16&&panel.y==8&&panel.w==8&&panel.h==8);
 config.display.flip_screen=true;assert(d.forceDisplay(0));assert(panel.w==32&&panel.h==16);
 d.buffer[48]=2;assert(d.forceDisplay(0));assert(panel.x==8&&panel.y==0&&panel.w==8&&panel.h==8);
 now=UINT32_MAX-50;d.buffer[1]=1;d.display();assert(panel.calls==7);
 now=50;d.buffer[2]=2;d.display();assert(panel.calls==7);
 now=150;d.display();assert(panel.calls==8);
 for(int frame=0;frame<256;++frame){
     if(frame%29==0) config.display.flip_screen=!config.display.flip_screen;
     d.buffer[frame%64]^=1<<((frame/5)%8);
     d.forceDisplay(0);
     for(int y=0;y<16;++y) for(int x=0;x<32;++x){
         bool black=d.buffer[x+(y/8)*32] & (1<<(y%8));
         assert(panel.glass[config.display.flip_screen?15-y:y][config.display.flip_screen?31-x:x]==black);
     }
 }
 assert(!locked);puts("E-ink: changed frame, throttle retry, no redundant refresh, battery overlay and shared SPI lock passed");
}
''')
 subprocess.run(['g++','-std=c++17','-fsanitize=address,undefined',str(p/'test.cpp'),'-o',str(p/'test')],check=True)
 subprocess.run([str(p/'test')],check=True,env={**os.environ,'ASAN_OPTIONS':'detect_leaks=0'})
