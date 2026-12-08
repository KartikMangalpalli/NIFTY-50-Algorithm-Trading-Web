import { useEffect, useMemo, useState } from "react";
import {
  Activity, ArrowDownRight, ArrowUpRight, BarChart3, CalendarDays,
  CheckCircle2, ChevronDown, Clock3, Database, Gauge, RefreshCw,
  ShieldCheck, SlidersHorizontal, TrendingUp, Wallet, Zap
} from "lucide-react";
import {
  Area, AreaChart, CartesianGrid, Legend, Line, LineChart, ResponsiveContainer,
  Tooltip, XAxis, YAxis
} from "recharts";

const API = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";
const palette = ["#8b9cff", "#3dd6b5", "#f5b85b", "#f17f9a", "#b69cff", "#5bb8ed"];
const money = (value) => new Intl.NumberFormat("en-IN", {
  style: "currency", currency: "INR", maximumFractionDigits: 0
}).format(value ?? 0);
const pct = (value) => `${Number(value ?? 0).toFixed(2)}%`;
const number = (value, digits = 2) => Number(value ?? 0).toFixed(digits);

function MetricCard({ label, value, detail, icon: Icon, tone = "blue" }) {
  return <article className="metric-card">
    <div className="metric-top"><span>{label}</span><span className={`metric-icon ${tone}`}><Icon size={17}/></span></div>
    <strong>{value}</strong><small>{detail}</small>
  </article>;
}

function LoadingPanel({ error, onRetry }) {
  return <div className="loading-panel">
    {error ? <><span className="error-mark">!</span><strong>Unable to load dashboard data</strong><p>{error}</p><button className="secondary-btn" onClick={onRetry}><RefreshCw size={15}/> Retry</button></> :
    <><span className="loader"/><strong>Calculating strategy performance</strong><p>Loading the historical dataset and running the six backtests…</p></>}
  </div>;
}

