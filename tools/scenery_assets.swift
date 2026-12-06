// Prepares Gemini scenery images for the phone page: chroma-key background -> transparent, trim, resize,
// mirror rover-left -> rover-right, make the horizon wrap seamlessly (image + mirrored copy).
// Usage: swift tools/scenery_assets.swift <source dir> <output dir> [green|magenta] [cutleft]
//   green (default) or magenta = the cutout background colour; cutleft = drop 5% off the horizon's left edge
//   (use when the panorama has a sun glare there).
import AppKit
let a = CommandLine.arguments, src = a[1], out = a[2]
let magenta = a.count > 3 && a[3] == "magenta", cutLeft = a.contains("cutleft")
try? FileManager.default.createDirectory(atPath: out, withIntermediateDirectories: true)

func load(_ name: String) -> NSBitmapImageRep? {
  for ext in ["png", "jpg", "jpeg"] {
    let p = "\(src)/\(name).\(ext)"
    if let d = FileManager.default.contents(atPath: p), let r = NSBitmapImageRep(data: d) { return r }
  }
  return nil
}
func rgba(_ r: NSBitmapImageRep) -> NSBitmapImageRep {   // normalised 8-bit RGBA copy
  let o = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: r.pixelsWide, pixelsHigh: r.pixelsHigh, bitsPerSample: 8,
    samplesPerPixel: 4, hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 32)!
  NSGraphicsContext.saveGraphicsState(); NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: o)
  r.draw(in: NSRect(x: 0, y: 0, width: r.pixelsWide, height: r.pixelsHigh)); NSGraphicsContext.restoreGraphicsState()
  return o
}
func key(_ r: NSBitmapImageRep) -> NSBitmapImageRep {
  let o = rgba(r), p = o.bitmapData!, w = o.pixelsWide, h = o.pixelsHigh, bpr = o.bytesPerRow
  for y in 0..<h { for x in 0..<w {
    let i = y * bpr + x * 4; var R = Int(p[i]), G = Int(p[i+1]), B = Int(p[i+2])
    let excess = magenta ? min(R, B) - G : G - max(R, B), bright = magenta ? min(R, B) > 110 : G > 90
    if excess > 60 && bright { p[i] = 0; p[i+1] = 0; p[i+2] = 0; p[i+3] = 0 }          // background
    else if excess > 15 {                                                              // fringe: fade + despill
      let alpha = max(0, min(255, 255 - (excess - 15) * 255 / 45))
      if magenta { R = min(R, G + 15); B = min(B, G + 15) } else { G = max(R, B) }
      p[i] = UInt8(R * alpha / 255); p[i+1] = UInt8(G * alpha / 255); p[i+2] = UInt8(B * alpha / 255); p[i+3] = UInt8(alpha)
    }
  } }
  return o
}
func trim(_ r: NSBitmapImageRep) -> NSBitmapImageRep {
  let p = r.bitmapData!, w = r.pixelsWide, h = r.pixelsHigh, bpr = r.bytesPerRow
  var x0 = w, y0 = h, x1 = 0, y1 = 0
  for y in 0..<h { for x in 0..<w where p[y * bpr + x * 4 + 3] > 20 { x0 = min(x0, x); x1 = max(x1, x); y0 = min(y0, y); y1 = max(y1, y) } }
  if x1 <= x0 { return r }
  let cw = x1 - x0 + 1, ch = y1 - y0 + 1
  let o = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: cw, pixelsHigh: ch, bitsPerSample: 8, samplesPerPixel: 4,
    hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 32)!
  for y in 0..<ch { memcpy(o.bitmapData! + y * o.bytesPerRow, p + (y + y0) * bpr + x0 * 4, cw * 4) }
  return o
}
func draw(_ r: NSBitmapImageRep, w: Int, h: Int, mirror: Bool = false, into o: NSBitmapImageRep? = nil, at x: Int = 0) -> NSBitmapImageRep {
  let dst = o ?? NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: w, pixelsHigh: h, bitsPerSample: 8, samplesPerPixel: 4,
    hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 32)!
  NSGraphicsContext.saveGraphicsState()
  let ctx = NSGraphicsContext(bitmapImageRep: dst)!; NSGraphicsContext.current = ctx
  ctx.imageInterpolation = .high
  if mirror { let t = NSAffineTransform(); t.translateX(by: CGFloat(x + w), yBy: 0); t.scaleX(by: -1, yBy: 1); t.concat()
    r.draw(in: NSRect(x: 0, y: 0, width: w, height: h)) }
  else { r.draw(in: NSRect(x: x, y: 0, width: w, height: h)) }
  NSGraphicsContext.restoreGraphicsState(); return dst
}
func fit(_ r: NSBitmapImageRep, _ maxSide: Int) -> (Int, Int) {
  let s = Double(maxSide) / Double(max(r.pixelsWide, r.pixelsHigh)); return (Int(Double(r.pixelsWide) * min(1, s)), Int(Double(r.pixelsHigh) * min(1, s)))
}
func save(_ r: NSBitmapImageRep, _ name: String, jpeg: Bool = false) {
  let d = jpeg ? r.representation(using: .jpeg, properties: [.compressionFactor: 0.8])! : r.representation(using: .png, properties: [:])!
  try! d.write(to: URL(fileURLWithPath: "\(out)/\(name)")); print(name, r.pixelsWide, "x", r.pixelsHigh, d.count / 1024, "KB")
}
func sprite(_ name: String, _ outName: String, _ maxSide: Int, mirror: Bool = false) {
  guard let r = load(name) else { print("missing", name); return }
  let t = trim(key(r)); let (w, h) = fit(t, maxSide); save(draw(t, w: w, h: h, mirror: mirror), outName)
}
for i in 1...5 { sprite("rock\(i)", "rock\(i).png", 256) }
for i in 1...8 { sprite("obstacle\(i)", "obstacle\(i).png", 256) }
sprite("sky", "sky.png", 160)
sprite("rover-straight", "rover-straight.png", 480); sprite("rover-straigt", "rover-straight.png", 480)
sprite("rover-left", "rover-left.png", 480); sprite("rover-left", "rover-right.png", 480, mirror: true)
sprite("earth", "earth.png", 160)
if let g = load("ground") { save(draw(rgba(g), w: 512, h: 512), "ground.jpg", jpeg: true) }
if let hz = load("horizon") {
  var r = rgba(hz)
  if cutLeft {     // cut a sun glare off the left edge before mirroring
    let cut = Int(Double(r.pixelsWide) * 0.05), cw = r.pixelsWide - cut, ch = r.pixelsHigh
    let c = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: cw, pixelsHigh: ch, bitsPerSample: 8, samplesPerPixel: 4,
      hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 32)!
    for y in 0..<ch { memcpy(c.bitmapData! + y * c.bytesPerRow, r.bitmapData! + y * r.bytesPerRow + cut * 4, cw * 4) }
    r = c
  }
  let h = 400, w = Int(Double(r.pixelsWide) * Double(h) / Double(r.pixelsHigh))
  let o = draw(r, w: w, h: h, into: nil); let wide = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: w * 2, pixelsHigh: h,
    bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 32)!
  _ = draw(o, w: w, h: h, into: wide, at: 0); _ = draw(o, w: w, h: h, mirror: true, into: wide, at: w)
  save(wide, "horizon.jpg", jpeg: true)
}
