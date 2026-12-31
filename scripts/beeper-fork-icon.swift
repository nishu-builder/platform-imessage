// Draws the copy's icon, from the settings that beeper_fork_identity.py checks and saves.
//   beeper-fork-icon <app> <settings> <picture.png> <iconset folder or .png>   draws it around the logo of the Beeper in <app>
//   beeper-fork-icon --picture <any picture> <picture.png>                     makes a chosen picture small and safe to keep
//   beeper-fork-icon --covers <picture.png>                                    says whether it hides the background
import AppKit
import SwiftUI
import UniformTypeIdentifiers

struct Settings: Decodable {
    let color: String, face: Bool, moon: Bool, stars: Bool, picture: Bool
}

func fail(_ message: String) -> Never {
    FileHandle.standardError.write(Data((message + "\n").utf8))
    exit(1)
}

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

/// The background, darker at the bottom.
func gradient(_ hex: String) -> NSGradient {
    var top = NSColor(red: 0.36, green: 0.13, blue: 0.74, alpha: 1), bottom = NSColor(red: 0.18, green: 0.06, blue: 0.45, alpha: 1)
    if hex != "#5c21bd", let number = Int(hex.dropFirst(), radix: 16) {
        let parts = [16, 8, 0].map { CGFloat((number >> $0) & 0xFF) / 255 }
        top = NSColor(red: parts[0], green: parts[1], blue: parts[2], alpha: 1)
        // White stays plain.
        bottom = hex == "#ffffff" ? top : NSColor(hue: top.hueComponent, saturation: top.saturationComponent, brightness: top.brightnessComponent * 0.6, alpha: 1)
    }
    return NSGradient(starting: bottom, ending: top)!
}

/// A chosen picture without its empty edges, and whether it covers its whole area, as photos and other apps' icons do.
struct Picture {
    let image: CGImage
    let isFull: Bool

    init?(contentsOf url: URL) {
        guard let source = CGImageSourceCreateWithURL(url as CFURL, nil), let image = CGImageSourceCreateImageAtIndex(source, 0, nil) else { return nil }
        let side = 128
        var alpha = [UInt8](repeating: 0, count: side * side)
        let drawn = alpha.withUnsafeMutableBytes { bytes -> Bool in
            let context = CGContext(data: bytes.baseAddress, width: side, height: side, bitsPerComponent: 8, bytesPerRow: side,
                                    space: CGColorSpaceCreateDeviceGray(), bitmapInfo: CGImageAlphaInfo.alphaOnly.rawValue)
            context?.draw(image, in: CGRect(x: 0, y: 0, width: side, height: side))
            return context != nil
        }
        let filled = alpha.indices.filter { alpha[$0] > 127 }
        guard drawn, let left = filled.map({ $0 % side }).min(), let right = filled.map({ $0 % side }).max(),
              let top = filled.first.map({ $0 / side }), let bottom = filled.last.map({ $0 / side }) else { return nil }
        let columns = right - left + 1, rows = bottom - top + 1
        let scale = CGSize(width: CGFloat(image.width) / CGFloat(side), height: CGFloat(image.height) / CGFloat(side))
        let content = CGRect(x: CGFloat(left) * scale.width, y: CGFloat(top) * scale.height, width: CGFloat(columns) * scale.width, height: CGFloat(rows) * scale.height)
        isFull = Double(filled.count) / Double(columns * rows) > 0.9
        // Leaves room for thin tips that the small version missed.
        self.image = image.cropping(to: isFull ? content : content.insetBy(dx: -scale.width, dy: -scale.height)) ?? image
    }

    /// Covers the shape, or fits inside it if the picture has transparent parts.
    func draw(in shape: CGRect) {
        let size = CGSize(width: image.width, height: image.height)
        let area = isFull ? shape : shape.insetBy(dx: shape.width * 0.12, dy: shape.height * 0.12)
        let scale = isFull ? max(area.width / size.width, area.height / size.height) : min(area.width / size.width, area.height / size.height)
        let width = size.width * scale, height = size.height * scale
        NSGraphicsContext.current?.cgContext.draw(image, in: CGRect(x: area.midX - width / 2, y: area.midY - height / 2, width: width, height: height))
    }
}

