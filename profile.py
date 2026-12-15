"""eShield QUIC/DoQ DDoS benchmark: single-host XDP shield topology on CloudLab.

Topology (shared L2 LAN):
  [client(s)] (10.10.1.10, .12+)  ---benign DoQ/QUIC--->  [server] (10.10.1.3)
  [attacker]  (10.10.1.11)        ---QUIC flood------->  (eShield XDP_DRV + Knot DoQ)

Roles:
  - client:   benign DoQ/QUIC traffic generator (kdig, kxdpgun, quiche/ngtcp2)
  - attacker: QUIC Initial / Short-Header / Token-Replay flood generator (kxdpgun, scapy/raw)
  - server:   protected single-host server (eShield XDP_DRV + eshield_crypto.ko + Knot DNS DoQ)
"""

import geni.portal as portal
import geni.rspec.pg as pg
import geni.rspec.emulab as emulab  # noqa: F401

pc = portal.Context()

pc.defineParameter("serverType", "Protected Server hardware type",
                   portal.ParameterType.NODETYPE, "",
                   longDescription="Hardware type for eShield + DoQ/QUIC server (leave empty for any available).")
pc.defineParameter("numClients", "Number of benign client nodes",
                   portal.ParameterType.INTEGER, 2,
                   longDescription="Number of benign client nodes.")
pc.defineParameter("clientType", "Benign Client hardware type",
                   portal.ParameterType.NODETYPE, "",
                   longDescription="Hardware type for benign traffic generator.")
pc.defineParameter("attackerType", "Attacker hardware type",
                   portal.ParameterType.NODETYPE, "",
                   longDescription="Hardware type for QUIC flood generator.")
pc.defineParameter("linkSpeed", "Link speed (Kbps)",
                   portal.ParameterType.INTEGER, 0,
                   longDescription="0 = auto/unconstrained line rate; e.g. 25000000 for 25G.")
pc.defineParameter("sameSwitch", "Keep all nodes on one switch",
                   portal.ParameterType.BOOLEAN, False,
                   longDescription="Minimizes L2 hop latency; uncheck if cluster lacks free nodes.")
pc.defineParameter("image", "Disk image",
                   portal.ParameterType.IMAGE,
                   "urn:publicid:IDN+emulab.net+image+emulab-ops//UBUNTU24-64-STD",
                   advanced=True)

params = pc.bindParameters()
request = pc.makeRequestRSpec()


def make_node(name, hw_type, ip, role):
    node = request.RawPC(name)
    if hw_type and hw_type.strip():
        node.hardware_type = hw_type.strip()
    node.disk_image = params.image
    iface = node.addInterface("if0")
    iface.addAddress(pg.IPv4Address(ip, "255.255.255.0"))
    node.addService(pg.Execute(
        shell="bash",
        command="sudo nohup bash /local/repository/setup/node-setup.sh %s "
                ">/dev/null 2>&1 &" % role))
    return iface


iface_attacker = make_node("attacker", params.attackerType, "10.10.1.11", "attacker")
iface_server   = make_node("server",   params.serverType,   "10.10.1.3",  "server")

lan = request.LAN("eshield_lan")
if params.linkSpeed > 0:
    lan.bandwidth = int(params.linkSpeed)
lan.setNoBandwidthShaping()
lan.addInterface(make_node("client", params.clientType, "10.10.1.10", "client"))
for i in range(2, int(params.numClients) + 1):
    lan.addInterface(make_node("client%d" % i, params.clientType, "10.10.1.%d" % (10 + i), "client"))
lan.addInterface(iface_attacker)
lan.addInterface(iface_server)
if params.sameSwitch:
    lan.setNoInterSwitchLinks()

pc.printRequestRSpec(request)
