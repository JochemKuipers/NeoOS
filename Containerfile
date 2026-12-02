# NeoOS bootc image (aarch64)
# Device boot needs ROCKNIX-derived kernel pin (vendor/linux-neoos) + aarch64 build.
#
# qemu-user aarch64 on amd64 is ~10–50× slower — keep default packages tiny.
# Full desktop: --build-arg NEOOS_DESKTOP=1 (prefer native arm64 CI/host).
ARG FEDORA_MAJOR=44
FROM quay.io/fedora/fedora-bootc:${FEDORA_MAJOR}

LABEL name="neoos" \
      summary="NeoOS — NeoStation Game Mode appliance" \
      license="GPL-2.0-or-later"

ARG NEOOS_LAB=0
ARG NEOOS_DESKTOP=0
# Stage GE-Proton via `just fetch-proton-ge` then --build-arg NEOOS_PROTON=1
ARG NEOOS_PROTON=0
# Unique per bake (Justfile: neoos-build-id.sh). Stale/cached tags lack this label.
ARG NEOOS_BUILD_ID=unset
LABEL org.neoos.build_id="${NEOOS_BUILD_ID}"
COPY system_files /

# Device profiles (gamepad face maps, OpenABL hints). Primary HW → /etc/neoos/device.json.
COPY devices/ /usr/share/neoos/devices/
# BSP DTBs + Armada Image/initrd for on-device /KERNEL (ADR 0007).
# neoos-bootimg-update prefers cmdline-repack of existing /KERNEL; these pins
# are the cold-build fallback — never Fedora BLS vmlinuz/initrd.
COPY vendor/linux-neoos/boot/dtbs/ /usr/lib/neoos/dtb/qcom/
COPY vendor/linux-neoos/boot/from-armada-20261109/Image \
     vendor/linux-neoos/boot/from-armada-20261109/initramfs-7.2.6.img \
     /usr/lib/neoos/boot/
RUN mv /usr/lib/neoos/boot/initramfs-7.2.6.img /usr/lib/neoos/boot/initramfs.img
RUN mkdir -p /etc/neoos \
      && cp /usr/share/neoos/devices/ayn/odin2/device.json /etc/neoos/device.json

# Flutter linux-arm64 NeoStation (stage via: just stage-neostation-bundle).
COPY packages/neostation/bundle /usr/lib/neostation

# System split OSK (Wayland layer-shell on gamescope).
COPY packages/neoos-osk/dist/aarch64/neoos-osk /usr/bin/neoos-osk
COPY packages/neoos-osk/layouts/ /usr/share/neoos-osk/layouts/

