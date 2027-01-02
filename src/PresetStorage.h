#pragma once

// ADR-0085. Private to PresetManager.cpp. All I/O runs on the command
// side. An observed name is never permission to replace its next occupant.
#include <juce_core/juce_core.h>
#include <cerrno>
#include <cstdint>
#include <cstring>
#include <cwchar>
#include <new>
#include <utility>

#if JUCE_WINDOWS
 #ifndef NOMINMAX
  #define NOMINMAX
 #endif
 #include <windows.h>
#else
 #include <fcntl.h>
 #include <sys/stat.h>
 #include <unistd.h>
 #if JUCE_MAC
  #include <sys/mount.h>
 #elif JUCE_LINUX
  #include <sys/vfs.h>
 #endif
#endif

namespace anamorph::presetStorage
{
enum class Kind { unknown, absent, present };

struct Identity
{
    std::uint64_t volume = 0, file = 0;

    bool operator== (const Identity& other) const noexcept
    {
        return volume == other.volume && file == other.file;
    }

    juce::String stage() const
    {
        return ".anamorph-replace-" + juce::String::toHexString (volume)
             + "-" + juce::String::toHexString (file) + ".tmp";
    }
};

// Keep directory and revision open across deferred admission. A deleted
// file's number cannot be recycled into a different approval while pinned.
struct Handle
{
    Handle() = default;
    Handle (const Handle&) = delete;
    Handle& operator= (const Handle&) = delete;
    ~Handle() { close(); }

   #if JUCE_WINDOWS
    HANDLE value = INVALID_HANDLE_VALUE;
    bool close()
    {
        return value == INVALID_HANDLE_VALUE
            || CloseHandle (std::exchange (value, INVALID_HANDLE_VALUE)) != 0;
    }
   #else
    int value = -1;
    bool close()
    {
        return value == -1 || ::close (std::exchange (value, -1)) == 0;
    }
   #endif
};

struct Directory
{
    Handle handle;
    Identity id;
    juce::File root;

    // Check the application-owned directories below the OS data root,
    // including before making a missing child. A redirected system data
    // root itself is not a substituted product subdirectory.
    int ancestors = 0;
    static bool directPath (juce::File folder, int parents)
    {
        for (int n = 0; n <= parents; ++n)
        {
           #if JUCE_WINDOWS
            const auto flags = GetFileAttributesW (folder.getFullPathName().toWideCharPointer());
            if (flags == INVALID_FILE_ATTRIBUTES)
            {
                const auto error = GetLastError();
                if (error != ERROR_FILE_NOT_FOUND && error != ERROR_PATH_NOT_FOUND) return false;
            }
            else if ((flags & (FILE_ATTRIBUTE_DIRECTORY | FILE_ATTRIBUTE_REPARSE_POINT)) != FILE_ATTRIBUTE_DIRECTORY)
                return false;
           #else
            struct stat st {};
            if (::lstat (folder.getFullPathName().toRawUTF8(), &st) != 0)
            {
                if (errno != ENOENT) return false;
            }
            else if (! S_ISDIR (st.st_mode))
                return false;
           #endif
            folder = folder.getParentDirectory();
        }
        return true;
    }

    bool open (const juce::File& folder);
    bool prepare (const juce::File& folder, int parents)
    {
        ancestors = parents;
        return directPath (folder, ancestors) && folder.createDirectory().wasOk()
            && open (folder) && directPath (folder, ancestors);
    }
    bool samePath() const
    {
        Directory now;
        return directPath (root, ancestors) && now.open (root) && now.id == id;
    }

