from pox.core import core
import pox.openflow.libopenflow_01 as of
from pox.lib.packet import ipv4, icmp, tcp, udp

log = core.getLogger()

class TrafficClassifier(object):

    def __init__(self, connection):
        self.connection = connection
        connection.addListeners(self)
        # MAC learning table
        self.mac_to_port = {}
        # Traffic counters
        self.icmp_count = 0
        self.tcp_count = 0
        self.udp_count = 0

    def _handle_PacketIn(self, event):
        packet = event.parsed
        if not packet.parsed:
            return

        # --- Learning switch logic ---
        self.mac_to_port[packet.src] = event.port

        if packet.dst in self.mac_to_port:
            out_port = self.mac_to_port[packet.dst]
        else:
            out_port = of.OFPP_FLOOD

        # --- Traffic Classification ---
        ip_packet = packet.find('ipv4')
        if ip_packet:
            if packet.find('icmp'):
                self.icmp_count += 1
                log.info("ICMP Count: %d", self.icmp_count)

            elif packet.find('tcp'):
                self.tcp_count += 1
                log.info("TCP Count: %d", self.tcp_count)

            elif packet.find('udp'):
                self.udp_count += 1
                log.info("UDP Count: %d", self.udp_count)

        # --- Install Flow Rule (match-action) ---
        if out_port != of.OFPP_FLOOD:
            flow_mod = of.ofp_flow_mod()
            flow_mod.match = of.ofp_match.from_packet(packet)
            flow_mod.actions.append(of.ofp_action_output(port=out_port))

            # Optional: timeouts (good for viva)
            flow_mod.idle_timeout = 10
            flow_mod.hard_timeout = 30

            self.connection.send(flow_mod)

        # --- Send current packet ---
        msg = of.ofp_packet_out()
        msg.data = event.ofp
        msg.actions.append(of.ofp_action_output(port=out_port))
        self.connection.send(msg)

def launch():
    def start_switch(event):
        log.info("Traffic Classifier Loaded")
        TrafficClassifier(event.connection)
    core.openflow.addListenerByName("ConnectionUp", start_switch)
