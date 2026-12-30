// The subject of a picture on a clear background, with Apple's Vision. macOS 14 or newer, nothing to install.
import AppKit
import CoreImage
import Vision

func stop(_ why: String) -> Never { FileHandle.standardError.write((why + "\n").data(using: .utf8)!); exit(1) }
let args = CommandLine.arguments
guard args.count >= 3 else { stop("usage: cutout.swift <in> <out.png> [--in-place]") }
let inPlace = args.contains("--in-place") // keeps the size of the picture, so the cutout lies exactly over it
guard let image = CIImage(contentsOf: URL(fileURLWithPath: args[1]), options: [.applyOrientationProperty: true]) else { stop("cannot read \(args[1])") }
let request = VNGenerateForegroundInstanceMaskRequest(), handler = VNImageRequestHandler(ciImage: image)
do {
    try handler.perform([request])
    guard let found = request.results?.first else { stop("no subject found in \(args[1])") }
    let cut = try found.generateMaskedImage(ofInstances: found.allInstances, from: handler, croppedToInstancesExtent: !inPlace)
    try CIContext().writePNGRepresentation(of: CIImage(cvPixelBuffer: cut), to: URL(fileURLWithPath: args[2]), format: .RGBA8, colorSpace: CGColorSpace(name: CGColorSpace.sRGB)!)
} catch { stop("\(error.localizedDescription)") }
