// Minimal stub of the oF API this addon uses, so the wrapper can be
// syntax-checked without an openFrameworks install. NOT a substitute for
// building against real oF.
#pragma once
#include <string>
#include <vector>
#include <memory>
#include <cmath>
#include <functional>
#include <cstdlib>
#include <algorithm>
#include <glm/vec2.hpp>
#include <glm/vec3.hpp>
#include <glm/geometric.hpp>
#define TWO_PI 6.28318530718f
#define PI 3.14159265359f
#define HALF_PI 1.57079632679f
// r, g, b, a are public members in real openFrameworks, and code sets them.
struct ofColor {
    unsigned char r = 255, g = 255, b = 255, a = 255;
    ofColor(){} ofColor(int,int,int){} ofColor(int,int,int,int){}
};
struct ofRectangle {
    ofRectangle(){} ofRectangle(float,float,float,float){}
    float getX() const {return 0;} float getY() const {return 0;}
    float getWidth() const {return 1;} float getHeight() const {return 1;}
    float getRight() const {return 1;}
    float getBottom() const {return 1;}
    bool inside(float,float) const {return false;}
};
struct ofBuffer { ofBuffer(){} void set(const std::string&){}
                  std::string getText() const {return "";} };
inline ofBuffer ofBufferFromFile(const std::string&){return ofBuffer();}
inline int ofToInt(const std::string&){return 0;}
inline void ofPushStyle(){} inline void ofPopStyle(){}
inline void ofPushMatrix(){} inline void ofPopMatrix(){}
inline void ofFill(){} inline void ofNoFill(){}
inline void ofSetColor(const ofColor&){}
inline void ofSetColor(const ofColor&,float){}
inline void ofSetColor(float,float,float){}
inline void ofSetColor(float,float,float,float){}
inline void ofSetLineWidth(float){}
inline void ofBackground(int,int,int){}
inline void ofTranslate(float,float){} inline void ofScale(float,float){}
inline void ofRotateRad(float){}
inline void ofDrawRectangle(const ofRectangle&){}
inline void ofDrawRectangle(float,float,float,float){}
inline void ofDrawTriangle(float,float,float,float,float,float){}
inline void ofDrawLine(float,float,float,float){}
inline void ofDrawCircle(float,float,float){}
inline void ofSetEscapeQuitsApp(bool){}
#define OF_KEY_BACKSPACE 8
#define OF_KEY_DEL 127
struct ofFile { static bool doesFileExist(const std::string&){return false;} };
inline float ofDegToRad(float d){return d*0.01745329f;}
inline float ofRadToDeg(float r){return r*57.2957795f;}
#define OF_KEY_ESC 27
#define OF_KEY_TAB 9
#define OF_KEY_RETURN 13
#define OF_KEY_SHIFT 0x1
#define OF_KEY_ALT 0x2
#define OF_KEY_COMMAND 0x4
#define OF_KEY_CONTROL 0x8
inline bool ofGetKeyPressed(int){return false;}
inline void ofDrawBitmapString(const std::string&,float,float){}
inline void ofBeginShape(){} inline void ofEndShape(bool){}
inline void ofVertex(float,float){}
inline void ofSetWindowTitle(const std::string&){}
inline void ofSetFrameRate(int){}
inline float ofGetElapsedTimef(){return 0.f;}
inline void ofEnableAlphaBlending(){}
// int, as openFrameworks declares them; the stub once said float, which is
// more permissive than the real thing (see the ofFileDialogResult note).
inline int ofGetWidth(){return 1024;} inline int ofGetHeight(){return 640;}
inline int ofGetScreenWidth(){return 1440;} inline int ofGetScreenHeight(){return 900;}
inline void ofSetWindowShape(int,int){}
inline void ofSetWindowPosition(int,int){}
inline void ofToggleFullscreen(){}
#define OF_TTF_MONO "mono"
class ofTrueTypeFont {
public:
    bool load(const std::string&, int, bool = true, bool = true,
              bool = false, float = 0.3f, int = 0) { return false; }
    bool isLoaded() const { return false; }
    void drawString(const std::string&, float, float) const {}
    float stringWidth(const std::string&) const { return 0.0f; }
    float getLineHeight() const { return 0.0f; }
};
inline float ofClamp(float v,float a,float b){return v<a?a:(v>b?b:v);}
inline float ofRandom(float a,float b){return (a+b)*0.5f;}
template<typename T> std::string ofToString(const T&){return "";}
template<typename T> std::string ofToString(const T&,int){return "";}
inline std::string ofToDataPath(const std::string& s){return s;}
// As real openFrameworks declares it: getPath() and getName() are NOT const.
// The first version of this stub made them const, so it accepted code that
// real openFrameworks rejects -- a const result, then getPath() -- and the
// error only appeared in Xcode. A stub must be no MORE permissive than the
// library it stands in for, or it hides exactly what it exists to catch.
class ofFileDialogResult {
public:
    std::string getName() { return fileName; }
    std::string getPath() { return filePath; }
    std::string filePath;
    std::string fileName;
    bool bSuccess = false;
};
inline ofFileDialogResult ofSystemSaveDialog(const std::string&, const std::string&){ return {}; }
inline ofFileDialogResult ofSystemLoadDialog(const std::string& = "", bool = false, const std::string& = ""){ return {}; }
inline bool ofBufferToFile(const std::string&,ofBuffer&){return true;}
// The arrows and the 3D view (round 3A-6), as openFrameworks 0.12 declares
// them: the key codes, the frame time, 3D lines and spheres, and the camera.
#define OF_KEY_LEFT 356
#define OF_KEY_UP 357
#define OF_KEY_RIGHT 358
#define OF_KEY_DOWN 359
inline double ofGetLastFrameTime(){return 1.0/60.0;}
inline void ofDrawLine(const glm::vec3&,const glm::vec3&){}
inline void ofDrawSphere(const glm::vec3&,float){}
inline void ofSetSphereResolution(int){}
class ofEasyCam {
public:
    void begin(const ofRectangle&){} void end(){}
    void setTarget(const glm::vec3&){} void setDistance(float){}
    void setControlArea(const ofRectangle&){}
    void enableMouseInput(){} void disableMouseInput(){}
    void setPosition(float,float,float){} void lookAt(const glm::vec3&){}
};
struct ofLogNotice { template<typename T> ofLogNotice& operator<<(const T&){return *this;} };
struct ofLogError { template<typename T> ofLogError& operator<<(const T&){return *this;} };
struct ofBaseApp {
    virtual ~ofBaseApp(){}
    virtual void setup(){} virtual void update(){} virtual void draw(){}
    virtual void mouseDragged(int,int,int){}
    virtual void mousePressed(int,int,int){}
    virtual void mouseReleased(int,int,int){}
    virtual void keyReleased(int){}
    virtual void mouseMoved(int,int){}
    virtual void keyPressed(int){}
};
