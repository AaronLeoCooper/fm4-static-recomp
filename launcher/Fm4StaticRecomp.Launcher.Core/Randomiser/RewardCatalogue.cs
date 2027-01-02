// Copyright (c) 2027, AaronLeoCooper
// BSD 3-Clause License: see LICENSE in the repository root.
using System.Buffers.Binary;
using System.Globalization;
using System.IO.Compression;
using System.Text;

namespace Fm4StaticRecomp.Launcher.Core.Randomiser;

internal sealed class RewardCatalogue
{
    private const string Rewards = "Rewards_DriverLevelv3";
    private readonly List<(int Level, int Car)> _rows = [];
    private readonly HashSet<int> _keys = [];
    private readonly Dictionary<int, int> _caps = [];
    private readonly Dictionary<int, int> _firstPatch = [];
    public HashSet<int> Cars { get; } = [];
    public HashSet<int> Starters { get; } = [];
    public int[] Widths { get; private set; } = [];

    private static int Number(string value) =>
        int.TryParse(value, NumberStyles.Integer, CultureInfo.InvariantCulture, out var id)
            ? id : throw new InvalidDataException("Unexpected number in the reward database.");

    private static void Archive(string path, HashSet<string> models)
    {
        using var archive = ZipFile.OpenRead(path);
        foreach (var entry in archive.Entries)
        {
            var parts = entry.FullName.Replace('\\', '/').Split('/');
            if (!parts[^1].EndsWith(".carbin", StringComparison.OrdinalIgnoreCase) || entry.Length == 0) continue;
            var name = Path.GetFileNameWithoutExtension(parts[^1]);
            if (name.Equals(Path.GetFileNameWithoutExtension(path), StringComparison.OrdinalIgnoreCase) ||
                (parts.Length >= 3 && parts[^3].Equals("cars", StringComparison.OrdinalIgnoreCase) &&
                 name.Equals(parts[^2], StringComparison.OrdinalIgnoreCase))) models.Add(name);
        }
    }

    private static void CheckPackage(string title, string name)
    {
        var header = Path.Combine(title, "Headers", "00000002", name + ".header");
        Span<byte> bytes = stackalloc byte[332];
        if (File.Exists(header) && !File.Exists(Path.ChangeExtension(header, ".installing")))
        {
            using var input = File.OpenRead(header);
            if (input.ReadAtLeast(bytes, bytes.Length, false) == bytes.Length &&
                BinaryPrimitives.ReadUInt32BigEndian(bytes[4..]) == 2 &&
                BinaryPrimitives.ReadUInt32BigEndian(bytes[320..]) == 0x4D530910 &&
                BinaryPrimitives.ReadUInt32LittleEndian(bytes[328..]) == uint.MaxValue &&
                Encoding.ASCII.GetString(bytes[264..306]).Split('\0')[0].Equals(name, StringComparison.OrdinalIgnoreCase))
                return;
        }
        throw new InvalidDataException($"Incomplete content package {name}. Finish installing it before playing Randomiser.");
    }

    private void ReadDatabase(string path, HashSet<string> models, bool patch)
    {
        if (File.Exists(path + "-wal") || File.Exists(path + "-journal"))
            throw new InvalidDataException("Close the game and finish content installation before starting Randomiser.");
        using var db = new RewardDatabase(path);
        var tables = db.Query("SELECT name FROM sqlite_master WHERE type='table'")
            .Select(r => r[0]).ToHashSet(StringComparer.OrdinalIgnoreCase);
        if (patch && (tables.Contains("PlayerLevelDef") || tables.Contains("IECars")))
            throw new InvalidDataException("A content patch overrides starter cars or reward limits.");
        if (!patch)
        {
            foreach (var row in db.Query("SELECT Id,MaxGiftCars FROM PlayerLevelDef WHERE Id BETWEEN 0 AND 50"))
                _caps.Add(Number(row[0]), Number(row[1]));
        }
        if (!patch || tables.Contains("Data_Car"))
        {
            // Exclude unverified unicorn grants and placeholder / showcase-only cars.
            foreach (var row in db.Query("SELECT Id,MediaName FROM Data_Car WHERE IsDrivable=1 AND IsUnicorn=0"))
            {
                var id = Number(row[0]);
                if (id > 0 && id is not (1215 or 1346 or 1372) && models.Contains(row[1])) Cars.Add(id);
            }
        }
        if (!patch)
        {
            // Stock city cars and the ix20 tested in City Car Open. Do not assume
            // a DLC car with matching class and body will pass the event check.
            foreach (var row in db.Query("SELECT Id FROM Data_Car WHERE ClassID=0 AND FamilyBodyID=2 AND CarTypeID=1 " +
                                         "AND (Id IN (SELECT CarId FROM IECars) OR Id=1371)"))
                if (Cars.Contains(Number(row[0]))) Starters.Add(Number(row[0]));
        }
        if (patch && !tables.Contains(Rewards)) return;
        foreach (var row in db.Query($"SELECT Id,DriverLevel,SortOrder,RewardCarId FROM {Rewards}"))
        {
            var level = Number(row[1]);
            if (!_keys.Add(Number(row[0])) || level is < 0 or > RewardHistory.Levels)
                throw new InvalidDataException("Conflicting or unsupported reward rows in installed content.");
            _rows.Add((level, Number(row[3])));
            if (patch) _firstPatch[level] = Math.Min(_firstPatch.GetValueOrDefault(level, int.MaxValue), Number(row[2]));
        }
    }

