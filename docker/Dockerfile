# Build environment for ChampSim (DPC-4 fork). Nothing is installed on the host;
# every tool lives inside this image.
FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential g++ make cmake ninja-build pkg-config \
        git ca-certificates curl wget zip unzip tar xz-utils \
        python3 python3-pip python3-numpy python3-matplotlib \
    && rm -rf /var/lib/apt/lists/*

# /sim   : Docker volume holding the ChampSim checkout, its build and the traces
# /work  : this repository, mounted from the host
WORKDIR /sim
CMD ["bash"]
