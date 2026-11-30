from pathlib import Path
import shutil

def install_display_stub(directory):
 (directory/'OLEDDisplay.h').write_text(r'''
#pragma once
#include "configuration.h"
struct OLEDDisplayUiState {};
struct OLEDDisplay {
 int width()const{return 240;} int height()const{return 320;}
 int getWidth()const{return 240;} int getHeight()const{return 320;}
 int color=WHITE,font=1; void setColor(int c){color=c;} void setFont(int f){font=f;} void setTextAlignment(int){}
 int getStringWidth(const char*s, size_t n=0,bool=true){return (n?n:strlen(s))*(font==FONT_SMALL_LOCAL?6:8);}
 std::string status; bool rec=false; std::vector<std::string> labels;
 void drawString(int,int y,const char*s){labels.emplace_back(s);if(y==28 && strstr(s,"RC "))status=s;if(std::string(s)=="REC")rec=true;} void drawStringMaxWidth(int,int,int,const char*){}
 void drawRect(int,int,int,int){} void fillRect(int,int,int,int){}
 const uint8_t *lastBitmap=nullptr,*expression=nullptr; void drawXbm(int x,int y,int w,int h,const uint8_t *p){if(color==INVERSE)expression=p;else lastBitmap=p;}
 void drawCircle(int,int,int){} void fillCircle(int,int,int){}
 void drawLine(int,int,int,int){} void drawHorizontalLine(int,int,int){} void drawVerticalLine(int,int,int){}
};
''')

