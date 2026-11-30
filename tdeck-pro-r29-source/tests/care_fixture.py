"""Clock, mutex and small byte values for the T-Deck character progress tests."""
def install_care_platform(write):
    write('gps/RTC.h',r'''
#pragma once
#include "configuration.h"
enum RTCQuality { RTCQualityDevice = 1 };
inline uint32_t localEpoch = 1800000000, utcEpoch = 0;
inline uint32_t getValidTime(RTCQuality, bool local){return local ? localEpoch : utcEpoch;}
''')
    write('esp_timer.h',r'''
#pragma once
#include "configuration.h"
inline int64_t uptimeOffset = 0;
inline int64_t esp_timer_get_time(){return int64_t(now) * 1000 + uptimeOffset;}
''')
    write('concurrency/LockGuard.h',r'''
#pragma once
#include <mutex>
namespace concurrency {using Lock=std::mutex;struct LockGuard{
  std::lock_guard<std::mutex> held;
  explicit LockGuard(Lock* lock):held(*lock){}
};}
''')

def extend_ui_preferences(path):
    source=path.read_text().replace('#include <cstdint>', '#include <cstdint>\n#include <cstring>\n#include <map>\n#include <string>\n#include <vector>')
    source=source.replace('inline static bool writable = true;',r'''
  inline static bool writable=true;
  inline static std::map<std::string,std::vector<uint8_t>> stats;
  bool isKey(const char* key){return stats.count(key)>0;}
  size_t getBytesLength(const char* key){return stats.at(key).size();}
  size_t getBytes(const char* key,void* dst,size_t size){auto& bytes=stats.at(key);if(bytes.size()!=size)return 0;memcpy(dst,bytes.data(),size);return size;}
  size_t putBytes(const char* key,const void* data,size_t size){if(!writable)return 0;auto* first=(const uint8_t*)data;stats[key]={first,first+size};return size;}
''')
    path.write_text(source)

def install_file_preferences(write):
    write('Preferences.h', r'''
#pragma once
#include <cassert>
#include <cstring>
#include <cmath>
#include <filesystem>
#include <fstream>
struct Preferences {
    inline static bool online=true, writable=true;
    inline static unsigned writes=0;
    inline static const char *blockedKey=nullptr;
    bool begin(const char *name, bool ro){assert(!ro && (!std::strcmp(name,"rc-friends") || !std::strcmp(name,"rc-display")));return online;}
    uint8_t getUChar(const char* key,uint8_t fallback){std::ifstream file(key,std::ios::binary);return file?uint8_t(file.get()):fallback;}
    size_t putUChar(const char* key,uint8_t value){if(!writable)return 0;std::ofstream file(key,std::ios::binary);file.put(value);return file?1:0;}
    bool isKey(const char *key){return std::filesystem::exists(key);}
    size_t getBytesLength(const char *key){return std::filesystem::file_size(key);}
    size_t getBytes(const char *key, void *dst, size_t len){
        std::ifstream file(key,std::ios::binary);
        file.read(static_cast<char*>(dst),len);return file.gcount();
    }
    size_t putBytes(const char *key, const void *src, size_t len){
        if(!writable || (blockedKey && !std::strcmp(blockedKey,key)))return 0;
        std::ofstream file(key,std::ios::binary);
        file.write(static_cast<const char*>(src),len);++writes;return file.good()?len:0;
    }
};
''')