    public static RewardCatalogue Scan(string game, string content)
    {
        var result = new RewardCatalogue();
        var models = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        var recursive = new EnumerationOptions
        {
            RecurseSubdirectories = true, MatchCasing = MatchCasing.CaseInsensitive,
            IgnoreInaccessible = false, AttributesToSkip = FileAttributes.ReparsePoint,
        };
        var cars = Path.Combine(game, "Media", "cars");
        foreach (var path in Directory.EnumerateFiles(cars, "*.zip", recursive)) Archive(path, models);
        var title = Path.Combine(content, "4D530910");
        var packages = Path.Combine(title, "00000002");
        if (Directory.Exists(packages))
        {
            foreach (var package in Directory.EnumerateDirectories(packages))
            {
                CheckPackage(title, Path.GetFileName(package));
                foreach (var archive in Directory.EnumerateFiles(package, "000?_pri_65.zip", recursive))
                    Archive(archive, models);
                var loose = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
                foreach (var file in Directory.EnumerateFiles(package, "*.carbin", recursive))
                {
                    var info = new FileInfo(file);
                    var name = Path.GetFileNameWithoutExtension(file);
                    if (info.Length > 0 && info.Directory?.Parent?.Name.Equals("cars", StringComparison.OrdinalIgnoreCase) == true &&
                        name.Equals(info.Directory.Name, StringComparison.OrdinalIgnoreCase)) loose.Add(name);
                }
                foreach (var db in Directory.EnumerateFiles(package, "*_merge.slt", recursive))
                    result.ReadDatabase(db, loose, true);
            }
        }
        result.ReadDatabase(Database(game), models, false);
        result.Widths = Enumerable.Range(0, RewardHistory.Levels + 1).Select(level =>
            Math.Min(result._caps.GetValueOrDefault(level), level == 0 ? result.Starters.Count :
                result._rows.Count(r => r.Level == level && result.Cars.Contains(r.Car)))).ToArray();
        return result;
    }

    internal static string Database(string game) => Path.Combine(game, "Media", "db", "gamedb.slt");

    public void Stage(string game, string layer, RewardHistory history)
    {
        var target = Database(layer);
        Directory.CreateDirectory(Path.GetDirectoryName(target)!);
        File.Copy(Database(game), target);
        File.SetAttributes(target, FileAttributes.Normal);
        using var db = new RewardDatabase(target, writable: true);
        if (db.Query("SELECT 1 FROM sqlite_master WHERE type='trigger'").Count != 0)
            throw new InvalidDataException("Unexpected triggers in the reward database.");
        if (_keys.Count == 0) throw new InvalidDataException("The game has no driver reward rows.");
        var key = (long)_keys.Max();
        db.Query("BEGIN; DELETE FROM IECars;");
        for (var level = 0; level < history.Offers.Length; level++)
        {
            var offer = history.Offers[level];
            var count = offer.Cars.Length;
            var step = (int)Math.Min(100, ((long)_firstPatch.GetValueOrDefault(level, 1000) - 1) / count);
            if (step <= 0 || key + count > int.MaxValue || count > _caps.GetValueOrDefault(level))
                throw new InvalidDataException($"Cannot safely order level {level} rewards with this content.");
            if (level > 0)
                db.Query($"UPDATE PlayerLevelDef SET MaxGiftCars={count} WHERE Id={level}; " +
                         $"DELETE FROM {Rewards} WHERE DriverLevel={level};");
            for (var i = 0; i < count; i++)
            {
                var car = offer.Cars[i];
                db.Query(level == 0
                    ? $"INSERT INTO IECars(CarId,SortOrder) VALUES({car},{(i + 1) * 1000})"
                    : $"INSERT INTO {Rewards}(Id,DriverLevel,SortOrder,RewardCarId) VALUES({++key},{level},{(i + 1) * step},{car})");
            }
        }
        db.Query("COMMIT");
        if (db.Query("PRAGMA integrity_check") is not [[ "ok" ]])
            throw new InvalidDataException("The Randomiser session database failed its integrity check.");
    }
}
