import { useEffect, useRef, useState } from "react";
import "./App.css";

const API = "http://127.0.0.1:8000";
const WS = "ws://127.0.0.1:8000";
const PHOTO_CREDIT = "Image by Freepik";

const TEAM_COLORS = {
  "Red Bull Racing": "#3671C6",
  Ferrari: "#E8002D",
  Mercedes: "#27F4D2",
  McLaren: "#FF8000",
  "Aston Martin": "#229971",
  Alpine: "#0093CC",
  Williams: "#64C4FF",
  RB: "#6692FF",
  "Kick Sauber": "#52E252",
  "Haas F1 Team": "#B6BABD",
};

// 92.608 → "1:32.608"
function formatLap(seconds) {
  if (seconds == null) return "–";
  const m = Math.floor(seconds / 60);
  const s = (seconds % 60).toFixed(3).padStart(6, "0");
  return `${m}:${s}`;
}

// 0 se value tak number "ginti" karta hua badhta hai
function CountUp({ value, duration = 1600 }) {
  const [n, setN] = useState(0);
  useEffect(() => {
    let frame;
    const start = performance.now();
    const tick = (now) => {
      const p = Math.min((now - start) / duration, 1);
      setN(Math.round(value * (1 - Math.pow(1 - p, 3))));
      if (p < 1) frame = requestAnimationFrame(tick);
    };
    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [value, duration]);
  return <>{n.toLocaleString()}</>;
}

function Header({ races, sessionKey, onChange }) {
  return (
    <header className="header">
      <div className="brand">
        <div className="stripes"><i /><i /><i /></div>
        <h1>F1 <span>PITWALL</span> AI</h1>
      </div>
      <select value={sessionKey ?? ""} onChange={(e) => onChange(Number(e.target.value))}>
        {races.map((race) => (
          <option key={race.session_key} value={race.session_key}>
            {race.location}, {race.country_name}
          </option>
        ))}
      </select>
    </header>
  );
}

function Hero({ race, stats }) {
  return (
    <section className="hero">
      <div className="hero-bg" />
      <div className="streaks"><span /><span /><span /></div>
      <div className="hero-content">
        <p className="eyebrow">2024 Season · Race Intelligence</p>
        <h2>Every lap.<br /><span>Every decision.</span></h2>
        <p className="muted">Live race replays, fastest laps and strategy insights from real timing data.</p>
        {stats && (
          <div className="stats">
            <div className="stat"><b><CountUp value={stats.races} /></b><small>Races</small></div>
            <div className="stat"><b><CountUp value={stats.laps} /></b><small>Laps analysed</small></div>
            <div className="stat"><b><CountUp value={stats.drivers} /></b><small>Drivers</small></div>
          </div>
        )}
        {race && (
          <div className="chips">
            <span>📍 {race.location}, {race.country_name}</span>
            <span>📅 {new Date(race.date_start).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" })}</span>
          </div>
        )}
      </div>
      <span className="credit">{PHOTO_CREDIT}</span>
    </section>
  );
}

function StartLights() {
  return (
    <div>
      <div className="lights"><span /><span /><span /><span /><span /></div>
      <p className="lights-text">LIGHTS OUT AND AWAY WE GO...</p>
    </div>
  );
}

function LiveReplay({ sessionKey, onRestart }) {
  const [frame, setFrame] = useState(null);
  const [status, setStatus] = useState("connecting");
  const prevPositions = useRef({});

  useEffect(() => {
    let ws;
    const timer = setTimeout(() => {
      ws = new WebSocket(`${WS}/ws/replay/${sessionKey}?speed=0.6`);
      ws.onopen = () => setStatus("live");
      ws.onmessage = (event) => {
        const data = JSON.parse(event.data);
        if (data.error) return setStatus("error");
        if (data.done) return setStatus("finished");
        const prev = prevPositions.current;
        data.leaderboard.forEach((car) => {
          car.change = prev[car.driver] ? prev[car.driver] - car.position : 0;
        });
        prevPositions.current = Object.fromEntries(data.leaderboard.map((c) => [c.driver, c.position]));
        setFrame(data);
      };
      ws.onerror = () => setStatus("error");
    }, 2500);

    return () => {
      clearTimeout(timer);
      ws?.close();
    };
  }, [sessionKey]);

  return (
    <section className="card">
      <div className="card-title">
        <h2>📺 Live Replay</h2>
        <div className="replay-meta">
          <span className={`badge ${status}`}>{status}</span>
          {frame && <span key={frame.lap} className="lap">LAP {frame.lap}/{frame.total_laps}</span>}
          {status === "finished" && <button onClick={onRestart}>↻ Replay</button>}
        </div>
      </div>
      {!frame ? (
        <StartLights />
      ) : (
        <table>
          <thead>
            <tr><th>Pos</th><th>Driver</th><th>Last lap</th><th>Gap</th></tr>
          </thead>
          <tbody>
            {frame.leaderboard.map((car) => {
              const move = car.change > 0 ? "up" : car.change < 0 ? "down" : "";
              const podium = car.position <= 3 ? `p${car.position}` : "";
              return (
                <tr key={car.driver} className={`${podium} ${move}`}>
                  <td className="pos"><b>{car.position}</b></td>
                  <td>
                    <span className="team-bar" style={{ background: TEAM_COLORS[car.team] ?? "#888" }} />
                    <span className="driver">{car.driver}</span>
                    {move && <em className="delta">{car.change > 0 ? `▲${car.change}` : `▼${-car.change}`}</em>}
                    <small>{car.team}</small>
                  </td>
                  <td className="mono">{formatLap(car.last_lap)}</td>
                  <td className="mono">{car.gap == null ? "LEADER" : `+${car.gap.toFixed(3)}`}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      )}
    </section>
  );
}

function FastestLaps({ highlight }) {
  const [laps, setLaps] = useState([]);

  useEffect(() => {
    fetch(`${API}/fastest-laps`).then((r) => r.json()).then(setLaps);
  }, []);

  return (
    <section className="card">
      <div className="card-title"><h2>⚡ Fastest Laps</h2></div>
      <table>
        <thead>
          <tr><th>Race</th><th>Driver</th><th>Lap</th><th>Time</th></tr>
        </thead>
        <tbody>
          {laps.map((lap) => (
            <tr key={lap.location} className={lap.location === highlight ? "highlight" : ""}>
              <td>{lap.location}</td>
              <td className="driver">{lap.full_name}</td>
              <td className="mono">{lap.lap_number}</td>
              <td className="mono">{formatLap(lap.lap_duration)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}

export default function App() {
  const [races, setRaces] = useState([]);
  const [stats, setStats] = useState(null);
  const [sessionKey, setSessionKey] = useState(null);
  const [run, setRun] = useState(0);
  const [error, setError] = useState(false);

  useEffect(() => {
    fetch(`${API}/races`)
      .then((r) => r.json())
      .then((data) => {
        setRaces(data);
        setSessionKey(data[0]?.session_key ?? null);
      })
      .catch(() => setError(true));
    fetch(`${API}/stats`).then((r) => r.json()).then(setStats).catch(() => {});
  }, []);

  const selected = races.find((r) => r.session_key === sessionKey);

  if (error) {
    return <p className="muted center">⚠️ API se connect nahi ho paaya. Kya FastAPI (port 8000) chal raha hai?</p>;
  }

  return (
    <div className="app">
      <Header races={races} sessionKey={sessionKey} onChange={setSessionKey} />
      <Hero race={selected} stats={stats} />
      <main className="grid">
        {sessionKey && (
          <LiveReplay
            key={`${sessionKey}-${run}`}
            sessionKey={sessionKey}
            onRestart={() => setRun((n) => n + 1)}
          />
        )}
        <FastestLaps highlight={selected?.location} />
      </main>
    </div>
  );
}
