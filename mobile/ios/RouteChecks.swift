import Foundation

@main
struct RouteChecks {
    static func main() {
        let routes = Routes(host: "example.test")
        precondition(routes.trusted(URL(string: "https://example.test/messages")))
        precondition(routes.trusted(URL(string: "https://example.test:443/")))
        for bad in ["http://localhost:18761/messages", "http://example.test/", "https://example.test.bad/", "https://example.test@bad/",
                    "https://other@example.test/", "https://example.test:8080/", "javascript:alert(1)",
                    "file:///data", "intent://example.test/"] {
            precondition(!routes.trusted(URL(string: bad)))
        }
        precondition(routes.launch("https://other/").path == "/")
        for path in ["messages", "studio", "me", "search"] {
            precondition(routes.launch(path).path == "/" + path)
        }
    }
}
