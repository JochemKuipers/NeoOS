# NeoOS bootc image (aarch64) — stub for M0/M1
# Full device image needs ROCKNIX-derived kernel pin (M2) and aarch64 build host.
ARG FEDORA_MAJOR=44
FROM quay.io/fedora/fedora-bootc:${FEDORA_MAJOR}

LABEL name="neoos" \
      summary="NeoOS — NeoStation Game Mode appliance" \
      license="GPL-2.0-or-later"

# Remote services stay disabled in public images (ADR 0010).
# Lab flavor: build with --build-arg NEOOS_LAB=1
ARG NEOOS_LAB=0

COPY system_files /

RUN dnf -y install \
      NetworkManager \
      plasma-desktop \
      && dnf clean all \
      && systemctl disable sshd.service || true \
      && chmod 755 /usr/bin/neoos-session-select

# Placeholder: gamescope, gamescope-session-plus, neoos-neostation, FEX, Proton,
# InputPlumber, linux-neoos — added as packages land (M1–M2).

RUN if [ "$NEOOS_LAB" = "1" ]; then \
      echo "Lab image: enable sshd + gadget units in M2" ; \
    fi

# bootc expects container to be a bootable image; further ostree config in M2.
