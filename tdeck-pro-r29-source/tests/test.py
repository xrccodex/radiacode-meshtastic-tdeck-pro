from care_fixture import install_care_platform, install_file_preferences
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
import struct

repo = pathlib.Path(__file__).resolve().parents[1]
radio = repo / "meshtastic-radiacode" / "src" / "radiacode"
recorded = repo / "upload" / "TDeck-track-168.bin"
reference = repo / "recovered" / "TDeck-track-168-recovered.rctrk"

with tempfile.TemporaryDirectory() as temp:
    base = pathlib.Path(temp)
    tracks = base / "tracks"
    (base / "concurrency").mkdir()
    (base / "gps").mkdir()
    tracks.mkdir()
    use_recorded = recorded.exists() and reference.exists() and "--synthetic" not in sys.argv
    if use_recorded:
        shutil.copy(recorded, tracks / ".recording.bin")
    else:
        data = struct.pack("<II24s", 0x31544352, 42, b"RadiaCode-103")
        for i in range(168):
            data += struct.pack("<IiiIff", 1700000000+i*2, 10000000+i*100, 20000000+i*100, 5, 12.5, 23100.6171875 if i==167 else 8.5)
        (tracks / ".recording.bin").write_bytes(data)
    journal=(tracks / ".recording.bin").read_bytes()
    safe_path = str(base).replace("\\", "\\\\").replace('"', r'\"')
    (base / "test_impl.cpp").write_text((radio / "TrackRecorder.cpp").read_text().replace("/sd/", safe_path + "/"))
    stubs = {
        "configuration.h": """
#include <cstdint>
#pragma once
extern uint32_t millis();
extern uint32_t clockNow;
inline uint32_t &now = clockNow;
struct Config { struct { int gps_mode = 1; } position; };
extern Config config;
constexpr int meshtastic_Config_PositionConfig_GpsMode_NOT_PRESENT = 0;
#define LOG_INFO(...) do { if (false) std::fprintf(stderr, __VA_ARGS__); } while (false)
#define LOG_WARN(...) LOG_INFO(__VA_ARGS__)
""",
        "FSCommon.h": "inline bool mountTrackCard() { return true; }",
        "Storage.h": "namespace radiacode::storage { struct Status {bool busy=false;}; inline Status value; inline const Status& status(){return value;} inline bool busy() { return false; } }",
        "SPILock.h": """
#pragma once
#include "concurrency/LockGuard.h"
inline concurrency::Lock hostSpi;
inline auto *spiLock = &hostSpi;
""",
        "Throttle.h": """
struct Throttle {
    static bool isWithinTimespanMs(uint32_t at, uint32_t d) { return millis() - at <= d; }
};
""",
        "concurrency/OSThread.h": """
namespace concurrency {
struct OSThread {
    OSThread(const char *, int) {}
    virtual ~OSThread() = default;
    virtual int32_t runOnce() = 0;
    void setIntervalFromNow(unsigned) {}
};
}
""",
        "gps/GPS.h": """
struct meshtastic_Position {
    uint32_t timestamp, HDOP, ground_speed;
    int32_t latitude_i, longitude_i;
};
struct GPS {
    bool fix = true;
    uint32_t speed = 0;
    meshtastic_Position point{100,100,0,1000,1000};
    uint32_t at=100;
    bool getRadiacodePosition(meshtastic_Position &p, uint32_t &stamp) const { p=point;p.ground_speed=speed;stamp=at;return fix; }
    void setRadiacodeTracking(bool) {}
    bool hasFlow() const { return false; }
};
extern GPS *gps;
""",
        "SD.h": """
struct SDStub {
    unsigned long long totalBytes() const { return 128000000000; }
    unsigned long long usedBytes() const { return 10000; }
};
inline SDStub SD;
""",
        "esp_system.h": "inline unsigned int esp_random() { return 42; }",
    }
    def write(name, contents):
        path = base / name
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_text(contents)
    for name, stub in stubs.items():
        write(name, stub)
    install_file_preferences(write)
    install_care_platform(write)
    write("Feedback.h", '#include "radiacode/Feedback.h"')
    shutil.copyfile(pathlib.Path(__file__).with_name("character_track_cases.cpp"), base / "character_track_cases.cpp")
    (base / "test.cpp").write_text(r'''
#include "test_impl.cpp"
#include "Protocol.h"
#include <cassert>
#include <cmath>
#include <vector>

uint32_t clockNow = 100;
uint32_t millis() { return clockNow; }
Config config;
GPS *gps = nullptr;
namespace radiacode {
Reading currentReading;
Reading reading() { return currentReading; }
void requestConnection(bool) {}
bool connectionRequested() { return false; }
bool autoBroadcastEnabled() { return false; }
}

void expectProtocol() {
    std::vector<uint8_t> packet;
    auto addRate = [&](int group, float count, float dose, size_t length) {
        const size_t offset = packet.size();
        packet.resize(offset + 7 + length);
        packet[offset + 2] = group;
        std::memcpy(packet.data() + offset + 7, &count, 4);
        std::memcpy(packet.data() + offset + 11, &dose, 4);
    };
    addRate(1, 10, 0.000077f, 8);
    auto data = radiacode::decodeRates(packet.data(), packet.size());
    assert(data.updated && data.cps == 10 && std::abs(data.doseRateUSvH - .77) < .0001 && data.charge == -1);
    addRate(0, 18, 0.000012f, 15);
    addRate(1, 22, 0.001f, 8);
    const size_t rare = packet.size();
    packet.resize(rare + 21);
    packet[rare + 2] = 3;
    packet[rare + 17] = uint8_t(8390 & 255);
    packet[rare + 18] = uint8_t(8390 >> 8);
    data = radiacode::decodeRates(packet.data(), packet.size());
    assert(data.updated && data.cps == 18 && std::abs(data.doseRateUSvH - .12) < .0001 && data.charge == 84);
    assert(!radiacode::decodeRates(packet.data(), 14).updated);
    auto split=[](uint8_t group,float value,uint32_t stamp){
        std::vector<uint8_t> v(13);v[2]=group;std::memcpy(v.data()+3,&stamp,4);std::memcpy(v.data()+7,&value,4);return v;
    };
    radiacode::CountSample prev;
    auto count=split(8,31.5f,123),dose=split(9,.000025f,123);
    assert(!radiacode::decodeRates(count.data(),count.size(),&prev).updated);
    auto separate=radiacode::decodeRates(dose.data(),dose.size(),&prev);
    assert(separate.updated && separate.cps==31.5f && std::abs(separate.doseRateUSvH-.25f)<1e-6);
    dose[3]++; separate=radiacode::decodeRates(dose.data(),dose.size(),&prev);
    assert(separate.updated && separate.cps<0);
    dose.insert(dose.end(),count.begin(),count.end());dose[3]--;
    assert(radiacode::decodeRates(dose.data(),dose.size()).cps==31.5f);
    auto invalid=split(9,NAN,123);assert(!radiacode::decodeRates(invalid.data(),invalid.size()).updated);
    unsigned char regs[]={3,0,0,0,12,0,0,0,17,0,0,0};
    auto rs=radiacode::decodeLiveRegisters(regs,12);
    assert(rs.updated && rs.cps==12 && std::abs(rs.doseRateUSvH-.17f)<1e-6);
    regs[0]=1;assert(!radiacode::decodeLiveRegisters(regs,12).updated);
    regs[0]=3;assert(!radiacode::decodeLiveRegisters(regs,11).updated);
    memset(regs+4,0,8);rs=radiacode::decodeLiveRegisters(regs,12);assert(rs.updated && !rs.cps && !rs.doseRateUSvH);
    Track::Point precision{{1700000000,10000000,20000000,5},35.987653f,12345.67871f};
    char full[200];Track::formatMarker(full,sizeof(full),precision,true);
    const char *countJson=strstr(full,"\"countRate\":");
    const char *doseJson=strstr(full,"\"doseRate\":");
    assert(countJson && doseJson && strtof(strchr(countJson,':')+1,nullptr)==precision.countRate);
    assert(strtof(strchr(doseJson,':')+1,nullptr)==precision.doseRate);
    Track::Point onlyDose{{1700000000,10000000,20000000,5},25.f,-1};
    char marker[200];assert(Track::valid(onlyDose));Track::formatMarker(marker,sizeof(marker),onlyDose,true);
    assert(strstr(marker,"doseRate") && !strstr(marker,"countRate"));
}

#include "character_track_cases.cpp"

int main(int argc, char **argv) {
    if (argc == 2) return checkCharacterTracks(argv[1]);
    expectProtocol();
    using namespace radiacode;
    currentReading={};clockNow=100;
    GPS simulated;
    gps = &simulated;
    for (auto speed : {0U, 2U, 4U, 1U, 0U}) {
        simulated.speed=speed; radiacode::recordFix();
        assert(radiacode::trackStatus().moving==(speed!=0));
    }
    simulated.speed=5; radiacode::recordFix(); simulated.fix=false; radiacode::recordFix();
    assert(!radiacode::trackStatus().moving&&radiacode::trackStatus().gps!=radiacode::GpsState::Fix);
    gps=nullptr;
    assert(radiacode::exporter.start());
    for (int i = 0; i < 100 && radiacode::trackStatus().state == radiacode::TrackState::Exporting; ++i)
        radiacode::exporter.advance();
    assert(radiacode::trackStatus().points == 168 && !radiacode::trackStatus().pending);
}
''')
    subprocess.run([
        "g++", "-std=c++17", "-DT_DECK_PRO", "-Wall", "-Wextra", "-Werror",
        "-I", str(base), "-I", str(radio), str(base / "test.cpp"),
        str(radio / "Protocol.cpp"), str(radio / "rctrk.cpp"),
        str(radio / "fix.cpp"), str(radio / "CharacterCare.cpp"), "-o", str(base / "check"),
    ], check=True)
    subprocess.run([str(base / "check")], check=True, cwd=base)
    assert not (tracks / ".recording.bin").exists()
    assert not (tracks / "RCWRITE.TMP").exists()
    saved, = tracks.glob("*.rctrk")
    got = json.loads(saved.read_text())
    if use_recorded:
        want = json.loads(reference.read_text())
        for field in ("devices", "start", "sv", "periods"):
            assert got[field] == want[field], field
        assert len(got["markers"])==len(want["markers"])==168
        for marker, previous in zip(got["markers"],want["markers"]):
            for field in ("date","lat","lon","acc"):
                assert marker[field]==previous[field]
    else:
        assert got["devices"] == ["RadiaCode-103"] and got["sv"] is False
        assert got["start"] == 1700000000 and len(got["markers"]) == 168 and len(got["periods"]) == 1
        for i, point in enumerate(got["markers"]):
            assert point["date"] == 1700000000+i*2 and point["acc"] == 5
            assert abs(point["lat"]-(10000000+i*100)/1e7) < 1e-9
            assert abs(point["lon"]-(20000000+i*100)/1e7) < 1e-9
            assert point["doseRate"] == 12.5 and point["countRate"] == (23100.6172 if i==167 else 8.5)
    rows=struct.iter_unpack("<IiiIff",journal[struct.calcsize("<II24s"):])
    for marker, (_,_,_,_,dose,counts) in zip(got["markers"], rows, strict=True):
        assert struct.pack("<f",marker["doseRate"])==struct.pack("<f",dose)
        if counts >= 0:
            assert struct.pack("<f",marker["countRate"])==struct.pack("<f",counts)
        else:
            assert "countRate" not in marker
    print("r15 track export: all raw float measurements round-trip from journal through JSON")
    print("BLE rate parser and 168-point journal recovery verified")

    assert not any(base.glob("c[0-8]"))
    def phase(name):
        subprocess.run([str(base / "check"), name], cwd=base, check=True)
    phase("walk")
    tagged = tracks / ".recording.bin"
    raw = tagged.read_bytes()
    tag, nonce, model = struct.unpack_from("<II24s", raw)
    assert tag == 0x32544352 and nonce == 42 and model.rstrip(b"\0") == b"RadiaCode-103"
    points = list(struct.iter_unpack("<IiiIffIB3x", raw[32:]))
    assert [(row[-1], row[-2]) for row in points] == [(1,0)]*4 + [(2,0)]*2 + [(2,1)]*2 + [(1,0)]*2
    # A final incomplete SD write cannot create an extra point or prevent export.
    with tagged.open("ab") as pending: pending.write(b"partial")
    phase("partial")
    output = tracks / "Track-1800000000-0000002a.rctrk"
    snapshot = output.read_bytes()
    assert tagged.exists()
    data = json.loads(snapshot)
    assert set(data) == {"devices","sv","start","title","periods","markers"}
    assert len(data["markers"]) == 10 and len(data["periods"]) == 2
    assert [(p["start"],p["end"]) for p in data["periods"]] == [(1800000000,1800000002),(1800000015,1800000029)]
    assert all(m["date"] == pt[0] and m["lon"] == pt[2] / 1e7 for m, pt in zip(data["markers"], points, strict=True))
    phase("retry")
    assert output.read_bytes() == snapshot and not tagged.exists()
    phase("second")
    phase("failed-write")
    print("r21 GPS distance: committed fixes, character switches, mid-track reset, GPS gap, legacy journal, recovery after partial NVS save, no double counting and second track passed")
