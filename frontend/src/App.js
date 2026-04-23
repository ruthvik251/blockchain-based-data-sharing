/* eslint-disable */
import React, { useState, useEffect } from "react";
import {
  BrowserRouter as Router,
  Routes,
  Route,
  Navigate,
  Link,
  useNavigate,
} from "react-router-dom";
import {
  createUserWithEmailAndPassword,
  signInWithEmailAndPassword,
  signOut,
} from "firebase/auth";
import { ethers } from "ethers";
import { ToastContainer, toast } from "react-toastify";
import "react-toastify/dist/ReactToastify.css";

import { auth } from "./firebase";
import abi from "./contract_abi.json";

/* ────────── constants ────────── */
const CONTRACT_ADDRESS =
  process.env.REACT_APP_CONTRACT_ADDRESS ||
  "0xE6AE58D30A3B0ECE07A48Ec63AD19328cc77A6f4";
const BACKEND =
  process.env.REACT_APP_BACKEND_BASE_URL || "http://127.0.0.1:8000/api";
const BACKEND_UP       = `${BACKEND}/ipfs/encrypt-upload`;
const BACKEND_GRANT    = `${BACKEND}/ipfs/grant-key`;
const BACKEND_DL       = `${BACKEND}/ipfs/download/`;
const BACKEND_RSA      = `${BACKEND}/rsa/gen`;          // NEW
const IPFS_GATEWAY =
  process.env.REACT_APP_IPFS_GATEWAY || "http://127.0.0.1:8080/ipfs/";
const isAddress = a => /^0x[a-fA-F0-9]{40}$/.test(a);

// 👉 new helper – backend does all key work
// --- helper: create key only once ------------------------------------------
async function ensureRsaKey(addr, contract) {
  // 1) POST (backend will respond "created":False if already exists)
  const res = await fetch(`${BACKEND_RSA}/${addr}`, {method:"POST"});
  if (!res.ok) throw new Error("RSA backend error");
  const { pubPem, created } = await res.json();

  // 2) store on-chain only the first time
  if (created) {
    toast.info("Publishing RSA public key…");
    await (await contract.setMyPublicKey(pubPem)).wait();
    toast.success("RSA key stored!");
  }
}





/* ────────── APP WRAPPER ────────── */
export default function App() {
  return (
    <Router>
      <ToastContainer position="bottom-right" theme="colored" />
      <Main />
    </Router>
  );
}

