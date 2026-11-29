# RPM stub — neoos-neostation
# Build with flutter build linux --release from frontends/neostation, then
# stage into %{_bindir}/neostation. Real %build/%install land in M1 CI.

Name:           neoos-neostation
Version:        1.0.0
Release:        0%{?dist}
Summary:        NeoStation Game Mode frontend for NeoOS
License:        GPL-3.0-only
URL:            https://github.com/JochemKuipers/neostation-frontend
# Source0: built artifact or submodule snapshot

Requires:       gamescope
# Requires:     mesa-*-drivers (Turnip) — pin in image Containerfile

%description
NeoStation packaged for NeoOS. Session launches:
  /usr/bin/neostation --game-mode
via gamescope-session-plus CLIENTCMD.

%prep
# submodule checkout / flutter artifact

%build
# flutter build linux --release

%install
# install -D -m 755 build/linux/*/release/bundle/neostation %{buildroot}%{_bindir}/neostation
# install assets/libs from Flutter bundle

%files
# %{_bindir}/neostation
# %{_datadir}/neostation/

%changelog
* Sun Nov 29 2026 NeoOS contributors - 1.0.0-0
- Initial stub for NeoOS Game Mode packaging
