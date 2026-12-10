#include "../pm_preview_gesture.h"
#include <cassert>
using namespace pm_preview_gesture;
int main(){
 Point o;
 assert(map({10,10},{10,10},{25,40},{25,40},false,{30,40},o));assert(o.x==45&&o.y==70);
 // scale 2, turn 90 degrees, move centroid by (10,10).
 assert(map({0,0},{10,0},{15,0},{15,20},true,{5,5},o));assert(o.x==5&&o.y==10);
 assert(!map({0,0},{0,0},{15,0},{15,20},true,{5,5},o));
 assert(!map({0,0},{10,0},{0,0},{1000,0},true,{5,5},o));
}
