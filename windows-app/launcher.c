#include <windows.h>
#include <stdlib.h>

/* Start-menu clicks were launching pythonw with no lasting window and no error.
   This launcher starts the app and, if it exits immediately, shows the code. */

static void fail(const char *text) {
    MessageBoxA(NULL, text, "ADHA Pro", MB_ICONERROR | MB_OK);
}

int WINAPI WinMain(HINSTANCE instance, HINSTANCE previous, LPSTR command, int show) {
    char self[MAX_PATH];
    char dir[MAX_PATH];
    char python[MAX_PATH];
    char script[MAX_PATH];
    char cmdline[MAX_PATH * 3];
    char message[1200];
    char local[MAX_PATH];
    STARTUPINFOA startup;
    PROCESS_INFORMATION process;
    DWORD code = 0;
    DWORD waited;
    char *slash;
    (void)instance;
    (void)previous;
    (void)command;
    (void)show;

    if (!GetModuleFileNameA(NULL, self, MAX_PATH)) {
        fail("Could not find the ADHA Pro install folder.");
        return 1;
    }
    lstrcpyA(dir, self);
    slash = strrchr(dir, '\\');
    if (slash) {
        *slash = '\0';
    }
    wsprintfA(python, "%s\\Python\\pythonw.exe", dir);
    wsprintfA(script, "%s\\ADHA_Pro.launch.pyw", dir);
    if (GetFileAttributesA(python) == INVALID_FILE_ATTRIBUTES || GetFileAttributesA(script) == INVALID_FILE_ATTRIBUTES) {
        wsprintfA(message, "The install is incomplete.\n\nMissing:\n%s", python);
        fail(message);
        return 1;
    }
    wsprintfA(cmdline, "\"%s\" \"%s\"", python, script);
    ZeroMemory(&startup, sizeof(startup));
    startup.cb = sizeof(startup);
    ZeroMemory(&process, sizeof(process));
    if (!CreateProcessA(NULL, cmdline, NULL, NULL, FALSE, 0, NULL, dir, &startup, &process)) {
        wsprintfA(message, "Could not start ADHA Pro.\nError %lu\n%s", GetLastError(), python);
        fail(message);
        return 1;
    }
    waited = WaitForSingleObject(process.hProcess, 2500);
    if (waited == WAIT_TIMEOUT) {
        CloseHandle(process.hThread);
        CloseHandle(process.hProcess);
        return 0;
    }
    GetExitCodeProcess(process.hProcess, &code);
    CloseHandle(process.hThread);
    CloseHandle(process.hProcess);
    local[0] = '\0';
    GetEnvironmentVariableA("LOCALAPPDATA", local, MAX_PATH);
    if (code == 0) {
        wsprintfA(message, "ADHA Pro opened and closed immediately (exit code 0).\n\nLog:\n%s\\ADHA\\startup-error.log\n%s\\ADHA_Pro.launch.pyw.log", local, getenv("APPDATA") ? getenv("APPDATA") : "%APPDATA%");
    } else {
        wsprintfA(message, "ADHA Pro exited with code %lu.\n\nLog:\n%s\\ADHA\\startup-error.log", code, local);
    }
    fail(message);
    return (int)code;
}
