// Copyright (c) 2027, AaronLeoCooper
// BSD 3-Clause License: see LICENSE in the repository root.
using System.IO.Compression;
using Fm4StaticRecomp.Launcher.Core.Content;
using Fm4StaticRecomp.Launcher.Core.Install;
using Fm4StaticRecomp.Launcher.Core.Launch;
using Fm4StaticRecomp.Launcher.Core.Platform;
using Fm4StaticRecomp.Launcher.Core.Profiles;
using Fm4StaticRecomp.Launcher.Core.Randomiser;
using Fm4StaticRecomp.Launcher.Core.Settings;
using Fm4StaticRecomp.Launcher.Core.Setup;
using Fm4StaticRecomp.Launcher.Core.Updates;

namespace Fm4StaticRecomp.Launcher.Tests.Randomiser;

public class RandomiserTests
{
    private static readonly HashSet<int> Pool = Enumerable.Range(1, 300).ToHashSet();
    private static readonly HashSet<int> Starters = Enumerable.Range(1, 9).ToHashSet();

    private static RewardHistory Plan(Profile profile, RewardHistory? previous = null, HashSet<int>? pool = null,
        int width = 3, bool existing = true) =>
        RewardHistory.Project(profile, previous, [7, .. Enumerable.Repeat(width, 50)], Starters, pool ?? Pool, existing);

    [Fact]
    public void Stable_utf8_rank_and_cycle_boundary()
    {
        var pool = Enumerable.Range(1, 14).ToHashSet();
        Assert.Equal([11, 10, 8, 7], Offer.Draw("Ålice"u8.ToArray(), 1, 4, pool, []).Cars);
        var used = Enumerable.Range(1, 13).ToHashSet();
        var offer = Offer.Draw("Ålice"u8.ToArray(), 1, 4, pool, used);
        Assert.Equal([14, 11, 10, 8], offer.Cars);
        offer.Reserve(used);
        Assert.True(used.SetEquals([11, 10, 8]));
        Assert.Throws<InvalidDataException>(() => Offer.Draw([1], 2, 15, pool, used));
    }

    [Fact]
    public void Midcareer_reserves_the_same_prefix_and_only_future_draws_change()
    {
        var profile = new Profile("id", "unused", "  Alice  ", "Player", null);
        var fresh = Plan(profile, existing: false);
        var career = Plan(profile);
        Assert.True(career.CatchUp);
        Assert.False(fresh.CatchUp);
        Assert.Equal("Alice", career.Seed);
        Assert.Equal(157, fresh.Offers.SelectMany(o => o.Cars).Distinct().Count());
        Assert.All(fresh.Offers[0].Cars, id => Assert.Contains(id, Starters));
        Assert.False(Plan(profile with { Name = "alice" }).Offers[21].Cars.SequenceEqual(career.Offers[21].Cars));
        for (var i = 1; i <= 21; i++)
            career.Offers[i] = career.Offers[i] with { Status = i == 21 ? Offer.Shown : Offer.Reserved };
        var same = Plan(profile, career);
        Assert.Equal(fresh.Offers[21].Cars, same.Offers[21].Cars);
        Assert.Equal(fresh.Offers[22].Cars, same.Offers[22].Cars);
        var added = Plan(profile with { Name = "Renamed" }, career, Enumerable.Range(1, 400).ToHashSet(), 5);
        Assert.Equal("Alice", added.Seed);
        Assert.Equal(fresh.Offers[21].Cars, added.Offers[21].Cars);
        Assert.Equal(5, added.Offers[22].Cars.Length);
        Assert.DoesNotContain(added.Offers.Skip(22).SelectMany(o => o.Cars),
            id => career.Offers.Take(22).Any(o => o.Cars.Contains(id)));
        var missing = Pool.Except([career.Offers[21].Cars[1]]).ToHashSet();
        Assert.Throws<InvalidDataException>(() => Plan(profile, career, missing));
    }

