#!/usr/bin/env python3
"""Minimal RV64IMFDC Linux user-mode emulator (test harness).

Exists so the riscv64-linux target can be *executed* in
sandboxes with no qemu-riscv64 and no risky binary: it loads a
static ELF, sets up argc/argv/envp/auxv on the stack like the
kernel, and services syscalls against the real filesystem and
real sockets. Covers Tok's own runtime (raw syscalls, no libc)
and static musl binaries (compressed instructions, single-
precision FP, atomics, CSR stubs, brk/mmap, poll, AF_UNIX /
AF_INET sockets) well enough to start the tok-ui runtime and
serve a component session.

This is not qemu: single-threaded (clone raises), no signals
delivery, no TLS beyond musl's single-thread setup, unknown
syscalls return -ENOSYS and are recorded in
emu.unknown_syscalls. Proof from this harness is labelled
"bundled emu" wherever it is reported; qemu-riscv64 is
preferred by tests/run_riscv_linux.py when present.
"""
import os, select, socket, struct, sys, time

MASK = (1 << 64) - 1

def s64(v):
    v &= MASK
    return v - (1 << 64) if v >= (1 << 63) else v

def s32(v):
    v &= 0xFFFFFFFF
    return v - (1 << 32) if v >= (1 << 31) else v

class EmuError(Exception):
    pass

class ExitEmu(Exception):
    def __init__(self, code):
        self.code = code

class Mem:
    """Sparse paged memory (BSS arena+stack are tens of MiB)."""
    def __init__(self):
        self.pages = {}
        self.exec_pages = set()
        self.version = 0
    def _page(self, addr, create=True):
        p = addr >> 12
        pg = self.pages.get(p)
        if pg is None:
            if not create:
                return None
            pg = bytearray(4096)
            self.pages[p] = pg
        return pg
    def read(self, addr, n):
        out = bytearray()
        while n:
            pg = self._page(addr, create=False)
            off = addr & 0xFFF
            take = min(n, 4096 - off)
            out += pg[off:off + take] if pg else bytes(take)
            addr += take; n -= take
        return bytes(out)
    def write(self, addr, data):
        if (addr >> 12) in self.exec_pages:
            self.version += 1
        i = 0
        while i < len(data):
            pg = self._page(addr)
            off = addr & 0xFFF
            take = min(len(data) - i, 4096 - off)
            pg[off:off + take] = data[i:i + take]
            addr += take; i += take
    def load(self, addr, size, signed=False):
        pg = self.pages.get(addr >> 12)
        off = addr & 0xFFF
        if off + size <= 4096:
            if pg is None:
                return 0
            v = int.from_bytes(pg[off:off + size], "little")
        else:
            v = int.from_bytes(self.read(addr, size), "little")
        if signed and size < 8 and v >= (1 << (size * 8 - 1)):
            v -= 1 << (size * 8)
        return v & MASK
    def store(self, addr, size, val):
        pg = self.pages.get(addr >> 12)
        off = addr & 0xFFF
        if pg is not None and off + size <= 4096:
            if (addr >> 12) in self.exec_pages:
                self.version += 1
            pg[off:off + size] = \
                (val & ((1 << (size * 8)) - 1)).to_bytes(size,
                                                         "little")
            return
        self.write(addr, (val & ((1 << (size * 8)) - 1)).to_bytes(size, "little"))
    def cstr(self, addr, limit=8192):
        out = bytearray()
        while len(out) < limit:
            b = self.read(addr + len(out), 1)[0]
            if b == 0:
                break
            out.append(b)
        return bytes(out)

