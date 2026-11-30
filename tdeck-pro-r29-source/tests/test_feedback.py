"""Drive the actual output scheduler with a fake clock, GPIO and NVS."""
from pathlib import Path
import subprocess
import tempfile

radio=Path(__file__).resolve().parents[1]/'meshtastic-radiacode/src/radiacode'
with tempfile.TemporaryDirectory() as tmp:
    p=Path(tmp)
    (p/'configuration.h').write_text('#pragma once\n#define T_DECK_PRO\n')
    (p/'Arduino.h').write_text(r'''
#pragma once
#include <cstdint>
#include <cassert>
#define KB_BL_PIN 42
#define LOW 0
#define LOG_ERROR(...) ((void)0)
#define OUTPUT 1
#define portMUX_INITIALIZER_UNLOCKED 0
#define portENTER_CRITICAL(x) ((void)(x))
#define portEXIT_CRITICAL(x) ((void)(x))
#define pdTRUE 1
#define portMAX_DELAY UINT32_MAX
#define pdMS_TO_TICKS(x) (x)
struct StaticTask_t {}; using StackType_t=uint8_t;
using portMUX_TYPE=int;using TickType_t=uint32_t;using TaskHandle_t=void*;
inline uint32_t clockMs=10,delayMs=0; inline bool pins[43]={};
inline auto millis(){return clockMs;}
inline void digitalWrite(int pin,bool on){assert(pin==KB_BL_PIN);pins[pin]=on;}
inline void pinMode(int pin,int mode){assert(pin==KB_BL_PIN && mode==OUTPUT);}
inline bool createTask=true;
inline void* xTaskCreateStatic(void(*)(void*),const char*,int bytes,void*,int,StackType_t *stack,StaticTask_t *state){
 assert(bytes==3072&&stack&&state);return createTask?(void*)1:nullptr;
}
inline void xTaskNotifyGive(void*){}
inline void ulTaskNotifyTake(int,TickType_t timeout){delayMs=timeout;throw 1;}
''')
    (p/'Preferences.h').write_text(r'''
#pragma once
#include <map>
#include <string>
struct Preferences {
 inline static std::map<std::string,unsigned> values;
 inline static bool writable=true;inline static std::string failedKey;
 bool begin(const char*,bool readOnly){return readOnly||writable;}void end(){}
 uint8_t getUChar(const char*k,uint8_t def){return values.count(k)?values[k]:def;}
 size_t putUChar(const char*k,uint8_t n){if(failedKey==k)return 0;values[k]=n;return 1;}
};
''')
    (p/'test.cpp').write_text(r'''
#include "Feedback.cpp"
using namespace radiacode::feedback;
void expect(unsigned advance,bool on){
    clockMs+=advance;try{run(nullptr);}catch(int){}
    assert(pins[42]==on);
}
void selectLight(Level wanted){
    for(int i=0;i<3 && lightLevel()!=wanted;++i)assert(cycleLightLevel());
    assert(lightLevel()==wanted);
}
void pattern(bool enabled,bool base=false){
    doseAlert();expect(0,enabled!=base);expect(239,enabled!=base);expect(1,base);
    expect(219,base);expect(1,enabled!=base);expect(239,enabled!=base);expect(1,base);
}
void testPattern(bool base){
    const auto saved=Preferences::values;
    assert(testLight());expect(0,false);expect(299,false);expect(1,true);
    expect(449,true);expect(1,false);expect(349,false);expect(1,true);
    expect(449,true);expect(1,false);expect(299,false);expect(1,base);
    assert(Preferences::values==saved);
}
int main(){
    begin();assert(lightLevel()==Level::Min && doseFlashEnabled());expect(0,false);
    pattern(true);directMessage();expect(0,false);
    keyPressed();expect(0,true);expect(9000,true);keyPressed();expect(9999,true);expect(1,false);
    assert(delayMs==UINT32_MAX);
    toggleLight();expect(11000,true);pattern(true,true);testPattern(true);toggleLight();expect(0,false);
    selectLight(Level::Max);directMessage();expect(0,true);expect(180,false);
    // A simultaneous or intervening DM cannot obscure the second threshold flash.
    directMessage();doseAlert();expect(0,true);expect(240,false);
    directMessage();expect(0,false);expect(220,true);expect(240,false);
    doseAlert();expect(0,true);assert(toggleDoseFlash());expect(0,false);
    pattern(false);selectLight(Level::Off);toggleLight();keyPressed();directMessage();expect(0,false);
    testPattern(false);assert(toggleDoseFlash());
    doseAlert();expect(0,true);selectLight(Level::Min);expect(240,false);expect(220,true);expect(240,false);
    setManualLight(false);keyPressed();expect(0,true);testPattern(true);expect(8150,false);
    clockMs=UINT32_MAX-200;pattern(true);clockMs=UINT32_MAX-200;testPattern(false);
    clockMs=UINT32_MAX-200;keyPressed();expect(9999,true);expect(1,false);
    // All r28 routes migrate on every key-light setting, even if an old motor preference is present.
    for(auto light:{Level::Off,Level::Min,Level::Max})for(unsigned route=0;route<4;++route){
        Preferences::values={{"light",unsigned(light)},{"dose-output",route},{"vibro",2}};
        worker=nullptr;begin();assert(lightLevel()==light && doseFlashEnabled()==(route!=0));
        pattern(route!=0);
        assert(cycleLightLevel());worker=nullptr;begin();assert(doseFlashEnabled()==(route!=0));
        assert(toggleDoseFlash());worker=nullptr;begin();assert(doseFlashEnabled()==(route==0));
    }
    // Pre-r28 devices without an explicit dose setting retain their previous Max-only behavior.
    for(auto light:{Level::Off,Level::Min,Level::Max}){
        Preferences::values={{"light",unsigned(light)}};worker=nullptr;begin();
        assert(doseFlashEnabled()==(light==Level::Max));assert(cycleLightLevel());
        worker=nullptr;begin();assert(doseFlashEnabled()==(light==Level::Max));
    }
    Preferences::values={{"light",99},{"dose-output",251}};worker=nullptr;begin();
    assert(lightLevel()==Level::Min && doseFlashEnabled());
    Preferences::writable=false;assert(!toggleDoseFlash() && !cycleLightLevel() && doseFlashEnabled());
    Preferences::writable=true;Preferences::failedKey="dose-output";
    assert(!toggleDoseFlash() && !cycleLightLevel() && lightLevel()==Level::Min);
    Preferences::failedKey="light";assert(!cycleLightLevel() && lightLevel()==Level::Min);
    Preferences::failedKey="";worker=nullptr;createTask=false;begin();assert(!testLight());
}
''')
    subprocess.run(['g++','-std=c++17','-Wall','-Werror','-I'+str(p),'-I'+str(radio),str(p/'test.cpp'),'-o',str(p/'test')],check=True)
    subprocess.run([str(p/'test')],check=True)
print('r29 keyboard-only GPIO: dosing, two immediate 240 ms flashes, lit and dark baselines, four r28 modes, old settings, reboot, DM priority, failed NVS writes, wraparound, task failure and isolated diagnostics in Off passed')
