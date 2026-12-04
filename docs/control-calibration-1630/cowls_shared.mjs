const parseFits = (d)=>{let s=d.content.replace(/\s|=/g,"");let table="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/", a=new Uint8Array(Math.floor(s.length*6/8)); let t=0,b=0,i=0;for(let c of s){t=(t<<6)|table.indexOf(c);b+=6;if(b>=8){b-=8;a[i++]=t>>b &255;}}const view=new DataView(a.buffer);let h={},off=0;for(;off<a.length;off+=80){let line=String.fromCharCode(...a.subarray(off,off+80)),key=line.slice(0,8).trim();if(key==="END"){off+=80;break;}if(line[8]==="="){h[key]=line.slice(10).split(/ \/ /)[0].trim().replace(/^'|'$/g,"").trim();}}off=Math.ceil(off/2880)*2880;let nx=+h.NAXIS1,ny=+h.NAXIS2,bit=+h.BITPIX,scale=+h.BSCALE||1,zero=+h.BZERO||0;let arr=new Float64Array(nx*ny);for(let k=0;k<arr.length;k++){let p=off+k*Math.abs(bit)/8;arr[k]=scale*(bit===-64?view.getFloat64(p):bit===-32?view.getFloat32(p):bit===16?view.getInt16(p):bit===8?view.getUint8(p):NaN)+zero;}return{h,nx,ny,arr,bytes:a.length,sha:d.sha};};
const scoreTransfer = (pair)=>{
const L=159,H=79, A=L*L;
const med=x=>{x=Array.from(x).sort((a,b)=>a-b);const n=x.length>>1;return x.length%2?x[n]:(x[n-1]+x[n])/2;};
const refl=(n,m)=>n<0?-1-n:n>=m?2*m-n-1:n;
const gauss=(arr,sigma)=>{const rad=Math.floor(4*sigma+.5);const K=Array.from({length:2*rad+1},(_,j)=>Math.exp(-((j-rad)**2)/(2*sigma*sigma)));const g=K.reduce((a,b)=>a+b,0);const q=new Float64Array(A),out=new Float64Array(A);for(let y=0;y<L;y++){for(let x=0;x<L;x++){let a=0;for(let i=-rad;i<=rad;i++)a+=arr[refl(y+i,L)*L+x]*K[i+rad]/g;q[y*L+x]=a;}}
for(let y=0;y<L;y++){for(let x=0;x<L;x++){let a=0;for(let i=-rad;i<=rad;i++)a+=q[y*L+refl(x+i,L)]*K[i+rad]/g;out[y*L+x]=a;}}return out;};
const radi=Float64Array.from({length:A},(_,k)=>Math.hypot(k%L-H,Math.floor(k/L)-H));const secs=Uint8Array.from({length:A},(_,k)=>Math.floor((Math.atan2(Math.floor(k/L)-H,k%L-H)+Math.PI)*16/(2*Math.PI))%16);
const sky=[],core=[],rings=[10,14,19,25,33,43,55].map(r0=>({r0,p:[]}));for(let j=0;j<A;j++){let r=radi[j];if(r<8)core.push(j);if(r>55&&r<72)sky.push(j);for(const ann of rings)if(r>=ann.r0&&r<ann.r0*1.35)ann.p.push(j);}
const interp=(d,pix,dx,dy,amp)=>Float64Array.from({length:A},(_,j)=>{const x=(d.nx-1)/2+((j%L-H)*.0315+dx)/pix,y=(d.ny-1)/2+((Math.floor(j/L)-H)*.0315+dy)/pix,xi=Math.floor(x),yi=Math.floor(y),s=x-xi,t=y-yi,k=yi*d.nx+xi;return amp*((1-s)*(1-t)*d.arr[k]+s*(1-t)*d.arr[k+1]+(1-s)*t*d.arr[k+d.nx]+s*t*d.arr[k+d.nx+1]);});
const score=(s,l,template)=>{const a=gauss(s,1.9),b=gauss(l,.8),alpha=Math.max(.025,Math.min(5,core.reduce((z,i)=>z+a[i],0)/Math.max(core.reduce((z,i)=>z+b[i],0),1e-10)));
const v=a.map((n,k)=>n-alpha*b[k]),M=med(sky.map(i=>v[i])),smad=Math.max(1e-9,1.4826*med(sky.map(i=>Math.abs(v[i]-M))));const tmax=template.reduce((z,x)=>Math.max(z,x),0);
const bands=rings.map(({r0,p})=>{const medv=Math.max(med(p.map(i=>v[i])),M);const t0=Array(16).fill(0),n0=Array(16).fill(0);for(const i of p){n0[secs[i]]++;t0[secs[i]]+=Math.min(10,Math.max(0,(v[i]-medv)/smad-1.7));}const t=t0.map((x,i)=>x/Math.max(1,n0[i]));const smooth=t.map((x,i)=>x+t[(i+15)%16]);const opp=smooth.map((x,i)=>Math.min(x,smooth[(i+8)%16]));const max=Math.max(...smooth),op=Math.max(...opp),k=opp.indexOf(op),kk=smooth.indexOf(max),used=[k,(k+15)%16,(k+8)%16,(k+7)%16,kk,(kk+15)%16];let obs=0,tr=0,matched=0,troi=0,tmatch=0;for(let i=0;i<A;i++){let z=template[i];if(z>=tmax*.65){tr++;if(used.includes(secs[i])&&p.includes(i))matched++;}}for(const i of p)if(used.includes(secs[i])) {obs++;troi=Math.max(troi,template[i]);tmatch+=Math.max(0,template[i]);}return{r0,score:op+.3*max,strongest_sector:kk,paired_sector:k,localization:{truth65_pixels:tr,truth65_in_reported_sectors:matched,winning_area_pixels:obs,max_truth_fraction_in_area:troi/tmax,template_sum_in_area:tmatch}};});
bands.sort((x,y)=>y.score-x.score);return {alpha,background_mad:smad,best:bands[0],all_annuli:bands};};
const out=[];for(const b of pair.long){for(const surf of [false,true])for(const [dx,dy] of [[0,0],[-.063,0],[.063,0],[0,-.063],[0,.063]]){const lab=b.band;
const s=interp(pair.short.data,pair.short.pix,dx,dy,surf?1/pair.short.pix**2:1),l=interp(b.data,b.pix,dx,dy,surf?1/b.pix**2:1),template=interp(b.src,b.pix,dx,dy,1);out.push({short:pair.short.band,long:lab,surface_brightness_scaling:surf,center_offset_fits_xy_arcsec:[dx,dy],...score(s,l,template)});}}return out;
};