function App() {
  const [summary, setSummary] = useState(null);
  const [comparison, setComparison] = useState(null);
  const [live, setLive] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [selectedStrategy, setSelectedStrategy] = useState("Adaptive Strategy Selection");
  const [chartMode, setChartMode] = useState("equity");

  const loadData = async () => {
    setLoading(true); setError("");
    try {
      const [summaryRes, comparisonRes] = await Promise.all([
        fetch(`${API}/api/historical/nifty50/summary`),
        fetch(`${API}/api/strategies/comparison`)
      ]);
      if (!summaryRes.ok) throw new Error(`Historical API returned ${summaryRes.status}`);
      if (!comparisonRes.ok) {
        const body = await comparisonRes.json().catch(() => ({}));
        throw new Error(body.detail || `Strategy API returned ${comparisonRes.status}`);
      }
      const [summaryData, comparisonData] = await Promise.all([summaryRes.json(), comparisonRes.json()]);
      setSummary(summaryData); setComparison(comparisonData);
      fetch(`${API}/api/market/nifty50`).then(r => r.ok ? r.json() : null).then(setLive).catch(() => setLive(null));
    } catch (e) { setError(e.message || "Could not connect to the backend."); }
    finally { setLoading(false); }
  };

  useEffect(() => { loadData(); }, []);

  const selected = comparison?.strategies?.find(s => s.name === selectedStrategy) || comparison?.strategies?.[0];
  const chartData = useMemo(() => {
    if (!comparison?.equity_curve) return [];
    const source = comparison.equity_curve;
    // The dashboard chart uses every 5th point plus the final point for responsive rendering.
    return source.filter((_, i) => i % 5 === 0 || i === source.length - 1);
  }, [comparison]);
  const activeRegime = comparison ? Object.entries(comparison.regime_distribution || {}).sort((a,b) => b[1]-a[1])[0] : null;
  const benchmark = comparison?.benchmark;

  return <div className="app-shell">
    <aside className="sidebar">
      <div className="brand"><div className="brand-mark"><Activity size={21}/></div><div><b>QUANT<span>EDGE</span></b><small>DECISION SYSTEM</small></div></div>
      <div className="side-label">WORKSPACE</div>
      <a className="nav-item active"><Gauge size={17}/> Overview</a>
      <a className="nav-item"><BarChart3 size={17}/> Strategy analysis</a>
      <a className="nav-item"><Database size={17}/> Historical data</a>
      <div className="side-label market-label">MARKET</div>
      <div className="market-mini"><span className="market-dot"/> NIFTY 50 <small>INDEX</small></div>
      <div className="sidebar-bottom">
        <div className="safe-note"><ShieldCheck size={17}/><div><b>Decision support only</b><small>No live orders are placed</small></div></div>
        <div className="user-chip"><div className="avatar">N</div><div><b>NIFTY 50</b><small>Algorithmic research</small></div></div>
      </div>
    </aside>

    <main className="main-content">
      <header className="topbar">
        <div className="breadcrumb">Workspace <span>/</span> <b>Overview</b></div>
        <div className="top-actions"><span className="system-status"><i/> SYSTEM ONLINE</span><button className="icon-btn" onClick={loadData} title="Refresh data"><RefreshCw size={16}/></button><div className="date-chip"><CalendarDays size={15}/> Historical analysis</div></div>
      </header>

      <section className="page-heading">
        <div><div className="eyebrow"><span/> ALGORITHMIC MARKET INTELLIGENCE</div><h1>Market overview</h1><p>Monitor NIFTY 50 strategy performance, market regimes and historical risk.</p></div>
        <div className="heading-actions"><span className="period-pill">2016 — 2026 <ChevronDown size={14}/></span><button className="primary-btn" onClick={loadData}><RefreshCw size={15}/> Refresh analysis</button></div>
      </section>

      {loading ? <LoadingPanel/> : error ? <LoadingPanel error={error} onRetry={loadData}/> : <>
        <section className="market-banner">
          <div className="market-title"><div className="index-icon"><TrendingUp size={20}/></div><div><small>INDIAN EQUITY INDEX</small><h2>NIFTY 50</h2></div></div>
          <div className="market-stat"><small>DATA COVERAGE</small><b>{summary?.trading_days?.toLocaleString("en-IN")} <em>sessions</em></b></div>
          <div className="market-stat"><small>HISTORICAL RANGE</small><b>{summary?.start_date} <em>to</em> {summary?.end_date}</b></div>
          <div className="market-stat"><small>LIVE QUOTE</small><b>{live?.data?.ltp ? money(live.data.ltp) : "Not connected"} <em>{live?.data?.ltp ? "Angel One" : "Historical mode"}</em></b></div>
          <div className="market-live"><span className="live-dot"/> DATA READY</div>
        </section>

        <section className="metrics-grid">
          <MetricCard label="BEST STRATEGY CAGR" value={pct(Math.max(...comparison.strategies.map(s => s.metrics.cagr_pct)))} detail={comparison.strategies.reduce((a,b) => a.metrics.cagr_pct > b.metrics.cagr_pct ? a : b).name} icon={TrendingUp} tone="green"/>
          <MetricCard label="BENCHMARK CAGR" value={pct(benchmark?.cagr_pct)} detail="NIFTY 50 buy & hold" icon={BarChart3}/>
          <MetricCard label="ADAPTIVE MAX DRAWDOWN" value={pct(comparison.strategies.find(s => s.name === "Adaptive Strategy Selection")?.metrics.max_drawdown_pct)} detail="Peak-to-trough decline" icon={Activity} tone="orange"/>
          <MetricCard label="CURRENT DOMINANT REGIME" value={activeRegime?.[0] || "—"} detail={activeRegime ? `${activeRegime[1]} historical sessions` : "Regime classification"} icon={Zap} tone="purple"/>
        </section>

        <section className="content-grid">
          <article className="panel chart-panel">
            <div className="panel-heading"><div><div className="eyebrow">PORTFOLIO PERFORMANCE</div><h3>Equity curve comparison</h3><p>Growth of ₹1,00,000 · historical backtest</p></div>
              <div className="segmented"><button className={chartMode === "equity" ? "chosen" : ""} onClick={() => setChartMode("equity")}>Equity</button><button className={chartMode === "return" ? "chosen" : ""} onClick={() => setChartMode("return")}>Returns</button></div>
            </div>
            <div className="chart-legend"><span><i className="legend-primary"/> {selectedStrategy}</span><span><i className="legend-benchmark"/> NIFTY 50 Buy & Hold</span></div>
            <div className="main-chart">
              <ResponsiveContainer width="100%" height="100%">
                {chartMode === "equity" ? <AreaChart data={chartData} margin={{top:10,right:12,left:4,bottom:0}}>
                  <defs><linearGradient id="strategyFill" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#8b9cff" stopOpacity={0.22}/><stop offset="100%" stopColor="#8b9cff" stopOpacity={0}/></linearGradient></defs>
                  <CartesianGrid stroke="#202b3d" strokeDasharray="3 5" vertical={false}/>
                  <XAxis dataKey="date" tickFormatter={v => v.slice(0,4)} tick={{fill:"#8190a8",fontSize:11}} axisLine={false} tickLine={false} minTickGap={35}/>
                  <YAxis tickFormatter={v => `₹${(v/1000).toFixed(0)}k`} tick={{fill:"#8190a8",fontSize:11}} axisLine={false} tickLine={false} width={58}/>
                  <Tooltip contentStyle={{background:"#101827",border:"1px solid #2a3850",borderRadius:10,color:"#eef2ff"}} labelStyle={{color:"#9aa9c0"}} formatter={(v) => money(v)}/>
                  <Area type="monotone" dataKey={selectedStrategy} name={selectedStrategy} stroke="#8b9cff" strokeWidth={2.2} fill="url(#strategyFill)" dot={false}/>
                  <Line type="monotone" dataKey="NIFTY 50 Buy & Hold" name="NIFTY 50 Buy & Hold" stroke="#3dd6b5" strokeWidth={1.8} dot={false}/>
                </AreaChart> : <LineChart data={chartData.map(d => ({...d, strategyReturn: (d[selectedStrategy]/100000-1)*100, benchmarkReturn: (d["NIFTY 50 Buy & Hold"]/100000-1)*100}))} margin={{top:10,right:12,left:4,bottom:0}}>
                  <CartesianGrid stroke="#202b3d" strokeDasharray="3 5" vertical={false}/>
                  <XAxis dataKey="date" tickFormatter={v => v.slice(0,4)} tick={{fill:"#8190a8",fontSize:11}} axisLine={false} tickLine={false}/>
                  <YAxis tickFormatter={v => `${v.toFixed(0)}%`} tick={{fill:"#8190a8",fontSize:11}} axisLine={false} tickLine={false} width={58}/>
                  <Tooltip contentStyle={{background:"#101827",border:"1px solid #2a3850",borderRadius:10,color:"#eef2ff"}} formatter={v => `${number(v)}%`}/>
                  <Line type="monotone" dataKey="strategyReturn" name={selectedStrategy} stroke="#8b9cff" strokeWidth={2} dot={false}/>
                  <Line type="monotone" dataKey="benchmarkReturn" name="NIFTY 50 Buy & Hold" stroke="#3dd6b5" strokeWidth={1.8} dot={false}/>
                </LineChart>}
              </ResponsiveContainer>
            </div>
            <div className="chart-foot"><span><Clock3 size={13}/> Next-day-open execution model</span><span>10 bps transaction costs</span></div>
          </article>

          <article className="panel selected-panel">
            <div className="panel-heading"><div><div className="eyebrow">STRATEGY INSIGHT</div><h3>Strategy snapshot</h3><p>Choose a strategy to inspect its results</p></div><SlidersHorizontal size={18} className="muted-icon"/></div>
            <label className="select-label">SELECT STRATEGY</label>
            <select value={selectedStrategy} onChange={e => setSelectedStrategy(e.target.value)}>
              {comparison.strategies.map(s => <option key={s.name}>{s.name}</option>)}
            </select>
            <div className="strategy-highlight"><span>COMPOUND ANNUAL GROWTH</span><strong>{pct(selected?.metrics.cagr_pct)}</strong><small>{selected?.name}</small></div>
            <div className="snapshot-list">
              <div><span>Sharpe ratio</span><b>{number(selected?.metrics.sharpe_ratio,3)}</b></div>
              <div><span>Maximum drawdown</span><b className="negative">{pct(selected?.metrics.max_drawdown_pct)}</b></div>
              <div><span>Annual volatility</span><b>{pct(selected?.metrics.ann_volatility_pct)}</b></div>
              <div><span>Market exposure</span><b>{pct(selected?.metrics.exposure_pct)}</b></div>
              <div><span>Completed trades</span><b>{selected?.metrics.completed_trades ?? 0}</b></div>
            </div>
            <div className="snapshot-note"><ShieldCheck size={15}/> Historical simulation. Not a return forecast.</div>
          </article>
        </section>

        <section className="panel comparison-panel">
          <div className="panel-heading"><div><div className="eyebrow">MODEL SCORECARD</div><h3>Strategy comparison</h3><p>Full-period backtest results across all six systems</p></div><span className="table-count">06 STRATEGIES</span></div>
          <div className="table-wrap"><table><thead><tr><th>STRATEGY</th><th>CAGR</th><th>SHARPE</th><th>MAX DRAWDOWN</th><th>WIN RATE</th><th>EXPOSURE</th><th>FINAL VALUE</th></tr></thead>
            <tbody>{comparison.strategies.map((s,i) => <tr key={s.name} className={selectedStrategy === s.name ? "row-selected" : ""} onClick={() => setSelectedStrategy(s.name)}>
              <td><span className="strategy-dot" style={{background:palette[i]}}/>{s.name}{s.selected_ma_system && <small className="sub-label">{s.selected_ma_system}</small>}</td>
              <td className={s.metrics.cagr_pct >= 0 ? "positive" : "negative"}>{pct(s.metrics.cagr_pct)}</td>
              <td>{number(s.metrics.sharpe_ratio,3)}</td><td className="negative">{pct(s.metrics.max_drawdown_pct)}</td><td>{pct(s.metrics.win_rate_pct)}</td><td>{pct(s.metrics.exposure_pct)}</td><td>{money(s.metrics.final_value)}</td>
            </tr>)}
            <tr className="benchmark-row"><td><span className="strategy-dot" style={{background:"#3dd6b5"}}/>NIFTY 50 Buy & Hold</td><td className="positive">{pct(benchmark?.cagr_pct)}</td><td>{number(benchmark?.sharpe_ratio,3)}</td><td className="negative">{pct(benchmark?.max_drawdown_pct)}</td><td>—</td><td>100.00%</td><td>{money(benchmark?.final_value)}</td></tr>
            </tbody></table></div>
        </section>

        <section className="bottom-grid">
          <article className="panel regime-panel"><div className="panel-heading"><div><div className="eyebrow">MARKET STATE MODEL</div><h3>Regime distribution</h3><p>Historical session classification</p></div><Zap size={18} className="muted-icon"/></div>
            <div className="regime-list">{Object.entries(comparison.regime_distribution || {}).map(([name,count],i) => <div className="regime-row" key={name}><div><span className="regime-dot" style={{background:palette[i]}}/>{name}</div><b>{count.toLocaleString("en-IN")} <small>{number(count/summary.trading_days*100,1)}%</small></b><div className="regime-track"><i style={{width:`${count/summary.trading_days*100}%`,background:palette[i]}}/></div></div>)}</div>
          </article>
          <article className="panel assumptions-panel"><div className="panel-heading"><div><div className="eyebrow">BACKTEST CONFIGURATION</div><h3>Simulation assumptions</h3><p>Shared execution settings</p></div><ShieldCheck size={18} className="muted-icon"/></div>
            <div className="assumption-row"><Wallet size={16}/><span>Initial capital</span><b>{money(comparison.assumptions.initial_capital)}</b></div>
            <div className="assumption-row"><Activity size={16}/><span>Transaction costs</span><b>{comparison.assumptions.transaction_cost_bps_round_trip} bps round trip</b></div>
            <div className="assumption-row"><Clock3 size={16}/><span>Execution</span><b>Next-day open</b></div>
            <div className="assumption-row"><ShieldCheck size={16}/><span>Trading direction</span><b>Long-only</b></div>
            <div className="assumption-row"><CalendarDays size={16}/><span>Validation period</span><b>{comparison.assumptions.validation_period.start} – {comparison.assumptions.validation_period.end}</b></div>
          </article>
        </section>
      </>}
      <footer><span>QUANTEDGE · NIFTY 50 ALGO TRADING DECISION SYSTEM</span><span>Research & backtesting interface · No order execution</span></footer>
    </main>
  </div>;
}

export default App;