/* ────────── MAIN COMPONENT ────────── */
function Main() {
  /* 🔐 auth */
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [user, setUser] = useState(null);

  /* 🦊 wallet / contract */
  const [wallet, setWallet] = useState("");
  const [signer, setSigner] = useState(null);
  const [contract, setContract] = useState(null);

  /* 📁 upload form */
  const [file, setFile] = useState(null);
  const [desc, setDesc] = useState("");

  /* 📂 file lists */
  const [files, setFiles] = useState([]);          // my uploads
  const [accessible, setAccessible] = useState([]);// files I can open

  /* 🎁 grant form */
  const [grantId,   setGrantId]   = useState("");
  const [grantAddr, setGrantAddr] = useState("");

  const nav = useNavigate();

  /* ───── auth helpers ───── */
  const login = () =>
    signInWithEmailAndPassword(auth, email, password)
      .then(c => { setUser(c.user); toast.success("Logged in"); })
      .catch(e => toast.error(e.message));

  const signUp = () =>
    createUserWithEmailAndPassword(auth, email, password)
      .then(c => { setUser(c.user); toast.success("Account created"); })
      .catch(e => toast.error(e.message));

  const logout = () => {
    signOut(auth);
    setUser(null);
    setWallet(""); setSigner(null); setContract(null);
    setFiles([]); setAccessible([]);
    toast.info("Logged out");
    nav("/");
  };

  /* ───── wallet connect ───── */
  const connectWallet = async () => {
    try {
      if (!window.ethereum) return toast.warn("Install MetaMask!");
      await window.ethereum.request({ method: "eth_requestAccounts" });

      const provider = new ethers.BrowserProvider(window.ethereum);
      const s = await provider.getSigner();
      const addr = await s.getAddress();

      setSigner(s);
      setWallet(addr);
      const c = new ethers.Contract(CONTRACT_ADDRESS, abi, s);
      setContract(c);

      /* ensure backend-generated RSA key exists */
      await ensureRsaKey(addr, c);

      toast.success("Wallet connected");
      nav("/dashboard");
    } catch (e) {
      console.error("Wallet connect error:", e);
      toast.error(e.message || "Failed to connect MetaMask");
    }
  };

  /* ───── UPLOAD ───── */
  const uploadFile = async () => {
    if (!file)        return toast.warn("Choose a file");
    if (!desc.trim()) return toast.warn("Add description");

    try {
      toast.info("Encrypting & uploading …");
      const fd = new FormData();
      fd.append("file", file);
      fd.append("description", desc.trim());
      fd.append("recipients_json", JSON.stringify([wallet])); // uploader only

      const upRes  = await fetch(BACKEND_UP, { method: "POST", body: fd });
      const upJson = await upRes.json();
      if (!upRes.ok) throw new Error(upJson.detail || "backend error");

      const recipients = Object.keys(upJson.enc_keys);
      const blobs      = recipients.map(a => upJson.enc_keys[a]);

      toast.info("Saving on-chain …");
      const tx = await contract.uploadEncryptedFile(
        upJson.cid, desc.trim(), file.name, recipients, blobs
      );
      await tx.wait();

      toast.success("Stored!");
      setFile(null); setDesc("");
      loadFiles();
    } catch (err) {
      toast.error(err.reason ?? err.message);
    }
  };

  /* ───── grant ───── */
/* helper in Main */
/* ───── grant ───── */
const grantAccess = async (fid = grantId, addr = grantAddr) => {
  /* basic form-validation */
  if (fid === "" || isNaN(fid))   return toast.warn("Choose a file first");
  if (!isAddress(addr))          return toast.warn("Enter a valid address");

  try {
    /** 1️⃣  ask backend to re-wrap the AES key for the grantee */
    toast.info("Preparing key shard …");
    const res = await fetch(BACKEND_GRANT, {
      method : "POST",
      headers: { "Content-Type": "application/json" },
      body   : JSON.stringify({
                fileId      : Number(fid),       // ensure numeric
                newAddr     : addr.trim(),
                uploaderAddr: wallet             // our own address
              })
    });
    const j = await res.json();
    if (!res.ok) throw new Error(j.detail || "backend error");

    /** 2️⃣  backend returns { wrappedBlob } – sign on-chain with MetaMask */
    toast.info("Signing on-chain …");
    const tx = await contract.grantEncryptedKey(
                 Number(fid),
                 addr.trim(),
                 j.wrappedBlob                 // 0x… bytes blob
               );
    await tx.wait();

    toast.success("Access granted ✔");
    setGrantId(""); setGrantAddr("");

  } catch (e) {
    console.error(e);
    toast.error(e.message);
  }
};



  /* ───── load files ───── */
  const loadFiles = async () => {
    if (!contract) return;
    const total = Number(await contract.fileCount());
    const mine = [], can = [];
    for (let i=0;i<total;i++){
      const [cid, d, fname, up] = await contract.getFileMeta(i);
      if (up.toLowerCase() === wallet.toLowerCase())
        mine.push({ id: i, cid, desc: d, filename: fname });
      try { await contract.getMyEncryptedKey(i);
            can.push({ id: i, cid, desc: d, filename: fname }); }
      catch{}
    }
    setFiles(mine); setAccessible(can);
  };
  useEffect(()=>{ if(contract) loadFiles(); },[contract]);

  /* ─────── render ─────── */
  return (
    <>
      <NavBar wallet={wallet} logged={!!user} onLogout={logout} />
      <Routes>
        <Route path="/" element={
          !user ? (
            <LoginCard {...{email,setEmail,password,setPassword,onLogin:login,onSignUp:signUp}} />
          ) : !wallet ? (
            <ConnectCard connect={connectWallet} />
          ) : (
             <Home accessible={accessible} wallet={wallet}/>
          )
        }/>

      <Route path="/dashboard" element={
  wallet ? (
    <Dashboard
      wallet={wallet}   //  👈 NEW
      file={file} setFile={setFile}
      desc={desc} setDesc={setDesc}
      onUpload={uploadFile}
      files={files} ipfs={IPFS_GATEWAY}
      grantAddr={grantAddr} setGrantAddr={setGrantAddr}
      grantAccess={grantAccess}
    />
  ) : <Navigate to="/" replace />
}/>

        <Route path="/grant" element={
          wallet ? (
            <GrantPage {...{
              files,
              grantId,setGrantId,
              grantAddr,setGrantAddr,
              onGrant:grantAccess
            }}/>
          ) : <Navigate to="/" replace/>
        }/>

        <Route path="*" element={<Navigate to="/" replace/>}/>
      </Routes>
    </>
  );
}

