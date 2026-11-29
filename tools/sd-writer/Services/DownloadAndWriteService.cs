using System.Diagnostics;
using System.Net.Http;
using System.Security.Cryptography;
using NeoOS.ImageWriter.Models;

namespace NeoOS.ImageWriter.Services;

public sealed class DownloadAndWriteService
{
    static readonly HttpClient Http = new() { Timeout = TimeSpan.FromHours(2) };

    public async Task DownloadAsync(
        Uri uri,
        string destPath,
        IProgress<string>? status,
        CancellationToken ct
    )
    {
        status?.Report($"Downloading {uri}…");
        Directory.CreateDirectory(Path.GetDirectoryName(destPath)!);
        await using var remote = await Http.GetStreamAsync(uri, ct);
        await using var file = File.Create(destPath);
        await remote.CopyToAsync(file, ct);
        status?.Report($"Downloaded → {destPath}");
    }

    public async Task VerifySha256Async(
        string path,
        string? expectedHex,
        IProgress<string>? status,
        CancellationToken ct
    )
    {
        if (string.IsNullOrWhiteSpace(expectedHex))
        {
            status?.Report("No checksum published yet — skip verify");
            return;
        }

        status?.Report("Verifying SHA-256…");
        await using var stream = File.OpenRead(path);
        var hash = await SHA256.HashDataAsync(stream, ct);
        var actual = Convert.ToHexString(hash).ToLowerInvariant();
        if (!string.Equals(actual, expectedHex.Trim().ToLowerInvariant(), StringComparison.Ordinal))
            throw new InvalidOperationException($"Checksum mismatch: got {actual}");
        status?.Report("Checksum OK");
    }

    /// <summary>
    /// Writes image to disk. Decompresses .xz via xz -dc | dd on Linux.
    /// Requires appropriate privileges (polkit/sudo) — surfaced in UI.
    /// </summary>
    public async Task WriteLinuxAsync(
        string imagePath,
        RemovableDisk disk,
        IProgress<string>? status,
        CancellationToken ct
    )
    {
        if (!OperatingSystem.IsLinux())
            throw new PlatformNotSupportedException("Write path implemented for Linux first.");

        status?.Report($"Writing to {disk.Path} (this erases the card)…");

        // ponytail: shell out to xz+dd; privileged write UX improved in M2
        var isXz = imagePath.EndsWith(".xz", StringComparison.OrdinalIgnoreCase);
        var psi = new ProcessStartInfo
        {
            FileName = "/bin/bash",
            ArgumentList =
            {
                "-lc",
                isXz
                    ? $"xz -dc -- '{imagePath}' | dd of='{disk.Path}' bs=4M status=progress conv=fsync"
                    : $"dd if='{imagePath}' of='{disk.Path}' bs=4M status=progress conv=fsync",
            },
            RedirectStandardOutput = true,
            RedirectStandardError = true,
            UseShellExecute = false,
        };

        using var proc = Process.Start(psi)
            ?? throw new InvalidOperationException("Failed to start write process");
        var stderr = await proc.StandardError.ReadToEndAsync(ct);
        await proc.WaitForExitAsync(ct);
        if (proc.ExitCode != 0)
            throw new InvalidOperationException($"Write failed (exit {proc.ExitCode}): {stderr}");
        status?.Report("Write complete. Eject the card safely, then follow OpenABL steps.");
    }
}
