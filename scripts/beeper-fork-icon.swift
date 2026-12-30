// Draws the copy's icon from the icon of the Beeper it's made from: swift beeper-fork-icon.swift <app> <iconset folder>
import AppKit
import CoreImage

let size: CGFloat = 1024
let bounds = NSRect(x: 0, y: 0, width: size, height: size)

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

let beeper = NSWorkspace.shared.icon(forFile: CommandLine.arguments[1])
let original = draw(pixels: 1024) { beeper.draw(in: bounds) }
let indigo = CIFilter(name: "CIHueAdjust", parameters: [
    kCIInputImageKey: CIImage(bitmapImageRep: original)!, kCIInputAngleKey: 0.26,
])!.outputImage!

let icon = NSImage(size: bounds.size)
icon.addRepresentation(draw(pixels: 1024) {
    NSCIImageRep(ciImage: indigo).draw(in: bounds)
    drawMoon(at: NSPoint(x: 778, y: 786), radius: 62)
    drawStar(at: NSPoint(x: 236, y: 730), radius: 26)
    drawStar(at: NSPoint(x: 832, y: 590), radius: 18)
    drawStar(at: NSPoint(x: 252, y: 424), radius: 18)
    // Asleep in the speech bubble.
    for x: CGFloat in [452, 576] { drawCurve(at: NSPoint(x: x, y: 664), width: 54, depth: 30, lineWidth: 17) }
    drawCurve(at: NSPoint(x: 514, y: 618), width: 34, depth: 20, lineWidth: 13)
    NSColor(red: 1, green: 0.58, blue: 0.76, alpha: 0.95).setFill()
    for x: CGFloat in [410, 618] { NSBezierPath(ovalIn: NSRect(x: x - 19, y: 600, width: 38, height: 22)).fill() }
})

let folder = URL(fileURLWithPath: CommandLine.arguments[2])
try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
for points in [16, 32, 128, 256, 512] {
    for scale in [1, 2] {
        let name = "icon_\(points)x\(points)\(scale == 2 ? "@2x" : "").png"
        let bitmap = draw(pixels: points * scale) { icon.draw(in: bounds) }
        try bitmap.representation(using: .png, properties: [:])!.write(to: folder.appendingPathComponent(name))
    }
}
