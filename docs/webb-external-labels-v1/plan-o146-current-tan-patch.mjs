import {readFileSync} from "node:fs";
const rad=Math.PI/180,deg=1/rad;
function plane(ra,dec,ra0,dec0){
 const l=(ra-ra0)*rad,b=dec*rad,b0=dec0*rad;
 const c=Math.sin(b0)*Math.sin(b)+Math.cos(b0)*Math.cos(b)*Math.cos(l);
 if(c<=0)throw Error("off TAN hemisphere");
 return [deg*Math.cos(b)*Math.sin(l)/c,deg*(Math.cos(b0)*Math.sin(b)-Math.sin(b0)*Math.cos(b)*Math.cos(l))/c];
}
function world(u,v,ra0,dec0){
 const x=u*rad,y=v*rad,b=dec0*rad,d=Math.cos(b)-y*Math.sin(b);
 return [ra0+deg*Math.atan2(x,d),deg*Math.atan2(Math.sin(b)+y*Math.cos(b),Math.hypot(x,d))];
}
function pixels(ra,dec,h){
 if(h.CTYPE1!=="RA---TAN"||h.CTYPE2!=="DEC--TAN"||h.CUNIT1!=="deg"||h.CUNIT2!=="deg"||h.RADESYS!=="ICRS")throw Error("Unverified WCS profile");
 const [u,v]=plane(ra,dec,+h.CRVAL1,+h.CRVAL2),a=h.CDELT1*h.PC1_1,b=h.CDELT1*h.PC1_2,c=h.CDELT2*h.PC2_1,d=h.CDELT2*h.PC2_2,k=a*d-b*c;
 if(!Number.isFinite(k)||k===0)throw Error("Singular pixel transform");
 return [(d*u-b*v)/k+(+h.CRPIX1)-1,(-c*u+a*v)/k+(+h.CRPIX2)-1];
}
function plan(receipt){
 const position=[150.18916031153847,1.786761045468943],d=4.5/3600,corners=[];
 for(const x of [-d,d])for(const y of [-d,d]){
  const w=world(x,y,...position),back=plane(...w,...position);
  if(Math.max(Math.abs(back[0]-x),Math.abs(back[1]-y))>1e-11)throw Error("TAN round-trip failure");
  corners.push(w);
 }
 const rows=receipt.products.map(p=>{
  const sci=p.headers.find(h=>h.cards.EXTNAME==="SCI"),wht=p.headers.find(h=>h.cards.EXTNAME==="WHT"),[width,height]=sci.shape;
  if(sci.cards.BITPIX!=="-32"||wht.cards.BITPIX!=="-32"||wht.shape[0]!==width||wht.shape[1]!==height||[sci,wht].some(h=>h.data_bytes!==4*width*height))throw Error("Unexpected byte layout");
  const px=corners.map(w=>pixels(...w,sci.cards)),bounds=[0,1].map(i=>[Math.floor(Math.min(...px.map(n=>n[i])))-2,Math.ceil(Math.max(...px.map(n=>n[i])))+2]),[[x0,x1],[y0,y1]]=bounds;
  if(x0<0||x1>=width||y0<0||y1>=height)throw Error("Outside native arrays");
  const ranges=[sci,wht].map(h=>{const start=h.data_offset+4*(y0*width+x0),end=h.data_offset+4*(y1*width+x1)+3;
   if(end>=h.data_offset+h.data_bytes||end>=p.file_bytes)throw Error("Outside verified HDU");
   return {extension:h.cards.EXTNAME,start,end,bytes:end-start+1};
  });
  return {filter:p.basename.match(/-(f\d+w)_/)[1],basename:p.basename,
   version_id:p.version_id,etag:p.etag,center_pixels_0_based:pixels(...position,sci.cards),
   x_inclusive:[x0,x1],y_inclusive:[y0,y1],ranges};
 });
 return {position_icrs_deg:position,half_side_arcsec:4.5,native_padding_pixels:2,corner_positions_icrs_deg:corners,rows,
    requested_image_bytes_if_run:rows.flatMap(r=>r.ranges).reduce((n,r)=>n+r.bytes,0),science_pixels_read:0,weight_pixels_read:0,historical_coverage_verified:false};
}
if(process.argv.length!==3)throw Error("Usage: node plan-o146-current-tan-patch.mjs <header-receipt.json>");
console.log(JSON.stringify(plan(JSON.parse(readFileSync(process.argv[2],"utf8"))),null,2));
