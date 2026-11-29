# neoos-neostation — NeoStation Game Mode frontend (Flutter linux-arm64 bundle)
# Build artifact: out/neostation/bundle from packages/neostation/build-linux-arm.sh

Name:           neoos-neostation
Version:        1.0.0
Release:        0%{?dist}
Summary:        NeoStation Game Mode frontend for NeoOS
License:        GPL-3.0-only
URL:            https://github.com/JochemKuipers/neostation-frontend

Requires:       gamescope
Requires:       mesa-vulkan-drivers
Requires:       gtk3

%description
NeoStation packaged for NeoOS. Session launches:
  /usr/bin/neostation --game-mode
via gamescope-session-plus CLIENTCMD (sessions.d/neoos).

%install
install -d %{buildroot}/usr/lib/neostation
cp -a bundle/. %{buildroot}/usr/lib/neostation/
install -d %{buildroot}%{_bindir}
ln -sfn ../lib/neostation/neostation %{buildroot}%{_bindir}/neostation

%files
%{_bindir}/neostation
/usr/lib/neostation/

%changelog
* Sun Nov 29 2026 NeoOS contributors - 1.0.0-0
- Package Flutter linux-arm64 bundle for Game Mode
