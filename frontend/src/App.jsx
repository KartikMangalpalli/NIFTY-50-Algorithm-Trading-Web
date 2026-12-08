import { useEffect, useMemo, useState } from "react";
import {
  Activity, BarChart3, CalendarDays, Clock3, Database, Gauge, RefreshCw,
  ShieldCheck, SlidersHorizontal, TrendingUp, Wallet, Zap, Search, ChevronDown
} from "lucide-react";
import {
  Area, AreaChart, CartesianGrid, Line, LineChart, ResponsiveContainer,
  Tooltip, XAxis, YAxis
} from "recharts";

const API = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";
const palette = ["#8b9cff", "#3dd6b5", "#f5b85b", "#f17f9a", "#b69cff", "#5bb8ed"];
const money = (v) => new Intl.NumberFormat("en-IN", {style:"currency",currency:"INR",maximumFractionDigits:0}).format(v ?? 0);
const pct = (v) => `${Number(v ?? 0).toFixed(2)}%`;
const num = (v,d=2) => Number(v ?? 0).toFixed(d);

function MetricCard({label,value,detail,icon:Icon,tone="blue"}) {
  return <article className="metric-card"><div className="metric-top"><span>{label}</span><span className={`metric-icon ${tone}`}><Icon size={17}/></span></div><strong>{value}</strong><small>{detail}</small></article>;
}
function LoadingPanel({error,onRetry}) {
  return <div className="loading-panel">{error ? <><span className="error-mark">!</span><strong>Unable to load data</strong><p>{error}</p><button className="secondary-btn" onClick={onRetry}><RefreshCw size={15}/> Retry</button></> : <><span className="loader"/><strong>Loading analysis</strong><p>Fetching historical data and strategy results…</p></>}</div>;
}
function App() {
  const [page,setPage]=useState("overview");
  const [summary,setSummary]=useState(null);
  const [comparison,setComparison]=useState(null);
  const [strategySignals,setStrategySignals]=useState(null);
  const [signalError,setSignalError]=useState("");
  const [live,setLive]=useState(null);
  const [liveLoading,setLiveLoading]=useState(false);
  const [liveError,setLiveError]=useState("");
  const [error,setError]=useState("");
  const [loading,setLoading]=useState(true);
  const [selectedStrategy,setSelectedStrategy]=useState("Adaptive Strategy Selection");
  const [history,setHistory]=useState([]);
  const [historyLoading,setHistoryLoading]=useState(false);
  const [historyError,setHistoryError]=useState("");
  const [startDate,setStartDate]=useState("2025-01-01");
  const [endDate,setEndDate]=useState("2026-12-31");
  const [historyLimit,setHistoryLimit]=useState("250");

  const refreshLiveQuote=async()=>{
    setLiveLoading(true);setLiveError("");
    try{
      const response=await fetch(`${API}/api/market/nifty50`);
      const body=await response.json().catch(()=>({}));
      if(!response.ok)throw new Error(body.detail||`Market API returned ${response.status}`);
      setLive(body);
    }catch(e){setLiveError(e.message||"Live quote unavailable.");}
    finally{setLiveLoading(false);}
  };
  const loadData=async()=>{
    setLoading(true);setError("");
    try{
      const [sr,cr]=await Promise.all([fetch(`${API}/api/historical/nifty50/summary`),fetch(`${API}/api/strategies/comparison`)]);
      if(!sr.ok) throw new Error(`Historical API returned ${sr.status}`);
      if(!cr.ok){const body=await cr.json().catch(()=>({}));throw new Error(body.detail||`Strategy API returned ${cr.status}`);}
      const [s,c]=await Promise.all([sr.json(),cr.json()]);
      setSummary(s);setComparison(c);
      try{const gr=await fetch(`${API}/api/strategies/signals`);const g=await gr.json();if(!gr.ok)throw new Error(g.detail||"Signal API unavailable");setStrategySignals(g);setSignalError("");}catch(signalErr){setSignalError(signalErr.message||"Could not load strategy signals.");}
      refreshLiveQuote();
    }catch(e){setError(e.message||"Could not connect to backend.");}
    finally{setLoading(false);}
  };
  const loadHistory=async()=>{
    setHistoryLoading(true);setHistoryError("");
    try{
      const params=new URLSearchParams({limit:historyLimit});
      if(startDate)params.set("start_date",startDate);
      if(endDate)params.set("end_date",endDate);
      const response=await fetch(`${API}/api/historical/nifty50/prices?${params}`);
      const body=await response.json();
      if(!response.ok)throw new Error(body.detail||`Historical API returned ${response.status}`);
      setHistory(body.prices||[]);
    }catch(e){setHistoryError(e.message||"Could not load historical prices.");}
    finally{setHistoryLoading(false);}
  };
  useEffect(()=>{loadData();},[]);
  useEffect(()=>{
    const timer=setInterval(refreshLiveQuote,60000);
    return ()=>clearInterval(timer);
  },[]);
  useEffect(()=>{if(page==="history")loadHistory();},[page]);
  const selected=comparison?.strategies?.find(s=>s.name===selectedStrategy)||comparison?.strategies?.[0];
  const chartData=useMemo(()=>comparison?.equity_curve?.filter((_,i)=>i%5===0||i===comparison.equity_curve.length-1)||[],[comparison]);
  const activeRegime=comparison?Object.entries(comparison.regime_distribution||{}).sort((a,b)=>b[1]-a[1])[0]:null;
  const benchmark=comparison?.benchmark;
  const bestStrategy=comparison?.strategies?.reduce((a,b)=>a.metrics.cagr_pct>b.metrics.cagr_pct?a:b,comparison.strategies[0]);
  const pageTitle=page==="overview"?"Market overview":page==="strategies"?"Strategy analysis":"Historical data";
  const pageDescription=page==="overview"?"Monitor NIFTY 50 strategy performance, market regimes and historical risk.":page==="strategies"?"Inspect each strategy's historical performance and compare risk-adjusted results.":"Explore bundled NIFTY 50 history and newly available Angel One daily candles.";
  const nav=(id,label,Icon)=><button className={`nav-item ${page===id?"active":""}`} onClick={()=>setPage(id)}><Icon size={17}/>{label}</button>;

  return <div className="app-shell">
    <aside className="sidebar">
      <div className="brand"><div className="brand-mark"><Activity size={21}/></div><div><b>QUANT<span>EDGE</span></b><small>DECISION SYSTEM</small></div></div>
      <div className="side-label">WORKSPACE</div>
      {nav("overview","Overview",Gauge)}
      {nav("strategies","Strategy analysis",BarChart3)}
      {nav("history","Historical data",Database)}
      <div className="side-label market-label">MARKET</div>
      <div className="market-mini"><span className="market-dot"/> NIFTY 50 <small>INDEX</small></div>
      <div className="sidebar-bottom"><div className="safe-note"><ShieldCheck size={17}/><div><b>Decision support only</b><small>No live orders are placed</small></div></div><div className="user-chip"><div className="avatar">N</div><div><b>NIFTY 50</b><small>Algorithmic research</small></div></div></div>
    </aside>
    <main className="main-content">
      <header className="topbar"><div className="breadcrumb">Workspace <span>/</span> <b>{pageTitle}</b></div><div className="top-actions"><span className="system-status"><i/> SYSTEM ONLINE</span><button className="icon-btn" onClick={page==="history"?loadHistory:loadData} title="Refresh"><RefreshCw size={16}/></button><div className="date-chip"><CalendarDays size={15}/> Historical analysis</div></div></header>
      <section className="page-heading"><div><div className="eyebrow"><span/> ALGORITHMIC MARKET INTELLIGENCE</div><h1>{pageTitle}</h1><p>{pageDescription}</p></div><div className="heading-actions"><span className="period-pill">2016 — 2026 <ChevronDown size={14}/></span><button className="primary-btn" onClick={page==="history"?loadHistory:loadData}><RefreshCw size={15}/> Refresh {page==="history"?"data":"analysis"}</button></div></section>

      {loading?<LoadingPanel/>:error?<LoadingPanel error={error} onRetry={loadData}/>:<>
        {page==="overview"&&<>
          <section className="market-banner">
            <div className="market-title"><div className="index-icon"><TrendingUp size={20}/></div><div><small>INDIAN EQUITY INDEX</small><h2>NIFTY 50</h2></div></div>
            <div className="market-stat"><small>DATA COVERAGE</small><b>{summary?.trading_days?.toLocaleString("en-IN")} <em>sessions</em></b></div>
            <div className="market-stat"><small>HISTORICAL RANGE</small><b>{summary?.start_date} <em>to</em> {summary?.end_date}</b></div>
            <div className="market-stat"><small>LIVE QUOTE</small><b>{live?.ltp?money(live.ltp):"Not connected"} <em>{live?.ltp?"Angel One":"Historical mode"}</em></b></div>
            <div className="market-live"><span className="live-dot"/> DATA READY</div>
          </section>
          <section className="panel live-quote-panel">
            <div className="live-quote-heading">
              <div><div className="eyebrow">ANGEL ONE · LIVE MARKET DATA</div><h3>NIFTY 50 live quote</h3><p>{live?.retrieved_at ? "Last successful update " + new Date(live.retrieved_at).toLocaleString("en-IN") : "Waiting for a live market quote"} · Auto-refresh every 60 seconds</p></div>
              <div className="live-quote-actions"><span className={live?"quote-status online":"quote-status offline"}><i/>{live?"CONNECTED":"NOT CONNECTED"}</span><button className="secondary-btn" onClick={refreshLiveQuote} disabled={liveLoading}><RefreshCw size={14}/>{liveLoading?"Refreshing":"Refresh quote"}</button></div>
            </div>
            {liveError&&<p className="inline-error live-error">{liveError} {live?.retrieved_at? "Showing last successful quote.":""}</p>}
            {live?.market_status_label&&<div className="market-session-row"><span className={live.session_window==="REGULAR_HOURS"?"session-indicator scheduled":"session-indicator closed"}/><b>{live.market_status_label}</b><small>{live.schedule_note}</small></div>}
            {live?.ltp!=null?<div className="live-quote-grid">
              <div className="live-price"><span>LAST TRADED PRICE</span><strong>{money(live.ltp)}</strong><small>{live.source||"Angel One SmartAPI"}</small></div>
              <div><span>OPEN</span><b>{money(live.open)}</b></div><div><span>DAY HIGH</span><b>{money(live.high)}</b></div><div><span>DAY LOW</span><b>{money(live.low)}</b></div>
              <div><span>PREVIOUS CLOSE</span><b>{money(live.close)}</b></div><div><span>CHANGE</span><b className={Number(live.ltp)-Number(live.close)>=0?"positive":"negative"}>{money(Number(live.ltp)-Number(live.close))} ({(((Number(live.ltp)-Number(live.close))/Number(live.close))*100).toFixed(2)}%)</b></div>
            </div>:<div className="live-quote-empty">{liveLoading?"Retrieving the latest quote…":"Live quote is unavailable. Historical analysis remains available."}</div>}
          </section>
          <section className="metrics-grid">
            <MetricCard label="BEST STRATEGY CAGR" value={pct(bestStrategy?.metrics.cagr_pct)} detail={bestStrategy?.name} icon={TrendingUp} tone="green"/>
            <MetricCard label="BENCHMARK CAGR" value={pct(benchmark?.cagr_pct)} detail="NIFTY 50 buy & hold" icon={BarChart3}/>
            <MetricCard label="ADAPTIVE MAX DRAWDOWN" value={pct(comparison.strategies.find(s=>s.name==="Adaptive Strategy Selection")?.metrics.max_drawdown_pct)} detail="Peak-to-trough decline" icon={Activity} tone="orange"/>
            <MetricCard label="DOMINANT HISTORICAL REGIME" value={activeRegime?.[0]||"—"} detail={activeRegime?`${activeRegime[1]} sessions`:"Regime classification"} icon={Zap} tone="purple"/>
          </section>
          <section className="content-grid">
            <article className="panel chart-panel"><div className="panel-heading"><div><div className="eyebrow">PORTFOLIO PERFORMANCE</div><h3>Equity curve comparison</h3><p>Growth of ₹1,00,000 · historical backtest</p></div></div><div className="chart-legend"><span><i className="legend-primary"/> Adaptive Strategy Selection</span><span><i className="legend-benchmark"/> NIFTY 50 Buy & Hold</span></div><div className="main-chart"><ResponsiveContainer width="100%" height="100%"><AreaChart data={chartData}><CartesianGrid stroke="#202b3d" strokeDasharray="3 5" vertical={false}/><XAxis dataKey="date" tickFormatter={v=>v.slice(0,4)} tick={{fill:"#8190a8",fontSize:11}} axisLine={false} tickLine={false}/><YAxis tickFormatter={v=>`₹${(v/1000).toFixed(0)}k`} tick={{fill:"#8190a8",fontSize:11}} axisLine={false} tickLine={false}/><Tooltip contentStyle={{background:"#101827",border:"1px solid #2a3850",borderRadius:10}} formatter={v=>money(v)}/><Area dataKey="Adaptive Strategy Selection" stroke="#8b9cff" strokeWidth={2} fill="#8b9cff" fillOpacity={.12} dot={false}/><Line dataKey="NIFTY 50 Buy & Hold" stroke="#3dd6b5" strokeWidth={1.8} dot={false}/></AreaChart></ResponsiveContainer></div><div className="chart-foot"><span><Clock3 size={13}/> Next-day-open execution model</span><span>10 bps transaction costs</span></div></article>
            <article className="panel selected-panel"><div className="panel-heading"><div><div className="eyebrow">STRATEGY INSIGHT</div><h3>Strategy snapshot</h3><p>Choose a strategy to inspect its results</p></div><SlidersHorizontal size={18} className="muted-icon"/></div><label className="select-label">SELECT STRATEGY</label><select value={selectedStrategy} onChange={e=>setSelectedStrategy(e.target.value)}>{comparison.strategies.map(s=><option key={s.name}>{s.name}</option>)}</select><div className="strategy-highlight"><span>COMPOUND ANNUAL GROWTH</span><strong>{pct(selected?.metrics.cagr_pct)}</strong><small>{selected?.name}</small></div><div className="snapshot-list"><div><span>Sharpe ratio</span><b>{num(selected?.metrics.sharpe_ratio,3)}</b></div><div><span>Maximum drawdown</span><b className="negative">{pct(selected?.metrics.max_drawdown_pct)}</b></div><div><span>Annual volatility</span><b>{pct(selected?.metrics.ann_volatility_pct)}</b></div><div><span>Market exposure</span><b>{pct(selected?.metrics.exposure_pct)}</b></div><div><span>Completed trades</span><b>{selected?.metrics.completed_trades??0}</b></div></div><div className="snapshot-note"><ShieldCheck size={15}/> Historical simulation. Not a return forecast.</div></article>
          </section>
          <section className="panel comparison-panel"><div className="panel-heading"><div><div className="eyebrow">MODEL SCORECARD</div><h3>Strategy comparison</h3><p>Full-period backtest results across all six systems</p></div><span className="table-count">06 STRATEGIES</span></div><div className="table-wrap"><table><thead><tr><th>STRATEGY</th><th>CAGR</th><th>SHARPE</th><th>MAX DRAWDOWN</th><th>WIN RATE</th><th>EXPOSURE</th><th>FINAL VALUE</th></tr></thead><tbody>{comparison.strategies.map((s,i)=><tr key={s.name} onClick={()=>{setSelectedStrategy(s.name);setPage("strategies");}}><td><span className="strategy-dot" style={{background:palette[i]}}/>{s.name}</td><td className="positive">{pct(s.metrics.cagr_pct)}</td><td>{num(s.metrics.sharpe_ratio,3)}</td><td className="negative">{pct(s.metrics.max_drawdown_pct)}</td><td>{pct(s.metrics.win_rate_pct)}</td><td>{pct(s.metrics.exposure_pct)}</td><td>{money(s.metrics.final_value)}</td></tr>)}<tr className="benchmark-row"><td>NIFTY 50 Buy & Hold</td><td className="positive">{pct(benchmark?.cagr_pct)}</td><td>{num(benchmark?.sharpe_ratio,3)}</td><td className="negative">{pct(benchmark?.max_drawdown_pct)}</td><td>—</td><td>100.00%</td><td>{money(benchmark?.final_value)}</td></tr></tbody></table></div></section>
        </>}

        {page==="strategies"&&<StrategyPage comparison={comparison} selected={selected} selectedStrategy={selectedStrategy} setSelectedStrategy={setSelectedStrategy} signals={strategySignals} signalError={signalError}/>}
        {page==="history"&&<HistoryPage rows={history} loading={historyLoading} error={historyError} startDate={startDate} setStartDate={setStartDate} endDate={endDate} setEndDate={setEndDate} limit={historyLimit} setLimit={setHistoryLimit} onSearch={loadHistory} summary={summary}/>}
      </>}
      <footer><span>QUANTEDGE · NIFTY 50 ALGO TRADING DECISION SYSTEM</span><span>Research & backtesting interface · No order execution</span></footer>
    </main>
  </div>;
}

