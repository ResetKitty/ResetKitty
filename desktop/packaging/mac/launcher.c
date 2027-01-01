/* macOS bundle entry point. Never writes state, installs software or starts a shell. */
#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include <mach-o/dyld.h>
#include <sys/syslimits.h>
#include <stdlib.h>
#include <string.h>

static int parent(char *path) {
    char *slash = strrchr(path, '/');
    if (!slash) return -1;
    slash[slash == path ? 1 : 0] = '\0';
    return 0;
}

static int join(char path[PATH_MAX], const char *base, const char *relative) {
    int length = snprintf(path, PATH_MAX, "%s/%s", base, relative);
    return length < 0 || length >= PATH_MAX;
}

int main(int argc, char **argv) {
    char path[PATH_MAX], contents[PATH_MAX], runtime[PATH_MAX], app[PATH_MAX];
    uint32_t size = sizeof(path);
    if (_NSGetExecutablePath(path, &size) || !realpath(path, contents)
            || setenv("RESETKITTY_LAUNCHER", contents, 1) || unsetenv("RESETKITTY_HOME")
            || parent(contents) || parent(contents)
            || join(runtime, contents, "Frameworks/python")
            || join(app, contents, "Resources/resetkitty/app.py")
            || join(path, runtime, "lib/tcl9.0") || setenv("TCL_LIBRARY", path, 1)
            || join(path, runtime, "lib/tk9.0") || setenv("TK_LIBRARY", path, 1)
            || join(path, contents, "Resources/cacert.pem") || setenv("SSL_CERT_FILE", path, 0))
        return 1;

    /* Avoid user site-packages, inherited Python search paths and writes to the app. */
    PyPreConfig pre;
    PyPreConfig_InitIsolatedConfig(&pre);
    pre.utf8_mode = 1;
    PyStatus status = Py_PreInitialize(&pre);
    if (PyStatus_Exception(status))
        Py_ExitStatusException(status);
    PyConfig config;
    PyConfig_InitIsolatedConfig(&config);
    config.write_bytecode = 0;
    config.site_import = 0;
    config.parse_argv = 0;
    argv[0] = app;
    status = PyConfig_SetBytesString(&config, &config.home, runtime);
    if (!PyStatus_Exception(status))
        status = PyConfig_SetBytesString(&config, &config.program_name, getenv("RESETKITTY_LAUNCHER"));
    if (!PyStatus_Exception(status))
        status = PyConfig_SetBytesString(&config, &config.run_filename, app);
    if (!PyStatus_Exception(status))
        status = PyConfig_SetBytesArgv(&config, argc, argv);
    if (!PyStatus_Exception(status))
        status = Py_InitializeFromConfig(&config);
    PyConfig_Clear(&config);
    if (PyStatus_Exception(status))
        Py_ExitStatusException(status);
    return Py_RunMain();
}
