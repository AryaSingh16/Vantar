import { useState, useEffect } from 'react';
import api from '../lib/api';
import { Activity, ShieldAlert, Crosshair, Code, Zap } from 'lucide-react';

const domainBadges = {
  CYBER: "bg-blue-100 text-blue-800 border border-blue-700/50",
  IDENTITY: "bg-purple-100 text-purple-800 border border-purple-700/50",
  FINANCIAL: "bg-orange-100 text-orange-800 border border-orange-700/50",
  FUSION: "bg-red-900/40 text-red-800 border border-red-700/50"
};

const getDomain = (eventType: string) => {
  if (['AUTHENTICATION', 'DEVICE', 'SESSION'].includes(eventType)) return 'IDENTITY';
  if (['TRANSACTION', 'BENEFICIARY', 'ACCOUNT'].includes(eventType)) return 'FINANCIAL';
  if (['FUSION_ALERT'].includes(eventType)) return 'FUSION';
  return 'CYBER';
};

const AttackChains = () => {
  const [chains, setChains] = useState<any[]>([]);
  const [selectedChainId, setSelectedChainId] = useState<string | null>(null);
  const [chainDetails, setChainDetails] = useState<any>(null);
  const [selectedEvent, setSelectedEvent] = useState<any>(null);

  useEffect(() => {
    api.get(`/api/v1/attack-chains/`)
      .then(res => {
        setChains(res.data);
        if (res.data.length > 0) {
          setSelectedChainId(res.data[0].chain_id);
        }
      })
      .catch(err => console.error(err));
  }, []);

  useEffect(() => {
    if (selectedChainId) {
      api.get(`/api/v1/attack-chains/${selectedChainId}`)
        .then(res => {
          setChainDetails(res.data);
          if (res.data.events && res.data.events.length > 0) {
            setSelectedEvent(res.data.events[0]);
          } else {
            setSelectedEvent(null);
          }
        })
        .catch(err => console.error(err));
    }
  }, [selectedChainId]);

  return (
    <div className="space-y-4 h-[calc(100vh-6rem)] flex flex-col -mx-4 -mt-2">
      <div className="flex px-4 items-center justify-between">
        <h1 className="text-2xl font-bold font-mono text-slate-100 flex items-center gap-2">
          <Crosshair className="w-6 h-6 text-red-400" />
          Attack Chain Inspector
        </h1>
      </div>
      
      <div className="flex-1 flex gap-4 px-4 overflow-hidden">
        {/* Left Sidebar: List */}
        <div className="w-80 flex-shrink-0 bg-slate-800 rounded-xl border border-slate-700 flex flex-col overflow-hidden shadow-sm">
          <div className="p-4 border-b border-slate-700 bg-slate-800">
            <h2 className="text-slate-300 font-semibold uppercase text-xs tracking-wider">Detected Sequences</h2>
          </div>
          <div className="overflow-y-auto flex-1 p-2 space-y-2">
            {chains.length === 0 ? (
              <p className="text-slate-600 text-sm p-2">No active attack chains.</p>
            ) : (
              chains.map(chain => (
                <div 
                  key={chain.chain_id}
                  onClick={() => setSelectedChainId(chain.chain_id)}
                  className={`p-3 rounded-lg cursor-pointer border transition-colors ${selectedChainId === chain.chain_id ? 'bg-slate-800 border-red-500/50 shadow-inner' : 'bg-slate-900/40 border-slate-600 hover:bg-slate-800 hover:border-slate-700'}`}
                >
                  <div className="flex justify-between items-center mb-1">
                    <span className={`text-[10px] font-bold px-1.5 py-0.5 rounded ${chain.severity === 'CRITICAL' ? 'bg-red-900/40 text-red-400' : 'bg-orange-900/50 text-orange-600'}`}>
                      {chain.severity}
                    </span>
                    <span className="text-[10px] text-slate-600 font-mono text-slate-300">{new Date(chain.detected_at).toLocaleTimeString()}</span>
                  </div>
                  <div className="text-sm text-slate-100 font-medium leading-tight line-clamp-2">{chain.summary}</div>
                </div>
              ))
            )}
          </div>
        </div>

        {/* Center & Right Area */}
        <div className="flex-1 flex flex-col gap-4 overflow-hidden">
          {chainDetails ? (
            <>
              {/* Header Banner */}
              <div className="bg-slate-800/90 rounded-xl border border-slate-700 p-5 flex items-center justify-between shadow-sm shrink-0">
                <div>
                  <h2 className="text-2xl font-bold font-mono text-slate-100 mb-2">{chainDetails.summary}</h2>
                  <div className="flex space-x-2 items-center">
                    {chainDetails.domains?.map((domain: string) => (
                       <span key={domain} className={`px-2 py-0.5 rounded text-[10px] font-bold ${domainBadges[domain as keyof typeof domainBadges]}`}>
                          {domain}
                       </span>
                    ))}
                    {(!chainDetails.domains || chainDetails.domains.length === 0) && (
                       <span className="text-[10px] text-slate-500 italic">No domain data</span>
                    )}
                    <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-gray-700 text-slate-300 ml-4">
                      {chainDetails.entity_ids?.length || 0} ENTITIES INVOLVED
                    </span>
                  </div>
                </div>
                <div className="text-right flex flex-col items-end">
                  <span className="text-[10px] uppercase text-slate-600 font-semibold tracking-wider">Overall Risk Score</span>
                  <div className="flex items-baseline space-x-1">
                    <span className={`text-4xl font-black ${chainDetails.risk_score > 0.8 ? 'text-red-400' : 'text-orange-500'}`}>
                      {(chainDetails.risk_score * 100).toFixed(0)}
                    </span>
                    <span className="text-slate-600 font-medium">/100</span>
                  </div>
                </div>
              </div>

              {/* Bottom Split (Timeline vs Inspector) */}
              <div className="flex-1 flex gap-4 overflow-hidden min-h-0">
                
                {/* Timeline Column */}
                <div className="flex-1 bg-slate-800 rounded-xl border border-slate-700 p-5 flex flex-col overflow-hidden shadow-sm">
                  <h3 className="text-sm font-semibold text-slate-300 uppercase tracking-wider mb-4 flex items-center gap-2"><Activity className="w-4 h-4" /> Execution Flow</h3>
                  <div className="flex-1 overflow-y-auto pr-4 space-y-4 relative before:absolute before:inset-0 before:ml-3.5 before:-translate-x-px before:h-full before:w-0.5 before:bg-gray-700">
                    {(() => {
                      const fetchedEvents = chainDetails.events || [];
                      const displayEvents = fetchedEvents;

                      if (displayEvents.length === 0) {
                        return <div className="text-slate-600 text-sm p-4 text-center mt-10">No events found for this chain.</div>;
                      }

                      return displayEvents.map((evt: any, idx: number) => {
                        const domain = getDomain(evt.event_type);
                        const badge = domainBadges[domain as keyof typeof domainBadges];
                        const isSelected = selectedEvent?.event_id === evt.event_id;
                        
                        return (
                          <div 
                            key={evt.event_id} 
                            onClick={() => setSelectedEvent(evt)}
                            className="relative flex items-start group cursor-pointer"
                          >
                            <div className={`w-7 h-7 rounded-full flex items-center justify-center shrink-0 border-2 z-10 text-xs font-bold transition-colors ${isSelected ? 'border-red-500 bg-red-900/30 text-red-400' : 'border-slate-600 bg-slate-900 text-slate-600 group-hover:border-slate-700'}`}>
                              {idx + 1}
                            </div>
                            <div className={`ml-4 p-4 rounded-lg border flex-1 transition-colors ${isSelected ? 'bg-gray-700/50 border-red-500/50 shadow-inner' : 'bg-slate-900/60 border-slate-700 hover:border-gray-500'}`}>
                              <div className="flex justify-between items-center mb-2">
                                <span className={`text-xs font-bold px-2 py-1 rounded ${badge}`}>[{domain}] {evt.event_type}</span>
                                <span className="text-xs text-slate-600 font-mono text-slate-300">{new Date(evt.timestamp).toLocaleTimeString()}</span>
                              </div>
                              <div className="text-sm text-slate-100 mt-2 font-medium">
                                  {evt.details?.description ? evt.details.description : (
                                    <>
                                      {evt.event_type === 'AUTHENTICATION' && (evt.details?.success ? 'Successful Login' : 'Failed Login')}
                                      {evt.event_type === 'TRANSACTION' && `Wire Transfer of $${evt.details?.amount || 0}`}
                                      {evt.event_type === 'NETWORK' && `Network Connection to ${evt.details?.destination_ip || 'Unknown IP'}`}
                                      {evt.event_type === 'DNS' && `DNS Query: ${evt.details?.query_domain || 'Unknown Domain'}`}
                                      {evt.event_type === 'ENDPOINT' && `Suspicious Process: ${evt.details?.process_name || 'Unknown'}`}
                                      {evt.event_type === 'ACCOUNT' && `Account Action: ${evt.details?.action || 'Unknown'}`}
                                      {evt.event_type === 'BENEFICIARY' && `Beneficiary Action: ${evt.details?.action || 'Unknown'}`}
                                    </>
                                  )}
                              </div>
                              {evt.contribution_score > 0 && (
                                <div className="text-xs font-bold mt-2 text-red-400 flex items-center gap-1">
                                  <Zap className="w-3 h-3" /> +{(evt.contribution_score * 100).toFixed(0)} Risk Contribution
                                </div>
                              )}
                            </div>
                          </div>
                        );
                      });
                    })()}
                  </div>
                </div>

                {/* Evidence Inspector Column */}
                <div className="w-96 flex-shrink-0 bg-slate-800 rounded-xl border border-slate-700 flex flex-col overflow-hidden shadow-sm">
                  <div className="p-4 border-b border-slate-700 bg-slate-800 flex items-center gap-2">
                     <Code className="w-4 h-4 text-slate-600" />
                     <h2 className="text-slate-300 font-semibold uppercase text-xs tracking-wider">Raw Evidence Inspector</h2>
                  </div>
                  <div className="flex-1 overflow-y-auto p-4 bg-[#0d1117] font-mono text-slate-300 text-xs">
                    {selectedEvent ? (
                      <div>
                        <div className="text-green-600 mb-2">{'// Event Metadata'}</div>
                        <div className="text-blue-600 mb-4 break-words">
                          ID: {selectedEvent.event_id}<br/>
                          Timestamp: {selectedEvent.timestamp}<br/>
                          Type: {selectedEvent.event_type}
                        </div>
                        <div className="text-green-600 mb-2">{'// Raw Payload Details'}</div>
                        <pre className="text-slate-300 whitespace-pre-wrap break-words">
                          {JSON.stringify(selectedEvent.details, null, 2)}
                        </pre>
                      </div>
                    ) : (
                      <div className="text-slate-600 text-center mt-10">Select an event in the chain to view raw logs.</div>
                    )}
                  </div>
                </div>

              </div>
            </>
          ) : (
            <div className="flex-1 flex items-center justify-center text-slate-600 bg-slate-800/50 rounded-xl border border-slate-700">
              Select an active chain to view details.
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default AttackChains;
