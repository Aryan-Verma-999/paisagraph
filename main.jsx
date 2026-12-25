import {languages,displayText} from './languages.js'
import React,{useState,useEffect,useRef} from 'react'
import {createRoot} from 'react-dom/client'
import {Mic,PhoneOff,ArrowUp,Paperclip,FileText,AudioLines,Square,X,Link2Off,ArrowDown,Copy} from 'lucide-react'
import '@fontsource-variable/dm-sans/index.css'
import '@fontsource-variable/newsreader/index.css'
import '@fontsource-variable/noto-sans-devanagari/index.css'
import './style.css'

async function post(path,body){
 const form=body instanceof FormData
 const r=await fetch('/api/'+path,{method:'POST',headers:form?{}:{'Content-Type':'application/json'},body:form?body:JSON.stringify(body)})
 const data=await r.json()
 if(!r.ok)throw Error(typeof data.detail==='string'?data.detail:'Request failed. Check the case or server.')
 return data
}
function Signal({level}){
 return <div className="wave" aria-hidden="true">{Array.from({length:87},(_,i)=>{
 const x=(i-43)/43
 return <i key={i} style={{height:Math.round(4+(1-x*x)*(13+43*Math.cos(i*.12)**2)*(0.35+Math.sin(i*2.73)**2)*(1+level)),opacity:.45+.55*(1-x*x)}}/>
 })}</div>
}
function App(){
 const [config,setConfig]=useState({}),[mode,setMode]=useState('text'),[phase,state]=useState('Ready'),[log,update]=useState([]),[fact,show]=useState(null),[error,warn]=useState(''),[text,type]=useState(''),[level,meter]=useState(0),[original,edit]=useState(''),[source,inspect]=useState(null)
 const [partial,caption]=useState("")
 const live=useRef({}),ref=useRef(),scroll=useRef(),dialog=useRef()
 const [docMode,setDocMode]=useState("mock")
 const [origin,setOrigin]=useState('Demo data')
 const csv=useRef()
 const context=useRef({case:'PG-1042',offer:false,document:''})
 useEffect(()=>{fetch('/api/config').then(r=>r.json()).then(c=>{setConfig(c);setMode(c.single?'ptt':c.realtime?'live':c.voice?'ptt':'text');if(!c.single)ledger('PG-1042',undefined,null,true)}).catch(()=>warn('Start the local API on port 8000.'));return ()=>end()},[])
 useEffect(()=>{if(scroll.current)scroll.current.scrollTop=scroll.current.scrollHeight},[log])
 function end(){
  const a=live.current;live.current={}
  clearTimeout(a.timeout);clearInterval(a.levels);a.audio?.pause();a.room?.disconnect()
  if(a.rec?.state==='recording')a.rec.stop()
  a.stream?.getTracks().forEach(t=>t.stop());a.ctx?.close()
  caption("");meter(0);state('Ready')
 }
 function fail(e){end();warn(e.message||'Unable to start. Try text instead.')}
 const [language,setLanguage]=useState('hi'),[edits,setEdits]=useState({})
 const draft=language==='hi'?original:(edits[language]??displayText(fact,language)?.draft??'')
 function changeDraft(value){
  if(language==='hi') edit(value)
  else setEdits(old=>({...old,[language]:value}))
 }
 function receive(data){
  if(data.nodes) setEdits({})
  setOrigin(data.model||data.transcription==='live'||data.synthesis==='live'?'Live':data.origin==='cached'||data.case==='upload'&&docMode==='cached'?'Cached':'Demo data')
  if(data.tool==='clarify'){
   dialog.current?.close();inspect(null);show(null);edit('');caption('')
   context.current={choice:context.current.choice,case:data.case,offer:false,document:data.case==='upload'?context.current.document:''}
   update([data]);return
  }
  if(data.case!=='upload')context.current.document=''
  update(old=>[...old,data])
  if(data.nodes){
   context.current.case=data.case;context.current.offer=data.answer.endsWith('बनाऊँ?')
   show(data);edit(data.draft||'')
  }
 }
 async function ask(q){
  if(!q.trim())return
  warn('');type('');state('Thinking')
  try{receive({...await post('turn',{...context.current,text:q}),text:q});state('Ready')}catch(e){fail(e)}
 }
 async function start(channel=mode){
  warn('')
  if(channel==='text'){warn(config.voice?'Choose voice mode above or type below.':'Voice needs a server-side Sarvam key. You can type below.');ref.current.focus();return}
  end();const a=live.current;state('Connecting')
  try{
   if(channel==='live'){
    const [{Room,RoomEvent},auth]=await Promise.all([import('livekit-client'),post('token',{...context.current,text:'connect'})])
    if(a!==live.current)return
    const room=a.room=new Room()
    room.on(RoomEvent.TrackSubscribed,t=>{if(t.kind==='audio'){a.audio=t.attach();a.audio.play().catch(()=>warn('Allow audio playback.'))}})
    room.on(RoomEvent.Disconnected,()=>{if(a===live.current)fail(Error('Room disconnected. Try push-to-talk.'))})
    room.on(RoomEvent.DataReceived,(bytes,p,k,topic)=>{
     if(a!==live.current||!p?.isAgent)return
     const msg=new TextDecoder().decode(bytes)
     if(topic==='state'){
      clearTimeout(a.timeout)
      if(msg==='thinking')a.clock=performance.now()
      if(msg==='speaking'&&a.clock){console.info('Thinking to speaking ms',Math.round(performance.now()-a.clock));a.clock=0}
      state(msg[0].toUpperCase()+msg.slice(1))
     }
     if(topic==='partial')caption(msg)
     if(topic==='evidence'){caption('');receive(JSON.parse(msg))}
    })
    await room.connect(auth.url,auth.token)
    if(a!==live.current){room.disconnect();return}
    await room.startAudio()
    await room.localParticipant.setMicrophoneEnabled(true)
    a.levels=setInterval(()=>meter(Math.min(1,Math.max(room.localParticipant.audioLevel,...Array.from(room.remoteParticipants.values(),p=>p.audioLevel))*3)),80)
    if(!room.remoteParticipants.size)a.timeout=setTimeout(()=>fail(Error('No agent connected. Start the worker or choose push-to-talk.')),15000)
   }else{
    const stream=await navigator.mediaDevices.getUserMedia({audio:true})
    if(a!==live.current){stream.getTracks().forEach(t=>t.stop());return}
    a.stream=stream
    const ctx=a.ctx=new AudioContext(),an=ctx.createAnalyser();an.fftSize=256
    ctx.createMediaStreamSource(stream).connect(an)
    const bins=new Uint8Array(128)
    a.levels=setInterval(()=>{an.getByteFrequencyData(bins);meter(Math.max(...bins)/255)},80)
    const rec=a.rec=new MediaRecorder(stream),parts=[]
    a.stop=()=>{a.stopped=performance.now();rec.stop()}
    rec.ondataavailable=e=>parts.push(e.data)
    rec.onstop=async()=>{
     stream.getTracks().forEach(t=>t.stop());clearTimeout(a.timeout)
     if(a!==live.current)return
     state('Thinking')
     const form=new FormData(),mime=rec.mimeType.split(';')[0]
     form.append('file',new Blob(parts,{type:mime}),'voice.'+mime.split('/')[1])
     const began=performance.now()
     try{
      if(channel==='clip'){
       const clip=await post('transcribe',form)
       if(a!==live.current)return
       end();state('Ready');type(clip.text)
       setOrigin(clip.origin==='live'?'Live':'Cached')
       warn('Saaras v4 · '+clip.origin+' transcript. Review before sending. Sending uses model credits.')
       return
      }
      const {audio,...data}=await post('voice?'+new URLSearchParams(Object.entries(context.current).filter(([,v])=>v!=null)),form)
      if(a!==live.current)return
      receive(data)
      if(!audio){end();state('Ready');warn('Speech playback unavailable. See the text response.');return}
      if(config.single){
       const buffer=await ctx.decodeAudioData(Uint8Array.from(atob(audio),c=>c.charCodeAt(0)).buffer)
       const first=buffer.getChannelData(0).findIndex(v=>Math.abs(v)>=0.005)
       if(first<0)throw Error('Silent reply')
       await ctx.resume()
       const src=ctx.createBufferSource()
       src.buffer=buffer;src.connect(ctx.destination)
       const when=ctx.currentTime+0.02
       src.start(when);state('Speaking')
       const onset=when+first/buffer.sampleRate
       src.onended=()=>end()
       const watch=setInterval(()=>{
        const stamp=ctx.getOutputTimestamp()
        if(stamp.contextTime>=onset||ctx.state==='closed'){
         clearInterval(watch)
         if(stamp.contextTime<onset)return
         const ms=Math.round(stamp.performanceTime-(stamp.contextTime-onset)*1000-a.stopped)
         warn('Stop to first output · '+ms+' ms')
         requestAnimationFrame(()=>requestAnimationFrame(()=>post('snapshot',{ms,html:document.documentElement.outerHTML}).catch(()=>warn('Snapshot failed'))))
        }
       },20)
       return
      }
      const sound=a.audio=new Audio('data:audio/wav;base64,'+audio)
      ctx.createMediaElementSource(sound).connect(an);an.connect(ctx.destination)
      sound.onended=()=>{if(a===live.current)end()}
      await sound.play();console.info('Stop to playback ms',Math.round(performance.now()-began));state('Speaking')
     }catch(e){if(a===live.current)fail(e)}
    }
    rec.start();state('Listening');a.timeout=setTimeout(()=>{if(rec.state==='recording')a.stop()},config.single?10000:28000)
   }
  }catch(e){if(a===live.current)fail(e)}
 }
 async function ledger(caseId='PG-1044',choice=context.current.choice,file,home=false){
  const params=new URLSearchParams({case:caseId})
  if(choice)params.set('choice',choice)
  const body=new FormData()
  if(file)body.append('file',file)
  state('Matching credits');warn('')
  try{
   const data=await post('ledger?'+params,body)
   context.current.choice=choice
   update([])
   if(home){show(data);edit('');setOrigin('Demo data')}
   else receive({...data,text:'Synthetic ledger · '+caseId})
   state('Ready')
  }catch(e){fail(e)}
 }
 async function documents(statement){
  state('Reading PDFs');warn('');show(null);edit('');update([]);inspect(null)
  context.current={choice:context.current.choice,case:'unresolved',document:'',offer:false}
  try{
   const data=await post('documents?mode='+docMode+'&statement='+statement,{})
   context.current={choice:context.current.choice,case:'upload',document:data.document,offer:false}
   receive({...data,text:'Document AI · '+data.origin});state('Ready')
  }catch(e){fail(e)}
 }
 const busy=phase!=='Ready',voice=!!(live.current.room||live.current.rec)
 const matchQuestion=(fact?.status==='AMBIGUOUS'||fact?.summary?.items.some(row=>row.pending.length))&&<div className="match">
 <strong>Which order received credit CR-04?</strong>
 <p>Market · 19 Oct · No order reference. Confirm only if you know.</p>
 {['PG-1045','PG-1046'].map(id=><button key={id} disabled={busy} onClick={()=>ledger(id,id)}>{id==='PG-1045'?'Shoes':'Jacket'} · {id}</button>)}

 </div>
 return <><header><strong><AudioLines/>PaisaGraph</strong><span className="modeBadge">{origin}</span></header>
 <main><section>
 {fact?.summary&&<div className="ledger">
 <small>Verified outstanding</small>
 <h1 aria-live="polite">{fact.summary.value} total</h1>
 {matchQuestion}
 <div className="casesTitle">Open cases <small>Only verified balances count</small></div>
 {fact.summary.items.map(row=><button key={row.case} aria-pressed={fact.case===row.case} disabled={busy} onClick={()=>ledger(row.case)}>
 <span>{row.case} · {row.item}<small>{row.case==='PG-1042'?'Refund promise PDF · Bank statement':row.credits.join(' + ')|| (row.pending.length?'CR-04 · Match needed':row.case==='PG-1043'?'Statement missing':'No verified match')}</small></span>
 <strong>{row.value||(row.case==='PG-1043'?'Needs statement':'Needs match')}</strong></button>)}
 <details><summary>Statement tools</summary><div><a href="/api/ledger/statement" download>Download credits.csv</a>
 <input hidden ref={csv} type="file" accept=".csv" onChange={e=>{
  const file=e.target.files[0];e.target.value=''
  if(file)ledger(fact.case==='upload'?'PG-1044':fact.case,context.current.choice,file)
 }}/>
 <button disabled={busy} onClick={()=>csv.current.click()}>Reimport synthetic CSV</button></div></details>
 {fact.summary.duplicates>0&&<p role="status">{fact.summary.duplicates} duplicate credits skipped. Total unchanged.</p>}
 {context.current.choice&&<button disabled={busy} onClick={()=>ledger('PG-1045',null)}>Undo CR-04 match</button>}
 </div>}
 {!fact?.summary&&matchQuestion}
 {!fact?.summary&&!config.single&&<button className="ledgerOpen" disabled={busy} onClick={()=>ledger('PG-1042')}>View all open cases</button>}
 <div className="top"><span>Conversation</span><select aria-label="Conversation mode" value={mode} disabled={busy||config.single} onChange={e=>setMode(e.target.value)}>
 <option value="live" disabled={!config.realtime}>LiveKit conversation</option><option value="clip" disabled={!config.voice}>Saaras v4 · Transcript only</option><option value="ptt" disabled={!config.voice}>Push-to-talk</option><option value="text">Text only</option></select></div>
 {busy&&<Signal level={level}/>}
 {busy&&<p className="hint" role="status">{phase} · {phase==='Listening'&&mode!=='live'?'Tap stop to finish recording':'Voice session'}</p>}
 {error&&<p role="alert">{error}</p>}
 {partial&&<p lang="hi">{partial}</p>}
 <label className="top">Answers &amp; drafts
 <select value={language} onChange={e=>setLanguage(e.target.value)}>
 {Object.entries(languages).map(([code,label])=><option key={code} value={code} lang={code}>{label}</option>)}
 </select></label>
 <div className="transcript" ref={scroll} role="log">
 {!log.length?<><b>Try asking</b><button disabled={busy} onClick={()=>ask('Mera refund abhi tak kyun nahi aaya?')}>Mera refund abhi tak kyun nahi aaya?</button></>:log.map((v,i)=><div key={i}><b>You</b>{v.text}<b>PaisaGraph {v.ms!=null&&<small> · {v.model?'Sarvam 105B': 'Local'} {v.route_ms!=null&&<> {v.route_ms} ms · Graph {v.graph_ms} ms · </>}Turn {v.ms||'<1'} ms</small>}</b>{v.synthesis&&<small>Saaras {v.transcription} {v.stt_ms} ms · Bulbul v4 Flash {v.synthesis} {v.tts_ms} ms</small>}<TranslatedAnswer turn={v} language={language}/></div>)}</div>
 <form onSubmit={e=>{e.preventDefault();ask(text)}}><input ref={ref} aria-label="Question" disabled={busy} value={text} maxLength={600} onChange={e=>type(e.target.value)} placeholder="Ask about a refund…"/><button type="button" className="microphone" disabled={busy&&!voice&&phase!=='Connecting'} aria-label={busy?(phase==='Listening'&&mode!=='live'?'Finish recording':'End conversation'):'Record question'} title={busy?'Stop':'Record question'} onClick={()=>!busy?start(mode==='text'&&config.voice?'ptt':mode):mode!=='live'&&phase==='Listening'?live.current.stop():end()}>
 {busy?<Square size={19}/>:<Mic size={22}/>}</button><button disabled={busy||!text.trim()} aria-label="Send question"><ArrowUp/></button></form>
 </section>
 <aside>
 <div className="top"><span>Evidence</span><span>{context.current.case}</span></div>
 {!fact?<div className="empty"><FileText/><h2>Follow the evidence</h2><p>Ask about a refund to see the promise, statement and remaining balance here.</p></div>:<>
 <h2>{fact.value} {fact.due===null?'balance':'outstanding'}</h2><small>{fact.status==='PARTIALLY_SETTLED'?'Partly refunded':fact.status.replaceAll('_',' ')+' · '+fact.tool.replaceAll('_',' ')}</small>
 {fact.nodes.map((n,index)=><React.Fragment key={n.id}>{index>0&&<ArrowDown/>}<button className="node" onClick={()=>{inspect(n);dialog.current.showModal()}}><FileText/>{n.label}<strong>{n.value}</strong></button></React.Fragment>)}
 <div className="gap"><Link2Off/>{fact.due===null?'More evidence needed':'Not yet received'} <strong>{fact.value}</strong></div>
 {draft!==''||fact.draft?<><textarea aria-label="Recovery draft" lang={language} value={draft} onChange={e=>changeDraft(e.target.value)}/><button onClick={()=>navigator.clipboard.writeText(draft).then(()=>warn('Copied. Nothing sent.')).catch(()=>warn('Select the draft to copy manually.'))}><Copy/>Copy draft</button></>:fact.due>0&&<button disabled={busy} onClick={()=>ask('Prepare recovery draft')}>Prepare recovery draft</button>}
 </>}
 {!config.single&&<div className="docTools"><label>Document AI <select disabled={busy} value={docMode} onChange={e=>{setDocMode(e.target.value);if(context.current.case==='upload'){show(null);edit('');update([]);context.current={choice:context.current.choice,case:'unresolved',offer:false,document:''}}}}>
 <option value="mock">Mock extraction</option><option value="cached">Cached live extraction</option></select></label>
 <button disabled={busy} onClick={()=>documents(true)}><Paperclip/>Promise + statement</button>
 <button disabled={busy} onClick={()=>documents(false)}>Promise only</button></div>}

 </aside></main>
 <dialog ref={dialog}><button aria-label="Close" onClick={()=>dialog.current.close()}><X/></button><h2>{source?.label} · {source?.value}</h2><p>{source?.source}</p>
 {source?.pdf&&<a href={'/api/fixtures/'+source.pdf+'#page=1'} target="_blank" rel="noreferrer">Open page 1</a>}
 {source?.annotation&&<><p>Confidence {source.annotation.confidence}</p>{source.annotation.sources.map((s,i)=><p key={i}><a target="_blank" rel="noreferrer" href={'/api/source/'+context.current.document+'/'+source.role+'#page='+s.page_num}>Open page {s.page_num}</a> · {s.bbox_norm?.join(', ')}</p>)}</>}</dialog></>
}
createRoot(document.getElementById('root')).render(<App/>)

function TranslatedAnswer({turn,language}){
 const result=displayText(turn,language)
 const original=result===turn
 return <>{!original&&<small> &middot; {result.origin}</small>}<span lang={original?'hi':language}>{result.answer}</span></>
}