    [Fact]
    public void Defaults_to_standard_and_refuses_unsupported_build_or_incompatible_mod()
    {
        using var temp = new TempDir();
        var layout = new InstallLayout(temp.Path);
        var setup = SetupState.Load(layout.SetupState);
        var profile = new Profile("id", temp.Path, "Alice", "Player", null);
        Assert.Null(RandomiserSession.Prepare(layout, "old", setup, profile));
        Assert.False(File.Exists(Path.Combine(RewardHistory.Career(profile), RewardHistory.FileName)));
        setup.Randomiser = true;
        setup.Save();
        Assert.True(SetupState.Load(layout.SetupState).Randomiser);
        Assert.Throws<InvalidDataException>(() => RandomiserSession.Prepare(layout, "old", setup, profile));
        Assert.Throws<InvalidDataException>(() => RandomiserSession.ValidateMode(true, true, "hard"));
        RandomiserSession.ValidateMode(true, true, "vanilla");
        var settings = LauncherSettings.Load(layout.LauncherToml);
        foreach (var option in new[] { "--no-fm4_randomiser", "--user_data_root=other", "--game_data_root=other" })
        {
            settings.CommandLineOptions = option;
            Assert.Throws<InvalidDataException>(() =>
                LaunchArguments.ForPlay(layout, "new", profile, settings, Platforms.Current, randomiser: true));
        }
    }

    [Fact]
    public void Profile_backup_and_selected_import_keep_the_seed_and_detect_a_mismatched_save()
    {
        using var temp = new TempDir();
        var layout = new InstallLayout(temp.Path);
        var store = new ProfileStore(layout, Platforms.Current, "vanilla");
        var profile = store.Create("Original");
        var career = RewardHistory.Career(profile);
        var save = Path.Combine(career, "4D530910", "00000001", "ForzaProfile");
        Directory.CreateDirectory(save);
        File.WriteAllBytes(Path.Combine(save, "ForzaProfile"), [1]);
        File.WriteAllBytes(Path.Combine(save, "PlayerDatabase"), [2]);
        Assert.NotNull(RandomiserSession.Warning(profile, true));
        var plan = Plan(profile);
        plan.Offers[1] = plan.Offers[1] with { Status = Offer.Shown };
        plan.Save(profile);
        ProfileStore.RecordGameType(profile, true, plan.Seed);
        var renamed = store.Rename(profile.Id, "Changed", "Driver");
        Assert.Null(RandomiserSession.Warning(renamed, true));
        Assert.Equal("Original", renamed.RandomiserSeed);
        var copy = store.Import(renamed.Folder, "Copy", "vanilla");
        Assert.Equal(plan.Encode(), RewardHistory.Read(copy)!.Encode());
        var zip = SaveBackup.Create(renamed, layout.Backups, "1.0.0", Platforms.Current);
        var root = Path.Combine(layout.Root, "restore");
        ZipFile.ExtractToDirectory(zip, root);
        var selected = Assert.Single(ProfileStore.ImportCandidates(root));
        var restored = store.Import(selected, "Imported", "vanilla");
        Assert.Equal(plan.Encode(), RewardHistory.Read(restored)!.Encode());
        Assert.True(restored.Randomiser);
        Assert.NotNull(RandomiserSession.Warning(restored, false));
        Assert.Null(RandomiserSession.Prepare(layout, "1.0.0", new SetupState(), restored));
        var standard = store.Get(restored.Id);
        Assert.False(standard.Randomiser);
        Assert.Equal("Original", standard.RandomiserSeed);
        Assert.False(RewardHistory.Read(standard)!.Active);
        File.WriteAllBytes(Path.Combine(selected, "4D530910", "00000001", "ForzaProfile", "PlayerDatabase"), [3]);
        Assert.Throws<InvalidDataException>(() => store.Import(selected, "Mismatch", "vanilla"));
        Assert.Equal(3, store.List().Count);
        File.AppendAllText(Path.Combine(career, RewardHistory.FileName), "corrupt");
        Assert.Throws<InvalidDataException>(() => RewardHistory.Read(renamed));
    }

