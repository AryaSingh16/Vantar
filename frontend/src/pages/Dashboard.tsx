import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import api from '../lib/api';
import { LineChart, Line, ResponsiveContainer, YAxis, Tooltip, XAxis } from 'recharts';
import { ShieldAlert, Activity, AlertTriangle, Monitor, DollarSign, Crosshair, ArrowRight, Zap, Database, Clock } from 'lucide-react';
import { useLiveSignalStream } from '../context/LiveStreamContext';

const CustomTooltip = ({ active, payload }: any) => {
  if (active && payload && payload.length) {
    const data = payload[0].payload;
    const now = new Date();
    const timeLabel = `${now.getHours()}:${now.getMinutes()} UTC - Live Stream`;

    return (
      <div className="bg-slate-900 border border-slate-700 p-4 rounded-xl shadow-sm flex flex-col gap-2">
        <p className="text-xs text-slate-600 font-mono text-slate-300 mb-1">{timeLabel}</p>
        <div className="flex items-center gap-2">
          <Activity className="w-4 h-4 text-red-400" />
          <span className="text-lg font-bold font-mono text-slate-100">Risk Velocity: {data.riskVelocity?.toFixed(0) || 0} / 100</span>
        </div>
        <div className="text-xs text-slate-300 font-semibold truncate max-w-[200px]">
          {data.incidentName}
        </div>
        <div className="text-xs text-slate-600 mt-1 border-t border-slate-700 pt-1">
          <span className="text-blue-600 font-semibold">{data.cyberCount || 0} Cyber</span> | <span className="text-orange-600 font-semibold">{data.finCount || 0} Fin</span>
        </div>
      </div>
    );
  }
  return null;
};

