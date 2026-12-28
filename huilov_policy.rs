//! HUILOV Core runtime policy. The warmup phase is independent.
pub(super) fn steady(logical:usize, upper:usize, available_mib:Option<u64>, mode:&str)->usize{
    let cpu=match mode {
        "quiet"=>(logical/4).clamp(1,6),
        "throughput"=>(logical/2).clamp(1,12),
        _=>(logical/3).clamp(1,8),
    };
    // Reserve system RAM for foreground work. Never lift vendor or user limits.
    let ram=match available_mib {
        Some(0..=1535)=>1,
        Some(1536..=3071)=>2,
        Some(3072..=4607)=>4,
        _=>upper
    };
    upper.min(cpu).min(ram)
}
#[cfg(test)]
mod test{
 use super::*;
 #[test] fn respects_existing_limits(){
  for logical in 1..=128 {for cap in 1..=32 {for mode in ["quiet","balanced","throughput"] {
   let orig=steady(logical,cap,None,mode);
   assert!((1..=cap).contains(&orig));
   assert!(steady(logical,cap,Some(3072),mode)<=orig);
   assert_eq!(steady(logical,cap,Some(1024),mode),1);
  }}}
  assert_eq!(steady(12,8,None,"balanced"),4);
  assert_eq!(steady(12,8,Some(2048),"balanced"),2);
  assert_eq!(steady(12,8,None,"quiet"),3);
  assert_eq!(steady(12,8,None,"throughput"),6);
 }
}