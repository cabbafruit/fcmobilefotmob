// macOS media preparation only. Astra's video_view reviews the resulting clips.
import AVFoundation

let args = CommandLine.arguments
let source = URL(fileURLWithPath: args[1])
let asset = AVURLAsset(url: source)
let folder = URL(fileURLWithPath: args[2], isDirectory: true)
let limit = 536870912
let duration = asset.duration.seconds
guard duration.isFinite, duration > 0 else { throw NSError(domain:"Unreadable recording", code:1) }
func bytes(_ url: URL) throws -> Int {
    try url.resourceValues(forKeys:[.fileSizeKey]).fileSize!
}
var parts = [[String:Any]]()
func add(_ file: URL, _ start: Double, _ end: Double) throws {
    parts.append(["path":file.path, "start":start, "end":end, "bytes":try bytes(file)])
}
func split(_ start: Double, _ end: Double) throws {
    let output = folder.appendingPathComponent("part-\(parts.count+1).mp4")
    let tmp = folder.appendingPathComponent(UUID().uuidString+".mp4")
    defer { try? FileManager.default.removeItem(at:tmp) }
    guard let export = AVAssetExportSession(asset:asset,presetName:AVAssetExportPresetPassthrough) else {
        throw NSError(domain:"Cannot split this format losslessly",code:2)
    }
    export.outputFileType = .mp4
    export.outputURL = tmp
    export.timeRange = CMTimeRange(start:CMTime(seconds:start,preferredTimescale:60000),
                                   end:end == duration ? asset.duration : CMTime(seconds:end,preferredTimescale:60000))
    let done = DispatchSemaphore(value:0)
    export.exportAsynchronously { done.signal() }
    done.wait()
    if let error = export.error { throw error }
    if try bytes(tmp) > limit {
        guard end-start > 0.1 else { throw NSError(domain:"Clip exceeds upload limit",code:3) }
        try FileManager.default.removeItem(at:tmp)
        let mid = (start+end)/2
        try split(start,mid)
        try split(mid,end)
    } else {
        if rename(tmp.path,output.path) != 0 { throw POSIXError(.EIO) }
        try add(output,start,end)
    }
}
let size = try bytes(source)
if size <= limit {
    try add(source,0,duration)
} else {
    let count = (size+limit-1)/limit
    for i in 0..<count {
        try split(duration*Double(i)/Double(count), i+1 == count ? duration : duration*Double(i+1)/Double(count))
    }
}
var result:[String:Any] = ["duration":duration, "parts":parts, "recorded":NSNull()]
if let date = asset.creationDate?.dateValue {
    result["recorded"] = ISO8601DateFormatter().string(from:date)
}
print(String(decoding:try JSONSerialization.data(withJSONObject:result),as:UTF8.self))