    Kind pin (const juce::String& name, Handle&, Identity&, juce::MemoryBlock*, size_t limit) const;
    bool create (const juce::String& name, Handle&) const;
    bool publish (const juce::String& stage, const juce::String& name, bool replacing) const;
    void discard (const juce::String& name) const;
};

#if JUCE_WINDOWS
inline constexpr DWORD sharing = FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE;

inline bool identify (const Handle& handle, Identity& id, bool folder, std::uint64_t& size)
{
    BY_HANDLE_FILE_INFORMATION info {};
    if (handle.value == INVALID_HANDLE_VALUE || GetFileType (handle.value) != FILE_TYPE_DISK
        || ! GetFileInformationByHandle (handle.value, &info)
        || (info.dwFileAttributes & FILE_ATTRIBUTE_REPARSE_POINT) != 0
        || ((info.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) != 0) != folder
        || (! folder && info.nNumberOfLinks != 1))
        return false;

    id = { info.dwVolumeSerialNumber, (std::uint64_t (info.nFileIndexHigh) << 32) | info.nFileIndexLow };
    size = (std::uint64_t (info.nFileSizeHigh) << 32) | info.nFileSizeLow;
    return id.file != 0;
}

inline bool Directory::open (const juce::File& folder)
{
    root = folder;
    const auto path = root.getFullPathName().toWideCharPointer();
    wchar_t volume[MAX_PATH] {}, format[32] {};
    if (! GetVolumePathNameW (path, volume, MAX_PATH) || GetDriveTypeW (volume) != DRIVE_FIXED)
        return false;

    handle.value = CreateFileW (path, FILE_READ_ATTRIBUTES, sharing, nullptr, OPEN_EXISTING,
                                FILE_FLAG_BACKUP_SEMANTICS | FILE_FLAG_OPEN_REPARSE_POINT, nullptr);
    std::uint64_t ignored = 0;
    return identify (handle, id, true, ignored)
        && GetVolumeInformationByHandleW (handle.value, nullptr, 0, nullptr, nullptr, nullptr, format, 32)
        && juce::String (format) == "NTFS";
}

inline Kind Directory::pin (const juce::String& name, Handle& file, Identity& key,
                            juce::MemoryBlock* contents, size_t limit) const
{
    const auto path = root.getChildFile (name).getFullPathName();
    file.value = CreateFileW (path.toWideCharPointer(),
                              GENERIC_READ, sharing, nullptr, OPEN_EXISTING,
                              FILE_FLAG_OPEN_REPARSE_POINT, nullptr);
    if (file.value == INVALID_HANDLE_VALUE)
        return GetLastError() == ERROR_FILE_NOT_FOUND ? Kind::absent : Kind::unknown;

    std::uint64_t size = 0;
    if (! identify (file, key, false, size) || key.volume != id.volume)
        return Kind::unknown;
    if (contents == nullptr) return Kind::present;
    if (size > limit) return Kind::unknown;

    contents->setSize (static_cast<size_t> (size));
    DWORD got = 0;
    char extra {};
    if ((size > 0 && (! ReadFile (file.value, contents->getData(), (DWORD) size, &got, nullptr)
                      || got != size))
        || ! ReadFile (file.value, &extra, 1, &got, nullptr) || got != 0)
        return Kind::unknown;
    return Kind::present;
}

inline bool Directory::create (const juce::String& name, Handle& file) const
{
    file.value = CreateFileW (root.getChildFile (name).getFullPathName().toWideCharPointer(),
                              GENERIC_WRITE | FILE_READ_ATTRIBUTES, FILE_SHARE_READ, nullptr,
                              CREATE_NEW, FILE_ATTRIBUTE_NORMAL, nullptr);
    return file.value != INVALID_HANDLE_VALUE;
}

inline bool writeAndFlush (const Handle& handle, const juce::MemoryBlock& bytes)
{
    DWORD done = 0;
    return WriteFile (handle.value, bytes.getData(), (DWORD) bytes.getSize(), &done, nullptr)
        && done == bytes.getSize() && FlushFileBuffers (handle.value);
}

inline bool Directory::publish (const juce::String& stage, const juce::String& name, bool replacing) const
{
    const auto from = root.getChildFile (stage).getFullPathName();
    const auto to = root.getChildFile (name).getFullPathName();
    if (! replacing)
        return MoveFileExW (from.toWideCharPointer(), to.toWideCharPointer(), 0) != 0;

    // The destination may still have read pins in other editors. Use the
    // extended rename operation with POSIX semantics. A volume or OS which
    // cannot honour this must refuse rather than deleting the old file.
    Handle source;
    source.value = CreateFileW (from.toWideCharPointer(), DELETE, sharing, nullptr, OPEN_EXISTING,
                                FILE_FLAG_OPEN_REPARSE_POINT, nullptr);
    if (source.value == INVALID_HANDLE_VALUE) return false;
    const auto length = std::wcslen (to.toWideCharPointer()) * sizeof (wchar_t);
    juce::MemoryBlock buffer (sizeof (FILE_RENAME_INFO) + length, true);
    auto* info = new (buffer.getData()) FILE_RENAME_INFO {};
    // FILE_RENAME_INFO starts with a DWORD of flags for FileRenameInfoEx.
    // Older deployment headers expose only its BOOLEAN union member.
    const DWORD flags = 0x1 | 0x2; // REPLACE_IF_EXISTS | POSIX_SEMANTICS
    std::memcpy (info, &flags, sizeof (flags));
    info->FileNameLength = static_cast<DWORD> (length);
    std::memcpy (info->FileName, to.toWideCharPointer(), length);
    return SetFileInformationByHandle (source.value, static_cast<FILE_INFO_BY_HANDLE_CLASS> (22),
                                       info, static_cast<DWORD> (buffer.getSize())) != 0;
}

inline void Directory::discard (const juce::String& name) const
{
    DeleteFileW (root.getChildFile (name).getFullPathName().toWideCharPointer());
}
#else
inline Identity identity (const struct stat& state)
{
    return { static_cast<std::uint64_t> (state.st_dev), static_cast<std::uint64_t> (state.st_ino) };
}

inline bool identify (const Handle& handle, Identity& id, bool folder, std::uint64_t& size)
{
    struct stat st {};
    if (::fstat (handle.value, &st) != 0 || st.st_ino == 0 || st.st_size < 0
        || (folder ? ! S_ISDIR (st.st_mode) : (! S_ISREG (st.st_mode) || st.st_nlink != 1)))
        return false;
    id = identity (st);
    size = static_cast<std::uint64_t> (st.st_size);
    return true;
}

inline bool Directory::open (const juce::File& folder)
{
    root = folder;
    handle.value = ::open (root.getFullPathName().toRawUTF8(), O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC);
    std::uint64_t ignored = 0;
    if (! identify (handle, id, true, ignored)) return false;
   #if JUCE_MAC
    struct statfs fs {};
    return ::fstatfs (handle.value, &fs) == 0 && (fs.f_flags & MNT_LOCAL) != 0
        && (std::strcmp (fs.f_fstypename, "apfs") == 0 || std::strcmp (fs.f_fstypename, "hfs") == 0);
   #elif JUCE_LINUX
    struct statfs fs {};
    if (::fstatfs (handle.value, &fs) != 0) return false;
    switch (static_cast<std::uint32_t> (fs.f_type))
    {
        case 0xef53: case 0x58465342: case 0x9123683e: // ext, XFS, Btrfs
        case 0x01021994: case 0x794c7630:              // tmpfs, overlay
        case 0xf2f52010: case 0x2fc12fc1:              // F2FS, ZFS
            return true;
        default: return false;
    }
   #else
    return false;
   #endif
}

inline Kind Directory::pin (const juce::String& name, Handle& file, Identity& key,
                            juce::MemoryBlock* contents, size_t limit) const
{
    const auto* leaf = name.toRawUTF8();
    struct stat st {};
    if (::fstatat (handle.value, leaf, &st, AT_SYMLINK_NOFOLLOW) != 0)
        return errno == ENOENT ? Kind::absent : Kind::unknown;
    if (! S_ISREG (st.st_mode) || st.st_nlink != 1 || st.st_dev != static_cast<dev_t> (id.volume))
        return Kind::unknown;

    file.value = ::openat (handle.value, leaf, O_RDONLY | O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC);
    std::uint64_t size = 0;
    if (! identify (file, key, false, size) || ! (key == identity (st))) return Kind::unknown;
    if (contents == nullptr) return Kind::present;
    if (size > limit) return Kind::unknown;

    contents->setSize (static_cast<size_t> (size));
    char extra {};
    if ((size > 0 && ::read (file.value, contents->getData(), contents->getSize()) != static_cast<ssize_t> (size))
        || ::read (file.value, &extra, 1) != 0)
        return Kind::unknown;
    return Kind::present;
}

inline bool Directory::create (const juce::String& name, Handle& file) const
{
    file.value = ::openat (handle.value, name.toRawUTF8(),
                           O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC, 0600);
    return file.value >= 0;
}

inline bool writeAndFlush (const Handle& handle, const juce::MemoryBlock& bytes)
{
    return ::write (handle.value, bytes.getData(), bytes.getSize()) == static_cast<ssize_t> (bytes.getSize())
        && ::fsync (handle.value) == 0;
}

inline bool Directory::publish (const juce::String& stage, const juce::String& name, bool replacing) const
{
    const auto fd = handle.value;
    if (replacing)
        return ::renameat (fd, stage.toRawUTF8(), fd, name.toRawUTF8()) == 0;

    // linkat has no overwrite mode. The second name is our private stage,
    // never a partial preset. A failed link leaves a competing file alone.
    if (::linkat (fd, stage.toRawUTF8(), fd, name.toRawUTF8(), 0) != 0) return false;
    discard (stage);
    return true;
}

inline void Directory::discard (const juce::String& name) const
{
    ::unlinkat (handle.value, name.toRawUTF8(), 0);
}
#endif

// ADR-0085. Get the catalog spelling of a pinned direct child. This
// lookup supplies metadata only. Neither string folding nor an inode
// number without its volume can authorize a write.
inline juce::File catalogEntry (const Directory& dir, const juce::String& requested, const Identity& expected)
{
   #if JUCE_WINDOWS
    const auto path = dir.root.getChildFile (requested).getFullPathName();
    WIN32_FIND_DATAW data {};
    const auto search = FindFirstFileW (path.toWideCharPointer(), &data);
    if (search == INVALID_HANDLE_VALUE) return {};
    FindClose (search);
    const juce::String leaf (data.cFileName);
    Handle file;
    Identity id;
    if (dir.pin (leaf, file, id, nullptr, 0) == Kind::present && id == expected)
        return dir.root.getChildFile (leaf);
   #else
    juce::ignoreUnused (requested);
    // Match refresh(), including JUCE's precomposed names on macOS.
    // Query attributes relative to the pinned folder. Never open a
    // sibling for content or follow a symlink to find a matching sound.
    for (const auto& item : juce::RangedDirectoryIterator (dir.root, false, "*", juce::File::findFiles,
                                                           juce::File::FollowSymlinks::no))
    {
        const auto& file = item.getFile();
        struct stat st {};
        if (::fstatat (dir.handle.value, file.getFileName().toRawUTF8(), &st, AT_SYMLINK_NOFOLLOW) == 0
            && S_ISREG (st.st_mode) && st.st_nlink == 1 && identity (st) == expected)
            return file;
    }
   #endif
    return {};
}

struct Revision
{
    Handle handle;
    Identity id;
    juce::MemoryBlock bytes;
    Kind kind = Kind::unknown;

