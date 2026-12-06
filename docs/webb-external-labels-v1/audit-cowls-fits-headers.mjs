import {readFileSync} from "node:fs";
import {resolve, sep} from "node:path";
function sha1(buf){
const sz=((buf.length+9+63)>>>6)<<6, x=new Uint8Array(sz);x.set(buf);x[buf.length]=128;const dv=new DataView(x.buffer);dv.setUint32(sz-4,buf.length*8);let h=[0x67452301,0xEFCDAB89,0x98BADCFE,0x10325476,0xC3D2E1F0];const rol=(n,b)=>(n<<b)|(n>>>(32-b)),w=new Int32Array(80);
for(let o=0;o<sz;o+=64){for(let i=0;i<16;i++)w[i]=dv.getInt32(o+4*i);for(let i=16;i<80;i++)w[i]=rol(w[i-3]^w[i-8]^w[i-14]^w[i-16],1);let [a,b,c,d,e]=h;for(let i=0;i<80;i++){let f,k;if(i<20){f=(b&c)|(~b&d);k=0x5A827999}else if(i<40){f=b^c^d;k=0x6ED9EBA1}else if(i<60){f=(b&c)|(b&d)|(c&d);k=0x8F1BBCDC}else{f=b^c^d;k=0xCA62C1D6}const n=(rol(a,5)+f+e+k+w[i])|0;e=d;d=c;c=rol(b,30);b=a;a=n}h=h.map((n,i)=>(n+[a,b,c,d,e][i])|0)}
return h.map(n=>(n>>>0).toString(16).padStart(8,"0")).join("")}
function audit(raw){
const ascii=(a,b)=>String.fromCharCode(...raw.subarray(a,b)),rows=[];let off=0;
while(off<raw.length){
 let end=-1,cards=[];for(let p=off;p<Math.min(raw.length,off+288000);p+=80){const v=ascii(p,p+80),key=v.slice(0,8).trim();if(key==="END"){end=p+80;break}if(key)cards.push([key,v.slice(8).trimEnd()]);}
 if(end<0)throw Error("No FITS END");
 const map=new Map(cards),value=k=>map.get(k)?.slice(2).split("/")[0].trim(),int=k=>{const s=value(k);if(!/^[+-]?\d+$/.test(s??""))throw Error("Bad integer "+k);return Number(s)};
 if(rows.length===0&&value("SIMPLE")!=="T")throw Error("Not SIMPLE");if(rows.length>0&&!map.has("XTENSION"))throw Error("Expected extension");
 const naxis=int("NAXIS"),bitpix=int("BITPIX");if(naxis<0||naxis>16||![8,16,32,64,-32,-64].includes(bitpix))throw Error("Unexpected FITS dimensions");
 const shape=Array.from({length:naxis},(_,i)=>int("NAXIS"+(i+1)));if(shape.some(x=>x<0))throw Error("Negative axis");
 const dlen=(Math.abs(bitpix)/8)*((shape.length?shape.reduce((a,b)=>a*b,1):0)+(map.has("PCOUNT")?int("PCOUNT"):0))*(map.has("GCOUNT")?int("GCOUNT"):1);
 const data_start=off+Math.ceil((end-off)/2880)*2880, next=data_start+Math.ceil(dlen/2880)*2880;if(next>raw.length||next<=off)throw Error("HDU length invalid");
 const wcs=Object.fromEntries(cards.filter(([k])=>/^(CTYPE|CRVAL|CRPIX|CUNIT|CDELT|CROTA|PC\d|CD\d|WCSAXES|RADESYS|EQUINOX|LONPOLE|LATPOLE)/.test(k)));
 rows.push({hdu:rows.length,shape,bitpix,data_start,data_length:dlen,extname:value("EXTNAME")??null,object:value("OBJECT")??null,scale_card:map.get("PIXSCALE")??null,wcs_cards:wcs,all_keyword_names:cards.map(x=>x[0])});off=next;
}return rows;}

function inspect(raw, expected) {
  const prefix=Buffer.from("blob "+raw.length+"\0");
  const derived=sha1(Buffer.concat([prefix,raw]));
  if(raw.length!==expected.bytes||derived!==expected.git_blob_sha1) throw Error("Blob differs from pinned identity: "+expected.path);
  return {...expected,computed_git_blob_sha1:derived,hdus:audit(raw)};
}
if(process.argv[2]==="--self-test"){
  if(sha1(Buffer.from("abc"))!=="a9993e364706816aba3e25717850c26c9cd0d89d") throw Error("SHA-1 vector");
  const header=(cards)=>Buffer.from(cards.map(v=>v.padEnd(80)).join("").padEnd(2880," "));
  const h=header(["SIMPLE  =                    T","BITPIX  =                  -64","NAXIS   =                    2","NAXIS1  =                    2","NAXIS2  =                    3","PIXSCALE=                 0.03","END"]);
  const ex=header(["XTENSION= 'IMAGE   '","BITPIX  =                  -32","NAXIS   =                    2","NAXIS1  =                    2","NAXIS2  =                    3","PCOUNT  =                    0","GCOUNT  =                    1","EXTNAME = 'WHT     '","CTYPE1  = 'RA---TAN'","END"]);
  const data=Buffer.concat([h,Buffer.alloc(2880),ex,Buffer.alloc(2880)]);
  const found=audit(data);
  if(found.length!==2||found[0].data_length!==48||found[1].data_length!==24||!found[1].wcs_cards.CTYPE1||!found[0].scale_card) throw Error("HDU test failed");
  for(const fn of [()=>audit(data.subarray(0,-1)),()=>inspect(data,{path:"fixture.fits",bytes:data.length,git_blob_sha1:"0".repeat(40)})]){
    let refused=false;try{fn()}catch{refused=true}if(!refused)throw Error("Fail-closed test failed");
  }
  console.log("PASS: known SHA-1 vector, primary and extension HDUs, truncation and wrong blob identity.");
}else{
  if(process.argv.length!==4) throw Error("Usage: node audit-cowls-fits-headers.mjs <receipt.json> <root of downloaded source repository>");
  const receipt=JSON.parse(readFileSync(process.argv[2],"utf8")),root=resolve(process.argv[3]);
  if(receipt.science_fits.length!==24)throw Error("Expected 24 pinned science FITS inputs");
  const output=receipt.science_fits.map(({path,filter,bytes,git_blob_sha1})=>{
    const p=resolve(root,path);
    if(!p.startsWith(root+sep))throw Error("Invalid local path");
    return inspect(readFileSync(p),{path,filter,bytes,git_blob_sha1});
  });
  console.log(JSON.stringify(output,null,2));
}
