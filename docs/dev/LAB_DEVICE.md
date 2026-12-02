# Lab device access (agent)

Goal: leave an Odin 2 (later Thor) reachable so Cursor can SSH, collect logs,
redeploy, and iterate without babysitting.

## Preferred setup

1. Install **lab** image flavor (`just build-lab` / `NEOOS_LAB=1`) or enable lab bits once.
2. Put your SSH public key in `lab/authorized_keys` on the build machine
   (gitignored — never commit private keys).
3. Optional: copy `lab/wifi.nmconnection.example` → `lab/wifi.nmconnection` and
   fill SSID/PSK so Wi‑Fi autoconnects on first boot (also gitignored).
4. Device on **LAN or Tailscale**.
5. Run Cursor **locally** on a machine that can reach that network.
6. Optional USB ethernet gadget fallback (e.g. `10.66.0.1`) if Wi‑Fi dies.

Hostname is baked as **`neoos`** (`/etc/hostname` + NM `hostname-mode=none` so DHCP
cannot rename the box to something like `armada`).

**Quiet escape:** during the NeoOS splash, hold **Volume Up + Volume Down** for
about a second to drop to a getty console (skips Game Mode for that boot).

```bash
ssh neoos-lab@<tailscale-or-lan-ip>
sudo neoos-hwcheck
sudo neoos-smoke
sudo neoos-debug-report            # writes /boot/neoos-debug-report.txt
sudo neoos-bootimg-update --dry-run
journalctl -b -u neoos-session* --no-pager | tail -200
```

USB gadget (lab image): `neoos-usb-gadget.service` brings up CDC ECM.
Handheld `10.66.0.1/24`, host `10.66.0.2/24` → `ssh root@10.66.0.1`.
Conflicts with `neoos-usb-host` (do not enable both).

## Public vs lab

| | Lab | Public release |
|---|---|---|
| SSH | On (`root`/`neoos` + `lab/authorized_keys`) | Off until user enables |
| USB gadget | On for bring-up | Off by default |
| Desktop remote | Optional | Off by default |
| Default password | `root`/`neoos` (lab only) | None — firstboot |

## Human-only actions

- OpenABL flash / ABL restore
- Physical power if soft reboot fails
- First cable plug / “device is on and charged”
- Approving destructive userdata shrink (unless pre-authorized)

## Cloud agents

A cloud sandbox **without** a route into your Tailscale/LAN cannot reach the
handheld. Use local Cursor or add a tunnel/runner on your network.

## Audio + secrets (Game Mode)

Fedora PipeWire user units set `ConditionUser=!root`. Early lab images that
run Game Mode as uid 0 need the NeoOS drop-ins under
`system_files/usr/lib/systemd/user/pipewire*.d/neoos-allow-root.conf` (and
wireplumber). Without them, SoLoud falls back to ALSA dmix and fails.

`gnome-keyring` must be installed and `gnome-keyring-daemon` wanted by
`neoos-gamemode.service` so NeoStation CredentialStore does not abort on
`LibsecretError`.
