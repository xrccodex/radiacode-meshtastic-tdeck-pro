from feedback_fixture import install_feedback_stub
from care_fixture import install_care_platform, extend_ui_preferences
from pathlib import Path
import shutil
from ui_fixture import prepare

def prepare_r3(p,root):
 write=prepare(p,root)
 install_care_platform(write)
 extend_ui_preferences(p/"Preferences.h")
 install_feedback_stub(p,root/"radiacode")
 for name in ['App.h','App.cpp','Protocol.h','CharacterCare.h','CharacterCare.cpp']:
  shutil.copy(root/'radiacode'/name,p/'radiacode'/name)
 cfg=p/'configuration.h';cfg.write_text(cfg.read_text()+'\n#define INPUT_BROKER_ANYKEY 20\n#include <cstdlib>\ninline void *ps_malloc(size_t n){return malloc(n); }\n')
 screen=p/'Screen.h'
 dispatch=(root/'graphics/Screen.cpp').read_text()
 start=dispatch.index('case TouchUI::Radiacode:',dispatch.index('void Screen::openTouchApp'))
 character_dispatch=dispatch[start:dispatch.index('case TouchUI::Chats:',start)]
 pet=dispatch.index('case TouchUI::Pet:',start)
 character_dispatch+=dispatch[pet:dispatch.index('case TouchUI::Storage:',pet)]
 stub_screen=screen.read_text().replace('#include "input/InputBroker.h"', '#include "input/InputBroker.h"\n#include "TouchUI.h"\n#include "radiacode/App.h"')
 stub_screen=stub_screen.replace('void openTouchApp(uint8_t a){opened=a;}', 'void setFastFramerate(){} void showRadiacode(){radiacode::openApp();} void openTouchApp(uint8_t app){opened=app;switch(app){'+character_dispatch+'default: break;}}')
 stub_screen=stub_screen.replace('void showLauncher(){opened=99;}', 'void showLauncher(){opened=99; launcher=true; detectorPage=false; graphics::TouchUI::showLiveHome();}')
 screen.write_text(stub_screen.replace('void setFrames(int){}','void closeRadiacode(){radiacode::setMeshScreenVisible(false);showLauncher();} void setFrames(int){}'))
 write('MessageStore.h','#pragma once\nstruct MessageStore {unsigned count=3; unsigned unreadCount(){return count;}}; inline MessageStore messageStore;\n')
 write('PowerStatus.h','#pragma once\nstruct PowerStatus {bool battery=true,charging=false;int percent=78;bool getHasBattery(){return battery;}bool getIsCharging(){return charging;}int getBatteryChargePercent(){return percent;}};inline PowerStatus power;inline PowerStatus*powerStatus=&power;\n')
 write('radiacode/Storage.h',r'''
#pragma once
#include <cstdint>
namespace radiacode::storage {
struct Status {bool busy=false,detected=true,mounted=true,writable=true; uint64_t capacity=64000000000ULL,freeBytes=58200000000ULL;uint32_t fingerprint=123;char message[64]="Read / write test passed";};
inline Status value;inline int checks=0,formats=0;inline const Status&status(){return value;}
inline void check(){++checks;}inline bool format(uint32_t f){if(f!=value.fingerprint)return false;++formats;return true;}
}
''')
 stub=p/'detector_stubs.h';stub.write_text(stub.read_text().replace('inline const char* connectionStatus(const Reading&){return "Disconnected";}', 'inline const char* connectionStatus(const Reading&r){return r.fresh(now)?"Connected / live":r.link==Link::Connecting?"Connecting...":"Disconnected";}')+r'''
namespace radiacode {
inline DetectorDiscovery discovery;inline int scans=0,connections=0;inline bool requested=false,reconnect=true,startup=false;
inline DetectorDiscovery detectorDiscovery(){return discovery;}
inline void scanDetectors(){++scans;discovery.scanning=true;}
inline bool connectDetector(const DetectorDevice&d){++connections;chosen=d;strcpy(current.address,d.address);strcpy(current.serial,d.serial);requested=true;current.link=Link::Connecting;return true;}
inline bool connectionRequested(){return requested;}inline void requestConnection(bool on){requested=on;}
inline bool autoReconnectEnabled(){return reconnect;}inline bool connectAtStartup(){return startup;}
inline void setAutoReconnect(bool on){reconnect=on;}inline void setConnectAtStartup(bool on){startup=on;}
inline void setTrackVisible(bool){}inline void recoverTrack(){}
inline const MapPoint *trackPreview(size_t&n){n=0;return nullptr;}
}
''')
 p2=p/'radiacode/MeshBroadcast.h'
 s=(root/'radiacode/MeshBroadcast.cpp').read_text()
 formatters=s[s.index('void MeshReading::formatCoordinates'):s.index('void setMeshPreviewGps')]
 p2.write_text((root/'radiacode/MeshBroadcast.h').read_text()+'\n#include <ctime>\n#include <cstdio>\nnamespace radiacode {\n'+formatters.replace('void MeshReading::','inline void MeshReading::')+r'''
inline int sent=0, channelsChanged=0;inline uint8_t timing=0;inline bool previewGps=false, fixReady=true;
inline MeshReading lastSent;inline const char *feedbackText="";
inline uint32_t testUtc=1800000000;inline int32_t fixLat=346749800,fixLon=330420100;
inline const char*meshChannelName(){return channelsChanged%2?"Field":"Radiacode";}
inline const char*meshSendStatus(){return feedbackText;}
inline void setMeshPreviewGps(bool on){previewGps=on;}
inline MeshReading captureMeshReading(){
 MeshReading sample;sample.channel=channelsChanged%2;sample.channelHash=23;
 sample.hasPosition=previewGps&&fixReady;sample.latitudeE7=fixLat;sample.longitudeE7=fixLon;
 if(current.fresh(now)){sample.doseRateUSvH=current.doseRateUSvH;sample.measuredAt=testUtc;strcpy(sample.model,"Radiacode 110");}
 return sample;
}
inline const char*meshReadingStatus(const MeshReading&r){return r.doseRateUSvH<0?"Waiting for a live reading":!r.hasPosition?"Waiting for GPS":!r.measuredAt?"Waiting for UTC time":"";}
inline void sendMeshReading(const MeshReading&r){lastSent=r;++sent;feedbackText="Queued #1 (0s)";}
inline void selectNextMeshChannel(){++channelsChanged;timing=0;feedbackText="Mesh channel selected";}
inline uint8_t autoBroadcastMinutes(){constexpr uint8_t modes[]={0,5,15,30};return modes[timing];}
inline bool autoBroadcastEnabled(){return timing!=0;}
inline void cycleAutoBroadcast(){timing=(timing+1)%4;}
inline void stopAutoBroadcast(){timing=0;}
}
''')
 return write
