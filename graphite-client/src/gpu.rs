#[cfg(windows)]
pub fn adapters() -> Vec<serde_json::Value> {
    use windows::Win32::Graphics::Dxgi::{CreateDXGIFactory1, IDXGIFactory1, DXGI_ADAPTER_FLAG_SOFTWARE};
    let mut result = Vec::new();
    // Read the dedicated capacity from the adapter, without counting shared RAM.
    unsafe {
        let Ok(factory) = CreateDXGIFactory1::<IDXGIFactory1>() else { return result };
        for i in 0..32 {
            let Ok(adapter) = factory.EnumAdapters1(i) else { break };
            let Ok(d) = adapter.GetDesc1() else { continue };
            if d.Flags & DXGI_ADAPTER_FLAG_SOFTWARE.0 as u32 != 0 { continue }
            let end = d.Description.iter().position(|&n| n == 0).unwrap_or(d.Description.len());
            result.push(serde_json::json!({"name":String::from_utf16_lossy(&d.Description[..end]),"bytes":d.DedicatedVideoMemory}));
        }
    }
    result
}
#[cfg(not(windows))]
pub fn adapters() -> Vec<serde_json::Value> { vec![] }
