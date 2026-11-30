using System.Runtime.InteropServices;
using System.Text.RegularExpressions;
using NeoOS.ImageWriter.Models;

namespace NeoOS.ImageWriter.Services;

/// <summary>
/// Lists removable disks. Linux uses /sys/block; other OS stubs until packaged hosts need them.
/// </summary>
public static partial class DiskService
{
    public static IReadOnlyList<RemovableDisk> ListRemovable()
    {
        if (RuntimeInformation.IsOSPlatform(OSPlatform.Linux))
            return ListLinuxRemovable();
        // ponytail: Win/mac disk enumeration when packaging those hosts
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
            if (IsIgnoredBlockName(name) || IsPartitionName(name))
                continue;

            if (!IsSafeRemovableCandidate(dir))
                continue;

            long size = 0;
            var sizePath = Path.Combine(dir, "size");
            if (
                File.Exists(sizePath)
                && long.TryParse(File.ReadAllText(sizePath).Trim(), out var sectors)
            )
                size = sectors * 512;

            // Skip tiny nodes (unlikely SD/USB install media).
            if (size > 0 && size < 1L * 1024 * 1024 * 1024)
                continue;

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

    static bool IsIgnoredBlockName(string name) =>
        name.StartsWith("loop", StringComparison.Ordinal)
        || name.StartsWith("ram", StringComparison.Ordinal)
        || name.StartsWith("zram", StringComparison.Ordinal)
        || name.StartsWith("dm-", StringComparison.Ordinal)
        || name.StartsWith("md", StringComparison.Ordinal);

    /// <summary>Whole disks only — never sda1 / mmcblk0p1 / nvme0n1p1.</summary>
    static bool IsPartitionName(string name) =>
        SdPartition().IsMatch(name) || MmcOrNvmePartition().IsMatch(name);

    /// <summary>
    /// Removable flag, or USB-attached whole disk (some SD readers report removable=0).
    /// </summary>
    static bool IsSafeRemovableCandidate(string sysBlockDir)
    {
        var removablePath = Path.Combine(sysBlockDir, "removable");
        if (File.Exists(removablePath) && File.ReadAllText(removablePath).Trim() == "1")
            return true;

        try
        {
            var deviceLink = Path.Combine(sysBlockDir, "device");
            if (Directory.Exists(deviceLink) || File.Exists(deviceLink))
            {
                var real = new DirectoryInfo(sysBlockDir).ResolveLinkTarget(true)?.FullName
                    ?? Path.GetFullPath(sysBlockDir);
                if (real.Contains("/usb", StringComparison.OrdinalIgnoreCase))
                    return true;
            }

            var full = Path.GetFullPath(sysBlockDir);
            if (full.Contains("/usb", StringComparison.OrdinalIgnoreCase))
                return true;
        }
        catch
        {
            // ignore resolution errors — treat as non-removable
        }

        return false;
    }

    [GeneratedRegex(@"^(sd|vd|xvd|hd)[a-z]+\d+$")]
    private static partial Regex SdPartition();

    [GeneratedRegex(@"^(mmcblk\d+|nvme\d+n\d+)p\d+$")]
    private static partial Regex MmcOrNvmePartition();
}