def prepare(p, root):
 def write(name,text):
  path=p/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_text(text)
 for src in ['graphics/PetSprites.h','graphics/FieldSprites.h','graphics/ShoebillSprites.h','graphics/TouchUI.cpp','graphics/TouchUI.h','graphics/VirtualKeyboard.cpp','graphics/VirtualKeyboard.h']:
  target=p/Path(src).name;shutil.copy(root/src,target)
 for name in ['Icon.h','Branding.h','Avatar.h','CountRate.h','Detector.h','TrackRecorder.h','rctrk.cpp','rctrk.h','fix.h']:
  target=p/'radiacode'/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy(root/'radiacode'/name,target)
 write('configuration.h',r'''
#pragma once
#include <cstdint>
#include <cstring>
#include <string>
#include <vector>
#include <functional>
#include <cstdio>
#define T_DECK_PRO 1
#define HAS_SCREEN 1
#define FONT_SMALL_LOCAL 0
#define FONT_SMALL 1
#define FONT_MEDIUM 2
#define FONT_LARGE 3
#define FONT_HEIGHT_SMALL 19
#define LOG_INFO(...) ((void)0)
#define WHITE 1
#define BLACK 0
#define INVERSE 2
#define TEXT_ALIGN_LEFT 0
#define TEXT_ALIGN_CENTER 1
#define TEXT_ALIGN_RIGHT 2
#define APP_VERSION_SHORT 2.7.26
#define ystr(s) #s
#define xstr(s) ystr(s)
enum {meshtastic_Config_PositionConfig_GpsMode_DISABLED,meshtastic_Config_PositionConfig_GpsMode_ENABLED,meshtastic_Config_PositionConfig_GpsMode_NOT_PRESENT};
struct Config {struct {int gps_mode=meshtastic_Config_PositionConfig_GpsMode_ENABLED;} position;};
inline Config config;
inline uint32_t now=1000; inline uint32_t millis() {return now;}
''')
 write('Preferences.h',r"""
#pragma once
#include <cstdint>
class Preferences {
 public:
  inline static uint8_t saved = 255, pet = 255, legacy = 255;
  inline static bool writable = true;
  bool begin(const char*, bool readOnly){return readOnly || writable;}
  uint8_t getUChar(const char *key, uint8_t fallback){const auto v=strcmp(key,"field-pet")==0?pet:strcmp(key,"pet")==0?legacy:saved;return v==255?fallback:v;}
  size_t putUChar(const char *key, uint8_t value){(strcmp(key,"field-pet")==0?pet:saved)=value;return 1;}
};
""")
 write('mesh/Throttle.h','#pragma once\n#include "configuration.h"\nstruct Throttle {static bool isWithinTimespanMs(uint32_t t,uint32_t ms){return uint32_t(millis()-t)<ms;}};\n')
 install_display_stub(p)
 write('input/InputBroker.h',r'''
#pragma once
#include "configuration.h"
enum {INPUT_BROKER_NONE,INPUT_BROKER_USER_PRESS,INPUT_BROKER_SELECT,INPUT_BROKER_BACK,INPUT_BROKER_CANCEL,INPUT_BROKER_ALT_LONG,INPUT_BROKER_LEFT,INPUT_BROKER_RIGHT,INPUT_BROKER_UP,INPUT_BROKER_DOWN};
struct _InputEvent { const char* source="";int inputEvent=0; char kbchar=0;int touchX=0,touchY=0;};
using InputEvent=_InputEvent;
''')
 write('Screen.h',r'''
#pragma once
#include "OLEDDisplay.h"
#include "input/InputBroker.h"
namespace graphics {struct Screen {enum {FOCUS_PRESERVE}; int opened=-1;bool launcher=true, detectorPage=false,screenOn=true;bool isScreenOn(){return screenOn;}bool isLauncherVisible(){return launcher;}bool isRadiacodeVisible(){return detectorPage;}void openTouchApp(uint8_t a){opened=a;}void showLauncher(){opened=99;}void setFrames(int){};};}
inline graphics::Screen screenValue;
inline graphics::Screen* screen=&screenValue;
''')
 write('graphics/Screen.h','#include "../Screen.h"\n')
 write('graphics/ScreenFonts.h','#include "configuration.h"\n')
 write('graphics/SharedUIDisplay.h','#include "configuration.h"\n')
 write('graphics/TouchUI.h','#include "../TouchUI.h"\n')
 write('Arduino.h','#include "configuration.h"\n')
 write('main.h','#include "Screen.h"\n')
 write('NodeDB.h',r'''
#pragma once
#include "configuration.h"
struct Node {uint32_t num;bool has_user=true; struct{char long_name[32]="node";}user;};
struct DB {std::vector<Node> nodes={{8},{42},{19}};size_t getNumMeshNodes(){return nodes.size();}Node*getMeshNodeByIndex(int i){return &nodes[i];}uint32_t getNodeNum(){return 42;}Node*getMeshNode(uint32_t n){for(auto&x:nodes)if(x.num==n)return &x;return nullptr;}};
inline DB database;inline DB*nodeDB=&database;
''')
 write('draw/UIRenderer.h',r'''
#pragma once
#include "OLEDDisplay.h"
namespace graphics { struct UIRenderer {static std::string truncateStringWithEmotes(OLEDDisplay*,std::string s,int){return s;}};}
''')
 write('radiacode/App.h',r'''
#pragma once
namespace radiacode {inline bool trackPageOpen(){return false;} inline int pickers=0;inline void openDevicePicker(){++pickers;}}
''')
 write('radiacode/MeshBroadcast.h',r'''
#pragma once
namespace radiacode {inline int sent=0;inline void sendMeshReading(){++sent;}inline const char* meshSendStatus(){return "Ready to send";}}
''')
 write('detector_stubs.h',r'''
#pragma once
#include "radiacode/Detector.h"
#include "radiacode/TrackRecorder.h"
#include "Preferences.h"
namespace radiacode {
inline Reading current;inline DetectorDevice chosen;inline TrackStatus track;
inline avatar::Sensitivity uiSensitivity=avatar::Sensitivity::High;
inline avatar::Sensitivity avatarSensitivity(){return uiSensitivity;}
inline bool setAvatarSensitivity(avatar::Sensitivity s){if(!Preferences::writable)return false;uiSensitivity=s;return true;}
inline Reading reading(){auto r=current;r.avatarStage=avatar::classify(r.doseRateUSvH,uiSensitivity,r.serial);return r;}inline DetectorDevice selectedDetector(){return chosen;}
inline const char* connectionStatus(const Reading&){return "Disconnected";}
inline const TrackStatus& trackStatus(){return track;}
inline int recordings=0;
inline void toggleRecording(){++recordings;track.state=track.state==TrackState::Recording?TrackState::Exporting:TrackState::Recording;}
}
''')
 write('GPSStatus.h',r'''
#pragma once
struct GPSStatus {bool connected=false,powerSaving=false,lock=false;bool getIsConnected(){return connected;}bool getIsPowerSaving(){return powerSaving;}bool getHasLock(){return lock;}};
inline GPSStatus gps;inline GPSStatus*gpsStatus=&gps;
''')
 write('draw/NotificationRenderer.h',r'''
#pragma once
#include "Screen.h"
namespace graphics {struct NotificationRenderer {
 inline static bool overlay=false;static bool isOverlayBannerShowing(){return overlay;}
 inline static InputEvent inEvent={};inline static std::function<void(int)>alertBannerCallback;
 inline static uint32_t alertBannerUntil=1000,numDigits=3,currentNumber=100;
 inline static int8_t curSelected=0;inline static const int*optionsEnumPtr=nullptr;
 inline static const char**optionsArrayPtr=nullptr;inline static int alertBannerOptions=0;
 inline static char alertBannerMessage[256]="Test";
 static void resetBanner();
};}
''')
 return write
