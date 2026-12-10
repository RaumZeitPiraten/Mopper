#include "pm_depth_host.h"
#include <cassert>
#include <chrono>
#include <fstream>
#include <iostream>
#include <thread>
int main(){
 using namespace std::chrono_literals;
 assert(pm_depth_host::available());
 auto& job=pm_depth_host::setup();
 auto begin=std::chrono::steady_clock::now();
 assert(job.start()&&job.running());
 assert(!job.start());
 assert(std::chrono::steady_clock::now()-begin<200ms);
 for(int i=0;i<250&&job.running();i++){std::this_thread::sleep_for(10ms);job.poll();}
 assert(!job.running()&&job.result==0&&pm_depth_host::ai_installed());
 std::ifstream log(job.log());std::string content((std::istreambuf_iterator<char>(log)),{});
 assert(content.find("mock successful setup")!=std::string::npos);
 // Check error path, not just success.
 std::ofstream script(std::filesystem::path(pm_depth_host::api().dir)/"KI_Aktivieren.sh");
 script<<"echo fixture-failure >&2\nexit 3\n";script.close();
 assert(job.start());
 for(int i=0;i<250&&job.running();i++){std::this_thread::sleep_for(10ms);job.poll();}
 assert(!job.running()&&job.result==1);
 std::ifstream error(job.log());std::string err((std::istreambuf_iterator<char>(error)),{});
 assert(err.find("fixture-failure")!=std::string::npos);
 std::cout<<"Background install: duplicate guard, progress, success, failure, log OK (mock script)\n";
}
