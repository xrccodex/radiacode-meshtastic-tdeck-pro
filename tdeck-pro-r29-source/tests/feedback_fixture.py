def install_feedback_stub(base, radio):
    target = base / 'radiacode/Feedback.h'
    target.parent.mkdir(exist_ok=True)
    target.write_text((radio / 'Feedback.h').read_text() + """
namespace radiacode::feedback {
inline Level currentLight=Level::Min;
inline unsigned keys=0,toggles=0,tests=0,doseFlashes=0;
inline bool available=true,saveDose=true,flashesOn=true;
inline bool doseFlashEnabled(){return flashesOn;}
inline bool toggleDoseFlash(){if(!saveDose)return false;flashesOn=!flashesOn;return true;}
inline void doseAlert(){if(flashesOn)++doseFlashes;}
inline void keyPressed(){++keys;} inline void toggleLight(){++toggles;} inline void setManualLight(bool){}
inline bool testLight(){++tests;return available;}
inline Level lightLevel(){return currentLight;}
inline bool cycleLightLevel(){currentLight=Level((int(currentLight)+1)%3);return true;}
}
""")
