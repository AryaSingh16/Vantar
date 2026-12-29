import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import api from '../lib/api';
import { ShieldAlert, ChevronRight, Activity, Zap, ExternalLink, X } from 'lucide-react';

const domainBadges = {
  CYBER: "bg-blue-100 text-blue-800 border border-blue-700/50",
  IDENTITY: "bg-purple-100 text-purple-800 border border-purple-700/50",
  FINANCIAL: "bg-orange-100 text-orange-800 border border-orange-700/50",
  FUSION: "bg-red-900/40 text-red-800 border border-red-700/50"
};

const Alerts = () => {
  const [alerts, setAlerts] = useState<any[]>([]);
  const [selectedAlert, setSelectedAlert] = useState<any>(null);
  const [alertChain, setAlertChain] = useState<any>(null);
  const navigate = useNavigate();

  useEffect(() => {
    fetchAlerts();
  }, []);

  const fetchAlerts = () => {
    api.get(`/api/v1/alerts/`)
      .then(res => {
        const uniqueAlerts = res.data.filter((v: any, i: number, a: any[]) => a.findIndex((t: any) => (t.alert_id === v.alert_id)) === i);
        setAlerts(uniqueAlerts);
      })
      .catch(err => console.error(err));
  };

  const handleAlertClick = (alertId: string) => {
    setAlertChain(null);
    api.get(`/api/v1/alerts/${alertId}`)
      .then(res => {
        setSelectedAlert(res.data);
        if (res.data.attack_chain_id) {
          api.get(`/api/v1/attack-chains/${res.data.attack_chain_id}`)
            .then(chainRes => {
              if (chainRes.data && chainRes.data.events && chainRes.data.events.length > 0) {
                 setAlertChain(chainRes.data);
              } else {
                 setAlertChain({ events: [] });
              }
            })
            .catch(err => {
              console.error(err);
              setAlertChain({ events: [] });
            });
        } else {
           setAlertChain({ events: [] });
        }
      })
      .catch(err => console.error(err));
  };

  const handleOpenInvestigation = async (alertId: string) => {
    try {
      const res = await api.post(`/api/v1/investigations/`, { alert_id: alertId });
      navigate('/investigations', { state: { selectedInvId: res.data.investigation_id } });
    } catch (err) {
      console.error('Failed to open investigation:', err);
      navigate('/investigations');
    }
  };

  return (
    <div className="space-y-4 h-[calc(100vh-6rem)] flex flex-col -mx-4 -mt-2">
      <div className="flex px-4 items-center justify-between">
        <h1 className="text-2xl font-bold font-mono text-slate-100 flex items-center gap-2">
          <ShieldAlert className="w-6 h-6 text-red-400" />
          Incident Queue
        </h1>
      </div>

      <div className="flex-1 flex px-4 gap-4 overflow-hidden relative">
        <div className={`flex-1 bg-slate-800 rounded-xl border border-slate-700 flex flex-col overflow-hidden shadow-sm transition-all ${selectedAlert ? 'mr-[400px]' : ''}`}>
          <div className="overflow-auto flex-1">
            <table className="w-full text-left text-sm text-slate-600">
              <thead className="bg-slate-800 text-slate-300 sticky top-0 z-10 shadow-sm border-b border-slate-700">
                <tr>
                  <th className="px-4 py-4 font-semibold uppercase tracking-wider text-xs w-64">Alert ID & Title</th>
                  <th className="px-4 py-4 font-semibold uppercase tracking-wider text-xs">Risk / Confidence</th>
                  <th className="px-4 py-4 font-semibold uppercase tracking-wider text-xs">Domains</th>
                  <th className="px-4 py-4 font-semibold uppercase tracking-wider text-xs">Status</th>
                  <th className="px-4 py-4 font-semibold uppercase tracking-wider text-xs">Created At</th>
                  <th className="px-4 py-4 font-semibold uppercase tracking-wider text-xs text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-700/50">
                {alerts.length === 0 ? (
                  <tr>
                    <td colSpan={6} className="px-6 py-8 text-center">
                      <div className="flex flex-col items-center justify-center py-16 text-slate-600">
                        <ShieldAlert className="w-12 h-12 mb-3 text-slate-400" />
                        <p className="text-lg font-medium">No Active Alerts</p>
                        <p className="text-sm text-slate-400">The system is monitoring. Alerts will appear here when threats are detected.</p>
                      </div>
                    </td>
                  </tr>
                ) : (
                  alerts.map((alert) => (
                    <tr 
                      key={alert.id} 
                      onClick={() => handleAlertClick(alert.alert_id)}
                      className={`hover:bg-gray-700/40 cursor-pointer transition-colors ${selectedAlert?.alert_id === alert.alert_id ? 'bg-gray-700/40 border-l-2 border-l-red-500' : 'border-l-2 border-l-transparent'}`}
                    >
                      <td className="px-4 py-3">
                        <div className="flex flex-col">
                           <span className="font-bold text-slate-100 line-clamp-1">{alert.title}</span>
                           <span className="font-mono text-slate-300 text-[10px] text-slate-600">{alert.alert_id.substring(0, 8)}...</span>
                        </div>
                      </td>
                      <td className="px-4 py-3">
                         <div className="flex items-center gap-2">
                           <span className={`text-lg font-black ${alert.risk_score >= 0.75 ? 'text-red-400' : 'text-orange-500'}`}>
                             {(alert.risk_score * 100).toFixed(0)}
                           </span>
                           <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${alert.severity === 'CRITICAL' ? 'bg-red-900/40 text-red-800' : 'bg-orange-900/50 text-orange-600'}`}>
                             {alert.severity}
                           </span>
                         </div>
                      </td>
                      <td className="px-4 py-3">
                        <div className="flex gap-1 flex-wrap max-w-[120px]">
                          {alert.domains?.includes('CYBER') && (
                            <span className={`px-1.5 py-0.5 rounded text-[9px] font-bold ${domainBadges.CYBER}`}>CYBER</span>
                          )}
                          {alert.domains?.includes('IDENTITY') && (
                            <span className={`px-1.5 py-0.5 rounded text-[9px] font-bold ${domainBadges.IDENTITY}`}>ID</span>
                          )}
                          {alert.domains?.includes('FINANCIAL') && (
                            <span className={`px-1.5 py-0.5 rounded text-[9px] font-bold ${domainBadges.FINANCIAL}`}>FIN</span>
                          )}
                          {(!alert.domains || alert.domains.length === 0) && (
                            <span className="text-[10px] text-slate-500 italic">No domain</span>
                          )}
                        </div>
                      </td>
                      <td className="px-4 py-3">
                         <span className="text-xs text-slate-300 font-medium">{alert.status}</span>
                      </td>
                      <td className="px-4 py-3 text-xs">
                         {new Date(alert.created_at).toLocaleTimeString()}
                      </td>
                      <td className="px-4 py-3 text-right">
                        <ChevronRight className="w-5 h-5 text-slate-600 inline-block group-hover:text-slate-300" />
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>

        {selectedAlert && (
          <div className="absolute right-4 top-0 bottom-0 w-[384px] bg-slate-800 rounded-xl border border-slate-700 shadow-sm flex flex-col z-20 overflow-hidden animate-in slide-in-from-right-8 duration-200">
             <div className="p-4 border-b border-slate-700 flex justify-between items-start bg-slate-900">
               <div>
                  <h3 className="font-bold text-lg text-slate-100 mb-1">Why Did We Alert?</h3>
                  <div className="font-mono text-slate-300 text-xs text-slate-600">{selectedAlert.alert_id.substring(0,8)}</div>
               </div>
               <button onClick={() => setSelectedAlert(null)} className="text-slate-600 hover:text-slate-100"><X className="w-5 h-5"/></button>
             </div>
             <div className="p-5 flex-1 overflow-y-auto space-y-6">
                
                <div>
                   <h4 className="text-xs font-semibold text-slate-600 uppercase tracking-wider mb-2">Fusion Narrative</h4>
                   <p className="text-sm text-slate-300 font-mono leading-relaxed bg-slate-900/60 p-3 rounded-lg border border-slate-700">
                     <span className="font-semibold text-red-400">Fusion detected</span> because cyber anomalies and financial execution occurred sequentially on the same resolved entity chain.
                     <br/><br/>
                     {selectedAlert.description}
                   </p>
                </div>

                <div>
                   <h4 className="text-xs font-semibold text-slate-600 uppercase tracking-wider mb-3">Evidence Breakdown</h4>
                   {alertChain ? (
                     <div className="space-y-3">
                       {alertChain.events.filter((e:any) => e.contribution_score > 0).map((evt: any, idx: number) => (
                         <div key={idx} className="flex items-start gap-3 p-2.5 bg-slate-900/40 rounded-lg border border-slate-700/30">
                           <Zap className="w-4 h-4 text-orange-500 shrink-0 mt-0.5" />
                           <div>
                             <div className="text-sm text-slate-100 font-medium">{evt.event_type} Anomaly</div>
                             <div className="text-xs text-slate-600 mt-1 line-clamp-2">
                               {evt.details?.action || evt.details?.process_name || 'Suspicious behavior detected'}
                             </div>
                           </div>
                           <span className="ml-auto text-red-400 font-bold text-xs shrink-0">
                             +{(evt.contribution_score * 100).toFixed(0)}
                           </span>
                         </div>
                       ))}
                       {alertChain.events.length > 0 && (
                         <div className="flex items-center justify-between p-2.5 bg-red-900/20 rounded-lg border border-red-900/30">
                           <span className="text-sm text-red-200 font-semibold">Cross-Domain Correlation Penalty</span>
                           <span className="text-red-400 font-bold text-xs">+12</span>
                         </div>
                       )}
                       {alertChain.events.length === 0 && (
                         <div className="text-sm text-slate-600 text-center py-4">No evidence collected.</div>
                       )}
                     </div>
                   ) : (
                     <div className="text-sm text-slate-600 text-center py-4">Loading evidence...</div>
                   )}
                </div>

                <div>
                   <h4 className="text-xs font-semibold text-slate-600 uppercase tracking-wider mb-2">Connected Entities</h4>
                   <div className="flex flex-wrap gap-2">
                     {selectedAlert.entity_ids?.map((id: string, i: number) => (
                        <span key={i} className="px-2 py-1 bg-slate-900 border border-slate-700 rounded text-xs text-slate-300 font-mono text-slate-300">ID: {id}</span>
                     ))}
                   </div>
                </div>

             </div>
             <div className="p-4 border-t border-slate-700 bg-slate-800">
                <button 
                  onClick={() => handleOpenInvestigation(selectedAlert.alert_id)}
                  className="w-full flex items-center justify-center gap-2 bg-blue-600 hover:bg-blue-500 text-slate-100 py-3 rounded-lg font-semibold transition-colors"
                >
                  <ExternalLink className="w-4 h-4" />
                  Open Full Investigation
                </button>
             </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default Alerts;
