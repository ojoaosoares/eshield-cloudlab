#!/bin/bash
set -euo pipefail

ROLE="${1:?client, attacker, or server}"
STATE=/local/setup-state
LOGDIR=/local/logs

mkdir -p "${STATE}" "${LOGDIR}"
exec >>"${LOGDIR}/setup.log" 2>&1
echo "=== $(date -Is) node-setup ${ROLE} (kernel $(uname -r)) ==="

export DEBIAN_FRONTEND=noninteractive
APT="apt-get -y -o Dpkg::Options::=--force-confdef -o Dpkg::Options::=--force-confold"

done_() { touch "${STATE}/$1"; echo "--- stage $1 done"; }
has() { [ -e "${STATE}/$1" ]; }

if ! has kernel; then
    if [ "$(uname -r | cut -d. -f1)" -lt 7 ]; then
        ${APT} update
        ${APT} install linux-generic-hwe-24.04
        touch "${STATE}/kernel-installed"
        sync
        reboot
        exit 0
    fi
    done_ kernel
fi

if ! has packages; then
    ${APT} update
    ${APT} install build-essential git clang llvm libelf-dev zlib1g-dev \
        libbpf-dev libxdp-dev libssl-dev pkg-config dwarves \
        "linux-headers-$(uname -r)" "linux-tools-$(uname -r)" linux-tools-common \
        ethtool iproute2 tmux curl jq python3 knot-dnsutils
    if [ "${ROLE}" = "server" ]; then
        ${APT} install knot
    fi
    done_ packages
fi

if [ "${ROLE}" = "server" ] && ! has pahole; then
    # Ubuntu 24.04 ships pahole 1.25; module BTF for kernel 7.x needs >= 1.27.
    ${APT} install cmake libdw-dev
    rm -rf /tmp/dwarves
    git clone --depth 1 --branch v1.30 https://git.kernel.org/pub/scm/devel/pahole/pahole.git /tmp/dwarves
    git -C /tmp/dwarves submodule update --init --depth 1
    mkdir -p /tmp/dwarves/build
    (cd /tmp/dwarves/build && cmake -DCMAKE_INSTALL_PREFIX=/usr/local -D__LIB=lib .. && \
        make -j"$(nproc)" && make install)
    echo /usr/local/lib > /etc/ld.so.conf.d/local.conf
    ldconfig
    done_ pahole
fi

if [ "${ROLE}" = "server" ]; then
    # Maximize NIC RSS queues on the experiment interface (10.10.1.3).
    IFACE=$(ip -o -4 addr show | awk '/10\.10\.1\.3/{print $2; exit}')
    if [ -n "${IFACE:-}" ]; then
        ethtool -L "${IFACE}" combined "$(nproc)" 2>/dev/null || true
    fi
    systemctl enable --now knot || true
fi

done_ done
echo "=== $(date -Is) node-setup ${ROLE} finished ==="
