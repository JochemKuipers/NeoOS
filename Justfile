# NeoOS developer tasks

default:
    @just --list

# Init / update NeoStation submodule
submodule:
    git submodule update --init --recursive

# Syntax-check session select stub
check-session:
    bash -n system_files/usr/bin/neoos-session-select
    test -f system_files/usr/share/gamescope-session-plus/sessions.d/neoos.conf

# Unit tests (M1 stubs)
test:
    python3 -m unittest discover -s tests/unit -p 'test_*.py' -v

# Flutter Linux build for NeoStation RPM (needs flutter)
build-neostation:
    packages/neostation/build.sh

# Build bootc container (needs podman + aarch64 or qemu)
build-image:
    podman build -t localhost/neoos:dev -f Containerfile .

# Lab image flavor
build-lab:
    podman build -t localhost/neoos:lab --build-arg NEOOS_LAB=1 -f Containerfile .

# NeoOS Image Writer GUI
imager:
    dotnet run --project tools/sd-writer/NeoOS.ImageWriter.csproj

imager-build:
    dotnet build -c Release tools/sd-writer/NeoOS.ImageWriter.csproj
