using System.Collections.ObjectModel;
using CommunityToolkit.Mvvm.ComponentModel;
using CommunityToolkit.Mvvm.Input;
using NeoOS.ImageWriter.Models;
using NeoOS.ImageWriter.Services;

namespace NeoOS.ImageWriter.ViewModels;

public partial class MainViewModel : ViewModelBase
{
    readonly CatalogRoot _catalog;
    readonly DownloadAndWriteService _writer = new();

    public MainViewModel()
    {
        try
        {
            _catalog = CatalogService.Load();
            Manufacturers = new ObservableCollection<Manufacturer>(_catalog.Manufacturers);
            Channels = new ObservableCollection<string>(_catalog.Channels);
            SelectedManufacturer = Manufacturers.FirstOrDefault();
            SelectedChannel = Channels.FirstOrDefault() ?? "stable";
            RefreshDisks();
            Status = "Select manufacturer, device, channel, and SD card.";
        }
        catch (Exception ex)
        {
            _catalog = new CatalogRoot();
            Manufacturers = [];
            Channels = ["stable", "testing"];
            Status = $"Catalog error: {ex.Message}";
        }
    }

    public ObservableCollection<Manufacturer> Manufacturers { get; }
    public ObservableCollection<string> Channels { get; }
    public ObservableCollection<DeviceEntry> Devices { get; } = [];
    public ObservableCollection<RemovableDisk> Disks { get; } = [];

    [ObservableProperty]
    Manufacturer? selectedManufacturer;

    [ObservableProperty]
    DeviceEntry? selectedDevice;

    [ObservableProperty]
    string? selectedChannel;

    [ObservableProperty]
    RemovableDisk? selectedDisk;

    [ObservableProperty]
    string status = "";

    [ObservableProperty]
    double progress;

    [ObservableProperty]
    bool isBusy;

    [ObservableProperty]
    string downloadPreview = "";

    [ObservableProperty]
    bool confirmErase;

    partial void OnSelectedManufacturerChanged(Manufacturer? value)
    {
        Devices.Clear();
        if (value is null)
            return;
        foreach (var d in value.Devices)
            Devices.Add(d);
        SelectedDevice = Devices.FirstOrDefault();
        UpdatePreview();
    }

    partial void OnSelectedDeviceChanged(DeviceEntry? value) => UpdatePreview();

    partial void OnSelectedChannelChanged(string? value) => UpdatePreview();

    void UpdatePreview()
    {
        if (SelectedDevice is null || string.IsNullOrEmpty(SelectedChannel))
        {
            DownloadPreview = "";
            return;
        }

        var name = CatalogService.BuildArtifactName(SelectedChannel, SelectedDevice);
        var uri = CatalogService.BuildDownloadUri(_catalog, SelectedChannel, SelectedDevice);
        DownloadPreview = $"{name}\n{uri}";
    }

    [RelayCommand]
    void RefreshDisks()
    {
        Disks.Clear();
        foreach (var d in DiskService.ListRemovable())
            Disks.Add(d);
        SelectedDisk = Disks.FirstOrDefault();
        if (Disks.Count == 0)
            Status = "No removable disks found. Insert an SD card (Linux: needs /sys/block).";
    }

    [RelayCommand(CanExecute = nameof(CanWrite))]
    async Task WriteImageAsync()
    {
        if (SelectedDevice is null || SelectedDisk is null || string.IsNullOrEmpty(SelectedChannel))
            return;

        IsBusy = true;
        Progress = 0;
        var progress = new Progress<string>(s => Status = s);
        var ct = CancellationToken.None;

        try
        {
            var uri = CatalogService.BuildDownloadUri(_catalog, SelectedChannel, SelectedDevice);
            var cacheDir = Path.Combine(
                Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                "neoos-image-writer"
            );
            var dest = Path.Combine(
                cacheDir,
                CatalogService.BuildArtifactName(SelectedChannel, SelectedDevice)
            );

            await _writer.DownloadAsync(uri, dest, progress, ct);
            Progress = 50;
            await _writer.VerifySha256Async(dest, expectedHex: null, progress, ct);
            await _writer.WriteLinuxAsync(dest, SelectedDisk, progress, ct);
            Progress = 100;

            var abl = SelectedDevice.OpenAbl
                ? " Next: backup abl_a/abl_b, flash OpenABL for this device, boot from SD."
                : "";
            Status = "Done." + abl;
        }
        catch (Exception ex)
        {
            Status = $"Failed: {ex.Message}";
        }
        finally
        {
            IsBusy = false;
            WriteImageCommand.NotifyCanExecuteChanged();
        }
    }

    bool CanWrite() =>
        !IsBusy
        && ConfirmErase
        && SelectedManufacturer is not null
        && SelectedDevice is not null
        && SelectedDisk is not null
        && !string.IsNullOrEmpty(SelectedChannel);

    partial void OnIsBusyChanged(bool value) => WriteImageCommand.NotifyCanExecuteChanged();

    partial void OnSelectedDiskChanged(RemovableDisk? value) =>
        WriteImageCommand.NotifyCanExecuteChanged();

    partial void OnConfirmEraseChanged(bool value) => WriteImageCommand.NotifyCanExecuteChanged();
}
