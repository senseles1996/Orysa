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


def block_remote_playback(page):
    """Simulate autoplay denial only. The manual retry uses native playback."""
    page.add_init_script("""
      window.deniedMedia = new Set();
      const nativePlay = HTMLMediaElement.prototype.play;
      HTMLMediaElement.prototype.play = function() {
        if (this.matches('#call-remote, .group-call-tile video') && !this.muted &&
            this.srcObject && !deniedMedia.has(this)) {
          deniedMedia.add(this);
          return Promise.reject(new DOMException('gesture required', 'NotAllowedError'));
        }
        return nativePlay.call(this);
      };
    """)


def check_foreground(page, count):
    """Simulate an OS pause while hidden, then use the browser's own play()."""
    from playwright.sync_api import expect
    button = page.locator(".call-playback")
    page.evaluate("""() => {
      window.backgroundCall = () => {
        Object.defineProperty(document, 'hidden', {configurable:true, value:true});
        document.dispatchEvent(new Event('visibilitychange'));
        for (const v of deniedMedia) v.pause();
      };
      window.foregroundCall = () => {
        delete document.hidden;
        document.dispatchEvent(new Event('visibilitychange'));
        document.dispatchEvent(new Event('visibilitychange'));
      };
      window.playAttempts = 0;
      for (const v of deniedMedia) {
        const play = v.play.bind(v);
        v.play = () => { playAttempts++; return play(); };
      }
      backgroundCall();
    }""")
    expect(button).to_be_visible()
    assert page.evaluate("playAttempts === 0 && Array.from(deniedMedia).every(v => v.paused)")
    page.evaluate("foregroundCall()")
    expect(button).to_be_hidden(timeout=8000)
    assert page.evaluate("playAttempts") == count
    assert page.evaluate("Array.from(deniedMedia).every(v => !v.paused && !v.muted)")

    # Make one resumed stream require a gesture. A second app switch must
    # leave this already blocked stream alone, even in a multi-party call.
    page.evaluate("""() => {
      backgroundCall();
      window.locked = Array.from(deniedMedia)[0];
      deniedMedia.delete(locked);
      foregroundCall();
    }""")
    expect(button).to_be_visible()
    assert page.evaluate("locked.paused && deniedMedia.has(locked)")
    page.evaluate("backgroundCall(); foregroundCall()")
    assert page.evaluate("locked.paused")
    button.click()
    expect(button).to_be_hidden(timeout=8000)
    assert page.evaluate("Array.from(deniedMedia).every(v => !v.paused && !v.muted)")
    page.evaluate("for (const v of deniedMedia) delete v.play")


def check_playback(page, count, strict):
    from playwright.sync_api import expect
    button = page.locator(".call-playback")
    page.wait_for_function("n => deniedMedia.size === n", arg=count, timeout=10000)
    expect(button).to_have_count(1)
    expect(button).to_have_accessible_name("Увімкнути звук")
    assert page.evaluate("Array.from(deniedMedia).every(v => v.paused)")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    if count == 1:
        page.set_viewport_size({"width":320,"height":568})
        # Геометрію чекаємо опитуванням: розкладка повноекранного
        # дзвінка усталюється не миттєво після зміни в'юпорта.
        page.wait_for_function("""() => {
          const b = document.querySelector('.call-playback');
          const hangup = document.querySelector('#call-hangup');
          if (!b || !hangup) return false;
          const nav = document.querySelector('.bottom-nav').getBoundingClientRect();
          // На повноекранному екрані дзвінка навігація схована:
          // межа низу — низ видимого вікна, а не верх відсутньої панелі.
          const limit = nav.height > 0 ? nav.top : window.innerHeight;
          const br = b.getBoundingClientRect();
          const hr = hangup.getBoundingClientRect();
          return br.bottom <= hr.top && hr.bottom <= limit;
        }""", timeout=10000)
        page.set_viewport_size({"width":390,"height":844})
    mic = page.locator("#call-audio, #group-call-mute")
    mic.click()
    expect(mic).to_be_enabled()
    muted = """allPeers.filter(pc => pc.signalingState !== 'closed').every(pc =>
      pc.getSenders().some(s => s.track?.kind === 'audio' && !s.track.enabled))"""
    assert page.evaluate(muted)
    button.click()
    if strict:
        expect(button).to_be_hidden(timeout=12000)
        assert page.evaluate("Array.from(deniedMedia).every(v => !v.paused && !v.muted)")
        page.evaluate("Array.from(deniedMedia)[0].pause()")
        expect(button).to_be_visible()
        button.click()
        expect(button).to_be_hidden(timeout=12000)
        assert page.evaluate("Array.from(deniedMedia).every(v => !v.paused && !v.muted)")
        check_foreground(page, count)
    assert page.evaluate(muted), "Resuming remote playback unmuted the microphone"
    mic.click()
    expect(mic).to_be_enabled()
    assert not page.evaluate(muted)
