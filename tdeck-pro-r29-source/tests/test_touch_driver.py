from pathlib import Path
import tempfile,subprocess,shutil
source=Path(__file__).resolve().parents[1]/'meshtastic-radiacode/src/platform/extra_variants/t_deck_pro/variant.cpp'
with tempfile.TemporaryDirectory() as directory:
 p=Path(directory)
 def write(n,s):
  f=p/n;f.parent.mkdir(parents=True,exist_ok=True);f.write_text(s)
 shutil.copy(source,p/'variant.cpp')
 write('configuration.h',r'''
#pragma once
#include <cstdint>
#include <cstddef>
#define T_DECK_PRO 1
#define EINK_WIDTH 240
#define EINK_HEIGHT 320
#define CST328_PIN_RST 38
#define CST328_PIN_INT 12
#define IRAM_ATTR
#define OUTPUT 1
#define INPUT 0
#define HIGH 1
#define LOW 0
#define FALLING 0
#define LOG_INFO(...) ((void)0)
#define LOG_DEBUG(...) ((void)0)
inline uint32_t clockMs=1000;
inline uint32_t millis(){return clockMs;}
inline void pinMode(int,int){}
inline void digitalWrite(int,int){}
inline int digitalRead(int){return HIGH;}
inline int digitalPinToInterrupt(int x){return x;}
inline void attachInterrupt(int,void(*)(),int){}
inline void delay(int){}
''')
 write('Wire.h',r'''
#pragma once
#include "configuration.h"
#include <vector>
#include <cstring>
struct Bus {
 bool newer=false;int acknowledgments=0;std::vector<uint8_t>cmd,data,packet;bool shortRead=false;
 void beginTransmission(int){cmd.clear();}
 void write(uint8_t b){cmd.push_back(b);}
 void write(const uint8_t*b,size_t n){cmd.insert(cmd.end(),b,b+n);}
 int endTransmission(bool=true){if(cmd==std::vector<uint8_t>{0xD0,0,2,0xAB})++acknowledgments;return 0;}
 int requestFrom(int,size_t n){
   if(cmd.size()>1&&cmd[1]==3){data=std::vector<uint8_t>(7,0);if(newer){data[2]=data[3]=0xCA;}}
   else data=packet;
   return shortRead?0:data.size();
 }
 int readBytes(uint8_t*out,size_t n){size_t count=n<data.size()?n:data.size();std::memcpy(out,data.data(),count);return count;}
};inline Bus Wire;
''')
 write('CSE_CST328.h',r'''
#pragma once
#include "Wire.h"
inline int begins=0;
struct CSE_CST328 {CSE_CST328(int,int,Bus*,int,int){}bool begin(){++begins;return true;}};
''')
 write('input/TouchScreenImpl1.h',r'''
#pragma once
struct TouchScreenImpl1 {TouchScreenImpl1(int,int,bool(*)(int16_t*,int16_t*)){}void init(){}};
inline TouchScreenImpl1*touchScreenImpl1=nullptr;
''')
 write('mesh/Throttle.h',r'''
#pragma once
#include "configuration.h"
struct Throttle {static bool isWithinTimespanMs(uint32_t a,uint32_t n){return uint32_t(millis()-a)<n;}};
''')
 write('check.cpp',r'''
#include "Wire.h"
#include "CSE_CST328.h"
#include "input/TouchScreenImpl1.h"
#include <cassert>
#include <cstdio>
extern volatile bool touch_isr;
bool readTouch(int16_t*,int16_t*);void lateInitVariant();
int main(int argc,char**){
 Wire.newer=argc>1;int16_t x=5,y=5;assert(!readTouch(&x,&y)&&x==-1&&y==-1);
 lateInitVariant();assert(begins==(Wire.newer?0:1));
 if(Wire.newer){
  Wire.packet={0,0,0xFF,1,100,200,0,0,0};touch_isr=true;assert(readTouch(&x,&y)&&x==100&&y==200&&Wire.acknowledgments==1);
  clockMs+=30;assert(readTouch(&x,&y)&&x==100);clockMs+=90;assert(!readTouch(&x,&y));
  Wire.packet[3]=0;touch_isr=true;assert(!readTouch(&x,&y)&&Wire.acknowledgments==2);
  Wire.packet[3]=1;Wire.packet[4]=255;touch_isr=true;assert(!readTouch(&x,&y));
 }else{
  Wire.packet={6,6,12,0x48,5,1,0xAB};assert(readTouch(&x,&y)&&x==100&&y==200);
  Wire.packet[5]=0;assert(!readTouch(&x,&y));Wire.packet[5]=1;Wire.shortRead=true;assert(!readTouch(&x,&y)&&x==-1&&y==-1);
 }
 delete touchScreenImpl1;
 puts(Wire.newer?"CST3530: probe, ack, release, bounds and interrupt gaps passed":"CST328: initialization, coordinates, release and partial packet rejection passed");
}
''')
 subprocess.run(['g++','-std=c++17','-fsanitize=undefined','-I'+str(p),str(p/'check.cpp'),str(p/'variant.cpp'),'-o',str(p/'check')],check=True)
 for args in [[],['3530']]:subprocess.run([str(p/'check')]+args,check=True)
