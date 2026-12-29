import { useState } from "react";

const API = import.meta.env.VITE_API_URL || "http://localhost:8000";

export default function Admin() {
  const [mode, setMode] = useState("login");
  const [form, setForm] = useState({ company_name: "", email: "", password: "" });
  const [token, setToken] = useState("");
  const [company, setCompany] = useState(null);
  const [documents, setDocuments] = useState([]);
  const [agent, setAgent] = useState({ email: "", password: "" });
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);

  async function request(path, options = {}, authToken = token) {
    const headers = {};
    if (authToken) headers.Authorization = `Bearer ${authToken}`;
    if (typeof options.body === "string") headers["Content-Type"] = "application/json";
    const res = await fetch(API + path, { ...options, headers });
    if (res.status === 204) return null;
    const data = await res.json();
    if (!res.ok) {
      const detail = Array.isArray(data.detail) ? data.detail[0].msg : data.detail;
      throw new Error(detail || "Request failed");
    }
    return data;
  }

  // Runs an action, shows errors, and blocks double clicks
  async function run(action) {
    setBusy(true);
    setMessage("");
    try {
      await action();
    } catch (err) {
      setMessage(err.message);
    }
    setBusy(false);
  }

  function submit(event) {
    event.preventDefault();
    run(async () => {
      if (mode === "register") {
        await request("/auth/register", { method: "POST", body: JSON.stringify(form) }, "");
      }
      const login = { email: form.email, password: form.password };
      const data = await request("/auth/login", { method: "POST", body: JSON.stringify(login) }, "");
      // Fails for agents, so only admins get in
      const info = await request("/auth/company", {}, data.access_token);
      setCompany(info);
      setDocuments(await request("/documents", {}, data.access_token));
      setToken(data.access_token);
    });
  }

  function upload(event) {
    event.preventDefault();
    const element = event.target;
    run(async () => {
      await request("/documents", { method: "POST", body: new FormData(element) });
      setDocuments(await request("/documents"));
      element.reset();
      setMessage("Document uploaded");
    });
  }

  function remove(id) {
    run(async () => {
      await request(`/documents/${id}`, { method: "DELETE" });
      setDocuments(await request("/documents"));
    });
  }

  function addAgent(event) {
    event.preventDefault();
    run(async () => {
      await request("/users/agents", { method: "POST", body: JSON.stringify(agent) });
      setAgent({ email: "", password: "" });
      setMessage("Agent added");
    });
  }

  const change = (field) => (e) => setForm({ ...form, [field]: e.target.value });

  if (!token) {
    return (
      <form onSubmit={submit} className="page">
        <h1>{mode === "login" ? "Admin login" : "Register your company"}</h1>
        {mode === "register" && (
          <input value={form.company_name} onChange={change("company_name")} placeholder="Company name" required />
        )}
        <input type="email" value={form.email} onChange={change("email")} placeholder="Email" required />
        <input type="password" value={form.password} onChange={change("password")} placeholder="Password" required />
        <button disabled={busy}>{mode === "login" ? "Log in" : "Register"}</button>
        <p>{message}</p>
        <button type="button" onClick={() => setMode(mode === "login" ? "register" : "login")}>
          {mode === "login" ? "New company? Register" : "Have an account? Log in"}
        </button>
      </form>
    );
  }

  const snippet = `<script src="${window.location.origin}/widget.js" data-key="${company.widget_key}"></script>`;

  return (
  <div className="page">
      <h1>{company.name}</h1>
      <p>{busy ? "Please wait..." : message}</p>

      <h2>Documents</h2>
      <form onSubmit={upload}>
        <input type="file" name="file" accept=".pdf,.docx" required />
        <button disabled={busy}>Upload</button>
      </form>
      {documents.map((d) => (
        <p key={d.id}>
          {d.filename} ({d.status}) <button onClick={() => remove(d.id)} disabled={busy}>Delete</button>
        </p>
      ))}

      <h2>Add a support agent</h2>
      <form onSubmit={addAgent}>
        <input type="email" value={agent.email} onChange={(e) => setAgent({ ...agent, email: e.target.value })} placeholder="Agent email" required />
        <input type="password" value={agent.password} onChange={(e) => setAgent({ ...agent, password: e.target.value })} placeholder="Password (8+ characters)" minLength={8} required />
        <button disabled={busy}>Add agent</button>
      </form>

      <h2>Widget code</h2>
      <p>Paste this line into your website:</p>
      <pre style={{ whiteSpace: "pre-wrap", wordBreak: "break-all" }}>{snippet}</pre>
    </div>
  );
}