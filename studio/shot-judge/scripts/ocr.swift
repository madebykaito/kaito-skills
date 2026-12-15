// OCR for shot-judge with the macOS Vision framework.
// Usage: xcrun swift ocr.swift IMAGE
// Prints one recognised line per row as "confidence<TAB>text". Exit 1 when the image cannot be read.
import Foundation
import Vision
import CoreImage

let args = CommandLine.arguments
guard args.count >= 2 else {
    FileHandle.standardError.write("usage: ocr.swift IMAGE\n".data(using: .utf8)!)
    exit(2)
}
let url = URL(fileURLWithPath: args[1])
guard let image = CIImage(contentsOf: url) else {
    FileHandle.standardError.write("cannot read image: \(args[1])\n".data(using: .utf8)!)
    exit(1)
}
let request = VNRecognizeTextRequest()
request.recognitionLevel = .accurate
request.usesLanguageCorrection = false
let handler = VNImageRequestHandler(ciImage: image, options: [:])
do {
    try handler.perform([request])
} catch {
    FileHandle.standardError.write("vision failed: \(error)\n".data(using: .utf8)!)
    exit(1)
}
for obs in request.results ?? [] {
    if let top = obs.topCandidates(1).first {
        let text = top.string.replacingOccurrences(of: "\t", with: " ").replacingOccurrences(of: "\n", with: " ")
        print(String(format: "%.2f", top.confidence) + "\t" + text)
    }
}
