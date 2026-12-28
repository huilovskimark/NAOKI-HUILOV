"""Materialize the first HUILOV Core fork once from our pinned GPL source."""
from pathlib import Path
import zipfile,hashlib,shutil
z=Path("upstream.zip")
assert hashlib.sha256(z.read_bytes()).hexdigest()=="62bb7e6e4591bce3e7e3cd527fcd21cd1dad82ac581c915a20a308ca1fab4e70"
with zipfile.ZipFile(z) as a:
 assert all(i.startswith("vodka/") and ".." not in i.split("/") for i in a.namelist())
 a.extractall()
base=Path("engine")
Path("vodka").rename(base)
def edit(rel,before,after):
 p=base/rel
 data=p.read_text(encoding="utf8")
 assert before in data,(rel,before)
 p.write_text(data.replace(before,after),encoding="utf8")
edit('apps/larp/Cargo.toml','name = "vodka"','name = "huilov-core"')
edit('apps/larp/src/main.rs','name = "vodka",','name = "huilov-core",')
edit('apps/larp/src/main.rs','VODKA - Run an Xbox Series title natively on Windows','HUILOV Core 1 - Windows x64 runtime')
edit('apps/larp/src/main.rs','"vodka build"','"HUILOV Core build"')
for part in ['launcher/src-tauri/src','launcher/src','apps/larp/src']:
 for p in (base/part).rglob('*'):
  if p.suffix not in ['.ts','.rs','.html']:continue
  data=p.read_text('utf8')
  new=data.replace('vodka-launcher.exe','HUILOV-Launcher.exe').replace('vodka.exe','huilov-core.exe').replace('VODKA core','HUILOV Core').replace('Ядро VODKA','Ядро HUILOV')
  if new!=data:p.write_text(new,'utf8')
script='scripts/build-release.ps1'
edit(script,'vodka.exe','huilov-core.exe')
edit(script,'vodka.pdb','huilov-core.pdb')
edit(script,'vodka-launcher.exe','HUILOV-Launcher.exe')

p='launcher/src-tauri/src/config.rs'
edit(p,'    let is_legacy_name = paths', '''    // A bundled upgrade must not start a stale engine from an older installation.
    if let Some(dir) = beside {
        let bundled = dir.join("huilov-core.exe");
        let managed = paths.larp_exe.file_name().and_then(|n| n.to_str())
            .is_some_and(|n| ["vodka.exe","huilov-core.exe"].iter().any(|old| n.eq_ignore_ascii_case(old)));
        if managed && paths.larp_exe != bundled && replacement(&bundled) {
            paths.larp_exe = bundled;
            return true;
        }
    }
    let is_legacy_name = paths''')
p='crates/larp-gpu/src/pipeline/make.rs'
edit(p,'fn huilov_steady(logical: usize, original: usize) -> usize {','''mod huilov_policy { include!(concat!(env!("CARGO_MANIFEST_DIR"), "/src/huilov_policy.rs")); }
#[cfg(test)]
fn huilov_steady(logical: usize, original: usize) -> usize {''')
edit(p,'plan.steady = huilov_steady(logical, plan.steady);','''let profile = std::env::var("HUILOV_PSO_PROFILE").unwrap_or_else(|_| "balanced".to_owned());
        let available_mib = fit.avail_phys.map(|v| v >> 20);
        plan.steady = huilov_policy::steady(logical, plan.steady, available_mib, &profile);
        tracing::info!(mode = %profile, ?available_mib, workers = plan.steady, "HUILOV Core PSO");''')
shutil.copyfile("huilov_policy.rs",base/'crates/larp-gpu/src/huilov_policy.rs')
edit('launcher/src-tauri/tauri.conf.json','"productName": "HUILOV Graphite"','"productName": "HUILOV"')
edit('launcher/src-tauri/tauri.conf.json','"title": "HUILOV \\u00b7 Graphite"','"title": "HUILOV"')
shutil.copyfile(base/'LICENSE','LICENSE')
shutil.copyfile('README.md',base/'HUILOV.md')
