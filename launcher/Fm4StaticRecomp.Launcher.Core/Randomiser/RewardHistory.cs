// Copyright (c) 2027, AaronLeoCooper
// BSD 3-Clause License: see LICENSE in the repository root.
using System.Buffers.Binary;
using System.Globalization;
using System.Security.Cryptography;
using System.Text;
using Fm4StaticRecomp.Launcher.Core.Profiles;

namespace Fm4StaticRecomp.Launcher.Core.Randomiser;

internal sealed record Offer(int Status, int Refill, int[] Cars)
{
    // A positive value records which model the player accepted. The game owns the save.
    public const int Future = -2, Reserved = -1, Shown = 0;

    public static Offer Draw(byte[] seed, int level, int width, IReadOnlySet<int> pool, HashSet<int> used)
    {
        if (width is < 1 or > 32 || width > pool.Count)
            throw new InvalidDataException($"Cannot fill the level {level} reward. Check the installed content.");
        // P4-v1. Big-endian length, UTF-8 bytes, level, stable car ID.
        var input = new byte[18 + seed.Length];
        "P4-v1\0"u8.CopyTo(input);
        BinaryPrimitives.WriteInt32BigEndian(input.AsSpan(6), seed.Length);
        seed.CopyTo(input, 10);
        BinaryPrimitives.WriteInt32BigEndian(input.AsSpan(input.Length - 8), level);
        string Rank(int id)
        {
            BinaryPrimitives.WriteInt32BigEndian(input.AsSpan(input.Length - 4), id);
            return Convert.ToHexString(SHA256.HashData(input));
        }
        var order = pool.OrderBy(Rank, StringComparer.Ordinal).ThenBy(id => id).ToArray();
        var fresh = order.Where(id => !used.Contains(id)).Take(width).ToArray();
        var refill = width - fresh.Length;
        var cars = fresh.Concat(order.Where(used.Contains).Take(refill)).ToArray();
        return new(level == 0 ? Reserved : Future, refill, cars);
    }

    public void Reserve(HashSet<int> used)
    {
        if (Refill > 0) used.Clear();
        used.UnionWith(Refill > 0 ? Cars.TakeLast(Refill) : Cars);
    }
}

internal sealed record RewardHistory(string Xuid, string Seed, bool Active, bool CatchUp, Offer[] Offers)
{
    public const string FileName = "randomiser.v1";
    internal const int Levels = 50;
    private static readonly UTF8Encoding Utf8 = new(false, true);

    public static string Career(Profile profile)
    {
        var xuid = profile.Xuid ?? ProfileStore.SaveXuid;
        if (xuid.Length != 16 || !xuid.All(char.IsAsciiHexDigit) || xuid == ProfileStore.ContentFolderName)
            throw new InvalidDataException("Invalid Randomiser career ID.");
        return Path.Combine(profile.User, xuid);
    }

    internal static RewardHistory Project(Profile profile, RewardHistory? previous, int[] widths,
        IReadOnlySet<int> starters, IReadOnlySet<int> pool, bool existing)
    {
        var seed = previous?.Seed ?? profile.Name.Trim();
        if (seed.Length == 0 || seed.IndexOfAny(['\r', '\n']) >= 0 || Utf8.GetByteCount(seed) > 4096)
            throw new InvalidDataException("Choose a non-empty profile name of at most 4096 UTF-8 bytes.");
        var bytes = Utf8.GetBytes(seed);
        var used = new HashSet<int>();
        var offers = new Offer[widths.Length];
        for (var i = 0; i < widths.Length; i++)
        {
            var eligible = i == 0 ? starters : pool;
            var old = previous?.Offers[i];
            if (old is { Status: not Offer.Future })
            {
                if (i == 0 || old.Status >= Offer.Shown)
                {
                    var missing = old.Cars.Except(eligible).ToList();
                    if (missing.Count != 0)
                        throw new InvalidDataException($"Restore content for level {i} car IDs {string.Join(", ", missing)} before playing Randomiser.");
                }
                offers[i] = old;
            }
            else offers[i] = Offer.Draw(bytes, i, widths[i], eligible, used);
            offers[i].Reserve(used);
        }
        return new(profile.Xuid ?? ProfileStore.SaveXuid, seed, true,
            previous is null ? existing : !previous.Active || previous.CatchUp, offers);
    }

