using System.Diagnostics;
using System.Net.Http;
using System.Security.Cryptography;
using System.Text;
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

        using var response = await Http.GetAsync(uri, HttpCompletionOption.ResponseHeadersRead, ct);
        response.EnsureSuccessStatusCode();
        var total = response.Content.Headers.ContentLength;

        await using var remote = await response.Content.ReadAsStreamAsync(ct);
        await using var file = File.Create(destPath);

        var buffer = new byte[1024 * 256];
        long copied = 0;
        int read;
        var lastReport = DateTime.UtcNow;
        while ((read = await remote.ReadAsync(buffer.AsMemory(0, buffer.Length), ct)) > 0)
        {
            await file.WriteAsync(buffer.AsMemory(0, read), ct);
            copied += read;
            if (DateTime.UtcNow - lastReport < TimeSpan.FromMilliseconds(400))
                continue;
            lastReport = DateTime.UtcNow;
            status?.Report(
                total is > 0
                    ? $"Downloading… {FormatBytes(copied)} / {FormatBytes(total.Value)}"
                    : $"Downloading… {FormatBytes(copied)}"
            );
        }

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
    /// Escalates with pkexec (then sudo) when the current user cannot open the block device.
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

        if (
            string.IsNullOrWhiteSpace(disk.Path)
            || !disk.Path.StartsWith("/dev/", StringComparison.Ordinal)
        )
            throw new InvalidOperationException(
                $"Refusing to write to non-device path: {disk.Path}"
            );

        status?.Report($"Writing to {disk.Path} (this erases the card)…");

        var isXz = imagePath.EndsWith(".xz", StringComparison.OrdinalIgnoreCase);
        var inner = isXz
            ? $"xz -dc -- {BashSingleQuote(imagePath)} | dd of={BashSingleQuote(disk.Path)} bs=4M status=progress conv=fsync"
            : $"dd if={BashSingleQuote(imagePath)} of={BashSingleQuote(disk.Path)} bs=4M status=progress conv=fsync";

        // Prefer unprivileged write when the user already has access (e.g. disk group).
        var (exit, stderr) = await RunBashAsync(inner, elevate: false, status, ct);
        if (exit != 0 && LooksLikePermissionDenied(stderr))
        {
            status?.Report("Elevating write privileges (pkexec/sudo)…");
            (exit, stderr) = await RunBashAsync(inner, elevate: true, status, ct);
        }

        if (exit != 0)
            throw new InvalidOperationException($"Write failed (exit {exit}): {stderr}");
        status?.Report("Write complete. Eject the card safely, then follow OpenABL steps.");
    }

    static async Task<(int ExitCode, string Stderr)> RunBashAsync(
        string script,
        bool elevate,
        IProgress<string>? status,
        CancellationToken ct
    )
    {
        var psi = new ProcessStartInfo
        {
            RedirectStandardOutput = true,
            RedirectStandardError = true,
            UseShellExecute = false,
        };

        if (!elevate)
        {
            psi.FileName = "/bin/bash";
            psi.ArgumentList.Add("-lc");
            psi.ArgumentList.Add(script);
        }
        else if (File.Exists("/usr/bin/pkexec"))
        {
            psi.FileName = "/usr/bin/pkexec";
            psi.ArgumentList.Add("/bin/bash");
            psi.ArgumentList.Add("-lc");
            psi.ArgumentList.Add(script);
        }
        else
        {
            psi.FileName = "/usr/bin/sudo";
            psi.ArgumentList.Add("-n");
            psi.ArgumentList.Add("/bin/bash");
            psi.ArgumentList.Add("-lc");
            psi.ArgumentList.Add(script);
        }

        using var proc = Process.Start(psi)
            ?? throw new InvalidOperationException("Failed to start write process");

        var err = new StringBuilder();
        proc.ErrorDataReceived += (_, e) =>
        {
            if (string.IsNullOrEmpty(e.Data))
                return;
            err.AppendLine(e.Data);
            // dd status=progress lines — surface last line to the UI
            status?.Report(e.Data.Trim());
        };
        proc.BeginErrorReadLine();
        _ = await proc.StandardOutput.ReadToEndAsync(ct);
        await proc.WaitForExitAsync(ct);
        return (proc.ExitCode, err.ToString().Trim());
    }

    static bool LooksLikePermissionDenied(string stderr) =>
        stderr.Contains("Permission denied", StringComparison.OrdinalIgnoreCase)
        || stderr.Contains("Operation not permitted", StringComparison.OrdinalIgnoreCase);

    static string BashSingleQuote(string value) =>
        "'" + value.Replace("'", "'\\''", StringComparison.Ordinal) + "'";

    static string FormatBytes(long n)
    {
        if (n < 1024)
            return $"{n} B";
        if (n < 1024 * 1024)
            return $"{n / 1024.0:0.#} KiB";
        if (n < 1024L * 1024 * 1024)
            return $"{n / (1024.0 * 1024):0.#} MiB";
        return $"{n / (1024.0 * 1024 * 1024):0.##} GiB";
    }
}
