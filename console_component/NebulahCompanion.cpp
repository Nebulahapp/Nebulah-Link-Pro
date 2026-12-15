#include <xtl.h>
#include <string.h>
#include "Detours.h"

extern "C" LONG XexGetModuleHandle(const char* name, HANDLE* module);
extern "C" LONG XexGetProcedureAddress(HANDLE module, DWORD ordinal, void** address);
extern "C" LONG XexLoadImage(const char* path, DWORD flags, DWORD minimumVersion, HANDLE* module);
extern "C" DWORD XexUnloadImage(HANDLE module);
extern "C" BOOL NTAPI MmIsAddressValid(PVOID address);

namespace {
const DWORD kProtocol = 0x4E424C04;
const DWORD kInvalid = 0xB001;
const DWORD kAlreadyLoaded = 0xB002;
const DWORD kFull = 0xB003;
const DWORD kNotManaged = 0xB004;
const DWORD kReleaseUncertain = 0xB005;
const DWORD kAlreadyReleased = 0xB006;
const DWORD kRefCountUnsupported = 0xB007;
const DWORD kInputUnsupported = 0xB101;
const DWORD kInputBusy = 0xB102;
const DWORD kInputNotObserved = 0xB104;
const DWORD kInputBindFailed = 0xB105;
const unsigned kCapacity = 32;

struct Slot { HANDLE handle; char name[129]; bool released; bool forceAttempted; };
Slot slots[kCapacity] = {};
CRITICAL_SECTION guard;
CRITICAL_SECTION inputGuard;
CRITICAL_SECTION inputLifecycle;
Detour inputDetour;
volatile LONG inputActive = 0;
volatile LONG inputBusy = 0;
volatile LONG inputCalls = 0;
volatile LONG inputButtons = 0;
volatile LONG inputObserved = 0;
volatile LONG virtualBound = 0;
volatile LONG inputDisabled = 0;
BYTE virtualUser = 0xFF;
const DWORD kInputPrologue[] = {0x7D8802A6, 0x4803BED1, 0x9421FF60, 0x3BC00000};
const DWORD kBindPrologue[] = {0x7C8B2378, 0x7CA42B78, 0x54CA063F};
const DWORD kBindAddress = 0x816D9060; // XAM 17559 retail; verified again before each first hook.
typedef int (*BindDevice)(DWORD, DWORD, BYTE, bool, BYTE*);

bool AddressRangeValid(const void* address, size_t size)
{
    if (!address || !size) return false;
    const DWORD first = reinterpret_cast<DWORD>(address);
    if (first > 0xFFFFFFFFu - static_cast<DWORD>(size - 1)) return false;
    return MmIsAddressValid(const_cast<void*>(address)) != FALSE &&
        MmIsAddressValid(reinterpret_cast<void*>(first + static_cast<DWORD>(size - 1))) != FALSE;
}

// shortcut: virtual input covers XAM state only; extend game paths after an isolated hardware trial.
DWORD InputStateHook(DWORD user, DWORD flags, XINPUT_STATE* state)
{
    EnterCriticalSection(&inputGuard);
    InterlockedIncrement(&inputCalls);
    DWORD result = ERROR_NOT_READY;
    if (inputDetour.Installed()) {
        result = inputDetour.GetOriginal<DWORD (*)(DWORD, DWORD, XINPUT_STATE*)>()(user, flags, state);
    }
    const LONG buttons = inputButtons;
    if ((user & 0xFF) == 0xFF) user = 0;
    if (inputActive && user == 0 && AddressRangeValid(state, sizeof(*state))) {
        if (result != ERROR_SUCCESS && virtualBound && virtualUser == 0) {
            memset(state, 0, sizeof(*state));
            result = ERROR_SUCCESS;
        }
        if (result == ERROR_SUCCESS && buttons) {
            state->Gamepad.wButtons |= static_cast<WORD>(buttons);
            ++state->dwPacketNumber;
            InterlockedExchange(&inputObserved, 1);
        }
    }
    InterlockedDecrement(&inputCalls);
    LeaveCriticalSection(&inputGuard);
    return result;
}

bool InputSupported(void** entry)
{
    HANDLE xam = NULL;
    if (XexGetModuleHandle("xam.xex", &xam) != 0 || !xam ||
        XexGetProcedureAddress(xam, 401, entry) != 0 || !*entry) return false;
    return AddressRangeValid(*entry, sizeof(kInputPrologue)) &&
        AddressRangeValid(reinterpret_cast<const void*>(kBindAddress), sizeof(kBindPrologue)) &&
        memcmp(*entry, kInputPrologue, sizeof(kInputPrologue)) == 0 &&
        memcmp(reinterpret_cast<const void*>(kBindAddress), kBindPrologue, sizeof(kBindPrologue)) == 0;
}

void ReleaseInputHook()
{
    EnterCriticalSection(&inputGuard);
    InterlockedExchange(&inputActive, 0);
    InterlockedExchange(&inputButtons, 0);
    inputDetour.Remove();
    if (virtualBound && AddressRangeValid(reinterpret_cast<const void*>(kBindAddress), sizeof(DWORD))) {
        reinterpret_cast<BindDevice>(kBindAddress)(0xA7553952, 0x10000005, 0, true, NULL);
    }
    InterlockedExchange(&virtualBound, 0);
    virtualUser = 0xFF;
    while (inputCalls) Sleep(1);
    LeaveCriticalSection(&inputGuard);
}

void StopInput()
{
    EnterCriticalSection(&inputLifecycle);
    InterlockedExchange(&inputDisabled, 1);
    ReleaseInputHook();
    LeaveCriticalSection(&inputLifecycle);
}

bool NameValid(const char* name)
{
    if (!name) return false;
    const size_t length = strlen(name);
    if (length < 5 || length > 128 || _stricmp(name + length - 4, ".xex") != 0) return false;
    for (const unsigned char* p = reinterpret_cast<const unsigned char*>(name); *p; ++p)
        if (*p < 0x20 || *p > 0x7E || strchr("\\/:*?\"<>|", *p)) return false;
    return true;
}

bool PathValid(const char* path, const char** name)
{
    if (!path) return false;
    const size_t length = strlen(path);
    if (length < 7 || length > 512) return false;
    const char* colon = strchr(path, ':');
    if (!colon || colon == path || colon - path > 32 || colon[1] != '\\') return false;
    for (const char* p = path; p < colon; ++p)
        if (!((*p >= 'A' && *p <= 'Z') || (*p >= 'a' && *p <= 'z') ||
              (*p >= '0' && *p <= '9') || *p == '_')) return false;
    const char* segment = colon + 2;
    for (const char* p = segment; ; ++p) {
        if (*p == '\\' || *p == '\0') {
            const size_t segmentLength = p - segment;
            if (!segmentLength || (segmentLength == 1 && segment[0] == '.') ||
                (segmentLength == 2 && segment[0] == '.' && segment[1] == '.')) return false;
            if (*p == '\0') break;
            segment = p + 1;
        } else if (static_cast<unsigned char>(*p) < 0x20 ||
                   static_cast<unsigned char>(*p) > 0x7E || strchr("/:*?\"<>|", *p)) return false;
    }
    *name = segment;
    return NameValid(*name);
}

Slot* Find(const char* name)
{
    for (unsigned i = 0; i < kCapacity; ++i)
        if (slots[i].handle && _stricmp(slots[i].name, name) == 0) return &slots[i];
    return NULL;
}

}

