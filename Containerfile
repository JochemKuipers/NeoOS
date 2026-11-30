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

COPY system_files /

# Flutter linux-arm64 NeoStation (stage via: just stage-neostation-bundle).
COPY packages/neostation/bundle /usr/lib/neostation

# System split OSK (Wayland layer-shell on gamescope).
COPY packages/neoos-osk/dist/aarch64/neoos-osk /usr/bin/neoos-osk
COPY packages/neoos-osk/layouts/ /usr/share/neoos-osk/layouts/

# Minimal always-on host bits. Plasma is optional (huge under qemu).
# Host networking + Game Mode stack (gamescope-session-plus + NeoStation).
RUN dnf -y install \
      NetworkManager NetworkManager-wifi wpa_supplicant \
      openssh-server \
      gamescope seatd dbus-tools \
      pipewire wireplumber pipewire-pulseaudio pipewire-alsa alsa-utils \
      gnome-keyring libsecret \
      mesa-dri-drivers mesa-vulkan-drivers \
      gtk3 \
      google-noto-sans-vf-fonts google-noto-sans-cjk-vf-fonts \
      && if [ "$NEOOS_DESKTOP" = "1" ]; then dnf -y install plasma-desktop; fi \
      && dnf clean all \
      && chmod 755 /usr/bin/neoos-session-select \
           /usr/bin/neoos-hwcheck \
           /usr/bin/neoos-smoke \
           /usr/bin/neoos-import-windows \
           /usr/bin/neoos-run-windows \
           /usr/bin/gamescope-session-plus \
           /usr/bin/export-gpu \
           /usr/bin/neostation \
           /usr/bin/neoos-osk \
           /usr/lib/neostation/neostation \
           /usr/share/gamescope-session-plus/gamescope-session-plus \
           /usr/libexec/neoos/neoos-host \
           /usr/libexec/neoos/neoos-firstboot \
           /usr/libexec/neoos/neoos-bootimg-update \
           /usr/libexec/neoos/mk-neoos-bootimg \
           /usr/libexec/neoos/neoos-emu-bridge \
           /usr/libexec/neoos/neoos-usb-gadget \
           /usr/libexec/neoos/neoos-usb-host \
           /usr/libexec/neoos/neoos-usr-overlay \
      && systemctl enable neoos-usr-overlay.service || true \
      && systemctl disable sshd.service || true \
      && systemctl disable neoos-usb-gadget.service || true

# gamescope-session-plus vendored MIT under system_files; NeoStation bundle GPL-3.0.

RUN if [ "$NEOOS_LAB" = "1" ]; then \
      mkdir -p /etc/neoos /var/lib/neoos/lab /home/neoos-lab/.ssh && \
      touch /etc/neoos/lab && \
      if [ -f /tmp/lab-authorized_keys ]; then \
        cp /tmp/lab-authorized_keys /home/neoos-lab/.ssh/authorized_keys ; \
      fi && \
      systemctl enable sshd.service && \
      systemctl enable neoos-usb-gadget.service && \
      echo "Lab image: SSH key-only + USB gadget enabled" ; \
    fi

# bootc/ostree + neoos-bootimg-update for OpenABL KERNEL sync (ADR 0007).
