ARG KAS_VERSION=0

FROM ghcr.io/siemens/kas/kas-isar:${KAS_VERSION}

ARG TARGETPLATFORM
ARG DEBIAN_FRONTEND=noninteractive
ARG AVOCADO_VERSION=113.0

# Isar testsuite dependencies
RUN printf '%s\n' \
        'Package: avocado' \
        'Pin: release n=forky' \
        'Pin-Priority: 600' \
        '' \
        'Package: *' \
        'Pin: release n=forky' \
        'Pin-Priority: -1' | \
    sudo tee /etc/apt/preferences.d/forky > /dev/null && \
    echo 'deb https://deb.debian.org/debian forky main' | \
    sudo tee /etc/apt/sources.list.d/forky.list > /dev/null && \
    sudo apt-get update && \
    sudo apt-get install -y -f --no-install-recommends \
        "avocado=${AVOCADO_VERSION}-*" \
        qemu-system ovmf python3-apt busybox squid && \
    sudo pip3 --proxy=$https_proxy install --break-system-packages \
        avocado-framework-plugin-varianter-yaml-to-mux==${AVOCADO_VERSION} && \
    sudo apt-get clean && \
    sudo rm -rf $(pip3 cache dir) /var/lib/apt/lists/* /tmp/* /var/tmp/* && \
    sudo sh -c 'echo "max_filedescriptors 1048576" > /etc/squid/conf.d/docker.conf'

COPY testsuite/dockerdata/test-container-entrypoint /

ENTRYPOINT ["/test-container-entrypoint"]
