"""Follow the actual Apps settings dispatch and callbacks for the T-Deck display rate."""
import subprocess
import tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[1] / 'meshtastic-radiacode/src/graphics'
menu = (root / 'draw/MenuHandler.cpp').read_text()
touch = (root / 'TouchUI.cpp').read_text()
screen = (root / 'Screen.cpp').read_text()

def definition(source, signature):
    start = source.index(signature)
    return source[start:source.index('\n}', start) + 2]

dispatch = screen[screen.index('case TouchUI::Settings:'):screen.index('case TouchUI::Radio:', screen.index('case TouchUI::Settings:'))]
refresh_state = touch[touch.index('constexpr uint8_t refreshSeconds'):touch.index('constexpr uint8_t launcherApps')]
with tempfile.TemporaryDirectory() as folder:
    temp = Path(folder)
    code = r'''
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <cassert>
#include <string>
#define T_DECK_PRO 1
#define HAS_WIFI 1
struct Preferences {
    static inline bool writable = true;
    static inline uint8_t stored = 2;
    bool begin(const char*, bool readOnly) { return readOnly || writable; }
    uint8_t getUChar(const char*, uint8_t) { return stored; }
    size_t putUChar(const char*, uint8_t x) { stored=x; return 1; }
};
namespace graphics::TouchUI {
enum {Settings=1};
''' + refresh_state + definition(touch, 'uint8_t backgroundRefreshSeconds()') + '\n' + definition(touch, 'bool cycleRefreshInterval()') + r'''
}
namespace TouchUI = graphics::TouchUI;
struct BannerOverlayOptions {
    const char *message; const char **optionsArrayPtr; const int *optionsEnumPtr;
    int optionsCount; void (*bannerCallback)(int);
};
struct Display {
    BannerOverlayOptions banner{}; std::string error;
    void showOverlayBanner(BannerOverlayOptions b) { banner=b; }
    void showSimpleBanner(const char* msg, int) { error=msg; }
    void runNow() {}
    bool select(const std::string& label) {
        for(int i=0;i<banner.optionsCount;i++)
            if (label==banner.optionsArrayPtr[i]) { banner.bannerCallback(banner.optionsEnumPtr[i]); return true; }
        return false;
    }
} display;
auto *screen=&display;
enum class ScreenResolution {Normal, UltraLow}; auto currentResolution=ScreenResolution::Normal;
bool test_enabled=false; int test_count=0;
namespace menuHandler {
enum {NoMenu,ScreenOptionsMenu,BuzzerModeMenuPicker,PowerMenu,TestMenu,BluetoothToggleMenu,WifiToggleMenu,
      BrightnessPicker,TftColorMenuPicker,FrameToggles,DisplayUnits,MessageBubblesMenu,SystemBaseMenu};
int menuQueue=NoMenu;
void systemBaseMenu();void screenOptionsMenu();
}
''' + definition(menu, 'void menuHandler::systemBaseMenu()') + '\n' + definition(menu, 'void menuHandler::screenOptionsMenu()') + r'''
void openApp(int app) { switch(app) {
''' + dispatch + r'''
default: assert(false); } }
int main() {
    openApp(TouchUI::Settings);
    assert(screen->select("Display Options") && menuHandler::menuQueue==menuHandler::ScreenOptionsMenu);
    for(unsigned seconds : {15u,30u,2u,5u}) {
        menuHandler::screenOptionsMenu();
        assert(screen->select("E-ink refresh: "+std::to_string(seconds)+" s"));
        assert(menuHandler::menuQueue==menuHandler::ScreenOptionsMenu);
    }
    assert(TouchUI::backgroundRefreshSeconds()==15 && Preferences::stored==2);
    Preferences::writable=false;menuHandler::screenOptionsMenu();
    assert(screen->select("E-ink refresh: 15 s") && screen->error=="Refresh setting not saved");
}
'''
    (temp/'check.cpp').write_text(code)
    subprocess.run(['g++','-std=c++17',str(temp/'check.cpp'),'-o',str(temp/'check')],check=True)
    subprocess.run([str(temp/'check')],check=True)
print('System settings: Apps > Settings > Display Options opens the single saved E-ink refresh control; cycle and write failures passed')
