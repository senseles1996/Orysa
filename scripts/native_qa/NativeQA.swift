import Foundation
import WebKit

// Included only in the disposable simulator target. No script message handler.
@MainActor enum NativeQA {
    static let probe = "__PROBE__"
    static let tmp = FileManager.default.temporaryDirectory
    static let entry: URL = {
        let text = try! String(contentsOf: tmp.appendingPathComponent("native-entry"), encoding: .utf8)
        return URL(string: text)!
    }()

    static func begin(_ web: WKWebView) {
        web.evaluateJavaScript(probe) { _, error in
            if error == nil { poll(web, "") }
            else { save("fail:hall:probe") }
        }
    }

    private static func save(_ label: String) {
        try? Data(label.utf8).write(to: tmp.appendingPathComponent("native-status"), options: .atomic)
    }

    private static func poll(_ web: WKWebView, _ previous: String) {
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.25) {
            web.evaluateJavaScript("window.__orysaQA") { value, _ in
                let label = value as? String ?? previous
                if label != previous { save(label) }
                if !label.hasPrefix("ok:") && !label.hasPrefix("fail:") { poll(web, label) }
            }
        }
    }
}
