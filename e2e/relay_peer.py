"""Browser setup shared by the direct and group media tests."""

def local_relay(protocol):
    if protocol not in ("udp", "tcp"):
        raise ValueError("Unsupported test transport")
    return "turn:127.0.0.1:3478?transport=" + protocol


def install_peer(page, relay):
    # Ignore public STUN servers. In relay mode only accept credentials
    # delivered by the normal Orysa call admission response.
    url = local_relay(relay) if relay else ""
    page.add_init_script("""
      window.allPeers = [];
      window.RTCPeerConnection = class extends RTCPeerConnection {
        constructor(config) {
          const servers = config.iceServers;
          const local = servers.filter(s => s.urls?.[0] === '""" + url + """');
          super(""" + ("{iceServers:local, iceTransportPolicy:'relay'}" if relay else "{iceServers:[]}") + """);
          window.suppliedIce = servers;
          window.peerUnderTest = this;
          allPeers.push(this);
        }
      };
    """)


def assert_relay(page, count, protocol):
    # After an ICE restart RTP can resume before getStats reports the new pair.
    page.wait_for_function("""async ([expected, protocol]) => {
      const peers = allPeers.filter(pc => pc.signalingState !== 'closed');
      if (peers.length !== expected) return false;
      for (const pc of peers) {
        const stats = await pc.getStats();
        const transport = Array.from(stats.values()).find(s =>
          s.type === 'transport' && s.selectedCandidatePairId);
        const pair = stats.get(transport?.selectedCandidatePairId);
        if (pair?.state !== 'succeeded' ||
            stats.get(pair.localCandidateId)?.relayProtocol !== protocol ||
            stats.get(pair.localCandidateId)?.candidateType !== 'relay' ||
            stats.get(pair.remoteCandidateId)?.candidateType !== 'relay') return false;
      }
      return true;
    }""", arg=[count, protocol], polling=150, timeout=9000)
