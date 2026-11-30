from pathlib import Path
import subprocess
import tempfile
import textwrap
import shutil
import os

radio = Path(__file__).resolve().parents[1] / "meshtastic-radiacode" / "src" / "radiacode"
src = radio.parent
nanopb = src.parent / '.pio/libdeps/t-deck-pro/Nanopb'

stubs = {
    "configuration.h": '''
        #pragma once
        #include <cstdint>
        #include <cstddef>
        #include <cstdlib>
        #include <pb_decode.h>
        #include "mesh/generated/meshtastic/mesh.pb.h"
        #include "NodeDB.h"
        #define LOG_INFO(...) ((void)0)
        #define LOG_WARN(...) ((void)0)
        #define LOG_ERROR(...) ((void)0)
        #define LOG_DEBUG(...) ((void)0)
        constexpr int ERRNO_OK=0, ERRNO_DISABLED=34, ERRNO_NO_INTERFACES=33, RX_SRC_LOCAL=2;
        constexpr uint32_t NODENUM_BROADCAST=0xffffffff;
        inline bool pb_decode_from_bytes(const uint8_t*p,size_t n,const pb_msgdesc_t*f,void*out) {
            auto stream=pb_istream_from_buffer(p,n);return pb_decode(&stream,f,out);
        }
        extern uint32_t now;
        inline uint32_t millis() { return now; }
        struct Config { struct { bool tx_enabled = true; unsigned region = 1; } lora; struct {unsigned gps_mode = 1;} position; };
        extern Config config;
    ''',
    "NodeDB.h": '''
        #pragma once
        struct DB {uint32_t getNodeNum(){return 42;}};
        inline DB db;inline DB*nodeDB=&db;
    ''',
    "gps/GPS.h": """
        struct GPS {
            enum class RadiacodeUse { Track=1,Broadcast=2,Preview=4 };
            bool ready = false; unsigned leases=0; uint32_t epoch=1767225600U, age=0;
            int32_t lat=346749800,lon=330420100;
            void setRadiacodeTracking(bool on, RadiacodeUse use) {
                const auto bit=unsigned(use);
                if(on)leases|=bit;else leases&=~bit;
            }
            bool getRadiacodePosition(meshtastic_Position &p, uint32_t &at) {
                if (!ready || !leases || age>=3000) return false;
                p.timestamp=epoch;p.latitude_i=lat;p.longitude_i=lon;at=now-age;return true;
            }
        };
        inline GPS receiver; inline GPS *gps=&receiver;
    """,
    "gps/RTC.h": '''
        enum class RTCQuality {RTCQualityDevice};
        inline uint32_t getValidTime(RTCQuality,bool){return 0;}
    ''',
    "graphics/Screen.h": '''
        struct Screen {unsigned refreshes=0;void forceDisplay(bool){++refreshes;}};
        inline Screen display;inline Screen*screen=&display;
    ''',
    "airtime.h": '''
        struct AirTime {
            bool clear = true;
            bool isTxAllowedChannelUtil(bool polite) { return polite && clear; }
            bool isTxAllowedAirUtil() { return clear; }
        };
        extern AirTime *airTime;
    ''',
    "concurrency/OSThread.h": '''
        namespace concurrency {
        struct OSThread {
            inline static OSThread *testInstance = nullptr;
            explicit OSThread(const char*) { testInstance = this; }
            bool enabled = true;
            unsigned long interval = 0;
            void disable() { enabled = false; }
            void setIntervalFromNow(unsigned long next) { interval = next; }
            virtual int32_t runOnce() = 0;
        };
        }
    ''',
    "mesh/Channels.h": '''
        using ChannelIndex = uint8_t;
        struct Channels {
            struct Channel { bool has_settings; int role; };
            Channel entries[3] = {{true, 1}, {true, 0}, {true, 2}};
            int16_t hashes[3] = {42, -1, 32};
            unsigned getNumChannels() const { return 3; }
            ChannelIndex getPrimaryIndex() const { return 0; }
            const Channel &getByIndex(ChannelIndex i) const { return entries[i]; }
            int16_t getHash(ChannelIndex i) const { return hashes[i]; }
            const char *getName(ChannelIndex i) const { return i == 0 ? "Main" : "Field"; }
        };
        extern Channels channels;
    ''',
    "mesh/MeshService.h": '''
        #include <cassert>
        using Packet=meshtastic_MeshPacket;
        struct Pool {
            int alive=0;
            Packet*allocCopy(const Packet&p){++alive;return new Packet(p);}
            void release(Packet*p){--alive;delete p;}
        };
        inline Pool packetPool;
        struct Service {
            int result = ERRNO_OK;
            unsigned count = 0,phoneCount=0;
            Packet last{},phone{};
            int sendToMesh(Packet *p, int src, bool copy) {
                assert(src==RX_SRC_LOCAL && !copy);last=*p;++count;
                p->which_payload_variant=meshtastic_MeshPacket_encrypted_tag;
                memset(&p->decoded,0xa5,sizeof(p->decoded));delete p;return result;
            }
            void sendToPhone(Packet*p){phone=*p;++phoneCount;packetPool.release(p);}
        };
        extern Service *service;
    ''',
    "mesh/Router.h": '''
        struct Router {uint32_t seq=100; Packet *allocForSending() {
            auto*p=new Packet{};p->id=++seq;p->from=42;
            p->which_payload_variant=meshtastic_MeshPacket_decoded_tag;return p;
        }};
        extern Router *router;
    ''',
    "mesh/Throttle.h": '''
        struct Throttle {
            static bool isWithinTimespanMs(uint32_t at, uint32_t limit) { return now - at < limit; }
        };
    ''',
    "test.cpp": r'''
        #include "MeshBroadcast.cpp"
        #include <cassert>
        #include <string>
        #include <pb_encode.h>
        PB_BIND(meshtastic_RouteDiscovery,meshtastic_RouteDiscovery,AUTO)
        PB_BIND(meshtastic_Routing,meshtastic_Routing,AUTO)

        uint32_t now = 181000;
        Config config;
        Channels channels;
        AirTime airtime;
        AirTime *airTime = &airtime;
        Service sender;
        Service *service = &sender;
        Router radio;
        Router *router = &radio;
        radiacode::Reading detector;
        bool connected = true;

        radiacode::Reading radiacode::reading() { return detector; }
        bool radiacode::connectionRequested() { return connected; }

        Packet routing(meshtastic_Routing_Error error) {
            Packet p{};p.to=42;p.from=19;p.which_payload_variant=meshtastic_MeshPacket_decoded_tag;
            p.decoded.portnum=meshtastic_PortNum_ROUTING_APP;p.decoded.request_id=sender.last.id;
            meshtastic_Routing r=meshtastic_Routing_init_default;
            r.which_variant=meshtastic_Routing_error_reason_tag;r.error_reason=error;
            auto stream=pb_ostream_from_buffer(p.decoded.payload.bytes,sizeof(p.decoded.payload.bytes));
            assert(pb_encode(&stream,meshtastic_Routing_fields,&r));p.decoded.payload.size=stream.bytes_written;
            return p;
        }
        void reply(meshtastic_Routing_Error error){radiacode::handleMeshRouting(routing(error));}
        void fresh(){now+=5000;detector.receivedAt=now;detector.measuredAt=1767225600U;}
        void sendCurrent(){radiacode::sendMeshReading(radiacode::captureMeshReading());}

        int main() {
            using namespace radiacode;
            assert(!autoBroadcastEnabled() && autoBroadcastMinutes()==0);
            sendCurrent();assert(!sender.count);
            std::strcpy(detector.serial,"RC-110-123456");
            detector.link=Link::Connected;
            detector.receivedAt=now;detector.doseRateUSvH=.123f;detector.cps=23.05f;
            setMeshPreviewGps(true);assert(receiver.leases==4);
            selectNextMeshChannel();assert(std::string(meshChannelName())=="Field");
            assert(std::string(meshReadingStatus(captureMeshReading()))=="Waiting for GPS");
            sendCurrent();assert(!sender.count && !concurrency::OSThread::testInstance);
            receiver.ready=true;
            // Without an RTC, UTC is derived from the matching GPS fix and the BLE arrival offset.
            detector.receivedAt=now-1600;
            auto report=captureMeshReading();
            assert(report.hasPosition && report.measuredAt==1767225599U);
            char value[32];report.formatTimestamp(value);assert(std::string(value)=="2025-12-31 23:59:59 UTC");
            receiver.epoch=0;assert(std::string(meshReadingStatus(captureMeshReading()))=="Waiting for UTC time");
            sendCurrent();assert(!sender.count);
            receiver.epoch=1767225600U;receiver.age=3000;assert(!captureMeshReading().hasPosition);
            receiver.age=0;receiver.lat=900000001;assert(!captureMeshReading().hasPosition);
            receiver.lat=0;receiver.lon=0;assert(captureMeshReading().hasPosition);
            receiver.lat=346749800;receiver.lon=330420100;fresh();
            report=captureMeshReading();assert(report.measuredAt==detector.measuredAt && report.channel==2);
            report.formatCoordinates(value);assert(std::string(value)=="34.67498, 33.04201");
            config.lora.tx_enabled=false;assert(std::string(meshReadingStatus(report))=="LoRa TX unavailable");sendMeshReading(report);assert(!sender.count);
            config.lora.tx_enabled=true;
            ++channels.hashes[2];sendMeshReading(report);assert(!sender.count);--channels.hashes[2];
            // A manual action transmits exactly the panel snapshot even after newer BLE and GPS samples.
            detector.doseRateUSvH=8;detector.measuredAt++;receiver.lat=30000000;
            sendMeshReading(report);
            detector.doseRateUSvH=.123f;receiver.lat=346749800;
            setMeshPreviewGps(false);assert(!receiver.leases);
            assert(sender.count == 1 && sender.last.to == NODENUM_BROADCAST && sender.last.channel == 2);
            assert(sender.last.priority == meshtastic_MeshPacket_Priority_DEFAULT);
            assert(sender.last.decoded.portnum == meshtastic_PortNum_TEXT_MESSAGE_APP);
            const auto &payload = sender.last.decoded.payload;
            const std::string text(reinterpret_cast<const char *>(payload.bytes), payload.size);
            assert(text == "CYLMS | 0.123 \xc2\xb5Sv/h | Radiacode 110 | 34.67498, 33.04201 | 2026-01-01 00:00:00 UTC");
            assert(sender.last.want_ack && sender.last.hop_limit>=1);
            assert(sender.phoneCount==1 && sender.phone.which_payload_variant==meshtastic_MeshPacket_decoded_tag);
            assert(std::string(reinterpret_cast<char*>(sender.phone.decoded.payload.bytes),sender.phone.decoded.payload.size)==text);
            const auto&msgs=messageStore.getMessages();
            assert(msgs.size()==1 && msgs[0].packetId==sender.last.id && msgs[0].ackStatus==AckStatus::NONE);
            assert(std::string(MessageStore::getText(msgs[0]))==text && packetPool.alive==0);
            assert(std::string(meshSendStatus())=="Queued #1 (0s)");
            sendCurrent();
            assert(sender.count == 1);
            // Incoming message and another outgoing chat must not steal this ACK.
            auto other=sender.last;other.from=19;messageStore.addFromPacket(other);
            other.from=42;other.id=999;messageStore.addFromPacket(other);
            auto ack=routing(meshtastic_Routing_Error_NONE);
            auto wrong=ack;wrong.to=77;handleMeshRouting(wrong);
            wrong=ack;wrong.decoded.request_id++;handleMeshRouting(wrong);
            wrong=ack;wrong.decoded.portnum=meshtastic_PortNum_TEXT_MESSAGE_APP;handleMeshRouting(wrong);
            wrong=ack;wrong.which_payload_variant=meshtastic_MeshPacket_encrypted_tag;handleMeshRouting(wrong);
            wrong=ack;wrong.via_mqtt=true;handleMeshRouting(wrong);
            wrong=ack;wrong.decoded.payload.size=1;wrong.decoded.payload.bytes[0]=0xff;handleMeshRouting(wrong);
            assert(msgs[0].ackStatus==AckStatus::NONE && std::string(meshSendStatus()).find("Queued")==0);
            handleMeshRouting(ack);
            assert(std::string(meshSendStatus())=="Mesh relay confirmed" && msgs[0].ackStatus==AckStatus::ACKED);
            assert(msgs[1].ackStatus==AckStatus::ACKED && msgs[2].ackStatus==AckStatus::NONE && display.refreshes==1);
            assert(!messageStore.updateAck(0,AckStatus::NACKED));

            cycleAutoBroadcast();
            assert(autoBroadcastEnabled());
            auto *worker = concurrency::OSThread::testInstance;
            assert(worker && worker->enabled && worker->runOnce() == 300000 && sender.count == 1);
            now += 300000;
            assert(worker->runOnce() == 15000 && sender.count == 1);
            detector.receivedAt = now;detector.measuredAt=1767225900U;
            airtime.clear = false;
            assert(worker->runOnce() == 15000 && sender.count == 1);
            airtime.clear = true;
            receiver.ready = false;
            assert(worker->runOnce()==1000 && sender.count == 1 && (receiver.leases&2));
            receiver.ready = true;
            strcpy(detector.serial,"RC-103G-88888");
            assert(worker->runOnce() == 300000 && sender.count == 2);
            assert(sender.last.channel == 2 && sender.last.priority == meshtastic_MeshPacket_Priority_BACKGROUND);
            const auto &autoPayload = sender.last.decoded.payload;
            assert(std::string(reinterpret_cast<const char*>(autoPayload.bytes), autoPayload.size) ==
                "CYLMS | 0.123 µSv/h | Radiacode 103G | 34.67498, 33.04201 | 2026-01-01 00:05:00 UTC");
            assert(autoBroadcastMinutes()==5);
            cycleAutoBroadcast();assert(autoBroadcastMinutes()==15 && worker->runOnce()==900000);
            cycleAutoBroadcast();assert(autoBroadcastMinutes()==30 && worker->runOnce()==1800000);
            cycleAutoBroadcast();assert(!autoBroadcastEnabled()&&!worker->enabled);
            cycleAutoBroadcast();assert(autoBroadcastMinutes()==5 && worker->enabled);
            channels.hashes[2]++;
            assert(worker->runOnce() == 15000 && !worker->enabled && !autoBroadcastEnabled());
            assert(sender.count == 2);
            reply(meshtastic_Routing_Error_MAX_RETRANSMIT);
            assert(std::string(meshSendStatus())=="No mesh ACK received" && msgs.back().ackStatus==AckStatus::TIMEOUT);
            selectNextMeshChannel();
            assert(std::string(meshChannelName()) == "Main");
            setMeshPreviewGps(true);fresh();sendCurrent();reply(meshtastic_Routing_Error_DUTY_CYCLE_LIMIT);
            assert(std::string(meshSendStatus())=="Duty limit. Try later" && msgs.back().ackStatus==AckStatus::NACKED);
            fresh();const auto before=msgs.size();const auto phones=sender.phoneCount;
            sender.result=ERRNO_DISABLED;sendCurrent();
            assert(msgs.size()==before && sender.phoneCount==phones && packetPool.alive==0);
            assert(std::string(meshSendStatus())=="LoRa TX disabled");sender.result=ERRNO_OK;
            sendCurrent();fresh();sendCurrent();assert(std::string(meshSendStatus()).find("(5s)")!=std::string::npos);
            reply(meshtastic_Routing_Error_NONE);
            other.id=1001;memset(other.decoded.payload.bytes,'x',sizeof(other.decoded.payload.bytes));other.decoded.payload.size=3;
            assert(std::string(MessageStore::getText(messageStore.addFromPacket(other)))=="xxx");
            assert(packetPool.alive==0);
            fresh();receiver.ready=false;const auto initialCount=sender.count;
            sendCurrent();assert(!worker->enabled && receiver.leases==4 && sender.count==initialCount);
            cycleAutoBroadcast();now+=300000;detector.receivedAt=now;
            assert(worker->runOnce()==1000 && receiver.leases==6);
            selectNextMeshChannel();assert(!worker->enabled && receiver.leases==4 && sender.count==initialCount);
            receiver.setRadiacodeTracking(true,GPS::RadiacodeUse::Track);
            setMeshPreviewGps(false);assert(receiver.leases==1);
            setMeshPreviewGps(true);stopAutoBroadcast();assert(receiver.leases==5);
            setMeshPreviewGps(false);receiver.setRadiacodeTracking(false,GPS::RadiacodeUse::Track);
            assert(!receiver.leases);
            connected=false;cycleAutoBroadcast();assert(!autoBroadcastEnabled()&&!worker->enabled);
            messageStore.clearAllMessages();
            auto incoming=sender.last;incoming.from=19;incoming.to=NODENUM_BROADCAST;incoming.channel=0;incoming.id=11;
            messageStore.addFromPacket(incoming);messageStore.addFromPacket(incoming);
            assert(messageStore.getMessages().size()==1 && messageStore.unreadCount()==1);
            incoming.id=12;incoming.channel=2;messageStore.addFromPacket(incoming);
            incoming.id=13;incoming.to=42;messageStore.addFromPacket(incoming);
            incoming.id=14;incoming.to=77;messageStore.addFromPacket(incoming);
            assert(messageStore.unreadCount()==3);
            assert(messageStore.unreadInThread(0,NODENUM_BROADCAST)==1);
            assert(messageStore.unreadInThread(2,NODENUM_BROADCAST)==1);
            assert(messageStore.unreadInThread(2,19)==1);
            messageStore.markThreadRead(0,NODENUM_BROADCAST);
            assert(messageStore.unreadCount()==2);
            incoming.id=11;incoming.to=NODENUM_BROADCAST;incoming.channel=0;messageStore.addFromPacket(incoming);
            assert(messageStore.unreadCount()==2); // duplicate does not restore unread
            messageStore.markThreadRead(2,19);assert(messageStore.unreadCount()==1);
            messageStore.markThreadRead(2,NODENUM_BROADCAST);assert(messageStore.unreadCount()==0);
        }
    ''',
}

