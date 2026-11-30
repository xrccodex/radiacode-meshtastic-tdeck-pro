from pathlib import Path
import os, subprocess, tempfile
from ui_r3_fixture import prepare_r3
root=Path(__file__).resolve().parents[1]/'meshtastic-radiacode/src'
with tempfile.TemporaryDirectory() as folder:
 p=Path(folder);write=prepare_r3(p,root)
 write('check.cpp',r'''
#include "radiacode/App.h"
#include "radiacode/CharacterCare.h"
#include "radiacode/Feedback.h"
#include "radiacode/MeshBroadcast.h"
#include "radiacode/Storage.h"
#include "VirtualKeyboard.h"
#include "TouchUI.h"
#include "FieldSprites.h"
#include "Screen.h"
#include "GPSStatus.h"
#include "PowerStatus.h"
#include "MessageStore.h"
#include "draw/NotificationRenderer.h"
#include <cassert>
#include "Preferences.h"
#include <algorithm>
#include <iostream>
using namespace radiacode;using namespace graphics;
void NotificationRenderer::resetBanner(){}
int main(int argc,char **argv){
 OLEDDisplay d;gps.connected=gps.lock=true;track.cardReady=true;
 strcpy(current.serial,"RC-103-123456");strcpy(current.address,"aa:bb:cc:dd:ee:ff");strcpy(chosen.address,current.address);
 auto has=[&](const char*s){return std::find(d.labels.begin(),d.labels.end(),s)!=d.labels.end();};
 auto contains=[&](const char*s){return std::any_of(d.labels.begin(),d.labels.end(),[&](const auto& v){return v.find(s)!=std::string::npos;});};
 auto home=[&](){d.labels.clear();d.expression=nullptr;TouchUI::drawLauncher(&d,nullptr,0,0);TouchUI::drawSystemBar(&d);};
 auto tapHome=[&](int x,int y){TouchUI::handleLauncher(&d,{"touchscreen1",INPUT_BROKER_USER_PRESS,0,x,y});};
 auto render=[&](){d.labels.clear();drawApp(&d,nullptr,0,0);TouchUI::drawSystemBar(&d);meshFramePresented();};
 auto key=[&](char k){handleInput(&d,{"keyboard",INPUT_BROKER_ANYKEY,k});render();};
 auto tap=[&](int x,int y){handleInput(&d,{"touchscreen1",INPUT_BROKER_USER_PRESS,0,x,y});render();};
 const char* names[]={"Shoebill","Boston Terrier","Raccoon","Scout Robot","Doom Guy","Alien","Gecko","Bat"};
 if(argc==3){
     Preferences::legacy=std::atoi(argv[2]);TouchUI::showPet();home();
     assert(has(names[Preferences::legacy>=1 && Preferences::legacy<=3?Preferences::legacy+3:0]));return 0;
 }
 if(argc==2){
     Preferences::pet=std::atoi(argv[1]);TouchUI::showPet();home();
     const auto id=Preferences::pet;
     assert(has(names[id<=3?id:id>=5 && id<=8?id-1:0]));return 0;
 }
 TouchUI::showLiveHome();home();assert(has("Home")&&has("Apps")&&has("Field Companion")&&!has("Character")&&!has("Send")&&!has("Record track"));
 for(const char* code:{"101","102","103","103G","110"}){
    snprintf(current.serial,sizeof(current.serial),"RC-%s-001103",code);home();
    assert(has((std::string("Radiacode ")+code).c_str())&&!contains("RC-")&&!has("Pat"));
 }
 strcpy(current.serial,"RC-110");home();assert(has("Radiacode 110"));
 strcpy(current.serial,"RC-ZERO-000123");home();assert(has("Radiacode Zero"));
 current.serial[0]=0;strcpy(current.name,"RadiaCode-001103");home();assert(has("Radiacode")&&!contains("001103")&&!has("Radiacode 110"));
 strcpy(current.serial,"RC-103-123456");home();
 assert(has("GPS Track")&&has("BAT 78%")&&has("Unread: 3"));
 tapHome(40,118);home();assert(screen->opened==TouchUI::Pet&&TouchUI::portraitOpen()&&has("-- CPS")&&has("-- CPM"));
 TouchUI::handleLauncher(&d,{"keyboard",INPUT_BROKER_BACK});home();
 tapHome(180,120);render();assert(screen->opened==TouchUI::Radiacode&&has("Send to mesh")&&has("-- µSv/h")&&!contains("CPS")&&has("< Home"));tap(195,55);
 TouchUI::showPet();home();assert(has("Shoebill")&&has("-- CPS")&&has("-- CPM")&&has("-- µSv/h"));
 current.link=Link::Connected;current.receivedAt=now;current.cps=12.5f;current.doseRateUSvH=.10f;
 home();assert(has("12.5 CPS")&&has("750 CPM")&&has("0.100 µSv/h"));
 assert(d.lastBitmap==fieldArt::shoebillPortrait[0]);
 auto face=[&](float rate, unsigned stage){current.doseRateUSvH=rate;home();assert(d.lastBitmap==fieldArt::shoebillPortrait[stage]);};
 face(.15f,1);face(.30f,2);face(.60f,3);
 assert(TouchUI::takeStatusDisplayUpdate()&&TouchUI::refreshDelayMs()==200);
 now+=1800;assert(TouchUI::refreshDelayMs()==15000);
 face(100.f,4);assert(TouchUI::takeStatusDisplayUpdate()&&TouchUI::refreshDelayMs()==200);
 current.cps=25000.f;home();assert(has("25 kCPS")&&has("1.5 MCPM"));
 TouchUI::showLiveHome();home();assert(!contains("CPS")&&!contains("CPM")&&has("100.000")&&has("µSv/h"));
 tapHome(175,124);render();assert(has("Send to mesh")&&has("100.000 µSv/h")&&!contains("CPS")&&!contains("CPM"));
 const auto remembered=current;current={};
 TouchUI::showLiveHome();home();assert(has("--")&&has("µSv/h")&&!contains("CPS")&&!contains("CPM")&&has("Send to mesh >"));
 tapHome(170,120);render();assert(has("Send to mesh")&&has("-- µSv/h")&&has("Waiting for a live reading"));
 TouchUI::showLiveHome();tapHome(170,185);render();assert(has("Send to mesh")&&!has("Devices"));tap(195,55);
 current=remembered;
 TouchUI::showPet();
 now+=4001;home();assert(d.lastBitmap==fieldArt::shoebillPortrait[6]&&has("-- µSv/h"));
 auto pick=[&](){
     if(!TouchUI::portraitOpen())TouchUI::showPet();
     tapHome(200,60);assert(screen->opened==TouchUI::CharacterSettings);
     render();assert(has("Choose character"));
     tap(90,108);
     assert(has("Choose character")&&has("Shoebill")&&(has("Boston Terrier")||(has("Boston")&&has("Terrier")))&&has("Raccoon")&&(has("Scout Robot")||(has("Scout")&&has("Robot")))&&(has("Doom Guy")||(has("Doom")&&has("Guy")))&&has("Alien")&&has("Gecko")&&has("Bat")&&!has("Snail"));
 };
 // Successful selections from both entry points must switch to the actual live Home.
 pick();tap(181,108);home();
 assert(screen->opened==99&&!TouchUI::portraitOpen()&&has("GPS Track")&&has("Boston Terrier")&&Preferences::pet==1);
 assert(d.lastBitmap==fieldArt::terrierHome[0]);
 TouchUI::showApps();screen->openTouchApp(TouchUI::CharacterSettings);key('1');tap(54,159);home();
 assert(screen->opened==99&&!TouchUI::portraitOpen()&&has("GPS Track")&&has("Raccoon")&&Preferences::pet==2);
 pick();key('4');home();assert(has("Scout Robot")&&has("GPS Track")&&Preferences::pet==3);
 const uint8_t (*portraits[])[1512]={fieldArt::shoebillPortrait,fieldArt::terrierPortrait,fieldArt::raccoonPortrait,fieldArt::robotPortrait,fieldArt::marinePortrait,fieldArt::alienPortrait,fieldArt::geckoPortrait,fieldArt::batPortrait};
 const uint8_t* standing[]={fieldArt::shoebillHome[0],fieldArt::terrierHome[0],fieldArt::raccoonHome[0],fieldArt::robotHome[0],fieldArt::marineHome[0],fieldArt::alienHome[0],fieldArt::geckoHome[0],fieldArt::batHome[0]};
 for(int i=0;i<8;++i){
     pick();key(char('1'+i));home();assert(has(names[i])&&has("GPS Track")&&!TouchUI::portraitOpen());
     TouchUI::showPet();current.receivedAt=now;
     const float rates[]={.05f,.15f,.30f,.60f,100.f,750.f};
     for(int j=0;j<6;++j){current.doseRateUSvH=rates[j];home();assert(d.lastBitmap==portraits[i][j]);}
     assert(!has("Pat"));const uint8_t savedId=i<4?i:i+1;
     auto pats=[&](){return care::visit(savedId,care::Interaction::Browse).pats;};auto prior=pats();
     tapHome(207,140);tapHome(120,190);home();assert(pats()==prior&&d.lastBitmap==portraits[i][5]);
     tapHome(120,127);home();assert(pats()==prior+1&&d.lastBitmap==portraits[i][7]&&has("750.000 µSv/h"));
     for(int j=0;j<7;++j)assert(memcmp(portraits[i][7],portraits[i][j],1512)!=0);
     TouchUI::takeStatusDisplayUpdate();
     now+=3200;current.receivedAt=now;current.doseRateUSvH=.3f;home();assert(d.lastBitmap==portraits[i][7]&&has("0.300 µSv/h")&&has("Alert"));
     TouchUI::handleLauncher(&d,{"keyboard",INPUT_BROKER_ANYKEY,' '});now+=3999;home();assert(d.lastBitmap==portraits[i][7]);
     now++;current.receivedAt=now;assert(TouchUI::takeStatusDisplayUpdate()&&TouchUI::refreshDelayMs()==200);
     home();assert(d.lastBitmap==portraits[i][2]);current.doseRateUSvH=750.f;
     tapHome(120,130);
     TouchUI::showLiveHome();home();assert(d.lastBitmap==standing[i] && d.expression);
     assert(!has("Pat"));
     auto alertFace=d.expression;current.doseRateUSvH=.15f;home();assert(d.expression && d.expression!=alertFace);
     current.doseRateUSvH=.05f;home();assert(d.lastBitmap==standing[i] && !d.expression);
     now+=4001;home();assert(d.lastBitmap==standing[i] && d.expression);
     TouchUI::showPet();now+=4001;home();assert(d.lastBitmap==portraits[i][6]);
     tapHome(120,130);home();assert(d.lastBitmap==portraits[i][7]&&has("-- µSv/h"));
     TouchUI::showPet();home();assert(d.lastBitmap==portraits[i][6]);
 }
 pick();Preferences::writable=false;tap(181,108);assert(has("Save failed")&&Preferences::pet==8);
 tap(200,60);assert(has("Selected: Bat"));home();assert(has("Bat")&&d.lastBitmap==fieldArt::batPortrait[6]);Preferences::writable=true;
 TouchUI::handleLauncher(&d,{"keyboard",INPUT_BROKER_BACK});home();assert(has("GPS Track"));
 track.state=TrackState::Recording;track.startedAt=now;track.gps=GpsState::Fix;
 track.moving=false;home();assert(has("REC 00:00")&&d.lastBitmap==fieldArt::batHome[0]);
 track.moving=true;now+=2000;assert(TouchUI::refreshDelayMs()==900);TouchUI::takeStatusDisplayUpdate();home();
 auto firstStep=d.lastBitmap;assert(firstStep==fieldArt::batSteps[0]||firstStep==fieldArt::batSteps[1]);
 now+=1900;TouchUI::takeStatusDisplayUpdate();home();assert(d.lastBitmap!=firstStep&&has("REC 00:03"));
 track.gps=GpsState::Searching;home();assert(has("Waiting for GPS")&&d.lastBitmap==fieldArt::batHome[0]);
 screen->launcher=false;screen->detectorPage=true;track.gps=GpsState::Fix;
 selectTrackTab(true);render();assert(TouchUI::refreshDelayMs()==900);
 assert(d.lastBitmap==fieldArt::batSteps[0]||d.lastBitmap==fieldArt::batSteps[1]);
 track.moving=false;render();assert(d.lastBitmap==fieldArt::batHome[0]);
 track.moving=true;openApp();now+=2000;assert(TouchUI::refreshDelayMs()==15000);
 screen->launcher=true;screen->detectorPage=false;
 track.state=TrackState::Idle;track.moving=false;current.link=Link::Off;
 tapHome(72,232);assert(screen->opened==TouchUI::Track&&recordings==0); // a shortcut never starts a track
 tapHome(168,242);assert(screen->opened==TouchUI::Chats);
 tapHome(180,280);home();assert(!has("GPS Track"));
 int apps[]={TouchUI::Radiacode,TouchUI::CharacterSettings,TouchUI::Chats,TouchUI::Nodes,TouchUI::Gps,TouchUI::Storage,TouchUI::Settings,TouchUI::Radio,TouchUI::System,TouchUI::Clock,TouchUI::Wifi,TouchUI::Status};
 for(int i=0;i<12;++i){auto r=TouchUI::tile(240,i);tapHome(r.x+2,r.y+2);assert(screen->opened==apps[i]);if(i==1){render();assert(has("Choose character")&&has("Selected: Bat"));}}
 TouchUI::showStorage();home();assert(storage::checks==1);tapHome(180,280);home();assert(has("ERASE ALL")&&storage::formats==0);
 TouchUI::handleLauncher(&d,{"keyboard",INPUT_BROKER_ANYKEY,'f'});assert(storage::formats==0); // repeated F cannot erase
 TouchUI::handleLauncher(&d,{"keyboard",INPUT_BROKER_SELECT});assert(storage::formats==1);
 openApp();render();assert(has("Send to mesh")&&has("GPS Track")&&has("Settings")&&has("Devices"));
 assert(!has("Listen")&&!has("Test sound"));key('4');assert(has("Devices")&&has("GPS Track")&&!has("Search"));

 for(const char *removed:{"Spectrum","Background","Isotopes","Analysis","Data","Live"})assert(!has(removed));
 for(int i=0;i<3;++i){openApp();render();tap(100,110+i*54);assert(has("BAT 78%")&&has("Home")&&has("Apps"));assert(has("ID: RC-103-123456")==bool(i));}
 openApp();render();tap(192,55);assert(has("Scan")&&has("Connect"));tap(185,86);assert(requested&&has("Disconnect"));
 tap(185,86);assert(!requested&&has("Connect"));tap(120,244);assert(discovery.scanning);
 discovery.scanning=false;discovery.count=1;strcpy(discovery.devices[0].address,"aa:bb:cc:dd:ee:01");strcpy(discovery.devices[0].name,"RadiaCode-1");
 render();tap(80,120);assert(connections==1&&current.link==Link::Connecting&&has("Devices")&&has("Disconnect"));
 current.link=Link::Connected;current.receivedAt=now;current.doseRateUSvH=.125f;
 tap(190,56);tap(60,111);
 assert(has("Send to mesh")&&has("Send")&&has("Mesh channel")&&has("Auto-send")&&has("Off")&&has("Radiacode"));
 assert(has("0.125 µSv/h")&&has("34.67498, 33.04201")&&has("2027-01-15 08:00:00 UTC")&&has("Ready to send")&&previewGps);
 for(const char* removed:{"Connect","Disconnect","Devices","Select detector","CPS","CPM"})assert(!contains(removed));
 const int scansBefore=scans;key('d');assert(scansBefore==scans&&has("Send to mesh")&&requested);
 tap(75,184);assert(channelsChanged==1&&has("Field"));key('c');assert(channelsChanged==2&&has("Radiacode"));
 tap(180,184);assert(has("5 min"));key('a');assert(has("15 min"));key('a');assert(has("30 min"));key('a');assert(has("Off"));
 render();const auto shownTime=testUtc;
 current.doseRateUSvH=5.5;fixLat=-346749800;++testUtc;
 d.labels.clear();drawApp(&d,nullptr,0,0);assert(has("5.500 µSv/h")); // Next framebuffer has not reached the panel.
 tap(120,222);assert(sent==1&&lastSent.doseRateUSvH==.125f&&lastSent.measuredAt==shownTime&&lastSent.latitudeE7==346749800);
 key('s');assert(sent==2&&lastSent.doseRateUSvH==5.5&&lastSent.measuredAt==testUtc&&lastSent.latitudeE7==-346749800);
 fixReady=false;render();key('s');assert(sent==2&&has("Waiting for GPS"));
 fixReady=true;testUtc=0;render();key('s');assert(sent==2&&has("Waiting for UTC time"));
 testUtc=shownTime;fixLat=346749800;
 for(int charge:{-1,0,83,100}){current.charge=charge;render();assert(!contains("battery")&&!has("Pat")&&has("BAT 78%"));}
 tap(195,55);assert(!previewGps&&has("GPS Track")&&has("Settings"));
 openApp();render();tap(90,164);assert(has("Start recording"));tap(80,240);assert(recordings==1&&has("Stop and save"));
 const int beforeScan=scans;key('d');
 assert(scans==beforeScan&&has("GPS Track")&&has("Stop and save")&&!has("Scan")&&contains("Stop track"));
 track.state=TrackState::Idle;
 openApp();render();tap(160,227);assert(!has("Character")&&!has("Keyboard light")&&!has("System")&&!contains("E-ink refresh"));
 assert(!has("Mesh channel")&&!has("Auto-send")&&has("Connect at boot: OFF"));
 key('a');key('f');key('1');assert(has("Reconnect: ON")&&!has("Choose character"));
 tap(70,106);assert(!reconnect);tap(70,142);assert(startup);
 assert(TouchUI::backgroundRefreshSeconds()==15);
 openCharacterSettings();render();assert(has("< Apps")&&has("Selected: Bat"));tap(90,244);
 assert(has("Keyboard light") && has("Light: Min") && has("Dose flash: On") && has("Test light"));
 assert(!contains("Vibro") && !contains("Red LED") && !contains("beep"));
 tap(100,100);assert(has("Light: Max")&&has("Dose flash: On"));
 tap(100,168);assert(has("Dose flash: Off"));key('5');assert(has("Dose flash: On"));
 feedback::saveDose=false;key('5');assert(has("Setting not saved")&&has("Dose flash: On"));feedback::saveDose=true;
 tap(100,225);assert(has("Light test: two slow flashes")&&feedback::tests==1);
 key('4');assert(feedback::tests==2);key('1');key('3');assert(feedback::tests==2 && has("Light: Max"));
 feedback::available=false;key('4');assert(has("Keyboard light unavailable"));feedback::available=true;
 tap(192,55);assert(has("Keyboard light") && has("Sensitivity: High") && has("Selected: Bat") && !has("Pat"));
 key('4');key('5');assert(has("Selected: Bat") && feedback::lightLevel()==feedback::Level::Max);
 key('3');assert(has("Light: Max") && has("Dose flash: On"));
 key('2');assert(has("Light: Off") && has("Dose flash: On"));
 tap(193,55);assert(!contains("flashes"));key('5');assert(feedback::lightLevel()==feedback::Level::Off);
 tap(100,225);assert(has("Light: Off") && has("Dose flash: On"));tap(193,55);
 tap(100,170);assert(has("Sensitivity")&&has("0.10 / 0.20 / 0.40")&&has("Very High"));
 assert(has("1.00 / 10.00 / 30.00")&&has("0.50 / 5.00 / 20.00"));
 tap(80,210);assert(avatarSensitivity()==avatar::Sensitivity::VeryHigh);
 key('1');assert(avatarSensitivity()==avatar::Sensitivity::Low);
 Preferences::writable=false;tap(50,142);assert(has("Setting not saved")&&avatarSensitivity()==avatar::Sensitivity::Low);
 Preferences::writable=true;tap(192,55);assert(has("Sensitivity: Low"));tap(192,55);home();assert(has("Messages"));
 TouchUI::showPet();tapHome(200,60);render();assert(has("< Back"));tap(192,55);home();assert(has("Bat"));
 openCharacterSettings();render();key('a');assert(has("Low")&&has("High"));key('3');tap(192,55);assert(has("Sensitivity: High"));
 openApp();key('3');Preferences::writable=false;tap(105,175);assert(!contains("refresh")&&!has("System"));
 assert(TouchUI::backgroundRefreshSeconds()==15);
 now=4000;assert(TouchUI::refreshDelayMs()==15000);
 TouchUI::requestPromptRefresh();assert(TouchUI::refreshDelayMs()==200);
 now+=2000;assert(TouchUI::refreshDelayMs()==15000);
 VirtualKeyboard keyboard;std::string sent;keyboard.setCallback([&](const std::string&s){sent=s;});keyboard.draw(&d,0,0);
 keyboard.type('a');keyboard.type('b');keyboard.type('\b');assert(keyboard.getInputText()=="a");
 keyboard.touch(120,285);keyboard.type('z');keyboard.touch(220,285);assert(sent=="a z");
 power.percent=42;power.charging=true;d.labels.clear();TouchUI::drawSystemBar(&d);assert(has("BAT +42%"));
 auto checkBar=[&](const char *battery,const char *msgs){
    assert(TouchUI::takeSystemBarUpdate());assert(!TouchUI::takeSystemBarUpdate());
    d.labels.clear();TouchUI::drawSystemBar(&d);assert(has(battery)&&has(msgs));
 };
 checkBar("BAT +42%","Unread: 3");
 messageStore.count=65535;power.percent=100;checkBar("BAT +100%","Unread: 65535");
 power.percent=0;power.charging=false;checkBar("BAT 0%","Unread: 65535");
 power.battery=false;messageStore.count=0;checkBar("BAT --%","Unread: 0");
 power.battery=true;power.percent=101;d.labels.clear();TouchUI::drawSystemBar(&d);assert(has("BAT --%"));
 powerStatus=nullptr;d.labels.clear();TouchUI::drawSystemBar(&d);assert(has("BAT --%"));
 strcpy(current.serial,"RC-410-123456");TouchUI::showLiveHome();home();assert(has("Radiacode Zero")||has("Zero"));
 openDevicePicker();discovery.scanning=false;discovery.count=4;
 for(int i=0;i<4;i++){snprintf(discovery.devices[i].address,18,"aa:00:00:00:00:%02d",i);strcpy(discovery.devices[i].name,"RadiaCode-103G-004105");discovery.devices[i].serial[0]=0;discovery.devices[i].rssi=-59-i;}
 strcpy(discovery.devices[0].serial,"WWWWWWWWWWWWWWWWWWWWWWWWWWWWWWW");
 render();assert(has("aa:00:00:00:00:00")&&has("aa:00:00:00:00:01")&&has("103G-004105")&&has("-59 dBm")&&has("-60 dBm")&&!has("Zero | RC-410-123456"));
 handleInput(&d,{"keyboard",INPUT_BROKER_RIGHT});render();assert(has("aa:00:00:00:00:02")&&has("aa:00:00:00:00:03"));
 handleInput(&d,{"keyboard",INPUT_BROKER_ANYKEY,'2'});assert(!strcmp(current.address,"aa:00:00:00:00:03"));
 // Character settings and the picker must have no link or shortcut to the stats page.
 Preferences::writable=true;screen->launcher=true;screen->detectorPage=false;
 track.state=TrackState::Recording;track.points=41;
 auto expectSettings=[&](){
    assert(has("Character")&&has("Choose character")&&has("Sensitivity: High")&&has("Keyboard light"));
    assert(!has("Friends")&&!has("Field Companion")&&!has("Character stats")&&!has("Track distance"));
 };
 openCharacterSettings();render();expectSettings();
 tap(118,59);key('i');key('I');expectSettings();
 tap(90,108);key('i');assert(has("Choose character")&&has("Bat")&&!has("Friends")&&!has("Character stats"));
 auto stats=[&](uint8_t id){return care::visit(id,care::Interaction::Browse);};
 auto profile=[&](unsigned index){
    assert(screen->opened==TouchUI::CharacterStats&&has("Character stats")&&has(names[index]));
    assert(has("Peak dose rate")&&has("Track distance")&&has("Days together")&&has("Pats"));
    assert(!has("<")&&!has(">")&&!has("Friends")&&!has("Choose character"));
    for(unsigned i=0;i<8;++i)if (i!=index)assert(!has(names[i]));
 };
 for(unsigned i=0;i<8;++i){
    if(i){openCharacterSettings();render();key('1');}
    key('1'+i);home();assert(has(names[i])&&has("GPS Track")&&!contains("CPS")&&!contains("CPM"));
    tapHome(54,117);home();assert(TouchUI::portraitOpen()&&has(names[i]));
    const uint8_t id=Preferences::pet;const auto pats=stats(id).pats;
    tapHome(137,60);render();profile(i);
    tap(213,91);tap(26,91);
    handleInput(&d,{"keyboard",INPUT_BROKER_LEFT});handleInput(&d,{"keyboard",INPUT_BROKER_RIGHT});
    key('1');key('i');render();profile(i);assert(Preferences::pet==id&&stats(id).pats==pats);
    key('R');assert(has("Reset progress?")&&has(names[i]));key(27);profile(i);
    tap(190,55);home();assert(TouchUI::portraitOpen()&&has(names[i]));
 }
 // The keyboard equivalent of the portrait heart opens the same active profile.
 care::recordDoseRate(7,4.375f);assert(care::saveDistance({7,0},100,160.5));const auto gecko=stats(7);
 care::recordDoseRate(8,12.345f);assert(care::saveDistance({8,0},101,512.25));const auto bat=stats(8);
 TouchUI::handleLauncher(&d,{"keyboard",INPUT_BROKER_ANYKEY,'F'});render();profile(7);
 assert(has("12.345 µSv/h")&&has("0.512 km")&&has("Loves moonlit flights")&&has("BAT --%"));
 tap(216,248);assert(has("Reset progress?")&&has("Bat")&&has("Reset")&&has("Cancel"));
 tap(216,248);key('r');assert(has("Reset progress?")&&stats(8).pats==bat.pats);
 key('N');profile(7);key('R');key('\r');assert(has("0.512 km"));
 key('r');tap(53,213);assert(has("Bat")&&has("12.345 µSv/h"));
 key('r');Preferences::writable=false;tap(182,213);assert(has("Reset failed. Try again"));
 assert(stats(8).trackMetres==512.25);
 Preferences::writable=true;key('Y');profile(7);assert(has("0.000 km")&&has("-- µSv/h"));
 const auto cleared=stats(8);
 assert(!cleared.days&&!cleared.pats&&!cleared.trackMetres&&cleared.peakDoseRateUSvH<0);
 assert(stats(7).pats==gecko.pats&&stats(7).days==gecko.days&&stats(7).trackMetres==gecko.trackMetres&&stats(7).peakDoseRateUSvH==gecko.peakDoseRateUSvH);
 tap(110,246);profile(7);
 handleInput(&d,{"keyboard",INPUT_BROKER_BACK});home();assert(TouchUI::portraitOpen()&&has("Bat"));
 tapHome(200,60);render();assert(has("< Back"));tap(118,59);key('i');expectSettings();
 tap(190,55);home();assert(TouchUI::portraitOpen()&&has("Bat"));
 assert(track.state==TrackState::Recording&&track.points==41&&Preferences::pet==8);
 std::cout<<"r22 profile: all eight hearts and keyboard, single profile, inert old navigation, scoped reset and return to portrait passed\n";
 std::cout<<"r23 home: dose only, send page, portrait count rates, actual frame snapshot, UTC, channel and intervals, no duplicate settings, GPS and Devices controls passed\n";
 std::cout<<"r18: eight portrait smiles, touch and space, retrigger/expiry, offline or changing readings, full home model names, detector battery hidden, scoped controls and sole alert setting passed\n";
 std::cout<<"r29 UI: keyboard light, touch and key shortcuts, save failure, dose toggle, independent Light and removed motor and modem controls passed\n";
 std::cout<<"R3 UI: Home/Apps, mesh reporting, Track, Settings and Devices, status/battery, shortcuts, device picker, command feedback, SD confirm and backspace passed\n";
}
''')
 subprocess.run(['g++','-std=c++17','-fsanitize=address,undefined','-fno-omit-frame-pointer','-g','-I'+str(p),'-include',str(p/'configuration.h'),'-include',str(p/'detector_stubs.h'),str(p/'check.cpp'),str(p/'TouchUI.cpp'),str(p/'VirtualKeyboard.cpp'),str(p/'radiacode/App.cpp'),str(p/'radiacode/CharacterCare.cpp'),str(p/'radiacode/rctrk.cpp'),'-o',str(p/'check')],check=True)
 subprocess.run([str(p/'check')],check=True,env={**os.environ,'ASAN_OPTIONS':'detect_leaks=0'})

 for initial in ("0","1","2","3","4","5","6","7","8","17"):
  subprocess.run([str(p/"check"),initial],check=True,env={**os.environ,"ASAN_OPTIONS":"detect_leaks=0"})
 for old in range(5):
  subprocess.run([str(p/"check"),"legacy",str(old)],check=True,env={**os.environ,"ASAN_OPTIONS":"detect_leaks=0"})
 print("Character settings and picker: touch, keyboard, saved boot values, corrupt setting, failed save, home sprites and all 56 portrait states passed")
