using System.Text.Json;
using NeoOS.ImageWriter.Models;

namespace NeoOS.ImageWriter.Services;

public static class CatalogService
{
    static readonly JsonSerializerOptions JsonOptions = new()
    {
        PropertyNameCaseInsensitive = true,
    };

    public static CatalogRoot Load()
    {
        var path = ResolveCatalogPath();
        var json = File.ReadAllText(path);
        return JsonSerializer.Deserialize<CatalogRoot>(json, JsonOptions)
            ?? throw new InvalidOperationException($"Empty catalog at {path}");
    }

    /// <summary>
    /// Artifact name convention: NeoOS-&lt;channel&gt;-&lt;slug&gt;.img.xz
    /// Resolved against GitHub Releases once publish pipeline exists.
    /// </summary>
    public static string BuildArtifactName(string channel, DeviceEntry device) =>
        $"NeoOS-{channel}-{device.ImageSlug}.img.xz";

    public static Uri BuildDownloadUri(CatalogRoot catalog, string channel, DeviceEntry device)
    {
        // Latest-release asset URL pattern; CI will publish matching names.
        var name = BuildArtifactName(channel, device);
        var baseUrl = catalog.ReleaseBaseUrl.TrimEnd('/');
        return new Uri($"{baseUrl}/latest/download/{name}");
    }

    static string ResolveCatalogPath()
    {
        var candidates = new[]
        {
            Path.Combine(AppContext.BaseDirectory, "catalog", "devices.json"),
            Path.GetFullPath(
                Path.Combine(AppContext.BaseDirectory, "..", "..", "..", "catalog", "devices.json")
            ),
        };
        foreach (var c in candidates)
        {
            if (File.Exists(c))
                return c;
        }
        throw new FileNotFoundException(
            "catalog/devices.json not found. Ship it next to the app or run from the repo."
        );
    }
}