extern "C" DWORD __cdecl NebulahPing() { return kProtocol; }

extern "C" DWORD __cdecl NebulahInputProbe()
{
    if (inputDisabled) return 0;
    if (inputActive) return 2;
    void* entry = NULL;
    return InputSupported(&entry) ? 1 : 0;
}

DWORD InputStart()
{
    EnterCriticalSection(&inputGuard);
    if (inputActive) { LeaveCriticalSection(&inputGuard); return 0; }
    void* entry = NULL;
    if (!InputSupported(&entry)) { LeaveCriticalSection(&inputGuard); return kInputUnsupported; }
    inputDetour = Detour(entry, reinterpret_cast<void*>(InputStateHook));
    if (!inputDetour.Install()) { LeaveCriticalSection(&inputGuard); return kInputUnsupported; }
    InterlockedExchange(&inputActive, 1);
    LeaveCriticalSection(&inputGuard);
    return 0;
}

extern "C" DWORD __cdecl NebulahInputStop()
{
    StopInput();
    return 0;
}

extern "C" DWORD __cdecl NebulahInputPulse(DWORD buttons)
{
    const DWORD allowed = 0xF3FF; // Digital gamepad buttons, excluding reserved bits.
    if (!buttons || (buttons & ~allowed)) return kInvalid;
    EnterCriticalSection(&inputLifecycle);
    if (inputDisabled) { LeaveCriticalSection(&inputLifecycle); return kInputUnsupported; }
    if (InterlockedCompareExchange(&inputBusy, 1, 0) != 0) {
        LeaveCriticalSection(&inputLifecycle);
        return kInputBusy;
    }
    XINPUT_STATE current = {};
    const bool physicalConnected = XInputGetState(0, &current) == ERROR_SUCCESS;
    DWORD status = InputStart();
    if (status != 0) { InterlockedExchange(&inputBusy, 0); LeaveCriticalSection(&inputLifecycle); return status; }
    if (!physicalConnected && !virtualBound) {
        BYTE user = 0xFF;
        if (!AddressRangeValid(reinterpret_cast<const void*>(kBindAddress), sizeof(DWORD))) {
            ReleaseInputHook();
            InterlockedExchange(&inputBusy, 0);
            LeaveCriticalSection(&inputLifecycle);
            return kInputBindFailed;
        }
        int bound = reinterpret_cast<BindDevice>(kBindAddress)(0xA7553952, 0x10000005, 0, false, &user);
        if (bound != 0 || user != 0) {
            if (user < 4) reinterpret_cast<BindDevice>(kBindAddress)(0xA7553952, 0x10000005, 0, true, NULL);
            ReleaseInputHook();
            InterlockedExchange(&inputBusy, 0);
            LeaveCriticalSection(&inputLifecycle);
            return kInputBindFailed;
        }
        virtualUser = user;
        InterlockedExchange(&virtualBound, 1);
    }
    InterlockedExchange(&inputObserved, 0);
    InterlockedExchange(&inputButtons, buttons);
    Sleep(160);
    InterlockedExchange(&inputButtons, 0);
    const DWORD result = inputObserved ? (virtualBound ? 1 : 0) : kInputNotObserved;
    // Do not leave an XAM detour installed between pulses or across title
    // launches. The hook is the highest-risk console surface we own.
    ReleaseInputHook();
    InterlockedExchange(&inputBusy, 0);
    LeaveCriticalSection(&inputLifecycle);
    return result;
}

