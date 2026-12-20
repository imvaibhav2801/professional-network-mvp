/** A friendly, professional illustration of people connecting across disciplines. */
const people = [
  {x:112,y:150,skin:"#e9b99a",shirt:"#6978e8",hair:"#34415e"},
  {x:390,y:118,skin:"#c98f70",shirt:"#59b8b0",hair:"#28334d"},
  {x:185,y:345,skin:"#f0c9a7",shirt:"#e7a66c",hair:"#59617b"},
  {x:425,y:350,skin:"#9c684f",shirt:"#9a85df",hair:"#26344d"},
];
const FIELDS=[{name:"Health",color:"#59b8b0"},{name:"Technology",color:"#6978e8"},{name:"Creative",color:"#e7a66c"},{name:"Business",color:"#9a85df"}];
export default function Constellation(){
 return <div className="cl-constellation">
  <svg viewBox="0 0 560 470" role="img" aria-label="Illustrated professionals from different fields connecting and collaborating">
   <defs><linearGradient id="clBlob" x1="0" y1="0" x2="1" y2="1"><stop stopColor="#e5e9ff"/><stop offset=".55" stopColor="#e4f5f3"/><stop offset="1" stopColor="#fff0e4"/></linearGradient><linearGradient id="clLine" x1="0" y1="0" x2="1" y2="1"><stop stopColor="#8c91ec"/><stop offset="1" stopColor="#62c5bd"/></linearGradient></defs>
   <ellipse cx="278" cy="235" rx="240" ry="205" fill="url(#clBlob)" opacity=".82"/>
   <ellipse className="cl-orbit" cx="280" cy="235" rx="205" ry="160" fill="none" stroke="#bfc9ef" strokeDasharray="3 9" strokeWidth="1.5"/>
   <path d="M112 150 Q250 40 390 118 M112 150 Q240 330 185 345 M390 118 Q480 230 425 350 M185 345 Q310 420 425 350" fill="none" stroke="url(#clLine)" strokeWidth="2.5" strokeDasharray="6 8" className="cl-match-line"/>
   <g className="cl-glow"><circle cx="280" cy="230" r="74" fill="#fff" opacity=".78"/><circle cx="280" cy="230" r="58" fill="#fff" stroke="#dfe5fb" strokeWidth="2"/><path d="M255 233c10-22 39-22 50 0M260 250c9 12 31 12 40 0" fill="none" stroke="#7c88df" strokeWidth="4" strokeLinecap="round"/><circle cx="264" cy="217" r="4" fill="#7c88df"/><circle cx="296" cy="217" r="4" fill="#7c88df"/></g>
   {people.map((p,i)=><g key={i} className="cl-person cl-glow" transform={`translate(${p.x} ${p.y})`}><ellipse cx="0" cy="40" rx="37" ry="10" fill="#aeb9d8" opacity=".28"/><path d="M-32 37Q-29 4 0 4Q29 4 32 37Z" fill={p.shirt}/><rect x="-8" y="2" width="16" height="17" rx="7" fill={p.skin}/><circle cy="-15" r="23" fill={p.skin}/><path d="M-23-18Q-21-43 2-39Q25-37 24-14Q12-28-1-27Q-13-18-23-18" fill={p.hair}/><circle cx="-8" cy="-13" r="2" fill="#35405a"/><circle cx="8" cy="-13" r="2" fill="#35405a"/><path d="M-5-3Q0 1 5-3" fill="none" stroke="#9d665a" strokeWidth="1.6" strokeLinecap="round"/><circle cx="27" cy="22" r="8" fill="#fff" stroke="#dce3f6"/><path d="M24 22h6M27 19v6" stroke={p.shirt} strokeWidth="1.6" strokeLinecap="round"/></g>)}
   <g className="cl-person"><circle cx="82" cy="275" r="17" fill="#fff" stroke="#dce4f4"/><path d="M75 275h14M82 268v14" stroke="#e5a15f" strokeWidth="2.5" strokeLinecap="round"/></g>
   <g className="cl-person"><circle cx="474" cy="230" r="20" fill="#fff" stroke="#dce4f4"/><path d="M465 230l6 6 12-13" fill="none" stroke="#59b8b0" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round"/></g>
   <circle className="cl-ping" cx="280" cy="230" r="68" fill="none" stroke="#7e8ce8" strokeWidth="2"/>
  </svg>
  <div className="cl-match-card"><p style={{color:"#5969c8",fontWeight:750}}>A connection beyond industries</p><p style={{marginTop:4,color:"#52627f"}}>A researcher, a designer and a founder — different expertise, one shared idea.</p></div>
  <div className="cl-legend">{FIELDS.map(f=><span key={f.name}><i style={{background:f.color}}/>{f.name}</span>)}</div>
 </div>;
}
