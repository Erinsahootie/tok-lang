/* posix-shim.c - minimal POSIX surface for the Tok AI tools on
 * Windows, implemented over Win32 + a few msvcrt underscore names.
 *
 * Why: tokpack/tokindex/tokbrief/tokpatch/tokdigest are written in
 * Tok and reach directory walking / file metadata through
 * `extern fn` to POSIX libc (opendir, readdir, lstat, ...).
 * msvcrt.dll does NOT export those names (they are mingw-isms), so
 * a cross-linked .exe importing them from msvcrt.dll would fail to
 * start on real Windows. This shim provides them, with the exact
 * struct layouts the Tok sources read:
 *   struct dirent: d_reclen (u16) at byte 16, d_type at 18,
 *                  d_name at 19 (glibc x86-64 layout; tools copy
 *                  reclen-bounded starting at d_type, so reclen
 *                  MUST be set or every entry is skipped)
 *   struct stat:   st_mode (u32) at byte 24, st_size (i64) at 48
 *                  (glibc x86-64 layout; buffer zeroed first)
 *
 * NOT provided: fork/execvp/pipe/dup2/waitpid - tokproof's process
 * model has no Windows equivalent here, so tokproof is not shipped
 * in the Windows zip (needs a CreateProcess port).
 *
 * Build (see ../build-windows.sh): clang --target=x86_64-pc-windows-msvc
 * -c posix-shim.c, link the .obj into each tool with lld-link.
 * No CRT startup is assumed: allocation goes through HeapAlloc and
 * string/memory helpers are implemented here, so the tools link
 * against kernel32 only.
 */
/* Freestanding: no windows.h, so this also cross-compiles from
 * Linux (clang --target=x86_64-pc-windows-msvc) for zip-content
 * simulation. Only the Win32 surface used below is declared. */
#include <stddef.h>
typedef void *HANDLE;
typedef unsigned long DWORD;
typedef int BOOL;
typedef struct {
    DWORD dwLowDateTime, dwHighDateTime;
} FILETIME;
typedef struct {
    DWORD dwFileAttributes;
    FILETIME ftCreationTime, ftLastAccessTime, ftLastWriteTime;
    DWORD nFileSizeHigh, nFileSizeLow;
    DWORD dwReserved0, dwReserved1;
    char cFileName[260];
    char cAlternateFileName[14];
} WIN32_FIND_DATAA;
typedef struct {
    DWORD dwFileAttributes;
    FILETIME ftCreationTime, ftLastAccessTime, ftLastWriteTime;
    DWORD nFileSizeHigh, nFileSizeLow;
} WIN32_FILE_ATTRIBUTE_DATA;
#define INVALID_HANDLE_VALUE ((HANDLE)(long long)-1)
#define INVALID_FILE_ATTRIBUTES ((DWORD)-1)
#define FILE_ATTRIBUTE_DIRECTORY 0x10
#define FILE_ATTRIBUTE_READONLY 0x1
#define HEAP_ZERO_MEMORY 0x8
#define MOVEFILE_REPLACE_EXISTING 0x1
#define STD_INPUT_HANDLE ((DWORD)-10)
#define STD_OUTPUT_HANDLE ((DWORD)-11)
#define STD_ERROR_HANDLE ((DWORD)-12)
#define MAX_PATH 260
__declspec(dllimport) HANDLE GetProcessHeap(void);
__declspec(dllimport) void *HeapAlloc(HANDLE, DWORD, size_t);
__declspec(dllimport) BOOL HeapFree(HANDLE, DWORD, void *);
__declspec(dllimport) HANDLE FindFirstFileA(const char *, WIN32_FIND_DATAA *);
__declspec(dllimport) BOOL FindNextFileA(HANDLE, WIN32_FIND_DATAA *);
__declspec(dllimport) BOOL FindClose(HANDLE);
__declspec(dllimport) BOOL GetFileAttributesExA(const char *, int,
                                                WIN32_FILE_ATTRIBUTE_DATA *);
__declspec(dllimport) DWORD GetFileAttributesA(const char *);
__declspec(dllimport) BOOL SetFileAttributesA(const char *, DWORD);
__declspec(dllimport) HANDLE GetStdHandle(DWORD);
__declspec(dllimport) BOOL ReadFile(HANDLE, void *, DWORD, DWORD *, void *);
__declspec(dllimport) BOOL CreateDirectoryA(const char *, void *);
__declspec(dllimport) BOOL MoveFileExA(const char *, const char *, DWORD);
__declspec(dllimport) BOOL DeleteFileA(const char *);
__declspec(dllimport) DWORD GetCurrentDirectoryA(DWORD, char *);
__declspec(dllimport) DWORD GetEnvironmentVariableA(const char *, char *,
                                                    DWORD);
__declspec(dllimport) void GetSystemTimeAsFileTime(FILETIME *);
__declspec(dllimport) DWORD GetCurrentProcessId(void);

/* ---- tiny libc bits the tools import ---- */
void *memcpy(void *dst, const void *src, size_t n) {
    unsigned char *d = dst; const unsigned char *s = src;
    for (size_t i = 0; i < n; i++) d[i] = s[i];
    return dst;
}
void *memset(void *dst, int c, size_t n) {
    unsigned char *d = dst;
    for (size_t i = 0; i < n; i++) d[i] = (unsigned char)c;
    return dst;
}
static size_t shim_strlen(const char *s) {
    size_t n = 0; while (s[n]) n++; return n;
}
static void *shim_alloc(size_t n) {
    return HeapAlloc(GetProcessHeap(), HEAP_ZERO_MEMORY, n);
}
static void shim_free(void *p) {
    if (p) HeapFree(GetProcessHeap(), 0, p);
}

