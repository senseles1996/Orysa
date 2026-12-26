import Foundation

struct Routes {
    let host: String

    func launch(_ shortcut: String?) -> URL {
        var url = URLComponents()
        url.scheme = "https"
        url.host = host
        switch shortcut {
        case "messages", "studio", "me", "search": url.path = "/" + (shortcut ?? "")
        default: url.path = "/"
        }
        return url.url!
    }

    func trusted(_ url: URL?) -> Bool {
        guard let url else { return false }
        return url.scheme?.lowercased() == "https" && url.host?.lowercased() == host &&
            url.user == nil && url.password == nil && (url.port ?? 443) == 443
    }
}
