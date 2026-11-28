import Foundation
import ImageIO
import Vision

struct OCRLine: Encodable {
    let text: String
    let confidence: Float
    let xyxy: [Double]
    let language: String?
}

struct OCRResponse: Encodable {
    let architecture: String
    let languages: [String]
    let lines: [OCRLine]
}

struct VisionError: LocalizedError {
    let message: String
    var errorDescription: String? { message }
}

func recognize() throws -> OCRResponse {
    #if arch(arm64)
    let architecture = "arm64"
    #else
    let architecture = "x86_64"
    #endif

    let arguments = Array(CommandLine.arguments.dropFirst())
    let request = VNRecognizeTextRequest()
    request.recognitionLevel = .accurate
    let supported = try request.supportedRecognitionLanguages()
    if arguments == ["--info"] {
        return OCRResponse(architecture: architecture, languages: supported, lines: [])
    }
    guard let path = arguments.first,
          let source = CGImageSourceCreateWithURL(URL(fileURLWithPath: path) as CFURL, nil),
          let image = CGImageSourceCreateImageAtIndex(source, 0, nil) else {
        throw VisionError(message: "Apple Vision could not read the OCR image.")
    }

    var languages = [String]()
    for argument in arguments.dropFirst() {
        let code = argument.lowercased()
        let aliases = ["ch": "zh-hans", "chinese_cht": "zh-hant", "zh": "zh-hans",
                       "japan": "ja", "korean": "ko", "french": "fr", "german": "de"]
        let requested = aliases[code] ?? code
        let match = supported.first { $0.lowercased() == requested }
            ?? supported.first { $0.lowercased().hasPrefix(requested + "-") }
        guard let language = match else {
            throw VisionError(message: "Apple Vision does not support OCR language \(argument) on this Mac.")
        }
        if !languages.contains(language) { languages.append(language) }
    }
    if languages.isEmpty {
        request.automaticallyDetectsLanguage = true
    } else {
        request.recognitionLanguages = languages
    }
    try VNImageRequestHandler(cgImage: image).perform([request])
    let width = Double(image.width)
    let height = Double(image.height)
    let lines: [OCRLine] = (request.results ?? []).compactMap { observation in
        guard let candidate = observation.topCandidates(1).first else { return nil }
        let box = observation.boundingBox
        return OCRLine(
            text: candidate.string, confidence: candidate.confidence,
            xyxy: [Double(box.minX) * width, (1 - Double(box.maxY)) * height,
                   Double(box.maxX) * width, (1 - Double(box.minY)) * height],
            language: languages.count == 1 ? languages[0] : nil
        )
    }
    return OCRResponse(architecture: architecture, languages: supported, lines: lines)
}

do {
    FileHandle.standardOutput.write(try JSONEncoder().encode(recognize()))
} catch {
    FileHandle.standardError.write(Data("\(error.localizedDescription)\n".utf8))
    exit(1)
}
