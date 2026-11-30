"""Compile production BLE selection/state code against deterministic transport/NVS doubles."""
from feedback_fixture import install_feedback_stub
from care_fixture import install_care_platform
from pathlib import Path
import os, shutil, subprocess, tempfile
root=Path(__file__).resolve().parents[1]/'meshtastic-radiacode/src'
with tempfile.TemporaryDirectory() as folder:
 p=Path(folder)
 install_feedback_stub(p,root/"radiacode")
 def write(name,text):
  f=p/name;f.parent.mkdir(parents=True,exist_ok=True);f.write_text(text)
 install_care_platform(write)
 for name in ['Detector.cpp','Detector.h','Avatar.h','CountRate.h','Protocol.cpp','Protocol.h','CharacterCare.cpp','CharacterCare.h']:
  shutil.copy(root/'radiacode'/name,p/name)
 write('graphics/Screen.h','#pragma once\n#include "configuration.h"\n')
 write('configuration.h',r'''
#pragma once
#include <cstdint>
#include <cstring>
#include <string>
#include <vector>
#define T_DECK_PRO 1
enum {BLACK=0, WHITE=1, INVERSE=2, TEXT_ALIGN_LEFT=0, FONT_SMALL_LOCAL=0, FONT_MEDIUM=2, FONT_LARGE=3};
#define LOG_WARN(...) ((void)0)
using portMUX_TYPE=int;using TaskHandle_t=void*;using SemaphoreHandle_t=void*;
#define portMUX_INITIALIZER_UNLOCKED 0
#define portENTER_CRITICAL(x) ((void)0)
#define portEXIT_CRITICAL(x) ((void)0)
#define pdMS_TO_TICKS(x) (x)
#define pdTRUE 1
#define portMAX_DELAY 0xffffffffu
inline uint32_t now=1000;
inline uint32_t millis(){return now;}
inline void vTaskDelay(uint32_t ms){now+=ms;}
inline void* xSemaphoreCreateBinary(){return (void*)1;}
inline bool signaled=false;
inline void xSemaphoreGive(void*){signaled=true;}
inline int xSemaphoreTake(void*,uint32_t){bool result=signaled;signaled=false;return result;}
inline void xTaskCreate(void(*)(void*),const char*,int,void*,int,void**p){*p=(void*)1;}
inline void xTaskNotifyGive(void*){}
inline void ulTaskNotifyTake(int,uint32_t){}
''')
 write('main.h','#pragma once\ninline const char* getDeviceName(){return "test";}\n')
 write('mesh/Throttle.h','#pragma once\n#include "configuration.h"\nstruct Throttle {static bool isWithinTimespanMs(uint32_t t,uint32_t ms){return uint32_t(millis()-t)<ms;}};\n')
 write('Preferences.h',r'''
#pragma once
#include "configuration.h"
#include <map>
struct Preferences {
 inline static std::vector<uint8_t> data;
 inline static std::map<std::string,std::vector<uint8_t>> friendship;
 inline static uint8_t profile=255,fieldPet=1;inline static bool writable=true;
 bool care=false;
 uint8_t getUChar(const char* k,uint8_t fallback){
    const auto v=!strcmp(k,"avatar-sens")?profile:!strcmp(k,"field-pet")?fieldPet:uint8_t(255);return v==255?fallback:v;
 }
 size_t putUChar(const char* k,uint8_t value){if(!writable)return 0;(!strcmp(k,"field-pet")?fieldPet:profile)=value;return 1;}
 bool begin(const char* name,bool){care=!strcmp(name,"rc-friends");return true;}
 void end(){}
 bool getBool(const char*,bool fallback){return fallback;}
 size_t putBool(const char*,bool){return 1;}
 bool isKey(const char* key){return care?friendship.count(key)>0:!data.empty();}
 size_t putBytes(const char* key,const void*p,size_t n){
    if(!writable)return 0;auto b=(const uint8_t*)p;auto &bytes=care?friendship[key]:data;bytes.assign(b,b+n);return n;
 }
 size_t getBytesLength(const char* key){return (care?friendship[key]:data).size();}
 size_t getBytes(const char* key,void*p,size_t n){auto& bytes=care?friendship[key]:data;if(n!=bytes.size())return 0;memcpy(p,bytes.data(),n);return n;}
};
''')
 write('NimBLEDevice.h',r'''
#pragma once
#include "configuration.h"
struct NimBLEUUID {NimBLEUUID(const char*){}};
struct NimBLEAddress {std::string value;uint8_t type;NimBLEAddress(std::string v="",uint8_t t=0):value(v),type(t){}std::string toString()const{return value;}uint8_t getType()const{return type;}};
struct NimBLERemoteCharacteristic;
using Notify=void(*)(NimBLERemoteCharacteristic*,uint8_t*,size_t,bool);
inline std::vector<uint8_t> (*response)(const uint8_t*,size_t)=nullptr;
inline bool mockLink=false;
struct NimBLERemoteCharacteristic {
 Notify callback=nullptr;
 bool subscribe(bool,Notify notify,bool){callback=notify;return true;}
 bool writeValue(uint8_t* q,size_t n,bool){
    if (!response || !callback) return false;
    auto reply=response(q,n); if(reply.empty())return false;
    callback(this,reply.data(),3,true);callback(this,reply.data()+3,reply.size()-3,true);return true;
 }bool canWriteNoResponse(){return true;}
};
struct NimBLERemoteService {NimBLERemoteCharacteristic c;auto getCharacteristic(const NimBLEUUID&){return &c;}};
struct NimBLEClient {
 NimBLERemoteService service;inline static NimBLEAddress lastAddress;
 void setConnectTimeout(int){}bool connect(const NimBLEAddress&a){lastAddress=a;return mockLink;}
 auto getService(const NimBLEUUID&){return &service;}bool isConnected(){return mockLink;}
};
struct NimBLEAdvertisedDevice {
 std::string name;NimBLEAddress address;int rssi;bool service=false;
 std::string getName(){return name;}NimBLEAddress getAddress(){return address;}int getRSSI(){return rssi;}
 bool isAdvertisingService(const NimBLEUUID&){return service;}
};
struct NimBLEScanResults {
 std::vector<NimBLEAdvertisedDevice> devices;
 int getCount(){return devices.size();}auto getDevice(int i){return devices.at(i);}
};
struct NimBLEScan {
 NimBLEScanResults results;void setActiveScan(bool){}void setInterval(int){}void setWindow(int){}
 auto start(int,bool){return results;}void clearResults(){}
};
struct NimBLEDevice {
 inline static bool initialized=true;inline static NimBLEScan scan;
 static bool getInitialized(){return initialized;}static void init(const char*){initialized=true;}
 static auto getScan(){return &scan;}static auto createClient(){return new NimBLEClient;}
 static void deleteClient(NimBLEClient*p){delete p;}
};
''')
 write('check.cpp',r'''
#include "Detector.cpp"
#include "CountRate.h"
#include "CharacterCare.h"
#include <cmath>
#include <cassert>
#include <iostream>
using namespace radiacode;
int main(){
 auto &ads=NimBLEDevice::scan.results.devices;
 ads.push_back({"headphones",{"aa:00:00:00:00:01",0},-10,false});
 ads.push_back({"RadiaCode-001",{"aa:00:00:00:00:02",1},-70,false});
 ads.push_back({"Radiacode-002",{"aa:00:00:00:00:03",0},-20,false});
 ads.push_back({"",{"aa:00:00:00:00:04",0},-60,true});
 ads.push_back({"RadiaCode-001",{"aa:00:00:00:00:02",1},-65,false});
 ads.push_back({"RadiaCode Zero",{"aa:00:00:00:00:06",0},-9,true});
 ads.push_back({"Radiacode-410-000123",{"aa:00:00:00:00:07",0},-8,true});
 ads.push_back({"RC-410-000124",{"aa:00:00:00:00:08",0},-7,true});
 assert(hiddenDetectorModel("zero") && hiddenDetectorModel("RADiACODE RC-410-123456"));
 assert(!hiddenDetectorModel("RC-103-410123") && !hiddenDetectorModel("RadiaCode-410123"));
 requestConnection(true);assert(!connectionRequested());assert(detectorDiscovery().scanning);
 scanRequested=false;scanForDetectors();auto found=detectorDiscovery();
 assert(found.complete&&!found.scanning&&found.count==3);
 assert(!strcmp(found.devices[0].address,"aa:00:00:00:00:03"));
 assert(found.devices[2].addressType==1&&found.devices[2].rssi==-65);
 assert(!selectedDetector().address[0]); // scan never connects by strongest RSSI
 const auto chosen=found.devices[2];assert(connectDetector(chosen));
 assert(connectionRequested());assert(reading().link==Link::Connecting);
 auto oldToken=generation.load();auto sample=reading();
 strcpy(sample.serial,"RC-103-123456");sample.link=Link::Connected;sample.receivedAt=now;sample.cps=7;
 auto handshake=sample;handshake.receivedAt=0;publish(handshake,oldToken);assert(feedback::doseFlashes==0);
 publish(sample,oldToken);assert(feedback::doseFlashes==0);assert(reading().fresh(now));assert(!strcmp(detectorId(reading()),"RC-103-123456"));
 assert(takeDetectorDisplayUpdate());assert(!takeDetectorDisplayUpdate());
 saveSelection();assert(!Preferences::data.empty());
 now+=100;sample.receivedAt=now;publish(sample,oldToken);assert(!takeDetectorDisplayUpdate());
 now+=2000;assert(takeDetectorDisplayUpdate());now+=2001;assert(takeDetectorDisplayUpdate());assert(!reading().fresh(now));
 assert(feedback::doseFlashes==0);
 requestConnection(false);assert(takeDetectorDisplayUpdate());assert(!connectionRequested());
 publish(sample,oldToken);assert(feedback::doseFlashes==0);assert(reading().link==Link::Off); // late BLE result cannot resurrect connection
 assert(!strcmp(detectorId(reading()),"RC-103-123456"));
 // A generic advertisement for a previously identified Zero must also disappear.
 strcpy(selected.serial,"RC-410-000999");scanForDetectors();assert(detectorDiscovery().count==2);
 strcpy(selected.serial,"RC-103-123456");
 const auto saved=Preferences::data;selected={};latest={};selectionLoaded=false;initializeDetector();
 assert(sameDevice(selectedDetector(),chosen));assert(!strcmp(detectorId(reading()),"RC-103-123456"));
 requestConnection(true);assert(reading().link==Link::Connecting);assert(sameDevice(selectedDetector(),chosen));
 Connection connection;connection.open(NimBLEAddress(selectedDetector().address,selectedDetector().addressType));
 assert(NimBLEClient::lastAddress.toString()==chosen.address&&NimBLEClient::lastAddress.type==1);
 auto generationA=generation.load();auto sampleA=reading();sampleA.link=Link::Connected;
 assert(connectDetector(found.devices[0]));publish(sampleA,generationA);
 assert(!strcmp(reading().address,found.devices[0].address));assert(!reading().serial[0]);
 auto invalid=chosen;memset(invalid.address,'x',sizeof(invalid.address));assert(!connectDetector(invalid));
 Preferences::data=saved;Preferences::data[0]^=1;selected={};latest={};selectionLoaded=false;initializeDetector();assert(!selected.address[0]);
 Preferences::data=saved;Preferences::data.pop_back();selectionLoaded=false;initializeDetector();assert(!selected.address[0]);
 ads.clear();for(int i=0;i<20;++i){char a[18];snprintf(a,sizeof(a),"ab:00:00:00:00:%02x",i);ads.push_back({"RadiaCode",{a,0},-100+i,false});}
 scanForDetectors();found=detectorDiscovery();assert(found.count==16&&found.truncated);
 assert(found.devices[0].rssi==-81&&found.devices[15].rssi==-96);
 // Address type remains part of identity even if textual MAC is identical.
 auto duplicate=found.devices[0];duplicate.addressType=1;DetectorDiscovery two;addDiscovered(two,found.devices[0]);addDiscovered(two,duplicate);assert(two.count==2);
 // Exercise the actual stream loop, including split BLE notifications and batch request bytes.
 assert(connectDetector(found.devices[0]));mockLink=true;
 response=[](const uint8_t*q,size_t n){
    assert(q[0]==n-4);std::vector<uint8_t> payload;
    if(q[4]==0x26 && q[8]==8){
       const char *serial="RC-410-000013";payload={1,0,0,0,13,0,0,0};
       payload.insert(payload.end(),serial,serial+13);
    }else if(q[4]==0x26){assert(q[8]==0 && q[9]==1);payload={1,0,0,0,0,0,0,0};}
    else if(q[4]==0x2a){
       const uint8_t expected[]={2,0,0,0,0x20,0x80,0,0,0x21,0x80,0,0};
       assert(n==20 && !memcmp(q+8,expected,12));payload={3,0,0,0,9,0,0,0,22,0,0,0};
       mockLink=false;
    }else assert(q[4]==7);
    std::vector<uint8_t> fr={uint8_t(4+payload.size()),0,0,0,q[4],q[5],0,q[7]};
    fr.insert(fr.end(),payload.begin(),payload.end());return fr;
 };
 Connection zero;assert(zero.open(NimBLEAddress(found.devices[0].address)));
 utcEpoch=1795809688U;auto live=reading();assert(stream(zero,live,generation.load()));assert(live.measuredAt==utcEpoch&&reading().measuredAt==utcEpoch);assert(isZeroSerial(live.serial));
 assert(reading().fresh(now) && live.cps==9 && live.doseRateUSvH>0.219f && live.doseRateUSvH<0.221f);
 using avatar::Stage;using avatar::Sensitivity;
 assert(avatarSensitivity()==Sensitivity::High);
 // The restored selection owns the first measurement before any screen has been drawn.
 auto peak=[](uint8_t id){return care::visit(id,care::Interaction::Browse).peakDoseRateUSvH;};
 assert(care::selectedId()==1 && std::fabs(peak(1)-.22f)<.00001f && peak(7)<0);
 assert(care::select(7));publish(live,generation.load());assert(peak(7)<0);
 assert(setAvatarSensitivity(Sensitivity::Low));assert(peak(7)<0);
 assert(setAvatarSensitivity(Sensitivity::High));assert(care::select(1));
 const float thresholds[][3]={{1,10,30},{.5f,5,20},{.15f,.30f,.60f},{.10f,.20f,.40f}};
 for(unsigned i=0;i<4;++i){
    const auto &profile=avatar::profiles[i];
    assert(profile.curious==thresholds[i][0] && profile.alert==thresholds[i][1] && profile.wideEyed==thresholds[i][2]);
 }
 for(const char *serial:{"RC-110-1","RC-102-1","RC-103-1","RC-103G-1","RC-999-110"}) {
   const auto range=avatar::modelRange(serial);
   const bool unknown=!strcmp(serial,"RC-999-110");
   assert(range==(unknown?0:!strcmp(serial,"RC-110-1")?400:1000));
   for(unsigned i=0;i<4;++i) {
      const auto mode=Sensitivity(i);const auto&profile=avatar::profiles[i];
      auto at=[&](float dose){return avatar::classify(dose,mode,serial);};
      assert(at(profile.curious-.001f)==Stage::Calm && at(profile.curious)==Stage::Curious);
      assert(at(profile.alert-.001f)==Stage::Curious && at(profile.alert)==Stage::Alert);
      assert(at(profile.wideEyed-.001f)==Stage::Alert && at(profile.wideEyed)==Stage::WideEyed);
      if(range){
         assert(at(range*.1f-.001f)==Stage::WideEyed && at(range*.1f)==Stage::Crouching);
         assert(at(range*.75f-.001f)==Stage::Crouching && at(range*.75f)==Stage::Covering);
      }else assert(at(1000)==Stage::WideEyed);
   }
 }
 assert(setAvatarSensitivity(Sensitivity::VeryHigh));
 assert(Preferences::profile==3);
 auto testToken=generation.load();
 auto feed=[&](float dose,unsigned advance=1000){
    now+=advance;live.link=Link::Connected;live.receivedAt=now;live.doseRateUSvH=dose;
    publish(live,testToken);return reading().visibleStage(now);
 };
 strcpy(live.serial,"RC-110-000123");
 auto &flashes=feedback::doseFlashes;
 assert(feed(.09f)==Stage::Calm&&feed(.000010f*10000.f)==Stage::Curious);
 assert(feed(.2f)==Stage::Alert&&flashes==0);
 assert(feed(.4f)==Stage::WideEyed&&flashes==1);
 assert(feed(40)==Stage::Crouching&&feed(300)==Stage::Covering&&flashes==1);
 assert(feed(.05f)==Stage::Covering);
 for(int i=0;i<6;i++){publish(live,testToken);assert(reading().avatarStage==Stage::Covering);}
 assert(feed(.39f)==Stage::Covering&&feed(.05f)==Stage::Alert);
 assert(feed(.05f)==Stage::Alert&&feed(.05f)==Stage::Calm);
 assert(feed(301)==Stage::Covering&&flashes==2);
 assert(reading().visibleStage(now+4001)==Stage::Sleeping);
 assert(feed(.05f,5000)==Stage::Covering);
 assert(feed(.05f)==Stage::Covering&&feed(.05f)==Stage::Calm);
 assert(feed(.40f)==Stage::WideEyed&&flashes==3);
 assert(setAvatarSensitivity(Sensitivity::Low)&&reading().avatarStage==Stage::Calm);
 assert(setAvatarSensitivity(Sensitivity::VeryHigh)&&reading().avatarStage==Stage::WideEyed&&flashes==3);
 Preferences::writable=false;assert(!setAvatarSensitivity(Sensitivity::Medium)&&avatarSensitivity()==Sensitivity::VeryHigh);
 Preferences::writable=true;selectionLoaded=false;initializeDetector();assert(avatarSensitivity()==Sensitivity::VeryHigh);
 Preferences::profile=49;selectionLoaded=false;initializeDetector();assert(avatarSensitivity()==Sensitivity::High);
 strcpy(live.serial,"RC-103G-000123");assert(feed(40)==Stage::WideEyed);
 assert(feed(750)==Stage::Covering);
 strcpy(live.serial,"RC-102-000124");assert(feed(.05f)==Stage::Calm);
 assert(setAvatarSensitivity(Sensitivity::Low));
 assert(feed(1)==Stage::Curious);assert(feed(10)==Stage::Alert);assert(feed(30)==Stage::WideEyed);
 now+=4001;assert(reading().visibleStage(now)==Stage::Sleeping);
 assert(setAvatarSensitivity(Sensitivity::Medium));assert(feed(5)==Stage::Alert);
 assert(peak(1)==750.f && care::select(7));
 publish(live,testToken);assert(peak(7)<0);
 auto late=live;late.doseRateUSvH=900;late.receivedAt=now-4500;
 publish(late,testToken);assert(peak(7)<0);
 late.receivedAt=now;publish(late,testToken-1);assert(peak(7)<0);
 late.link=Link::Retry;publish(late,testToken);assert(peak(7)<0);
 feed(0);assert(peak(7)==0);feed(.125f);feed(.09f);assert(peak(7)==.125f && peak(1)==750.f);
 assert(care::select(1));feed(.13f);assert(peak(1)==750.f && peak(7)==.125f);
 // Run a 103 stream end-to-end: a buffered historical value and two fresh notifications.
 assert(care::select(8));assert(peak(8)<0);assert(connectDetector(found.devices[0]));
 static unsigned polls=0;mockLink=true;
 response=[](const uint8_t*q,size_t){
    std::vector<uint8_t> payload;
    if(q[4]==0x26 && q[8]==8){
       constexpr char id[]="RC-103-000456";
       payload={1,0,0,0,sizeof(id)-1,0,0,0};payload.insert(payload.end(),id,id+sizeof(id)-1);
    }else if(q[4]==0x26){
       assert(q[8]==0 && q[9]==1 && polls<3);constexpr float dose[]={850.f,2.48f,.12f};
       float cps=12.5f,rawDose=dose[polls]/10000.0f;payload={1,0,0,0,22,0,0,0};
       const auto offset=payload.size();payload.resize(offset+22);
       payload[offset]=uint8_t(polls);payload[offset+3]=uint8_t(polls+1);
       memcpy(payload.data()+offset+7,&cps,4);memcpy(payload.data()+offset+11,&rawDose,4);
       if(++polls==3)mockLink=false;
    }else assert(q[4]==7);
    std::vector<uint8_t> fr={uint8_t(4+payload.size()),0,0,0,q[4],q[5],0,q[7]};
    fr.insert(fr.end(),payload.begin(),payload.end());return fr;
 };
 Connection counter103;assert(counter103.open(NimBLEAddress(found.devices[0].address)));
 auto sample103=reading();assert(stream(counter103,sample103,generation.load()));
 assert(polls==3 && std::fabs(peak(8)-2.48f)<.00001f && std::fabs(reading().doseRateUSvH-.12f)<.00001f);
 assert(peak(1)==750 && peak(7)==.125f);
 auto label=[](double cps,CountUnit u){char t[40];formatCountRate(t,sizeof(t),cps,u);return std::string(t);};
 assert(label(0,CountUnit::CPM)=="0 CPM" && label(8.5,CountUnit::CPS)=="8.5 CPS");
 assert(label(999,CountUnit::CPS)=="999 CPS" && label(1000,CountUnit::CPS)=="1 kCPS");
 assert(label(16.65,CountUnit::CPM)=="999 CPM" && label(1000.0/60,CountUnit::CPM)=="1 kCPM");
 assert(label(float(1000./60.),CountUnit::CPM)=="1 kCPM" && label(float(1e6/60.),CountUnit::CPM)=="1 MCPM");
 assert(label(250,CountUnit::CPS)=="250 CPS" && label(250,CountUnit::CPM)=="15 kCPM");
 assert(label(1250,CountUnit::CPS)=="1.25 kCPS" && label(1e6,CountUnit::CPS)=="1 MCPS");
 assert(label(25000,CountUnit::CPM)=="1.5 MCPM" && label(-1,CountUnit::CPM)=="-- CPM");
 assert(label(NAN,CountUnit::CPS)=="-- CPS");
 std::cout<<"r20 BLE peak attribution: restored active character, distinct fresh samples, duplicate frames, stale or canceled data, valid zero and switching passed\n";
 std::cout<<"Sensitivity: dose thresholds, models, real BLE sample history, flash rearm, NVS reload, precision and count units passed\n";
 auto verified=sampleFor(chosen,Link::Connected);
 requestConnection(false);assert(connectDetector(chosen));
 const auto freshToken=generation.load();
 auto measure=[&](float value){verified.doseRateUSvH=value;verified.receivedAt=++now;publish(verified,freshToken);};
 publish(verified,freshToken);
 for (unsigned i=0;i<4;++i) {
    const auto before=feedback::doseFlashes;
    assert(setAvatarSensitivity(Sensitivity(i)));
    measure(0);measure(0);measure(0);
    measure(thresholds[i][0]);measure(thresholds[i][1]);measure(thresholds[i][2]-.001f);
    assert(feedback::doseFlashes==before);
    measure(thresholds[i][2]);
    assert(feedback::doseFlashes==before+1);
    publish(verified,freshToken);measure(thresholds[i][2]+.03f);measure(0);measure(0);
    assert(feedback::doseFlashes==before+1);
    measure(0);assert(reading().avatarStage<Stage::WideEyed);
 }
 const auto baseline=feedback::doseFlashes;
 auto retry=verified;retry.link=Link::Retry;retry.receivedAt=0;publish(retry,freshToken);
 measure(.12f);assert(feedback::doseFlashes==baseline);
 publish(retry,freshToken);measure(.45f);
 assert(feedback::doseFlashes==baseline+1);
 now+=4001;assert(!reading().fresh(now));measure(.50f);
 assert(feedback::doseFlashes==baseline+1);
 publish(retry,freshToken);measure(.45f);
 assert(feedback::doseFlashes==baseline+2);
 requestConnection(false);assert(!connectionRequested());
 publish(verified,freshToken);assert(feedback::doseFlashes==baseline+2);
 std::cout<<"r29 BLE dose flashes: all four profile crossings, quiet ordinary connections, first high reading, rearm after three lower samples, stale and canceled alerts passed\n";
 std::cout<<"Detector: discovery, dedup, selection, serial, NVS restore/corruption, stale/canceled replies, refresh and pinned address passed\n";
}
''')
 subprocess.run(['g++','-std=c++17','-fsanitize=address,undefined','-fno-omit-frame-pointer','-g','-I'+str(p),'-I'+str(p/'radiacode'),str(p/'check.cpp'),str(p/'Protocol.cpp'),str(p/'CharacterCare.cpp'),'-o',str(p/'check')],check=True)
 subprocess.run([str(p/'check')],check=True,env={**os.environ,'ASAN_OPTIONS':'detect_leaks=0'})
