import pathlib, subprocess, numpy as np, time, sys
from PIL import Image
R=pathlib.Path(__file__).parent
src=R/'wave_fullhd_frames'; dst=R/'wave_fullhd_oidn'; dst.mkdir(exist_ok=True)
exe=R/'oidn-2.5.1.x86_64.linux/bin/oidnDenoise'
def valid(p):
 try:
  with Image.open(p) as im: assert im.size==(1920,1080); im.verify()
  return True
 except: return False
def denoise(a,b):
 with Image.open(a) as im: rgb=np.asarray(im.convert('RGB'),dtype=np.float32)/255.
 tmp=R/'denoise_input.pfm'; out=R/'denoise_output.pfm'
 with tmp.open('wb') as f: f.write(b'PF\n1920 1080\n-1.0\n'); np.flipud(rgb).astype('<f4').tofile(f)
 subprocess.run([str(exe),'-d','cpu','--ldr',str(tmp),'--srgb','--quality','balanced','--threads','2','-o',str(out)],check=True,stdout=subprocess.DEVNULL)
 with out.open('rb') as f:
  assert f.readline().strip()==b'PF'; w,h=map(int,f.readline().split()); scale=float(f.readline()); ar=np.fromfile(f,dtype='<f4' if scale<0 else '>f4').reshape(h,w,3)
 im=Image.fromarray(np.uint8(np.clip(np.flipud(ar),0,1)*255+.5)); t=b.with_suffix('.tmp.png'); im.save(t);t.replace(b)
start,end=map(int,sys.argv[1:3])
for i in range(start,end+1):
 name=f'frame_{i:04d}.png'; a=src/name;b=dst/name
 if valid(b): continue
 while not valid(a):time.sleep(1)
 denoise(a,b); print(i,flush=True)

# Individual segments use native frame counts and start with independent keyframes.
import hashlib,json,zipfile
segment=R/f'wave_fullhd_{start:04d}-{end:04d}.mp4'
subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-framerate','60','-start_number',str(start),'-i',str(dst/'frame_%04d.png'),'-frames:v',str(end-start+1),'-vf','hqdn3d=2:1.5:3:2','-c:v','libx264','-preset','fast','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',str(segment)],check=True)
info=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-count_frames','-show_entries','stream=codec_name,width,height,r_frame_rate,nb_read_frames','-of','json',str(segment)]))['streams'][0]
assert (info['width'],info['height'],info['r_frame_rate'],int(info['nb_read_frames']))==(1920,1080,'60/1',end-start+1),info
subprocess.run(['ffmpeg','-v','error','-i',str(segment),'-f','null','-'],check=True)
lines=[]
for i in range(start,end+1):
 name=f'frame_{i:04d}.png';a=src/name;b=dst/name;assert valid(a) and valid(b);lines.append(f'{i:04d} {hashlib.sha256(a.read_bytes()).hexdigest()} {hashlib.sha256(b.read_bytes()).hexdigest()}')
assert len({x.split()[1] for x in lines})==end-start+1 and len({x.split()[2] for x in lines})==end-start+1
with zipfile.ZipFile(R/f'Percee_BMW_Wave_FullHD_checkpoint_{start:04d}-{end:04d}.zip','w',zipfile.ZIP_DEFLATED,compresslevel=2) as z:
 z.write(segment,segment.name);z.writestr(f'hashes_{start:04d}-{end:04d}.txt','\n'.join(lines));z.writestr(f'verify_{start:04d}-{end:04d}.json',json.dumps(info,indent=2));z.write(R/'credits.txt','credits.txt')
print('VERIFIED_SEGMENT',start,end,info,flush=True)
