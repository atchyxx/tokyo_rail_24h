// アプリのアイコンを描く   swift icon.swift <出力png> [full]
import Cocoa
let r = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: 1024, pixelsHigh: 1024, bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: r)
func c(_ h: Int) -> NSColor { NSColor(red: CGFloat(h >> 16 & 255) / 255, green: CGFloat(h >> 8 & 255) / 255, blue: CGFloat(h & 255) / 255, alpha: 1) }
let full = CommandLine.arguments.count > 2   // 余白と角丸のない版（スマホ用）
if full { let t = NSAffineTransform(); t.scale(by: 1024.0 / 824); t.translateX(by: -100, yBy: -100); t.concat() }
let box = full ? NSBezierPath(rect: NSRect(x: 100, y: 100, width: 824, height: 824)) : NSBezierPath(roundedRect: NSRect(x: 100, y: 100, width: 824, height: 824), xRadius: 185, yRadius: 185)
NSGradient(starting: c(0x21476B), ending: c(0x070D1E))!.draw(in: box, angle: -90); box.addClip()
func line(_ p: [(Double, Double)], _ h: Int, _ w: CGFloat = 40) { let b = NSBezierPath(); b.move(to: NSPoint(x: p[0].0, y: p[0].1)); for i in stride(from: 1, to: p.count, by: 3) { b.curve(to: NSPoint(x: p[i+2].0, y: p[i+2].1), controlPoint1: NSPoint(x: p[i].0, y: p[i].1), controlPoint2: NSPoint(x: p[i+1].0, y: p[i+1].1)) }; b.lineWidth = w; b.lineCapStyle = .round; c(h).setStroke(); b.stroke() }
line([(60, 330), (300, 330), (420, 640), (980, 700)], 0x009BBF)
line([(250, 60), (330, 420), (640, 420), (760, 980)], 0xFF9500)
line([(60, 560), (400, 520), (620, 560), (980, 400)], 0xF15A22)
let ring = NSBezierPath(roundedRect: NSRect(x: 322, y: 252, width: 380, height: 520), xRadius: 175, yRadius: 175); ring.lineWidth = 62; c(0x80C342).setStroke(); ring.stroke()
for (x, y) in [(322.0, 520.0), (702.0, 520.0), (512.0, 772.0), (512.0, 252.0)] { let d = NSBezierPath(ovalIn: NSRect(x: x - 48, y: y - 48, width: 96, height: 96)); NSColor.white.setFill(); d.fill(); d.lineWidth = 16; c(0x0B1830).setStroke(); d.stroke() }
try! r.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: CommandLine.arguments[1]))
