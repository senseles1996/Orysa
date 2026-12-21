package app.orysa.mobile;

public class RouteChecks {
    public static void main(String[] args) {
        Routes routes = new Routes("example.test");
        assert routes.trusted("https://example.test/messages");
        assert routes.trusted("https://example.test:443/");
        assert !routes.trusted(null);
        for (String bad : new String[]{"http://example.test/", "https://example.test.bad/",
                 "https://example.test@bad/", "https://other@example.test/", "https://example.test:8080/",
                 "javascript:alert(1)", "file:///data", "intent://example.test/"}) assert !routes.trusted(bad);
        assert routes.launch("https://other/").equals("/");
        for (String path : new String[]{"messages", "studio", "me", "search"})
            assert routes.launch("app.orysa.mobile."+path).equals("/"+path);
    }
}
