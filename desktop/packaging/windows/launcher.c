/* Native x64 GUI entry point. The runtime and all paths travel with this EXE. */
#define WIN32_LEAN_AND_MEAN
#define UNICODE
#include <windows.h>
#include <shellapi.h>

#define CAP 32768
static WCHAR exe[CAP], root[CAP], path[CAP], script[CAP];
typedef int (__cdecl *PythonMain)(int, WCHAR **);

static WCHAR *relative(WCHAR *buf, const WCHAR *suffix) {
    return lstrcatW(lstrcpyW(buf, root), suffix);
}
static void fail(void) {
    MessageBoxW(NULL, L"Please extract the entire ResetKitty ZIP to a writable folder, then open ResetKitty.exe again.",
                L"ResetKitty", MB_OK | MB_ICONERROR);
    ExitProcess(1);
}

void WinMainCRTStartup(void) {
    /* A GUI process launched by Explorer may have no valid console handles. */
    /* The CRT may already hold inherited, unusable streams on GUI launch.
       Redirect its descriptors, too, before Py_Main initializes sys.std*. */
    HMODULE crt = LoadLibraryExW(L"ucrtbase.dll", NULL, LOAD_LIBRARY_SEARCH_SYSTEM32);
    if (!crt) fail();
    int (__cdecl *openfile)(const WCHAR*,int,...) =
        (void *)GetProcAddress(crt, "_wopen");
    int (__cdecl *dupfile)(int,int) = (void *)GetProcAddress(crt, "_dup2");
    int (__cdecl *closefile)(int) = (void *)GetProcAddress(crt, "_close");
    if (!openfile || !dupfile || !closefile) fail();
    int fd = openfile(L"NUL", 0x8002); /* _O_BINARY | _O_RDWR */
    if (fd < 0) fail();
    for (int i = 0; i < 3; ++i) if (fd != i && dupfile(fd, i)) fail();
    if (fd > 2) closefile(fd);
    DWORD n = GetModuleFileNameW(NULL, exe, CAP);
    if (!n || n > CAP-100) fail();
    lstrcpyW(root, exe);
    while (n && root[n-1] != L'\\') --n;
    if (!n) fail();
    root[n == 3 ? n : n-1] = 0;
    if (!SetCurrentDirectoryW(root) ||
        !SetEnvironmentVariableW(L"RESETKITTY_LAUNCHER", exe) ||
        !SetEnvironmentVariableW(L"RESETKITTY_HOME", root) ||
        !SetEnvironmentVariableW(L"TCL_LIBRARY", relative(path, L"\\runtime\\tcl\\tcl8.6")) ||
        !SetEnvironmentVariableW(L"TK_LIBRARY", relative(path, L"\\runtime\\tcl\\tk8.6")) ||
        GetFileAttributesW(relative(script, L"\\resetkitty\\app.py")) == INVALID_FILE_ATTRIBUTES)
        fail();

    HMODULE dll = LoadLibraryExW(relative(path, L"\\runtime\\python313.dll"), NULL,
                                 LOAD_LIBRARY_SEARCH_DLL_LOAD_DIR | LOAD_LIBRARY_SEARCH_SYSTEM32);
    if (!dll) fail();
    PythonMain run = (PythonMain)GetProcAddress(dll, "Py_Main");
    if (!run) fail();
    int argc = 0;
    LPWSTR *argv = CommandLineToArgvW(GetCommandLineW(), &argc);
    BOOL startup = argv && argc == 2 && !lstrcmpW(argv[1], L"--startup");
    if (argv) LocalFree(argv);
    WCHAR *args[] = {exe, L"-I", L"-B", L"-X", L"utf8", script, startup ? L"--startup" : NULL, NULL};
    int result = run(startup ? 7 : 6, args);
    if (result && !startup)
        MessageBoxW(NULL, L"ResetKitty could not start. Please extract a fresh copy of the complete ZIP.",
                    L"ResetKitty", MB_OK | MB_ICONERROR);
    ExitProcess((UINT)result);
}
