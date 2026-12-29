import { useEffect, useRef, useState } from "react";

const widgetKey = new URLSearchParams(window.location.search).get("key");

function getVisitorId() {
  let id = localStorage.getItem("visitorId");
  if (!id) {
    id = crypto.randomUUID();
    localStorage.setItem("visitorId", id);
  }
  return id;
}

export default function App() {
  const [messages, setMessages] = useState([]);
  const [text, setText] = useState("");
  const [typing, setTyping] = useState(false);
  const [connected, setConnected] = useState(false);
  const socket = useRef(null);

  useEffect(() => {
    if (!widgetKey) return;
    const ws = new WebSocket(`${(import.meta.env.VITE_API_URL || "http://localhost:8000").replace(/^http/, "ws")}/ws/visitor/${widgetKey}`);
    ws.onopen = () => ws.send(JSON.stringify({ visitor_id: getVisitorId() }));
    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      if (data.type === "history") {
        setMessages(data.messages);
        setConnected(true);
      }
      if (data.type === "typing") setTyping(true);
            if (data.type === "idle") setTyping(false);
      if (data.type === "message") {
        setMessages((old) => [...old, data.message]);
        if (data.message.sender !== "visitor") setTyping(false);
      }
    };
    ws.onclose = () => setConnected(false);
    socket.current = ws;
    return () => {
      ws.onclose = null;
      ws.close();
    };
  }, []);

  function send(event) {
    event.preventDefault();
    if (!text.trim() || !connected) return;
    socket.current.send(JSON.stringify({ content: text }));
    setText("");
  }

    return (
    <div className="flex h-screen flex-col bg-slate-50">
      <header className="bg-blue-600 px-4 py-3 text-white">
        <h1 className="font-semibold">Support chat</h1>
        <p className="text-xs text-blue-100">{connected ? "Online" : "Not connected"}</p>
      </header>

      <div className="flex-1 space-y-2 overflow-y-auto p-4">
        {messages.map((m) => (
          <div key={m.id} className={m.sender === "visitor" ? "flex justify-end" : "flex justify-start"}>
            <p
              className={
                "max-w-[80%] rounded-2xl px-3 py-2 text-sm " +
                (m.sender === "visitor" ? "bg-blue-600 text-white" : "border bg-white text-slate-800")
              }
            >
              {m.content}
            </p>
          </div>
        ))}
        {typing && <p className="text-xs text-slate-500">AI is typing...</p>}
      </div>

      <form onSubmit={send} className="flex gap-2 border-t bg-white p-3">
        <input
          className="min-w-0 flex-1 rounded-full border px-4 py-2 text-sm outline-none focus:border-blue-600"
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="Ask a question"
        />
        <button
          disabled={!connected}
          className="rounded-full bg-blue-600 px-4 py-2 text-sm text-white disabled:opacity-50"
        >
          Send
        </button>
      </form>
    </div>
  );
}