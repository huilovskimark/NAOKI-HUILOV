"""Offline source preparation. Requires the two original archives and Windows build tools."""
import sys,subprocess,zipfile,tarfile,hashlib,shutil
from pathlib import Path
def prepare(folder):
    base=folder/'vodka-v0.9.2.tar.gz'
    patch=folder/'VODKA_092_12G_Patch_Source.zip'
    for file,h in [(base,'cee2f14f20be2ab502c55e1978dbe9ad25922d488438e41df67973ac5b7ad81e'),(patch,'e687c192f003f8fe5de606bd3b35e9417de051d311a411ce5fa82e0794541aa1')]:
        if hashlib.sha256(file.read_bytes()).hexdigest()!=h:raise ValueError(file.name)
    out=folder/'Huilov-092'
    out.mkdir()
    with tarfile.open(base) as t:t.extractall(out,filter='data')
    src=out/'vodka'
    with zipfile.ZipFile(patch) as z:
        for name in ('apps/larp/src/hooks.rs','crates/larp-gpu/src/pager.rs'):
            (src/name).write_bytes(z.read(('modified_files/'+name).replace('/',chr(92))))
    # The original store.rs and texevents.rs remain intact.
    p=src/'crates/larp-gpu/src/pager.rs'
    s=p.read_text('utf8')
    start=s.index('let unlock_enabled = !matches!(')
    end=s.index(';',start)
    p.write_text(s[:start]+'let unlock_enabled = std::env::var("LARP_STREAM_POOL_12G").as_deref() == Ok("1")'+s[end:],'utf8')
    # High optical magnification heuristic. Never change unzoomed look or map panning.
    look=src/'crates/larp-hle/src/mouselook.rs'
    text=look.read_text('utf8')
    marker='    let (sx, sy) = (zoom(0x30), zoom(0x34));'
    if text.count(marker)!=1:raise ValueError('Unsupported camera revision')
    scope="""
    static HUILOV_SCOPE: std::sync::OnceLock<f32> = std::sync::OnceLock::new();
    let sens = if sx.max(sy) <= 0.5 {
        sens * *HUILOV_SCOPE.get_or_init(|| {
            std::env::var("HUILOV_SCOPE_PERCENT").ok()
                .and_then(|s| s.parse::<u16>().ok())
                .unwrap_or(100).clamp(20, 200) as f32 / 100.0
        })
    } else { sens };
"""
    look.write_text(text.replace(marker,marker+scope),'utf8')
    return src
if __name__=='__main__':
    src=prepare(Path.cwd())
    if '--prepare-only' not in sys.argv:
        subprocess.run(['cargo','build','--locked','--release','--manifest-path','apps/larp/Cargo.toml'],cwd=src,check=True)
        shutil.copy2(src/'target/release/vodka.exe',src/'huilov-scope.exe')
