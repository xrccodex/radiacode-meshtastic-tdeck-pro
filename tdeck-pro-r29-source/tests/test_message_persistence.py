from pathlib import Path
import ast,subprocess,tempfile,shutil,os
base=Path(__file__).resolve().parent;root=base.parent/'meshtastic-radiacode/src';nanopb=root.parent/'.pio/libdeps/t-deck-pro/Nanopb'
module=ast.parse((base/'test_broadcast.py').read_text());stubs=ast.literal_eval(next(n.value for n in module.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='stubs' for t in n.targets)))
stubs['FSCommon.h']=r'''
#pragma once
#include <map>
#include <vector>
#include <string>
#include <algorithm>
#include <cstring>
inline std::map<std::string,std::vector<uint8_t>> files;
struct File {
 std::vector<uint8_t>*bytes=nullptr;size_t at=0;
 operator bool()const{return bytes;}
 size_t readBytes(char*p,size_t n){n=std::min(n,bytes->size()-at);memcpy(p,bytes->data()+at,n);at+=n;return n;}
 void close(){}
};
struct FS {void mkdir(const char*){}bool exists(const char*p){return files.count(p);}File open(const char*p,int){return {&files[p],0};}};
inline FS filesystem;
#define FSCom filesystem
#define FILE_O_READ 0
'''
stubs['SafeFile.h']=r'''
#pragma once
#include "FSCommon.h"
struct SafeFile {std::vector<uint8_t>&bytes;SafeFile(const char*p,bool):bytes(files[p]){bytes.clear();}size_t write(const uint8_t*p,size_t n){bytes.insert(bytes.end(),p,p+n);return n;}void close(){}};
'''
stubs['SPILock.h']='struct Lock {void lock(){}void unlock(){}};inline Lock lock;inline Lock*spiLock=&lock;namespace concurrency {struct LockGuard {LockGuard(Lock*){}};}\n'
stubs['graphics/draw/MessageRenderer.h']=''
stubs['test.cpp']=r'''
#include "MessageStore.cpp"
#include <cassert>
uint32_t now=1000;Config config;
int main(){
 meshtastic_MeshPacket p{};p.from=19;p.to=NODENUM_BROADCAST;p.id=1;p.decoded.payload.size=4;memcpy(p.decoded.payload.bytes,"test",4);
 messageStore.addFromPacket(p);p.id=2;p.channel=2;messageStore.addFromPacket(p);p.id=3;p.to=42;messageStore.addFromPacket(p);
 messageStore.markThreadRead(0,NODENUM_BROADCAST);assert(messageStore.unreadCount()==2);
 messageStore.saveToFlash();auto saved=files["/Messages_default.msgs"];assert(saved.size()==1+3*sizeof(StoredMessageRecord));
 messageStore.loadFromFlash();assert(messageStore.getMessages().size()==3&&messageStore.unreadCount()==2);
 assert(messageStore.unreadInThread(2,NODENUM_BROADCAST)==1&&messageStore.unreadInThread(2,19)==1);
 assert(std::string(MessageStore::getText(messageStore.getMessages()[0]))=="test");
 messageStore.markThreadRead(2,19);messageStore.saveToFlash();messageStore.loadFromFlash();assert(messageStore.unreadCount()==1);
 // Legacy records without the flag remain readable.
 for(size_t i=0;i<3;++i)files["/Messages_default.msgs"][1+i*sizeof(StoredMessageRecord)+offsetof(StoredMessageRecord,type)]&=0x7f;
 messageStore.loadFromFlash();assert(messageStore.unreadCount()==0&&messageStore.getMessages().size()==3);
 StoredMessage outgoing;
 outgoing.sender=nodeDB->getNodeNum();
 outgoing.packetId=80;outgoing.dest=123;outgoing.awaitingChatReceipt=true;
 messageStore.addLiveMessage(outgoing);
 outgoing.packetId=81;outgoing.dest=NODENUM_BROADCAST;
 messageStore.addLiveMessage(outgoing);
 outgoing.packetId=82;outgoing.dest=789;
 messageStore.addLiveMessage(outgoing);
 assert(messageStore.applyChatReceipt(81,456,true));
 assert(messageStore.applyChatReceipt(80,456,true));
 assert(messageStore.getMessages()[3].ackStatus==AckStatus::RELAYED);
 assert(!messageStore.applyChatReceipt(80,456,true));
 assert(messageStore.applyChatReceipt(80,123,true));
 assert(!messageStore.applyChatReceipt(80,456,false));
 assert(messageStore.applyChatReceipt(82,789,false));
 assert(!messageStore.applyChatReceipt(3,19,true));
 assert(!messageStore.applyChatReceipt(999,19,true));
 assert(messageStore.getMessages()[3].ackStatus==AckStatus::ACKED);
 assert(messageStore.getMessages()[4].ackStatus==AckStatus::ACKED);
 assert(messageStore.getMessages()[5].ackStatus==AckStatus::NACKED);
 messageStore.saveToFlash();messageStore.loadFromFlash();
 assert(messageStore.getMessages()[5].ackStatus==AckStatus::NACKED);
 puts("Chat receipts: overlapping sends, relay then DM ACK, broadcast ACK, NACK, duplicates and persistence passed");
 puts("Unread persistence: flash roundtrip, per-thread state and legacy history compatibility passed");
}
'''
with tempfile.TemporaryDirectory() as folder:
 p=Path(folder)
 for name,text in stubs.items():
  dest=p/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_text(text)
 for name in ('MessageStore.cpp','MessageStore.h'):shutil.copy(root/name,p/name)
 subprocess.run(['g++','-std=c++17','-DHAS_SCREEN=1','-DT_DECK_PRO','-fsanitize=address,undefined','-I'+str(p),'-I'+str(root),'-I'+str(nanopb),'-I'+str(root/'mesh/generated'),str(p/'test.cpp'),str(nanopb/'pb_decode.c'),str(nanopb/'pb_common.c'),'-o',str(p/'test')],check=True)
 subprocess.run([str(p/'test')],check=True,env={**os.environ,'ASAN_OPTIONS':'detect_leaks=0'})