/* ────────── COMPONENTS & STYLES (same look as before) ────────── */
const NavBar = ({wallet,logged,onLogout})=>(
  <nav style={S.nav}>
    <span style={S.logo}>🔗 DataShare</span>
    {wallet && (
      <>
        <Link style={S.link} to="/">Home</Link>
        <Link style={S.link} to="/dashboard">Dashboard</Link>
        <Link style={S.link} to="/grant">Grant Access</Link>
      </>
    )}
    <span style={{flex:1}}/>
    {wallet && <span style={S.addr}>{wallet.slice(0,6)}…{wallet.slice(-4)}</span>}
    {logged && <button onClick={onLogout} style={S.logout}>Logout</button>}
  </nav>
);

const LoginCard=({email,setEmail,password,setPassword,onLogin,onSignUp})=>(
  <div style={S.cardWide}>
    <h2>Login</h2>
    <input autoFocus value={email} onChange={e=>setEmail(e.target.value)} placeholder="email"/>
    <input type="password" value={password} onChange={e=>setPassword(e.target.value)} placeholder="password" style={{marginTop:6}}/>
    <div style={{marginTop:10}}>
      <button onClick={onLogin}>Login</button>{" "}
      <button onClick={onSignUp}>Sign Up</button>
    </div>
  </div>
);
const ConnectCard=({connect})=>(
  <div style={S.cardWide}>
    <h2>Connect Wallet</h2>
    <button onClick={connect}>🦊 Connect MetaMask</button>
  </div>
);
const Home=({accessible,wallet})=>(
  <div style={{padding:20}}>
    <h2>📂 Files You Can Open</h2>
    {accessible.length===0 ? <p>No accessible files.</p> :
      <div style={S.grid}>
        {accessible.map(f=>(
          <div key={f.id} style={S.card}>
            <h4>#{f.id}</h4><p>{f.desc}</p>
  <a href={`${BACKEND_DL}${f.id}?user=${wallet}`} style={S.open}>Download</a>
          </div>
        ))}
      </div>}
  </div>
);

const colorSet=["#e9f5ff","#eafaf1","#fff3e6","#f8f0ff","#fef5f7"];
const PREVIEW_REGEX = /\.(png|jpe?g|gif|bmp|webp|svg|pdf|mp4|webm|ogg|mp3|wav)$/i;
const isPreviewable = fname=>PREVIEW_REGEX.test(fname||"");

