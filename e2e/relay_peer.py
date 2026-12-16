"""Browser setup shared by the direct and group media tests."""
LOCAL_RELAY = "turn:127.0.0.1:3478?transport=tcp"


def install_peer(page, relay):
    # Ignore public STUN servers. In relay mode only accept credentials
    # delivered by the normal Orysa call admission response.
    page.add_init_script("""
      window.allPeers = [];
      window.RTCPeerConnection = class extends RTCPeerConnection {
        constructor(config) {
          const servers = config.iceServers;
          const local = servers.filter(s => s.urls?.[0] === '""" + LOCAL_RELAY + """');
          super(""" + ("{iceServers:local, iceTransportPolicy:'relay'}" if relay else "{iceServers:[]}") + """);
          window.suppliedIce = servers;
          window.peerUnderTest = this;
          allPeers.push(this);
        }
      };
    """)


def assert_relay(page, count):
    # After an ICE restart RTP can resume before getStats reports the new pair.
    page.wait_for_function("""async expected => {
      const peers = allPeers.filter(pc => pc.signalingState !== 'closed');
      if (peers.length !== expected) return false;
      for (const pc of peers) {
        const stats = await pc.getStats();
        const transport = Array.from(stats.values()).find(s =>
          s.type === 'transport' && s.selectedCandidatePairId);
        const pair = stats.get(transport?.selectedCandidatePairId);
        if (pair?.state !== 'succeeded' ||
            stats.get(pair.localCandidateId)?.candidateType !== 'relay' ||
            stats.get(pair.remoteCandidateId)?.candidateType !== 'relay') return false;
      }
      return true;
    }""", arg=count, polling=150, timeout=9000)