const Dashboard = () => {
  const [stats, setStats] = useState({ alerts: 0, investigations: 0, highRiskEntities: 0, events24h: 0 });
  const [recentAlerts, setRecentAlerts] = useState<any[]>([]);
  const [topIncident, setTopIncident] = useState<any>(null);

  const { signals: mockSignals, eventCount: mockEventCount, sparklineData, isLive } = useLiveSignalStream();
  const [currentTime, setCurrentTime] = useState(new Date());

  const navigate = useNavigate();

  useEffect(() => {
    fetchData();
    const dataTimer = setInterval(fetchData, 15000);
    const timeTimer = setInterval(() => setCurrentTime(new Date()), 1000);

    return () => {
      clearInterval(dataTimer);
      clearInterval(timeTimer);
    };
  }, []);

  const fetchData = async () => {
    const results = await Promise.allSettled([
      api.get(`/api/v1/alerts/`),
      api.get(`/api/v1/investigations/`),
      api.get(`/api/v1/entities/`)
    ]);

    const alertsRes = results[0];
    const invsRes = results[1];
    const entitiesRes = results[2];

    let newAlertsCount = stats.alerts;
    let newInvsCount = stats.investigations;
    let newEntitiesCount = stats.highRiskEntities;

    if (alertsRes.status === 'fulfilled') {
      const alerts = alertsRes.value.data;
      const uniqueAlerts = alerts.filter((v: any, i: number, a: any[]) => a.findIndex((t: any) => (t.alert_id === v.alert_id)) === i);
      setRecentAlerts(uniqueAlerts.slice(0, 5));
      newAlertsCount = uniqueAlerts.length;

      if (uniqueAlerts.length > 0) {
        // Find the highest risk alert among the recent active ones
        const highestRisk = [...uniqueAlerts].sort((a, b) => b.risk_score - a.risk_score)[0];
        setTopIncident(highestRisk);
      } else {
        setTopIncident(null);
      }
    } else {
      console.error('Failed to fetch alerts', alertsRes.reason);
      setRecentAlerts([{ id: 'error', title: 'Error loading alerts', severity: 'MEDIUM', status: 'ERROR', created_at: new Date().toISOString() }]);
    }

    if (invsRes.status === 'fulfilled') {
      const invs = invsRes.value.data.filter((v: any, i: number, a: any[]) => a.findIndex((t: any) => t.investigation_id === v.investigation_id) === i);
      newInvsCount = invs.length;
    } else {
      console.error('Failed to fetch investigations', invsRes.reason);
    }

    if (entitiesRes.status === 'fulfilled') {
      const highRisk = entitiesRes.value.data.filter((e: any) => e.risk_score >= 0.75);
      newEntitiesCount = highRisk.length;
    } else {
      console.error('Failed to fetch entities', entitiesRes.reason);
    }

    setStats(prev => ({
      ...prev,
      alerts: newAlertsCount,
      investigations: newInvsCount,
      highRiskEntities: newEntitiesCount
    }));
  };

  return (
    <div className="space-y-4 h-[calc(100vh-6rem)] flex flex-col -mx-4 -mt-2">
      <div className="flex px-4 items-center justify-between">
        <h1 className="text-2xl font-bold font-mono text-slate-100 flex items-center gap-2">
          <Activity className="w-6 h-6 text-blue-500" />
          SOC Operations Center
        </h1>

        <div className="flex items-center gap-4 text-[10px] font-mono text-slate-300">
          <div className="flex items-center gap-1.5 text-slate-300 bg-slate-800 px-3 py-1 rounded border border-slate-700 font-bold text-xs tracking-wider">
            <Clock className="w-3.5 h-3.5" />
            <span>{currentTime.toISOString().split('T')[1].split('.')[0]} UTC</span>
          </div>
          <div className={`flex items-center gap-1 px-2 py-1 rounded border ${isLive ? 'text-blue-600 bg-blue-900/20 border-blue-900/50' : 'text-red-400 bg-red-900/20 border-red-900/50'}`}>
            <span className={`w-1.5 h-1.5 rounded-full ${isLive ? 'bg-blue-500 animate-pulse' : 'bg-red-900/300'}`}></span>
            STREAM: {isLive ? 'LIVE' : 'CONNECTION LOST'}
          </div>
          <div className="text-slate-600 bg-gray-100 px-2 py-1 rounded border border-slate-700">
            LAST EVENT: {mockSignals.length > 0 ? mockSignals[0].timestamp.toLocaleTimeString() : 'N/A'}
          </div>
        </div>
      </div>

      <div className="px-4 flex-1 flex flex-col gap-4 overflow-hidden">
        <div className="grid grid-cols-4 gap-4 shrink-0">
          <div className="bg-slate-800 p-4 rounded-xl border border-slate-700 shadow-sm flex items-center gap-4">
            <div className="w-12 h-12 rounded-lg bg-red-900/30 border border-red-500/30 flex items-center justify-center text-red-400"><ShieldAlert className="w-6 h-6" /></div>
            <div>
              <div className="text-xs text-slate-600 uppercase font-bold tracking-wider">Critical Alerts</div>
              <div className="text-3xl font-black text-slate-100">{stats.alerts}</div>
            </div>
          </div>
          <div className="bg-slate-800 p-4 rounded-xl border border-slate-700 shadow-sm flex items-center gap-4">
            <div className="w-12 h-12 rounded-lg bg-orange-900/30 border border-orange-500/30 flex items-center justify-center text-orange-500"><AlertTriangle className="w-6 h-6" /></div>
            <div>
              <div className="text-xs text-slate-600 uppercase font-bold tracking-wider">High Risk Entities</div>
              <div className="text-3xl font-black text-slate-100">{stats.highRiskEntities}</div>
            </div>
          </div>
          <div className="bg-slate-800 p-4 rounded-xl border border-slate-700 shadow-sm flex items-center gap-4">
            <div className="w-12 h-12 rounded-lg bg-blue-900/30 border border-blue-500/30 flex items-center justify-center text-blue-500"><Crosshair className="w-6 h-6" /></div>
            <div>
              <div className="text-xs text-slate-600 uppercase font-bold tracking-wider">Active Cases</div>
              <div className="text-3xl font-black text-slate-100">{stats.investigations}</div>
            </div>
          </div>
          <div className="bg-slate-800 p-4 rounded-xl border border-slate-700 shadow-sm flex items-center gap-4">
            <div className="w-12 h-12 rounded-lg bg-purple-900/30 border border-purple-500/30 flex items-center justify-center text-purple-500"><Database className="w-6 h-6" /></div>
            <div>
              <div className="text-xs text-slate-600 uppercase font-bold tracking-wider">24H Cross-Domain Events</div>
              <div className="text-3xl font-black text-slate-100">{mockEventCount.toLocaleString()}</div>
            </div>
          </div>
        </div>

        <div className="flex-1 grid grid-cols-3 gap-4 min-h-0">
          <div className="col-span-2 flex flex-col gap-4 min-h-0">
            <div className="bg-slate-800 rounded-xl border border-slate-700 p-5 flex flex-col shadow-sm h-64 shrink-0">
              <h3 className="text-sm font-semibold text-slate-300 uppercase tracking-wider mb-4 flex items-center gap-2"><Activity className="w-4 h-4" /> Global Risk Velocity (24h)</h3>
              <div className="flex-1 w-full h-full -ml-4">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart key={sparklineData[sparklineData.length - 1]?.time || 0} data={sparklineData}>
                    <XAxis hide dataKey="time" type="number" domain={['dataMin', 'dataMax']} />
                    <YAxis hide domain={[0, 100]} />
                    <Tooltip
                      content={<CustomTooltip />}
                      cursor={{ stroke: 'rgba(239, 68, 68, 0.4)', strokeWidth: 2, strokeDasharray: '5 5' }}
                    />
                    <Line type="monotone" dataKey="riskVelocity" stroke="#ef4444" strokeWidth={2} dot={false} activeDot={{ r: 6, fill: '#ef4444', stroke: '#fff', strokeWidth: 2 }} isAnimationActive={false} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="flex-1 bg-slate-800 rounded-xl border border-slate-700 p-5 flex flex-col shadow-sm min-h-0">
              <div className="flex justify-between items-center mb-4">
                <h3 className="text-sm font-semibold text-slate-300 uppercase tracking-wider flex items-center gap-2"><Zap className="w-4 h-4" /> Live Streaming Signals</h3>
              </div>
              <div className="flex-1 flex gap-4 overflow-hidden">
                <div className="flex-1 flex flex-col min-h-0">
                  <div className="text-xs text-blue-600 font-bold mb-2 pb-1 border-b border-slate-700 uppercase shrink-0">Cyber Anomalies</div>
                  <div className="flex-1 overflow-y-auto space-y-2 pr-2 font-mono text-slate-300 text-[10px]">
                    {mockSignals.filter(s => s.domain === 'CYBER').slice(0, 50).map((sig) => (
                      <div key={sig.id} className="animate-[slideInDown_0.3s_ease-out] bg-slate-900 p-2 rounded border border-slate-700 text-slate-300 flex justify-between items-center gap-2">
                        <div className="flex items-center gap-2">
                          <Monitor className="w-3 h-3 text-blue-500" /> {sig.message}
                        </div>
                        <div className="text-[9px] text-slate-600 whitespace-nowrap">
                          {Math.round((new Date().getTime() - sig.timestamp.getTime()) / 1000)}s ago
                        </div>
                      </div>
                    ))}
                    {mockSignals.filter(s => s.domain === 'CYBER').length === 0 && <div className="text-slate-400 italic">Waiting for signals...</div>}
                  </div>
                </div>

                <div className="w-px bg-gray-700"></div>

                <div className="flex-1 flex flex-col min-h-0">
                  <div className="text-xs text-orange-600 font-bold mb-2 pb-1 border-b border-slate-700 uppercase shrink-0">Financial Anomalies</div>
                  <div className="flex-1 overflow-y-auto space-y-2 pr-2 font-mono text-slate-300 text-[10px]">
                    {mockSignals.filter(s => s.domain === 'FINANCIAL').slice(0, 50).map((sig) => (
                      <div key={sig.id} className="animate-[slideInDown_0.3s_ease-out] bg-slate-900 p-2 rounded border border-slate-700 text-slate-300 flex justify-between items-center gap-2">
                        <div className="flex items-center gap-2">
                          <DollarSign className="w-3 h-3 text-orange-500" /> {sig.message}
                        </div>
                        <div className="text-[9px] text-slate-600 whitespace-nowrap">
                          {Math.round((new Date().getTime() - sig.timestamp.getTime()) / 1000)}s ago
                        </div>
                      </div>
                    ))}
                    {mockSignals.filter(s => s.domain === 'FINANCIAL').length === 0 && <div className="text-slate-400 italic">Waiting for signals...</div>}
                  </div>
                </div>
              </div>
            </div>
          </div>

          <div className="col-span-1 bg-slate-800 rounded-xl border border-slate-700 p-1 shadow-sm flex flex-col min-h-0">
            <div className="bg-slate-800 rounded-lg p-5 flex-1 flex flex-col min-h-0 overflow-hidden">
              <div className="flex items-center gap-2 mb-4 shrink-0">
                <span className="relative flex h-3 w-3">
                  <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-red-400 opacity-75"></span>
                  <span className="relative inline-flex rounded-full h-3 w-3 bg-red-900/300"></span>
                </span>
                <h3 className="text-sm font-semibold text-slate-300 uppercase tracking-wider">Top Priority Incident</h3>
              </div>

              {topIncident ? (
                <div className="flex-1 flex flex-col min-h-0">
                  <div className="mb-4 shrink-0">
                    <div className="text-3xl font-bold font-mono text-slate-100 leading-tight mb-2">{topIncident.title}</div>
                    <div className="text-xs font-mono text-slate-300 text-slate-600">{topIncident.alert_id}</div>
                  </div>

                  <div className="flex justify-between items-center bg-slate-900 p-4 rounded-lg border border-slate-700 mb-4 shrink-0">
                    <div className="text-xs text-slate-600 font-semibold uppercase">Risk Score</div>
                    <div className="text-3xl font-black text-red-400">{(topIncident.risk_score * 100).toFixed(0)}</div>
                  </div>

                  <div className="mb-6 shrink-0">
                    <div className="text-xs text-slate-600 font-semibold uppercase mb-2">Domains Involved</div>
                    <div className="flex gap-2">
                      {topIncident.domains?.includes('CYBER') && (
                        <span className="px-2 py-1 rounded text-[10px] font-bold bg-blue-100 text-blue-800 border border-blue-700/50">CYBER</span>
                      )}
                      {topIncident.domains?.includes('IDENTITY') && (
                        <span className="px-2 py-1 rounded text-[10px] font-bold bg-purple-100 text-purple-800 border border-purple-700/50">IDENTITY</span>
                      )}
                      {topIncident.domains?.includes('FINANCIAL') && (
                        <span className="px-2 py-1 rounded text-[10px] font-bold bg-orange-100 text-orange-800 border border-orange-700/50">FINANCIAL</span>
                      )}
                      {(!topIncident.domains || topIncident.domains.length === 0) && (
                        <span className="text-[10px] text-slate-500 italic">No domain data</span>
                      )}
                    </div>
                  </div>

                  <p className="text-sm text-slate-600 line-clamp-3 mb-6 flex-1 min-h-0">
                    {topIncident.description || 'Cross-domain fusion triggered due to rapid sequence of authentication anomalies and high-value financial transfers on linked identities.'}
                  </p>

                  <button onClick={async () => {
                      try {
                          const res = await api.post(`/api/v1/investigations/`, { alert_id: topIncident.alert_id });
                          navigate('/investigations', { state: { selectedInvId: res.data.investigation_id } });
                      } catch (err) {
                          console.error('Failed to open investigation:', err);
                          navigate('/investigations');
                      }
                  }} className="shrink-0 mt-auto w-full flex items-center justify-center gap-2 bg-red-600/90 hover:bg-red-900/300 text-slate-100 py-3 rounded-lg font-bold transition-colors border border-red-500">
                    Investigate Now <ArrowRight className="w-4 h-4" />
                  </button>
                </div>
              ) : (
                <div className="flex-1 flex items-center justify-center text-slate-600 text-sm">
                  No active high-risk incidents.
                </div>
              )}
            </div>
          </div>

        </div>
      </div>
    </div>
  );
};

export default Dashboard;