    // See src/randomiser_history.h. Only the observed prefix (including virtual
    // reservations) survives projection. Each unseen suffix is replaceable.
    internal string Encode()
    {
        var body = new StringBuilder();
        body.Append(CultureInfo.InvariantCulture,
            $"FM4-R1 {Xuid} {Convert.ToBase64String(Utf8.GetBytes(Seed))} {(Active ? 1 : 0)} {(CatchUp ? 1 : 0)}\n");
        foreach (var offer in Offers)
        {
            body.Append(CultureInfo.InvariantCulture, $"{offer.Status} {offer.Refill}");
            foreach (var id in offer.Cars) body.Append(CultureInfo.InvariantCulture, $" {id}");
            body.Append('\n');
        }
        uint checksum = 2166136261;
        foreach (var c in body.ToString()) checksum = unchecked((checksum ^ c) * 16777619);
        return checksum.ToString(CultureInfo.InvariantCulture) + "\n" + body;
    }

    private static InvalidDataException Damaged() =>
        new("Randomiser history is missing, incompatible or damaged. Restore the matching career backup.");

    public static RewardHistory? Read(Profile profile)
    {
        var path = Path.Combine(Career(profile), FileName);
        if (!File.Exists(path))
        {
            if (profile.RandomiserSeed is not null || profile.Randomiser) throw Damaged();
            return null;
        }
        if (new FileInfo(path).Length > 65536) throw Damaged();
        try
        {
            var data = Utf8.GetString(File.ReadAllBytes(path));
            var lines = data.Split('\n');
            if (lines.Length != Levels + 4) throw Damaged();
            var header = lines[1].Split(' ');
            if (header.Length != 5 || header[0] != "FM4-R1" ||
                header[1] != (profile.Xuid ?? ProfileStore.SaveXuid)) throw Damaged();
            var seed = Utf8.GetString(Convert.FromBase64String(header[2]));
            if (string.IsNullOrWhiteSpace(seed) || seed.Trim() != seed || seed.IndexOfAny(['\r', '\n']) >= 0 ||
                (profile.RandomiserSeed is { } expected && expected != seed)) throw Damaged();
            var offers = new Offer[Levels + 1];
            var future = false;
            for (var i = 0; i <= Levels; ++i)
            {
                var row = lines[i + 2].Split(' ').Select(v => int.Parse(v, CultureInfo.InvariantCulture)).ToArray();
                if (row.Length is < 3 or > 34) throw Damaged();
                var cars = row[2..];
                if (cars.Any(id => id <= 0) || cars.Distinct().Count() != cars.Length ||
                    row[1] < 0 || row[1] > cars.Length || row[0] < Offer.Future ||
                    (row[0] > 0 && !cars.Contains(row[0])) || (i == 0 && row[0] != Offer.Reserved) ||
                    (future && row[0] != Offer.Future)) throw Damaged();
                future = row[0] == Offer.Future;
                offers[i] = new(row[0], row[1], cars);
            }
            var history = new RewardHistory(header[1], seed, header[3] == "1", header[4] == "1", offers);
            if (history.Encode() != data) throw Damaged();
            return history;
        }
        catch (Exception e) when (e is FormatException or OverflowException or DecoderFallbackException)
        {
            throw Damaged();
        }
    }

    internal const string BindingName = "randomiser.backup";

    // One XUID can be shared by unrelated profiles. Bind each closed backup to
    // the opaque save bytes at that instant, without inferring grant completion.
    internal static string Binding(Profile profile)
    {
        var career = Career(profile);
        var save = Path.Combine(career, "4D530910", "00000001", "ForzaProfile");
        static string Digest(string path) => File.Exists(path) ? RandomiserSession.Hash(path) : "-";
        return string.Join(" ", "FM4-B1", profile.Xuid ?? ProfileStore.SaveXuid,
            Digest(Path.Combine(career, FileName)), Digest(Path.Combine(save, "ForzaProfile")),
            Digest(Path.Combine(save, "PlayerDatabase")));
    }

    internal static void Restore(Profile imported, Profile? stamp)
    {
        var binding = Path.Combine(Career(imported), BindingName);
        var history = Read(imported with { RandomiserSeed = stamp?.RandomiserSeed, Randomiser = stamp?.Randomiser ?? false });
        if (File.Exists(binding))
        {
            if (history is null || new FileInfo(binding).Length > 512 || File.ReadAllText(binding) != Binding(imported))
                throw new InvalidDataException("Randomiser backup does not match the selected career. Restore all files from the same backup.");
            File.Delete(binding);
        }
        else if (history is not null && stamp is null)
            throw new InvalidDataException("Missing Randomiser backup record. Choose the whole launcher profile or extract its complete backup.");
        if (history is not null) ProfileStore.RecordGameType(imported, history.Active, history.Seed);
    }

    public void Save(Profile profile)
    {
        var dir = Career(profile);
        Directory.CreateDirectory(dir);
        var path = Path.Combine(dir, FileName);
        var temp = path + ".tmp";
        using (var file = new FileStream(temp, FileMode.Create, FileAccess.Write, FileShare.None))
        {
            file.Write(Utf8.GetBytes(Encode()));
            file.Flush(true);
        }
        File.Move(temp, path, overwrite: true);
    }
}
