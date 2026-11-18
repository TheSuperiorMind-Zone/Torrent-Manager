import struct

def make_forge(path):
    buf = bytearray(0x900)
    buf[:9] = b"scimitar\0"
    struct.pack_into("<I", buf, 9, 27)
    struct.pack_into("<q", buf, 13, 0x100)
    p = 0x100
    struct.pack_into("<ii", buf, p, 2, 0); p += 8; p += 12
    struct.pack_into("<iiiiq", buf, p, 0, 0, 0, 1, 0x200)
    fs = 0x200
    struct.pack_into("<iiQqiiQQ", buf, fs, 2, 0, 0, 0, 0, 1, 0x300, 0x700)
    desc = fs + 48
    struct.pack_into("<qQi", buf, desc, 0x700, 0x1111, 5)
    struct.pack_into("<qQi", buf, desc + 20, 0x720, 0x2222, 4)
    def name_rec(off, length, typ, name):
        struct.pack_into("<iiiiQiiiii", buf, off, length, 0, 0, 0, 0, 0, 0, 0, 0, typ)
        raw = name.encode("latin-1")[:0x7f]
        buf[off+44:off+44+len(raw)] = raw
    name_rec(0x300, 5, 1, "test/one.bin")
    name_rec(0x3C0, 4, 2, "test/two.bin")
    buf[0x700:0x705] = b"HELLO"
    buf[0x720:0x724] = b"DATA"
    path.write_bytes(buf)
    return path

def make_pe(path):
    buf = bytearray(0x300)
    buf[:2] = b"MZ"; struct.pack_into("<I", buf, 0x3C, 0x80); buf[0x80:0x84] = b"PE\0\0"
    struct.pack_into("<HHIIIHH", buf, 0x84, 0x8664, 1, 0, 0, 0, 0xF0, 0x22)
    opt = 0x98
    struct.pack_into("<H", buf, opt, 0x20B); struct.pack_into("<I", buf, opt+16, 0x1000)
    struct.pack_into("<Q", buf, opt+24, 0x140000000)
    sec = opt + 0xF0; buf[sec:sec+8] = b".text\0\0\0"
    struct.pack_into("<IIII", buf, sec+8, 0x100, 0x1000, 0x100, 0x200)
    buf[0x210:0x214] = b"ABCD"; path.write_bytes(buf)
    return path
