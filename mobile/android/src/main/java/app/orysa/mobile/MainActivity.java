package app.orysa.mobile;

import android.Manifest;
import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.ClipData;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.graphics.Bitmap;
import android.graphics.Color;
import android.graphics.Insets;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.view.Gravity;
import android.view.View;
import android.view.WindowInsets;
import android.webkit.*;
import android.widget.*;
import java.util.ArrayList;
import java.util.LinkedHashSet;
import java.util.Set;

public final class MainActivity extends Activity {
    private static final int MEDIA = 10, PICK = 11;
    private static final int INK = 0xff12101a;
    private Routes routes;
    private WebView web;
    private ProgressBar progress;
    private LinearLayout recovery;
    private String retryUrl;
    private PermissionRequest pending;
    private ValueCallback<Uri[]> chooser;
    private boolean failed, inCall;
    private int navigationId, attempts;
    private WebMessagePort callPort;

    private void setCall(boolean active) {
        if (active == inCall) return;
        Intent service = new Intent(this, CallService.class);
        if (!active) {
            inCall = false;
            stopService(service);
        } else if (routes.trusted(web.getUrl()) &&
                checkSelfPermission(Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED) {
            try {
                startForegroundService(service);
                inCall = true;
            } catch (RuntimeException unavailable) {
                // Android may reject a start after the activity has left the foreground.
                inCall = false;
            }
        }
    }

    private void detachCall() {
        if (callPort != null) callPort.close();
        callPort = null;
        setCall(false);
    }

    private void attachCall() {
        if (callPort != null || !routes.trusted(web.getUrl())) return;
        WebMessagePort[] pair = web.createWebMessageChannel();
        callPort = pair[0];
        callPort.setWebMessageCallback(new WebMessagePort.WebMessageCallback() {
            @Override public void onMessage(WebMessagePort port, WebMessage message) {
                if (port == callPort) setCall("connected".equals(message.getData()));
            }
        });
        web.postWebMessage(new WebMessage("orysa-call-state", new WebMessagePort[]{pair[1]}),
                Uri.parse(routes.origin));
    }

    @Override protected void onCreate(Bundle saved) {
        super.onCreate(saved);
        routes = new Routes(getString(R.string.orysa_host), "smoke".equals(BuildConfig.BUILD_TYPE));
        FrameLayout root = new FrameLayout(this);
        root.setBackgroundColor(INK);
        if (Build.VERSION.SDK_INT >= 30) {
            getWindow().setDecorFitsSystemWindows(false);
            root.setOnApplyWindowInsetsListener((v, insets) -> {
                Insets pad = insets.getInsets(WindowInsets.Type.systemBars() |
                    WindowInsets.Type.displayCutout() | WindowInsets.Type.ime());
                v.setPadding(pad.left, pad.top, pad.right, pad.bottom);
                return WindowInsets.CONSUMED;
            });
        }
        web = new WebView(this);
        web.setBackgroundColor(INK);
        WebSettings settings = web.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setAllowFileAccess(false);
        settings.setAllowContentAccess(false);
        settings.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        settings.setMediaPlaybackRequiresUserGesture(false);
        settings.setGeolocationEnabled(false);
        settings.setUserAgentString(settings.getUserAgentString() + " OrysaAndroid/1");
        CookieManager.getInstance().setAcceptThirdPartyCookies(web, false);
        web.setWebViewClient(new Navigation());
        web.setWebChromeClient(new Media());
        root.addView(web);

        progress = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
        root.addView(progress, new FrameLayout.LayoutParams(-1, dp(3), Gravity.TOP));
        recovery = new LinearLayout(this);
        recovery.setOrientation(LinearLayout.VERTICAL);
        recovery.setGravity(Gravity.CENTER);
        recovery.setBackgroundColor(INK);
        ImageView logo = new ImageView(this);
        logo.setImageResource(R.drawable.orysa);
        recovery.addView(logo, dp(92), dp(92));
        TextView message = new TextView(this);
        message.setText("Не вдалося відкрити Orysa");
        message.setTextColor(Color.WHITE);
        message.setTextSize(18);
        message.setPadding(0, dp(18), 0, dp(18));
        recovery.addView(message);
        Button retry = new Button(this);
        retry.setText("Спробувати ще");
        retry.setAllCaps(false);
        retry.setOnClickListener(v -> load(retryUrl));
        recovery.addView(retry);
        recovery.setVisibility(View.GONE);
        root.addView(recovery, new FrameLayout.LayoutParams(-1, -1));
        setContentView(root);
        if (Build.VERSION.SDK_INT >= 33) {
            getOnBackInvokedDispatcher().registerOnBackInvokedCallback(
                android.window.OnBackInvokedDispatcher.PRIORITY_DEFAULT, this::back);
        }
        load(routes.origin + routes.launch(getIntent().getAction()));
    }

    private int dp(int value) { return Math.round(getResources().getDisplayMetrics().density * value); }

    @Override protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        String path = routes.launch(intent.getAction());
        if (!inCall && !path.equals("/")) load(routes.origin + path);
    }

