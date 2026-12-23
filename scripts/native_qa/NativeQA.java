package app.orysa.mobile;

import android.webkit.WebView;
import java.io.File;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;

// Only compiled into the temporary QA application. No JavascriptInterface.
final class NativeQA {
    private static final String PROBE = "__PROBE__";
    private static String previous = "";

    static String entry(File data) {
        try {
            return new String(Files.readAllBytes(new File(data, "native-entry").toPath()),
                    StandardCharsets.UTF_8);
        } catch (IOException error) {
            throw new IllegalStateException("Missing local QA entry", error);
        }
    }

    static void begin(WebView web) {
        web.evaluateJavascript(PROBE, ignored -> poll(web));
    }

    private static void record(WebView web, String label) {
        try {
            Files.write(new File(web.getContext().getFilesDir(), "native-status").toPath(),
                    label.getBytes(StandardCharsets.UTF_8));
        } catch (IOException error) {
            throw new IllegalStateException("Cannot save local QA status", error);
        }
    }

    private static void poll(WebView web) {
        web.postDelayed(() -> web.evaluateJavascript("window.__orysaQA", value -> {
            if (value != null && value.matches("\"[a-z0-9:]+\"") && !value.equals(previous)) {
                previous = value;
                String label = value.substring(1, value.length() - 1);
                if (label.startsWith("ok:")) {
                    // DOM completion can precede the next composited WebView frame.
                    web.postVisualStateCallback(1, new WebView.VisualStateCallback() {
                        @Override public void onComplete(long id) {
                            web.postOnAnimation(() -> web.postOnAnimation(() -> record(web, label)));
                        }
                    });
                    web.invalidate();
                    return;
                }
                record(web, label);
                if (label.startsWith("fail:")) return;
            }
            poll(web);
        }), 250);
    }
}
