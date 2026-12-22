import UIKit
import WebKit

/// In-app light in the top inset, below the system status items.
/// WebKit retains this handler. It owns no reference back to the web view or browser.
final class RadioGlow: UIView, WKScriptMessageHandler {
    private let routes: Routes
    private let waves = [CAGradientLayer(), CAGradientLayer(), CAGradientLayer()]
    private var foreground = false
    private var station: UIColor?

    init(routes: Routes) {
        self.routes = routes
        super.init(frame: .zero)
        isUserInteractionEnabled = false
        accessibilityElementsHidden = true
        clipsToBounds = true
        for (index, wave) in waves.enumerated() {
            wave.type = .radial
            wave.startPoint = CGPoint(x: 0.5, y: 0.5)
            wave.endPoint = CGPoint(x: 1, y: 1)
            wave.locations = [0, 0.48, 1]
            wave.opacity = index == 0 ? 0.55 : 0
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
        // The top inset belongs to our view. Keep status items readable
        // with a feathered falloff at both ends of the island.
        var hue: CGFloat = 0, saturation: CGFloat = 0, brightness: CGFloat = 0
        station.getHue(&hue, saturation: &saturation, brightness: &brightness, alpha: nil)
        let accent = UIColor(hue: (hue + 0.15).truncatingRemainder(dividingBy: 1),
                             saturation: 0.62, brightness: 1, alpha: 1)
        CATransaction.begin()
        CATransaction.setDisableActions(true)
        for (index, wave) in waves.enumerated() {
            let width = min(246, bounds.width * 0.65)
            wave.bounds = CGRect(x: 0, y: 0, width: width, height: bounds.height * 1.45)
            let offset: CGFloat = index == 0 ? 0 : (index == 1 ? -22 : 22)
            wave.position = CGPoint(x: bounds.midX + offset, y: bounds.midY + 3)
            let tint = index == 2 ? accent : station
            let next = [tint.cgColor, tint.withAlphaComponent(0.74).cgColor,
                        tint.withAlphaComponent(0).cgColor]
            if !UIAccessibility.isReduceMotionEnabled, let old = wave.presentation()?.colors {
                let blend = CABasicAnimation(keyPath: "colors")
                blend.fromValue = old
                blend.toValue = next
                blend.duration = 1.8
                wave.add(blend, forKey: "blend")
            }
            wave.colors = next
            if index == 0 { continue }
            if UIAccessibility.isReduceMotionEnabled { wave.removeAllAnimations(); continue }
            if wave.animation(forKey: "pulse") != nil { continue }
            let scale = CABasicAnimation(keyPath: "transform.scale")
            scale.fromValue = 0.62
            scale.toValue = 1.42
            let fade = CAKeyframeAnimation(keyPath: "opacity")
            fade.values = [0, 0.62, 0.25, 0]
            let pulse = CAAnimationGroup()
            pulse.duration = 6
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
