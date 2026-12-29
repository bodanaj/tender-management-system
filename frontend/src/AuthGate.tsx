import { FormEvent, useEffect, useState } from "react";
import type { ReactNode } from "react";
import { ShieldCheck, Eye, EyeOff, LoaderCircle } from "lucide-react";
type User = { id:number; name:string; email:string; role:string; is_active:boolean };
const API = (import.meta as any).env.VITE_API_BASE_URL?.replace(/\/$/,"") ?? "";
async function request(path:string, init:RequestInit = {}) {
  const response = await fetch(`${API}${path}`, { ...init, credentials:"include", headers:{ "Content-Type":"application/json", ...(init.headers || {}) } });
  const raw = await response.text();
  let data:any;
  try { data = raw ? JSON.parse(raw) : {}; } catch { throw new Error(response.ok ? "सर्वर से अमान्य उत्तर मिला।" : "सर्वर में समस्या है। कृपया थोड़ी देर बाद प्रयास करें।"); }
  if (!response.ok) {
    const detail = data?.detail;
    throw new Error(typeof detail === "string" ? detail : detail?.message || data?.error?.message || data?.message || "अनुरोध पूरा नहीं हो सका।");
  }
  return data;
}
export default function AuthGate({ children }:{children:ReactNode}) {
  const [user,setUser]=useState<User|null>(null);
  const [mode,setMode]=useState<"login"|"register">("login");
  const [loading,setLoading]=useState(true);
  const [submitting,setSubmitting]=useState(false);
  const [showPassword,setShowPassword]=useState(false);
  const [name,setName]=useState("");
  const [email,setEmail]=useState("");
  const [password,setPassword]=useState("");
  const [error,setError]=useState("");
  useEffect(()=>{ request("/api/auth/me").then(x=>setUser(x.user)).catch(()=>setUser(null)).finally(()=>setLoading(false)); },[]);
  async function submit(e:FormEvent) {
    e.preventDefault(); setError(""); setSubmitting(true);
    try {
      const data=await request(mode==="register"?"/api/auth/register":"/api/auth/login",{method:"POST",body:JSON.stringify(mode==="register"?{name,email,password}:{email,password})});
      setUser(data.user);
    } catch(err) { setError(err instanceof Error?err.message:"लॉगिन नहीं हो सका।"); }
    finally { setSubmitting(false); }
  }
  async function logout(){ try{await request("/api/auth/logout",{method:"POST"});}finally{setUser(null);setPassword("");} }
  if(loading) return <div className="auth-loading"><LoaderCircle className="spin"/> सुरक्षित सत्र जाँचा जा रहा है…</div>;
  if(user) return <>{children}<button className="auth-logout" onClick={logout} title={user.email}>लॉगआउट · {user.role.replace("_"," ")}</button></>;
  return <main className="auth-page"><section className="auth-panel"><div className="auth-brand"><span><ShieldCheck size={25}/></span><div><b>StateTender</b><small>SECURE PROCUREMENT WORKSPACE</small></div></div><div className="auth-copy"><div className="auth-kicker">YOUR WORKSPACE, PROTECTED</div><h1>{mode==="register"?"अपना खाता बनाएँ":"अपने खाते में साइन इन करें"}</h1><p>टेंडर अवसरों और अपने कार्यक्षेत्र तक सुरक्षित पहुँच प्राप्त करें।</p></div><form className="auth-form" onSubmit={submit}>{mode==="register"&&<label>पूरा नाम<input value={name} onChange={e=>setName(e.target.value)} autoComplete="name" minLength={2} maxLength={120} required placeholder="अपना नाम लिखें"/></label>}<label>ईमेल पता<input type="email" value={email} onChange={e=>setEmail(e.target.value)} autoComplete="email" required placeholder="name@example.com"/></label><label>पासवर्ड<div className="auth-password"><input type={showPassword?"text":"password"} value={password} onChange={e=>setPassword(e.target.value)} autoComplete={mode==="register"?"new-password":"current-password"} minLength={mode==="register"?12:1} maxLength={128} required placeholder={mode==="register"?"कम से कम 12 अक्षर":"अपना पासवर्ड लिखें"}/><button type="button" onClick={()=>setShowPassword(v=>!v)} aria-label="पासवर्ड दिखाएँ">{showPassword?<EyeOff size={18}/>:<Eye size={18}/>}</button></div></label>{mode==="register"&&<small className="auth-hint">पासवर्ड कम से कम 12 अक्षरों का होना चाहिए। नए खाते को सामान्य User अनुमति मिलेगी।</small>}{error&&<div className="auth-error" role="alert">{error}</div>}<button className="auth-submit" disabled={submitting}>{submitting?<><LoaderCircle className="spin" size={17}/> कृपया प्रतीक्षा करें…</>:mode==="register"?"खाता बनाएँ":"साइन इन करें"}</button></form><div className="auth-switch">{mode==="register"?"पहले से खाता है?":"नया खाता बनाना है?"}<button onClick={()=>{setMode(mode==="register"?"login":"register");setError("");}}> {mode==="register"?"साइन इन करें":"साइन अप करें"}</button></div><div className="auth-foot"><ShieldCheck size={15}/> सुरक्षित एन्क्रिप्टेड सत्र · भूमिका आधारित पहुँच</div></section></main>;
}