func drawIcon(_ icon: Settings, logo: NSImage?, picture: Picture?, pixels: Int) {
    // Flat, because macOS adds the light edge and the shadow itself.
    let area = CGRect(x: 100, y: 100, width: 824, height: 824)
    let shape = NSBezierPath(cgPath: RoundedRectangle(cornerRadius: 185, style: .continuous).path(in: area).cgPath)
    // Under a picture that covers it, the background would show as a thin edge.
    if picture?.isFull != true { gradient(icon.color).draw(in: shape, angle: 90) }
    if let picture {
        shape.addClip()
        return picture.draw(in: area)
    }
    logo?.draw(in: NSRect(x: 296, y: 257, width: 432, height: 542))

    // The details would only blur at the smallest sizes.
    if icon.moon { drawMoon(at: NSPoint(x: 778, y: pixels > 32 ? 786 : 776), radius: pixels > 32 ? 62 : 84) }
    if icon.face, pixels > 32 {
        // Asleep in the speech bubble.
        for x: CGFloat in [452, 576] { drawCurve(at: NSPoint(x: x, y: 664), width: 54, depth: 30, lineWidth: 17) }
        if pixels > 64 {
            drawCurve(at: NSPoint(x: 514, y: 618), width: 34, depth: 20, lineWidth: 13)
            NSColor(red: 1, green: 0.58, blue: 0.76, alpha: 0.95).setFill()
            for x: CGFloat in [410, 618] { NSBezierPath(ovalIn: NSRect(x: x - 19, y: 600, width: 38, height: 22)).fill() }
        }
    }
    if icon.stars, pixels > 64 {
        drawStar(at: NSPoint(x: 236, y: 730), radius: 26)
        drawStar(at: NSPoint(x: 832, y: 590), radius: 18)
        drawStar(at: NSPoint(x: 252, y: 424), radius: 18)
    }
}

/// Decodes a picture at 1024 pixels or less, so that even a huge one is quick, and writes only its pixels.
func keepPicture(_ original: URL, _ result: URL) {
    let kinds: [UTType] = [.png, .jpeg, .heic, .heif, .tiff, .webP, .gif, .bmp, .icns]
    guard let source = CGImageSourceCreateWithURL(original as CFURL, nil),
          let kind = CGImageSourceGetType(source).flatMap({ UTType($0 as String) }), kinds.contains(kind),
          let image = CGImageSourceCreateThumbnailAtIndex(source, 0, [
              kCGImageSourceCreateThumbnailFromImageAlways: true,
              kCGImageSourceCreateThumbnailWithTransform: true,
              kCGImageSourceThumbnailMaxPixelSize: 1024,
          ] as CFDictionary),
          let png = NSBitmapImageRep(cgImage: image).representation(using: .png, properties: [:]) else { fail("That file isn't a picture.") }
    do { try png.write(to: result) } catch { fail("Couldn't save the picture.") }
    if Picture(contentsOf: result) == nil { fail("That picture is empty.") }
}

let arguments = CommandLine.arguments
if arguments.count == 4, arguments[1] == "--picture" {
    keepPicture(URL(fileURLWithPath: arguments[2]), URL(fileURLWithPath: arguments[3]))
    exit(0)
}
if arguments.count == 3, arguments[1] == "--covers" {
    print(Picture(contentsOf: URL(fileURLWithPath: arguments[2]))?.isFull == true ? "yes" : "no")
    exit(0)
}
guard arguments.count == 5, let icon = try? JSONDecoder().decode(Settings.self, from: Data(arguments[2].utf8)) else {
    fail("Run this from scripts/beeper-fork.")
}
let picture = icon.picture ? Picture(contentsOf: URL(fileURLWithPath: arguments[3])) : nil
let destination = URL(fileURLWithPath: arguments[4])
// Without it, for example if Beeper moves it, the icon is only the sleeping face.
let logo = Bundle(path: arguments[1])?.image(forResource: "Icon_Assets/Image 3")

func write(pixels: Int, to file: URL) throws {
    let bitmap = draw(pixels: pixels) { drawIcon(icon, logo: logo, picture: picture, pixels: pixels) }
    try bitmap.representation(using: .png, properties: [:])!.write(to: file)
}

if destination.pathExtension == "png" {
    try write(pixels: 512, to: destination)
} else {
    try FileManager.default.createDirectory(at: destination, withIntermediateDirectories: true)
    for points in [16, 32, 128, 256, 512] {
        for scale in [1, 2] {
            let name = "icon_\(points)x\(points)\(scale == 2 ? "@2x" : "").png"
            try write(pixels: points * scale, to: destination.appendingPathComponent(name))
        }
    }
}
