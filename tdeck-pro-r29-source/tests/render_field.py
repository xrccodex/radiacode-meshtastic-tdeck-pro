from pathlib import Path
import os,shutil,subprocess,tempfile
from ui_r3_fixture import prepare_r3
root=Path(__file__).resolve().parents[1]/'meshtastic-radiacode/src'
with tempfile.TemporaryDirectory() as folder:
 p=Path(folder);prepare_r3(p,root)
 fontroot=root.parent/'.pio/libdeps/t-deck-pro/ESP8266 and ESP32 OLED driver for SSD1306 displays/src'
 for name in ['OLEDDisplayFonts.h','OLEDDisplayFonts.cpp']:
  shutil.copy(fontroot/name,p/name)
 (p/'OLEDDisplay.h').write_text(r'''
#pragma once
#include "configuration.h"
#include "OLEDDisplayFonts.h"
#include <fstream>
#include <sstream>
#include <cmath>
struct OLEDDisplayUiState {};
struct OLEDDisplay {
 uint8_t pixels[240*320]={};int color=1,align=0;const uint8_t*font=ArialMT_Plain_16;
 struct TextRun { std::string text; int x,y,width; const uint8_t* font; };
 std::vector<TextRun>* capture=nullptr;
 int width()const{return 240;}int height()const{return 320;}int getWidth()const{return 240;}int getHeight()const{return 320;}
 void setColor(int v){color=v;}void setTextAlignment(int v){align=v;}void setFont(int v){font=v==0?ArialMT_Plain_10:v==1?ArialMT_Plain_16:ArialMT_Plain_24;}
 static std::vector<uint8_t> chars(const char*s,size_t n=0){std::vector<uint8_t>v;size_t length=n?n:strlen(s);for(size_t i=0;i<length;++i){uint8_t c=s[i];if(c<128)v.push_back(c);else if((c==0xc2||c==0xc3)&&i+1<length){uint8_t low=s[++i];v.push_back((c&3)*64+(low&63));}}return v;}
 int getStringWidth(const char*s,size_t n=0,bool=true){int w=0;for(auto c:chars(s,n))if(c>=font[2])w+=font[4+(c-font[2])*4+3];return w;}
 void pixel(int x,int y){if(x>=0&&y>=0&&x<240&&y<320)pixels[y*240+x]=color==INVERSE?!pixels[y*240+x]:color;}
 void fillRect(int x,int y,int w,int h){for(int j=0;j<h;++j)for(int i=0;i<w;++i)pixel(x+i,y+j);}
 void drawHorizontalLine(int x,int y,int w){fillRect(x,y,w,1);}void drawVerticalLine(int x,int y,int h){fillRect(x,y,1,h);}
 void drawRect(int x,int y,int w,int h){drawHorizontalLine(x,y,w);drawHorizontalLine(x,y+h-1,w);drawVerticalLine(x,y,h);drawVerticalLine(x+w-1,y,h);}
 void drawLine(int x,int y,int x2,int y2){int steps=std::max(std::abs(x2-x),std::abs(y2-y));for(int i=0;i<=steps;++i)pixel(x+(steps?(x2-x)*i/steps:0),y+(steps?(y2-y)*i/steps:0));}
 void drawCircle(int x,int y,int r){for(int i=0;i<720;++i){double a=i*3.141592653589793/360;pixel(x+std::lround(r*cos(a)),y+std::lround(r*sin(a)));}}
 void fillCircle(int x,int y,int r){for(int j=-r;j<=r;++j)for(int i=-r;i<=r;++i)if(i*i+j*j<=r*r)pixel(x+i,y+j);}
 void drawXbm(int x,int y,int w,int h,const uint8_t*p){for(int j=0;j<h;++j)for(int i=0;i<w;++i)if(p[j*((w+7)/8)+i/8]&(1<<(i%8)))pixel(x+i,y+j);}
 void drawString(int x,int y,const char*s){int w=getStringWidth(s);x-=align==1?w/2:align==2?w:0;
  if(capture)capture->push_back({s,x,y,w,font});
  if(x<0||x+w>240)std::fprintf(stderr,"text overflow x=%d width=%d: %s\n",x,w,s);
  for(auto c:chars(s)){if(c<font[2])continue;int j=4+(c-font[2])*4;int off=(font[j]<<8)|font[j+1],n=font[j+2],cw=font[j+3],rh=(font[1]+7)/8;
   if(off!=65535){auto data=font+4+font[3]*4+off;for(int k=0;k<n;++k)for(int bit=0;bit<8;++bit)if(data[k]&(1<<bit))pixel(x+k/rh,y+(k%rh)*8+bit);}
   x+=cw;}
 }
 void drawStringMaxWidth(int x,int y,int width,const char*s){std::string line,word;std::istringstream words(s);while(words>>word){auto next=line.empty()?word:line+" "+word;if(getStringWidth(next.c_str())>width&&!line.empty()){drawString(x,y,line.c_str());y+=font[1];line=word;}else line=next;}if(!line.empty())drawString(x,y,line.c_str());}
 void save(const char*name){std::ofstream f(name,std::ios::binary);f<<"P5\n240 320\n255\n";for(auto v:pixels)f.put(v?0:255);memset(pixels,0,sizeof(pixels));}
};
''')
 stub=p/'detector_stubs.h'
 stub.write_text(stub.read_text().replace('n=0;return nullptr;', 'static const MapPoint pts[]={{350000000,330000000,0},{350000120,330000250,0},{350000200,330000150,0},{350000260,330000300,0},{350000600,330000440,0},{350000530,330000610,0},{350000650,330000710,0}};n=track.points?7:0;return pts;'))
 (p/'check.cpp').write_text(r'''
#include "PowerStatus.h"
#include "MessageStore.h"
#include "radiacode/App.h"
#include "radiacode/MeshBroadcast.h"
#include "gps/RTC.h"
#include "radiacode/CharacterCare.h"
#include "TouchUI.h"
#include "Screen.h"
#include "GPSStatus.h"
#include "draw/NotificationRenderer.h"
#include <cassert>
using namespace radiacode;using namespace graphics;
void NotificationRenderer::resetBanner(){}
int main(){
 OLEDDisplay d;gps.connected=gps.lock=true;track.cardReady=true;track.haveSpaceInfo=true;track.freeBytes=58200000000ULL;track.gps=GpsState::Fix;track.latitude=350000000;track.longitude=330000000;track.accuracy=5;requested=true;
 current.link=Link::Connected;current.receivedAt=now;current.cps=8.5;current.doseRateUSvH=.10;current.charge=91;
 strcpy(current.serial,"RC-110-012345");strcpy(current.address,"aa:bb:cc:dd:ee:ff");strcpy(chosen.address,current.address);
 auto save=[&](const char*name){TouchUI::drawSystemBar(&d);char path[120];snprintf(path,sizeof(path),"/tmp/tdeck-r29-%s.pgm",name);d.save(path);};
 auto app=[&](const char*name){drawApp(&d,nullptr,0,0);save(name);meshFramePresented();};
 TouchUI::showLiveHome();TouchUI::drawLauncher(&d,nullptr,0,0);save("home");
 TouchUI::selectCharacter(1);TouchUI::showApps();TouchUI::drawLauncher(&d,nullptr,0,0);save("apps");
 TouchUI::selectCharacter(0);
 TouchUI::showPet();TouchUI::drawLauncher(&d,nullptr,0,0);save("shoebill");
 for(int i=0;i<8;++i){
   openCharacterSettings();
   handleInput(&d,{"keyboard",INPUT_BROKER_ANYKEY,'1'});
   if(i==0)app("picker");
   handleInput(&d,{"keyboard",INPUT_BROKER_ANYKEY,char('1'+i)});
   const char *names[]={"shoebill","terrier","raccoon","robot","marine","alien","gecko","bat"};
   TouchUI::showLiveHome();TouchUI::drawLauncher(&d,nullptr,0,0);save(names[i]);
   TouchUI::showPet();
   const float rates[]={.05f,.15f,.30f,.60f,40.f,300.f,0.f};
   for(int m=0;m<7;++m){
      current.receivedAt=++now;current.link=m==6?Link::Off:Link::Connected;
      current.doseRateUSvH=rates[m];current.cps=17;
      TouchUI::showPet();TouchUI::drawLauncher(&d,nullptr,0,0);
      char frame[64];snprintf(frame,sizeof(frame),"%s-face-%d",names[i],m);save(frame);
      TouchUI::showLiveHome();TouchUI::drawLauncher(&d,nullptr,0,0);
      snprintf(frame,sizeof(frame),"%s-home-%d",names[i],m);save(frame);
   }
   current.link=Link::Connected;current.receivedAt=now;current.doseRateUSvH=.12f;
   TouchUI::showPet();
   TouchUI::handleLauncher(&d,{"touchscreen1",INPUT_BROKER_USER_PRESS,0,120,123});
   TouchUI::drawLauncher(&d,nullptr,0,0);
   char patName[48];snprintf(patName,sizeof(patName),"%s-pat",names[i]);save(patName);
   now+=4000;current.receivedAt=now;TouchUI::takeStatusDisplayUpdate();
   TouchUI::drawLauncher(&d,nullptr,0,0);
   snprintf(patName,sizeof(patName),"%s-after-pat",names[i]);save(patName);
   if(i==2)care::recordDoseRate(care::selectedId(),.380f);
   if(i==1){
      setAvatarSensitivity(avatar::Sensitivity::VeryHigh);
      current.doseRateUSvH=.10f;current.cps=8.5f;
      TouchUI::showLiveHome();TouchUI::drawLauncher(&d,nullptr,0,0);save("home-very-high");
      for(const char *model:{"102","103","103G","110"}){
          snprintf(current.serial,sizeof(current.serial),"RC-%s-001110",model);
          TouchUI::drawLauncher(&d,nullptr,0,0);char view[24];snprintf(view,sizeof(view),"model-%s",model);save(view);
      }
      current.doseRateUSvH=40.f;current.cps=3080.f;
      TouchUI::showPet();TouchUI::drawLauncher(&d,nullptr,0,0);save("compare-110");
      strcpy(current.serial,"RC-103-012345");current.cps=1200.f;
      TouchUI::drawLauncher(&d,nullptr,0,0);save("compare-103");
      strcpy(current.serial,"RC-110-012345");
      current.doseRateUSvH=300.f;current.cps=23100.f;
      TouchUI::drawLauncher(&d,nullptr,0,0);save("cover-110");
      setAvatarSensitivity(avatar::Sensitivity::High);
      now=600000;current.receivedAt=now;track.startedAt=now-392000;track.metres=438;track.points=193;track.moving=true;track.state=TrackState::Recording;
      selectTrackTab(true);screen->launcher=false;screen->detectorPage=true;
      TouchUI::takeStatusDisplayUpdate();app("gpsA");
      now+=1900;TouchUI::takeStatusDisplayUpdate();app("gpsB");
      screen->launcher=true;screen->detectorPage=false;track.state=TrackState::Idle;track.moving=false;
   }
   TouchUI::showPet();
 }
 openApp();app("radiacode");
 const char*names[]={"live","track","settings"};
 for(int i=0;i<3;++i){
    openApp();drawApp(&d,nullptr,0,0);memset(d.pixels,0,sizeof(d.pixels));
    handleInput(&d,{"keyboard",INPUT_BROKER_ANYKEY,char('1'+i)});
    if(i==0){current.receivedAt=now;current.cps=25000.f;current.doseRateUSvH=324.675f;}
    app(names[i]);
    if(i==2){
      setAvatarSensitivity(avatar::Sensitivity::VeryHigh);
      openCharacterSettings();
      if(TouchUI::selectCharacter(1))app("character");
      handleInput(&d,{"keyboard",INPUT_BROKER_ANYKEY,'3'});app("keyboard-light");
      handleInput(&d,{"keyboard",INPUT_BROKER_ANYKEY,'5'});app("dose-flash-off");
      handleInput(&d,{"keyboard",INPUT_BROKER_ANYKEY,'5'});app("dose-flash-on");
      handleInput(&d,{"keyboard",INPUT_BROKER_BACK});
      handleInput(&d,{"keyboard",INPUT_BROKER_ANYKEY,'a'});
      handleInput(&d,{"keyboard",INPUT_BROKER_ANYKEY,'4'});app("sensitivity");
    }
 }
 current.doseRateUSvH=.12f;current.cps=8.5f;current.receivedAt=now;current.link=Link::Connected;
 strcpy(current.serial,"RC-110-012345");
 screen->launcher=true;screen->detectorPage=false;
 TouchUI::showLiveHome();
 TouchUI::drawLauncher(&d,nullptr,0,0);save("terrier-dose-home");
 {
    const auto original=current;
    auto checkLine=[&](const char *name,const char *expected){
       std::vector<OLEDDisplay::TextRun> runs;d.capture=&runs;
       TouchUI::drawLauncher(&d,nullptr,0,0);d.capture=nullptr;
       auto find=[&](const char *text){
          for(const auto &r:runs)if(r.text==text)return r;
          std::abort();
       };
       const auto value=find(expected),unit=find("µSv/h");
       auto baseline=[](const auto &r){return r.y+(r.font==ArialMT_Plain_24?21:r.font==ArialMT_Plain_16?14:9);};
       assert(baseline(value)==baseline(unit) && value.y>100 && baseline(value)<175);
       assert(value.x>=125 && unit.x>value.x+value.width && unit.x+unit.width<=228);
       save(name);
    };
    current.doseRateUSvH=0;checkLine("dose-zero","0.000");
    current.doseRateUSvH=.12f;checkLine("dose-normal","0.120");
    current.doseRateUSvH=10;checkLine("dose-ten","10.000");
    current.doseRateUSvH=400;checkLine("dose-high","400.000");
    strcpy(current.serial,"RC-103-012345");
    current.doseRateUSvH=1000;checkLine("dose-thousand","1000.000");
    current.doseRateUSvH=1e6f;checkLine("dose-million","1000000.000");
    current.doseRateUSvH=3.4028234e38f;checkLine("dose-large","3.4e+38");
    current=original;current.receivedAt=now-4001;checkLine("dose-stale","--");
    current.link=Link::Off;checkLine("dose-offline","--");current=original;
    puts("Home dose row: numeric and unit glyphs fit one baseline in the 103-pixel column, including stale and offline.");
 }
 testUtc=1795809688U;current.cps=25000.f;TouchUI::drawLauncher(&d,nullptr,0,0);save("terrier-count-change");
 TouchUI::handleLauncher(&d,{"touchscreen1",INPUT_BROKER_USER_PRESS,0,176,124});app("mesh-ready");
 handleInput(&d,{"touchscreen1",INPUT_BROKER_USER_PRESS,0,118,222});app("mesh-queued");
 selectNextMeshChannel();cycleAutoBroadcast();app("mesh-auto");
 fixReady=false;current.link=Link::Off;app("mesh-wait");
 fixReady=true;current.link=Link::Connected;stopAutoBroadcast();feedbackText="";
 current.cps=8.5f;screen->closeRadiacode();
 TouchUI::handleLauncher(&d,{"touchscreen1",INPUT_BROKER_USER_PRESS,0,58,118});
 for(int i=0;i<3;++i){
    now+=350;current.receivedAt=now;
    TouchUI::handleLauncher(&d,{"touchscreen1",INPUT_BROKER_USER_PRESS,0,120,123});
 }
 localEpoch+=3*86400;
 auto openStats=[&](const char *name){
    screen->launcher=true;screen->detectorPage=false;
    TouchUI::handleLauncher(&d,{"touchscreen1",INPUT_BROKER_USER_PRESS,0,137,61});
    screen->launcher=false;screen->detectorPage=true;app(name);
 };
 care::recordDoseRate(care::selectedId(),2.480f);
 assert(care::saveDistance({1,0},155,3472.0));
 assert(care::saveDistance({2,0},155,685.0));
 TouchUI::drawLauncher(&d,nullptr,0,0);save("terrier-details");
 openStats("stats-terrier");
 handleInput(&d,{"touchscreen1",INPUT_BROKER_USER_PRESS,0,214,92});app("stats-right-tap");
 handleInput(&d,{"keyboard",INPUT_BROKER_LEFT});app("stats-left-key");
 handleInput(&d,{"touchscreen1",INPUT_BROKER_USER_PRESS,0,216,248});app("reset-terrier");
 handleInput(&d,{"touchscreen1",INPUT_BROKER_USER_PRESS,0,58,214});app("after-cancel");
 handleInput(&d,{"keyboard",INPUT_BROKER_BACK});
 TouchUI::drawLauncher(&d,nullptr,0,0);save("back-portrait");
 TouchUI::handleLauncher(&d,{"touchscreen1",INPUT_BROKER_USER_PRESS,0,196,59});app("settings-from-portrait");
 handleInput(&d,{"keyboard",INPUT_BROKER_ANYKEY,'1'});app("picker-from-portrait");
 handleInput(&d,{"keyboard",INPUT_BROKER_ANYKEY,'3'});
 TouchUI::handleLauncher(&d,{"touchscreen1",INPUT_BROKER_USER_PRESS,0,58,118});openStats("stats-raccoon");
 handleInput(&d,{"keyboard",INPUT_BROKER_BACK});
 screen->launcher=true;screen->detectorPage=false;
 openDevicePicker();discovery.scanning=false;discovery.count=4;
 for(int i=0;i<4;++i){auto&v=discovery.devices[i];snprintf(v.address,sizeof(v.address),"aa:00:00:00:00:%02d",i);snprintf(v.name,sizeof(v.name),"RadiaCode-%06d",123456+i);v.rssi=-40-10*i;}
 strcpy(discovery.devices[0].serial,"RC-110-000013");strcpy(discovery.devices[1].name,"RadiaCode-103G-987654");strcpy(current.serial,"RC-410-000013");power.percent=100;power.charging=true;messageStore.count=14;app("devices");TouchUI::showLiveHome();TouchUI::drawLauncher(&d,nullptr,0,0);save("zero-bat");messageStore.count=65535;TouchUI::drawSystemBar(&d);save("bar-max");
 TouchUI::showStorage();TouchUI::drawLauncher(&d,nullptr,0,0);save("sd");
}
''')
 subprocess.run(['g++','-std=c++17','-DPROGMEM=','-I'+str(p),'-include',str(p/'configuration.h'),'-include',str(p/'detector_stubs.h'),str(p/'check.cpp'),str(p/'TouchUI.cpp'),str(p/'radiacode/App.cpp'),str(p/'radiacode/CharacterCare.cpp'),str(p/'radiacode/rctrk.cpp'),str(p/'OLEDDisplayFonts.cpp'),'-o',str(p/'render')],check=True)
 subprocess.run([str(p/'render')],check=True)
 # Pass actual rendered pixels through the firmware's differential update and inspect panel memory.
 driver=(root/'graphics/EInkDisplay2.cpp').read_text()
 driver=driver[driver.index('bool EInkDisplay::forceDisplay'):driver.index('// Send a command')]
 (p/'panel.cpp').write_text(r"""
#include "TouchUI.h"
#include "OLEDDisplay.h"
#include "PowerStatus.h"
#include "MessageStore.h"
#include "draw/NotificationRenderer.h"
#include "radiacode/CharacterCare.h"
#include "radiacode/App.h"
#include "radiacode/MeshBroadcast.h"
#include <cassert>
#include <memory>
void graphics::NotificationRenderer::resetBanner(){}
#define EINK_FORCE_DISPLAY_THROTTLE_MS 200
#define LOG_DEBUG(...) ((void)0)
constexpr int GxEPD_BLACK=0,GxEPD_WHITE=1;
int spiLock;
namespace concurrency { struct LockGuard {LockGuard(int){}}; }
struct Panel {
 uint8_t ram[320][240]={},glass[320][240]={};int calls=0,full=0;
 void drawPixel(int x,int y,int color){assert(x>=0&&x<240&&y>=0&&y<320);ram[y][x]=color==GxEPD_BLACK;}
 void displayWindow(int x,int y,int w,int h){++calls;assert(x+w<=240&&y+h<=320);
  for(int j=y;j<y+h;++j)memcpy(glass[j]+x,ram[j]+x,w);}
 void display(bool partial){assert(!partial);++full;displayWindow(0,0,240,320);}
 void hibernate(){}
} panel;
struct EInkDisplay:OLEDDisplay {
 int displayWidth=240,displayHeight=320,displayBufferSize=9600;
 uint8_t buffer[9600]={};uint32_t lastDrawMsec=0,slowUpdateMsec=300000;
 std::unique_ptr<uint8_t[]> lastFrame;
 bool lastFlip=false;Panel*adafruitDisplay=&panel;
 bool forceDisplay(uint32_t);void display();void endUpdate();
};
struct {struct {bool flip_screen=false;} display;} panelConfig;
#define config panelConfig
""" + driver.replace('graphics::TouchUI::drawSystemBar(this);','''graphics::TouchUI::drawSystemBar(this);
    for(int y=0;y<320;++y)for(int x=0;x<240;++x){
        auto &b=buffer[x+(y/8)*240];if(pixels[y*240+x])b|=1<<(y%8);else b&=~(1<<(y%8));
    }''')+r"""
int main(){
 EInkDisplay d;
 auto verify=[&](){int left=0,right=0;
   for(int y=299;y<320;++y)for(int x=0;x<240;++x){
     int ink=panel.glass[panelConfig.display.flip_screen?319-y:y][panelConfig.display.flip_screen?239-x:x];
     assert(ink==d.pixels[y*240+x]);if(ink)(x<120?left:right)++;
   }
   assert(left>20&&right>20);
 };
 d.display();verify();int before=panel.calls;
 now+=30000;d.display();assert(panel.calls==before);
 power.charging=true;power.percent=100;messageStore.count=14;
 graphics::TouchUI::requestPromptRefresh();now+=250;d.display();assert(panel.calls==before+1);verify();
 panelConfig.display.flip_screen=true;now+=250;d.display();verify();
 power.battery=false;messageStore.count=0;now+=250;d.display();verify();
 // Only a physically presented framebuffer may supply the manual packet, even at the slow refresh setting.
 panelConfig.display.flip_screen=false;
 radiacode::openMeshSend();
 using namespace radiacode;
 current.link=Link::Connected;current.receivedAt=now;current.doseRateUSvH=.123f;
 auto paintSend=[&](){std::memset(d.pixels,0,sizeof(d.pixels));drawApp(&d,nullptr,0,0);d.display();};
 graphics::TouchUI::requestPromptRefresh();now+=250;paintSend();int shown=panel.calls;const auto firstStamp=testUtc;
 now+=50;current.receivedAt=now;current.doseRateUSvH=9.875f;fixLon=-330420100;++testUtc;
 paintSend();assert(panel.calls==shown);
 handleInput(&d,{"touchscreen1",INPUT_BROKER_USER_PRESS,0,120,222});
 assert(sent==1&&lastSent.doseRateUSvH==.123f&&lastSent.longitudeE7==330420100&&lastSent.measuredAt==firstStamp);
 now+=250;paintSend();assert(panel.calls==shown+1);
 handleInput(&d,{"keyboard",INPUT_BROKER_ANYKEY,'s'});
 assert(sent==2&&lastSent.doseRateUSvH==9.875f&&lastSent.longitudeE7==-330420100&&lastSent.measuredAt==testUtc);
 radiacode::openApp();assert(!previewGps);
 puts("Mesh panel: throttled and presented frames, changing coordinates, dose and UTC agree with the manual send");
 // Draw a live portrait, navigate through its heart and verify the peak row on panel memory.
 panelConfig.display.flip_screen=false;
 screen->launcher=true;screen->detectorPage=false;
 graphics::TouchUI::showPet();graphics::TouchUI::selectCharacter(1);
 radiacode::care::recordDoseRate(1,12.345f);
 graphics::TouchUI::handleLauncher(&d,{"touchscreen1",INPUT_BROKER_USER_PRESS,0,137,60});
 now+=250;graphics::TouchUI::requestPromptRefresh();std::memset(d.pixels,0,sizeof(d.pixels));
 radiacode::drawApp(&d,nullptr,0,0);d.display();verify();
 unsigned labelInk=0,valueInk=0,iconInk=0,distanceInk=0;
 for(int row=235;row<262;++row)for(int col=8;col<232;++col){
    assert(panel.glass[row][col]==d.pixels[row*240+col]);if(panel.glass[row][col])++(col<100?labelInk:col<200?valueInk:iconInk);
 }
 for(int row=166;row<194;++row)for(int col=128;col<232;++col){
    assert(panel.glass[row][col]==d.pixels[row*240+col]);if(panel.glass[row][col])++distanceInk;
 }
 assert(labelInk>20&&valueInk>28&&iconInk>30&&distanceInk>60);
 radiacode::handleInput(&d,{"touchscreen1",INPUT_BROKER_USER_PRESS,0,190,56});
 assert(graphics::TouchUI::portraitOpen());
 const int x1=8,x2=194,top=76;
 for(int row=top;row<top+30;++row)for(int col=x1;col<x1+38;++col)
    assert(!panel.glass[row][col]&&!panel.glass[row][x2+col-x1]);
 puts("Character stats panel: peak value, reset icon, distance and cleared navigation buttons verified");
 // With the slowest background rate, both edges of a pat must reach the glass promptly.
 screen->launcher=true;screen->detectorPage=false;
 using namespace graphics::TouchUI;
 assert(cycleRefreshInterval()&&backgroundRefreshSeconds()==30);
 showPet();selectCharacter(1);now+=40000;
 auto portrait=[&](){
     takeStatusDisplayUpdate();std::memset(d.pixels,0,sizeof(d.pixels));drawLauncher(&d,nullptr,0,0);d.display();
     std::vector<uint8_t> face;
     for(int row=77;row<185;++row)for(int col=64;col<176;++col){
         assert(panel.glass[row][col]==d.pixels[row*240+col]);face.push_back(panel.glass[row][col]);
     }
     return face;
 };
 const auto asleep=portrait();
 handleLauncher(&d,{"touchscreen1",INPUT_BROKER_USER_PRESS,0,120,123});
 now+=250;const auto happy=portrait();assert(asleep!=happy);
 now+=3749;assert(portrait()==happy);
 now++;assert(portrait()==asleep);
 puts("Portrait panel: pat and timed return match the actual framebuffer with 30 s background refresh");
 puts("240x320 status row: production UI, full startup, changes on panel, missing battery, both orientations passed");
}
""")
 subprocess.run(['g++','-std=c++17','-DPROGMEM=','-I'+str(p),'-include',str(p/'configuration.h'),'-include',str(p/'detector_stubs.h'),str(p/'panel.cpp'),str(p/'TouchUI.cpp'),str(p/'radiacode/App.cpp'),str(p/'radiacode/CharacterCare.cpp'),str(p/'radiacode/rctrk.cpp'),str(p/'OLEDDisplayFonts.cpp'),'-o',str(p/'panel')],check=True)
 subprocess.run([str(p/'panel')],check=True)

