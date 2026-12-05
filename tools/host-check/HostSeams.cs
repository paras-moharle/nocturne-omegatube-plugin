// Runtime seams only. The actual readers, spec classes and installer are
// compiled from the supplied OmegaTube checkout and remain unmodified.
using System;
using System.Collections.Generic;
using System.IO;
using System.Security.Cryptography;

namespace Tizen
{
    public static class Log
    {
        public static void Error(string tag, string message) => Console.Error.WriteLine(tag + ": " + message);
        public static void Warn(string tag, string message) => Error(tag, message);
    }
}

namespace Tizen.NUI
{
    public sealed class Color
    {
        public Color(float r, float g, float b, float a) => (R, G, B, A) = (r, g, b, a);
        public float R { get; }
        public float G { get; }
        public float B { get; }
        public float A { get; }
    }
}

namespace Tizen.Applications
{
    public sealed class Application
    {
        public static Application Current { get; } = new Application();
        public ApplicationDirectories DirectoryInfo { get; } = new ApplicationDirectories();
    }

    public sealed class ApplicationDirectories
    {
        public string Resource { get; set; }
    }
}

namespace OmegaTube.Ui
{
    public static class Card
    {
        // Native layout constant from pinned Ui/Card.cs. No view is constructed here.
        public const int MetaRowH = 44;
    }
}

namespace OmegaTube.Data
{
    public static class YouTube
    {
        public static object Call(object result) => result;
    }
}

namespace OmegaTube
{
    public static class I18n
    {
        public static string Lang { get; set; } = "en";
        public static string T(string text, params object[] replacements) => string.Format(text, replacements);
    }

    public static class NativeCore
    {
        public static string Fixture { get; set; }
        public static void Log(string text) => Console.Error.WriteLine(text);

        // Simulate only the native transport boundary with local bytes.
        public static object Download(string url, string path, int cap)
        {
            if (url != "https://nocturne.invalid/plugin.zip" || new FileInfo(Fixture).Length > cap)
                throw new InvalidOperationException("Unexpected test transport call.");
            File.Copy(Fixture, path, overwrite: true);
            using var stream = File.OpenRead(path);
            return new Dictionary<string, object> { ["sha256"] = Convert.ToHexString(SHA256.HashData(stream)) };
        }
    }
}