class RV64Linux:
    def __init__(self, elf_path, argv, env=None, cwd=None,
                 max_insns=2_000_000_000):
        self.mem = Mem()
        self.x = [0] * 32
        self.f = [0] * 32          # f64 bit patterns
        self.out = bytearray()
        self.err = bytearray()
        self.fds = {0: ("stdin",), 1: ("stdout",), 2: ("stderr",)}
        self.next_fd = 3
        self.cwd = cwd or os.getcwd()
        self.max_insns = max_insns
        self.insns = 0
        self.unknown_syscalls = []
        self.csr = {}
        self.dir_pos = {}
        self.brk_base = self.brk_cur = 0
        self.mmap_next = 0x6FFF_0000_0000
        self.elf_path = elf_path
        data = open(elf_path, "rb").read()
        if data[:4] != b"\x7fELF" or data[4] != 2:
            raise EmuError("not an ELF64")
        machine = struct.unpack_from("<H", data, 18)[0]
        if machine != 243:
            raise EmuError(f"not RISC-V (e_machine={machine})")
        entry, phoff = struct.unpack_from("<QQ", data, 24)
        phentsize, phnum = struct.unpack_from("<HH", data, 54)
        self.entry = entry
        self.phnum = phnum
        self.phdr = 0
        image_end = 0
        for i in range(phnum):
            off = phoff + i * phentsize
            p_type, p_flags, p_off, p_vaddr, _paddr, p_filesz, \
                p_memsz = struct.unpack_from("<IIQQQQQ", data, off)
            if p_type == 1:                   # PT_LOAD
                if p_filesz:
                    self.mem.write(p_vaddr,
                                   data[p_off:p_off + p_filesz])
                image_end = max(image_end, p_vaddr + p_memsz)
                if p_flags & 1:               # PF_X
                    for pg in range(p_vaddr >> 12,
                                    (p_vaddr + p_memsz) >> 12):
                        self.mem.exec_pages.add(pg)
                if p_off <= phoff < p_off + p_filesz:
                    self.phdr = p_vaddr + (phoff - p_off)
            if p_type == 3:                   # PT_INTERP
                raise EmuError("dynamically linked (PT_INTERP): "
                               "emu covers static binaries only")
        self.brk_base = self.brk_cur = \
            (image_end + 0xFFF) & ~0xFFF
        self.pc = entry
        self._setup_stack(argv, env or {})

    def _setup_stack(self, argv, env):
        sp = 0x7FFF_F000_0000
        blobs = []
        for a in argv:
            b = a.encode() + b"\0"; sp -= len(b); blobs.append((sp, b))
        argp = [a for a, _ in blobs]
        envp = []
        for k, v in env.items():
            b = f"{k}={v}".encode() + b"\0"; sp -= len(b)
            blobs.append((sp, b)); envp.append(sp)
        for addr, b in blobs:
            self.mem.write(addr, b)
        sp -= 16                              # AT_RANDOM bytes
        randp = sp
        self.mem.write(randp, bytes(range(16)))
        sp &= ~15
        words = [len(argv)] + argp + [0] + envp + [0]
        hwcap = sum(1 << (ord(c) - 65) for c in "IMAFDC")
        auxv = [(6, 4096),                    # AT_PAGESZ
                (16, hwcap),                  # AT_HWCAP
                (25, randp),                  # AT_RANDOM
                (3, self.phdr),               # AT_PHDR
                (4, 56),                      # AT_PHENT
                (5, self.phnum),              # AT_PHNUM
                (9, self.entry),              # AT_ENTRY
                (31, argp[0] if argp else 0), # AT_EXECFN
                (17, 100),                    # AT_CLKTCK
                (23, 0),                      # AT_SECURE
                (11, 1000), (12, 1000),       # AT_UID/EUID
                (13, 1000), (14, 1000),       # AT_GID/EGID
                (0, 0)]                       # AT_NULL
        for k, v in auxv:
            words += [k, v]
        sp -= 8 * len(words)
        sp &= ~15
        for i, w in enumerate(words):
            self.mem.store(sp + 8 * i, 8, w)
        self.x[2] = sp

    # ---------------------------------------------------- syscalls
    def syscall(self):
        n = self.x[17]
        a = self.x[10:17]
        if n in (93, 94):                     # exit / exit_group
            raise ExitEmu(s64(a[0]) & 0xFF)
        if n == 64:                           # write
            fd, buf, cnt = a[0], a[1], a[2]
            data = self.mem.read(buf, cnt)
            kind = self.fds.get(fd, (None,))[0]
            try:
                if kind == "stdout":
                    self.out += data
                elif kind == "stderr":
                    self.err += data
                elif kind == "file":
                    return os.write(self.fds[fd][1], data)
                elif kind == "sock":
                    return self.fds[fd][1].send(data)
                else:
                    return -9                 # EBADF
            except (OSError, BlockingIOError) as e:
                return -(e.errno or 11)
            return cnt
        if n == 63:                           # read
            fd, buf, cnt = a[0], a[1], a[2]
            kind = self.fds.get(fd, (None,))[0]
            try:
                if kind == "file":
                    data = os.read(self.fds[fd][1], cnt)
                elif kind == "sock":
                    data = self.fds[fd][1].recv(cnt)
                elif kind == "stdin":
                    data = b""
                else:
                    return -9
            except (OSError, BlockingIOError) as e:
                return -(e.errno or 11)
            self.mem.write(buf, data)
            return len(data)
        if n == 56:                           # openat
            dirfd, pathp, flags, mode = a[0], a[1], a[2], a[3]
            path = self.mem.cstr(pathp).decode()
            if not os.path.isabs(path):
                path = os.path.join(self.cwd, path)
            try:
                real = os.open(path, flags & 0xFFFF, mode & 0o7777)
            except OSError as e:
                return -e.errno
            fd = self.next_fd; self.next_fd += 1
            self.fds[fd] = ("file", real, path)
            return fd
        if n == 57:                           # close
            ent = self.fds.pop(a[0], None)
            self.dir_pos.pop(a[0], None)
            if ent and ent[0] == "file":
                os.close(ent[1])
            elif ent and ent[0] == "sock":
                ent[1].close()
            return 0
        if n == 80:                           # fstat
            ent = self.fds.get(a[0])
            if ent and ent[0] == "file":
                st = os.fstat(ent[1])
            elif ent and ent[0] in ("stdin", "stdout", "stderr"):
                st = os.fstat({"stdin": 0, "stdout": 1,
                               "stderr": 2}[ent[0]])
            elif ent and ent[0] == "sock":
                st = os.fstat(ent[1].fileno())
            else:
                return -9
            self._fill_stat(a[1], st)
            return 0
        if n == 62:                           # lseek
            ent = self.fds.get(a[0])
            if not ent or ent[0] != "file":
                return -9
            try:
                return os.lseek(ent[1], s64(a[1]), a[2])
            except OSError as e:
                return -e.errno
        return self._syscall2(n, a)


    # ---------------------------------------------------- helpers
    def _fill_stat(self, addr, st):
        # asm-generic stat (riscv64): dev,ino,mode,nlink,uid,gid,
        # rdev,pad,size,blksize,blocks,atime,mtime,ctime (+nsec)
        buf = bytearray(128)
        struct.pack_into("<Q", buf, 0, st.st_dev)
        struct.pack_into("<Q", buf, 8, st.st_ino)
        struct.pack_into("<I", buf, 16, st.st_mode)
        struct.pack_into("<I", buf, 20, st.st_nlink)
        struct.pack_into("<I", buf, 24, st.st_uid)
        struct.pack_into("<I", buf, 28, st.st_gid)
        struct.pack_into("<Q", buf, 32, st.st_rdev)
        struct.pack_into("<q", buf, 48, st.st_size)
        struct.pack_into("<i", buf, 56, 4096)
        struct.pack_into("<q", buf, 64, st.st_blocks)
        struct.pack_into("<q", buf, 72, int(st.st_atime))
        struct.pack_into("<q", buf, 80,
                         st.st_atime_ns % 1_000_000_000)
        struct.pack_into("<q", buf, 88, int(st.st_mtime))
        struct.pack_into("<q", buf, 96,
                         st.st_mtime_ns % 1_000_000_000)
        struct.pack_into("<q", buf, 104, int(st.st_ctime))
        struct.pack_into("<q", buf, 112,
                         st.st_ctime_ns % 1_000_000_000)
        self.mem.write(addr, bytes(buf))

    def _path(self, addr):
        path = self.mem.cstr(addr).decode()
        if not os.path.isabs(path):
            path = os.path.join(self.cwd, path)
        return path

    def _real_fd(self, fd):
        ent = self.fds.get(fd)
        if not ent:
            return None
        if ent[0] == "file":
            return ent[1]
        if ent[0] == "sock":
            return ent[1].fileno()
        return {"stdin": 0, "stdout": 1, "stderr": 2}.get(ent[0])

    def _new_fd(self, ent):
        fd = self.next_fd; self.next_fd += 1
        self.fds[fd] = ent
        return fd

    def _sockaddr(self, addr, length):
        fam = struct.unpack("<H", self.mem.read(addr, 2))[0]
        if fam == 1:                          # AF_UNIX
            raw = self.mem.read(addr + 2, max(0, length - 2))
            return socket.AF_UNIX, raw.split(b"\0")[0].decode()
        if fam == 2:                          # AF_INET
            port = struct.unpack(">H", self.mem.read(addr + 2, 2))[0]
            ip = socket.inet_ntoa(self.mem.read(addr + 4, 4))
            return socket.AF_INET, (ip, port)
        return fam, None

    def _write_sockaddr(self, addr, addrlenp, fam, value):
        if fam == socket.AF_UNIX:
            raw = struct.pack("<H", 1) + value.encode() + b"\0"
        elif fam == socket.AF_INET:
            raw = struct.pack("<H", 2) + struct.pack(">H", value[1]) \
                + socket.inet_aton(value[0]) + bytes(8)
        else:
            raw = struct.pack("<H", fam)
        cap = self.mem.load(addrlenp, 4)
        self.mem.write(addr, raw[:cap])
        self.mem.store(addrlenp, 4, len(raw))

    # --------------------------------------- musl/wider syscalls
    def _syscall2(self, n, a):
        mem = self.mem
        try:
            return self._syscall2_inner(n, a)
        except BlockingIOError as e:
            return -(e.errno or 11)
        except OSError as e:
            return -(e.errno or 5)

    def _syscall2_inner(self, n, a):
        mem = self.mem
        if n == 214:                          # brk
            want = a[0]
            if want and want >= self.brk_base:
                self.brk_cur = want
            return self.brk_cur
        if n == 222:                          # mmap
            addr, length, _prot, flags, fd, off = a[:6]
            if flags & 0x10 and addr:         # MAP_FIXED
                base = addr
            else:
                base = self.mmap_next
                self.mmap_next += (length + 0xFFF) & ~0xFFF
            # zero the range (fresh pages already read as zero;
            # reused MAP_FIXED ranges need it)
            mem.write(base, bytes(length))
            ent = self.fds.get(s64(fd))
            if ent and ent[0] == "file" and not (flags & 0x20):
                data = os.pread(ent[1], length, off)
                mem.write(base, data)
            return base
        if n == 215:                          # munmap
            return 0
        if n == 216:                          # mremap
            old, oldlen, newlen = a[0], a[1], a[2]
            base = self.mmap_next
            self.mmap_next += (newlen + 0xFFF) & ~0xFFF
            mem.write(base, mem.read(old, min(oldlen, newlen)))
            return base
        if n in (226, 233, 227, 228, 229):    # mprotect/madvise/...
            return 0
        if n == 96:                           # set_tid_address
            return 1234
        if n in (99, 132):                    # set_robust_list/sigaltstack
            return 0
        if n == 134:                          # rt_sigaction
            if a[2]:
                mem.write(a[2], bytes(32))
            return 0
        if n == 135:                          # rt_sigprocmask
            if a[2]:
                mem.write(a[2], bytes(8))
            return 0
        if n == 136:                          # rt_sigpending
            mem.write(a[0], bytes(8))
            return 0
        if n == 160:                          # uname
            fields = [b"Linux", b"emu", b"6.1.0", b"#1",
                      b"riscv64", b"(none)"]
            for i, f in enumerate(fields):
                mem.write(a[0] + i * 65, f + b"\0")
            return 0
        if n == 278:                          # getrandom
            mem.write(a[0], os.urandom(a[1]))
            return a[1]
        if n in (113, 114):                   # clock_gettime/getres
            if n == 113:
                ns = time.time_ns()
                struct.pack_into("<qq", bytearray(16), 0, 0, 0)
                buf = struct.pack("<qq", ns // 1_000_000_000,
                                  ns % 1_000_000_000)
            else:
                buf = struct.pack("<qq", 0, 1)
            mem.write(a[1], buf)
            return 0
        if n == 169:                          # gettimeofday
            ns = time.time_ns()
            mem.write(a[0], struct.pack(
                "<qq", ns // 1_000_000_000,
                (ns // 1000) % 1_000_000))
            return 0
        if n == 153:                          # times
            mem.write(a[0], bytes(32))
            return 0
        if n in (101, 115):                   # nanosleep: no-op
            return 0
        if n == 29:                           # ioctl
            if a[1] == 0x5413:                # TIOCGWINSZ
                mem.write(a[2], struct.pack("<HHHH", 24, 80, 0, 0))
                return 0
            return -25                        # ENOTTY
        if n in (65, 66):                     # readv/writev
            total = 0
            for i in range(a[2]):
                iov = mem.read(a[1] + i * 16, 16)
                base, length = struct.unpack("<QQ", iov)
                if n == 66:
                    data = mem.read(base, length)
                    ent = self.fds.get(a[0], (None,))
                    if ent[0] == "stdout":
                        self.out += data
                    elif ent[0] == "stderr":
                        self.err += data
                    elif ent[0] == "file":
                        os.write(ent[1], data)
                    elif ent[0] == "sock":
                        ent[1].sendall(data)
                    else:
                        return -9
                    total += length
                else:
                    ent = self.fds.get(a[0], (None,))
                    if ent[0] == "file":
                        data = os.read(ent[1], length)
                    elif ent[0] == "sock":
                        data = ent[1].recv(length)
                    elif ent[0] == "stdin":
                        data = b""
                    else:
                        return -9
                    mem.write(base, data)
                    total += len(data)
                    if len(data) < length:
                        break
            return total
        if n == 73:                           # ppoll
            return self._ppoll(a)
        if n == 72:                           # pselect6
            return self._pselect(a)
        if n == 198:                          # socket
            fam, typ = a[0], a[1] & 0xF
            nonblock = bool(a[1] & 0x800)
            sock = socket.socket(fam, typ)
            sock.setblocking(not nonblock)
            return self._new_fd(("sock", sock))
        if n in (200, 203):                   # bind/connect
            ent = self.fds.get(a[0])
            if not ent or ent[0] != "sock":
                return -9
            fam, value = self._sockaddr(a[1], a[2])
            if value is None:
                return -97                    # EAFNOSUPPORT
            if n == 200:
                if fam == socket.AF_UNIX and os.path.exists(value):
                    os.unlink(value)
                ent[1].bind(value)
            else:
                ent[1].connect(value)
            return 0
        if n == 201:                          # listen
            self.fds[a[0]][1].listen(a[1])
            return 0
        if n in (202, 242):                   # accept/accept4
            ent = self.fds.get(a[0])
            conn, peer = ent[1].accept()
            if n == 242 and (a[3] & 0x800):
                conn.setblocking(False)
            fd = self._new_fd(("sock", conn))
            if a[1]:
                fam = conn.family
                value = peer if peer else ""
                self._write_sockaddr(a[1], a[2], fam, value)
            return fd
        if n in (206, 207):                   # sendto/recvfrom
            ent = self.fds.get(a[0])
            if not ent or ent[0] != "sock":
                return -9
            if n == 206:
                data = mem.read(a[1], a[2])
                if a[4]:
                    fam, value = self._sockaddr(a[4], a[5])
                    return ent[1].sendto(data, value)
                return ent[1].send(data)
            data, peer = ent[1].recvfrom(a[2])
            mem.write(a[1], data)
            if a[4]:
                self._write_sockaddr(a[4], a[5], ent[1].family,
                                     peer if peer else "")
            return len(data)
        if n in (211, 212):                   # sendmsg/recvmsg
            ent = self.fds.get(a[0])
            if not ent or ent[0] != "sock":
                return -9
            hdr = mem.read(a[1], 56)
            _name, _namelen, iovp, iovlen = struct.unpack_from(
                "<QIQ", hdr, 0)[:1] + struct.unpack_from(
                "<IQQ", hdr, 8)
            if n == 211:
                data = b""
                for i in range(iovlen):
                    base, length = struct.unpack(
                        "<QQ", mem.read(iovp + i * 16, 16))
                    data += mem.read(base, length)
                ent[1].sendall(data)
                return len(data)
            total = 0
            for i in range(iovlen):
                base, length = struct.unpack(
                    "<QQ", mem.read(iovp + i * 16, 16))
                data = ent[1].recv(length)
                mem.write(base, data)
                total += len(data)
                if len(data) < length:
                    break
            return total
        if n == 208:                          # setsockopt
            return 0
        if n == 209:                          # getsockopt
            if a[3]:
                mem.write(a[3], bytes(4))
            if a[4]:
                mem.store(a[4], 4, 4)
            return 0
        if n in (204, 205):                   # getsockname/getpeername
            ent = self.fds.get(a[0])
            value = ent[1].getsockname() if n == 204 \
                else ent[1].getpeername()
            self._write_sockaddr(a[1], a[2], ent[1].family, value)
            return 0
        if n == 210:                          # shutdown
            self.fds[a[0]][1].shutdown(a[1])
            return 0
        if n == 25:                           # fcntl
            ent = self.fds.get(a[0])
            if not ent:
                return -9
            cmd = a[1]
            if cmd == 3:                      # F_GETFL
                if ent[0] == "sock" and not ent[1].getblocking():
                    return 0x800
                return 0
            if cmd == 4:                      # F_SETFL
                if ent[0] == "sock":
                    ent[1].setblocking(not (a[2] & 0x800))
                return 0
            if cmd in (0, 1030):              # F_DUPFD(_CLOEXEC)
                return self._dup(a[0])
            return 0                          # F_GETFD/F_SETFD/...
        if n == 23:                           # dup
            return self._dup(a[0])
        if n == 24:                           # dup3
            ent = self.fds.get(a[0])
            if not ent:
                return -9
            self.fds[a[1]] = self._dup_ent(ent)
            return a[1]
        if n == 79:                           # newfstatat
            path = self._path(a[1])
            if a[3] & 0x100:                  # AT_SYMLINK_NOFOLLOW
                st = os.lstat(path)
            else:
                st = os.stat(path)
            self._fill_stat(a[2], st)
            return 0
        if n == 291:                          # statx
            path = self._path(a[1]) if a[1] else None
            if path:
                st = os.stat(path)
            else:
                ent = self.fds.get(a[0])
                st = os.fstat(self._real_fd(a[0]))
            buf = bytearray(256)
            struct.pack_into("<I", buf, 0, 0x7FF)
            struct.pack_into("<I", buf, 4, 4096)
            struct.pack_into("<I", buf, 16, st.st_nlink)
            struct.pack_into("<I", buf, 20, st.st_uid)
            struct.pack_into("<I", buf, 24, st.st_gid)
            struct.pack_into("<H", buf, 28, st.st_mode)
            struct.pack_into("<Q", buf, 32, st.st_ino)
            struct.pack_into("<q", buf, 40, st.st_size)
            struct.pack_into("<q", buf, 48, st.st_blocks)
            for off, t in ((56, st.st_atime), (88, st.st_ctime),
                           (104, st.st_mtime)):
                struct.pack_into("<q", buf, off, int(t))
            mem.write(a[4], bytes(buf))
            return 0
        if n in (48, 439):                    # faccessat(2)
            path = self._path(a[1])
            return 0 if os.access(path, a[2]) else -2
        if n == 78:                           # readlinkat
            path = self.mem.cstr(a[1]).decode()
            if path == "/proc/self/exe":
                target = os.path.abspath(self.elf_path)
            else:
                target = os.readlink(self._path(a[1]))
            raw = target.encode()[:a[3]]
            mem.write(a[2], raw)
            return len(raw)
        if n == 17:                           # getcwd
            raw = self.cwd.encode() + b"\0"
            if len(raw) > a[1]:
                return -34
            mem.write(a[0], raw)
            return a[0]
        if n == 49:                           # chdir
            path = self._path(a[0])
            if not os.path.isdir(path):
                return -2
            self.cwd = path
            return 0
        if n == 34:                           # mkdirat
            os.mkdir(self._path(a[1]), a[2] & 0o7777)
            return 0
        if n == 35:                           # unlinkat
            path = self._path(a[1])
            if a[2] & 0x200:                  # AT_REMOVEDIR
                os.rmdir(path)
            else:
                os.unlink(path)
            return 0
        if n == 276:                          # renameat2
            os.rename(self._path(a[1]), self._path(a[3]))
            return 0
        if n == 37:                           # linkat
            os.link(self._path(a[1]), self._path(a[3]))
            return 0
        if n == 36:                           # symlinkat
            os.symlink(self.mem.cstr(a[0]).decode(),
                       self._path(a[2]))
            return 0
        if n in (172, 178):                   # getpid/gettid
            return 1234
        if n in (173, 174, 175, 176, 177):    # getppid/uid/euid/gid/egid
            return 1000
        if n == 166:                          # umask
            return 0o022
        if n == 261:                          # prlimit64
            if a[2]:
                mem.write(a[2], struct.pack("<QQ", MASK, MASK))
            return 0
        if n == 179:                          # sysinfo
            buf = bytearray(112)
            struct.pack_into("<q", buf, 0, int(time.time()))
            struct.pack_into("<Q", buf, 32, 1 << 30)
            struct.pack_into("<Q", buf, 40, 1 << 29)
            struct.pack_into("<I", buf, 104, 1)
            mem.write(a[0], bytes(buf))
            return 0
        if n == 123:                          # sched_getaffinity
            mem.write(a[2], b"\xff" + bytes(7))
            return 8
        if n == 168:                          # getcpu
            if a[0]:
                mem.store(a[0], 4, 0)
            if a[1]:
                mem.store(a[1], 4, 0)
            return 0
        if n == 98:                           # futex (single thread)
            if a[1] & 0x7F in (0, 9):         # WAIT/WAIT_BITSET
                if mem.load(a[0], 4) != (a[2] & 0xFFFFFFFF):
                    return -11                # EAGAIN
                return -11
            return 0                          # WAKE etc
        if n in (67, 68):                     # pread64/pwrite64
            ent = self.fds.get(a[0])
            if not ent or ent[0] != "file":
                return -9
            if n == 67:
                data = os.pread(ent[1], a[2], s64(a[3]))
                mem.write(a[1], data)
                return len(data)
            return os.pwrite(ent[1], mem.read(a[1], a[2]),
                             s64(a[3]))
        if n == 46:                           # ftruncate
            ent = self.fds.get(a[0])
            os.ftruncate(ent[1], s64(a[1]))
            return 0
        if n in (82, 83, 267, 47, 45):        # fsync/fdatasync/...
            return 0
        if n == 61:                           # getdents64
            return self._getdents(a)
        if n == 71:                           # sendfile
            ent_out = self.fds.get(a[0])
            ent_in = self.fds.get(a[1])
            data = os.read(ent_in[1], a[3])
            if ent_out[0] == "sock":
                ent_out[1].sendall(data)
            elif ent_out[0] == "file":
                os.write(ent_out[1], data)
            elif ent_out[0] == "stdout":
                self.out += data
            return len(data)
        if n == 285:                          # copy_file_range
            ent_in = self.fds.get(a[0])
            ent_out = self.fds.get(a[2])
            data = os.read(ent_in[1], a[4])
            os.write(ent_out[1], data)
            return len(data)
        if n in (293, 283, 435, 436, 442):    # rseq/membarrier/clone3
            self.unknown_syscalls.append(n)
            return -38                        # ENOSYS (musl copes)
        self.unknown_syscalls.append(n)
        return -38                            # ENOSYS

    def _dup_ent(self, ent):
        if ent[0] == "file":
            return ("file", os.dup(ent[1]), ent[2])
        if ent[0] == "sock":
            return ("sock", socket.fromfd(
                ent[1].fileno(), ent[1].family, ent[1].type))
        return ent

    def _dup(self, fd):
        ent = self.fds.get(fd)
        if not ent:
            return -9
        return self._new_fd(self._dup_ent(ent))

    def _ppoll(self, a):
        fds_p, nfds, tsp = a[0], a[1], a[2]
        timeout = None
        if tsp:
            sec, nsec = struct.unpack("<qq", self.mem.read(tsp, 16))
            timeout = sec + nsec / 1e9
        rlist, wlist, entries = [], [], []
        for i in range(nfds):
            fd, events, _rev = struct.unpack(
                "<ihh", self.mem.read(fds_p + i * 8, 8))
            real = self._real_fd(fd)
            entries.append([i, fd, events, real])
            if real is None:
                continue
            if events & 0x1:                  # POLLIN
                rlist.append(real)
            if events & 0x4:                  # POLLOUT
                wlist.append(real)
        if not rlist and not wlist:
            if timeout:
                time.sleep(min(timeout, 0.05))
            ready_r = ready_w = []
        else:
            ready_r, ready_w, _ = select.select(
                rlist, wlist, [], timeout)
        count = 0
        for i, fd, events, real in entries:
            rev = 0
            if real is None:
                rev = 0x20                    # POLLNVAL
            else:
                if real in ready_r:
                    rev |= 0x1
                if real in ready_w:
                    rev |= 0x4
            if rev:
                count += 1
            self.mem.store(fds_p + i * 8 + 6, 2, rev)
        return count

    def _pselect(self, a):
        nfds = a[0]
        def read_set(p):
            if not p:
                return set()
            raw = self.mem.read(p, (nfds + 7) // 8)
            return {i for i in range(nfds)
                    if raw[i // 8] >> (i % 8) & 1}
        rset, wset = read_set(a[1]), read_set(a[2])
        timeout = None
        if a[4]:
            sec, nsec = struct.unpack(
                "<qq", self.mem.read(a[4], 16))
            timeout = sec + nsec / 1e9
        rmap = {self._real_fd(fd): fd for fd in rset}
        wmap = {self._real_fd(fd): fd for fd in wset}
        ready_r, ready_w, _ = select.select(
            [r for r in rmap if r is not None],
            [w for w in wmap if w is not None], [], timeout)
        def write_set(p, ready, mapping):
            if not p:
                return
            raw = bytearray((nfds + 7) // 8)
            for real in ready:
                fd = mapping[real]
                raw[fd // 8] |= 1 << (fd % 8)
            self.mem.write(p, bytes(raw))
        write_set(a[1], ready_r, rmap)
        write_set(a[2], ready_w, wmap)
        if a[3]:
            self.mem.write(a[3], bytes((nfds + 7) // 8))
        return len(ready_r) + len(ready_w)

    def _getdents(self, a):
        ent = self.fds.get(a[0])
        if not ent or ent[0] != "file":
            return -9
        names = sorted(os.listdir(ent[2]))
        pos = self.dir_pos.get(a[0], 0)
        out = bytearray()
        while pos < len(names):
            name = names[pos].encode()
            reclen = (19 + len(name) + 1 + 7) & ~7
            if len(out) + reclen > a[2]:
                break
            st = os.lstat(os.path.join(ent[2], names[pos]))
            dtype = {0o040000: 4, 0o100000: 8,
                     0o120000: 10}.get(st.st_mode & 0o170000, 0)
            rec = bytearray(reclen)
            struct.pack_into("<QqHB", rec, 0, st.st_ino, pos + 1,
                             reclen, dtype)
            rec[19:19 + len(name)] = name
            out += rec
            pos += 1
        self.dir_pos[a[0]] = pos
        self.mem.write(a[1], bytes(out))
        return len(out)

    # ---------------------------------------------------- execute
    def run(self):
        x, f, mem = self.x, self.f, self.mem
        pc = self.pc
        cache_page = -1
        cache_data = b""
        cache_ver = -1
        insns = self.insns
        max_insns = self.max_insns
        try:
            while True:
                insns += 1
                if insns > max_insns:
                    self.insns = insns
                    raise EmuError(f"instruction limit "
                                   f"{max_insns} at pc={pc:#x}")
                pg = pc >> 12
                if pg != cache_page or cache_ver != mem.version:
                    cache_page = pg
                    cache_ver = mem.version
                    page = mem.pages.get(pg)
                    cache_data = bytes(page) if page else bytes(4096)
                off = pc & 0xFFF
                if off <= 4092:
                    insn = int.from_bytes(
                        cache_data[off:off + 4], "little")
                else:
                    insn = mem.load(pc, 4)
                if insn & 3 != 3:
                    pc = self._exec_c(insn & 0xFFFF, pc)
                    x[0] = 0
                    continue
                op = insn & 0x7F
                rd = (insn >> 7) & 31
                funct3 = (insn >> 12) & 7
                rs1 = (insn >> 15) & 31
                rs2 = (insn >> 20) & 31
                funct7 = (insn >> 25) & 0x7F
                imm_i = (insn >> 20) - (4096 if insn >> 31 else 0)
                npc = pc + 4
                if op == 0x37:                # lui
                    x[rd] = s32(insn & 0xFFFFF000) & MASK
                elif op == 0x17:              # auipc
                    x[rd] = (pc + s32(insn & 0xFFFFF000)) & MASK
                elif op == 0x6F:              # jal
                    imm = ((insn >> 31) << 20) | \
                          (((insn >> 12) & 0xFF) << 12) | \
                          (((insn >> 20) & 1) << 11) | \
                          (((insn >> 21) & 0x3FF) << 1)
                    if imm >= (1 << 20):
                        imm -= 1 << 21
                    x[rd] = pc + 4
                    npc = (pc + imm) & MASK
                elif op == 0x67:              # jalr
                    tgt = (x[rs1] + imm_i) & ~1 & MASK
                    x[rd] = pc + 4
                    npc = tgt
                elif op == 0x63:              # branches
                    imm = (((insn >> 31) & 1) << 12) | \
                          (((insn >> 7) & 1) << 11) | \
                          (((insn >> 25) & 0x3F) << 5) | \
                          (((insn >> 8) & 0xF) << 1)
                    if imm >= (1 << 12):
                        imm -= 1 << 13
                    a, b = x[rs1], x[rs2]
                    if funct3 == 0:
                        take = a == b
                    elif funct3 == 1:
                        take = a != b
                    elif funct3 == 4:
                        take = (a ^ (1 << 63)) < (b ^ (1 << 63))
                    elif funct3 == 5:
                        take = (a ^ (1 << 63)) >= (b ^ (1 << 63))
                    elif funct3 == 6:
                        take = a < b
                    elif funct3 == 7:
                        take = a >= b
                    else:
                        raise EmuError(f"bad branch f3={funct3}")
                    if take:
                        npc = (pc + imm) & MASK
                elif op == 0x03:              # loads
                    addr = (x[rs1] + imm_i) & MASK
                    size, signed = ((1, True), (2, True),
                                    (4, True), (8, False),
                                    (1, False), (2, False),
                                    (4, False))[funct3]
                    x[rd] = mem.load(addr, size, signed)
                elif op == 0x23:              # stores
                    imm = ((insn >> 25) << 5) | ((insn >> 7) & 31)
                    if imm >= (1 << 11):
                        imm -= 1 << 12
                    size = 1 << funct3
                    mem.store((x[rs1] + imm) & MASK, size, x[rs2])
                elif op == 0x07:              # flw/fld
                    addr = (x[rs1] + imm_i) & MASK
                    if funct3 == 3:
                        f[rd] = mem.load(addr, 8)
                    elif funct3 == 2:
                        bits = mem.load(addr, 4)
                        f[rd] = struct.unpack(
                            "<Q", struct.pack(
                                "<d", struct.unpack(
                                    "<f", struct.pack("<I", bits))[0]))[0]
                    else:
                        raise EmuError("bad fp load")
                elif op == 0x27:              # fsw/fsd
                    imm = ((insn >> 25) << 5) | ((insn >> 7) & 31)
                    if imm >= (1 << 11):
                        imm -= 1 << 12
                    addr = (x[rs1] + imm) & MASK
                    if funct3 == 3:
                        mem.store(addr, 8, f[rs2])
                    elif funct3 == 2:
                        mem.store(addr, 4, f[rs2] & 0xFFFFFFFF)
                    else:
                        raise EmuError("bad fp store")
                elif op in (0x13, 0x1B):      # op-imm / op-imm-32
                    a = x[rs1]
                    sh = (insn >> 20) & 63
                    if funct3 == 0:
                        r = a + imm_i
                    elif funct3 == 2:
                        r = int(s64(a) < imm_i)
                    elif funct3 == 3:
                        r = int(a < (imm_i & MASK))
                    elif funct3 == 4:
                        r = a ^ (imm_i & MASK)
                    elif funct3 == 6:
                        r = a | (imm_i & MASK)
                    elif funct3 == 7:
                        r = a & (imm_i & MASK)
                    elif funct3 == 1:
                        r = a << (sh & (31 if op == 0x1B else 63))
                    elif funct3 == 5:
                        if funct7 & 0x20:     # srai
                            r = s64(a) >> (sh & (31 if op == 0x1B else 63))
                        else:
                            r = a >> (sh & (31 if op == 0x1B else 63))
                    else:
                        raise EmuError("bad op-imm")
                    x[rd] = (s32(r) & MASK) if op == 0x1B else (r & MASK)
                elif op in (0x33, 0x3B):      # op / op-32
                    a, b = x[rs1], x[rs2]
                    w = op == 0x3B
                    if funct7 == 1:           # M extension
                        if funct3 == 0:
                            r = a * b
                        elif funct3 == 1:
                            r = (s64(a) * s64(b)) >> 64
                        elif funct3 == 2:
                            r = (s64(a) * b) >> 64
                        elif funct3 == 3:
                            r = (a * b) >> 64
                        elif funct3 == 4:
                            if w:
                                a, b = s32(a), s32(b)
                                r = -1 if b == 0 else \
                                    (a if (a == -(1 << 31) and b == -1)
                                     else int(a / b) if (a % b == 0 or
                                     (a < 0) == (b < 0)) else -(abs(a) // abs(b)))
                            else:
                                sa, sb = s64(a), s64(b)
                                r = -1 if sb == 0 else \
                                    (sa if (sa == -(1 << 63) and sb == -1)
                                     else abs(sa) // abs(sb) *
                                     (1 if (sa < 0) == (sb < 0) else -1))
                        elif funct3 == 5:
                            if w:
                                a, b = a & 0xFFFFFFFF, b & 0xFFFFFFFF
                            r = MASK if b == 0 else a // b
                        elif funct3 == 6:
                            if w:
                                a, b = s32(a), s32(b)
                                r = a if b == 0 else \
                                    (0 if (a == -(1 << 31) and b == -1)
                                     else abs(a) % abs(b) *
                                     (1 if a >= 0 else -1))
                            else:
                                sa, sb = s64(a), s64(b)
                                r = sa if sb == 0 else \
                                    (0 if (sa == -(1 << 63) and sb == -1)
                                     else abs(sa) % abs(sb) *
                                     (1 if sa >= 0 else -1))
                        else:
                            if w:
                                a, b = a & 0xFFFFFFFF, b & 0xFFFFFFFF
                            r = a if b == 0 else a % b
                    elif funct7 == 0:
                        r = {0: a + b, 1: a << (b & (31 if w else 63)),
                             2: int(s64(a) < s64(b)),
                             3: int(a < b), 4: a ^ b,
                             5: a >> (b & (31 if w else 63)),
                             6: a | b, 7: a & b}[funct3]
                    elif funct7 == 0x20:
                        if funct3 == 0:
                            r = a - b
                        elif funct3 == 5:
                            r = s64(a) >> (b & (31 if w else 63))
                        else:
                            raise EmuError("bad op funct7=0x20")
                    else:
                        raise EmuError(f"bad op funct7={funct7:#x}")
                    x[rd] = (s32(r) & MASK) if w else (r & MASK)
                elif op in (0x43, 0x47, 0x4B, 0x4F):  # fmadd family
                    rs3 = (insn >> 27) & 31
                    fa = struct.unpack("<d", struct.pack("<Q", f[rs1]))[0]
                    fb = struct.unpack("<d", struct.pack("<Q", f[rs2]))[0]
                    fc = struct.unpack("<d", struct.pack("<Q", f[rs3]))[0]
                    r = {0x43: fa * fb + fc, 0x47: fa * fb - fc,
                         0x4B: -(fa * fb) + fc,
                         0x4F: -(fa * fb) - fc}[op]
                    f[rd] = struct.unpack("<Q", struct.pack("<d", r))[0]
                elif op == 0x53:              # op-fp
                    self._op_fp(insn, rd, rs1, rs2, funct3, funct7)
                elif op == 0x2F:              # atomics (single thread)
                    size = 4 if funct3 == 2 else 8
                    addr = x[rs1] & MASK
                    old = mem.load(addr, size,
                                   signed=(size == 4))
                    funct5 = funct7 >> 2
                    if funct5 == 2:           # lr
                        x[rd] = old & MASK
                    elif funct5 == 3:         # sc: always succeeds
                        mem.store(addr, size, x[rs2])
                        x[rd] = 0
                    else:
                        b = x[rs2]
                        if size == 4:
                            b = s32(b) & MASK
                            old_u = old & 0xFFFFFFFF
                        else:
                            old_u = old
                        r = {0: old_u + b, 1: b, 4: old_u ^ b,
                             8: old_u | b, 12: old_u & b,
                             16: min(s64(old), s64(b)),
                             20: max(s64(old), s64(b)),
                             24: min(old_u, b & MASK),
                             28: max(old_u, b & MASK)}.get(funct5)
                        if r is None:
                            raise EmuError(
                                f"bad amo funct5={funct5}")
                        mem.store(addr, size, r)
                        x[rd] = old & MASK
                elif op == 0x73:              # system
                    if insn == 0x00000073:    # ecall
                        x[10] = self.syscall() & MASK
                    elif insn == 0x00100073:  # ebreak
                        raise EmuError(f"ebreak at pc={pc:#x} "
                                       f"a0={x[10]:#x} a1={x[11]:#x}")
                    elif funct3 in (1, 2, 3, 5, 6, 7):  # CSR
                        csr = (insn >> 20) & 0xFFF
                        old = self.csr.get(csr, 0)
                        src = ((insn >> 15) & 31) if funct3 >= 5 \
                            else x[rs1]
                        if funct3 in (1, 5):  # csrrw(i)
                            if rd != 0 or True:
                                self.csr[csr] = src & MASK
                        elif funct3 in (2, 6):  # csrrs(i)
                            if rs1 != 0:
                                self.csr[csr] = old | (src & MASK)
                        else:                 # csrrc(i)
                            if rs1 != 0:
                                self.csr[csr] = old & ~src & MASK
                        x[rd] = old
                    else:
                        raise EmuError(f"system insn {insn:#x} "
                                       f"at pc={pc:#x}")
                elif op == 0x0F:              # fence: nop
                    pass
                else:
                    raise EmuError(f"bad opcode {op:#x} insn "
                                   f"{insn:#x} at pc={pc:#x}")
                x[0] = 0
                pc = npc
        except ExitEmu as e:
            self.insns = insns
            return e.code, bytes(self.out), bytes(self.err)


    def _exec_c(self, insn, pc):
        """RV64C compressed instruction; returns next pc."""
        x, f, mem = self.x, self.f, self.mem
        op = insn & 3
        f3 = (insn >> 13) & 7
        npc = pc + 2
        def sext(v, bits):
            return v - (1 << bits) if v >= (1 << (bits - 1)) else v
        if op == 0:
            rdp = 8 + ((insn >> 2) & 7)
            rs1p = 8 + ((insn >> 7) & 7)
            if f3 == 0:                       # c.addi4spn
                imm = (((insn >> 7) & 0x30) | ((insn >> 5) & 1) << 6
                       | ((insn >> 4) & 1) << 2
                       | ((insn >> 2) & 1) << 3)
                # fields above already include rdp bits; recompute
                imm = (((insn >> 11) & 3) << 4 | ((insn >> 7) & 0xF) << 6
                       | ((insn >> 6) & 1) << 2
                       | ((insn >> 5) & 1) << 3)
                x[rdp] = (x[2] + imm) & MASK
            elif f3 in (1, 3, 5, 7):          # c.fld/c.ld/c.fsd/c.sd
                imm = (((insn >> 10) & 7) << 3
                       | ((insn >> 5) & 3) << 6)
                addr = (x[rs1p] + imm) & MASK
                if f3 == 1:
                    f[rdp] = mem.load(addr, 8)
                elif f3 == 3:
                    x[rdp] = mem.load(addr, 8)
                elif f3 == 5:
                    mem.store(addr, 8, f[rdp])
                else:
                    mem.store(addr, 8, x[rdp])
            elif f3 in (2, 6):                # c.lw/c.sw
                imm = (((insn >> 12) & 1) << 5
                       | ((insn >> 10) & 3) << 3
                       | ((insn >> 6) & 1) << 2)
                addr = (x[rs1p] + imm) & MASK
                if f3 == 2:
                    x[rdp] = mem.load(addr, 4, signed=True)
                else:
                    mem.store(addr, 4, x[rdp])
            else:
                raise EmuError(f"bad C op0 f3={f3} at pc={pc:#x}")
        elif op == 1:
            rd = (insn >> 7) & 31
            imm6 = sext(((insn >> 12) & 1) << 5
                        | ((insn >> 2) & 31), 6)
            if f3 == 0:                       # c.addi/c.nop
                if rd:
                    x[rd] = (x[rd] + imm6) & MASK
            elif f3 == 1:                     # c.addiw
                x[rd] = s32(x[rd] + imm6) & MASK
            elif f3 == 2:                     # c.li
                x[rd] = imm6 & MASK
            elif f3 == 3:
                if rd == 2:                   # c.addi16sp
                    imm = sext(((insn >> 12) & 1) << 9
                               | ((insn >> 6) & 1) << 4
                               | ((insn >> 5) & 1) << 6
                               | ((insn >> 3) & 3) << 7
                               | ((insn >> 2) & 1) << 5, 10)
                    x[2] = (x[2] + imm) & MASK
                else:                         # c.lui
                    x[rd] = s32(imm6 << 12) & MASK
            elif f3 == 4:
                rs1p = 8 + ((insn >> 7) & 7)
                sub = (insn >> 10) & 3
                shamt = ((insn >> 12) & 1) << 5 | ((insn >> 2) & 31)
                if sub == 0:                  # c.srli
                    x[rs1p] = x[rs1p] >> shamt
                elif sub == 1:                # c.srai
                    x[rs1p] = (s64(x[rs1p]) >> shamt) & MASK
                elif sub == 2:                # c.andi
                    x[rs1p] = x[rs1p] & (imm6 & MASK)
                else:
                    rs2p = 8 + ((insn >> 2) & 7)
                    kind = (insn >> 5) & 3
                    a, b = x[rs1p], x[rs2p]
                    if (insn >> 12) & 1:
                        r = {0: s32(a - b), 1: s32(a + b)}.get(kind)
                    else:
                        r = {0: a - b, 1: a ^ b, 2: a | b,
                             3: a & b}.get(kind)
                    if r is None:
                        raise EmuError(f"bad C alu at pc={pc:#x}")
                    x[rs1p] = r & MASK
            elif f3 == 5:                     # c.j
                imm = sext(((insn >> 12) & 1) << 11
                           | ((insn >> 11) & 1) << 4
                           | ((insn >> 9) & 3) << 8
                           | ((insn >> 8) & 1) << 10
                           | ((insn >> 7) & 1) << 6
                           | ((insn >> 6) & 1) << 7
                           | ((insn >> 3) & 7) << 1
                           | ((insn >> 2) & 1) << 5, 12)
                npc = (pc + imm) & MASK
            else:                             # c.beqz/c.bnez
                rs1p = 8 + ((insn >> 7) & 7)
                imm = sext(((insn >> 12) & 1) << 8
                           | ((insn >> 10) & 3) << 3
                           | ((insn >> 5) & 3) << 6
                           | ((insn >> 3) & 3) << 1
                           | ((insn >> 2) & 1) << 5, 9)
                if (x[rs1p] == 0) == (f3 == 6):
                    npc = (pc + imm) & MASK
        else:                                 # op == 2
            rd = (insn >> 7) & 31
            rs2 = (insn >> 2) & 31
            if f3 == 0:                       # c.slli
                shamt = ((insn >> 12) & 1) << 5 | ((insn >> 2) & 31)
                x[rd] = (x[rd] << shamt) & MASK
            elif f3 in (1, 3):                # c.fldsp/c.ldsp
                imm = (((insn >> 12) & 1) << 5
                       | ((insn >> 5) & 3) << 3
                       | ((insn >> 2) & 7) << 6)
                addr = (x[2] + imm) & MASK
                if f3 == 1:
                    f[rd] = mem.load(addr, 8)
                else:
                    x[rd] = mem.load(addr, 8)
            elif f3 == 2:                     # c.lwsp
                imm = (((insn >> 12) & 1) << 5
                       | ((insn >> 4) & 7) << 2
                       | ((insn >> 2) & 3) << 6)
                x[rd] = mem.load((x[2] + imm) & MASK, 4,
                                 signed=True)
            elif f3 == 4:
                if (insn >> 12) & 1:
                    if rd == 0 and rs2 == 0:
                        raise EmuError(f"c.ebreak at pc={pc:#x}")
                    if rs2 == 0:              # c.jalr
                        tgt = x[rd] & ~1 & MASK
                        x[1] = pc + 2
                        npc = tgt
                    else:                     # c.add
                        x[rd] = (x[rd] + x[rs2]) & MASK
                else:
                    if rs2 == 0:              # c.jr
                        npc = x[rd] & ~1 & MASK
                    else:                     # c.mv
                        x[rd] = x[rs2]
            elif f3 == 5:                     # c.fsdsp
                imm = (((insn >> 10) & 7) << 3
                       | ((insn >> 7) & 7) << 6)
                mem.store((x[2] + imm) & MASK, 8, f[rs2])
            elif f3 == 6:                     # c.swsp
                imm = (((insn >> 9) & 0xF) << 2
                       | ((insn >> 7) & 3) << 6)
                mem.store((x[2] + imm) & MASK, 4, x[rs2])
            else:                             # c.sdsp
                imm = (((insn >> 10) & 7) << 3
                       | ((insn >> 7) & 7) << 6)
                mem.store((x[2] + imm) & MASK, 8, x[rs2])
        x[0] = 0
        return npc

    def _op_fp(self, insn, rd, rs1, rs2, funct3, funct7):
        x, f = self.x, self.f
        # single precision: funct7 even variants of the .d ops.
        # Convert operands to double, run the .d path, round the
        # result back to float32 (NaN-boxed). Comparisons and
        # fcvt-to-int read the single value directly.
        if funct7 in (0x00, 0x04, 0x08, 0x0C, 0x2C, 0x10, 0x14):
            def s_of(bits):
                return struct.unpack(
                    "<f", struct.pack("<I", bits & 0xFFFFFFFF))[0]
            save1, save2 = f[rs1], f[rs2]
            f[rs1] = struct.unpack(
                "<Q", struct.pack("<d", s_of(save1)))[0]
            f[rs2] = struct.unpack(
                "<Q", struct.pack("<d", s_of(save2)))[0]
            self._op_fp(insn, rd, rs1, rs2, funct3, funct7 | 1)
            if rd != rs1:
                f[rs1] = save1
            if rd != rs2:
                f[rs2] = save2
            v = struct.unpack("<d", struct.pack("<Q", f[rd]))[0]
            f[rd] = struct.unpack(
                "<I", struct.pack("<f", v))[0] | 0xFFFFFFFF00000000
            return
        if funct7 == 0x50:                    # feq/flt/fle.s
            def s_of(bits):
                return struct.unpack(
                    "<f", struct.pack("<I", bits & 0xFFFFFFFF))[0]
            a, b = s_of(f[rs1]), s_of(f[rs2])
            x[rd] = int({2: a == b, 1: a < b, 0: a <= b}[funct3])
            return
        if funct7 == 0x60:                    # fcvt.*.s
            a = struct.unpack(
                "<f", struct.pack("<I", f[rs1] & 0xFFFFFFFF))[0]
            width, signed = {0: (32, True), 1: (32, False),
                             2: (64, True), 3: (64, False)}[rs2]
            x[rd] = self._fcvt_int(a, width, signed,
                                   funct3) & MASK
            return
        if funct7 == 0x68:                    # fcvt.s.*
            if rs2 == 0:
                v = float(s32(x[rs1]))
            elif rs2 == 1:
                v = float(x[rs1] & 0xFFFFFFFF)
            elif rs2 == 2:
                v = float(s64(x[rs1]))
            else:
                v = float(x[rs1])
            f[rd] = struct.unpack(
                "<I", struct.pack("<f", v))[0] | 0xFFFFFFFF00000000
            return
        if funct7 == 0x70 and rs2 == 0:       # fmv.x.w / fclass.s
            if funct3 == 0:
                x[rd] = s32(f[rs1]) & MASK
            else:
                a = struct.unpack(
                    "<f", struct.pack(
                        "<I", f[rs1] & 0xFFFFFFFF))[0]
                x[rd] = self._fclass(a)
            return
        if funct7 == 0x78 and rs2 == 0:       # fmv.w.x
            f[rd] = (x[rs1] & 0xFFFFFFFF) | 0xFFFFFFFF00000000
            return
        def d(bits):
            return struct.unpack("<d", struct.pack("<Q", bits))[0]
        def bits(v):
            return struct.unpack("<Q", struct.pack("<d", v))[0]
        a, b = d(f[rs1]), d(f[rs2])
        if funct7 == 0x01:                    # fadd.d
            f[rd] = bits(a + b)
        elif funct7 == 0x05:                  # fsub.d
            f[rd] = bits(a - b)
        elif funct7 == 0x09:                  # fmul.d
            f[rd] = bits(a * b)
        elif funct7 == 0x0D:                  # fdiv.d
            if b == 0.0:
                import math
                if a == 0.0 or a != a:
                    f[rd] = bits(float("nan"))
                else:
                    sign = math.copysign(1.0, a) * math.copysign(1.0, b)
                    f[rd] = bits(math.copysign(float("inf"), sign))
            else:
                f[rd] = bits(a / b)
        elif funct7 == 0x2D and rs2 == 0:     # fsqrt.d
            import math
            f[rd] = bits(math.sqrt(a) if a >= 0 else float("nan"))
        elif funct7 == 0x11:                  # fsgnj.d family
            ab, bb = f[rs1], f[rs2]
            if funct3 == 0:
                f[rd] = (ab & (MASK >> 1)) | (bb & (1 << 63))
            elif funct3 == 1:
                f[rd] = (ab & (MASK >> 1)) | (~bb & (1 << 63))
            else:
                f[rd] = ab ^ (bb & (1 << 63))
        elif funct7 == 0x15:                  # fmin/fmax.d
            import math
            if a != a:
                r = b
            elif b != b:
                r = a
            elif funct3 == 0:
                r = min(a, b)
            else:
                r = max(a, b)
            if r == 0.0 and a == 0.0 and b == 0.0:
                want_neg = (funct3 == 0)
                r = math.copysign(0.0, -1.0 if want_neg else 1.0)
            f[rd] = bits(r)
        elif funct7 == 0x51:                  # feq/flt/fle.d
            x[rd] = int({2: a == b, 1: a < b, 0: a <= b}[funct3])
        elif funct7 == 0x61:                  # fcvt.l.d etc
            import math
            if rs2 == 0:                      # fcvt.w.d
                v = self._fcvt_int(a, 32, True, funct3)
            elif rs2 == 1:
                v = self._fcvt_int(a, 32, False, funct3)
            elif rs2 == 2:
                v = self._fcvt_int(a, 64, True, funct3)
            elif rs2 == 3:
                v = self._fcvt_int(a, 64, False, funct3)
            else:
                raise EmuError("bad fcvt to int")
            x[rd] = v & MASK
        elif funct7 == 0x69:                  # fcvt.d.l etc
            if rs2 == 0:
                v = float(s32(x[rs1]))
            elif rs2 == 1:
                v = float(x[rs1] & 0xFFFFFFFF)
            elif rs2 == 2:
                v = float(s64(x[rs1]))
            elif rs2 == 3:
                v = float(x[rs1])
            else:
                raise EmuError("bad fcvt from int")
            f[rd] = bits(v)
        elif funct7 == 0x71 and rs2 == 0:
            if funct3 == 0:                   # fmv.x.d
                x[rd] = f[rs1]
            elif funct3 == 1:                 # fclass.d
                x[rd] = self._fclass(a)
            else:
                raise EmuError("bad fmv.x.d")
        elif funct7 == 0x79 and rs2 == 0:     # fmv.d.x
            f[rd] = x[rs1]
        elif funct7 == 0x21 and rs2 == 0:     # fcvt.d.s
            f[rd] = bits(struct.unpack(
                "<f", struct.pack("<I", f[rs1] & 0xFFFFFFFF))[0])
        elif funct7 == 0x20 and rs2 == 1:     # fcvt.s.d
            f[rd] = struct.unpack(
                "<I", struct.pack("<f", a))[0] | 0xFFFFFFFF00000000
        else:
            raise EmuError(f"bad op-fp funct7={funct7:#x}")

    @staticmethod
    def _fcvt_int(a, width, signed, rm=7):
        # rm: 0 RNE, 1 RTZ, 2 RDN, 3 RUP, 4 RMM, 7 dynamic (frm
        # defaults to RNE; Tok emits rtz for i64(f64))
        import math
        if a != a:
            return (1 << (width - 1)) - 1 if signed else (1 << width) - 1
        lo = -(1 << (width - 1)) if signed else 0
        hi = (1 << (width - 1)) - 1 if signed else (1 << width) - 1
        if a == float("inf"):
            return hi
        if a == float("-inf"):
            return lo
        if rm == 1:
            v = math.trunc(a)
        elif rm == 2:
            v = math.floor(a)
        elif rm == 3:
            v = math.ceil(a)
        elif rm == 4:
            v = math.floor(a + 0.5) if a >= 0 else math.ceil(a - 0.5)
        else:                         # RNE / dynamic
            v = round(a)              # Python round is ties-to-even
        return max(lo, min(hi, v))

    @staticmethod
    def _fclass(a):
        import math
        if a != a:
            return 1 << 9
        if a == float("-inf"):
            return 1 << 0
        if a == float("inf"):
            return 1 << 7
        if a == 0.0:
            return 1 << (3 if math.copysign(1, a) < 0 else 4)
        if abs(a) < 2.2250738585072014e-308:
            return 1 << (2 if a < 0 else 5)
        return 1 << (1 if a < 0 else 6)

def run_elf(path, argv=None, env=None, cwd=None, max_insns=2_000_000_000):
    emu = RV64Linux(path, argv or [path], env=env, cwd=cwd,
                    max_insns=max_insns)
    code, out, err = emu.run()
    return code, out, err, emu.insns

if __name__ == "__main__":
    emu = RV64Linux(sys.argv[1], sys.argv[1:],
                    env=dict(os.environ))
    try:
        code, out, err = emu.run()
    except EmuError:
        sys.stdout.buffer.write(bytes(emu.out))
        sys.stderr.buffer.write(bytes(emu.err))
        print(f"[emu: {emu.insns} insns, error; "
              f"unknown syscalls {emu.unknown_syscalls}]",
              file=sys.stderr)
        raise
    n = emu.insns
    sys.stdout.buffer.write(out)
    sys.stderr.buffer.write(err)
    print(f"[emu: {n} insns, exit {code}]", file=sys.stderr)
    sys.exit(code)
