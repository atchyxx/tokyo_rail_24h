// index.html（Three.js版）を単体のMacアプリとして開く
import Cocoa
import WebKit
final class App: NSObject, NSApplicationDelegate, WKNavigationDelegate {
  var win: NSWindow!, web: WKWebView!
  func applicationDidFinishLaunching(_ n: Notification) {
    let name = "東京の電車24時間"
    let bar = NSMenu()
    func add(_ title: String, _ items: [NSMenuItem]) { let i = NSMenuItem(), m = NSMenu(title: title); items.forEach(m.addItem); i.submenu = m; bar.addItem(i) }
    add(name, [NSMenuItem(title: "\(name)について", action: #selector(NSApplication.orderFrontStandardAboutPanel(_:)), keyEquivalent: ""), .separator(),
      NSMenuItem(title: "\(name)を隠す", action: #selector(NSApplication.hide(_:)), keyEquivalent: "h"), NSMenuItem(title: "\(name)を終了", action: #selector(NSApplication.terminate(_:)), keyEquivalent: "q")])
    let full = NSMenuItem(title: "フルスクリーン", action: #selector(NSWindow.toggleFullScreen(_:)), keyEquivalent: "f"); full.keyEquivalentModifierMask = [.command, .control]
    add("ウインドウ", [full, NSMenuItem(title: "しまう", action: #selector(NSWindow.performMiniaturize(_:)), keyEquivalent: "m"), NSMenuItem(title: "閉じる", action: #selector(NSWindow.performClose(_:)), keyEquivalent: "w")])
    NSApp.mainMenu = bar
    win = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 1440, height: 860), styleMask: [.titled, .closable, .miniaturizable, .resizable], backing: .buffered, defer: false)
    win.title = "東京の電車・地下鉄 24時間"; win.minSize = NSSize(width: 480, height: 480); win.collectionBehavior = [.fullScreenPrimary]
    win.backgroundColor = NSColor(red: 0.02, green: 0.035, blue: 0.08, alpha: 1); win.appearance = NSAppearance(named: .darkAqua)
    web = WKWebView(frame: win.contentView!.bounds, configuration: WKWebViewConfiguration()); web.navigationDelegate = self
    web.autoresizingMask = [.width, .height]; web.underPageBackgroundColor = win.backgroundColor
    win.contentView!.addSubview(web); win.center(); win.setFrameAutosaveName("main"); win.makeKeyAndOrderFront(nil); win.makeFirstResponder(web); NSApp.activate(ignoringOtherApps: true)
    let url = Bundle.main.url(forResource: "index", withExtension: "html")!
    web.loadFileURL(url, allowingReadAccessTo: url.deletingLastPathComponent())
    #if TEST
    DispatchQueue.main.asyncAfter(deadline: .now() + 8) { self.probe { DispatchQueue.main.asyncAfter(deadline: .now() + 3) { self.probe {
      self.web.takeSnapshot(with: nil) { im, _ in
        if let t = im?.tiffRepresentation, let r = NSBitmapImageRep(data: t) { try? r.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: CommandLine.arguments[1])) }
        NSApp.terminate(nil) } } } } }
    #endif
  }
  #if TEST
  func probe(_ done: @escaping () -> Void) {
    web.evaluateJavaScript("JSON.stringify({ready:!!window.ready,T:window.app&&app.T,total:window.app&&app.total,w:innerWidth,h:innerHeight})") { r, e in print("CHK", r ?? "-", e.map { "\($0)" } ?? "", self.web.window!.occlusionState.contains(.visible)); fflush(stdout); done() }
  }
  #endif
  func applicationShouldTerminateAfterLastWindowClosed(_ a: NSApplication) -> Bool { true }
}
let app = NSApplication.shared, delegate = App()
app.setActivationPolicy(.regular); app.delegate = delegate; app.run()