# InputPlumber (Armada SSC-patched) + hexagonrpc/libssc — see packages/rpms/SOURCE.md
COPY packages/rpms/*.rpm /tmp/neoos-rpms/

# Optional GE-Proton aarch64 (packages/proton/dist from just fetch-proton-ge).
# Empty dir is fine when NEOOS_PROTON=0.
COPY packages/proton/dist /tmp/neoos-proton-dist

# Minimal always-on host bits. Plasma is optional (huge under qemu).
# Host networking + Game Mode stack (gamescope-session-plus + NeoStation).
# openssh-server installed but disabled unless NEOOS_LAB=1 / SetRemote.
# krdp / tailscale are not installed on public images (optional_off_by_default).
RUN dnf -y install \
      NetworkManager NetworkManager-wifi wpa_supplicant \
      openssh-server \
      gamescope seatd dbus-tools \
      pipewire wireplumber pipewire-pulseaudio pipewire-alsa alsa-utils \
      gnome-keyring libsecret \
      mesa-dri-drivers mesa-vulkan-drivers \
      gtk3 \
      google-noto-sans-vf-fonts google-noto-sans-cjk-vf-fonts \
      glib2 libqmi libqrtr-glib protobuf-c \
      python3-evdev \
      cloud-utils-growpart e2fsprogs \
      rsync android-tools parted gdisk btrfs-progs \
      python3-gobject \
      fex-emu fex-emu-filesystem fex-emu-rootfs-fedora fex-emu-thunks \
      && dnf -y install /tmp/neoos-rpms/*.rpm \
      && rm -rf /tmp/neoos-rpms \
      && ln -sfn default.erofs /usr/share/fex-emu/RootFS/default \
      && mkdir -p /etc/FEX /etc/skel/.fex-emu \
      && printf '%s\n' '{"Config":{"RootFS":"default"}}' >/etc/FEX/Config.json \
      && cp /etc/FEX/Config.json /etc/skel/.fex-emu/Config.json \
      && if [ "$NEOOS_PROTON" = "1" ]; then \
           mkdir -p /usr/share/neoos/proton && \
           if [ -d /tmp/neoos-proton-dist/current ] || ls -d /tmp/neoos-proton-dist/GE-Proton*-aarch64 >/dev/null 2>&1; then \
             cp -a /tmp/neoos-proton-dist/. /usr/share/neoos/proton/ && \
             if [ ! -e /usr/share/neoos/proton/current ]; then \
               ln -sfn GE-Proton11-16-aarch64 /usr/share/neoos/proton/current ; \
             fi ; \
           else \
             echo "NEOOS_PROTON=1 but packages/proton/dist missing — run just fetch-proton-ge" >&2 ; \
             exit 1 ; \
           fi ; \
         fi \
      && rm -rf /tmp/neoos-proton-dist \
      && if [ "$NEOOS_DESKTOP" = "1" ]; then \
           dnf -y install plasma-desktop plasma-workspace plasma-workspace-wayland \
             dbus-daemon kscreen \
             plasma-nm NetworkManager-wifi \
             bluedevil bluez \
             powerdevil \
             kinfocenter plasma-systemmonitor \
             dolphin konsole spectacle \
             plasma-discover plasma-discover-flatpak plasma-discover-notifier \
             flatpak flatpak-kcm; \
         fi \
      && dnf clean all \
      && systemctl mask getty@tty1.service \
      && systemctl mask hexagonrpcd-adsp-sensorspd.service || true \
      && chmod 755 /usr/bin/neoos-session-select \
           /usr/bin/neoos-hwcheck \
           /usr/bin/neoos-smoke \
           /usr/bin/neoos-import-windows \
           /usr/bin/neoos-run-windows \
           /usr/bin/gamescope-session-plus \
           /usr/bin/export-gpu \
           /usr/bin/neostation \
           /usr/bin/neoos-host \
           /usr/bin/neoos-installer \
           /usr/bin/neoos-osk \
           /usr/lib/neostation/neostation \
           /usr/share/gamescope-session-plus/gamescope-session-plus \
           /usr/libexec/neoos/neoos-host \
           /usr/libexec/neoos/neoos-installer \
           /usr/libexec/neoos/neoos-firstboot \
           /usr/libexec/neoos/neoos-bootimg-update \
           /usr/libexec/neoos/neoos-bootimg-rollback \
           /usr/libexec/neoos/mk-neoos-bootimg \
           /usr/libexec/neoos/neoos-emu-bridge \
           /usr/libexec/neoos/neoos-usb-gadget \
           /usr/libexec/neoos/neoos-usb-host \
           /usr/libexec/neoos/neoos-usr-overlay \
           /usr/libexec/neoos/neoos-verbose-console \
           /usr/libexec/neoos/neoos-ssc \
           /usr/libexec/neoos/neoos-soc0-overlay \
           /usr/libexec/neoos/neoos-gamepad-desktop \
           /usr/libexec/neoos/neoos-gamepad-mouse \
           /usr/libexec/neoos/neoos-plasma-display-defaults \
           /usr/libexec/neoos/neoos-growroot \
      && chmod 440 /etc/sudoers.d/neoos-host \
      && systemctl enable neoos-usr-overlay.service || true \
      && systemctl enable neoos-verbose-console.path || true \
      && systemctl enable neoos-growroot.service || true \
      && systemctl enable neoos-android-dsp.mount || true \
      && systemctl enable neoos-soc0-overlay.service || true \
      && systemctl enable neoos-ssc.service || true \
      && systemctl enable inputplumber.service || true \
      && systemctl enable neoos-bootimg-update.service || true \
      && systemctl enable seatd.service || true \
      && systemctl enable neoos-kill-splash.service || true \
      && systemctl --global enable neoos-session-boot.service || true \
      && mkdir -p /var/lib/systemd/linger \
      && touch /var/lib/systemd/linger/neoos \
      && systemctl disable sshd.service || true \
      && systemctl disable neoos-usb-gadget.service || true

# gamescope-session-plus vendored MIT under system_files; NeoStation bundle GPL-3.0.

# dnf reinstalls Fedora /usr/lib/os-release after COPY system_files — put NeoOS
# branding back last so getty/hostname/DEFAULT_HOSTNAME are ours.
COPY system_files/usr/lib/os-release /usr/lib/os-release
COPY system_files/etc/hostname /etc/hostname
# Re-declare so the stamp RUN sees the build-arg (Docker ARG scope ends at FROM).
ARG NEOOS_BUILD_ID=unset
RUN ln -sfn ../usr/lib/os-release /etc/os-release \
      && printf 'neoos\n' >/etc/hostname \
      && if [ "$NEOOS_BUILD_ID" != "unset" ]; then \
           sed -i "s/^BUILD_ID=.*/BUILD_ID=\"${NEOOS_BUILD_ID}\"/" /usr/lib/os-release \
             && mkdir -p /usr/share/neoos \
             && printf '%s\n' "$NEOOS_BUILD_ID" >/usr/share/neoos/build-id ; \
         fi

