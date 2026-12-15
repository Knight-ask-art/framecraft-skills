#!/usr/bin/env python3
"""Display-referred pixel evidence only; no scene inference or semantic segmentation.
Requires Pillow and NumPy. Original image is read-only. Optional aligned masks or boxes.
"""
import argparse
import hashlib
import io
import json
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageCms, ImageOps


def digest(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def roundf(n): return round(float(n),5)
def quantiles(a): return {f'p{q}':roundf(v) for q,v in zip((5,25,50,75,95),np.percentile(a,(5,25,50,75,95)))}
def linearize(a): return np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4)

def oklab(rgb):
    lms=rgb@np.array([[.4122214708,.5363325363,.0514459929],[.2119034982,.6806995451,.1073969566],[.0883024619,.2817188376,.6299787005]]).T
    return np.cbrt(lms)@np.array([[.2104542553,.7936177850,-.0040720468],[1.9779984951,-2.4285922050,.4505937099],[.0259040371,.7827717662,-.8086757660]]).T


def load_image(path):
    # Pillow can silently reduce a 16-bit RGB PNG to 8-bit; check the PNG header.
    with open(path,'rb') as stream: header=stream.read(29)
    if header[:8]==b'\x89PNG\r\n\x1a\n' and len(header)>=29 and header[12:16]==b'IHDR' and header[24]>8:
        raise ValueError('16-bit PNG unsupported; convert explicitly to a known 8-bit SDR image first')
    with Image.open(path) as f:
        if getattr(f,'n_frames',1)!=1: raise ValueError('animated/multiframe input unsupported; extract a named frame first')
        if f.mode not in ('RGB','RGBA','L','LA','P','CMYK'): raise ValueError('unsupported encoding: need ordinary 8-bit display image, not RAW/HDR/float')
        # JPEG/PNG modes do not establish scene-linear values. Never invent an HDR transform.
        if f.format=='PNG' and f.info.get('cicp') is not None: raise ValueError('cICP-tagged input: establish SDR encoding externally first')
        if f.format=='PNG' and not f.info.get('icc_profile') and 'srgb' not in f.info and ('gamma' in f.info or 'chromaticity' in f.info): raise ValueError('PNG gamma/primaries without ICC or sRGB tag: establish SDR encoding externally first')
        original_mode=f.mode
        im=ImageOps.exif_transpose(f)
        alpha=np.asarray(im.convert('RGBA'))[:,:,3] if original_mode!='CMYK' else np.full((im.height,im.width),255,dtype=np.uint8)
        profile=im.info.get('icc_profile')
        if profile:
            try:
                src=ImageCms.ImageCmsProfile(io.BytesIO(profile)); dst=ImageCms.createProfile('sRGB')
                in_mode='CMYK' if original_mode=='CMYK' else ('L' if original_mode in ('L','LA') else 'RGB')
                rgb=np.asarray(ImageCms.profileToProfile(im.convert(in_mode),src,dst,outputMode='RGB'))
                name=ImageCms.getProfileDescription(src).strip()
                profile_status='embedded_converted_to_srgb'
            except Exception as ex: raise ValueError('ICC conversion failed; do not silently assume sRGB: '+str(ex)) from ex
        else:
            if original_mode=='CMYK': raise ValueError('unprofiled CMYK is ambiguous; convert to known sRGB first')
            rgb=np.asarray(im.convert('RGB')); name=None; profile_status='assumed_srgb'
        return rgb,alpha,{'source_mode':original_mode,'profile_status':profile_status,'embedded_profile_description':name,'size':[im.width,im.height]}


