"""macOS throttles a covered window's threads; a long measurement says so.

A ranking that states "about two minutes" is an invitation to look at
something else, and a window the reader has covered or minimised is put into
App Nap: measured here, the candidate-site ranking received 19.0 s of CPU in
49.5 s minimised, against 24.8 s in 48.2 s with an activity held, its thread
priority falling from 20 to 4. The work still finishes, later than the window
promised, which reads as a hang.

`while_working()` holds an `NSProcessInfo` activity for as long as a worker
runs. It asks for everything except idle-system sleep — the display may still
dim, the disk may still spin down — so a laptop on battery is not held awake
by a viewer nobody is using; only the throttle is lifted. Off macOS, and if
the Objective-C runtime cannot be reached, it does nothing, which is the
behaviour every platform but macOS already has.
"""

from __future__ import annotations

import ctypes
import ctypes.util
import sys

__all__ = ["while_working", "holding"]

#: Every NSActivityOptions bit except NSActivityIdleSystemSleepDisabled
#: (1 << 20): no App Nap, no timer coalescing, no suspension.
_USER_INITIATED = 0x00FFFFFF & ~(1 << 20)

_holders = 0
_token = None


def _objc():
    """The runtime, or None where there is no Objective-C (any non-Mac)."""
    if sys.platform != "darwin":
        return None
    try:
        name = ctypes.util.find_library("objc")
        foundation = ctypes.util.find_library("Foundation")
        if name is None or foundation is None:
            return None
        objc = ctypes.cdll.LoadLibrary(name)
        ctypes.cdll.LoadLibrary(foundation)        # NSProcessInfo lives here
    except OSError:
        return None
    objc.objc_getClass.restype = ctypes.c_void_p
    objc.sel_registerName.restype = ctypes.c_void_p
    return objc


def _send(objc, target, selector: bytes, *args, types=()):
    send = ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p,
                            ctypes.c_void_p, *types)(("objc_msgSend", objc))
    return send(target, objc.sel_registerName(selector), *args)


def holding() -> bool:
    """True while an activity is held. Read by the tests and the status."""
    return _token is not None


def while_working(reason: str = "a measurement the reader is waiting for"):
    """Hold the activity; the returned callable releases this holder.

    Nested holders are counted, because several workers run at once: the
    activity ends when the last one finishes, not the first.
    """
    global _holders, _token

    _holders += 1
    if _token is None:
        objc = _objc()
        if objc is not None:
            info = _send(objc, objc.objc_getClass(b"NSProcessInfo"),
                         b"processInfo")
            text = _send(objc, objc.objc_getClass(b"NSString"),
                         b"stringWithUTF8String:", reason.encode(),
                         types=(ctypes.c_char_p,))
            token = _send(objc, info, b"beginActivityWithOptions:reason:",
                          _USER_INITIATED, text,
                          types=(ctypes.c_uint64, ctypes.c_void_p))
            if token:
                _send(objc, token, b"retain")   # ours until we end it
                _token = (objc, token)

    done = [False]

    def release() -> None:
        global _holders, _token

        if done[0]:                    # a worker that finishes twice, or is
            return                     # cleaned up after it finished
        done[0] = True
        _holders -= 1
        if _holders <= 0:
            _holders = 0
            if _token is not None:
                objc, token = _token
                info = _send(objc, objc.objc_getClass(b"NSProcessInfo"),
                             b"processInfo")
                _send(objc, info, b"endActivity:", token,
                      types=(ctypes.c_void_p,))
                _send(objc, token, b"release")
                _token = None

    return release


def hold(owner) -> None:
    """Hold the activity on behalf of `owner`, which starts a worker."""
    if getattr(owner, "_awake_release", None) is None:
        owner._awake_release = while_working()


def release(owner) -> None:
    """Release `owner`'s hold. Safe to call when it holds nothing."""
    done = getattr(owner, "_awake_release", None)
    owner._awake_release = None
    if done is not None:
        done()
