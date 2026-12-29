import { useEffect, useRef, useState } from "react";

const API = import.meta.env.VITE_API_URL || "http://localhost:8000";

function AgentChat({ token, conversationId }) {
  const [messages, setMessages] = useState([]);
  const [text, setText] = useState("");
  const [connected, setConnected] = useState(false);
  const socket = useRef(null);

  useEffect(() => {
    const ws = new WebSocket(`${(import.meta.env.VITE_API_URL || "http://localhost:8000").replace(/^http/, "ws")}/ws/agent/${conversationId}`);
    ws.onopen = () => ws.send(JSON.stringify({ token }));
    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      if (data.type === "history") {
        setMessages(data.messages);
        setConnected(true);
      }
      if (data.type === "message") setMessages((old) => [...old, data.message]);
    };
    ws.onclose = () => setConnected(false);
    socket.current = ws;
    return () => {
      ws.onclose = null;
      ws.close();
    };
  }, [token, conversationId]);

  function send(event) {
    event.preventDefault();
    if (!text.trim() || !connected) return;
    socket.current.send(JSON.stringify({ content: text }));
    setText("");
  }

  return (
    <div>
      <h2>Conversation {conversationId}</h2>
      <p>{connected ? "Online" : "Not connected"}</p>
      {messages.map((m) => (
        <p key={m.id}>
          <strong>{m.sender}:</strong> {m.content}
        </p>
      ))}
      <form onSubmit={send}>
        <input value={text} onChange={(e) => setText(e.target.value)} placeholder="Reply" />
        <button disabled={!connected}>Send</button>
      </form>
    </div>
  );
}

export default function Agent() {
  const [token, setToken] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [tickets, setTickets] = useState([]);
  const [active, setActive] = useState(null);
  const [error, setError] = useState("");

  async function request(path, options = {}, authToken = token) {
    const res = await fetch(API + path, {
      ...options,
      headers: { "Content-Type": "application/json", Authorization: `Bearer ${authToken}` },
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Request failed");
    return data;
  }

  async function login(event) {
    event.preventDefault();
    try {
      const data = await request("/auth/login", {
        method: "POST",
        body: JSON.stringify({ email, password }),
      });
      setToken(data.access_token);
      setTickets(await request("/tickets", {}, data.access_token));
      setError("");
    } catch (err) {
      setError(err.message);
    }
  }

  async function refresh() {
    try {
      setTickets(await request("/tickets"));
      setError("");
    } catch (err) {
      setError(err.message);
    }
  }

  async function open(ticket) {
    try {
      if (ticket.status === "open") {
        await request(`/tickets/${ticket.id}/accept`, { method: "POST" });
        await refresh();
      }
      setActive(ticket.conversation_id);
    } catch (err) {
      setError(err.message);
    }
  }

  async function resolve(ticket) {
    try {
      await request(`/tickets/${ticket.id}/close`, { method: "POST" });
      if (active === ticket.conversation_id) setActive(null);
      await refresh();
    } catch (err) {
      setError(err.message);
    }
  }

  if (!token) {
    return (
      <form onSubmit={login} className="page">
        <h1>Agent login</h1>
        <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="Email" />
        <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} placeholder="Password" />
        <button>Log in</button>
        <p>{error}</p>
      </form>
    );
  }

  return (
    <div className="page">
      <h1>Tickets</h1>
      <button onClick={refresh}>Refresh</button>
      <p>{error}</p>
      {tickets.map((t) => (
        <p key={t.id}>
          Ticket {t.id} ({t.status}) <button onClick={() => open(t)}>Open chat</button>
          {t.status === "assigned" && <button onClick={() => resolve(t)}>Resolve</button>}
        </p>
      ))}
      {active && <AgentChat key={active} token={token} conversationId={active} />}
    </div>
  );
}