    private void load(String url) {
        if (!routes.trusted(url)) return;
        retryUrl = url;
        failed = false;
        recovery.setVisibility(View.GONE);
        web.loadUrl(url);
    }

    private void cancelMedia() {
        if (pending != null) { pending.deny(); pending = null; }
        if (chooser != null) { chooser.onReceiveValue(null); chooser = null; }
    }

    private final class Navigation extends WebViewClient {
        @Override public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
            Uri uri = request.getUrl();
            if (!request.isForMainFrame()) return !"https".equals(uri.getScheme());
            if (routes.trusted(uri.toString())) return false;
            if (request.hasGesture() && "https".equals(uri.getScheme()) && uri.getHost() != null
                    && uri.getUserInfo() == null) {
                try {
                    startActivity(new Intent(Intent.ACTION_VIEW, uri).addCategory(Intent.CATEGORY_BROWSABLE));
                } catch (ActivityNotFoundException unavailable) {
                    Toast.makeText(MainActivity.this, "Немає браузера для посилання", Toast.LENGTH_SHORT).show();
                }
            }
            return true;
        }

        @Override public void onPageStarted(WebView view, String url, Bitmap icon) {
            navigationId++;
            cancelMedia();
            detachCall();
            failed = false;
            recovery.setVisibility(View.GONE);
            progress.setVisibility(View.VISIBLE);
        }

        @Override public void onPageFinished(WebView view, String url) {
            progress.setVisibility(View.GONE);
            if (!failed && routes.trusted(url)) {
                attempts = 0;
                retryUrl = url;
                attachCall();
                if ("smoke".equals(BuildConfig.BUILD_TYPE) && (routes.origin + "/login").equals(url)) {
                    // CI runs on a clean emulator. Never read the input value.
                    view.evaluateJavascript(
                        "(() => {const p = document.querySelector('form[action=\"/login\"] input[type=password]');" +
                        "return location.pathname === '/login' && !!p && getComputedStyle(p).visibility === 'visible' && " +
                        "p.getBoundingClientRect().width > 0 && p.getBoundingClientRect().height > 0;})()",
                        result -> {
                            if ("true".equals(result) && url.equals(view.getUrl())) {
                                android.util.Log.i("OrysaSmoke", "login-form-visible");
                            }
                        });
                }
            }
            CookieManager.getInstance().flush();
        }

        @Override public void onReceivedError(WebView view, WebResourceRequest req, WebResourceError error) {
            if (!req.isForMainFrame()) return;
            recover(req);
            int code = error.getErrorCode();
            if (code == ERROR_HOST_LOOKUP || code == ERROR_CONNECT || code == ERROR_TIMEOUT ||
                    code == ERROR_IO) retryEntry(req);
        }

        @Override public void onReceivedHttpError(WebView view, WebResourceRequest req, WebResourceResponse res) {
            if (req.isForMainFrame() && res.getStatusCode() >= 500) recover(req);
        }

        private void retryEntry(WebResourceRequest req) {
            String url = req.getUrl().toString();
            String path = req.getUrl().getPath();
            if (!"GET".equals(req.getMethod()) || !routes.trusted(url) || attempts >= 3 ||
                    !("/".equals(path) || "/messages".equals(path) || "/login".equals(path))) return;
            int page = navigationId;
            web.postDelayed(() -> {
                if (failed && page == navigationId && url.equals(retryUrl) && !isFinishing()
                        && !isDestroyed() && hasWindowFocus()) load(url);
            }, 1500L << attempts++);
        }

