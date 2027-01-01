import AVFoundation
import UIKit
import WebKit

private final class CallBridge: NSObject, WKScriptMessageHandler {
    weak var browser: Browser?
    init(_ browser: Browser) { self.browser = browser; super.init() }
    func userContentController(_ userContentController: WKUserContentController, didReceive message: WKScriptMessage) {
        browser?.callState(message)
    }
}

final class Browser: UIViewController, WKNavigationDelegate, WKUIDelegate {
    private let routes = Routes(host: Bundle.main.object(forInfoDictionaryKey: "OrysaHost") as! String)
    private let ink = UIColor(red: 0.071, green: 0.063, blue: 0.102, alpha: 1)
    private let launchMark = UIImageView(image: UIImage(named: "LaunchMark"))
    private let progress = UIProgressView(progressViewStyle: .bar)
    private lazy var radioGlow = RadioGlow(routes: routes)
    private let recovery = UIStackView()
    private var web: WKWebView!
    private var retryURL: URL?
    private var progressObserver: NSKeyValueObservation?
    private var activeNavigation: WKNavigation?
    private var callActive = false
    private var audioConfigured = false
    private var interruptionObserver: NSObjectProtocol?
    private var resumeObserver: NSObjectProtocol?

    fileprivate func callState(_ message: WKScriptMessage) {
        guard message.frameInfo.isMainFrame, routes.trusted(web.url),
              web.url?.path.hasPrefix("/calls/") == true,
              message.frameInfo.securityOrigin.host == routes.host,
              message.frameInfo.securityOrigin.protocol == "https",
              [0, 443].contains(message.frameInfo.securityOrigin.port),
              let state = message.body as? String else { return }
        if state == "ended" { releaseCall() }
        else if state == "connected", !callActive,
                AVCaptureDevice.authorizationStatus(for: .audio) == .authorized {
            callActive = true
            let audio = AVAudioSession.sharedInstance()
            do {
                try audio.setCategory(.playAndRecord, mode: .voiceChat, options: [.allowBluetooth])
                try audio.setActive(true)
                audioConfigured = true
            } catch { /* WebKit can still own the active media session. */ }
        }
    }

    private func releaseCall() {
        callActive = false
        if audioConfigured {
            audioConfigured = false
            try? AVAudioSession.sharedInstance().setActive(false, options: .notifyOthersOnDeactivation)
        }
    }

    private func resumeCall() {
        guard callActive, routes.trusted(web.url) else { return }
        web.evaluateJavaScript("window.dispatchEvent(new Event('orysa:native-resume'))")
    }

    deinit {
        if let resumeObserver { NotificationCenter.default.removeObserver(resumeObserver) }
        if let interruptionObserver { NotificationCenter.default.removeObserver(interruptionObserver) }
    }

    override var preferredStatusBarStyle: UIStatusBarStyle { .lightContent }

