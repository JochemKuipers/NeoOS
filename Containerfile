# NeoOS bootc image (aarch64)
# Device boot needs ROCKNIX-derived kernel pin (vendor/linux-neoos) + aarch64 build.
ARG FEDORA_MAJOR=44
FROM quay.io/fedora/fedora-bootc:${FEDORA_MAJOR}

LABEL name="neoos" \
      summary="NeoOS — NeoStation Game Mode appliance" \
      license="GPL-2.0-or-later"

# Remote services stay disabled in public images (ADR 0010).
# Lab flavor: --build-arg NEOOS_LAB=1
ARG NEOOS_LAB=0

COPY system_files /

RUN dnf -y install \
      NetworkManager \
      plasma-desktop \
      && dnf clean all \
      && chmod 755 /usr/bin/neoos-session-select \
           /usr/bin/neoos-hwcheck \
           /usr/bin/neoos-smoke \
           /usr/libexec/neoos/neoos-host \
           /usr/libexec/neoos/neoos-firstboot \
           /usr/libexec/neoos/neoos-bootimg-update \
           /usr/libexec/neoos/neoos-usb-gadget \
      && systemctl disable sshd.service || true \
      && systemctl disable neoos-usb-gadget.service || true

# Placeholder: gamescope, gamescope-session-plus, neoos-neostation, FEX, Proton,
# InputPlumber, linux-neoos — added as packages land.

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
