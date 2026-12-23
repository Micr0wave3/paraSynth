"""Minimal driver for the ngspice library that ships with KiCad."""
import ctypes as ct, os, sys
import numpy as np

BIN = os.path.dirname(sys.executable)
os.add_dll_directory(BIN)


class Cplx(ct.Structure):
    _fields_ = [("re", ct.c_double), ("im", ct.c_double)]


class VecInfo(ct.Structure):
    _fields_ = [("name", ct.c_char_p), ("type", ct.c_int), ("flags", ct.c_short),
                ("real", ct.POINTER(ct.c_double)), ("comp", ct.POINTER(Cplx)), ("length", ct.c_int)]


_log = []
_S = ct.CFUNCTYPE(ct.c_int, ct.c_char_p, ct.c_int, ct.c_void_p)
_E = ct.CFUNCTYPE(ct.c_int, ct.c_int, ct.c_bool, ct.c_bool, ct.c_int, ct.c_void_p)
_D = ct.CFUNCTYPE(ct.c_int, ct.c_void_p, ct.c_int, ct.c_int, ct.c_void_p)
_I = ct.CFUNCTYPE(ct.c_int, ct.c_void_p, ct.c_int, ct.c_void_p)
_B = ct.CFUNCTYPE(ct.c_int, ct.c_bool, ct.c_int, ct.c_void_p)
_cb = (_S(lambda s, i, u: (_log.append(s.decode(errors="replace")), 0)[1]), _S(lambda s, i, u: 0),
       _E(lambda *a: 0), _D(lambda *a: 0), _I(lambda *a: 0), _B(lambda *a: 0))
lib = ct.CDLL(os.path.join(BIN, "ngspice.dll"))
lib.ngGet_Vec_Info.restype = ct.POINTER(VecInfo)
lib.ngSpice_Init(*_cb, None)


def run(lines, analysis):
    """Load a circuit, run one analysis, return a function that reads a vector."""
    _log.clear()
    deck = ["* card"] + lines + [".end"]
    arr = (ct.c_char_p * (len(deck) + 1))(*[l.encode() for l in deck], None)
    lib.ngSpice_Command(b"destroy all")
    lib.ngSpice_Command(b"remcirc")
    if lib.ngSpice_Circ(arr) != 0:
        raise RuntimeError("\n".join(_log[-30:]))
    lib.ngSpice_Command(analysis.encode())

    def get(name):
        p = lib.ngGet_Vec_Info(name.lower().encode())
        if not p or p.contents.length == 0:
            raise RuntimeError(f"no vector {name}\n" + "\n".join(_log[-30:]))
        v = p.contents
        if v.comp:
            a = np.ctypeslib.as_array(ct.cast(v.comp, ct.POINTER(ct.c_double)), (v.length * 2,)).copy()
            return a[::2] + 1j * a[1::2]
        return np.ctypeslib.as_array(v.real, (v.length,)).copy()
    return get
