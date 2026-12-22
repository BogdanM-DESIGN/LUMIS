"""Open Image Denoise, called directly from the library that ships with Blender (bpy)."""
import ctypes as C
import os

import numpy as np


class Denoiser:
    def __init__(self):
        import importlib.util
        lib = os.path.join(os.path.dirname(importlib.util.find_spec('bpy').origin), 'lib')
        self.o = o = C.CDLL(os.path.join(lib, 'libOpenImageDenoise.so.2'))
        o.oidnNewDevice.restype = C.c_void_p
        o.oidnNewFilter.restype = C.c_void_p
        o.oidnNewFilter.argtypes = [C.c_void_p, C.c_char_p]
        o.oidnSetSharedFilterImage.argtypes = [C.c_void_p, C.c_char_p, C.c_void_p, C.c_int] + [C.c_size_t] * 5
        o.oidnSetFilterBool.argtypes = [C.c_void_p, C.c_char_p, C.c_bool]
        o.oidnGetDeviceError.argtypes = [C.c_void_p, C.POINTER(C.c_char_p)]
        for f in ('oidnCommitDevice', 'oidnCommitFilter', 'oidnExecuteFilter', 'oidnReleaseFilter'):
            getattr(o, f).argtypes = [C.c_void_p]
        self.dev = o.oidnNewDevice(1)            # CPU
        o.oidnCommitDevice(self.dev)

    def __call__(self, a, albedo=None, normal=None):
        a = np.ascontiguousarray(a, dtype=np.float32)
        out = np.empty_like(a)
        h, w, _ = a.shape
        f = self.o.oidnNewFilter(self.dev, b'RT')      # Blender's build leaves out the RTLightmap weights
        imgs = [(b'color', a), (b'output', out)]
        if albedo is not None:            # clean guides keep neighbouring islands of the atlas apart
            albedo, normal = (np.ascontiguousarray(x, dtype=np.float32) for x in (np.clip(albedo, 0, 1), normal * 2 - 1))
            imgs += [(b'albedo', albedo), (b'normal', normal)]
            self.o.oidnSetFilterBool(f, b'cleanAux', True)
        for name, arr in imgs:
            self.o.oidnSetSharedFilterImage(f, name, arr.ctypes.data, 3, w, h, 0, 12, 12 * w)
        self.o.oidnSetFilterBool(f, b'hdr', True)
        self.o.oidnCommitFilter(f)
        self.o.oidnExecuteFilter(f)
        err = C.c_char_p()
        if self.o.oidnGetDeviceError(self.dev, C.byref(err)):
            raise RuntimeError(err.value)
        self.o.oidnReleaseFilter(f)
        return out