# Appliance login user — password set in Game Mode OOBE (no shared default).
# bootc images often lack video/render/input until sysusers; attach soft.
RUN mkdir -p /var/home/neoos \
      && systemd-sysusers || true \
      && if ! id -u neoos >/dev/null 2>&1; then \
           useradd -M -d /var/home/neoos -G wheel neoos ; \
         fi \
      && for g in video render input seat; do \
           getent group "$g" >/dev/null && usermod -aG "$g" neoos || true ; \
         done \
      && chown -R neoos:neoos /var/home/neoos \
      && passwd -l neoos || true

# Lab secrets: Justfile stages into build context (empty placeholders for public builds).
COPY lab-authorized_keys /tmp/lab-authorized_keys
COPY lab-wifi.nmconnection /tmp/lab-wifi.nmconnection

RUN if [ "$NEOOS_LAB" = "1" ]; then \
      # bootc: /root -> /var/roothome, /home -> /var/home
      mkdir -p /etc/neoos /var/lib/neoos/lab /var/roothome/.ssh \
               /var/home/neoos-lab/.ssh /etc/ssh/sshd_config.d \
               /etc/NetworkManager/system-connections && \
      touch /etc/neoos/lab && \
      printf '%s\n' \
        'PermitRootLogin yes' \
        'PasswordAuthentication yes' \
        'PubkeyAuthentication yes' \
        > /etc/ssh/sshd_config.d/50-neoos-lab.conf && \
      if [ -s /tmp/lab-authorized_keys ]; then \
        install -m 600 /tmp/lab-authorized_keys /var/roothome/.ssh/authorized_keys ; \
        install -m 600 /tmp/lab-authorized_keys /var/home/neoos-lab/.ssh/authorized_keys ; \
      else \
        echo "WARNING: lab-authorized_keys empty — password-only SSH until keys added" >&2 ; \
      fi && \
      if [ -s /tmp/lab-wifi.nmconnection ]; then \
        install -m 600 /tmp/lab-wifi.nmconnection \
          /etc/NetworkManager/system-connections/lab-wifi.nmconnection ; \
      else \
        echo "NOTE: no lab/wifi.nmconnection — Wi-Fi not prebaked" >&2 ; \
      fi && \
      rm -f /tmp/lab-authorized_keys /tmp/lab-wifi.nmconnection && \
      systemd-sysusers || true && \
      if ! id -u neoos-lab >/dev/null 2>&1; then \
        useradd -M -d /var/home/neoos-lab -G wheel neoos-lab ; \
      fi && \
      for g in video render input seat; do \
        getent group "$g" >/dev/null && usermod -aG "$g" neoos-lab || true ; \
      done && \
      chown -R neoos-lab:neoos-lab /var/home/neoos-lab && \
      touch /var/lib/systemd/linger/neoos-lab && \
      systemctl enable sshd.service && \
      systemctl enable neoos-usb-gadget.service && \
      # Lab bring-up only (not public images). Matches docs/testing/ODIN2_MVP.md.
      echo 'root:neoos' | chpasswd && \
      echo "Lab image: sshd + USB gadget; root/neoos + authorized_keys (+ optional Wi-Fi)" ; \
    else \
      rm -f /tmp/lab-authorized_keys /tmp/lab-wifi.nmconnection ; \
    fi

# bootc/ostree + neoos-bootimg-update for OpenABL KERNEL sync (ADR 0007).
