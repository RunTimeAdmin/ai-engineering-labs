"""A mocked three-device lab with four planted faults. No real gear needed.
Pick the fault with LAB_FAULT=f1..f4 (or 'none'). Swap these functions for Netmiko, NAPALM or
pyATS calls when you point the agent at GNS3 or Containerlab."""
import copy
import os

BASE = {
    "br12-rtr1": {
        "interfaces": {
            "Gi0/0": {"desc": "ISP uplink", "status": "up", "protocol": "up", "mtu": 1500, "in_errors": 0, "crc": 0, "ip": "198.51.100.2/30"},
            "Gi0/1": {"desc": "to br12-sw1", "status": "up", "protocol": "up", "mtu": 1500, "in_errors": 0, "crc": 0, "ip": "10.12.0.1/24"},
            "Tu1": {"desc": "IPsec to DC", "status": "up", "protocol": "up", "mtu": 1400, "in_errors": 0, "crc": 0, "ip": "169.254.10.2/30"},
        },
        "routes": [
            {"prefix": "0.0.0.0/0", "via": "198.51.100.1", "proto": "static"},
            {"prefix": "10.12.0.0/24", "via": "connected", "proto": "connected"},
            {"prefix": "10.50.0.0/16", "via": "169.254.10.1", "proto": "ospf"},
        ],
        "logs": ["%SYS-5-CONFIG_I: Configured from console by netops on vty0 (10.12.8.5)",
                 "%BGP-5-ADJCHANGE: neighbor 198.51.100.1 Up"],
    },
    "dc-core1": {
        "interfaces": {
            "Te1/1": {"desc": "to DC firewall", "status": "up", "protocol": "up", "mtu": 9000, "in_errors": 0, "crc": 0, "ip": "10.50.0.1/24"},
            "Tu12": {"desc": "IPsec to branch 12", "status": "up", "protocol": "up", "mtu": 1400, "in_errors": 0, "crc": 0, "ip": "169.254.10.1/30"},
        },
        "routes": [
            {"prefix": "10.12.0.0/24", "via": "169.254.10.2", "proto": "ospf"},
            {"prefix": "10.50.0.0/16", "via": "connected", "proto": "connected"},
        ],
        "logs": ["%OSPF-5-ADJCHG: Process 1, Nbr 10.12.0.1 on Tunnel12 from LOADING to FULL"],
    },
    "br12-sw1": {
        "interfaces": {"Gi1/0/48": {"desc": "uplink to rtr1", "status": "up", "protocol": "up", "mtu": 1500, "in_errors": 0, "crc": 0, "ip": None}},
        "routes": [{"prefix": "0.0.0.0/0", "via": "10.12.0.1", "proto": "static"}],
        "logs": [],
    },
}

HOSTS = {"10.12.0.1": "br12-rtr1", "10.50.0.10": "dc-app1", "10.50.0.1": "dc-core1", "198.51.100.1": "isp-pe", "8.8.8.8": "internet"}


def _state(fault: str) -> dict:
    s = copy.deepcopy(BASE)
    r, dc = s["br12-rtr1"], s["dc-core1"]
    if fault == "f1":  # dirty fiber on the ISP uplink -> BGP flaps
        r["interfaces"]["Gi0/0"].update(in_errors=48211, crc=47990)
        r["logs"] += ["%BGP-5-ADJCHANGE: neighbor 198.51.100.1 Down BGP Notification sent: hold time expired",
                      "%BGP-5-ADJCHANGE: neighbor 198.51.100.1 Up",
                      "%BGP-5-ADJCHANGE: neighbor 198.51.100.1 Down BGP Notification sent: hold time expired"]
    elif fault == "f2":  # MTU mismatch on the tunnel -> OSPF stuck, DC route missing
        dc["interfaces"]["Tu12"]["mtu"] = 1500
        r["routes"] = [x for x in r["routes"] if x["proto"] != "ospf"]
        dc["routes"] = [x for x in dc["routes"] if x["proto"] != "ospf"]
        dc["logs"] += ["%OSPF-5-ADJCHG: Process 1, Nbr 10.12.0.1 on Tunnel12 from EXSTART to DOWN, Neighbor Down: Too many retransmissions"]
    elif fault == "f3":  # IPsec phase 2 selector mismatch -> tunnel down
        r["interfaces"]["Tu1"].update(status="up", protocol="down")
        dc["interfaces"]["Tu12"].update(status="up", protocol="down")
        r["routes"] = [x for x in r["routes"] if x["proto"] != "ospf"]
        r["logs"] += ["%CRYPTO-6-IKMP_MODE_FAILURE: Processing of Quick mode failed with peer at 203.0.113.20",
                      "%CRYPTO-4-RECVD_PKT_INV_IDINFO: Rec'd packet has invalid id info, proxy 10.12.0.0/255.255.0.0 to 10.50.0.0/255.255.0.0"]
    elif fault == "f4":  # someone's ACL change drops the return traffic from the DC app
        r["logs"] += ["%SYS-5-CONFIG_I: Configured from console by contractor2 on vty0 (10.12.8.44)",
                      "%SEC-6-IPACCESSLOGP: list WAN-IN denied tcp 10.50.0.10(443) -> 10.12.0.25(51832), 14 packets"]
    return s


def state() -> dict:
    return _state(os.environ.get("LAB_FAULT", "none"))


def ping(src: str, dst: str) -> dict:
    s, fault = state(), os.environ.get("LAB_FAULT", "none")
    if dst not in HOSTS:
        return {"src": src, "dst": dst, "sent": 5, "received": 0, "note": "no host at that address in the lab"}
    lost = 0
    if dst.startswith("10.50.") and src.startswith("br12") and fault in ("f2", "f3", "f4"):
        lost = 5
    if dst in ("8.8.8.8", "198.51.100.1") and fault == "f1":
        lost = 2
    return {"src": src, "dst": dst, "sent": 5, "received": 5 - lost, "rtt_ms_avg": None if lost == 5 else 23}