def describe(rgb):
    if not len(rgb): return {'status':'empty'}
    rgb=np.asarray(rgb,dtype=np.float64)/255
    lin=linearize(rgb); Y=lin@np.array([.2126,.7152,.0722]); lab=oklab(lin)
    L=lab[:,0]; chroma=np.linalg.norm(lab[:,1:],axis=1); hue=(np.degrees(np.arctan2(lab[:,2],lab[:,1]))+360)%360
    # Fixed thresholds in OKLab L, not exposure stops or scene brightness. Hue undefined for near-neutral pixels.
    groups=[]
    for i,(lo,hi) in enumerate(zip((0,.2,.4,.6,.8),(.2,.4,.6,.8,1.00001))):
        k=(L>=lo)&(L<hi); colored=k&(chroma>=.025)
        counts=np.bincount(np.floor(hue[colored]/30).astype(int),minlength=12) if colored.any() else np.zeros(12,dtype=int)
        groups.append({'L_range':[lo,min(hi,1)],'fraction':roundf(k.mean()),'chroma_median':roundf(np.median(chroma[k])) if k.any() else None,'near_neutral_fraction_within_band':roundf((chroma[k]<.025).mean()) if k.any() else None,'hue_bins_30deg_fraction_of_colored': [roundf(v/counts.sum()) for v in counts] if counts.sum() else None})
    return {'status':'measured','sample_count':len(rgb),'relative_linear_srgb_Y':quantiles(Y),'oklab_L':quantiles(L),'oklab_chroma':quantiles(chroma),'oklab_a':quantiles(lab[:,1]),'oklab_b':quantiles(lab[:,2]),'highlight_tail':roundf(np.percentile(L,95)-np.percentile(L,50)),'bright_fraction':roundf((L>=.8).mean()),'bright_neutral_fraction':roundf((chroma[L>=.8]<.025).mean()) if (L>=.8).any() else None,'near_neutral_fraction':roundf((chroma<.025).mean()),'any_channel_at_255_fraction':roundf((rgb>=1).any(axis=1).mean()),'all_channels_at_0_fraction':roundf((rgb<=0).all(axis=1).mean()),'bands':groups}


def load_regions(path,shape):
    if path is None: return []
    h,w=shape; p=Path(path); data=json.loads(p.read_text(encoding='utf-8'))
    if not isinstance(data,list): raise ValueError('regions must be a list')
    seen=set(); out=[]
    for r in data:
        if not isinstance(r,dict) or not isinstance(r.get('id'),str) or not r['id'].strip() or r['id'] in seen: raise ValueError('unique named region required')
        seen.add(r['id']); box=r.get('box'); mask=r.get('mask')
        if (box is None)==(mask is None): raise ValueError('choose exactly one box or mask')
        if box is not None:
            if not isinstance(box,list) or len(box)!=4 or not all(isinstance(v,(int,float)) and not isinstance(v,bool) and 0<=v<=1 for v in box) or not (box[0]<box[2] and box[1]<box[3]): raise ValueError('box must be [left,top,right,bottom] normalized coordinates')
            x0,y0,x1,y1=box; m=np.zeros((h,w),bool); m[int(y0*h):int(np.ceil(y1*h)),int(x0*w):int(np.ceil(x1*w))]=True
            out.append((r['id'],m,{'method':'user_or_reviewer_box','box':box}))
        else:
            if not isinstance(mask,str): raise ValueError('mask path must be text')
            mp=p.parent/mask
            with Image.open(mp) as im:
                im=ImageOps.exif_transpose(im)
                if im.size!=(w,h) or getattr(im,'n_frames',1)!=1: raise ValueError('mask must be single image and match oriented source dimensions')
                m=np.asarray(im.convert('L'))>=128
            out.append((r['id'],m,{'method':'user_or_reviewer_mask','sha256':digest(mp),'threshold':128}))
    return out


def measure(path,regions=None,max_samples=200000):
    if not isinstance(max_samples,int) or max_samples<100: raise ValueError('max_samples must be an integer >=100')
    rgb,alpha,meta=load_image(path); opaque=alpha==255; n=int(opaque.sum())
    def sample(mask):
        # Stratified deterministic indices across raster order; no resampling or color blending.
        a=rgb[mask]; count=len(a)
        if count>max_samples: a=a[(np.arange(max_samples,dtype=np.int64)*count)//max_samples]
        return dict(describe(a),eligible_pixels=count)
    out={'status':'pixel_evidence_only','sha256':digest(path),'image':meta,'opaque_pixels':n,'excluded_nonopaque_pixels':int(alpha.size-n),'sampling':'deterministic raster-order stratified sample per region; no blending','max_samples':max_samples,'global':sample(opaque),'regions':{},'limitations':['Display-referred relative sRGB/OKLab, not scene radiance, EV, Kelvin or absolute HDR.','No semantic detection or separation of illumination, albedo and grading.','Box/mask labels come from reviewer, not automatic recognition.','Endpoint channel fractions do not prove clipping in camera. Hue bins ignore near-neutral chroma <0.025.']}
    for name,m,info in load_regions(regions,opaque.shape): out['regions'][name]=dict(sample(opaque&m),selection=info)
    return out


def main():
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('image');ap.add_argument('--regions');ap.add_argument('--max-samples',type=int,default=200000);args=ap.parse_args()
    try: print(json.dumps(measure(args.image,args.regions,args.max_samples),ensure_ascii=False,indent=2));return 0
    except (OSError,ValueError,TypeError,KeyError) as e: print(str(e),file=sys.stderr);return 1
if __name__=='__main__': sys.exit(main())