    [Fact]
    public void Real_session_preparation_uses_a_private_database_and_merges_new_content()
    {
        using var temp = new TempDir();
        var layout = new InstallLayout(temp.Path);
        var profile = new ProfileStore(layout, Platforms.Current, "vanilla").Create("Tester");
        var executable = layout.GameExecutable("new");
        Directory.CreateDirectory(Path.GetDirectoryName(executable)!);
        File.WriteAllText(executable, "FM4-RANDOMISER-v1");
        var original = temp.File("game/Media/db/gamedb.slt", []);
        using (var db = new RewardDatabase(original, true))
        {
            db.Query("""
                CREATE TABLE Data_Car(Id INTEGER, MediaName TEXT, IsDrivable INTEGER, IsUnicorn INTEGER,
                    ClassID INTEGER, FamilyBodyID INTEGER, CarTypeID INTEGER);
                CREATE TABLE IECars(CarId INTEGER PRIMARY KEY, SortOrder INTEGER);
                CREATE TABLE PlayerLevelDef(Id INTEGER PRIMARY KEY, MaxGiftCars INTEGER, XP INTEGER);
                CREATE TABLE Rewards_DriverLevelv3(Id INTEGER PRIMARY KEY, DriverLevel INTEGER, SortOrder INTEGER, RewardCarId INTEGER);
                """);
            for (var i = 0; i <= 50; i++)
            {
                db.Query($"INSERT INTO PlayerLevelDef VALUES({i},2,{i * 100}); INSERT INTO Rewards_DriverLevelv3 VALUES({i},{i},1000,1)");
            }
            for (var i = 1; i <= 8; i++)
            {
                db.Query($"INSERT INTO Data_Car VALUES({i},'Car{i}',1,0,0,2,1); INSERT INTO IECars VALUES({i},{i})");
                using var archive = ZipFile.Open(temp.File($"game/Media/cars/Car{i}.zip"), ZipArchiveMode.Create);
                using var stream = archive.CreateEntry($"Car{i}.carbin").Open();
                stream.WriteByte(1);
            }
        }
        var hash = RandomiserSession.Hash(original);
        var setup = new SetupState { Randomiser = true };
        using var first = RandomiserSession.Prepare(layout, "new", setup, profile)!;
        var history = RewardHistory.Read(profile)!;
        Assert.Single(history.Offers[1].Cars);
        history.Offers[1] = history.Offers[1] with { Status = Offer.Shown };
        history.Save(profile);
        temp.File("content/4D530910/Headers/00000002/pack.header", ContentHeader.Build(2, "Example", "pack", uint.MaxValue));
        temp.File("content/4D530910/00000002/pack/Media/cars/Extra/Extra.carbin", [1]);
        using (var db = new RewardDatabase(temp.File("content/4D530910/00000002/pack/example_merge.slt", []), true))
        {
            db.Query("""
                CREATE TABLE Data_Car(Id INTEGER, MediaName TEXT, IsDrivable INTEGER, IsUnicorn INTEGER);
                INSERT INTO Data_Car VALUES(9,'Extra',1,0);
                CREATE TABLE Rewards_DriverLevelv3(Id INTEGER PRIMARY KEY, DriverLevel INTEGER, SortOrder INTEGER, RewardCarId INTEGER);
                INSERT INTO Rewards_DriverLevelv3 VALUES(51,1,50,9),(52,2,50,9);
                """);
        }
        using var next = RandomiserSession.Prepare(layout, "new", setup, profile)!;
        var updated = RewardHistory.Read(profile)!;
        Assert.Equal(history.Offers[1].Cars, updated.Offers[1].Cars);
        Assert.Equal(2, updated.Offers[2].Cars.Length);
        using var staged = new RewardDatabase(RewardCatalogue.Database(Path.Combine(next.Folder, "game")));
        Assert.Equal(["1", "2"], staged.Query("SELECT MaxGiftCars FROM PlayerLevelDef WHERE Id IN (1,2) ORDER BY Id").Select(r => r[0]));
        Assert.Equal("200", staged.Query("SELECT XP FROM PlayerLevelDef WHERE Id=2").Single()[0]);
        Assert.Equal("2", staged.Query("SELECT count(*) FROM Rewards_DriverLevelv3 WHERE DriverLevel=2 AND Id>52 AND SortOrder<50").Single()[0]);
        Assert.Equal(hash, RandomiserSession.Hash(original));
    }
}