    void inspect (const Directory& dir, const juce::String& name, size_t limit)
    {
        kind = dir.pin (name, handle, id, &bytes, limit);
    }

    bool matches (const Directory& dir, const juce::String& name, size_t limit) const
    {
        if (kind == Kind::unknown || ! dir.samePath()) return false;
        Revision now;
        now.inspect (dir, name, limit);
        return kind == now.kind && (kind == Kind::absent || (id == now.id && bytes == now.bytes));
    }
};

// The verified sibling itself arbitrates writers of the same revision.
// There is no second resource to acquire. An old or busy stage is never
// opened for write, reclaimed, waited on or treated as our own.
struct Stage
{
    const Directory& dir;
    juce::String leaf;
    Identity id;
    bool owned = false;

    ~Stage()
    {
        if (! owned) return;
        Handle file;
        Identity actual;
        if (dir.pin (leaf, file, actual, nullptr, 0) == Kind::present && actual == id)
            dir.discard (leaf);
    }

    bool write (const juce::MemoryBlock& bytes)
    {
        Handle out;
        std::uint64_t ignored = 0;
        if (! dir.create (leaf, out) || ! identify (out, id, false, ignored)) return false;
        owned = true;
        if (! writeAndFlush (out, bytes) || ! out.close()) return false;

        Revision stored;
        stored.inspect (dir, leaf, bytes.getSize());
        return stored.kind == Kind::present && id == stored.id && stored.bytes == bytes;
    }

    bool commit (const juce::String& name, bool replacing)
    {
        Handle file;
        Identity actual;
        if (! owned || dir.pin (leaf, file, actual, nullptr, 0) != Kind::present || ! (actual == id))
            return false;
        if (! dir.publish (leaf, name, replacing)) return false;
        owned = false;
        return true;
    }
};
}
