"""Exercise the T-Deck compose callback and transmission path with a simulated radio."""
from pathlib import Path
import os
import subprocess
import tempfile

source = (Path(__file__).resolve().parents[1] / "meshtastic-radiacode/src/modules/CannedMessageModule.cpp").read_text()
compose = source[source.index("void CannedMessageModule::LaunchFreetextWithDestination"):source.index("static bool returnToCannedList")]
# Only the target-specific path before its unconditional return is needed for this host fixture.
compose = compose[:compose.index("    return;\n#endif")] + "#endif\n}\n"
send = source[source.index("void CannedMessageModule::sendText"):source.index("int32_t CannedMessageModule::runOnce")]
stubs = r"""
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <string>
#include <functional>
#include <vector>
#include <utility>
#define T_DECK_PRO
#define LOG_INFO(...) ((void)0)
#define LOG_DEBUG(...) ((void)0)
using NodeNum=uint32_t;
using ChannelIndex=uint8_t;
constexpr NodeNum NODENUM_BROADCAST=0xffffffff;
enum { CANNED_MESSAGE_RUN_STATE_INACTIVE, ERRNO_OK=0, RX_SRC_LOCAL=2, MAX_MESSAGE_SIZE=220,
       meshtastic_Config_DeviceConfig_Role_ROUTER,meshtastic_Config_DeviceConfig_Role_ROUTER_LATE,
       meshtastic_Config_DeviceConfig_Role_CLIENT_BASE,meshtastic_Constants_DATA_PAYLOAD_LEN=233 };
enum class RTCQuality {RTCQualityDevice};
int getValidTime(RTCQuality,bool){return 10;}int millis(){return 10;}void playComboTune(){}
struct Input {bool menuMode;}; Input input,*inputBroker=&input;
struct Display {std::function<void(const std::string&)> submit;void showTextInput(const char*,const char*,int,decltype(submit) cb){submit=cb;}};
Display display,*screen=&display;
struct Channels {const char*getName(int){return "Main";}} channels;
struct Config {struct {int role;}device;} config;
struct {struct {bool send_bell;}canned_message;}moduleConfig;
struct meshtastic_NodeInfoLite {NodeNum num;bool has_user;struct {struct {int size;} public_key;}user;};
struct DB {NodeNum getNodeNum(){return 42;}size_t getNumMeshNodes(){return 0;}
 meshtastic_NodeInfoLite*getMeshNodeByIndex(size_t){return nullptr;}void set_favorite(NodeNum,bool){}};
DB db,*nodeDB=&db;
enum class AckStatus{NONE,NACKED};enum class MessageType{BROADCAST,DM_TO_US};
struct StoredMessage {uint32_t packetId,timestamp,sender,dest;bool isBootRelative,awaitingChatReceipt;int channelIndex,textOffset,textLength;AckStatus ackStatus;MessageType type;};
struct MessageStore {std::vector<StoredMessage> items;static int storeText(const char*,size_t){return 0;}
 void addLiveMessage(StoredMessage&&m){items.push_back(m);}
 void applyChatReceipt(unsigned id,NodeNum,bool ok){assert(items.back().packetId==id&&!ok);items.back().ackStatus=AckStatus::NACKED;}
} messageStore;
struct meshtastic_MeshPacket {unsigned id;NodeNum to;uint8_t channel;bool want_ack,pki_encrypted;
 struct {NodeNum dest;struct {unsigned size;char bytes[237];}payload;}decoded;};
struct Service {int count=0,result=0;std::string body;
 int sendToMesh(meshtastic_MeshPacket*p,int,bool cc){assert(cc&&p->want_ack&&messageStore.items.back().packetId==p->id);
 body.assign(p->decoded.payload.bytes,p->decoded.payload.size);++count;delete p;return result;}
};Service svc,*service=&svc;
struct UIFrameEvent {enum class Action {SWITCH_TO_TEXTMESSAGE};Action action;};
namespace graphics {
struct NotificationRenderer {static void resetBanner(){}};
struct TouchUI {static void requestPromptRefresh(){}};
struct MessageRenderer {enum class ThreadMode{CHANNEL,DIRECT};inline static int channel;inline static NodeNum peer;
 static void setThreadMode(ThreadMode,int ch,NodeNum dest=0){channel=ch;peer=dest;}};
}
NodeNum lastDest;uint8_t lastChannel;bool lastDestSet;
struct CannedMessageModule {NodeNum dest,lastSentNode,incoming;ChannelIndex channel;unsigned lastRequestId,next=0,switches=0;
 meshtastic_MeshPacket*allocDataPacket(){auto*p=new meshtastic_MeshPacket{};p->id=++next;return p;}
 void updateState(int state){assert(state==CANNED_MESSAGE_RUN_STATE_INACTIVE);}
 void notifyObservers(UIFrameEvent*e){assert(e->action==UIFrameEvent::Action::SWITCH_TO_TEXTMESSAGE);++switches;}
 const char*getNodeName(NodeNum){return "peer";}
 void LaunchFreetextWithDestination(NodeNum,uint8_t);void sendText(NodeNum,ChannelIndex,const char*,bool);
};
"""
checks = r"""
int main(){
 CannedMessageModule chat{};
 chat.LaunchFreetextWithDestination(0,2);display.submit("");assert(svc.count==0&&chat.switches==0);
 chat.LaunchFreetextWithDestination(0,2);display.submit("channel");
 assert(svc.count==1&&chat.switches==1&&svc.body=="channel");
 assert(messageStore.items.back().dest==NODENUM_BROADCAST&&graphics::MessageRenderer::channel==2);
 chat.LaunchFreetextWithDestination(123,1);svc.result=33;display.submit("dm");
 assert(svc.count==2&&chat.switches==2&&svc.body=="dm");
 assert(messageStore.items.back().ackStatus==AckStatus::NACKED&&graphics::MessageRenderer::peer==123);
 puts("T-Deck: cancel, single send, channel and DM return, queue rejection, no send banner passed");
}
"""
with tempfile.TemporaryDirectory() as directory:
    folder=Path(directory)
    cpp=folder/"compose.cpp"
    cpp.write_text(stubs+compose+send+checks)
    binary=folder/"check"
    subprocess.run(["g++","-std=c++17","-fsanitize=address,undefined",str(cpp),"-o",str(binary)],check=True)
    subprocess.run([str(binary)],check=True,env={**os.environ,"ASAN_OPTIONS":"detect_leaks=0"})