// Node.js 18+: node cowls_shared.mjs [path to an offline mirror of the author FITS folder].
import {createHash} from 'node:crypto';
import {readFile} from 'node:fs/promises';
import {join} from 'node:path';
const receipts = JSON.parse(await readFile(new URL('input-receipts.json',import.meta.url),'utf8'));
const remote = 'https://raw.githubusercontent.com/Jammy2211/COWLS_COSMOS_Web_Lens_Survey/'+receipts.authors_repo_commit+'/M25/COSJ100013%2B023424/';
async function get(band,path){
  const wanted=receipts[band].blob_sha[path];
  const response=process.argv[2] ? null : await fetch(remote+band+'/'+path);
  if(response && !response.ok) throw new Error('Archive HTTP '+response.status+' for '+band+'/'+path);
  const bytes=response ? Buffer.from(await response.arrayBuffer()) : await readFile(join(process.argv[2],band,path));
  const got=createHash('sha1').update('blob '+bytes.length+'\0').update(bytes).digest('hex');
  if(got!==wanted)throw new Error('Unexpected Git blob hash for '+band+'/'+path);
  return parseFits({content:bytes.toString('base64'),sha:got});
}
async function band(band){
  const [data,src,noise,psf]=await Promise.all(['data.fits','result/source_light.fits','noise_map.fits','psf.fits'].map(p=>get(band,p)));
  const pix=Number(src.h.PIXSCALE);
  if(pix!==Number(psf.h.PIXSCALE)||data.nx!==src.nx||data.ny!==src.ny||data.nx!==noise.nx||data.ny!==noise.ny||!noise.arr.every(x=>x>0&&Number.isFinite(x))||!data.arr.every(Number.isFinite))throw new Error('Grid, scale or coverage mismatch in '+band);
  return {band,pix,data,src};
}
const [s,m,l]=await Promise.all(['F150W','F277W','F444W'].map(band));
console.log(JSON.stringify(scoreTransfer({short:s,long:[m,l]}),null,2));
