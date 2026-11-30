from pathlib import Path
import tempfile,subprocess,os,shutil
root=Path(__file__).resolve().parents[1]/'meshtastic-radiacode/src/radiacode'
with tempfile.TemporaryDirectory() as folder:
 p=Path(folder);(p/'card').mkdir();(p/'mesh').mkdir()
 stubs={
 'configuration.h':'''#pragma once
#include <cstdint>
#include <cstring>
#include <cassert>
#define T_DECK_PRO 1
#define SDCARD_CS 1
inline uint32_t now=1000;inline uint32_t millis(){return now;}
inline bool inserted=true,mountable=true;
inline unsigned sector=1,formats=0,checks=0;inline int fatResult=0;
''',
 'FSCommon.h':'inline bool mountTrackCard(){return inserted&&mountable;}\n',
 'TrackRecorder.h':'''#pragma once
namespace radiacode {enum class TrackState {Idle,Recording,Exporting};struct TrackStatus {TrackState state=TrackState::Idle;};inline TrackStatus track;inline const TrackStatus&trackStatus(){return track;}inline int refreshes=0;inline bool erasedCache=false;inline void refreshTrackCard(bool erased){++refreshes;erasedCache=erased;}}
''',
 'SPILock.h':'inline int spiLock=0;namespace concurrency {struct LockGuard {LockGuard(int){}};}\n',
 'SPI.h':'inline int SPI=0;\n',
 'SD.h':'struct SDClass {void end(){}uint64_t totalBytes(){return 64000000000ULL;}uint64_t usedBytes(){return 1024;}};inline SDClass SD;\n',
 'sd_diskio.h':'''#pragma once
inline uint8_t sdcard_init(int,int*,int){return inserted?0:255;}inline void sdcard_uninit(uint8_t){}
inline bool sd_read_raw(uint8_t,uint8_t*bytes,int){memset(bytes,sector,512);return inserted;}
inline uint32_t sdcard_num_sectors(uint8_t){return 125000000;}
''',
 'diskio.h':'#define STA_NOINIT 1\ninline unsigned disk_initialize(uint8_t){return inserted?0:STA_NOINIT;}\n',
 'ff.h':'''#pragma once
using DWORD=uint32_t;using FRESULT=int;constexpr int FR_OK=0,FM_FAT32=2;
struct Part {uint8_t drive,part;};inline Part VolToPart[1]={{0,0}};
inline FRESULT f_fdisk(uint8_t,DWORD*parts,void*){assert(parts[0]==100&&parts[1]==0);++formats;return fatResult;}
inline FRESULT f_mkfs(const char*,unsigned type,unsigned unit,void*,unsigned size){assert(type==FM_FAT32&&unit==32768&&size==4096);assert(VolToPart[0].part==1);mountable=true;sector=2;return fatResult;}
''',
 'mesh/Throttle.h':'struct Throttle {static bool isWithinTimespanMs(uint32_t t,uint32_t p){return now-t<p;}};\n',
 'esp_system.h':'inline unsigned esp_random(){return ++checks;}\n',
 }
 for name,s in stubs.items():(p/name).write_text(s)
 shutil.copy(root/'Storage.h',p/'Storage.h')
 (p/'Storage.cpp').write_text((root/'Storage.cpp').read_text().replace('/sd/',str(p/'card')+'/'))
 (p/'test.cpp').write_text(r'''
#include "Storage.cpp"
#include <string>
using namespace radiacode;using namespace radiacode::storage;
void tickLater(){now+=1100;tick();}
int main(){
 check();assert(busy());tick();assert(busy());tickLater();assert(!busy()&&status().detected&&status().writable&&status().capacity==64000000000ULL);
 auto fingerprint=status().fingerprint;assert(!format(fingerprint+1));
 track.state=TrackState::Recording;assert(!format(fingerprint));check();assert(!busy());track.state=TrackState::Idle;
 mountable=false;check();tickLater();assert(status().detected&&!status().mounted);
 fingerprint=status().fingerprint;assert(format(fingerprint));tick();assert(formats==0&&busy());
 tickLater();assert(formats==1&&status().writable&&erasedCache&&VolToPart[0].part==0);
 assert(format(status().fingerprint));sector=3;tickLater();assert(formats==1&&!status().mounted&&std::string(status().message).find("Card changed")==0);
 check();tickLater();fatResult=7;assert(format(status().fingerprint));tickLater();assert(!status().mounted&&!busy()&&std::string(status().message).find("Format failed")==0);
 inserted=false;check();tickLater();assert(!status().detected&&!status().writable&&!format(123));
 puts("SD: 64 GB accounting, mount/write check, confirmation identity, recording/job exclusion, FAT32 parameters and failure reporting passed");
}
''')
 subprocess.run(['g++','-std=c++17','-fsanitize=address,undefined','-I'+str(p),str(p/'test.cpp'),'-o',str(p/'test')],check=True)
 subprocess.run([str(p/'test')],check=True,env={**os.environ,'ASAN_OPTIONS':'detect_leaks=0'})