function StrategyPage({comparison,selected,selectedStrategy,setSelectedStrategy,signals,signalError}){
  const metrics=selected?.metrics||{};
  const scoreRows=[
    ["CAGR",pct(metrics.cagr_pct)],["Total return",pct(metrics.total_return_pct)],["Sharpe ratio",num(metrics.sharpe_ratio,3)],
    ["Sortino ratio",num(metrics.sortino_ratio,3)],["Maximum drawdown",pct(metrics.max_drawdown_pct)],
    ["Annual volatility",pct(metrics.ann_volatility_pct)],["Win rate",pct(metrics.win_rate_pct)],
    ["Profit factor",num(metrics.profit_factor,3)],["Market exposure",pct(metrics.exposure_pct)],
    ["Completed trades",metrics.completed_trades??"—"],["Final portfolio value",money(metrics.final_value)]
  ];
  return <div className="page-stack">
    <StrategySignalsPanel data={signals} error={signalError}/>
    <section className="panel strategy-detail"><div className="panel-heading"><div><div className="eyebrow">INDIVIDUAL MODEL REVIEW</div><h3>Strategy performance</h3><p>Historical backtest metrics using the common execution assumptions</p></div><span className="table-count">2016–2026</span></div>
      <label className="select-label">SELECT STRATEGY</label><select className="wide-select" value={selectedStrategy} onChange={e=>setSelectedStrategy(e.target.value)}>{comparison.strategies.map(s=><option key={s.name}>{s.name}</option>)}</select>
      <div className="strategy-detail-grid"><div className="strategy-highlight"><span>COMPOUND ANNUAL GROWTH</span><strong>{pct(metrics.cagr_pct)}</strong><small>{selectedStrategy}</small></div><div className="strategy-highlight"><span>FINAL PORTFOLIO VALUE</span><strong>{money(metrics.final_value)}</strong><small>Initial capital {money(comparison.assumptions.initial_capital)}</small></div><div className="strategy-highlight"><span>RISK-ADJUSTED RETURN</span><strong>{num(metrics.sharpe_ratio,3)}</strong><small>Sharpe ratio</small></div></div>
      <div className="detail-metrics">{scoreRows.map(([label,value])=><div key={label}><span>{label}</span><b>{value}</b></div>)}</div>
    </section>
    <section className="panel"><div className="panel-heading"><div><div className="eyebrow">CROSS-STRATEGY SCORECARD</div><h3>Compare all strategies</h3><p>Select a row to inspect its metrics above</p></div></div><div className="table-wrap"><table><thead><tr><th>STRATEGY</th><th>CAGR</th><th>SHARPE</th><th>MAX DRAWDOWN</th><th>WIN RATE</th><th>FINAL VALUE</th></tr></thead><tbody>{comparison.strategies.map((s,i)=><tr key={s.name} className={selectedStrategy===s.name?"row-selected":""} onClick={()=>setSelectedStrategy(s.name)}><td><span className="strategy-dot" style={{background:palette[i]}}/>{s.name}{s.selected_ma_system&&<small className="sub-label">{s.selected_ma_system}</small>}</td><td className="positive">{pct(s.metrics.cagr_pct)}</td><td>{num(s.metrics.sharpe_ratio,3)}</td><td className="negative">{pct(s.metrics.max_drawdown_pct)}</td><td>{pct(s.metrics.win_rate_pct)}</td><td>{money(s.metrics.final_value)}</td></tr>)}</tbody></table></div></section>
    <section className="panel"><div className="panel-heading"><div><div className="eyebrow">METHODOLOGY</div><h3>Backtest assumptions</h3><p>Applied consistently across the strategy comparison</p></div></div><div className="assumption-grid"><div><span>Initial capital</span><b>{money(comparison.assumptions.initial_capital)}</b></div><div><span>Transaction cost</span><b>{comparison.assumptions.transaction_cost_bps_round_trip} bps round trip</b></div><div><span>Execution</span><b>{comparison.assumptions.execution}</b></div><div><span>Direction</span><b>{comparison.assumptions.direction}</b></div><div><span>Validation period</span><b>{comparison.assumptions.validation_period.start} to {comparison.assumptions.validation_period.end}</b></div><div><span>MA system selection</span><b>{comparison.ma_selection.selected_system}</b></div></div><p className="disclaimer">{comparison.disclaimer}</p></section>
  </div>;
}


