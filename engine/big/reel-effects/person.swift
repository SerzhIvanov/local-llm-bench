// Человек в кадре: маска и рука. Кадры BGRA идут на вход, на выход маски (по байту на точку) либо строки JSON с положением руки.
// person mask|hand ширина высота
import Foundation
import Vision
import CoreVideo
let a = CommandLine.arguments
guard a.count == 4, let w = Int(a[2]), let h = Int(a[3]) else { fputs("person mask|hand ширина высота\n", stderr); exit(2) }
let input = FileHandle.standardInput, output = FileHandle.standardOutput
var buffer: CVPixelBuffer?
CVPixelBufferCreate(nil, w, h, kCVPixelFormatType_32BGRA, [kCVPixelBufferIOSurfacePropertiesKey: [:]] as CFDictionary, &buffer)
let frame = buffer!
let seg = VNGeneratePersonSegmentationRequest()
seg.qualityLevel = .accurate
seg.outputPixelFormat = kCVPixelFormatType_OneComponent8
let hand = VNDetectHumanHandPoseRequest()
hand.maximumHandCount = 1
let sequence = VNSequenceRequestHandler()
var n = 0
while true {
    var d = Data()
    while d.count < w * h * 4 { let x = input.readData(ofLength: w * h * 4 - d.count); if x.isEmpty { break }; d.append(x) }
    if d.count < w * h * 4 { break }
    try autoreleasepool {
        CVPixelBufferLockBaseAddress(frame, [])
        let row = CVPixelBufferGetBytesPerRow(frame), p = CVPixelBufferGetBaseAddress(frame)!
        d.withUnsafeBytes { s in for y in 0..<h { memcpy(p + y * row, s.baseAddress! + y * w * 4, w * 4) } }
        CVPixelBufferUnlockBaseAddress(frame, [])
        if a[1] == "mask" {
            try sequence.perform([seg], on: frame)
            let m = seg.results!.first!.pixelBuffer
            CVPixelBufferLockBaseAddress(m, .readOnly)
            let mw = CVPixelBufferGetWidth(m), mh = CVPixelBufferGetHeight(m), mr = CVPixelBufferGetBytesPerRow(m), q = CVPixelBufferGetBaseAddress(m)!.assumingMemoryBound(to: UInt8.self)
            var o = [UInt8](repeating: 0, count: w * h)
            for y in 0..<h {
                let fy = max(0, (Float(y) + 0.5) * Float(mh) / Float(h) - 0.5), y0 = Int(fy), y1 = min(mh - 1, y0 + 1), ty = fy - Float(y0)
                for x in 0..<w {
                    let fx = max(0, (Float(x) + 0.5) * Float(mw) / Float(w) - 0.5), x0 = Int(fx), x1 = min(mw - 1, x0 + 1), tx = fx - Float(x0)
                    let u = Float(q[y0 * mr + x0]) * (1 - tx) + Float(q[y0 * mr + x1]) * tx, v = Float(q[y1 * mr + x0]) * (1 - tx) + Float(q[y1 * mr + x1]) * tx
                    o[y * w + x] = UInt8(u * (1 - ty) + v * ty)
                }
            }
            CVPixelBufferUnlockBaseAddress(m, .readOnly)
            output.write(Data(o))
        } else {
            try sequence.perform([hand], on: frame)
            var s = "null"
            if let r = hand.results?.first, let pts = try? r.recognizedPoints(.all).values.filter({ $0.confidence > 0.3 }), pts.count > 4 {
                let x = pts.map { $0.location.x }, y = pts.map { 1 - $0.location.y }
                s = String(format: "{\"x\":%.0f,\"y\":%.0f,\"w\":%.0f,\"h\":%.0f}", x.min()! * Double(w), y.min()! * Double(h), (x.max()! - x.min()!) * Double(w), (y.max()! - y.min()!) * Double(h))
            }
            output.write((s + "\n").data(using: .utf8)!)
        }
    }
    n += 1
}
fputs("кадров: \(n)\n", stderr)
