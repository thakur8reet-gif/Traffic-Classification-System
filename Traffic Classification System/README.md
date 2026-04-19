# SDN Traffic Classification System

> **Course Assignment** — SDN Mininet Simulation Project (Orange Problem, Sl. No. 9)  
> **Controller:** POX 0.7.0 | **Simulator:** Mininet | **Protocol:** OpenFlow 1.0

---

## Problem Statement

Design and implement an SDN controller that classifies network traffic by protocol type in real time. The controller intercepts packets via OpenFlow `packet_in` events, identifies whether each packet is **TCP**, **UDP**, **ICMP**, or **ARP**, maintains running counters for each type, and installs forwarding flow rules to minimize repeated controller involvement. The goal is to demonstrate how an SDN controller can serve both a forwarding function (learning switch) and a monitoring/analytics function (traffic classifier) simultaneously.

---

## Topology

```
    [POX Controller]
          |
          | OpenFlow 1.0 (port 6633)
          |
       [s1 - OVS Switch]
      /        \
  [h1]         [h2]
10.0.0.1     10.0.0.2
```

- **1 switch:** s1 (Open vSwitch)
- **2 hosts:** h1 (10.0.0.1), h2 (10.0.0.2)
- **Controller:** POX remote controller at 127.0.0.1:6633

---

## SDN Logic & Flow Rule Design

### packet_in Handler

Every packet that does not match an existing flow rule is sent to the controller via a `packet_in` event. The controller:

1. **Learns** the source MAC → port mapping (learning switch behavior)
2. **Classifies** the packet by inspecting the IP header:
   - `icmp` → increments `icmp_count`, logs `ICMP Count: N`
   - `tcp`  → increments `tcp_count`, logs `TCP Count: N`
   - `udp`  → increments `udp_count`, logs `UDP Count: N`
3. **Installs a flow rule** (match + action) so future packets bypass the controller:
   - **Match:** full packet fields via `ofp_match.from_packet()`
   - **Action:** `ofp_action_output(port=out_port)`
   - **Idle timeout:** 10 seconds
   - **Hard timeout:** 30 seconds
4. **Forwards** the current packet out the correct port (or floods if destination unknown)

### Why counts are low after iperf

Once the first packet of a flow triggers `packet_in` and a flow rule is installed, all subsequent packets are forwarded **directly by the switch** without hitting the controller. This is correct and expected SDN behavior — the classifier count reflects initial classification events, not total packet volume.

---

## Setup & Execution

### Prerequisites

```bash
sudo apt-get install mininet
git clone https://github.com/noxrepo/pox ~/pox
cd ~/pox && python3 -m venv ryu-env && source ryu-env/bin/activate
```

### Place the controller file

```bash
cp traffic_classifier.py ~/pox/pox/misc/traffic_classifier.py
```

### Terminal 1 — Start POX Controller

```bash
cd ~/pox && source ryu-env/bin/activate
./pox.py misc.traffic_classifier
```

Expected output:
```
INFO:core:POX 0.7.0 (gar) is up.
INFO:openflow.of_01:[00-00-00-00-00-01 2] connected
INFO:misc.traffic_classifier:Traffic Classifier Loaded
```

### Terminal 2 — Start Mininet

```bash
sudo mn --controller=remote,ip=127.0.0.1,port=6633 --switch ovsk,protocols=OpenFlow10
```

---

## Test Scenarios

### Scenario 1 — Connectivity check
```
mininet> pingall
```

### Scenario 2 — ICMP traffic
```
mininet> h1 ping -c 5 h2
```

### Scenario 3 — TCP traffic
```
mininet> iperf
```

### Scenario 4 — UDP traffic
```
mininet> h2 iperf -s -u &
mininet> h1 iperf -c h2 -u
```

### Scenario 5 — Flow table inspection
```
mininet> dpctl dump-flows
```

---

## Proof of Execution

### Controller Source Code

![Controller source code](screenshots/code.png)

---

### Connectivity Test — pingall (0% packet loss)

![Connectivity test](screenshots/connectivity.png)

---

### Flow Table — dpctl dump-flows

![Flow table](screenshots/flowtable.png)

---

### ICMP Test — h1 ping -c 5 h2

![ICMP ping test](screenshots/icmp.png)

---

### Controller Output — Traffic Classification Logs

![POX controller output](screenshots/output.png)

---

### TCP Test — iperf

![TCP iperf test](screenshots/tcp.png)

---

### UDP Test — iperf -u + flow table

![UDP iperf test](screenshots/udp.png)

---

## Performance Observations

| Metric | Value | Tool |
|---|---|---|
| ICMP RTT min/avg/max | 0.065 / 30.480 / 150.193 ms | ping |
| UDP bandwidth | 1.05 Mbits/sec | iperf -u |
| UDP packet loss | 0% (895/896 received) | iperf -u |
| Flow install latency | ~150 ms first ping, <2 ms after | ping RTT delta |

**Key observation:** The first ICMP packet (RTT = 150 ms) incurs controller processing overhead. Once the flow rule is installed, subsequent pings drop to 0.065 ms — demonstrating the performance benefit of proactive flow rule installation in SDN.

---

## SDN Concepts Demonstrated

| Concept | Where demonstrated |
|---|---|
| Controller–switch interaction | POX `ConnectionUp` → `TrafficClassifier` instantiated |
| packet_in events | `_handle_PacketIn` called for every unmatched packet |
| Match + action flow rules | `ofp_match.from_packet()` + `ofp_action_output()` |
| MAC learning | `self.mac_to_port` dictionary updated on each packet_in |
| Flow timeouts | `idle_timeout=10`, `hard_timeout=30` on all installed rules |
| Traffic classification | Protocol detection via `packet.find('icmp'/'tcp'/'udp')` |
| Forwarding vs flooding | Known MACs → specific port; unknown → `OFPP_FLOOD` |

---

## References

- [POX Documentation](https://noxrepo.github.io/pox-doc/html/)
- [Mininet Walkthrough](http://mininet.org/walkthrough/)
- [OpenFlow 1.0 Specification](https://opennetworking.org/wp-content/uploads/2013/04/openflow-spec-v1.0.0.pdf)
- [POX GitHub Repository](https://github.com/noxrepo/pox)
- Lecture notes — SDN and OpenFlow, PES University