        private void recover(WebResourceRequest req) {
            // Never replay a purchase, message or other write.
            failed = true;
            String url = req.getUrl().toString();
            if ("GET".equals(req.getMethod()) && routes.trusted(url)) retryUrl = url;
            recovery.setVisibility(View.VISIBLE);
            progress.setVisibility(View.GONE);
        }
    }

    private boolean onSite() {
        return !failed && !isFinishing() && !isDestroyed() && routes.trusted(web.getUrl());
    }

    private static String permission(String resource) {
        if (PermissionRequest.RESOURCE_AUDIO_CAPTURE.equals(resource)) return Manifest.permission.RECORD_AUDIO;
        if (PermissionRequest.RESOURCE_VIDEO_CAPTURE.equals(resource)) return Manifest.permission.CAMERA;
        return null;
    }

    private final class Media extends WebChromeClient {
        @Override public void onProgressChanged(WebView view, int value) {
            progress.setProgress(value);
        }

        @Override public void onPermissionRequest(PermissionRequest request) {
            if (!onSite() || pending != null || !routes.trusted(request.getOrigin().toString())) {
                request.deny();
                return;
            }
            Set<String> needed = new LinkedHashSet<>();
            for (String resource : request.getResources()) {
                String p = permission(resource);
                if (p == null) { request.deny(); return; }
                if (checkSelfPermission(p) != PackageManager.PERMISSION_GRANTED) needed.add(p);
            }
            pending = request;
            if (needed.isEmpty()) resolvePermissions();
            else requestPermissions(needed.toArray(new String[0]), MEDIA);
        }

        @Override public void onPermissionRequestCanceled(PermissionRequest request) {
            if (request == pending) pending = null;
        }

        @Override public boolean onShowFileChooser(WebView view, ValueCallback<Uri[]> callback, FileChooserParams params) {
            if (!onSite() || chooser != null || (params.getMode() != FileChooserParams.MODE_OPEN
                    && params.getMode() != FileChooserParams.MODE_OPEN_MULTIPLE)) return false;
            Intent pick = new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE)
                .setType("*/*").putExtra(Intent.EXTRA_ALLOW_MULTIPLE, params.getMode() == FileChooserParams.MODE_OPEN_MULTIPLE);
            ArrayList<String> types = new ArrayList<>();
            for (String accepted : params.getAcceptTypes()) {
                if (accepted != null && accepted.contains("/") && !accepted.contains(",")) types.add(accepted);
            }
            if (!types.isEmpty()) pick.putExtra(Intent.EXTRA_MIME_TYPES, types.toArray(new String[0]));
            try {
                chooser = callback;
                startActivityForResult(pick, PICK);
                return true;
            } catch (ActivityNotFoundException absent) {
                chooser = null;
                return false;
            }
        }
    }

    private void resolvePermissions() {
        PermissionRequest request = pending;
        pending = null;
        if (request == null) return;
        if (!onSite()) { request.deny(); return; }
        for (String resource : request.getResources()) {
            String p = permission(resource);
            if (p == null || checkSelfPermission(p) != PackageManager.PERMISSION_GRANTED) {
                request.deny();
                return;
            }
        }
        request.grant(request.getResources());
    }

    @Override public void onRequestPermissionsResult(int code, String[] permissions, int[] results) {
        super.onRequestPermissionsResult(code, permissions, results);
        if (code == MEDIA) resolvePermissions();
    }

    @Override protected void onActivityResult(int code, int result, Intent data) {
        super.onActivityResult(code, result, data);
        if (code != PICK || chooser == null) return;
        ValueCallback<Uri[]> callback = chooser;
        chooser = null;
        Set<Uri> files = new LinkedHashSet<>();
        if (onSite() && result == RESULT_OK && data != null) {
            ClipData clip = data.getClipData();
            if (clip != null) {
                for (int i = 0; i < Math.min(clip.getItemCount(), 20); i++) files.add(clip.getItemAt(i).getUri());
            } else files.add(data.getData());
            files.removeIf(uri -> uri == null || !"content".equals(uri.getScheme()) ||
                checkUriPermission(uri, android.os.Process.myPid(), android.os.Process.myUid(),
                    Intent.FLAG_GRANT_READ_URI_PERMISSION) != PackageManager.PERMISSION_GRANTED);
        }
        callback.onReceiveValue(files.isEmpty() ? null : files.toArray(new Uri[0]));
    }

    @Override public void onBackPressed() { back(); }

    private void back() {
        if (!onSite()) { navigateBack(); return; }
        web.evaluateJavascript("(() => {const d = document.querySelector('dialog:modal');" +
            "if(!d)return false; if(d.requestClose)d.requestClose();" +
            "else if(d.dispatchEvent(new Event('cancel',{cancelable:true})))d.close();return true})()",
            value -> { if (!isDestroyed() && !"true".equals(value)) navigateBack(); });
    }

    private void navigateBack() {
        if (web.canGoBack()) web.goBack();
        else moveTaskToBack(true);
    }

    @Override protected void onPause() {
        if (!inCall) web.onPause();
        CookieManager.getInstance().flush();
        super.onPause();
    }
    @Override protected void onResume() {
        super.onResume();
        web.onResume();
        if (routes.trusted(web.getUrl()) && inCall)
            web.evaluateJavascript("window.dispatchEvent(new Event('orysa:native-resume'))", null);
    }
    @Override protected void onDestroy() {
        detachCall();
        cancelMedia();
        ((android.view.ViewGroup) web.getParent()).removeView(web);
        web.destroy();
        super.onDestroy();
    }
}