const Dashboard = ({
  file, setFile,
  desc, setDesc,
  onUpload,
  files,
  ipfs,
  grantAddr, setGrantAddr,
  grantAccess,
  wallet
}) => (
  <div style={{ padding: 20 }}>
    <div style={S.uploadBox}>
      <h3>📤 Upload</h3>
      <input type="file" onChange={e=>setFile(e.target.files[0]||null)} />
      <input value={desc} onChange={e=>setDesc(e.target.value)}
             placeholder="description" style={S.input}/>
      <button onClick={onUpload} style={S.btnGreen}>Send</button>
    </div>

    <div style={D.wrap}>
      {files.map((f,i)=>(
        <div key={f.id} style={{...D.card, background: colorSet[i%colorSet.length]}}>
          <h4># {f.id}</h4><p>{f.desc}</p>

          <a
            href={`${BACKEND_DL}${f.id}?user=${wallet}`}
            rel="noreferrer"
            target="_blank"
            style={D.link}
          >
            Download
          </a>

          <input value={grantAddr} onChange={e=>setGrantAddr(e.target.value)}
                 placeholder="grantee 0x…" style={D.input}/>
          <button style={D.btnSmall} onClick={()=>grantAccess(f.id,grantAddr)}>Grant</button>
        </div>
      ))}
    </div>
  </div>
);
/************************* GrantPage *************************/
const GrantPage = ({ files, grantId, setGrantId,
                     grantAddr, setGrantAddr, onGrant }) => (
  <div style={{padding:20,maxWidth:500,margin:"auto"}}>
    <h2>🔑 Grant File Access</h2>

    {/* ①  store only the numeric id in state */}
    <label>Select File:</label>
    <select
      value={grantId}
      onChange={e => setGrantId(Number(e.target.value))}           // 👈
      style={S.input}>
      <option value="">-- Select File --</option>
      {files.map(f => (
        <option key={f.id} value={f.id}>#{f.id} – {f.desc}</option>
      ))}
    </select>

    <label>Grantee Address:</label>
    <input
      value={grantAddr}
      onChange={e => setGrantAddr(e.target.value)}
      placeholder="0x…"
      style={S.input}
    />

    {/* ② call onGrant with *numeric* id */}
    <button onClick={() => onGrant(grantId, grantAddr)} style={S.btnBlue}>
      Grant Access
    </button>
  </div>
);


/* ────────── STYLES (unchanged) ────────── */
const S={
  nav:{display:"flex",alignItems:"center",background:"#0d6efd",color:"#fff",padding:"10px 20px"},
  logo:{fontWeight:600,fontSize:20},
  link:{color:"#fff",marginLeft:20,textDecoration:"none"},
  addr:{fontFamily:"monospace",marginRight:20},
  logout:{background:"#ffc107",border:0,padding:"6px 10px",cursor:"pointer"},
  cardWide:{maxWidth:340,margin:"60px auto",padding:20,border:"1px solid #ccc",borderRadius:8},
  grid:{display:"grid",gridTemplateColumns:"repeat(auto-fit,minmax(180px,1fr))",gap:20,marginTop:20},
  card:{background:"#f8f9fa",padding:15,borderRadius:8,boxShadow:"0 1px 4px rgba(0,0,0,.1)"},
  open:{color:"#0d6efd"},
  uploadBox:{border:"1px solid #ccc",borderRadius:10,padding:20,maxWidth:500,margin:"auto"},
  input:{display:"block",width:"100%",padding:8,marginTop:8},
  btnGreen:{marginTop:10,padding:"10px 20px",background:"#198754",color:"#fff",border:0},
  btnBlue:{marginTop:16,padding:"10px 20px",background:"#0d6efd",color:"#fff",border:0,cursor:"pointer"}
};
const D={
  wrap:{display:"grid",gridTemplateColumns:"repeat(auto-fit,minmax(220px,1fr))",gap:20,marginTop:30},
  card:{padding:15,borderRadius:10,boxShadow:"0 2px 6px rgba(0,0,0,.08)"},
  input:{display:"block",width:"100%",marginTop:8,padding:6},
  link:{color:"#0d6efd",fontSize:14},
  btnSmall:{marginTop:6,padding:"4px 10px",background:"#198754",color:"#fff",border:0,fontSize:13,cursor:"pointer"}
};