with tempfile.TemporaryDirectory() as directory:
    base = Path(directory)
    for path in ('FSCommon.h','SPILock.h','SafeFile.h','graphics/draw/MessageRenderer.h'):
        stubs[path]=''
    for path, contents in stubs.items():
        destination = base / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(textwrap.dedent(contents))
    for name in ('MessageStore.cpp','MessageStore.h'):
        shutil.copy(src/name,base/name)
    subprocess.run([
        "g++", "-std=c++17", "-DT_DECK_PRO", "-DHAS_SCREEN=1", "-DENABLE_MESSAGE_PERSISTENCE=0", "-Wall", "-Wextra", "-Werror",
        "-fsanitize=address,undefined", "-fno-omit-frame-pointer", "-g",
        "-I", str(base), "-I", str(radio), "-I", str(src), "-I", str(nanopb), "-I", str(src/'mesh/generated'),
        str(base / "test.cpp"), str(radio/"rctrk.cpp"), str(radio/"fix.cpp"), str(base/'MessageStore.cpp'),
        str(nanopb/'pb_common.c'), str(nanopb/'pb_decode.c'), str(nanopb/'pb_encode.c'), "-o", str(base / "test"),
    ], check=True)
    subprocess.run([str(base / "test")], check=True,env={**os.environ,'ASAN_OPTIONS':'detect_leaks=0'})
print("Mesh: decoded chat echo, ownership, ACK correlation, errors, duplicate guard, channels and auto schedule passed")

print('r23 mesh report: exact displayed snapshot and channel, GPS and RTC timestamps, missing fixes, signed coordinates, 5/15/30 minute schedule, independent GPS leases and delivery states passed')