/* ---- directory walking ---- */
typedef struct {
    HANDLE find;
    WIN32_FIND_DATAA data;
    int first;                 /* data already holds an entry */
    unsigned char dirent[512]; /* d_type@18, d_name@19, room for 400B copy */
} shim_dir;

void *opendir(const char *path) {
    char pattern[MAX_PATH];
    size_t n = shim_strlen(path);
    if (n + 3 >= sizeof pattern) return NULL;
    memcpy(pattern, path, n);
    if (n && pattern[n - 1] != '/' && pattern[n - 1] != '\\')
        pattern[n++] = '/';
    pattern[n++] = '*'; pattern[n] = 0;
    shim_dir *d = shim_alloc(sizeof *d);
    if (!d) return NULL;
    d->find = FindFirstFileA(pattern, &d->data);
    if (d->find == INVALID_HANDLE_VALUE) { shim_free(d); return NULL; }
    d->first = 1;
    return d;
}

void *readdir(void *vp) {
    shim_dir *d = vp;
    if (!d->first && !FindNextFileA(d->find, &d->data)) return NULL;
    d->first = 0;
    memset(d->dirent, 0, sizeof d->dirent);
    d->dirent[18] = (d->data.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY)
                        ? 4 /* DT_DIR */ : 8 /* DT_REG */;
    size_t n = shim_strlen(d->data.cFileName);
    if (n > 255) n = 255;
    memcpy(d->dirent + 19, d->data.cFileName, n);
    unsigned reclen = 19 + (unsigned)n + 1;
    d->dirent[16] = (unsigned char)(reclen & 0xff);
    d->dirent[17] = (unsigned char)(reclen >> 8);
    return d->dirent;
}

int closedir(void *vp) {
    shim_dir *d = vp;
    if (!d) return -1;
    FindClose(d->find);
    shim_free(d);
    return 0;
}

/* ---- stat (glibc x86-64 layout at the offsets the tools read) ---- */
static int shim_stat(const char *path, void *buf) {
    WIN32_FILE_ATTRIBUTE_DATA fad;
    if (!GetFileAttributesExA(path, 0 /* GetFileExInfoStandard */, &fad))
        return -1;
    unsigned char *b = buf;
    memset(b, 0, 256);
    unsigned int mode =
        (fad.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY)
            ? (0040000u | 0755u)   /* S_IFDIR */
            : (0100000u | 0644u);  /* S_IFREG */
    memcpy(b + 24, &mode, 4);                    /* st_mode */
    long long size = ((long long)fad.nFileSizeHigh << 32) |
                     fad.nFileSizeLow;
    memcpy(b + 48, &size, 8);                    /* st_size */
    return 0;
}
int stat(const char *path, void *buf)  { return shim_stat(path, buf); }
int lstat(const char *path, void *buf) { return shim_stat(path, buf); }

/* ---- fd / path helpers (msvcrt underscore names via Win32) ---- */
long long read(int fd, void *buf, size_t n) {
    HANDLE h = GetStdHandle(fd == 0 ? STD_INPUT_HANDLE
                          : fd == 1 ? STD_OUTPUT_HANDLE
                                    : STD_ERROR_HANDLE);
    if (h == INVALID_HANDLE_VALUE || !h) return -1;
    DWORD got = 0;
    if (!ReadFile(h, buf, (DWORD)n, &got, NULL)) return -1;
    return (long long)got;
}
int mkdir(const char *path, int mode) {
    (void)mode;
    return CreateDirectoryA(path, NULL) ? 0 : -1;
}
int rename(const char *oldp, const char *newp) {
    return MoveFileExA(oldp, newp, MOVEFILE_REPLACE_EXISTING) ? 0 : -1;
}
int unlink(const char *path) { return DeleteFileA(path) ? 0 : -1; }
int chmod(const char *path, int mode) {
    DWORD attrs = GetFileAttributesA(path);
    if (attrs == INVALID_FILE_ATTRIBUTES) return -1;
    if (mode & 0200) attrs &= ~FILE_ATTRIBUTE_READONLY;
    else attrs |= FILE_ATTRIBUTE_READONLY;
    return SetFileAttributesA(path, attrs) ? 0 : -1;
}
int access(const char *path, int mode) {
    (void)mode;
    return GetFileAttributesA(path) == INVALID_FILE_ATTRIBUTES ? -1 : 0;
}
char *getenv(const char *name) {
    /* tokpack's saved-pack cache looks up HOME (unset on Windows:
       returns NULL, cache then needs --cache-dir; USERPROFILE is
       honoured as the HOME equivalent). Static buffer, like libc. */
    static char buf[4096];
    DWORD n = GetEnvironmentVariableA(name, buf, sizeof buf);
    if (!n && name[0] == 'H' && name[1] == 'O' && name[2] == 'M' &&
        name[3] == 'E' && !name[4])
        n = GetEnvironmentVariableA("USERPROFILE", buf, sizeof buf);
    return (n && n < sizeof buf) ? buf : NULL;
}
long long time(long long *t) {
    /* tokloop first/last-seen stamps: FILETIME is 100ns ticks
       since 1601; convert to Unix seconds. */
    FILETIME ft;
    GetSystemTimeAsFileTime(&ft);
    unsigned long long ticks =
        ((unsigned long long)ft.dwHighDateTime << 32) | ft.dwLowDateTime;
    long long secs = (long long)(ticks / 10000000ULL) - 11644473600LL;
    if (t) *t = secs;
    return secs;
}
int getpid(void) { return (int)GetCurrentProcessId(); }
char *getcwd(char *buf, size_t size) {
    DWORD n = GetCurrentDirectoryA((DWORD)size, buf);
    return (n && n < size) ? buf : NULL;
}
