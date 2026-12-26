/* SHURAI one-click launcher. Opens only the shipped sibling run_shurai.bat.
   No downloads, telemetry, elevation, or system modifications in this EXE. */
typedef unsigned short WCHAR;
typedef unsigned int DWORD;
typedef long long INTPTR;
typedef void *HANDLE;
extern DWORD (*__imp_GetModuleFileNameW)(HANDLE,WCHAR*,DWORD);
extern DWORD (*__imp_GetFileAttributesW)(const WCHAR*);
extern void (*__imp_ExitProcess)(DWORD);
extern INTPTR (*__imp_ShellExecuteW)(HANDLE,const WCHAR*,const WCHAR*,const WCHAR*,const WCHAR*,int);
extern int (*__imp_MessageBoxW)(HANDLE,const WCHAR*,const WCHAR*,unsigned int);
static WCHAR path[32768], folder[32768];
static const WCHAR title[]=L"SHURAI";
static const WCHAR script[]=L"run_shurai.bat";
void entry(void) {
  DWORD n=__imp_GetModuleFileNameW(0,path,32768),i,j;
  if (!n || n>=32768) goto error;
  for(i=n; i>0 && path[i-1]!=92 && path[i-1]!=47; --i) {}
  if (!i || i+sizeof(script)/sizeof(WCHAR)>=32768) goto error;
  for(j=0;j<i;j++) folder[j]=path[j];
  folder[i]=0;
  for(j=0;j<sizeof(script)/sizeof(WCHAR);j++) path[i+j]=script[j];
  if (__imp_GetFileAttributesW(path)==0xffffffffU) goto error;
  if (__imp_ShellExecuteW(0,L"open",path,0,folder,1)<=32) goto error;
  __imp_ExitProcess(0);
error:
  __imp_MessageBoxW(0,L"Extract the entire SHURAI ZIP first, then keep SHURAI.exe and run_shurai.bat together. If launch still fails, double-click run_shurai.bat directly.",title,0x10);
  __imp_ExitProcess(1);
}
