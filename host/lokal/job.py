"""job.py -- Ein Windows-Job-Objekt um einen Kindprozess: Er endet mit uns,
und auf Wunsch mit einer Grenze fuer Speicher und Kindprozesse.

Benutzt von ki_agy.py und auszug.py.
"""

import sys


def anlegen(p, speicher=None, prozesse=None):
    """Ein Windows-Job-Objekt mit KILL_ON_JOB_CLOSE: Schliesst die Werkstatt
    es, endet alles, was agy gestartet hat - auch wenn agy selbst schon fertig
    ist und ein Sprachserver oder Unteragent weiterliefe (sicherheits-pruefer,
    10. Dezember 2026, N1). Geht es nicht: None - der Aufrufer raeumt selbst auf.

    speicher: hoechstens so viele Bytes zusammen. prozesse: hoechstens so
    viele zugleich - mit 1 kann p kein anderes Programm starten."""
    if sys.platform != "win32":
        return None
    try:
        import ctypes
        from ctypes import wintypes

        class Grenzen(ctypes.Structure):
            _fields_ = [("PerProcessUserTimeLimit", ctypes.c_longlong), ("PerJobUserTimeLimit", ctypes.c_longlong),
                        ("LimitFlags", wintypes.DWORD), ("MinimumWorkingSetSize", ctypes.c_size_t),
                        ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", wintypes.DWORD),
                        ("Affinity", ctypes.c_size_t), ("PriorityClass", wintypes.DWORD),
                        ("SchedulingClass", wintypes.DWORD)]

        class Erweitert(ctypes.Structure):
            _fields_ = [("Basic", Grenzen), ("Io", ctypes.c_ulonglong * 6), ("ProcessMemoryLimit", ctypes.c_size_t),
                        ("JobMemoryLimit", ctypes.c_size_t), ("PeakProcessMemoryUsed", ctypes.c_size_t),
                        ("PeakJobMemoryUsed", ctypes.c_size_t)]
        k = ctypes.WinDLL("kernel32", use_last_error=True)
        k.CreateJobObjectW.restype = wintypes.HANDLE
        k.CreateJobObjectW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p]
        k.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
        k.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
        k.CloseHandle.argtypes = [wintypes.HANDLE]
        job = k.CreateJobObjectW(None, None)
        if not job:
            return None
        info = Erweitert()
        info.Basic.LimitFlags = 0x2000                 # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        if speicher:
            info.Basic.LimitFlags |= 0x200             # JOB_OBJECT_LIMIT_JOB_MEMORY
            info.JobMemoryLimit = speicher
        if prozesse:
            info.Basic.LimitFlags |= 0x8               # JOB_OBJECT_LIMIT_ACTIVE_PROCESS
            info.Basic.ActiveProcessLimit = prozesse
        if not k.SetInformationJobObject(job, 9, ctypes.byref(info), ctypes.sizeof(info)) or \
                not k.AssignProcessToJobObject(job, int(p._handle)):
            k.CloseHandle(job)
            return None
        return job
    except Exception:                                  # noqa: BLE001
        return None


def schliessen(job):
    if job:
        try:
            import ctypes
            from ctypes import wintypes
            k = ctypes.WinDLL("kernel32")
            k.CloseHandle.argtypes = [wintypes.HANDLE]
            k.CloseHandle(job)
        except Exception:                              # noqa: BLE001
            pass
