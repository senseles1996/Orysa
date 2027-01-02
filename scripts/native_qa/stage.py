"""Create a disposable app copy. Fail on unexpected source changes instead of falling back."""
import json
from pathlib import Path
import shutil

HERE = Path(__file__).resolve().parent
BUNDLE = "app.orysa.mobile.qa"


def edit(path, *pairs):
    text = path.read_text(encoding="utf-8")
    for old, new in pairs:
        if text.count(old) != 1:
            raise ValueError(f"QA staging: unexpected {path.name}, review {old!r}")
        text = text.replace(old, new)
    path.write_text(text, encoding="utf-8")


def inject(path):
    shutil.copyfile(HERE / path.name, path)
    script = (HERE / "probe.js").read_text(encoding="utf-8")
    edit(path, ('"__PROBE__"', json.dumps(script, ensure_ascii=False)))


def android(project):
    edit(project / "build.gradle", ("applicationId 'app.orysa.mobile'", f"applicationId '{BUNDLE}'"))
    edit(project.parent / "prepare.py", ('"android:targetPackage": APP_ID',
                                        f'"android:targetPackage": "{BUNDLE}"'))
    src = project / "src/main"
    edit(src / "AndroidManifest.xml", ('android:label="Orysa"', 'android:label="Orysa QA"'),
         ('android:usesCleartextTraffic="false"', 'android:networkSecurityConfig="@xml/qa_network"'))
    config = src / "res/xml/qa_network.xml"
    config.parent.mkdir(parents=True, exist_ok=True)
    config.write_text("""<network-security-config>
    <base-config cleartextTrafficPermitted="false"/>
    <domain-config cleartextTrafficPermitted="true">
        <domain includeSubdomains="false">127.0.0.1</domain>
    </domain-config>
</network-security-config>
""", encoding="utf-8")
    java = src / "java/app/orysa/mobile"
    inject(java / "NativeQA.java")
    # The authority is assembled from the constant loopback IP and the numeric port.
    edit(java / "Routes.java", ('"https".equalsIgnoreCase(u.getScheme())', '"http".equals(u.getScheme())'),
         ("host.equalsIgnoreCase(u.getHost())", "host.equals(u.getRawAuthority())"),
         ("(u.getPort() == -1 || u.getPort() == 443)", "u.getPort() > 1023 && u.getPort() < 65536"))
    edit(java / "MainActivity.java",
         ("routes = new Routes(getString(R.string.orysa_host));",
          'String qaEntry = NativeQA.entry(getDataDir());\n'
          '        routes = new Routes(getString(R.string.orysa_host) + ":" + Uri.parse(qaEntry).getPort());'),
         ('load("https://" + routes.host + routes.launch(getIntent().getAction()));', 'load(qaEntry);'),
         ('Uri.parse("https://" + routes.host)', 'Uri.parse("http://" + routes.host)'),
         ('load("https://" + routes.host + path)', 'load("http://" + routes.host + path)'),
         ('if (!request.isForMainFrame()) return !"https".equals(uri.getScheme());',
          'if (!routes.trusted(uri.toString())) return true;'),
         ('                attachCall();',
          '                attachCall();\n'
          '                if ("/play".equals(Uri.parse(url).getPath())) NativeQA.begin(web);'))


def ios(project):
    edit(project / "project.yml", ("PRODUCT_BUNDLE_IDENTIFIER: app.orysa.mobile",
                                   f"PRODUCT_BUNDLE_IDENTIFIER: {BUNDLE}"))
    src = project / "Orysa"
    inject(src / "NativeQA.swift")
    edit(project.parent / "prepare.py", ('"CFBundleDisplayName": "Orysa"', '"CFBundleDisplayName": "Orysa QA"'),
         ('"OrysaHost": HOST,', '"OrysaHost": HOST,\n'
          '        "NSAppTransportSecurity": {"NSExceptionDomains": {HOST: {"NSExceptionAllowsInsecureHTTPLoads": True}}},'))
    edit(src / "Routes.swift", ("let host: String", "let host: String\n    let port: Int"),
         ('url.scheme = "https"', 'url.scheme = "http"\n        url.port = port'),
         ('== "https"', '== "http"'),
         ('(url.port ?? 443) == 443', 'url.port == port && (1024...65535).contains(port)'))
    edit(src / "Browser.swift",
         ('"OrysaHost") as! String)', '"OrysaHost") as! String, port: NativeQA.entry.port!)'),
         ('load(routes.launch(shortcut))', 'load(NativeQA.entry)'),
         ('guard let url = action.request.url else', 'guard let url = action.request.url, routes.trusted(url) else'),
         ('if navigation === activeNavigation { progress.isHidden = true }',
          'if navigation === activeNavigation { progress.isHidden = true }\n'
          '        if routes.trusted(webView.url), webView.url?.path == "/play" { NativeQA.begin(webView) }'))


def stage(root, tmp, target):
    """Use only source inputs. Never reuse signing, build or device state."""
    mobile = tmp / "mobile"
    mobile.mkdir()
    artwork = Path("assets-b64/static/icon-512.png.b64")
    (tmp / artwork.parent).mkdir(parents=True)
    shutil.copyfile(root / artwork, tmp / artwork)
    shutil.copyfile(root / "mobile/prepare.py", mobile / "prepare.py")
    edit(mobile / "prepare.py", ('HOST = "orysa-production.up.railway.app"', 'HOST = "127.0.0.1"'))
    project = mobile / target
    shutil.copytree(root / "mobile" / target, project,
                    ignore=shutil.ignore_patterns("build", ".gradle", "local.properties", "*.xcodeproj",
                                                  "*.xcworkspace", "*.keystore", "*.jks", ".idea"))
    {"android": android, "ios": ios}[target](project)
    return project
