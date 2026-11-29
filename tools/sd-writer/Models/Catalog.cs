using System.Text.Json.Serialization;

namespace NeoOS.ImageWriter.Models;

public sealed class CatalogRoot
{
    [JsonPropertyName("schema_version")]
    public int SchemaVersion { get; set; }

    [JsonPropertyName("release_base_url")]
    public string ReleaseBaseUrl { get; set; } = "";

    [JsonPropertyName("channels")]
    public List<string> Channels { get; set; } = [];

    [JsonPropertyName("manufacturers")]
    public List<Manufacturer> Manufacturers { get; set; } = [];
}

public sealed class Manufacturer
{
    [JsonPropertyName("id")]
    public string Id { get; set; } = "";

    [JsonPropertyName("name")]
    public string Name { get; set; } = "";

    [JsonPropertyName("devices")]
    public List<DeviceEntry> Devices { get; set; } = [];

    public override string ToString() => Name;
}

public sealed class DeviceEntry
{
    [JsonPropertyName("id")]
    public string Id { get; set; } = "";

    [JsonPropertyName("name")]
    public string Name { get; set; } = "";

    [JsonPropertyName("image_slug")]
    public string ImageSlug { get; set; } = "";

    [JsonPropertyName("soc")]
    public string Soc { get; set; } = "";

    [JsonPropertyName("openabl")]
    public bool OpenAbl { get; set; }

    public override string ToString() => Name;
}

public sealed class RemovableDisk
{
    public required string Path { get; init; }
    public required string Label { get; init; }
    public long SizeBytes { get; init; }

    public string Display => $"{Label} — {Path} ({FormatSize(SizeBytes)})";

    public override string ToString() => Display;

    static string FormatSize(long bytes)
    {
        if (bytes <= 0)
            return "unknown size";
        var gb = bytes / (1024.0 * 1024 * 1024);
        return $"{gb:0.#} GiB";
    }
}
