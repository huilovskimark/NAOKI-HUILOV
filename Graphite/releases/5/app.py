import os,sys,json,secrets,subprocess,hashlib,webbrowser,threading,time
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
here=Path(__file__).resolve().parent
root=here.parents[1]
cfg=root/'settings.json'
parts={'D3D12':'D3D12/D3D12Core.dll','DLSS':'dlss/nvngx_dlss.dll','Streamline':'streamline/sl.interposer.dll','FSR':'fsr/amd_fidelityfx_upscaler_dx12.dll','SDL3':'SDL3.dll'}
import platform,re,tempfile,shutil,zipfile,stat
from urllib.request import urlopen
from urllib.parse import urlparse
SCHEMA,ADV=[{"resolution":["5120x2160","5120x1440","3840x2400","3840x2160","3840x1600","3840x1080","3440x1440","2880x1920","2880x1800","2560x1600","2560x1440","2560x1080","2160x1440","1920x1200","1920x1080","1680x1050","1664x936","1600x1200","1600x900","1440x1080","1440x900","1280x960","1280x800","1280x720"],"display_mode":["borderless","windowed"],"hdr":["off","on"],"hdr_peak_brightness":["400","500","600","700","800","900","1000","1100","1200","1300","1400","1500","1600","1700","1800","1900","2000","2500","3000","4000"],"hdr_black_level":["0","5","10","15","20","25","30","35","40","45","50","55","60","65","70","75","80","85","90","95","100"],"hdr_brightness":["0","5","10","15","20","25","30","35","40","45","50","55","60","65","70","75","80","85","90","95","100"],"hdr_paper_white":["80","100","120","150","180","203","250","300","400","500"],"frame_rate":["20","30","40","60","120"],"frame_pacing":["off","on"],"upscaler":["off","dlss","fsr","xess"],"upscaler_mode":["native","ultra quality","quality","balanced","performance","ultra performance"],"upscaler_sharpening":["off","0.1","0.2","0.3","0.4","0.5","0.6","0.7","0.8","0.9","1"],"upscaler_sharpener":["rcas","cas","nis"],"ray_reconstruction":["off","on"],"raw_reflections":["off","on"],"neural_rendering":["off","on"],"neural_rendering_scale":["100%","75%","50%","25%"],"neural_rendering_passes":["1x","2x","3x"],"neural_rendering_style":["natural","standard","cinematic"],"neural_rendering_strength":["100%","80%","60%","40%","20%"],"neural_rendering_detail":["100%","75%","50%","25%","0%"],"neural_rendering_local_tone":["0%","25%","50%","75%","100%"],"neural_rendering_skin_detail":["auto","0%","25%","50%","75%","100%"],"neural_rendering_auto_mask":["off","on"],"neural_rendering_preset":["auto","A","B"],"frame_generation":["off","2x","3x","4x"],"frame_generator":["dlss","fsr","xess"],"reflex":["off","on","boost"],"frame_warp":["off","on"],"frame_warp_reach":["1.0","1.5","1.9","2.5","3.0","4.0"],"texture_detail":["full","1 level down","2 levels down"],"texture_sharpness":["sharp","soft","off"],"anisotropic_filtering":["off","on"],"full_reflections":["off","on"],"depth_of_field":["off","on"],"first_person":["off","on"],"first_person_fov":["70","71","72","73","74","75","76","77","78","79","80","81","82","83","84","85","86","87","88","89","90","91","92","93","94","95","96","97","98","99","100","101","102","103","104","105","106","107","108","109","110","111","112","113","114","115","116","117","118","119","120"],"color_filter":["0%","25%","50%","75%","100%"],"vignette":["off","on"],"aim_vignette":["off","on"],"dark_edges":["off","on"],"heat_haze":["off","on"],"draw_scale":["20%","30%","40%","50%","60%","70%","80%","90%","100%","125%","150%"],"crowd_density":["0%","10%","25%","40%","50%","65%","75%","85%","100%","125%","150%"],"traffic_density":["0%","10%","25%","40%","50%","65%","75%","85%","100%","125%","150%"],"scaling_mode":["1/1","1/2","2/3","3/4","4/5","5/6","7/8","9/10","11/12","14/15","29/30"],"taa":["0","1","2"],"motion_blur":["off","on"],"motion_blur_limit":["4","8","12","16","24","32"],"motion_blur_scale":["0.25","0.5","0.75","1","1.5","2"],"gamma":["0","1","2","3","4","5","6","7","8","9","10","11","12","13","14","15","16","17","18","19","20","21","22","23","24","25","26","27","28","29","30"],"sync_interval":["1","2","3","4"],"rain_fix":["off","on"],"menu_key":["f1","f2","f3","f4","f10"],"first_person_key":["f7","off"],"perf_overlay":["off","simple","full"],"panel_scale":["75%","100%","125%","150%","200%"],"panel_key":["f1","f2","f3","f4","f5","f6","f7","f8","f9","f11","f12","insert","home","end","pageup","pagedown","pause","scrolllock","printscreen","off"],"perf_alerts":["auto","always","off"],"left_stick_sensitivity":["25%","50%","60%","70%","80%","90%","100%","110%","120%","130%","140%","150%","175%","200%"],"left_stick_curve":["linear","quadratic"],"right_stick_sensitivity":["25%","50%","60%","70%","80%","90%","100%","110%","120%","130%","140%","150%","175%","200%"],"right_stick_curve":["linear","quadratic"],"controller_light_bar":["off","on"],"controller_light_bar_color":["blue","red","amber","magenta","green","purple","white"],"controller_light_bar_jason":["blue","red","amber","magenta","green","purple","white"],"controller_light_bar_lucia":["blue","red","amber","magenta","green","purple","white"],"controller_wanted_stars":["off","on"],"controller_speaker":["off","on","both"],"controller_speaker_volume":["1","2","3","4","5","6","7","8","9","10"],"controller_mute_button":["off","controller speaker"],"controller_speaker_phone":["off","on"],"controller_cop_scanner":["off","on"],"controller_connection":["auto","bluetooth","usb"],"controller_vibration_strength":["off","1","2","3","4","5","6","7","8","9","10"],"controller_haptics_boost":["off","low","medium","high","max"],"controller_trigger_strength":["off","1","2","3","4","5","6","7","8","9","10","11","12","13","14","15","16","17","18","19","20"],"controller_trigger_aim":["off","1","2","3","4","5","6","7","8","9","10","11","12","13","14","15","16","17","18","19","20"],"controller_trigger_shoot":["off","1","2","3","4","5","6","7","8","9","10","11","12","13","14","15","16","17","18","19","20"],"controller_trigger_brake":["off","1","2","3","4","5","6","7","8","9","10","11","12","13","14","15","16","17","18","19","20"],"controller_trigger_gas":["off","1","2","3","4","5","6","7","8","9","10","11","12","13","14","15","16","17","18","19","20"],"controller_trigger_stiffness":["off","1","2","3","4","5","6","7","8","9","10"],"controller_touchpad":["off","map","swipes","map and swipes"],"controller_touchpad_sensitivity":["1","2","3","4","5","6","7","8","9","10"],"controller_touchpad_invert":["off","on"],"controller_swipe_up":["off","cross","circle","square","triangle","L1","R1","L2","R2","L3","R3","d-pad up","d-pad down","d-pad left","d-pad right","options","touchpad click"],"controller_swipe_down":["off","cross","circle","square","triangle","L1","R1","L2","R2","L3","R3","d-pad up","d-pad down","d-pad left","d-pad right","options","touchpad click"],"controller_swipe_left":["off","cross","circle","square","triangle","L1","R1","L2","R2","L3","R3","d-pad up","d-pad down","d-pad left","d-pad right","options","touchpad click"],"controller_swipe_right":["off","cross","circle","square","triangle","L1","R1","L2","R2","L3","R3","d-pad up","d-pad down","d-pad left","d-pad right","options","touchpad click"],"controller_swipe_up_hold":["off","cross","circle","square","triangle","L1","R1","L2","R2","L3","R3","d-pad up","d-pad down","d-pad left","d-pad right","options","touchpad click"],"controller_swipe_down_hold":["off","cross","circle","square","triangle","L1","R1","L2","R2","L3","R3","d-pad up","d-pad down","d-pad left","d-pad right","options","touchpad click"],"controller_swipe_left_hold":["off","cross","circle","square","triangle","L1","R1","L2","R2","L3","R3","d-pad up","d-pad down","d-pad left","d-pad right","options","touchpad click"],"controller_swipe_right_hold":["off","cross","circle","square","triangle","L1","R1","L2","R2","L3","R3","d-pad up","d-pad down","d-pad left","d-pad right","options","touchpad click"],"controller_remap_cross":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_circle":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_square":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_triangle":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_l1":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_r1":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_l2":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_r2":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_l3":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_r3":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_up":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_down":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_left":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_right":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_options":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_touchpad_click":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_drive_cross":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_drive_circle":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_drive_square":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_drive_triangle":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_drive_l1":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_drive_r1":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_drive_l2":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_drive_r2":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_drive_l3":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_drive_r3":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_drive_up":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_drive_down":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_drive_left":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_drive_right":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_drive_options":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_drive_touchpad_click":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_boat_cross":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_boat_circle":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_boat_square":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_boat_triangle":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_boat_l1":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_boat_r1":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_boat_l2":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_boat_r2":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_boat_l3":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_boat_r3":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_boat_up":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_boat_down":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_boat_left":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_boat_right":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_boat_options":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_boat_touchpad_click":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_fly_cross":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_fly_circle":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_fly_square":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_fly_triangle":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_fly_l1":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_fly_r1":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_fly_l2":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_fly_r2":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_fly_l3":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_fly_r3":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_fly_up":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_fly_down":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_fly_left":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_fly_right":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_fly_options":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_fly_touchpad_click":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_drone_cross":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_drone_circle":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_drone_square":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_drone_triangle":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_drone_l1":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_drone_r1":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_drone_l2":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_drone_r2":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_drone_l3":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_drone_r3":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_drone_up":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_drone_down":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_drone_left":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_drone_right":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_drone_options":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_remap_drone_touchpad_click":["cross / A","circle / B","square / X","triangle / Y","L1 / LB","R1 / RB","L2 / LT","R2 / RT","L3 / LS","R3 / RS","d-pad up","d-pad down","d-pad left","d-pad right","options / Menu","touchpad click / View"],"controller_edge_left_paddle":["off","cross","circle","square","triangle","L1","R1","L2","R2","L3","R3","d-pad up","d-pad down","d-pad left","d-pad right","options","touchpad click"],"controller_edge_right_paddle":["off","cross","circle","square","triangle","L1","R1","L2","R2","L3","R3","d-pad up","d-pad down","d-pad left","d-pad right","options","touchpad click"],"controller_edge_left_fn":["off","cross","circle","square","triangle","L1","R1","L2","R2","L3","R3","d-pad up","d-pad down","d-pad left","d-pad right","options","touchpad click"],"controller_edge_right_fn":["off","cross","circle","square","triangle","L1","R1","L2","R2","L3","R3","d-pad up","d-pad down","d-pad left","d-pad right","options","touchpad click"],"desired_fps":["30","40","60"],"directional_shadow_quality":["low","medium","high","ultra"],"global_illumination_quality":["low","medium","high","ultra"],"graphics_quality_preset":["0","1","2","3"],"lighting_quality":["low","medium","high","ultra"],"local_shadow_quality":["low","medium","high","ultra"],"mirror_quality":["low","medium","high","ultra"],"particle_quality":["low","medium","high","ultra"],"reflection_quality":["low","medium","high","ultra"],"subsurface_scatter_quality":["low","medium","high","ultra"],"tessellation":["low","medium","high","ultra"],"texture_quality":["low","medium","high","ultra"],"volumetrics_quality":["low","medium","high","ultra"],"water_quality":["low","medium","high","ultra"],"async_compute_enabled":["off","on"],"alpha_transmission":["low","medium","high","ultra"],"bvh_quality":["low","medium","high","ultra"],"damage_models_enabled":["off","on"],"decal_quality":["low","medium","high","ultra"],"decoration_resolution_shift":["0","1","2","3"],"deepsurface_quality":["low","medium","high","ultra"],"directional_screen_space_shadow_quality":["0","1","2","3"],"fur_display_quality":["low","medium","high","ultra"],"grass_lod":["0.25","0.5","0.75","1","1.5","2","4"],"hair_gpu_memory_budget":["low","medium","high","ultra"],"hair_simulation_quality":["low","medium","high","ultra"],"lod_scale":["0.25","0.5","0.75","1","1.5","2","4"],"tex_lod_scale_global":["0.25","0.5","0.75","1","1.5","2","4"],"tex_lod_scale_mat_high":["0.0625","0.125","0.1875","0.25","0.375","0.5","1"],"tex_lod_scale_mat_med":["0.125","0.25","0.375","0.5","0.75","1","2"],"tex_lod_scale_mat_low":["0.25","0.5","0.75","1","1.5","2","4"],"tex_lod_scale_buildings":["0.25","0.5","0.75","1","1.5","2","4"],"tex_lod_scale_objects":["0.25","0.5","0.75","1","1.5","2","4"],"tex_lod_scale_hd":["0.25","0.5","0.75","1","1.5","2","4"],"tex_lod_scale_orphan_hd":["0.25","0.5","0.75","1","1.5","2","4"],"tex_lod_scale_lod":["0.5","1","1.5","2","3","4","8"],"tex_lod_scale_slod1":["1","2","3","4","6","8","16"],"tex_lod_scale_slod2":["2","4","6","8","12","16","32"],"tex_lod_scale_slod3":["4","8","12","16","24","32","64"],"tex_lod_scale_slod4":["8","16","24","32","48","64","128"],"small_cull_threshold":["0","0.5","1","2","4"],"max_tex_upgrades_per_frame":["1","2","5","10","20","40"],"texture_streaming_quality":["low","medium","high","ultra"],"lens_flares_screen_res_div_exponent":["0","1","2","3","4"],"ped_max_texture_quality":["low","medium","high","ultra"],"ped_prop_max_texture_quality":["low","medium","high","ultra"],"pom_quality":["low","medium","high","ultra"],"rt_directional_shadows":["low","medium","high","ultra"],"rt_local_shadows":["low","medium","high","ultra"],"rt_lod_light_shadows":["off","on"],"rt_dynamic_shadows":["off","on"],"shadow_alpha_shadow_quality":["low","medium","high","ultra"],"shadow_alpha_tinted_shadows":["off","on"],"shadow_grass_shadows":["low","medium","high","ultra"],"shadow_long_shadows":["off","on"],"shadow_particle_shadows":["off","on"],"shadow_soft_shadows":["low","medium","high","ultra"],"sharpen_intensity":["0","0.25","0.5","0.75","1","1.25","1.5","2"],"ssro_sample_count":["1","2","4","8"],"transfer_queues_enabled":["off","on"],"tree_quality":["low","medium","high","ultra"],"tree_tessellation_enabled":["off","on"],"imposter_quality":["low","medium","high","ultra"],"vehicle_lod_bias":["-1","-0.5","0","0.5","1"],"vehicle_max_texture_quality":["low","medium","high","ultra"],"vehicle_hd_count":["0","1","2","3","4","6","8"],"volumetrics_lighting_quality":["low","medium","high","ultra"],"volumetrics_raymarch_resolution_unclamped":["off","on"],"water_lighting_quality":["low","medium","high","ultra"],"water_reflection_res_x":["256","512","1024","2048"],"water_reflection_res_y":["128","256","512","1024"],"water_reflection_ssr":["off","on"],"water_simulation_quality":["low","medium","high","ultra"],"water_surface_wave_sim_quality":["low","medium","high","ultra"],"water_tessellation_quality":["low","medium","high","ultra"],"weapon_max_texture_quality":["low","medium","high","ultra"],"world_height_shadow_quality":["0","1","2","3"],"map_msaa":["off","on"],"vrs_enabled":["off","on"],"timecycle_quality":["low","medium","high","ultra"],"manual_mip_bias":["-2","-1","-0.5","0","0.5","1"]},["desired_fps","directional_shadow_quality","global_illumination_quality","graphics_quality_preset","lighting_quality","local_shadow_quality","mirror_quality","particle_quality","reflection_quality","subsurface_scatter_quality","tessellation","texture_quality","volumetrics_quality","water_quality","async_compute_enabled","alpha_transmission","bvh_quality","damage_models_enabled","decal_quality","decoration_resolution_shift","deepsurface_quality","directional_screen_space_shadow_quality","fur_display_quality","grass_lod","hair_gpu_memory_budget","hair_simulation_quality","lod_scale","tex_lod_scale_global","tex_lod_scale_mat_high","tex_lod_scale_mat_med","tex_lod_scale_mat_low","tex_lod_scale_buildings","tex_lod_scale_objects","tex_lod_scale_hd","tex_lod_scale_orphan_hd","tex_lod_scale_lod","tex_lod_scale_slod1","tex_lod_scale_slod2","tex_lod_scale_slod3","tex_lod_scale_slod4","small_cull_threshold","max_tex_upgrades_per_frame","texture_streaming_quality","lens_flares_screen_res_div_exponent","ped_max_texture_quality","ped_prop_max_texture_quality","pom_quality","rt_directional_shadows","rt_local_shadows","rt_lod_light_shadows","rt_dynamic_shadows","shadow_alpha_shadow_quality","shadow_alpha_tinted_shadows","shadow_grass_shadows","shadow_long_shadows","shadow_particle_shadows","shadow_soft_shadows","sharpen_intensity","ssro_sample_count","transfer_queues_enabled","tree_quality","tree_tessellation_enabled","imposter_quality","vehicle_lod_bias","vehicle_max_texture_quality","vehicle_hd_count","volumetrics_lighting_quality","volumetrics_raymarch_resolution_unclamped","water_lighting_quality","water_reflection_res_x","water_reflection_res_y","water_reflection_ssr","water_simulation_quality","water_surface_wave_sim_quality","water_tessellation_quality","weapon_max_texture_quality","world_height_shadow_quality","map_msaa","vrs_enabled","timecycle_quality","manual_mip_bias"]]
TEQ='https://github.com/recompdev/tequila/releases/download/v0.7.1/tequila-win64.zip'
TEQ_HASH='aff51d8bab8cb6787d451f948cfe1688badac92b69701e8508a6015f3e381844'
def inventory():
    osname=platform.system()
    result=dict(system=osname,cpu=os.cpu_count() or 1,name='Не определено',ram=0,gpu=0,width=0,height=0)
    if osname=='Windows':
        ps=Path(os.environ['SystemRoot'])/'System32/WindowsPowerShell/v1.0/powershell.exe'
        query=r"""[Console]::OutputEncoding=[Text.Encoding]::UTF8
$gpu=Get-ChildItem 'HKLM:\SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}' -ErrorAction SilentlyContinue | Get-ItemProperty -ErrorAction SilentlyContinue | Where-Object { $_.DriverDesc } | Sort-Object { [double]$_.'HardwareInformation.qwMemorySize' } -Descending | Select-Object -First 1
$monitor=Get-CimInstance Win32_VideoController | Where-Object CurrentHorizontalResolution | Select-Object -First 1
@{name=$gpu.DriverDesc;gpu=[math]::Round($gpu.'HardwareInformation.qwMemorySize'/1GB,2);ram=[math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory/1GB,2);width=$monitor.CurrentHorizontalResolution;height=$monitor.CurrentVerticalResolution} | ConvertTo-Json -Compress"""
        try:
            obj=json.loads(subprocess.check_output([str(ps),'-NoProfile','-Command',query],creationflags=subprocess.CREATE_NO_WINDOW,timeout=14).decode('utf-8-sig'))
            result.update({k:v for k,v in obj.items() if v})
        except Exception:pass
    elif osname=='Linux':
        result['ram']=round(os.sysconf('SC_PAGE_SIZE')*os.sysconf('SC_PHYS_PAGES')/2**30,1)
        for p in Path('/sys/class/drm').glob('card[0-9]*/device/vendor'):
            if p.read_text().strip()=='0x1002':
                result['name']='AMD Radeon'
                size=p.parent/'mem_info_vram_total'
                if size.exists():result['gpu']=round(int(size.read_text())/2**30,2)
        if shutil.which('nvidia-smi'):
            try:
                line=subprocess.check_output(['nvidia-smi','--query-gpu=name,memory.total','--format=csv,noheader,nounits'],timeout=5,text=True).splitlines()[0]
                result['name'],size=line.rsplit(',',1);result['gpu']=round(int(size)/1024,2)
            except Exception:pass
    return result
def watch():
    with urlopen('https://raw.githubusercontent.com/4lwayz/portwatch-vi/main/data/tracker.json',timeout=9) as f:
        d=json.loads(f.read(4000000))
    return [[str(e.get('name',''))[:60],', '.join(e.get('gpu') or [])[:60]] for e in d['efforts'][:60] if e.get('repo')]
def unpack(z,dst):
    with zipfile.ZipFile(z) as f:
        if len(f.infolist())>12000 or sum(x.file_size for x in f.infolist())>2500000000:raise ValueError('Размер пакета')
        for a in f.infolist():
            parts=a.filename.replace(chr(92),'/').rstrip('/').split('/')
            if stat.S_ISLNK(a.external_attr>>16) or any(not x or ':' in x or x.endswith((' ','.')) or re.fullmatch(r'(?i)(con|aux|prn|nul|com[0-9]|lpt[0-9])(\..*)?',x) for x in parts):raise ValueError('Неверный путь ZIP')
            p=dst.joinpath(*parts)
            if not a.is_dir():
                p.parent.mkdir(parents=True,exist_ok=True)
                with f.open(a) as src,p.open('xb') as out:shutil.copyfileobj(src,out)
    matches=list(dst.rglob('tequila-launcher.exe'))
    if len(matches)!=1:raise ValueError('В пакете нет однозначного пути к лаунчеру')
    return matches[0].parent.relative_to(dst)
def install():
    global progress
    progress='Подключаемся к GitHub…'
    if os.name!='nt' or 'RTX' not in inventory()['name'].upper():raise ValueError('Требуются Windows и NVIDIA RTX')
    folder=root/'engines';folder.mkdir(exist_ok=True)
    final=folder/'tequila-0.7.1'
    if final.exists():raise ValueError('Версия уже установлена')
    with tempfile.TemporaryDirectory(dir=folder) as temp:
        p=Path(temp)
        with urlopen(TEQ,timeout=50) as f,(p/'package').open('wb') as out:
            u=urlparse(f.geturl())
            if u.scheme!='https' or u.hostname not in ('github.com','release-assets.githubusercontent.com','objects.githubusercontent.com'):raise ValueError('Недоверенный источник')
            while chunk:=f.read(1048576):
                if out.tell()+len(chunk)>512000000:raise ValueError('Большой пакет')
                out.write(chunk)
                progress=f'Загрузка Tequila · {out.tell()/1000000:.1f} из 54,5 МБ'
        progress='Проверяем файлы…'
        check(p/'package',TEQ_HASH)
        sub=unpack(p/'package',p/'client')
        (p/'client').rename(final)
        return str(final/sub)
def apply_profile(s,env,r):
    profile=s.get('profile',{})
    data=s.get('data','')
    for k,var in [('data','LARP_DATA_DIR'),('mods','LARP_MODS_DIR'),('cache','LARP_CACHE_DIR')]:
        if s.get(k):
            path=Path(s[k])
            if not path.is_absolute() or not path.is_dir():raise ValueError('Проверьте путь '+k)
            env[var]=str(path)
    if s.get('mods'):env['LARP_MODS_DIR_ONLY']='1'
    if s.get('nomods'):env['LARP_NO_MODS']='1'
    elif s.get('managedMods'):env['LARP_NO_MODS']='0'
    if s.get('stable'):
        env.update(LARP_DSTORAGE_STORE_ZLIB='0',LARP_FILLED_LEVELS='1')
    if s.get('pool'):
        hw=inventory()
        if hw['gpu']<14 or hw['ram']<24:raise ValueError('12G требует от 14 ГиБ VRAM и 24 ГиБ ОЗУ')
    env['LARP_STREAM_POOL_12G']='1' if s.get('pool') else '0'
    changes={}
    for k,v in profile.items():
        if k not in SCHEMA or v not in SCHEMA[k]+['default']:raise ValueError('Недопустимое значение '+k)
        if k=='resolution':
            if v!='default':env['LARP_RESOLUTION']=v
        else:changes[k]=v
    if not changes:return
    directory=Path(data or env.get('LARP_DATA_DIR') or (r/'data' if (r/'data').is_dir() else Path(os.environ['LOCALAPPDATA'])/'larp/data'))/'7952987A'
    directory.mkdir(parents=True,exist_ok=True)
    p=directory/'settings.ini'
    before=p.read_bytes() if p.exists() else b''
    text=before.decode('utf-8-sig')
    lines=text.splitlines()
    existing={}
    for i,line in enumerate(lines):
        m=re.match(r'^(\s*([A-Za-z0-9_]+)\s*=\s*)([^#;]*)(.*)$',line)
        if m:
            key=m[2];existing[key]=m[3].strip()
            if key in changes:lines[i]=m[4] if changes[key]=='default' else m[1]+changes[key]+(' '+m[4] if m[4] else '')
    existing2={**existing,**changes}
    if existing2.get('panel_key') not in (None,'default') and existing2.get('menu_key')==existing2['panel_key']:raise ValueError('Назначьте разные клавиши панели и меню')
    lines.extend(k+' = '+v for k,v in changes.items() if k not in existing and v!='default')
    after=('\r\n'.join(lines)+'\r\n').encode('utf-8-sig' if before.startswith(b'\xef\xbb\xbf') else 'utf8')
    if after==before:return
    if p.exists():
        backup=p.with_suffix('.ini.graphite.bak')
        if not backup.exists():backup.write_bytes(before)
    with tempfile.NamedTemporaryFile(dir=directory,delete=False) as f:f.write(after)
    tmp=Path(f.name)
    try:
        if (p.read_bytes() if p.exists() else b'')!=before:raise ValueError('Настройки изменились во время записи')
        tmp.replace(p)
    finally:tmp.unlink(missing_ok=True)

def check(p,sha):
    if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=sha:raise ValueError('Нет проверенного файла '+p.name+' · выберите исходную папку релиза')
import contextlib
PACKAGES={"D3D12": ["https://api.nuget.org/v3-flatcontainer/microsoft.direct3d.d3d12/1.620.2/microsoft.direct3d.d3d12.1.620.2.nupkg", "70489669c2bbeaf318b62d72b0ac3e753d521387bfc848c9763791c4e920bfcc", "D3D12", [["D3D12Core.dll", "70a6d47d335b4a15180544c01a35b84474522a369dc582d85fe057313a3aeaa0", "build/native/bin/x64/D3D12Core.dll"], ["LICENSE.txt", "c30b054818f141f016901bbb6260069bed3bdb0ee30bbad52f389258ec1a50af", "LICENSE.txt"], ["LICENSE-CODE.txt", "903df5512f7d02609fed0c780a9b704f5a3eeb6e4d84ebe42a29845c81899a3c", "LICENSE-CODE.txt"]]], "DLSS": ["https://github.com/NVIDIA/DLSS/raw/9981c6350dc58c0ce21f024fd65e31e851c31689", "", "dlss", [["nvngx_dlss.dll", "d00b5b0ab29c3ca101b70c3a5ecb3a01b7ef33766a3383a28a18623083e6123e", "lib/Windows_x86_64/rel/nvngx_dlss.dll"], ["LICENSE.txt", "d4216e39ebef5f9b50a6712ebb37beeb5379862a67733a9999c651f21592aaf0", "LICENSE.txt"]]], "FSR": ["https://github.com/GPUOpen-LibrariesAndSDKs/FidelityFX-SDK/raw/7539ae8b6568ad29ed78a753404351daf3b5cca7/Kits/FidelityFX", "", "fsr", [["amd_fidelityfx_loader_dx12.dll", "e2191d3c0828be45eb8affd4e3ec0378f2293adc345b772a7170edcf3b021ecb", "signedbin/amd_fidelityfx_loader_dx12.dll"], ["amd_fidelityfx_upscaler_dx12.dll", "aad4fccccb29084a655f9a4f9f613bd22c8c03fb4a0f8840148cc6543b4ccace", "signedbin/amd_fidelityfx_upscaler_dx12.dll"], ["amd_fidelityfx_framegeneration_dx12.dll", "e6843252f58b0341a0d80f6a20bc0d840643ee95bc48c22cac08745344577bb6", "signedbin/amd_fidelityfx_framegeneration_dx12.dll"], ["LICENSE.md", "32357259b965d6a8001e9e508ba60eda6034027c5923a7d226ffbaff813c2bfb", "docs/license.md"]]], "Streamline": ["https://github.com/NVIDIA-RTX/Streamline/releases/download/v2.14.16/streamline-sdk-v2.14.16.zip", "32041e51db0cab709a271b72a352281b690c2abbd669a827809401a5dd23956b", "streamline", [["sl.interposer.dll", "b1d7395aebd7b9722841d64dcf7433680020b6a8e421f851c16d5ba0c2182edf", "bin/x64/sl.interposer.dll"], ["sl.common.dll", "38eea3b4209afc455636ea372b5933d65fcc13becec6c84d101dcfc4d8648f75", "bin/x64/sl.common.dll"], ["sl.dlss_g.dll", "3ed9538df724993bea8a050195a6a78b9c8c8a566d5b05ade477aab3c390e90f", "bin/x64/sl.dlss_g.dll"], ["sl.reflex.dll", "443577e869352436ff7ec8f4d9c90418d3e95368436ce219261e0f4f07a38122", "bin/x64/sl.reflex.dll"], ["sl.pcl.dll", "5698c38e722318681f215c9fe68e45b9bedd51378acc699d8eee26e961e57770", "bin/x64/sl.pcl.dll"], ["nvngx_dlssg.dll", "8d59d49b36410dd6b62fef2503a5871d347415bd85d943fa0848563a95dd50c7", "bin/x64/nvngx_dlssg.dll"], ["license.txt", "7b6f23e7d6f3ad6292f9308d2b42cdc3d82ae4e9b2abb55f230279d83bedd43d", "license.txt"], ["3rd-party-licenses.md", "cb251639994465f31d2178c16acedf1ff4f9cef1c370a09782ed36d4c86c1dca", "3rd-party-licenses.md"], ["nvngx_dlss.license.txt", "3027f23ca5a46dd9cb8183fbd522983a86f64d7daac5982912bf9f214671f294", "bin/x64/nvngx_dlss.license.txt"], ["reflex.license.txt", "ebf83c07fb3b2939908c3795d887afde3161c89a28ba391724efc784ce1bdabe", "bin/x64/reflex.license.txt"]]], "SDL3": ["https://github.com/libsdl-org/SDL/releases/download/release-3.4.20/SDL3-3.4.20-win32-x64.zip", "368bed8b24e44ad9ea372990814f2343fcfb9e468abb7f8f4a3bc146c7304752", "", [["SDL3.dll", "66844f10251cc1c10619ed5d8e4e3224f564900ee6d69ba87d63de782addae40", "SDL3.dll"], ["sdl3-license.txt", "1c040b8271b37e5076359f8fd54240e371114112924d2df81ef87c7d6a1dfdfd", "LICENSE.txt"]]]}
progress=''
def retrieve(url,dest,sha,cap=512*1024*1024):
    global progress
    digest=hashlib.sha256()
    with urlopen(url,timeout=45) as response,dest.open('xb') as out:
        if urlparse(response.geturl()).scheme!='https':raise ValueError('Небезопасная переадресация')
        while block:=response.read(524288):
            if out.tell()+len(block)>cap:raise ValueError('Размер превышен')
            digest.update(block);out.write(block)
            progress='Загрузка · '+dest.name+' · '+str(out.tell()//1048576)+' МБ'
    if digest.hexdigest()!=sha:raise ValueError('Контрольная сумма не совпала · '+dest.name)
def filehash(p):
    with p.open("rb") as stream:
        digest=hashlib.sha256()
        while block:=stream.read(524288):digest.update(block)
        return digest.hexdigest()
def module(r,name):
    global progress
    url,sha,folder,files=PACKAGES[name]
    dest=r/folder
    if dest.resolve()!=r.resolve()/folder:raise ValueError('Папка компонента перенаправлена')
    todo=[]
    for filename,h,src in files:
        p=dest/filename
        if p.is_symlink():raise ValueError('Ссылка вместо файла · '+filename)
        if not p.exists():todo.append((filename,h,src))
        elif filehash(p)!=h:raise ValueError('Другая версия '+filename+' · файл сохранён. Выберите чистую папку сборки.')
    if not todo:return
    progress='Подготовка · '+name
    with tempfile.TemporaryDirectory(dir=r) as td,contextlib.ExitStack() as stack:
        stage=Path(td)
        if sha:
            archive=stage/(name+'.zip')
            retrieve(url,archive,sha)
            z=stack.enter_context(zipfile.ZipFile(archive))
        for filename,h,src in todo:
            tmp=stage/filename
            if sha:
                names=[v for v in z.namelist() if v.lower()==src.lower()] or [v for v in z.namelist() if v.lower().endswith('/'+src.lower())]
                if len(names)!=1 or z.getinfo(names[0]).file_size>268435456:raise ValueError('Структура пакета изменилась · '+src)
                with z.open(names[0]) as inp,tmp.open('xb') as out:shutil.copyfileobj(inp,out)
                if filehash(tmp)!=h:raise ValueError('Ошибка проверки · '+filename)
            else:retrieve(url+'/'+src,tmp,h)
        dest.mkdir(exist_ok=True)
        added=[]
        try:
            for filename,_,_ in sorted(todo,key=lambda item:item[0].lower().endswith('.dll')):
                target=dest/filename
                if target.exists():raise ValueError('Файл изменился · '+filename)
                (stage/filename).rename(target);added.append(target)
        except Exception:
            for path in reversed(added):path.unlink(missing_ok=True)
            raise
def required(s):
    p=s.get('profile',{})
    needs=['D3D12']
    if p.get('upscaler')=='dlss':needs.append('DLSS')
    if p.get('upscaler')=='fsr' or (p.get('frame_generator')=='fsr' and p.get('frame_generation') not in ('off','default',None)):needs.append('FSR')
    if p.get('reflex') in ('on','boost') or (p.get('frame_generator')=='dlss' and p.get('frame_generation') not in ('off','default',None)):needs.append('Streamline')
    if s.get('sdl'):needs.append('SDL3')
    return needs

def winpick(a):
    # Windows Forms uses the built-in Windows PowerShell host. Only fixed commands.
    ps=Path(os.environ['SystemRoot'])/'System32/WindowsPowerShell/v1.0/powershell.exe'
    query='[Console]::OutputEncoding=[Text.Encoding]::UTF8;Add-Type -AssemblyName System.Windows.Forms;'
    if a=='mod':query+="$d=New-Object Windows.Forms.OpenFileDialog;$d.Filter='Mods|*.asi;*.dll';if($d.ShowDialog() -eq 'OK'){$d.FileName}"
    elif a=='game':query+="$d=New-Object Windows.Forms.OpenFileDialog;$d.Filter='EXE|*.exe';if($d.ShowDialog() -eq 'OK'){$d.FileName}"
    else:query+="$d=New-Object Windows.Forms.FolderBrowserDialog;if($d.ShowDialog() -eq 'OK'){$d.SelectedPath}"
    return subprocess.check_output([str(ps),'-NoProfile','-STA','-Command',query],creationflags=subprocess.CREATE_NO_WINDOW).decode('utf-8-sig').strip()
KEYS={'MoveUp':'W','MoveDown':'S','MoveLeft':'A','MoveRight':'D','RT':'Mouse1','LT':'Mouse2','A':'Shift, Enter','B':'R, Backspace','X':'Space, X','Y':'F','LB':'Tab','RB':'Q, Mouse5','LS':'Ctrl','RS':'C, Mouse3','Menu':'Esc','View':'V','DpadUp':'Up','DpadDown':'Down','DpadLeft':'Left','DpadRight':'E, Right'}
AVAILABLE=list('ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789')+['Mouse1','Mouse2','Mouse3','Mouse4','Mouse5','Shift','Space','Ctrl','Tab','Esc','Enter','Backspace','Up','Down','Left','Right']
def input_profile(s,r,env):
    if not s.get('customInput'):return
    bindings=dict(KEYS)
    for key,v in s.get('bindings',{}).items():
        if key not in KEYS or v not in AVAILABLE:raise ValueError('Проверьте назначение клавиш')
        bindings[key]=v
    aim=int(s.get('aim',100))
    if not 10<=aim<=300:raise ValueError('Проверьте чувствительность')
    bindings.update(NativeAim=1,AimSensitivity=f'{aim*0.000015:.7f}',InvertY=int(bool(s.get('invert'))),MenuMouse=1)
    path=root/'graphite-bindings.ini'
    temp=path.with_suffix('.tmp')
    temp.write_text(''.join(f'{key} = {value}\n' for key,value in bindings.items()),'utf8')
    temp.replace(path)
    env['LARP_MNK_BINDINGS']=str(path)

def manage_mod(a,s):
    loc=root/'mods'/'vodka'
    loc.mkdir(parents=True,exist_ok=True)
    if a=='addMod':
        path=winpick('mod')
        if not path:return None
        src=Path(path)
        if not src.is_file() or src.suffix.lower() not in ('.asi','.dll'):raise ValueError('Поддерживаются .asi и .dll')
        dest=loc/(src.name+'.disabled')
        if (loc/src.name).exists() or dest.exists():raise ValueError('Такой мод уже добавлен')
        with tempfile.TemporaryDirectory(dir=loc) as td:
            tmp=Path(td)/'import'
            shutil.copyfile(src,tmp)
            tmp.rename(dest)
    if a=='switchMod':
        name=s.get('modFile','')
        if not re.fullmatch(r'[^/\\:]+\.(?:asi|dll)(?:\.disabled)?',name,re.I):raise ValueError('Неверное имя')
        src=loc/name
        if src.is_symlink() or not src.is_file():raise ValueError('Файл недоступен')
        dest=loc/(name[:-9] if name.endswith('.disabled') else name+'.disabled')
        if dest.exists():raise ValueError('Конфликт имён')
        src.rename(dest)
    return [p.name for p in sorted(loc.iterdir()) if p.is_file() and not p.is_symlink() and p.name.lower().endswith(('.dll','.asi','.dll.disabled','.asi.disabled'))]

def plan(s,action):
    r=Path(s['folder'])
    game=Path(s['game'])
    if not r.is_absolute() or not r.is_dir():raise ValueError('Выберите папку сборки')
    env=os.environ.copy()
    ps=[str(Path(os.getenv('SystemRoot','C:/Windows'))/'System32/WindowsPowerShell/v1.0/powershell.exe'),'-NoProfile','-File']
    if s['engine']=='t' or os.name!='nt':
        if action!='play':raise ValueError('Откройте штатный лаунчер')
        exe=r/('tequila-launcher.exe' if s['engine']=='t' else 'vodka-launcher')
        if not exe.is_file():raise ValueError('Не найден '+exe.name)
        if os.name!='nt' and s['engine']!='v':raise ValueError('Только Windows')
        return [str(exe)],r,env
    if action not in ('play','warm') or not game.is_absolute() or not game.is_file() or game.suffix.lower()!='.exe':raise ValueError('Выберите EXE игры')
    if s['engine']=='r':
        check(r/'source/target/release/darner.exe','a7d192d8c6e93305d1ec2fcb7ac2578007052fc7da34d6c3c1d4e6e8a8d835cf')
        script=r/'Launch-Huilov745.ps1'
        check(script,'50779c5f787e4f7b74cb7ab551e4cb8365fff608f0b3d941d5e661c3d4b41cf4')
        if action!='play':raise ValueError('Для R8 используйте полный прогрев при старте')
        flags=['-FullPreload'] if s.get('full') else []
        if s.get('cache'):
            if not Path(s['cache']).is_dir():raise ValueError('Проверьте путь к кэшу')
            flags+=['-CacheDir',s['cache']]
        return ps+[str(script),'-GameDir',str(game.parent)]+flags+(['-Diagnostic30'] if s['fps']=='30' else []),r,env
    scope=int(s.get('scope',100))
    if not 20<=scope<=200:raise ValueError('Чувствительность от 20 до 200%')
    exe=r/('huilov-scope.exe' if scope!=100 else 'huilov-12g.exe' if s.get('pool') and not (r/'huilov-scope.exe').is_file() else 'huilov-scope.exe' if s.get('pool') else 'vodka.exe')
    env['HUILOV_SCOPE_PERCENT']=str(scope)
    if not exe.is_file():raise ValueError('Не найден '+exe.name)
    console='series-x' if s.get('seriesX') else 'series-s'
    if s.get('automatic',True):
        for name in required(s):
            if not (r/parts[name]).is_file() or name in ('FSR','Streamline'):
                module(r,name)
    if not (r/parts['D3D12']).is_file():raise ValueError('Установите D3D12 в разделе «Модули»')
    if s['fps'] in ('30','60'):env['LARP_FRAME_RATE']=s['fps']
    for k,d in [('DLSS_PATH','dlss'),('STREAMLINE_DIR','streamline'),('FSR_PATH','fsr')]:
        if (r/d).is_dir():env['LARP_'+k]=str(r/d)
    if s.get('managedMods'):
        loc=root/'mods'/'vodka'
        loc.mkdir(parents=True,exist_ok=True)
        s=dict(s,mods=str(loc))
    input_profile(s,r,env)
    apply_profile(s,env,r)
    if action=='warm':return [str(exe),'prepare-shaders',str(game.parent),'--console',console]+(['--pipelines'] if s.get('full') else ['--prepare-mode','balanced']),r,env
    return [str(exe),'run',str(game),'--execute','--console',console],r,env
lock=threading.Lock()
child=None
def api(a,s):
    global child
    global progress
    if a=='controls':return [KEYS,AVAILABLE]
    if a in ('listMods','addMod','switchMod'):
        if s.get('engine')!='v':raise ValueError('Выберите VODKA')
        if a!='listMods' and child and child.poll() is None:raise ValueError('Сначала закройте игру')
        return manage_mod(a,s)
    if a in parts or a=='prepare':
        if child and child.poll() is None:raise ValueError('Сначала закройте игру')
        folder=Path(s['folder'])
        if os.name!='nt' or s['engine']!='v' or not folder.is_absolute() or not (folder/'vodka.exe').is_file():raise ValueError('Выберите папку с vodka.exe')
        for name in (required(s) if a=='prepare' else [a]):module(folder,name)
        return 'Готово · компоненты проверены'
    if a=='schema':return [SCHEMA,ADV,platform.system()]
    if a=='spec':return inventory()
    if a=='watch':return watch()
    if a=='install':
        if child and child.poll() is None:raise ValueError('Сначала закройте игру')
        return install()
    if a=='load':
        settings=json.loads(cfg.read_text('utf8')) if cfg.exists() else {}
        installed=root/'engines/tequila-0.7.1'
        if (installed/'tequila-launcher.exe').is_file():
            settings.setdefault('folders',{}).setdefault('t',str(installed))
        locations=settings.setdefault('folders',{})
        for engine,exe in [('v','vodka.exe' if os.name=='nt' else 'vodka-launcher'),('r','Launch-Huilov745.ps1'),('t','tequila-launcher.exe')]:
            if not (Path(locations.get(engine,'')).is_absolute() and (Path(locations[engine])/exe).is_file()):
                locations.pop(engine,None)
        if settings.get('game') and not Path(settings['game']).is_file():settings['game']=''
        if not locations.get(settings.get('engine')) and locations:settings['engine']=next(iter(locations))
        return settings
    if a=='status':
        p=Path(s['folder'])
        return dict(scope=p.is_absolute() and (p/'huilov-scope.exe').is_file(),patch=p.is_absolute() and any((p/file).is_file() for file in ('huilov-scope.exe','huilov-12g.exe')),update=os.getenv("GRAPHITE_STATUS","Проверка не проводилась"),build=here.name,auto=not (root/'manual').exists(),installed=[k for k,v in parts.items() if p.is_absolute() and (p/v).is_file()],busy=child is not None and child.poll() is None)
    if a=='save':
        tmp=cfg.with_suffix('.tmp')
        tmp.write_text(json.dumps(s),'utf8')
        tmp.replace(cfg)
        return 'Сохранено'
    if a=='auto':
        f=root/'manual'
        if f.exists():f.unlink()
        else:f.touch()
        return 'Настройки обновлены'
    if a in ('folder','game','cache','mods','data'):
        if os.name=='nt':return winpick(a)
        import tkinter as tk
        from tkinter import filedialog
        w=tk.Tk();w.withdraw();w.attributes('-topmost',True)
        try:return filedialog.askdirectory(parent=w) if a!='game' else filedialog.askopenfilename(parent=w,filetypes=[('EXE','*.exe')])
        finally:w.destroy()
    if child and child.poll() is None:raise ValueError('Дождитесь завершения процесса')
    cmd,cwd,env=plan(s,a)
    if os.name!='nt' and a!='play':raise ValueError('Только Windows')
    if a=='play':
        child=subprocess.Popen(cmd,cwd=cwd,env=env,creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' and s['engine']=='r' else 0)
        time.sleep(1)
        if child.poll() not in (None,0):raise ValueError('Ошибка запуска · проверьте консоль')
        return 'Команда запуска отправлена'
    subprocess.run(cmd,cwd=cwd,env=env,check=True)
    if a=='warm':return 'Подготовка шейдеров завершена'

token=secrets.token_hex(24)
last=time.time()
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def reply(self,data,typ):
        self.send_response(200)
        self.send_header('Content-Type',typ+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; frame-ancestors 'none'")
        self.end_headers();self.wfile.write(data)
    def do_GET(self):
        if self.path!='/' or self.headers.get('Host')!=host:return self.send_error(404)
        self.reply((here/'index.html').read_bytes(),'text/html')
    def do_POST(self):
        global last
        if self.headers.get('Host')!=host or self.headers.get('Origin')!='http://'+host or self.headers.get('X-Session')!=token:return self.send_error(403)
        last=time.time()
        try:
            a,s=json.loads(self.rfile.read(min(120000,int(self.headers['Content-Length']))))
            if a=='progress':result={'ok':progress}
            else:
                with lock:
                    try:result={'ok':api(a,s)}
                    finally:globals()['progress']=''
        except Exception as e:result={'error':str(e)}
        self.reply(json.dumps(result).encode(),'application/json')
if __name__=='__main__':
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    host='127.0.0.1:'+str(server.server_port)
    url='http://'+host+'/#'+token
    edge=Path(os.getenv('ProgramFiles(x86)','/nonexistent'))/'Microsoft/Edge/Application/msedge.exe'
    if edge.is_file():subprocess.Popen([str(edge),'--app='+url,'--window-size=1140,760'])
    elif not webbrowser.open(url):raise RuntimeError('No default browser')
    server.timeout=2
    while time.time()-last<180 or lock.locked() or (child and child.poll() is None):server.handle_request()

