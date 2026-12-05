using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Security.Cryptography;
using System.Text.Json;
using OmegaTube;
using OmegaTube.Plugins;
using OmegaTube.Ui;

static void Require(bool ok, string message)
{
    if (!ok)
        throw new InvalidOperationException(message);
}

if (args.Length != 2)
    throw new ArgumentException("Supply the plugin ZIP and the OmegaTube source checkout.");

NativeCore.Fixture = Path.GetFullPath(args[0]);
Tizen.Applications.Application.Current.DirectoryInfo.Resource =
    Path.Combine(Path.GetFullPath(args[1]), "app", "OmegaTube", "res");
I18n.Lang = "fr"; // The manifest must fall back to its English strings.
const string url = "https://nocturne.invalid/plugin.zip";
string workspace = Path.Combine(Path.GetTempPath(), "nocturne-check-" + Guid.NewGuid().ToString("N"));
try
{
    PluginStore.Init(workspace);
    byte[] bytes = File.ReadAllBytes(NativeCore.Fixture);
    string sha = Convert.ToHexString(SHA256.HashData(bytes)).ToLowerInvariant();
    using var fixtureZip = new ZipArchive(new MemoryStream(bytes), ZipArchiveMode.Read);
    using var manifest = JsonDocument.Parse(fixtureZip.GetEntry("plugin.json").Open());
    string expectedVersion = manifest.RootElement.GetProperty("version").GetString();
    try
    {
        await PluginStore.Download(url, new string('0', 64));
        throw new InvalidOperationException("Mismatch accepted.");
    }
    catch (PluginException e) when (e.Message.Contains("fingerprint"))
    {
        Require(!File.Exists(Path.Combine(PluginStore.Root, ".download.zip")), "Temporary ZIP left after bad hash");
    }

    StagedPlugin staged = await PluginStore.Download(url, sha);
    Require(staged.Warnings.Count == 0, string.Join(" / ", staged.Warnings));
    Require(staged.Info.Name == "Nocturne" && staged.Info.Sdk == "1.0" && staged.Info.Incompatible == null
            && staged.Info.Id == "io.github.paras-moharle.nocturne"
            && staged.Info.Version == expectedVersion, "Manifest or localization mismatch");
    Require(!staged.Official && PluginStore.Find(staged.Info.Id) == null, "Staging should not activate the plugin");
    PluginInfo installed = PluginStore.Commit(staged);
    Require(installed != null && installed.Sha256 == sha && installed.Source == url, "Install record mismatch");
    Require(PluginStore.Installed().Single().Id == installed.Id, "Plugin missing from installed list");

    var warnings = new List<string>();
    ThemeSpec theme = PluginPackage.ReadTheme(installed.Dir, warnings);
    Require(warnings.Count == 0, string.Join(" / ", warnings));
    Theme.Apply(installed.Id);
    Require(Theme.Active == installed.Id && theme.GlassScreens
            && File.Exists(theme.PanelSurface.Path) && File.Exists(theme.PanelLitSurface.Path)
            && File.Exists(theme.PillSurface.Path) && File.Exists(theme.PillLitSurface.Path), "Image surfaces did not load");
    Require(theme.TitleSize == 36 && theme.BodySize == 25 && theme.SmallSize == 20 && theme.PanelRadius == 23, "Typography or radius mismatch");
    Require(Theme.Player.Accent == Theme.Accent && Theme.Player.Background.R == 0, "Player did not retain native colors with the plugin accent");
    Require(theme.Home.Feeds == FeedLayout.Auto && theme.Home.Hero.VideoPreview
            && theme.Home.TintBelowFirstRow && theme.Home.Rows.FirstRowTop == 490
            && theme.Home.Rows.FirstCardWidth == 364 && theme.Home.Hero.TitleWidth == 898, "Unexpected Home values");
    Require(theme.Rail.Mode == RailMode.Overlay && theme.Rail.Icons.Count == 8
            && theme.Rail.Icons.Keys.All(k => File.Exists(theme.Rail.IconPath(k))), "Rail did not resolve all replacements");
    Require(theme.Cards["classic"].Info == CardInfoStyle.Box && theme.Cards["classic"].Height(407) == 336
            && theme.Cards["glass"].Info == CardInfoStyle.Overlay && theme.Cards["glass"].Preview && theme.Cards["glass"].Height(342) == 236
            && theme.Cards["featured"].Info == CardInfoStyle.None && !theme.Cards["featured"].Preview && theme.Cards["featured"].Height(364) == 204
            && theme.Cards.Values.All(c => File.Exists(c.Mask) && File.Exists(c.Outline)), "Card style mismatch");

    StagedPlugin second = await PluginStore.Download(url);
    Require(PluginStore.Commit(second).Sha256 == sha && PluginStore.Installed().Count == 1, "Update left duplicate install state");
    PluginStore.Remove(installed.Id);
    Require(PluginStore.Installed().Count == 0, "Plugin not removed");
    Theme.Apply("omega");
    Require(Theme.Active == "omega" && !Theme.Current.GlassScreens, "Omega fallback failed");
    Console.WriteLine("PASS  Actual host download staging, hash check, ZIP extraction, manifest/locale, commit, spec parsing, apply, replacement and removal");
}
finally
{
    if (Directory.Exists(workspace))
        Directory.Delete(workspace, recursive: true);
}
