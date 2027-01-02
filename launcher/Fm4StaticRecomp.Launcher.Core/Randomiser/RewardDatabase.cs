// Copyright (c) 2027, AaronLeoCooper
// BSD 3-Clause License: see LICENSE in the repository root.
using System.Runtime.InteropServices;

namespace Fm4StaticRecomp.Launcher.Core.Randomiser;

// Only system SQLite. The input databases are opened read-only. Writes are
// restricted to a fresh, unpublished copy made by RewardCatalogue.
internal sealed class RewardDatabase : IDisposable
{
    private readonly nint _db;
    private const string Library = "fm4-system-sqlite";

    static RewardDatabase() =>
        NativeLibrary.SetDllImportResolver(typeof(RewardDatabase).Assembly, (name, _, _) =>
            name != Library ? 0 : OperatingSystem.IsWindows()
                ? NativeLibrary.Load(Path.Combine(Environment.SystemDirectory, "winsqlite3.dll"))
                : NativeLibrary.Load(OperatingSystem.IsMacOS() ? "/usr/lib/libsqlite3.dylib" : "libsqlite3.so.0"));

    [DllImport(Library, CallingConvention = CallingConvention.Cdecl)]
    private static extern int sqlite3_open_v2([MarshalAs(UnmanagedType.LPUTF8Str)] string path,
        out nint handle, int flags, nint vfs);

    [DllImport(Library, CallingConvention = CallingConvention.Cdecl)]
    private static extern int sqlite3_close(nint db);

    [DllImport(Library, CallingConvention = CallingConvention.Cdecl)]
    private static extern nint sqlite3_errmsg(nint db);

    [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
    private delegate int Callback(nint context, int count, nint values, nint names);

    [DllImport(Library, CallingConvention = CallingConvention.Cdecl)]
    private static extern int sqlite3_exec(nint db, [MarshalAs(UnmanagedType.LPUTF8Str)] string sql,
        Callback callback, nint context, nint error);

    public RewardDatabase(string path, bool writable = false)
    {
        if (sqlite3_open_v2(path, out _db, writable ? 2 : 1, 0) == 0) return;
        Dispose();
        throw new InvalidDataException($"Cannot open {path} for Randomiser.");
    }

    public void Dispose() => sqlite3_close(_db);

    public List<string[]> Query(string sql)
    {
        var rows = new List<string[]>();
        int Read(nint context, int count, nint values, nint names)
        {
            var row = new string[count];
            for (var i = 0; i < count; i++)
                row[i] = Marshal.PtrToStringUTF8(Marshal.ReadIntPtr(values, i * IntPtr.Size)) ?? "";
            rows.Add(row);
            return 0;
        }
        if (sqlite3_exec(_db, sql, Read, 0, 0) != 0)
            throw new InvalidDataException($"Randomiser database error. {Marshal.PtrToStringUTF8(sqlite3_errmsg(_db))}");
        return rows;
    }
}
