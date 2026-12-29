import { useState, useEffect } from 'react';
import { useLocation } from 'react-router-dom';
import api from '../lib/api';
import { CheckCircle, XCircle, ShieldAlert, Activity, AlertTriangle, User, Globe, Monitor, DollarSign, Clock, Shield, FileSearch } from 'lucide-react';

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

const Investigations = () => {
  const location = useLocation();
  const [investigations, setInvestigations] = useState<any[]>([]);
  const [selectedInvId, setSelectedInvId] = useState<string | null>(location.state?.selectedInvId || null);
  const [invDetails, setInvDetails] = useState<any>(null);
  const [toast, setToast] = useState<string | null>(null);
  const [showModal, setShowModal] = useState<{type: 'CONFIRMED_FRAUD' | 'FALSE_POSITIVE' | null}>({type: null});
  const [notes, setNotes] = useState('');

  useEffect(() => {
    fetchInvestigations();
  }, []);

  const fetchInvestigations = () => {
    api.get(`/api/v1/investigations/`)
      .then(res => {
        let activeInvs = res.data.filter((v: any, i: number, a: any[]) => a.findIndex((t: any) => t.investigation_id === v.investigation_id) === i);
        setInvestigations(activeInvs);
        if (!selectedInvId && activeInvs.length > 0) {
          setSelectedInvId(activeInvs[0].investigation_id);
        }
      })
      .catch(err => console.error(err));
  };

  useEffect(() => {
    if (selectedInvId) {
      api.get(`/api/v1/investigations/${selectedInvId}`)
        .then(res => setInvDetails(res.data))
        .catch(err => console.error(err));
    }
  }, [selectedInvId]);

  const showToast = (msg: string) => {
    setToast(msg);
    setTimeout(() => setToast(null), 4000);
  };

  const handleDecisionSubmit = async () => {
    if (!selectedInvId || !showModal.type) return;
    
    setInvDetails((prev: any) => ({
      ...prev,
      status: showModal.type === 'CONFIRMED_FRAUD' ? 'CLOSED_FRAUD' : 'CLOSED_LEGITIMATE',
      verdict: showModal.type === 'CONFIRMED_FRAUD' ? 'CONFIRMED_FRAUD' : 'LEGITIMATE',
      verdict_reason: notes || "Analyst decision via UI",
      closed_at: new Date().toISOString()
    }));
    
    setInvestigations((prev: any[]) => prev.map(inv => 
      inv.investigation_id === selectedInvId 
        ? { ...inv, status: showModal.type === 'CONFIRMED_FRAUD' ? 'CLOSED_FRAUD' : 'CLOSED_LEGITIMATE' } 
        : inv
    ));

    showToast(`Verdict recorded successfully (Local state updated)`);
    setShowModal({type: null});

    try {
      const payload = {
        decision: showModal.type === 'CONFIRMED_FRAUD' ? 'CONFIRMED_FRAUD' : 'LEGITIMATE',
        reason: notes || "Analyst decision via UI",
        confidence: 1.0
      };

      await api.post(`/api/v1/investigations/${selectedInvId}/decisions`, payload);
      fetchInvestigations();
    } catch (err) {
      console.error("Backend verdict submission failed, but local state was updated:", err);
    }
  };

  const riskScore = invDetails?.context?.alert?.risk_score || invDetails?.context?.risk_model?.fusion_score || 0;
  const events = invDetails?.context?.attack_chain?.events || [];
  
  return (
    <div className="space-y-4 h-[calc(100vh-6rem)] flex flex-col -mx-4 -mt-2">
      {toast && (
        <div className="fixed top-4 right-4 bg-slate-800 border border-slate-700 text-slate-100 px-6 py-3 rounded shadow-sm z-50 flex items-center space-x-3">
          <CheckCircle className="text-green-600 w-5 h-5" />
          <span>{toast}</span>
        </div>
      )}

      {showModal.type && (
        <div className="fixed inset-0 bg-black/70 flex items-center justify-center z-50">
          <div className="bg-slate-800 border border-slate-700 rounded-xl p-6 max-w-md w-full shadow-sm">
            <h3 className="text-xl font-bold text-slate-100 mb-4">
              {showModal.type === 'CONFIRMED_FRAUD' ? 'Confirm Fraud' : 'Mark as False Positive'}
            </h3>
            <p className="text-slate-600 text-sm mb-4">Please provide a reason or notes for this verdict.</p>
            <textarea 
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              className="w-full bg-slate-900 border border-slate-700 rounded p-3 text-slate-100 focus:outline-none focus:border-blue-500 mb-6 h-32"
              placeholder="e.g. Account Takeover confirmed by device anomaly..."
            />
            <div className="flex justify-end space-x-4">
              <button onClick={() => setShowModal({type: null})} className="px-4 py-2 text-slate-600 hover:text-slate-100">Cancel</button>
              <button 
                onClick={handleDecisionSubmit}
                className={`px-4 py-2 rounded font-medium ${showModal.type === 'CONFIRMED_FRAUD' ? 'bg-red-600 hover:bg-red-700 text-slate-100' : 'bg-green-600 hover:bg-green-700 text-slate-100'}`}
              >
                Submit Verdict
              </button>
            </div>
          </div>
        </div>
      )}

      <div className="flex px-4 items-center justify-between">
        <h1 className="text-2xl font-bold font-mono text-slate-100 flex items-center gap-2">
          <FileSearch className="w-6 h-6 text-blue-500" />
          Investigation Workspace
        </h1>
      </div>
      
      <div className="flex-1 flex gap-4 px-4 overflow-hidden">
        <div className="w-80 flex-shrink-0 bg-slate-800 rounded-xl border border-slate-700 flex flex-col overflow-hidden shadow-sm">
          <div className="p-4 border-b border-slate-700 bg-slate-800">
            <h2 className="text-slate-300 font-semibold uppercase text-xs tracking-wider">Active Cases</h2>
          </div>
          <div className="overflow-y-auto flex-1 p-2 space-y-2">
            {investigations.length === 0 ? (
               <div className="p-4 text-center text-slate-600 text-sm">
                 No active investigations.
               </div>
            ) : (
              investigations.map(inv => (
                <div 
                  key={inv.investigation_id}
                  onClick={() => setSelectedInvId(inv.investigation_id)}
                  className={`p-3 rounded-lg cursor-pointer border transition-colors ${selectedInvId === inv.investigation_id ? 'bg-slate-800 border-blue-500/50 shadow-inner' : 'bg-slate-900/40 border-slate-600 hover:bg-slate-800 hover:border-slate-700'}`}
                >
                  <div className="flex justify-between items-center mb-1">
                    <span className="text-[10px] text-slate-600 font-mono text-slate-300">#{inv.investigation_id.split('-')[0]}</span>
                    <span className={`text-[10px] font-bold px-1.5 py-0.5 rounded ${inv.status === 'CLOSED_FRAUD' ? 'bg-red-900/40 text-red-800 border border-red-700/50' : inv.status === 'CLOSED_LEGITIMATE' ? 'bg-slate-800 text-slate-600 border border-slate-700' : 'bg-blue-100 text-blue-800'}`}>
                      {inv.status.replace('CLOSED_', '')}
                    </span>
                  </div>
                  <div className="text-sm text-slate-100 font-medium leading-tight">{inv.title}</div>
                </div>
              ))
            )}
          </div>
        </div>

        <div className="flex-1 flex flex-col gap-4 overflow-hidden">
          {invDetails ? (
            <>
              <div className="bg-slate-800/90 rounded-xl border border-slate-700 p-5 flex items-center justify-between shadow-sm shrink-0">
                <div>
                  <div className="flex items-center space-x-3 mb-1">
                    <h2 className="text-2xl font-bold font-mono text-slate-100">{invDetails.title}</h2>
                    {invDetails.status?.includes('CLOSED') && (
                      <span className={`px-2 py-1 rounded text-xs font-bold ${invDetails.verdict === 'CONFIRMED_FRAUD' ? 'bg-red-900/40 text-red-800 border border-red-700/50' : 'bg-slate-800 text-slate-600 border border-slate-700'}`}>
                        {invDetails.status?.replace('_', ' ')}
                      </span>
                    )}
                  </div>
                  <div className="flex items-center space-x-4 text-xs text-slate-600 mt-2">
                    <span className="flex items-center gap-1"><Clock className="w-3.5 h-3.5" /> Opened: {new Date(invDetails.opened_at).toLocaleString()}</span>
                    <span className="flex items-center gap-1"><User className="w-3.5 h-3.5" /> Assigned: Analyst-1</span>
                    <div className="flex space-x-2">
                      {invDetails.context?.alert?.domains?.map((domain: string) => (
                        <span key={domain} className={`px-2 py-0.5 rounded text-[10px] font-bold ${domainBadges[domain as keyof typeof domainBadges]}`}>
                          {domain}
                        </span>
                      ))}
                      {(!invDetails.context?.alert?.domains || invDetails.context.alert.domains.length === 0) && (
                         <span className="text-[10px] text-slate-500 italic">No domain data</span>
                      )}
                    </div>
                  </div>
                </div>
                <div className="text-right flex flex-col items-end">
                  <span className="text-[10px] uppercase text-slate-600 font-semibold tracking-wider">Overall Risk Score</span>
                  <div className="flex items-baseline space-x-1">
                    <span className={`text-4xl font-black ${riskScore >= 0.75 ? 'text-red-400' : riskScore >= 0.5 ? 'text-orange-500' : 'text-yellow-500'}`}>
                      {(riskScore * 100).toFixed(0)}
                    </span>
                    <span className="text-slate-600 font-medium">/100</span>
                  </div>
                </div>
              </div>

              <div className="flex-1 grid grid-cols-2 grid-rows-2 gap-4 overflow-hidden min-h-0">
                
                <div className="bg-slate-800 rounded-xl border border-blue-900/50 p-5 flex flex-col overflow-hidden shadow-[0_0_15px_rgba(59,130,246,0.1)] relative">
                  <div className="absolute top-0 left-0 w-full h-1 bg-blue-800"></div>
                  <h3 className="text-sm font-semibold text-blue-600 uppercase tracking-wider mb-4 flex items-center gap-2">
                    <Activity className="w-4 h-4" /> Agentic AI Co-Pilot
                  </h3>
                  <div className="flex-1 overflow-y-auto pr-2 space-y-4">
                    {invDetails.context?.agent_insights?.length > 0 ? (
                      invDetails.context.agent_insights.map((insight: any, idx: number) => (
                        <div key={idx} className="bg-slate-800 rounded-lg p-4 border border-slate-700">
                          <div className="flex items-center gap-2 mb-3">
                            <div className={`w-2 h-2 rounded-full ${insight.agent_type === 'CYBER_TRACER' ? 'bg-blue-500' : 'bg-orange-500'} animate-pulse`}></div>
                            <span className="text-xs font-bold text-slate-300 tracking-wider uppercase">
                              {insight.agent_type.replace('_', ' ')}
                            </span>
                          </div>
                          
                          <div className="prose  prose-sm max-w-none text-slate-300">
                            {insight.content.split('\n').map((line: string, i: number) => {
                              if (line.startsWith('###')) return <h4 key={i} className="text-slate-100 font-bold mt-3 mb-1">{line.replace('### ', '')}</h4>;
                              if (line.startsWith('- ')) return <li key={i} className="ml-4 mt-1 list-disc" dangerouslySetInnerHTML={{__html: line.replace('- ', '').replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>').replace(/`(.*?)`/g, '<code class="bg-slate-800 px-1 rounded text-blue-600">$1</code>')}}></li>;
                              return <p key={i} className="mb-2" dangerouslySetInnerHTML={{__html: line.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>').replace(/`(.*?)`/g, '<code class="bg-slate-800 px-1 rounded text-blue-600">$1</code>')}}></p>;
                            })}
                          </div>
                        </div>
                      ))
                    ) : (
                      <div className="flex flex-col items-center justify-center h-full text-center p-6">
                         <div className="w-12 h-12 rounded-full border-2 border-dashed border-slate-700 flex items-center justify-center animate-spin-slow mb-4">
                           <Activity className="w-6 h-6 text-slate-600" />
                         </div>
                         <div className="text-sm font-medium text-slate-600">Dispatching Trace Agents...</div>
                         <div className="text-xs text-slate-600 mt-2">The AI Co-Pilot is querying local evidence.</div>
                      </div>
                    )}
                  </div>
                </div>

                <div className="bg-slate-800 rounded-xl border border-slate-700 p-5 flex flex-col shadow-sm">
                  <h3 className="text-sm font-semibold text-slate-300 uppercase tracking-wider mb-4 flex items-center gap-2"><Globe className="w-4 h-4" /> Investigation Timeline</h3>
                  <div className="flex-1 overflow-y-auto pr-2 space-y-4 relative">
                     <div className="absolute top-0 bottom-0 left-[23px] w-px bg-gray-700 z-0"></div>
                     
                     {events.length > 0 ? (
                        events.map((evt: any, idx: number) => (
                          <div key={idx} className="relative z-10 flex gap-4">
                             <div className={`w-12 h-12 rounded-full border-2 border-slate-600 flex items-center justify-center shrink-0 shadow-sm ${
                                getDomain(evt.event_type) === 'CYBER' ? 'bg-blue-100 text-blue-600' :
                                getDomain(evt.event_type) === 'IDENTITY' ? 'bg-purple-100 text-purple-600' :
                                'bg-orange-100 text-orange-600'
                             }`}>
                                {getDomain(evt.event_type) === 'CYBER' ? <Monitor className="w-5 h-5"/> : getDomain(evt.event_type) === 'IDENTITY' ? <User className="w-5 h-5"/> : <DollarSign className="w-5 h-5"/>}
                             </div>
                             <div className="flex-1 bg-slate-900/60 rounded-lg p-3 border border-slate-700">
                               <div className="flex justify-between items-start mb-2">
                                  <div className="text-xs font-bold text-slate-100">{evt.event_type}</div>
                                  <div className="text-[10px] text-slate-600 font-mono text-slate-300">{evt.timestamp ? new Date(evt.timestamp).toLocaleTimeString() : 'N/A'}</div>
                               </div>
                               <div className="text-xs text-slate-600 font-mono text-slate-300 break-all">
                                  {JSON.stringify(evt.details)}
                               </div>
                             </div>
                          </div>
                        ))
                     ) : (
                        <div className="text-slate-600 text-sm italic py-4">No events in attack chain.</div>
                     )}
                  </div>
                </div>

                <div className="bg-slate-800 rounded-xl border border-slate-700 p-5 flex flex-col shadow-sm">
                  <h3 className="text-sm font-semibold text-slate-300 uppercase tracking-wider mb-4 flex items-center gap-2"><AlertTriangle className="w-4 h-4" /> Fusion ML Explainability</h3>
                  
                  <div className="mb-4 bg-slate-900 p-3 rounded-lg border border-slate-700">
                     <div className="flex justify-between items-center text-xs mb-1">
                        <span className="text-slate-600">Model:</span>
                        <span className="text-blue-600 font-mono text-slate-300">LightGBM (fusion_v1)</span>
                     </div>
                     <div className="flex justify-between items-center text-xs">
                        <span className="text-slate-600">Risk Score:</span>
                        <span className="text-red-400 font-bold font-mono text-slate-300">
                           {invDetails.context?.risk_model?.fusion_score ? (invDetails.context.risk_model.fusion_score * 100).toFixed(0) : 'N/A'}/100
                        </span>
                     </div>
                  </div>

                  <div className="text-xs text-slate-600 font-bold uppercase mb-2">Top Contributors (SHAP)</div>
                  <div className="flex-1 space-y-2 overflow-y-auto pr-2">
                     {invDetails.context?.risk_model?.contributors ? (
                        invDetails.context.risk_model.contributors.map((contrib: any, idx: number) => (
                          <div key={idx} className="flex justify-between items-center p-2 bg-slate-900/40 rounded border border-slate-700/30">
                            <span className="text-xs font-mono text-slate-300 text-slate-300 truncate max-w-[150px]" title={contrib.signal_name || contrib.feature}>
                               {contrib.signal_name || contrib.feature}
                            </span>
                            <div className="flex items-center gap-2">
                               {contrib.value && <span className="text-[10px] text-slate-600 bg-slate-800 px-1 rounded">{contrib.value}</span>}
                               <span className="text-red-400 font-bold text-xs">
                                 {contrib.contribution > 0 ? '+' : ''}{contrib.contribution.toFixed(3)}
                               </span>
                            </div>
                          </div>
                        ))
                     ) : (
                        <div className="text-slate-600 text-xs italic">No ML explainability data available for this incident.</div>
                     )}
                  </div>
                </div>

                <div className="bg-slate-800 rounded-xl border border-slate-700 p-5 flex flex-col shadow-sm">
                  <h3 className="text-sm font-semibold text-slate-300 uppercase tracking-wider mb-4 flex items-center gap-2"><CheckCircle className="w-4 h-4" /> Verdict & Action</h3>
                  <div className="flex-1 flex flex-col">
                    
                    {!invDetails.status?.includes('CLOSED') ? (
                      <>
                        <div className="mb-4">
                           <label className="text-xs text-slate-600 uppercase tracking-wider mb-2 block">Case Notes</label>
                           <textarea 
                             className="w-full bg-slate-800 border border-slate-700 rounded-lg p-3 text-sm text-slate-100 focus:border-blue-500 focus:outline-none h-24 resize-none"
                             placeholder="Document findings and evidence links here..."
                           ></textarea>
                        </div>
                        <div className="flex gap-3 mt-auto">
                          <button 
                            onClick={() => setShowModal({type: 'CONFIRMED_FRAUD'})}
                            className="flex-1 bg-red-600/90 hover:bg-red-900/300 text-slate-100 py-2.5 rounded-lg font-medium transition-colors shadow-sm shadow-smed-900/20 flex justify-center items-center gap-2"
                          >
                            <AlertTriangle className="w-4 h-4" /> Confirm Fraud
                          </button>
                          <button 
                            onClick={() => setShowModal({type: 'FALSE_POSITIVE'})}
                            className="flex-1 bg-gray-700 hover:bg-gray-600 text-slate-100 py-2.5 rounded-lg font-medium transition-colors flex justify-center items-center gap-2"
                          >
                            <XCircle className="w-4 h-4" /> False Positive
                          </button>
                        </div>
                      </>
                    ) : (
                      <div className="flex-1 flex items-center justify-center bg-slate-900 rounded-lg border border-slate-700">
                        <div className="text-center">
                          <div className={`inline-flex items-center justify-center w-12 h-12 rounded-full mb-3 ${invDetails.verdict === 'CONFIRMED_FRAUD' ? 'bg-red-900/40 text-red-400' : 'bg-slate-800 text-slate-600 border border-slate-700'}`}>
                            {invDetails.verdict === 'CONFIRMED_FRAUD' ? <AlertTriangle className="w-6 h-6" /> : <CheckCircle className="w-6 h-6" />}
                          </div>
                          <h4 className="text-lg font-bold font-mono text-slate-100 mb-1">Case Closed</h4>
                          <p className="text-slate-600 text-sm">Verdict: {invDetails.verdict?.replace('_', ' ') || 'Unknown'}</p>
                          <p className="text-slate-600 text-xs mt-2">Resolved by Analyst at {invDetails.closed_at ? new Date(invDetails.closed_at).toLocaleTimeString() : 'Unknown Time'}</p>
                          {invDetails.verdict_reason && (
                             <p className="text-slate-300 text-sm mt-4 italic bg-slate-800 p-2 rounded">"{invDetails.verdict_reason}"</p>
                          )}
                        </div>
                      </div>
                    )}
                  </div>
                </div>

              </div>
            </>
          ) : (
            <div className="flex-1 flex items-center justify-center text-slate-600 bg-slate-800/50 rounded-xl border border-slate-700">
              Select an active case to begin investigation.
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default Investigations;
