/* SPDX-License-Identifier: MIT. Author's actual JPEG analysis; separate from independent reviewer oracle. */
'use strict';const fs=require('fs'),path=require('path'),z=require('zlib'),cp=require('child_process'),crypto=require('crypto');
function crc32(bytes) {
  let crc = -1;
  for (const byte of bytes) {
    crc ^= byte;
    for (let bit = 0; bit < 8; bit++) crc = (crc >>> 1) ^ ((crc & 1) ? 0xedb88320 : 0);
  }
  return (crc ^ -1) >>> 0;
}
function png(bytes) {
  if (!bytes.subarray(0, 8).equals(Buffer.from([137,80,78,71,13,10,26,10]))) throw Error('PNG signature');
  let at = 8, w, h, ch, state = 'header', ended = false, palette = false;
  const data = [];
  while (at < bytes.length) {
    if (bytes.length - at < 12) throw Error('truncated PNG chunk');
    const n = bytes.readUInt32BE(at), type = bytes.toString('latin1', at + 4, at + 8);
    if (!/^[A-Za-z]{4}$/.test(type) || type[2] !== type[2].toUpperCase() || n > bytes.length - at - 12) throw Error('invalid PNG chunk');
    const body = bytes.subarray(at + 8, at + 8 + n);
    if (crc32(bytes.subarray(at + 4, at + 8 + n)) !== bytes.readUInt32BE(at + 8 + n)) throw Error('PNG CRC');
    if (state === 'header' && type !== 'IHDR') throw Error('PNG header order');
    if (type === 'IHDR') {
      if (state !== 'header' || n !== 13) throw Error('PNG header');
      w = body.readUInt32BE(0); h = body.readUInt32BE(4); ch = ({2:3,6:4})[body[9]];
      if (!w || !h || w > 0x7fffffff || h > 0x7fffffff || body[8] !== 8 || !ch || body[10] !== 0 || body[11] !== 0 || body[12] !== 0) throw Error('unsupported PNG');
      state = 'before-data';
    } else if (type === 'IDAT') {
      if (state !== 'before-data' && state !== 'data') throw Error('PNG data order');
      state = 'data'; data.push(body);
    } else if (type === 'IEND') {
      if (!data.length || n || at + 12 !== bytes.length) throw Error('PNG end');
      ended = true; break;
    } else {
      if (type === 'PLTE') {
        if (state !== 'before-data' || palette || !n || n % 3 || n > 768) throw Error('PNG palette');
        palette = true;
      } else if (type[0] === type[0].toUpperCase()) throw Error('unknown critical PNG chunk');
      if (state === 'data') state = 'after-data';
    }
    at += n + 12;
  }
  if (!ended) throw Error('missing PNG end');
  const stride = w * ch, expected = (stride + 1) * h;
  if (!Number.isSafeInteger(expected)) throw Error('PNG dimensions overflow');
  const packed = Buffer.concat(data), inflated = z.inflateSync(packed, {info:true, maxOutputLength:expected});
  if (inflated.engine.bytesWritten !== packed.length || inflated.buffer.length !== expected) throw Error('PNG scanline length');
  const raw = inflated.buffer, out = Buffer.alloc(w * h * ch);
  let k = 0;
  for (let y = 0; y < h; y++) {
    const filter = raw[k++];
    if (filter > 4) throw Error('PNG scanline filter');
    for (let x = 0; x < stride; x++) {
      const i = y * stride + x, a = x >= ch ? out[i-ch] : 0, b = y ? out[i-stride] : 0, c = y && x >= ch ? out[i-stride-ch] : 0;
      let p = 0;
      if (filter === 1) p = a;
      if (filter === 2) p = b;
      if (filter === 3) p = (a+b) >> 1;
      if (filter === 4) {
        const q = a+b-c, A = Math.abs(q-a), B = Math.abs(q-b), C = Math.abs(q-c);
        p = A <= B && A <= C ? a : B <= C ? b : c;
      }
      out[i] = (raw[k++] + p) & 255;
    }
  }
  return {w,h,ch,data:out};
}
function readImage(file, cache) {
  if (!cache.has(file)) {
    if (path.extname(file) === '.jpg') {
      const directory = fs.mkdtempSync(path.join(require('os').tmpdir(), 'spacefox-marker-decode-'));
      try {
        const output = path.join(directory, 'decoded.png');
        cp.execFileSync('/usr/bin/sips', ['-s','format','png',file,'--out',output], {stdio:'ignore'});
        cache.set(file, png(fs.readFileSync(output)));
      } finally { fs.rmSync(directory, {recursive:true, force:true}); }
    } else cache.set(file, png(fs.readFileSync(file)));
  }
  return cache.get(file);
}
function lum(rgb){return rgb.map(v=>{const s=v/255;return s<=.04045?s/12.92:((s+.055)/1.055)**2.4;}).reduce((a,v,i)=>a+v*[.2126,.7152,.0722][i],0);}
const delta=(a,b)=>Math.max(...a.map((v,i)=>Math.abs(v-b[i]))),pixel=(im,x,y)=>{const i=(y*im.w+x)*im.ch;return [...im.data.subarray(i,i+3)];},avg=(a,b)=>a.map((v,i)=>(v+b[i])/2),quant=(a,p)=>a.slice().sort((a,b)=>a-b)[Math.min(a.length-1,Math.floor(a.length*p))]||0;
function audit(campaign,dir){const cache=new Map();const records=campaign.controls.concat(campaign.generations).flatMap(g=>g.records),groups=new Map();for(const f of fs.readdirSync(dir).filter(f=>f.endsWith('.json'))){const meta=JSON.parse(fs.readFileSync(path.join(dir,f)));for(const t of meta.trials){const key=[t.candidate,t.scene,t.size].join('|');if(!groups.has(key))groups.set(key,[]);groups.get(key).push({...t,raw:path.join(dir,f.replace('.json','.jpg')),viewport:meta.viewport});}}
const rows=[];for(let [key,ts]of groups){const [candidate,scene,zs]=key.split('|'),size=+zs;if(!Number.isSafeInteger(size)||size<=0)throw Error('invalid native crop size');const errors=[],on=ts.filter(t=>t.on===true),hide=ts.filter(t=>t.on===false);if(on.length!==2||hide.length!==2||ts.length!==4)throw Error('replica coverage');ts=on.concat(hide);const rec=records.find(r=>r.candidate===candidate&&r.scene===scene);if(!rec)throw Error('no exact source record '+key);const out={candidate,scene,size,provenance:'native-jpeg',onReplicas:2,hideReplicas:2,filesVerified:true,cropExact:true,nonMarkerEqual:ts.every(t=>JSON.stringify(t.nonMarker)===JSON.stringify(ts[0].nonMarker)),errors};if(!out.nonMarkerEqual)errors.push('non-marker changed');const images=ts.map(t=>readImage(t.raw,cache));for(let k=0;k<ts.length;k++){const r=ts[k].faceRect,im=images[k];if(im.w!==ts[k].viewport[0]||im.h!==ts[k].viewport[1]||!['x','y','w','h'].every(n=>Number.isFinite(r[n])&&Math.abs(r[n]-Math.round(r[n]))<1e-3)||Math.abs(r.w-size)>1e-3||Math.abs(r.h-size)>1e-3||r.x<0||r.y<0||r.x+r.w>im.w||r.y+r.h>im.h)out.cropExact=false;}if(!out.cropExact){errors.push('native-size-or-crop');out.passed=false;rows.push(out);cache.clear();continue;}if(!rec.observation.marker.anchor){out.null=true;let m=0;for(let y=0;y<size;y++)for(let x=0;x<size;x++){const p=ts.map((t,i)=>pixel(images[i],x+Math.round(t.faceRect.x),y+Math.round(t.faceRect.y)));m=Math.max(m,delta(p[0],p[2]),delta(p[0],p[3]),delta(p[1],p[2]),delta(p[1],p[3]));}out.maxDifference=m;if(m>0)errors.push('null changed');out.passed=!errors.length;rows.push(out);cache.clear();continue;}
const asset=campaign.assets[rec.assetKey],mask=part=>{const image=png(Buffer.from(asset.assets[`${size}/${part}/visible`].split(',')[1],'base64'));if(image.w!==size||image.h!==size||image.ch!==4)throw Error('marker mask dimensions/channels');return image;},glyph=mask('glyph'),bbox=rec.observation.marker.masks[size].parts.glyph.bounds,pad=16,noise=[],deltas=[];const r=ts[0].faceRect;
function ps(x,y){return ts.map((t,i)=>pixel(images[i],x+Math.round(t.faceRect.x),y+Math.round(t.faceRect.y)));}
for(let y=0;y<size;y++)for(let x=0;x<size;x++){const p=ps(x,y);noise.push(delta(p[0],p[1]),delta(p[2],p[3]));deltas.push([x,y,delta(avg(p[0],p[1]),avg(p[2],p[3]))]);}out.noise=quant(noise,.99)/255;out.signalThreshold=Math.max(12,4*out.noise*255);out.offRoi=deltas.filter(([x,y,d])=>(x<bbox.x-pad||y<bbox.y-pad||x>=bbox.x+bbox.w+pad||y>=bbox.y+bbox.h+pad)&&d>out.signalThreshold).length;out.offRoiFraction=out.offRoi/(size*size);if(out.offRoiFraction>.001)errors.push('off-ROI signal');
for(const part of ['core','halo']){const m=mask(part),eligible=[],contrasts=[],signals=[];for(let y=0;y<size;y++)for(let x=0;x<size;x++){const a=m.data[(y*size+x)*4+3]/255;if(a<(part==='core'?.75:.25))continue;const p=ps(x,y),aRGB=avg(p[0],p[1]),bRGB=avg(p[2],p[3]),A=lum(aRGB),B=lum(bRGB);eligible.push(a);contrasts.push((Math.max(A,B)+.05)/(Math.min(A,B)+.05));signals.push(delta(aRGB,bRGB));}const n=eligible.length;out[part]={eligible:n,contrastFraction:contrasts.filter(c=>c>=3).length/n,supportFraction:signals.filter(d=>d>out.signalThreshold).length/n,minContrast:contrasts.reduce((minimum,value)=>Math.min(minimum,value),Infinity),p10Contrast:quant(contrasts,.1)};if(n<Math.max(2,12*(size/390)**2)||out[part].contrastFraction<(part==='core'?.9:.5)||out[part].supportFraction<.9)errors.push('native-signal:'+part);}
out.passed=!errors.length;rows.push(out);cache.clear();}
return{method:'Author actual-image RGB/luminance analysis of exact ON2/HIDE2 native JPEG crops; source-cloned masks separate',rows,counts:{trials:rows.length,passed:rows.filter(r=>r.passed).length,failed:rows.filter(r=>!r.passed).length}};}
if(require.main===module){const x=JSON.parse(z.gunzipSync(fs.readFileSync(process.argv[2]))),out=audit(x,process.argv[3]);fs.writeFileSync(process.argv[4],JSON.stringify(out,null,2));console.log(out.counts);}module.exports={png,audit};