function StrategySignalsPanel({data,error}){
  const [expanded,setExpanded]=useState("");
  const badgeClass=(signal)=>signal==="BUY"?"signal-buy":signal==="SELL"?"signal-sell":"signal-hold";
  return <section className="panel signal-panel">
    <div className="panel-heading"><div><div className="eyebrow">LATEST AVAILABLE DAILY CLOSE</div><h3>Strategy signal monitor</h3><p>{data?.data_source||"Fetching strategy data source…"}</p></div><span className="table-count">{data?.calculated_at||"SIGNALS"}</span></div>
    {error?<p className="inline-error">{error}</p>:!data?<div className="signal-loading">Loading strategy signals…</div>:<>
      <div className="signal-context"><div><span>MARKET REGIME</span><b>{data.market_regime}</b></div><div><span>LAST HISTORICAL CLOSE</span><b>{money(data.latest_close)}</b></div><div><span>MA SYSTEM SELECTED</span><b>{data.ma_system_selected_on_validation}</b></div></div>
      <div className="signal-grid">{data.signals.map(item=><article className="signal-card" key={item.name}>
        <div className="signal-card-top"><b>{item.name}</b><span className={badgeClass(item.signal)}>{item.signal}</span></div>
        <div className="signal-position">{item.position==="LONG"?"Long position state":"Flat position state"}</div>
        <p>{item.method}</p>
        <button className="signal-details-btn" onClick={()=>setExpanded(expanded===item.name?"":item.name)}>{expanded===item.name?"Hide indicator details":"View indicator details"} <ChevronDown size={13}/></button>
        {expanded===item.name&&<div className="signal-indicators">{Object.entries(item.indicators).map(([label,value])=><div key={label}><span>{label}</span><b>{value===null?"—":String(value)}</b></div>)}</div>}
      </article>)}</div>
      <p className="signal-disclaimer"><ShieldCheck size={14}/>{data.disclaimer}</p>
    </>}
  </section>;
}

