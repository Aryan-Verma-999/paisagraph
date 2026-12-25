import React from 'react'
const series=(n,f)=>Array.from({length:n},(_,i)=><g key={i}>{f(i)}</g>)
function city(seed){
 let x=0
 return series(56,i=>{
 const w=7+(i*17+seed)%14,h=9+((i*37+seed)%75)*(x<330?.36:1)+(x>530?22:0)
 x+=w+2
 return <g transform={`translate(${x} ${180-h})`}>
 <path d={`M0 ${h}V0H${w}V${h} M2 0v-4h${w-5}v4`} fill="#e8edf1"/>
 {series(Math.floor(h/4),j=><path d={`M2 ${j*4+2}h${w-4}`} strokeDasharray={i%3?'2 1':'none'}/>)}
 <path d={`M${w-2} 0v${h}`} strokeWidth="3" opacity=".5"/></g>})
}
export default function Sky(){return <svg className="sky" viewBox="0 0 740 240" aria-hidden="true">
<defs><pattern id="sun" width="3" height="3" patternUnits="userSpaceOnUse"><rect width="3" height="2.5" fill="#fa9857"/></pattern></defs>
<circle cx="472" cy="101" r="64" fill="url(#sun)"/>
<g fill="none" stroke="#365e9b" strokeWidth=".8">
<g opacity=".35">{city(21)}</g><g opacity=".68" transform="translate(-17 48) scale(1 .74)">{city(43)}</g>
{series(170,i=><path opacity={.65-(i%7)*.08} stroke={i%13<2?'#db8742':undefined} d={`M${(i*97)%730} ${183+i*23%51}h${5+i*19%59}`}/>)}
<g stroke="#224e8f">
{[175,345].map((x,k)=><g key={x} transform={`translate(${x} ${k*29+12}) scale(${k?.72:1})`}>
{series(17,i=><path d={`M-3 ${13+i*3}L-${112-i*6} 125M3 ${13+i*3}L${101-i*5.4} 125`}/>)}
<path fill="#f3f4ee" strokeWidth="2" d="M-15 168L-4 0H4L15 168H9L0 36L-9 168Z"/><path d="M-12 127H12M-10 102H10M-5 6H5M-4 9H4" strokeWidth="3"/></g>)}
<path d="M0 153Q105 124 362 132T740 168" strokeWidth="5"/>
<path d="M0 148Q105 119 362 127T740 163" strokeDasharray="1 2" strokeWidth="3"/>
{series(20,i=>{let x=i*39,y=132+.00021*(x-305)**2;return <path strokeWidth="3" d={`M${x} ${y}V182m-5 0h10`}/>})}
{[[38,96],[76,63],[269,42],[296,32],[314,56],[582,40],[612,27],[638,54]].map(([x,y])=><path key={x} strokeWidth="1.5" d={`M${x} ${y}q6 -1 9 4q2 -6 9 -7`}/>)}
</g><path d="M404 206h50l-7 6h-35zM428 206v-42l-19 37h19m3-30 13 31h-13z" fill="#385b88"/>
</g></svg>}
