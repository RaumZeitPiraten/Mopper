#import <AppKit/AppKit.h>
#import <UniformTypeIdentifiers/UniformTypeIdentifiers.h>
#import <AVFoundation/AVFoundation.h>
#import <ScreenCaptureKit/ScreenCaptureKit.h>
#import <CoreVideo/CoreVideo.h>
#include <gst/app/gstappsrc.h>
#include <algorithm>
#include <cstdio>
#include <cerrno>
#include <cstring>
#include "pm_macos_capture.h"

@interface PMWindowFrames : NSObject <SCStreamOutput, SCStreamDelegate>
@property(nonatomic, readonly) GstAppSrc* source;
- (instancetype)initWithSource:(GstAppSrc*)source;
@end

@implementation PMWindowFrames
- (instancetype)initWithSource:(GstAppSrc*)source {
    if ((self = [super init])) _source = GST_APP_SRC(gst_object_ref(source));
    return self;
}
- (void)dealloc {
    gst_object_unref(_source);
}
- (void)stream:(SCStream*)stream didStopWithError:(NSError*)error {
    fprintf(stderr, "[Fensterquelle] %s\n", error.localizedDescription.UTF8String);
    gst_app_src_end_of_stream(_source);
}
- (void)stream:(SCStream*)stream didOutputSampleBuffer:(CMSampleBufferRef)sample
        ofType:(SCStreamOutputType)type {
    if (type != SCStreamOutputTypeScreen || !CMSampleBufferIsValid(sample)) return;
    CVPixelBufferRef frame = CMSampleBufferGetImageBuffer(sample);
    if (!frame || CVPixelBufferLockBaseAddress(frame, kCVPixelBufferLock_ReadOnly) != kCVReturnSuccess)
        return;

    const size_t width = CVPixelBufferGetWidth(frame);
    const size_t height = CVPixelBufferGetHeight(frame);
    const size_t rowSize = width * 4;
    const size_t stride = CVPixelBufferGetBytesPerRow(frame);
    const auto* pixels = static_cast<const unsigned char*>(CVPixelBufferGetBaseAddress(frame));
    GstBuffer* buffer = pixels && stride >= rowSize
        ? gst_buffer_new_allocate(nullptr, rowSize * height, nullptr) : nullptr;
    GstMapInfo map;
    if (buffer && gst_buffer_map(buffer, &map, GST_MAP_WRITE)) {
        for (size_t y = 0; y < height; ++y)
            std::memcpy(map.data + y * rowSize, pixels + y * stride, rowSize);
        gst_buffer_unmap(buffer, &map);
    } else if (buffer) {
        gst_buffer_unref(buffer);
        buffer = nullptr;
    }
    CVPixelBufferUnlockBaseAddress(frame, kCVPixelBufferLock_ReadOnly);
    if (buffer) gst_app_src_push_buffer(_source, buffer);
}
@end

namespace {
SCShareableContent* shareable_content() {
    __block SCShareableContent* result = nil;
    dispatch_semaphore_t done = dispatch_semaphore_create(0);
    [SCShareableContent getShareableContentExcludingDesktopWindows:YES
        onScreenWindowsOnly:NO completionHandler:^(SCShareableContent* content, NSError* error) {
            result = content;
            if (error) fprintf(stderr, "[Fensterquelle] %s\n", error.localizedDescription.UTF8String);
            dispatch_semaphore_signal(done);
        }];
    if (dispatch_semaphore_wait(done, dispatch_time(DISPATCH_TIME_NOW, 5 * NSEC_PER_SEC)))
        return nil;
    return result;
}

struct WindowCapture {
    SCStream* stream;
    PMWindowFrames* output;
    WindowCapture(SCStream* stream, PMWindowFrames* output) : stream(stream), output(output) {}
    ~WindowCapture() {
        [stream removeStreamOutput:output type:SCStreamOutputTypeScreen error:nullptr];
        [stream stopCaptureWithCompletionHandler:nil];
    }
};
}

