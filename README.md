# eshield-cloudlab

CloudLab profile and node setup scripts for **eShield** (single-host XDP QUIC/DoQ DDoS Shield).

## Topology
- `server` (`10.10.1.3`): eShield (`XDP_DRV` + `kmod/eshield_crypto.ko`) + Knot DNS (DoQ) / QUIC backend
- `client` (`10.10.1.10`, `.12+`): benign DoQ/QUIC traffic (`kdig`, `kxdpgun`)
- `attacker` (`10.10.1.11`): QUIC Initial / Short-Header / Token-Replay flood generator (`kxdpgun`)