extern "C" DWORD __cdecl NebulahLoad(const char* path)
{
    const char* name = NULL;
    if (!PathValid(path, &name)) return kInvalid;
    EnterCriticalSection(&guard);
    HANDLE existing = NULL;
    if (Find(name) || XexGetModuleHandle(name, &existing) == 0) {
        LeaveCriticalSection(&guard);
        return kAlreadyLoaded;
    }
    Slot* freeSlot = NULL;
    for (unsigned i = 0; i < kCapacity; ++i)
        if (!slots[i].handle) { freeSlot = &slots[i]; break; }
    if (!freeSlot) { LeaveCriticalSection(&guard); return kFull; }
    HANDLE handle = NULL;
    DWORD status = XexLoadImage(path, 8, 0, &handle);
    if (status == 0 && handle) {
        freeSlot->handle = handle;
        strcpy(freeSlot->name, name);
        freeSlot->released = false;
        freeSlot->forceAttempted = false;
    } else if (status == 0) status = kReleaseUncertain;
    LeaveCriticalSection(&guard);
    return status;
}

extern "C" DWORD __cdecl NebulahManagedState(const char* name)
{
    if (!NameValid(name)) return 0;
    EnterCriticalSection(&guard);
    Slot* slot = Find(name);
    DWORD state = slot ? (slot->forceAttempted ? 3 : slot->released ? 2 : 1) : 0;
    LeaveCriticalSection(&guard);
    return state;
}