    override func viewDidLoad() {
        super.viewDidLoad()
        view.backgroundColor = UIColor(named: "LaunchInk") ?? ink
        // Behind the very first page only. A form can paint and accept input
        // even while WebKit is waiting for slow subresources.
        launchMark.isAccessibilityElement = false
        launchMark.isUserInteractionEnabled = false
        launchMark.contentMode = .center
        let config = WKWebViewConfiguration()
        config.applicationNameForUserAgent = "OrysaIOS/1"
        config.allowsInlineMediaPlayback = true
        config.mediaTypesRequiringUserActionForPlayback = []
        config.userContentController.add(radioGlow, name: "orysaRadio")
        config.userContentController.add(CallBridge(self), name: "orysaCall")
        resumeObserver = NotificationCenter.default.addObserver(forName: UIApplication.didBecomeActiveNotification,
            object: nil, queue: .main) { [weak self] _ in self?.resumeCall() }
        interruptionObserver = NotificationCenter.default.addObserver(forName: AVAudioSession.interruptionNotification,
            object: nil, queue: .main) { [weak self] note in
            guard let self, self.callActive, self.routes.trusted(self.web.url),
                  let raw = note.userInfo?[AVAudioSessionInterruptionTypeKey] as? UInt,
                  let type = AVAudioSession.InterruptionType(rawValue: raw) else { return }
            if type == .ended, self.audioConfigured,
               let options = note.userInfo?[AVAudioSessionInterruptionOptionKey] as? UInt,
               AVAudioSession.InterruptionOptions(rawValue: options).contains(.shouldResume) {
                try? AVAudioSession.sharedInstance().setActive(true)
            }
            let interrupted = type == .began ? "true" : "false"
            self.web.evaluateJavaScript("window.dispatchEvent(new CustomEvent('orysa:native-interruption',{detail:\(interrupted)}))")
        }
        web = WKWebView(frame: .zero, configuration: config)
        web.navigationDelegate = self
        web.uiDelegate = self
        web.isOpaque = false
        web.backgroundColor = .clear
        web.scrollView.backgroundColor = .clear
        web.scrollView.contentInsetAdjustmentBehavior = .never
        web.allowsBackForwardNavigationGestures = true
        progress.progressTintColor = UIColor(red: 0.78, green: 0.64, blue: 1, alpha: 1)
        progress.accessibilityLabel = "Завантаження Orysa"
        progress.trackTintColor = .clear
        progress.isHidden = true
        progressObserver = web.observe(\.estimatedProgress, options: [.new]) { [weak self] web, _ in
            self?.progress.progress = Float(web.estimatedProgress)
        }
        let symbol = UIImageView(image: UIImage(systemName: "wifi.exclamationmark"))
        symbol.contentMode = .center
        symbol.preferredSymbolConfiguration = UIImage.SymbolConfiguration(pointSize: 36, weight: .medium)
        symbol.tintColor = progress.progressTintColor
        let title = UILabel()
        title.text = "Не вдалося відкрити Orysa"
        title.font = .preferredFont(forTextStyle: .headline)
        title.adjustsFontForContentSizeCategory = true
        title.textAlignment = .center
        title.numberOfLines = 0
        title.textColor = .white
        var style = UIButton.Configuration.filled()
        style.title = "Спробувати ще"
        style.cornerStyle = .capsule
        style.buttonSize = .large
        style.baseForegroundColor = ink
        style.baseBackgroundColor = progress.progressTintColor
        let retry = UIButton(configuration: style, primaryAction: UIAction { [weak self] _ in
            guard let self else { return }
            self.load(self.retryURL ?? self.routes.launch(nil))
        })
        recovery.axis = .vertical
        recovery.alignment = .center
        recovery.spacing = 20
        recovery.isHidden = true
        for item: UIView in [symbol, title, retry] { recovery.addArrangedSubview(item) }
        for item: UIView in [launchMark, web, progress, recovery, radioGlow] {
            item.translatesAutoresizingMaskIntoConstraints = false
            view.addSubview(item)
        }
        let safe = view.safeAreaLayoutGuide
        NSLayoutConstraint.activate([
            launchMark.centerXAnchor.constraint(equalTo: view.centerXAnchor),
            launchMark.centerYAnchor.constraint(equalTo: view.centerYAnchor),
            radioGlow.leadingAnchor.constraint(equalTo: safe.leadingAnchor),
            radioGlow.trailingAnchor.constraint(equalTo: safe.trailingAnchor),
            radioGlow.topAnchor.constraint(equalTo: view.topAnchor),
            radioGlow.bottomAnchor.constraint(equalTo: safe.topAnchor),
            web.leadingAnchor.constraint(equalTo: safe.leadingAnchor),
            web.trailingAnchor.constraint(equalTo: safe.trailingAnchor),
            web.topAnchor.constraint(equalTo: safe.topAnchor),
            web.bottomAnchor.constraint(equalTo: safe.bottomAnchor),
            progress.leadingAnchor.constraint(equalTo: web.leadingAnchor),
            progress.trailingAnchor.constraint(equalTo: web.trailingAnchor),
            progress.topAnchor.constraint(equalTo: web.topAnchor),
            recovery.centerYAnchor.constraint(equalTo: safe.centerYAnchor),
            recovery.leadingAnchor.constraint(equalTo: safe.leadingAnchor, constant: 20),
            recovery.trailingAnchor.constraint(equalTo: safe.trailingAnchor, constant: -20)
        ])
    }

    func open(shortcut: String?) {
        loadViewIfNeeded()
        if callActive { resumeCall(); return }
        #if DEBUG && targetEnvironment(simulator)
        if ProcessInfo.processInfo.environment["ORYSA_CHECK_LOGIN"] == "1" {
            load(routes.launch("messages"))
            return
        }
        #endif
        load(routes.launch(shortcut))
    }

    private func load(_ url: URL) {
        guard routes.trusted(url) else { return }
        retryURL = url
        activeNavigation = web.load(URLRequest(url: url))
    }

    func webView(_ webView: WKWebView, decidePolicyFor action: WKNavigationAction,
                 decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        guard let url = action.request.url else { decisionHandler(.cancel); return }
        if action.targetFrame?.isMainFrame == false {
            // Media embeds run as subframes without access to the app's permissions.
            decisionHandler(url.scheme == "https" || url.absoluteString == "about:blank" ? .allow : .cancel)
        } else if routes.trusted(url) {
            if action.request.httpMethod == "GET" { retryURL = url }
            if action.targetFrame == nil {
                decisionHandler(.cancel)
                activeNavigation = webView.load(action.request)
            } else {
                decisionHandler(.allow)
            }
        } else {
            decisionHandler(.cancel)
            if action.navigationType == .linkActivated && url.scheme == "https" &&
                url.host != nil && url.user == nil && url.password == nil {
                UIApplication.shared.open(url)
            }
        }
    }

