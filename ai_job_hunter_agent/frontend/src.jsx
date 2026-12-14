import React,{useEffect,useState} from "react";
import{createRoot}from"react-dom/client";
import"./style.css";
const API="http://127.0.0.1:8000/api";
function App(){
 const[jobs,setJobs]=useState([]),[stats,setStats]=useState({}),[msg,setMsg]=useState("");
 const[f,setF]=useState({title:"",company:"",location:"Hyderabad",source:"Manual",url:"",description:""});
 async function load(){try{let a=await fetch(API+"/jobs"),b=await fetch(API+"/stats");setJobs(await a.json());setStats(await b.json())}catch{setMsg("Start the backend to load jobs.")}}
 useEffect(()=>{load()},[]);
 async function resume(e){e.preventDefault();let d=new FormData();d.append("file",e.target.resume.files[0]);let r=await fetch(API+"/resume",{method:"POST",body:d});let x=await r.json();setMsg(x.message||x.detail)}
 async function add(e){e.preventDefault();let r=await fetch(API+"/jobs",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(f)});let x=await r.json();setMsg(r.ok?"Job added to review queue":x.detail);if(r.ok){setF({...f,title:"",company:"",url:"",description:""});load()}}
 async function review(id,decision){let r=await fetch(`${API}/jobs/${id}/review?decision=${decision}`,{method:"POST"});let x=await r.json();setMsg(x.status||x.detail);load()}
 async function applied(id){let r=await fetch(`${API}/jobs/${id}/mark-applied`,{method:"POST"});let x=await r.json();setMsg(x.status||x.detail);load()}
 return <main><header><div><small>YOUR DAILY CAREER ASSISTANT</small><h1>AI Job Hunter</h1><p>50 relevant fresher opportunities daily · You approve every application</p></div><a href={API+"/export.csv"}>Export job log</a></header>
 {msg&&<aside>{msg}</aside>}<section className="stats">{[["Discovered",stats.discovered],["Pending review",stats.pending],["Approved",stats.approved],["Applied",stats.applied]].map(x=><article><span>{x[0]}</span><b>{x[1]??"—"}</b></article>)}</section>
 <section><h2>1. Upload your resume</h2><form onSubmit={resume}><input name="resume" type="file" accept=".pdf" required/><button>Upload PDF</button></form></section>
 <section><h2>2. Add a job listing</h2><form className="grid" onSubmit={add}>
 <input placeholder="Job title" required value={f.title} onChange={e=>setF({...f,title:e.target.value})}/>
 <input placeholder="Company" value={f.company} onChange={e=>setF({...f,company:e.target.value})}/>
 <input placeholder="Location" value={f.location} onChange={e=>setF({...f,location:e.target.value})}/>
 <select value={f.source} onChange={e=>setF({...f,source:e.target.value})}><option>Manual</option><option>LinkedIn alert</option><option>Naukri alert</option><option>Company careers</option></select>
 <input className="full" placeholder="Job URL" type="url" required value={f.url} onChange={e=>setF({...f,url:e.target.value})}/>
 <textarea className="full" placeholder="Paste job description" required rows="5" value={f.description} onChange={e=>setF({...f,description:e.target.value})}/>
 <button className="full">Match and add to review queue</button></form></section>
 <section><h2>3. Review jobs ({jobs.length})</h2>{jobs.length===0?<p>No jobs tracked yet. Upload your resume and add a listing.</p>:jobs.map(j=><article className="job" key={j.id}><div className="jobhead"><div><b>{j.title}</b><p>{j.company} · {j.location} · {j.source}</p></div><strong>{j.match_score}% match</strong></div><p>{j.match_reason}</p><p><label>{j.status}</label> · <a href={j.url} target="_blank" rel="noreferrer">Open job ↗</a></p>{j.status==="PENDING_REVIEW"&&<><button onClick={()=>review(j.id,"APPROVED")}>Approve</button> <button className="red" onClick={()=>review(j.id,"REJECTED")}>Reject</button></>}{j.status==="APPROVED"&&<button onClick={()=>applied(j.id)}>Mark as applied</button>}</article>)}</section>
 <footer>Local MVP · No application is submitted automatically.</footer></main>
}
createRoot(document.getElementById("root")).render(<App/>);