extern "C" DWORD __cdecl NebulahForceRelease(const char* name)
{
    if (!NameValid(name)) return kInvalid;
    EnterCriticalSection(&guard);
    Slot* slot = Find(name);
    if (!slot || !slot->released || slot->forceAttempted) {
        LeaveCriticalSection(&guard);
        return kNotManaged;
    }
    HANDLE observed = NULL;
    if (XexGetModuleHandle(name, &observed) != 0 || observed != slot->handle) {
        LeaveCriticalSection(&guard);
        return kRefCountUnsupported;
    }
    if (!AddressRangeValid(observed, 0x42)) {
        LeaveCriticalSection(&guard);
        return kRefCountUnsupported;
    }
    volatile WORD* loadCount = reinterpret_cast<volatile WORD*>(reinterpret_cast<BYTE*>(observed) + 0x40);
    if (*loadCount == 0) {
        LeaveCriticalSection(&guard);
        return kRefCountUnsupported;
    }
    slot->forceAttempted = true;  // One forced call even if the host loses the reply.
    *loadCount = 1;
    DWORD status = XexUnloadImage(observed);
    if (status != 0) { LeaveCriticalSection(&guard); return status; }
    observed = NULL;
    if (XexGetModuleHandle(name, &observed) == 0 && observed) {
        LeaveCriticalSection(&guard);
        return kReleaseUncertain;
    }
    slot->handle = NULL;
    slot->name[0] = '\0';
    LeaveCriticalSection(&guard);
    return 0;
}

extern "C" DWORD __cdecl NebulahUnload(const char* name)
{
    if (!NameValid(name)) return kInvalid;
    EnterCriticalSection(&guard);
    Slot* slot = Find(name);
    if (!slot) { LeaveCriticalSection(&guard); return kNotManaged; }
    if (slot->released) { LeaveCriticalSection(&guard); return kAlreadyReleased; }
    HANDLE handle = slot->handle;
    HANDLE observed = NULL;
    if (XexGetModuleHandle(name, &observed) != 0 || observed != handle) {
        LeaveCriticalSection(&guard);
        return kRefCountUnsupported;
    }
    if (!AddressRangeValid(handle, 0x42)) {
        LeaveCriticalSection(&guard);
        return kRefCountUnsupported;
    }
    volatile WORD* loadCount = reinterpret_cast<volatile WORD*>(reinterpret_cast<BYTE*>(handle) + 0x40);
    if (*loadCount != 1 && *loadCount != 0xFFFF) {
        LeaveCriticalSection(&guard);
        return kRefCountUnsupported;
    }
    slot->released = true;  // Never release one handle twice after touching its load count.
    // System DLLs are pinned at 0xFFFF; only adjust the count for our own handle.
    *loadCount = 1;
    DWORD status = XexUnloadImage(handle);
    if (status != 0) { LeaveCriticalSection(&guard); return status; }
    observed = NULL;
    if (XexGetModuleHandle(name, &observed) == 0 && observed) {
        LeaveCriticalSection(&guard);
        return kReleaseUncertain;
    }
    slot->handle = NULL;
    slot->name[0] = '\0';
    LeaveCriticalSection(&guard);
    return 0;
}

extern "C" BOOL WINAPI DllMain(HANDLE, DWORD reason, LPVOID)
{
    if (reason == DLL_PROCESS_ATTACH) {
        InitializeCriticalSection(&guard);
        InitializeCriticalSection(&inputGuard);
        InitializeCriticalSection(&inputLifecycle);
    }
    if (reason == DLL_PROCESS_DETACH) {
        StopInput();
        DeleteCriticalSection(&inputLifecycle);
        DeleteCriticalSection(&inputGuard);
        DeleteCriticalSection(&guard);
    }
    return TRUE;
}

