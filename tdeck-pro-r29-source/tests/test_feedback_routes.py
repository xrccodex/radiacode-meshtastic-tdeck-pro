"""Run the mesh notification handler against incoming text, mute and external pin configurations."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess

source = Path(__file__).resolve().parents[1] / 'meshtastic-radiacode/src'
module = (source / 'modules/ExternalNotificationModule.cpp').read_text()
start = module.index('ProcessMessage ExternalNotificationModule::handleReceived')
handler = module[start:module.index('\n}', start) + 2]
state_start=module.index('void ExternalNotificationModule::setExternalState')
state=module[state_start:module.index('\n}',state_start)+2].replace('::setExternalState(', '::applyOutput(', 1)
init_start=module.index('#if !MESHTASTIC_EXCLUDE_VIBRATION\n        if (moduleConfig.external_notification.output_vibra) {')
initialize=module[init_start:module.index('#endif',init_start)+len('#endif')]
with TemporaryDirectory() as folder:
    p = Path(folder)
    (p/'check.cpp').write_text(r'''
#include <cassert>
#include <cstddef>
#include <cstdint>
#include "radiacode/Feedback.h"
#define LOG_INFO(...) ((void)0)
#define ASCII_BELL 7
#define NODEINFO_BITFIELD_IS_MUTED_MASK 1
#define OUTPUT 1
int gpioWrites[48]={},configured[48]={};
void digitalWrite(int p,bool){++gpioWrites[p];}
void pinMode(int p,int){++configured[p];}
#define meshtastic_Config_DeviceConfig_BuzzerMode_DIRECT_MSG_ONLY 3
enum class ProcessMessage {CONTINUE};
struct meshtastic_MeshPacket {
    int from, to, channel=0;
    struct {struct {std::size_t size=0;uint8_t bytes[4]={};} payload;} decoded;
};
struct Node {int bitfield=0;} remote;
struct DB {Node *getMeshNode(int n){return n==7?&remote:nullptr;}} db, *nodeDB=&db;
bool isFromUs(const meshtastic_MeshPacket*p){return p->from==42;}
bool isToUs(const meshtastic_MeshPacket*p){return p->to==42;}
bool isBroadcast(int to){return to==255;}
struct meshtastic_Channel {struct {bool has_module_settings=true;struct {bool is_muted=false;} module_settings;} settings;};
struct {meshtastic_Channel channel;int getPrimaryIndex(){return 0;}meshtastic_Channel getByIndex(int){return channel;}} channels;
struct {struct {int buzzer_mode=0,buzzer_gpio=0;} device;} config;
struct {struct {
    bool enabled=false, alert_bell=false, alert_message=false, alert_bell_vibra=false, alert_message_vibra=false;
    bool alert_message_buzzer=false,alert_bell_buzzer=false,use_i2s_as_buzzer=false,use_pwm=false;
    int output_vibra=0,output_buzzer=0,nag_timeout=0,output_ms=0;bool active=true;
} external_notification;} moduleConfig;
struct {const char *ringtone="";} rtttlConfig;
namespace rtttl {void begin(int,const char*){}}
unsigned long millis(){return 500;}
namespace radiacode::feedback {int received=0;void directMessage(){++received;}}
struct ExternalNotificationModule {
    bool isSilenced=false,isNagging=false;
    unsigned long nagCycleCutoff=0;
    int external[3]={},output=4;bool externalCurrentState[3]={};unsigned long externalTurnedOn[3]={};
    void applyOutput(uint8_t,bool);void initializeVibra();
    bool canBuzz(){return true;}
    void setIntervalFromNow(int){}
    void setExternalState(int which,bool on){if(on)++external[which];applyOutput(which,on);}
    ProcessMessage handleReceived(const meshtastic_MeshPacket &);
};
''' + state + '\nvoid ExternalNotificationModule::initializeVibra(){\n' + initialize + '\n}\n' + handler + r'''
int main(){
    ExternalNotificationModule m;
    auto &local=radiacode::feedback::received;
    auto &prefs=moduleConfig.external_notification;
    meshtastic_MeshPacket dm{7,42};
    auto deliver=[&](const meshtastic_MeshPacket&p){assert(m.handleReceived(p)==ProcessMessage::CONTINUE);};
    deliver(dm);assert(local==1); // Legacy module disabled and no external pin.
    deliver({99,42});assert(local==2); // DM from a node not yet stored.
    m.isSilenced=true;deliver(dm);assert(local==2);m.isSilenced=false;
    remote.bitfield=1;deliver(dm);assert(local==2);remote.bitfield=0;
    deliver({42,7});deliver({7,255});deliver({7,8});assert(local==2);
    constexpr bool vibraAllowed=!MESHTASTIC_EXCLUDE_VIBRATION;
    prefs.enabled=true;prefs.output_vibra=2;prefs.alert_message_vibra=true;
    m.initializeVibra();deliver(dm);assert(local==3&&m.external[1]==int(vibraAllowed));
    assert((configured[2]!=0)==vibraAllowed && (gpioWrites[2]!=0)==vibraAllowed && m.isNagging==vibraAllowed);
    m.setExternalState(1,false);assert((gpioWrites[2]!=0)==vibraAllowed);
    prefs.output_vibra=16;m.initializeVibra();deliver(dm);assert(local==4&&m.external[1]==2*int(vibraAllowed));
    prefs.alert_message_vibra=false;deliver(dm);assert(local==5&&m.external[1]==2*int(vibraAllowed));
    prefs.alert_message=true;deliver({7,255});assert(local==5&&m.external[0]==1 && gpioWrites[4]>0);
    channels.channel.settings.module_settings.is_muted=true;deliver({7,255});assert(m.external[0]==1);
    prefs.alert_bell_vibra=true;remote.bitfield=1;dm.decoded.payload.size=1;dm.decoded.payload.bytes[0]=7;
    deliver(dm);assert(local==5&&m.external[1]==3*int(vibraAllowed));
    assert((gpioWrites[16]!=0)==vibraAllowed && (configured[16]!=0)==vibraAllowed);
}
''')
    for exclude in (0,1):
        subprocess.run(['g++','-std=c++17','-DT_DECK_PRO',f'-DMESHTASTIC_EXCLUDE_VIBRATION={exclude}','-I'+str(source),str(p/'check.cpp'),'-o',str(p/'check')],check=True)
        subprocess.run([str(p/'check')],check=True)
print('Mesh DM routing: keyboard notifications and mute, legacy vibration pins never initialized or driven on the V1.0 target, generic pins and other builds passed')
