from feedback_fixture import install_feedback_stub
from pathlib import Path
import subprocess
import tempfile

driver = Path(__file__).resolve().parents[1] / "meshtastic-radiacode" / "src" / "input"
with tempfile.TemporaryDirectory() as folder:
    base = Path(folder)
    for filename in ("TDeckProKeyboard.h", "TDeckProKeyboard.cpp"):
        (base / filename).write_bytes((driver / filename).read_bytes())
    install_feedback_stub(base, driver.parent / "radiacode")
    (base / "TCA8418KeyboardBase.h").write_text(r'''
#pragma once
#include <cstdint>
#include <deque>
#define KB_BL_PIN 42
#define INPUT 0
#define OUTPUT 1
#define LOW 0
#define HIGH 1
inline uint32_t millis() { return 1000; }
inline void pinMode(int, int) {}
inline void digitalWrite(int, int) {}
inline int digitalRead(int) { return 0; }

struct TCA8418KeyboardBase {
    enum TCA8418Key { BSP=8, SEND_PING=9, TAB=10, MUTE_TOGGLE=11, BL_TOGGLE=12, GPS_TOGGLE=13, ESC=14, UP=15, DOWN=16, LEFT=17, RIGHT=18 };
    enum State { Init, Held, Idle, Busy };
    static constexpr uint8_t TCA8418_REG_KEY_EVENT_A = 4;
    std::deque<uint8_t> events;
    std::deque<char> output;
    TCA8418KeyboardBase(int, int) {}
    virtual ~TCA8418KeyboardBase() = default;
    State state = Init;
    virtual void trigger() = 0;
    virtual void reset() { state = Idle; }
    virtual void setBacklight(bool) = 0;
    virtual void pressed(uint8_t) = 0;
    virtual void released() = 0;
    uint8_t keyCount() const { return events.size(); }
    uint8_t readRegister(uint8_t reg) {
        if (reg < TCA8418_REG_KEY_EVENT_A || size_t(reg - TCA8418_REG_KEY_EVENT_A) >= events.size())
            return 0;
        auto entry = events.begin() + (reg - TCA8418_REG_KEY_EVENT_A);
        const auto raw = *entry;
        events.erase(entry);
        return raw;
    }
    void queueEvent(char key) { if (key) output.push_back(key); }
};
'''.replace("size_t(reg", "std::size_t(reg"))
    (base / "mesh").mkdir()
    (base / "mesh/Throttle.h").write_text('#pragma once\n#include <cstdint>\nstruct Throttle {static bool isWithinTimespanMs(uint32_t t,uint32_t interval) {return uint32_t(millis()-t)<interval;}};\n')
    (base / "check.cpp").write_text(r'''
#include "TDeckProKeyboard.h"
#include <cassert>
int main() {
    TDeckProKeyboard keyboard;
    keyboard.reset();

    // The scan thread commonly receives press and release within one FIFO batch.
    keyboard.events = {uint8_t(0x80 | 27), 27};
    keyboard.trigger();
    assert(keyboard.events.empty() && keyboard.output.size() == 1 && keyboard.output.front() == 'c');

    // Three normal taps can also arrive before the next cooperative loop.
    keyboard.output.clear();
    keyboard.events = {uint8_t(0x80 | 27), 27, uint8_t(0x80 | 21), 21, uint8_t(0x80 | 23), 23};
    keyboard.trigger();
    assert(keyboard.events.empty() && keyboard.output.size() == 3);
    assert(keyboard.output[0] == 'c' && keyboard.output[1] == 0x0d && keyboard.output[2] == 'm');

    // Key down dispatches immediately; release must not duplicate.
    keyboard.output.clear();
    keyboard.events = {uint8_t(0x80 | 27)};
    keyboard.trigger();
    assert(keyboard.output.size() == 1 && keyboard.output.front() == 'c');
    keyboard.events = {27};
    keyboard.trigger();
    assert(keyboard.output.size() == 1 && keyboard.output.front() == 'c');
    keyboard.output.clear();
    keyboard.events = {uint8_t(0x80 | 27), uint8_t(0x80 | 23), 27, 23};
    keyboard.trigger(); assert(keyboard.output.size()==2 && keyboard.output[0]=='c' && keyboard.output[1]=='m');
    keyboard.output.clear();
    keyboard.events = {uint8_t(0x80 | 35), uint8_t(0x80 | 31), uint8_t(0x80 | 27), 27, 35, uint8_t(0x80 | 23), 23, 31};
    keyboard.trigger(); assert(keyboard.output.size()==2 && keyboard.output[0]=='C' && keyboard.output[1]=='M');
    keyboard.output.clear();
    keyboard.events = {uint8_t(0x80 | 11), 11, uint8_t(0x80 | 21), 21, uint8_t(0x80 | 33), 33};
    keyboard.trigger(); assert(keyboard.output.size()==3 && keyboard.output[0]==8 && keyboard.output[1]==13 && keyboard.output[2]==' ');
}
''')
    subprocess.run(["g++","-std=c++17","-DT_DECK_PRO","-Wall","-Wextra","-Werror",
                    str(base / "check.cpp"),str(base / "TDeckProKeyboard.cpp"),"-o",str(base / "check")],check=True)
    subprocess.run([str(base / "check")],check=True)
print("T-Deck Pro keyboard: rapid press/release, consecutive keys and held key verified")
