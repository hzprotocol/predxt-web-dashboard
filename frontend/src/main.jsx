import React, { useEffect, useMemo, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import "./styles.css";

const PUBLIC_ASSET_ID =
  "70771354585365381988139008309072205730081182435161568795508496003376222185889";

function wsUrl(path) {
  const proto = window.location.protocol === "https:" ? "wss" : "ws";
  const backend = import.meta.env.VITE_API_BASE || `${proto}://${window.location.host}`;
  return `${backend}${path}`;
}

function App() {
  const [mode, setMode] = useState("demo");
  const [assetId, setAssetId] = useState(PUBLIC_ASSET_ID);
  const [status, setStatus] = useState("idle");
  const [latest, setLatest] = useState(null);
  const [events, setEvents] = useState([]);
  const socketRef = useRef(null);

  const endpoint = useMemo(() => {
    if (mode === "demo") return "/ws/demo";
    return `/ws/polymarket?asset_id=${encodeURIComponent(assetId)}`;
  }, [assetId, mode]);

  useEffect(() => {
    setStatus("connecting");
    setEvents([]);
    const socket = new WebSocket(wsUrl(endpoint));
    socketRef.current = socket;

    socket.onopen = () => setStatus("connected");
    socket.onerror = () => setStatus("error");
    socket.onclose = () => setStatus("closed");
    socket.onmessage = (event) => {
      const payload = JSON.parse(event.data);
      setLatest(payload);
      setEvents((items) => [payload, ...items].slice(0, 12));
    };

    return () => socket.close();
  }, [endpoint]);

  const book = latest?.book || { bids: [], asks: [] };

  return (
    <main>
      <header>
        <div>
          <h1>predxt dashboard</h1>
          <p>Read-only prediction-market stream health and orderbook monitor.</p>
        </div>
        <StatusBadge status={status} />
      </header>

      <section className="controls">
        <div className="segmented">
          <button className={mode === "demo" ? "active" : ""} onClick={() => setMode("demo")}>
            Demo
          </button>
          <button
            className={mode === "polymarket" ? "active" : ""}
            onClick={() => setMode("polymarket")}
          >
            Polymarket
          </button>
        </div>
        <label>
          Asset id
          <input value={assetId} onChange={(event) => setAssetId(event.target.value)} />
        </label>
      </section>

      <section className="grid">
        <Panel title="Orderbook">
          <div className="best">
            <Metric label="Best bid" value={latest?.best_bid ?? "-"} />
            <Metric label="Best ask" value={latest?.best_ask ?? "-"} />
          </div>
          <BookTable asks={book.asks} bids={book.bids} />
        </Panel>

        <Panel title="Latest Event">
          <pre>{latest ? JSON.stringify(latest.typed_event || latest.message, null, 2) : "{}"}</pre>
        </Panel>
      </section>

      <section>
        <Panel title="Recent Events">
          <div className="event-list">
            {events.map((event, index) => (
              <div className="event-row" key={`${event.message.timestamp_ms}-${index}`}>
                <span>{event.message.venue}</span>
                <strong>{event.message.event_type || "raw"}</strong>
                <span>{event.message.asset_id || event.message.market_id || "n/a"}</span>
              </div>
            ))}
          </div>
        </Panel>
      </section>
    </main>
  );
}

function StatusBadge({ status }) {
  return <span className={`status ${status}`}>{status}</span>;
}

function Panel({ title, children }) {
  return (
    <article className="panel">
      <h2>{title}</h2>
      {children}
    </article>
  );
}

function Metric({ label, value }) {
  return (
    <div className="metric">
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}

function BookTable({ asks, bids }) {
  return (
    <table>
      <thead>
        <tr>
          <th>Side</th>
          <th>Price</th>
          <th>Size</th>
        </tr>
      </thead>
      <tbody>
        {asks.map((level) => (
          <tr className="ask" key={`ask-${level.price}`}>
            <td>ask</td>
            <td>{level.price.toFixed(4)}</td>
            <td>{level.size.toFixed(2)}</td>
          </tr>
        ))}
        {bids.map((level) => (
          <tr className="bid" key={`bid-${level.price}`}>
            <td>bid</td>
            <td>{level.price.toFixed(4)}</td>
            <td>{level.size.toFixed(2)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

createRoot(document.getElementById("root")).render(<App />);
