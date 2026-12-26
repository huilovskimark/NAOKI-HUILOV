#include <windows.h>
#include <wchar.h>
int wmain(void){
 wchar_t exe[32768],cmd[32768],py[32768],dir[32768];
 DWORD n=GetModuleFileNameW(NULL,exe,32768);
 if(!n||n>31000)return 1;
 GetWindowsDirectoryW(dir,32768);
 swprintf(py,32768,L"%ls\\py.exe",dir);
 if(GetFileAttributesW(py)==INVALID_FILE_ATTRIBUTES){
   if(!GetEnvironmentVariableW(L"LOCALAPPDATA",dir,32768))return 1;
   swprintf(py,32768,L"%ls\\Programs\\Python\\Launcher\\py.exe",dir);
 }
 swprintf(cmd,32768,L"\"%ls\" -3 -I \"%ls\"",py,exe);
 STARTUPINFOW si={0};si.cb=sizeof(si);PROCESS_INFORMATION pi={0};
 if(!CreateProcessW(py,cmd,NULL,NULL,FALSE,0,NULL,NULL,&si,&pi)){
 MessageBoxW(NULL,L"Install Python 3.11+ for Windows with the Python Launcher (py.exe) and Tcl/Tk. Then open Graphite again.",L"HUILOV Graphite",MB_ICONINFORMATION);return 1;}
 WaitForSingleObject(pi.hProcess,INFINITE);DWORD rc=1;GetExitCodeProcess(pi.hProcess,&rc);
 CloseHandle(pi.hProcess);CloseHandle(pi.hThread);
 if(rc)MessageBoxW(NULL,L"Graphite could not start. Check Python 3.11+ and the local Graphite directory.",L"HUILOV Graphite",MB_ICONWARNING);
 return rc;
}
