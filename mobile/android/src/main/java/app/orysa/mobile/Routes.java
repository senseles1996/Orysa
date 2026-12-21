package app.orysa.mobile;

import java.net.URI;

// No arbitrary URL is accepted from a launcher intent.
final class Routes {
    final String host;
    Routes(String host) { this.host = host; }

    String launch(String action) {
        if (action != null) {
            switch (action) {
                case "app.orysa.mobile.messages": return "/messages";
                case "app.orysa.mobile.studio": return "/studio";
                case "app.orysa.mobile.search": return "/search";
                case "app.orysa.mobile.me": return "/me";
            }
        }
        return "/";
    }

    boolean trusted(String url) {
        if (url == null) return false;
        try {
            URI u = URI.create(url);
            return "https".equalsIgnoreCase(u.getScheme()) && host.equalsIgnoreCase(u.getHost())
                && u.getRawUserInfo() == null && (u.getPort() == -1 || u.getPort() == 443);
        } catch (IllegalArgumentException invalid) {
            return false;
        }
    }
}
