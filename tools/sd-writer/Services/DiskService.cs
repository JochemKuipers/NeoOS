using System.Runtime.InteropServices;
using NeoOS.ImageWriter.Models;

namespace NeoOS.ImageWriter.Services;

/// <summary>
/// Lists removable disks. Linux uses /sys/block; other OS stubs until M2 polish.
/// </summary>
public static class DiskService
{
    public static IReadOnlyList<RemovableDisk> ListRemovable()
    {
        if (RuntimeInformation.IsOSPlatform(OSPlatform.Linux))
            return ListLinuxRemovable();
        // ponytail: Win/mac disk enumeration in M2 when packaging those hosts
        return [];
    }

    static List<RemovableDisk> ListLinuxRemovable()
    {
        var result = new List<RemovableDisk>();
        var block = "/sys/block";
        if (!Directory.Exists(block))
            return result;

        foreach (var dir in Directory.EnumerateDirectories(block))
        {
            var name = Path.GetFileName(dir);
            if (name.StartsWith("loop") || name.StartsWith("ram") || name.StartsWith("zram"))
                continue;

            var removable =
                File.Exists(Path.Combine(dir, "removable"))
                && File.ReadAllText(Path.Combine(dir, "removable")).Trim() == "1";
            if (!removable)
                continue;

            long size = 0;
            var sizePath = Path.Combine(dir, "size");
            if (
                File.Exists(sizePath)
                && long.TryParse(File.ReadAllText(sizePath).Trim(), out var sectors)
            )
                size = sectors * 512;

            var model = "SD/USB";
            var modelPath = Path.Combine(dir, "device", "model");
            if (File.Exists(modelPath))
                model = File.ReadAllText(modelPath).Trim();

            result.Add(
                new RemovableDisk
                {
                    Path = $"/dev/{name}",
                    Label = model,
                    SizeBytes = size,
                }
            );
        }

        return result;
    }
}