namespace pm_macos {
std::string choose_file(int type) {
    @autoreleasepool {
        NSOpenPanel* panel=[NSOpenPanel openPanel];
        panel.canChooseDirectories=NO;
        panel.allowsMultipleSelection=NO;
        panel.title=type==2?@"MOPPER · Code oder Modul öffnen":@"MOPPER · Quelle öffnen";
        if(type==0)panel.allowedContentTypes=@[UTTypeImage];
        if([panel runModal]!=NSModalResponseOK)return {};
        const char* path=panel.URL.fileSystemRepresentation;
        return path?path:"";
    }
}

std::vector<std::string> camera_names() {
    @autoreleasepool {
        std::vector<std::string> names;
        for (AVCaptureDevice* device in [AVCaptureDevice devicesWithMediaType:AVMediaTypeVideo])
            names.emplace_back(device.localizedName.UTF8String);
        return names;
    }
}

std::vector<std::pair<uint32_t,std::string>> windows() {
    @autoreleasepool {
        std::vector<std::pair<uint32_t,std::string>> result;
        for (SCWindow* window in shareable_content().windows) {
            if (window.owningApplication.processID == NSProcessInfo.processInfo.processIdentifier ||
                window.title.length == 0) continue;
            NSString* label = [NSString stringWithFormat:@"%@ – %@",
                window.owningApplication.applicationName ?: @"", window.title];
            result.emplace_back(window.windowID, label.UTF8String);
        }
        return result;
    }
}

std::shared_ptr<void> capture_window(uint32_t id, GstElement* source) {
    @autoreleasepool {
        SCWindow* selected = nil;
        for (SCWindow* window in shareable_content().windows) {
            if (window.windowID == id) { selected = window; break; }
        }
        if (!selected || !source) return {};
        const auto frame = selected.frame;
        if (frame.size.width < 2 || frame.size.height < 2) return {};
        const double scale = std::min(1.0, std::min(1920.0 / frame.size.width, 1080.0 / frame.size.height));
        const int width = static_cast<int>(frame.size.width * scale) & ~1;
        const int height = static_cast<int>(frame.size.height * scale) & ~1;
        if (width < 2 || height < 2) return {};
        GstCaps* caps = gst_caps_new_simple("video/x-raw", "format", G_TYPE_STRING, "BGRA",
            "width", G_TYPE_INT, width, "height", G_TYPE_INT, height,
            "framerate", GST_TYPE_FRACTION, 30, 1, nullptr);
        auto* appSource = GST_APP_SRC(source);
        gst_app_src_set_caps(appSource, caps);
        gst_caps_unref(caps);

        SCContentFilter* filter = [[SCContentFilter alloc] initWithDesktopIndependentWindow:selected];
        SCStreamConfiguration* settings = [SCStreamConfiguration new];
        settings.width = width;
        settings.height = height;
        settings.pixelFormat = kCVPixelFormatType_32BGRA;
        settings.minimumFrameInterval = CMTimeMake(1, 30);
        settings.showsCursor = NO;
        PMWindowFrames* sink = [[PMWindowFrames alloc] initWithSource:appSource];
        SCStream* stream = [[SCStream alloc] initWithFilter:filter configuration:settings delegate:sink];
        NSError* error = nil;
        if (![stream addStreamOutput:sink type:SCStreamOutputTypeScreen
                  sampleHandlerQueue:dispatch_queue_create("eu.ellerich.mopper.capture", DISPATCH_QUEUE_SERIAL)
                  error:&error]) {
            fprintf(stderr, "[Fensterquelle] %s\n", error.localizedDescription.UTF8String);
            return {};
        }
        [stream startCaptureWithCompletionHandler:^(NSError* startError) {
            if (startError) {
                fprintf(stderr, "[Fensterquelle] %s\n", startError.localizedDescription.UTF8String);
                gst_app_src_end_of_stream(sink.source);
            }
        }];
        return std::make_shared<WindowCapture>(stream, sink);
    }
}
}
