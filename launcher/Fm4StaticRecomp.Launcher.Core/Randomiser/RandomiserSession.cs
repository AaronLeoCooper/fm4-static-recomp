// Copyright (c) 2027, AaronLeoCooper
// BSD 3-Clause License: see LICENSE in the repository root.
using System.Security.Cryptography;
using Fm4StaticRecomp.Launcher.Core.Install;
using Fm4StaticRecomp.Launcher.Core.Profiles;
using Fm4StaticRecomp.Launcher.Core.Setup;

namespace Fm4StaticRecomp.Launcher.Core.Randomiser;

public sealed class RandomiserSession : IDisposable
{
    public const string NeedsVanilla = "Randomiser requires Vanilla. In Settings choose Vanilla under Career Mode. Harder AI is optional.";
    public string Folder { get; }
    private RandomiserSession(string folder) => Folder = folder;

    public static void ValidateMode(bool enabled, bool mod, string? mode)
    {
        if (enabled && mod && mode != "vanilla") throw new InvalidDataException(NeedsVanilla);
    }

    public static string? Warning(Profile profile, bool enabled)
    {
        if (enabled == profile.Randomiser || !ProfileStore.HoldsSave(profile.User)) return null;
        return enabled
            ? $"Switch {profile.Name} to Randomiser? Future prize choices, including any unpaid reward, will use seed “{profile.RandomiserSeed ?? profile.Name.Trim()}”. Keep a backup of your career."
            : $"Switch {profile.Name} to Standard? The game will use ordinary rewards, including for any unpaid prize. Your Randomiser history will be kept.";
    }

    // Match the protocol in the actual binary. A version label or a sidecar can
    // outlive a rebuild. Older SDKs may silently discard unknown command flags.
    internal static bool Compatible(string executable)
    {
        ReadOnlySpan<byte> marker = "FM4-RANDOMISER-v1"u8;
        using var file = File.OpenRead(executable);
        var buffer = new byte[1024 * 1024];
        var kept = 0;
        while (file.Read(buffer.AsSpan(kept)) is var read && read > 0)
        {
            var chunk = buffer.AsSpan(0, kept + read);
            if (chunk.IndexOf(marker) >= 0) return true;
            kept = Math.Min(chunk.Length, marker.Length - 1);
            chunk[^kept..].CopyTo(buffer);
        }
        return false;
    }

    internal static string Hash(string path)
    {
        using var stream = File.OpenRead(path);
        return Convert.ToHexString(SHA256.HashData(stream));
    }

    public static RandomiserSession? Prepare(InstallLayout layout, string version, SetupState setup, Profile profile)
    {
        ValidateMode(setup.Randomiser, setup.Game == ProfileStore.Pfp4, setup.Pfp4Mode);
        if (!setup.Randomiser)
        {
            if (profile.Randomiser && RewardHistory.Read(profile) is { } old)
            {
                (old with { Active = false }).Save(profile);
                ProfileStore.RecordGameType(profile, false, old.Seed);
            }
            return null;
        }
        var executable = layout.GameExecutable(version);
        if (!File.Exists(executable) || !Compatible(executable))
            throw new InvalidDataException("This build lacks Randomiser support. Build a compatible version before playing.");
        var previous = RewardHistory.Read(profile);
        var root = Path.Combine(layout.Cache(version), "randomiser", Guid.NewGuid().ToString("N"));
        var session = new RandomiserSession(root);
        try
        {
            var catalogue = RewardCatalogue.Scan(layout.Game, Path.Combine(profile.User, ProfileStore.ContentFolderName));
            var history = RewardHistory.Project(profile, previous, catalogue.Widths, catalogue.Starters,
                catalogue.Cars, ProfileStore.HoldsSave(profile.User));
            var layer = Path.Combine(root, "game");
            catalogue.Stage(layout.Game, layer, history);
            history.Save(profile);
            var db = Hash(RewardCatalogue.Database(layer));
            var state = Hash(Path.Combine(RewardHistory.Career(profile), RewardHistory.FileName));
            File.WriteAllText(Path.Combine(root, "session.txt"), $"{history.Xuid} {db} {state}\n");
            ProfileStore.RecordGameType(profile, true, history.Seed);
            return session;
        }
        catch (Exception error)
        {
            session.Dispose();
            if (error is DllNotFoundException or EntryPointNotFoundException)
                throw new InvalidDataException("Randomiser requires the system SQLite 3 library.", error);
            throw;
        }
    }

    public void CheckResult()
    {
        if (!File.Exists(Path.Combine(Folder, "ready")))
            throw new InvalidDataException("The game could not mount the private Randomiser database. Check the build, disc and runtime log.");
        if (File.Exists(Path.Combine(Folder, "failed")))
            throw new InvalidDataException("The Randomiser offer did not match the schedule or could not be saved. Check content and restore the matching backup.");
    }

    public void Dispose()
    {
        if (Directory.Exists(Folder)) Directory.Delete(Folder, recursive: true);
    }
}
