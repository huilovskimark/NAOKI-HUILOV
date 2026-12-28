use std::{env,fs,path::PathBuf};
fn pixel(x:f32,y:f32)->[u8;4] {
    let dx=((x-0.5).abs()-0.27).max(0.);
    let dy=((y-0.5).abs()-0.27).max(0.);
    let d=(dx*dx+dy*dy).sqrt();
    if d>0.23 {return [0;4]}
    let u=x+0.23*(y-0.5);
    if (0.21..0.79).contains(&y) && (0.205..0.795).contains(&u) &&
        (u<0.36 || u>0.64 || (0.438..0.562).contains(&y)) {
        let c=(251.-y*49.) as u8;
        return [c,c+2,c+5,255]
    }
    if d>0.207 {return [87,93,105,255]}
    let c=(20.+(1.-y)*28.+x*5.) as u8;
    [c,c+3,c+10,255]
}
fn main(){
    println!("cargo:rerun-if-changed=build.rs");
    if env::var("CARGO_CFG_TARGET_OS").unwrap()!="windows" {return}
    let out=PathBuf::from(env::var_os("OUT_DIR").unwrap());
    let sizes=[16usize,20,24,32,40,48,64,128,256];
    let mut data=vec![0,0,1,0,sizes.len() as u8,0];
    let mut payload=Vec::<u8>::new();
    for n in sizes {
        let mut pixels=Vec::new();
        for y in 0..n { for x in 0..n {
            let mut sum=[0u32;4];
            for a in 0..4 { for b in 0..4 {
                let p=pixel((x as f32+(a as f32+0.5)/4.)/n as f32,(y as f32+(b as f32+0.5)/4.)/n as f32);
                for i in 0..4 {sum[i]+=p[i] as u32;}
            }}
            let count=(sum[3]/255).max(1);
            pixels.extend_from_slice(&[(sum[0]/count) as u8,(sum[1]/count) as u8,(sum[2]/count) as u8,(sum[3]/16) as u8]);
        }}
        if n==64 {fs::write(out.join("icon.rgba"),&pixels).unwrap();}
        let stride=n.div_ceil(32)*4;
        let len=40+4*n*n+stride*n;
        data.extend_from_slice(&[n as u8,n as u8,0,0,1,0,32,0]);
        data.extend_from_slice(&(len as u32).to_le_bytes());
        data.extend_from_slice(&((6+sizes.len()*16+payload.len()) as u32).to_le_bytes());
        for word in [40,n as u32,2*n as u32,0x00200001,0,(n*n*4) as u32,0,0,0,0] {payload.extend_from_slice(&word.to_le_bytes());}
        for row in pixels.chunks_exact(n*4).rev(){for p in row.chunks_exact(4){payload.extend_from_slice(&[p[2],p[1],p[0],p[3]]);}}
        for row in pixels.chunks_exact(n*4).rev(){
            let mut mask=vec![0u8;stride];
            for (x,p) in row.chunks_exact(4).enumerate(){if p[3]==0{mask[x/8]|=128>>(x%8)}}
            payload.extend(mask);
        }
    }
    data.extend(payload);
    let path=out.join("Graphite.ico");
    fs::write(&path,data).unwrap();
    winresource::WindowsResource::new().set_icon(path.to_str().unwrap())
        .set("ProductName","HUILOV Graphite").set("FileDescription","Graphite").set("CompanyName","HUILOV").compile().unwrap();
}