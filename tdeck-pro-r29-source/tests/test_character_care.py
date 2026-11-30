"""Run the real character progress code against a restartable, file-backed NVS substitute."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
from care_fixture import install_care_platform, install_file_preferences

src = Path(__file__).resolve().parents[1] / 'meshtastic-radiacode/src/radiacode'
with TemporaryDirectory() as folder:
    work = Path(folder)

    def write(name, contents):
        dest = work / name
        dest.parent.mkdir(exist_ok=True, parents=True)
        dest.write_text(contents)

    write('configuration.h', '#pragma once\n#define T_DECK_PRO 1\n#include <cstdint>\ninline uint32_t now=1000;\n')
    install_care_platform(write)
    install_file_preferences(write)
    write('check.cpp', r'''
#include "CharacterCare.h"
#include "gps/RTC.h"
#include "esp_timer.h"
#include "Preferences.h"
#include <cassert>
#include <string>
#include <thread>
#include <vector>
using namespace radiacode::care;
constexpr uint32_t day=86400, start=20000u*day;
void expect(Stats s, unsigned days, uint32_t pats, bool saved=true){
    assert(s.available && s.days==days && s.pats==pats && s.saved==saved);
}
int main(int argc,char**argv){
    assert(argc==2);std::string mode=argv[1];localEpoch=start+100;
    auto browse=[](int id){return visit(id,Interaction::Browse);};
    auto meet=[](int id){return visit(id,Interaction::Meet);};
    auto pat=[](int id){return visit(id,Interaction::Pat);};
    if(mode=="first"){
        Preferences::online=false;assert(!browse(0).available);
        Preferences::online=true;assert(!browse(0).available);
        now+=5000;expect(browse(0),0,0);assert(Preferences::writes==0);
        expect(meet(0),1,0);expect(pat(0),1,1);
        for(unsigned n=0;n<50;++n){expect(browse(0),1,1);expect(meet(0),1,1);}
        assert(Preferences::writes==2);
        expect(meet(1),1,0);expect(browse(8),0,0);
        localEpoch+=2*day;expect(browse(0),3,1);expect(browse(1),3,0);
        localEpoch-=2*day;expect(browse(0),3,1);
        Preferences::writable=false;expect(pat(0),3,2,false);expect(pat(0),3,3,false);
        Preferences::writable=true;expect(browse(0),3,3,false);
        now+=5000;expect(browse(0),3,3);
        for(unsigned i=1;i<=15;++i)expect(pat(8),1,i);
        assert(!std::filesystem::exists("c4"));
    }else if(mode=="restart"){
        localEpoch=0;expect(browse(0),3,3);expect(browse(1),3,0);expect(browse(8),1,15);
        expect(browse(2),0,0);assert(Preferences::writes==0);
        localEpoch=start+6*day+5;expect(browse(0),7,3);expect(browse(1),7,0);
        std::vector<std::thread> writers;
        for(unsigned i=0;i<4;++i)writers.emplace_back([&](){for(unsigned n=0;n<8;++n)pat(0);});
        for(auto &th:writers)th.join();
        expect(browse(0),7,35);expect(browse(1),7,0);
        assert(!std::filesystem::exists("c2") && !std::filesystem::exists("c4"));
    }else if(mode=="offline"){
        localEpoch=0;expect(meet(5),1,0);expect(pat(5),1,1);
        now+=120000;localEpoch=start+40;expect(browse(5),2,1);
        localEpoch=0;expect(meet(7),1,0);
        uptimeOffset+=2LL*day*1000000;expect(browse(7),3,0);
        localEpoch=start+2*day+50;expect(browse(7),3,0);
        localEpoch+=day;expect(browse(7),4,0);
    }else if(mode=="limits"){
        assert(!browse(99).available);
        std::ofstream("c3",std::ios::binary).write("?",1);
        assert(!pat(3).available && std::filesystem::file_size("c3")==1);
        uint32_t max=UINT32_MAX;uint16_t data[]={20000,1};
        std::ofstream file("c6",std::ios::binary);
        file.write(reinterpret_cast<const char*>(&max),4).write(reinterpret_cast<const char*>(data),4);file.close();
        expect(pat(6),1,UINT32_MAX);assert(Preferences::writes==0);
    }else if(mode=="upgrade"){
        assert(selectedId()==0);assert(select(6) && selectedId()==6);
        assert(browse(6).peakDoseRateUSvH<0 && browse(6).pats==UINT32_MAX);
        recordDoseRate(6,0.0f);assert(browse(6).peakDoseRateUSvH==0 && browse(6).pats==UINT32_MAX);
        assert(std::filesystem::file_size("c6")==32);
        recordDoseRate(6,9.125f);const auto writes=Preferences::writes;
        for(float v:{9.125f,0.28f,1.7f,-1.0f,INFINITY,NAN})recordDoseRate(6,v);
        assert(browse(6).peakDoseRateUSvH==9.125f && Preferences::writes==writes);
        Preferences::writable=false;assert(!select(5) && selectedId()==6);
        recordDoseRate(6,13.125f);assert(!browse(6).saved && browse(6).peakDoseRateUSvH==13.125f);
        Preferences::writable=true;now+=5000;assert(browse(6).saved);
        assert(select(7));recordDoseRate(7,.25f);assert(browse(7).peakDoseRateUSvH==.25f);
        assert(!select(4) && !select(90) && selectedId()==7);
    }else if(mode=="r20-restart"){
        assert(selectedId()==7 && browse(7).peakDoseRateUSvH==.25f);
        assert(browse(6).peakDoseRateUSvH==13.125f && browse(6).pats==UINT32_MAX);
        assert(browse(0).pats==35 && browse(0).peakDoseRateUSvH<0);
    }else if(mode=="pending"){
        Preferences::online=false;recordDoseRate(2,7.25f);
        Preferences::online=true;now+=5000;recordDoseRate(2,.125f);
        assert(browse(2).peakDoseRateUSvH==7.25f && browse(2).saved);
    }else if(mode=="distance"){
        struct R20 { uint32_t pats; uint16_t firstDay,days; float peak; };
        static_assert(sizeof(R20)==12);
        const R20 legacy{14,20000,1,7.5f};
        std::ofstream("c3",std::ios::binary).write(reinterpret_cast<const char*>(&legacy),sizeof(legacy));
        auto old=browse(3);expect(old,1,14);assert(old.peakDoseRateUSvH==7.5f && old.trackMetres==0);
        assert(std::filesystem::file_size("c3")==12 && select(3));
        const Owner original=trackOwner();assert(original.id==3 && original.generation==0);
        const auto writes=Preferences::writes;
        previewDistance(original,12345,1250.25);
        assert(browse(3).trackMetres==1250.25 && writes==Preferences::writes);
        assert(saveDistance(original,12345,1250.25) && saveDistance(original,12345,1250.25));
        assert(std::filesystem::file_size("c3")==32 && browse(3).trackMetres==1250.25 && writes+1==Preferences::writes);
        assert(select(7));const auto other=browse(7);
        auto observation=esp_timer_get_time();++now;
        Preferences::writable=false;assert(!reset(3));
        assert(browse(3).trackMetres==1250.25 && browse(3).pats==14);
        Preferences::writable=true;previewDistance(original,12346,100);assert(browse(3).trackMetres==1350.25);
        assert(reset(3));expect(browse(3),0,0);assert(browse(3).trackMetres==0 && browse(3).peakDoseRateUSvH<0);
        assert(saveDistance(original,12346,100));previewDistance(original,12347,29);
        recordDoseRate(3,99.0f,observation);expect(browse(3),0,0);assert(browse(3).peakDoseRateUSvH<0 && browse(3).trackMetres==0);
        assert(selectedId()==7 && browse(7).peakDoseRateUSvH==other.peakDoseRateUSvH && browse(7).days==other.days);
        assert(!reset(4) && !reset(45));assert(select(3));
        const auto fresh=trackOwner();assert(fresh.id==3 && fresh.generation==1);
        recordDoseRate(3,.125f,esp_timer_get_time()+100);expect(browse(3),1,0);
        assert(saveDistance(fresh,12347,840.625));
    }else if(mode=="restart-distance"){
        const auto snapshot=browse(3);expect(snapshot,1,0);
        assert(snapshot.trackMetres==840.625 && snapshot.peakDoseRateUSvH==.125f);
        assert(selectedId()==3 && trackOwner().generation==1);
        assert(saveDistance(trackOwner(),12347,840.625) && browse(3).trackMetres==840.625);
        assert(browse(7).peakDoseRateUSvH==.25f);
    }else return 2;
}
''')
    binary=work/'care'
    subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-pthread','-I'+str(work),'-I'+str(src),
                    str(src/'CharacterCare.cpp'),str(work/'check.cpp'),'-o',str(binary)],check=True)
    for phase in ('first','restart','offline','limits','upgrade','r20-restart','pending','distance','restart-distance'):
        subprocess.run([str(binary),phase],cwd=work,check=True)
    print('Character care: independent counters, restart, idempotent visits, midnight, offline time, clock rollback, write retry, corruption, saturation and concurrent pats passed')
    print('r20 character peaks: legacy 8-byte records, separate persistent peaks, restart, rejected selection, failed storage retry and valid zero passed')
    print('r21 character history: r19/r20 migration, live and durable metres, scoped confirmed reset, stale observations and restart passed')