    func webView(_ webView: WKWebView, didStartProvisionalNavigation navigation: WKNavigation!) {
        radioGlow.stop()
        releaseCall()
        activeNavigation = navigation
        webView.isHidden = false
        recovery.isHidden = true
        progress.isHidden = false
    }

    private func endLaunch() {
        guard launchMark.superview != nil else { return }
        launchMark.removeFromSuperview()
        view.backgroundColor = ink
        web.backgroundColor = ink
        web.scrollView.backgroundColor = ink
    }

    func webView(_ webView: WKWebView, didFinish navigation: WKNavigation!) {
        guard navigation === activeNavigation else { return }
        endLaunch()
        progress.isHidden = true
        #if DEBUG && targetEnvironment(simulator)
        if ProcessInfo.processInfo.environment["ORYSA_CHECK_LOGIN"] == "1",
           launchMark.image != nil, UIColor(named: "LaunchInk") != nil,
           launchMark.superview == nil, !webView.isHidden, recovery.isHidden,
           routes.trusted(webView.url), webView.url?.path == "/login" {
            webView.evaluateJavaScript("!!document.querySelector('input[type=password]')") { result, _ in
                if result as? Bool == true {
                    let marker = FileManager.default.temporaryDirectory.appendingPathComponent("login-ok")
                    try? Data("ok".utf8).write(to: marker)
                }
            }
        }
        #endif
    }

    func webView(_ webView: WKWebView, decidePolicyFor navigationResponse: WKNavigationResponse,
                 decisionHandler: @escaping (WKNavigationResponsePolicy) -> Void) {
        guard navigationResponse.isForMainFrame,
              let response = navigationResponse.response as? HTTPURLResponse,
              routes.trusted(response.url), response.statusCode >= 500 else {
            decisionHandler(.allow)
            return
        }
        decisionHandler(.cancel)
        recover(activeNavigation, URLError(.badServerResponse))
    }

    private func recover(_ navigation: WKNavigation?, _ error: Error) {
        guard navigation === activeNavigation, (error as NSError).code != NSURLErrorCancelled else { return }
        endLaunch()
        radioGlow.stop()
        releaseCall()
        progress.isHidden = true
        web.isHidden = true
        recovery.isHidden = false
    }

    func webView(_ webView: WKWebView, didFailProvisionalNavigation navigation: WKNavigation!,
                 withError error: Error) { recover(navigation, error) }

    func webView(_ webView: WKWebView, didFail navigation: WKNavigation!,
                 withError error: Error) { recover(navigation, error) }

    func webViewWebContentProcessDidTerminate(_ webView: WKWebView) {
        recover(activeNavigation, URLError(.networkConnectionLost))
    }

    func webView(_ webView: WKWebView, requestMediaCapturePermissionFor origin: WKSecurityOrigin,
                 initiatedByFrame frame: WKFrameInfo, type: WKMediaCaptureType,
                 decisionHandler: @escaping (WKPermissionDecision) -> Void) {
        let allow = frame.isMainFrame && routes.trusted(webView.url) &&
            origin.protocol == "https" && origin.host == routes.host && [0, 443].contains(origin.port)
        guard allow else { decisionHandler(.deny); return }
        let devices: [AVMediaType]
        switch type {
        case .camera: devices = [.video]
        case .microphone: devices = [.audio]
        case .cameraAndMicrophone: devices = [.audio, .video]
        @unknown default: decisionHandler(.deny); return
        }
        // Keep the first WebKit prompt. Never override a system revocation.
        let authorized = devices.allSatisfy { AVCaptureDevice.authorizationStatus(for: $0) == .authorized }
        decisionHandler(authorized ? .grant : .prompt)
    }

    func webView(_ webView: WKWebView, runJavaScriptConfirmPanelWithMessage message: String,
                 initiatedByFrame frame: WKFrameInfo, completionHandler: @escaping (Bool) -> Void) {
        guard frame.isMainFrame, routes.trusted(webView.url), presentedViewController == nil else {
            completionHandler(false)
            return
        }
        let sheet = UIAlertController(title: "Orysa", message: message, preferredStyle: .alert)
        sheet.addAction(UIAlertAction(title: "Скасувати", style: .cancel) { _ in completionHandler(false) })
        sheet.addAction(UIAlertAction(title: "Підтвердити", style: .default) { _ in completionHandler(true) })
        present(sheet, animated: true)
    }

    func webView(_ webView: WKWebView, runJavaScriptAlertPanelWithMessage message: String,
                 initiatedByFrame frame: WKFrameInfo, completionHandler: @escaping () -> Void) {
        guard frame.isMainFrame, routes.trusted(webView.url), presentedViewController == nil else {
            completionHandler()
            return
        }
        let alert = UIAlertController(title: "Orysa", message: message, preferredStyle: .alert)
        alert.addAction(UIAlertAction(title: "OK", style: .default) { _ in completionHandler() })
        present(alert, animated: true)
    }
}