function HistoryPage({rows,loading,error,startDate,setStartDate,endDate,setEndDate,limit,setLimit,onSearch,summary}){
  return <div className="page-stack">
    <section className="metrics-grid history-summary"><MetricCard label="TOTAL TRADING SESSIONS" value={summary.trading_days.toLocaleString("en-IN")} detail={`${summary.new_daily_candles||0} new Angel One candles`} icon={Database}/><MetricCard label="DATA START" value={summary.start_date} detail="First available session" icon={CalendarDays}/><MetricCard label="DATA END" value={summary.end_date} detail={summary.data_status==="live_daily_candles"?"Latest Angel One daily candle":"Last bundled session"} icon={Clock3}/><MetricCard label="SOURCE DATA MISSING" value={Object.values(summary.source_missing_values || {}).reduce((a,b)=>a+b,0)} detail={`${Object.values(summary.derived_missing_values || {}).reduce((a,b)=>a+b,0)} expected derived boundary values`} icon={ShieldCheck} tone="green"/></section>
    <section className="panel"><div className="panel-heading"><div><div className="eyebrow">DATA EXPLORER</div><h3>NIFTY 50 historical prices</h3><p>{summary.source||"Bundled Excel dataset"} · {summary.new_daily_candles||0} additional daily candles</p></div><span className="table-count">{summary.data_status==="live_daily_candles"?"LIVE + HISTORY":"HISTORICAL DATA"}</span></div>
      <div className="filter-bar"><label>FROM<input type="date" min={summary.start_date} max={summary.end_date} value={startDate} onChange={e=>setStartDate(e.target.value)}/></label><label>TO<input type="date" min={summary.start_date} max={summary.end_date} value={endDate<=summary.end_date?endDate:summary.end_date} onChange={e=>setEndDate(e.target.value)}/></label><label>ROWS<select value={limit} onChange={e=>setLimit(e.target.value)}><option value="100">100</option><option value="250">250</option><option value="500">500</option><option value="1000">1000</option></select></label><button className="primary-btn filter-btn" onClick={onSearch} disabled={loading}><Search size={15}/> Apply filters</button></div>
      {error&&<p className="inline-error">{error}</p>}
      {loading?<div className="table-loading"><span className="loader"/> Loading historical prices…</div>:<>
        <div className="history-result">Showing <b>{rows.length}</b> records · Sorted oldest to newest · Maximum {limit} rows</div>
        <div className="history-chart"><ResponsiveContainer width="100%" height="100%"><LineChart data={rows}><CartesianGrid stroke="#202b3d" strokeDasharray="3 5" vertical={false}/><XAxis dataKey="date" tickFormatter={v=>v.slice(0,7)} tick={{fill:"#8190a8",fontSize:10}} axisLine={false} tickLine={false}/><YAxis domain={["auto","auto"]} tick={{fill:"#8190a8",fontSize:10}} axisLine={false} tickLine={false}/><Tooltip contentStyle={{background:"#101827",border:"1px solid #2a3850",borderRadius:10}} formatter={v=>money(v)}/><Line dataKey="close" name="Close" stroke="#8b9cff" strokeWidth={2} dot={false}/></LineChart></ResponsiveContainer></div>
        <div className="table-wrap"><table><thead><tr><th>DATE</th><th>OPEN</th><th>HIGH</th><th>LOW</th><th>CLOSE</th><th>VOLUME</th><th>TURNOVER (CR)</th></tr></thead><tbody>{[...rows].reverse().map(row=><tr key={row.date}><td>{row.date}</td><td>{money(row.open)}</td><td>{money(row.high)}</td><td>{money(row.low)}</td><td className="price-close">{money(row.close)}</td><td>{Number(row.volume).toLocaleString("en-IN")}</td><td>{Number(row.turnover_cr).toLocaleString("en-IN",{maximumFractionDigits:2})}</td></tr>)}</tbody></table></div>
      </>}
    </section>
  </div>;
}
export default App;
