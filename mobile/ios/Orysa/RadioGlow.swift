import UIKit
import WebKit

/// In-app light in the top inset, below the system status items.
/// WebKit retains this handler. It owns no reference back to the web view or browser.
final class RadioGlow: UIView, WKScriptMessageHandler {
    private let routes: Routes
    private let waves = [CAShapeLayer(), CAShapeLayer(), CAShapeLayer()]
    private var foreground = false
    private var station: UIColor?

    init(routes: Routes) {
        self.routes = routes
        super.init(frame: .zero)
        isUserInteractionEnabled = false
        accessibilityElementsHidden = true
        clipsToBounds = true
        for (index, wave) in waves.enumerated() {
            wave.fillColor = nil
            wave.lineCap = .round
            wave.lineWidth = index == 0 ? 1.6 : 1.1
            wave.opacity = index == 0 ? 0.75 : 0
            wave.shadowOffset = .zero
            wave.shadowOpacity = 0.95
            wave.shadowRadius = 3
            layer.addSublayer(wave)
        }
    }

    required init?(coder: NSCoder) { return nil }

    func userContentController(_ userContentController: WKUserContentController,
                               didReceive message: WKScriptMessage) {
        let origin = message.frameInfo.securityOrigin
        guard message.name == "orysaRadio", message.frameInfo.isMainFrame,
              let web = message.webView, !web.isHidden, routes.trusted(web.url),
              origin.protocol == "https", origin.host == routes.host, [0, 443].contains(origin.port),
              let value = message.body as? String else { return }
        if value.isEmpty { stop(); return }
        guard value.utf8.count == 7, value.first == "#", value.dropFirst().allSatisfy({ $0.isHexDigit }),
              let rgb = UInt32(value.dropFirst(), radix: 16) else { return }
        station = UIColor(red: CGFloat(rgb >> 16) / 255, green: CGFloat((rgb >> 8) & 255) / 255,
                          blue: CGFloat(rgb & 255) / 255, alpha: 1)
        refresh()
    }

    func stop() {
        station = nil
        isHidden = true
        for wave in waves { wave.removeAllAnimations() }
    }

    override func didMoveToWindow() {
        super.didMoveToWindow()
        let center = NotificationCenter.default
        for name in [UIScene.didActivateNotification, UIScene.willDeactivateNotification,
                     UIAccessibility.reduceMotionStatusDidChangeNotification] {
            center.removeObserver(self, name: name, object: nil)
        }
        guard let scene = window?.windowScene else { stop(); return }
        foreground = scene.activationState == .foregroundActive
        for name in [UIScene.didActivateNotification, UIScene.willDeactivateNotification] {
            center.addObserver(self, selector: #selector(changed(_:)), name: name, object: scene)
        }
        center.addObserver(self, selector: #selector(changed(_:)),
                           name: UIAccessibility.reduceMotionStatusDidChangeNotification, object: nil)
        refresh()
    }

    @objc private func changed(_ note: Notification) {
        if note.name == UIScene.didActivateNotification { foreground = true }
        if note.name == UIScene.willDeactivateNotification { foreground = false }
        refresh()
    }

    override func layoutSubviews() {
        super.layoutSubviews()
        refresh()
    }

    private func refresh() {
        guard let station, foreground, traitCollection.userInterfaceIdiom == .phone,
              let window, window.bounds.height > window.bounds.width,
              bounds.height >= 54, bounds.width >= 350 else {
            isHidden = true
            for wave in waves { wave.removeAllAnimations() }
            return
        }
        isHidden = false
        // Open arcs leave the system area untouched. Keep even the outer pulse
        // inside the middle of the display, away from the clock and indicators.
        let arcs = UIBezierPath()
        for side: CGFloat in [-1, 1] {
            let x = bounds.midX + side * 43
            let y = bounds.midY
            arcs.move(to: CGPoint(x: x + side * 10, y: y - 17))
            arcs.addCurve(to: CGPoint(x: x + side * 10, y: y + 17),
                          controlPoint1: CGPoint(x: x + side * 26, y: y - 10),
                          controlPoint2: CGPoint(x: x + side * 26, y: y + 10))
        }
        CATransaction.begin()
        CATransaction.setDisableActions(true)
        for (index, wave) in waves.enumerated() {
            wave.frame = bounds
            wave.path = arcs.cgPath
            wave.strokeColor = station.cgColor
            wave.shadowColor = station.cgColor
            if index == 0 { continue }
            if UIAccessibility.isReduceMotionEnabled { wave.removeAllAnimations(); continue }
            if wave.animation(forKey: "pulse") != nil { continue }
            let scale = CABasicAnimation(keyPath: "transform.scale")
            scale.fromValue = 1
            scale.toValue = 1.17
            let fade = CAKeyframeAnimation(keyPath: "opacity")
            fade.values = [0, 0.62, 0.25, 0]
            let pulse = CAAnimationGroup()
            pulse.duration = 2.4
            scale.duration = pulse.duration
            fade.duration = pulse.duration
            pulse.animations = [scale, fade]
            pulse.timeOffset = Double(index - 1) * pulse.duration / 2
            pulse.repeatCount = .infinity
            wave.add(pulse, forKey: "pulse")
        }
        CATransaction.commit()
    }
}
