// Draws the copy's icon around the logo of the Beeper it's made from: swift beeper-fork-icon.swift <app> <iconset folder>
import AppKit
import SwiftUI

// Everything is drawn on a 1024-point canvas, at each size in pixels.
let bounds = NSRect(x: 0, y: 0, width: 1024, height: 1024)

func draw(pixels: Int, _ body: () -> Void) -> NSBitmapImageRep {
    let bitmap = NSBitmapImageRep(
        bitmapDataPlanes: nil, pixelsWide: pixels, pixelsHigh: pixels, bitsPerSample: 8, samplesPerPixel: 4,
        hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0
    )!
    bitmap.size = bounds.size
    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: bitmap)
    NSGraphicsContext.current?.imageInterpolation = .high
    body()
    NSGraphicsContext.restoreGraphicsState()
    return bitmap
}

func point(_ center: NSPoint, _ radius: CGFloat, degrees: CGFloat) -> NSPoint {
    NSPoint(x: center.x + radius * cos(degrees * .pi / 180), y: center.y + radius * sin(degrees * .pi / 180))
}

func drawMoon(at center: NSPoint, radius: CGFloat) {
    let moon = NSBezierPath()
    moon.appendArc(withCenter: center, radius: radius, startAngle: 100, endAngle: 350)
    let start = point(center, radius, degrees: 350), end = point(center, radius, degrees: 100)
    moon.curve(
        to: end,
        controlPoint1: NSPoint(x: start.x - radius * 0.75, y: start.y - radius * 0.35),
        controlPoint2: NSPoint(x: end.x - radius * 0.55, y: end.y - radius * 0.85)
    )
    NSColor(red: 1, green: 0.85, blue: 0.42, alpha: 1).setFill()
    moon.fill()
}

func drawStar(at center: NSPoint, radius: CGFloat) {
    let star = NSBezierPath()
    star.move(to: point(center, radius, degrees: 90))
    for corner in 1..<8 {
        star.line(to: point(center, corner.isMultiple(of: 2) ? radius : radius * 0.36, degrees: 90 + CGFloat(corner) * 45))
    }
    NSColor(red: 1, green: 0.93, blue: 0.7, alpha: 1).setFill()
    star.fill()
}

/// A smile, or a closed eye.
func drawCurve(at center: NSPoint, width: CGFloat, depth: CGFloat, lineWidth: CGFloat) {
    let curve = NSBezierPath()
    curve.lineWidth = lineWidth
    curve.lineCapStyle = .round
    curve.move(to: NSPoint(x: center.x - width / 2, y: center.y))
    curve.curve(
        to: NSPoint(x: center.x + width / 2, y: center.y),
        controlPoint1: NSPoint(x: center.x - width / 4, y: center.y - depth),
        controlPoint2: NSPoint(x: center.x + width / 4, y: center.y - depth)
    )
    NSColor.white.setStroke()
    curve.stroke()
}

func drawIcon(logo: NSImage?, pixels: Int) {
    // Flat, because macOS adds the light edge and the shadow itself.
    let shape = RoundedRectangle(cornerRadius: 185, style: .continuous).path(in: CGRect(x: 100, y: 100, width: 824, height: 824))
    let night = NSGradient(
        starting: NSColor(red: 0.18, green: 0.06, blue: 0.45, alpha: 1),
        ending: NSColor(red: 0.36, green: 0.13, blue: 0.74, alpha: 1)
    )!
    night.draw(in: NSBezierPath(cgPath: shape.cgPath), angle: 90)
    logo?.draw(in: NSRect(x: 296, y: 257, width: 432, height: 542))

    // The details would only blur at the smallest sizes.
    guard pixels > 32 else { return drawMoon(at: NSPoint(x: 778, y: 776), radius: 84) }
    drawMoon(at: NSPoint(x: 778, y: 786), radius: 62)
    // Asleep in the speech bubble.
    for x: CGFloat in [452, 576] { drawCurve(at: NSPoint(x: x, y: 664), width: 54, depth: 30, lineWidth: 17) }
    guard pixels > 64 else { return }
    drawCurve(at: NSPoint(x: 514, y: 618), width: 34, depth: 20, lineWidth: 13)
    NSColor(red: 1, green: 0.58, blue: 0.76, alpha: 0.95).setFill()
    for x: CGFloat in [410, 618] { NSBezierPath(ovalIn: NSRect(x: x - 19, y: 600, width: 38, height: 22)).fill() }
    drawStar(at: NSPoint(x: 236, y: 730), radius: 26)
    drawStar(at: NSPoint(x: 832, y: 590), radius: 18)
    drawStar(at: NSPoint(x: 252, y: 424), radius: 18)
}

// Without it, for example if Beeper moves it, the icon is only the sleeping face.
let logo = Bundle(path: CommandLine.arguments[1])?.image(forResource: "Icon_Assets/Image 3")
let folder = URL(fileURLWithPath: CommandLine.arguments[2])
try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
for points in [16, 32, 128, 256, 512] {
    for scale in [1, 2] {
        let name = "icon_\(points)x\(points)\(scale == 2 ? "@2x" : "").png"
        let bitmap = draw(pixels: points * scale) { drawIcon(logo: logo, pixels: points * scale) }
        try bitmap.representation(using: .png, properties: [:])!.write(to: folder.appendingPathComponent(name))
    }
}
