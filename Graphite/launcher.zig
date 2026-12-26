const std = @import("std");
const builtin = @import("builtin");
const alloc = std.heap.page_allocator;
const online = @import("mode.zig").online;
const runtime_hash = "52b9775fe08eb7344068fb2ea161482cd78fdccbbe921603271cd60aaaec5964";
const runtime_url = "https://www.python.org/ftp/python/3.14.11/python-3.14.11-embed-amd64.zip";
extern "urlmon" fn URLDownloadToFileW(?*anyopaque, [*:0]const u16, [*:0]const u16, u32, ?*anyopaque) callconv(std.os.windows.WINAPI) i32;
fn acquire(dir: std.fs.Dir, home: []const u8) !void {
    const temp = try std.fmt.allocPrint(alloc, "runtime-{x}.zip", .{std.crypto.random.int(u64)});
    const path = try std.fs.path.join(alloc, &.{ home, temp });
    defer dir.deleteFile(temp) catch {};
    if (URLDownloadToFileW(null, std.unicode.utf8ToUtf16LeStringLiteral(runtime_url), try std.unicode.utf8ToUtf16LeAllocZ(alloc, path), 0, null) != 0) return error.DownloadFailed;
    const bytes = try dir.readFileAlloc(alloc, temp, 16000000);
    defer alloc.free(bytes);
    var digest: [32]u8 = undefined;
    std.crypto.hash.sha2.Sha256.hash(bytes, &digest, .{});
    const hex = std.fmt.bytesToHex(digest, .lower);
    if (!std.mem.eql(u8, &hex, runtime_hash)) return error.RuntimeHashMismatch;
    try unpack(dir, "runtime", bytes);
}
const app = @embedFile("client.zip");
extern "user32" fn MessageBoxW(?*anyopaque, [*:0]const u16, [*:0]const u16, u32) callconv(std.os.windows.WINAPI) c_int;

fn unpack(dir: std.fs.Dir, name: []const u8, bytes: []const u8) !void {
    const version = try location(name, bytes);
    const tmp = try std.fmt.allocPrint(alloc, "{s}.tmp-{x}", .{ version, std.crypto.random.int(u64) });
    try dir.makeDir(tmp);
    defer dir.deleteTree(tmp) catch {};
    {
        var dest = try dir.openDir(tmp, .{});
        defer dest.close();
        var f = std.io.fixedBufferStream(bytes);
        try std.zip.extract(dest, f.seekableStream(), .{});
    }
    dir.rename(tmp, version) catch |err| switch (err) {
        error.PathAlreadyExists, error.AccessDenied => try dir.access(version, .{}),
        else => return err,
    };
}
fn location(name: []const u8, bytes: []const u8) ![]const u8 {
    var hash: [32]u8 = undefined;
    std.crypto.hash.sha2.Sha256.hash(bytes, &hash, .{});
    return std.fmt.allocPrint(alloc, "{s}-{s}", .{ name, std.fmt.fmtSliceHexLower(hash[0..8]) });
}
fn run() !void {
    const home = try std.fs.path.join(alloc, &.{ try std.process.getEnvVarOwned(alloc, "LOCALAPPDATA"), "HuilovGraphite" });
    var dir = try std.fs.cwd().makeOpenPath(home, .{});
    defer dir.close();
    const py = "runtime-" ++ runtime_hash[0..16];
    const pkg = try location("client", app);
    dir.access(py, .{}) catch {
        if (online) try acquire(dir, home) else try unpack(dir, "runtime", @embedFile("runtime.zip"));
    };
    dir.access(pkg, .{}) catch try unpack(dir, "client", app);
    const exe = try std.fs.path.join(alloc, &.{ home, py, "pythonw.exe" });
    const script = try std.fs.path.join(alloc, &.{ home, pkg, "bootstrap.py" });
    try std.fs.cwd().access(exe, .{});
    try std.fs.cwd().access(script, .{});
    if (builtin.os.tag != .windows) return;
    var child = std.process.Child.init(&.{ exe, "-I", script }, alloc);
    child.cwd = home;
    child.stdin_behavior = .Ignore;
    child.stdout_behavior = .Ignore;
    child.stderr_behavior = .Ignore;
    const code = try child.spawnAndWait();
    if (code != .Exited or code.Exited != 0) return error.StartFailed;
}
pub fn main() !void {
    run() catch |err| {
        if (builtin.os.tag != .windows) return err;
        const text = try std.fmt.allocPrint(alloc, "Graphite: {s}. Check the connection to python.org, free space and write access to %LOCALAPPDATA%\\HuilovGraphite. See graphite.log.", .{@errorName(err)});
        _ = MessageBoxW(null, try std.unicode.utf8ToUtf16LeAllocZ(alloc, text), std.unicode.utf8ToUtf16LeStringLiteral("HUILOV Graphite"), 16);
    };
}
