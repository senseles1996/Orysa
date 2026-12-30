import Foundation

struct Routes {
    let host: String

    private var smoke: Bool {
        #if DEBUG && targetEnvironment(simulator)
        return ProcessInfo.processInfo.environment["ORYSA_CHECK_LOGIN"] == "1"
        #else
        return false
        #endif
    }

    func launch(_ shortcut: String?) -> URL {
        var url = URLComponents()
        url.scheme = smoke ? "http" : "https"
        url.host = smoke ? "localhost" : host
        if smoke { url.port = 18761 }
        switch shortcut {
        case "messages", "studio", "me", "search": url.path = "/" + (shortcut ?? "")
        default: url.path = "/"
        }
        return url.url!
    }

    func trusted(_ url: URL?) -> Bool {
        guard let url else { return false }
        if smoke {
            return url.scheme == "http" && url.host == "localhost" && url.port == 18761 &&
                url.user == nil && url.password == nil
        }
        return url.scheme?.lowercased() == "https" && url.host?.lowercased() == host &&
            url.user == nil && url.password == nil && (url.port ?? 443) == 443
    }
}
