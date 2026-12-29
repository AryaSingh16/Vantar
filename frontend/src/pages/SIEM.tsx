import { useState, useEffect } from 'react';
import { ShieldAlert, Lock, Activity, Shield } from 'lucide-react';
import { useLiveSignalStream } from '../context/LiveStreamContext';

const SIEM = () => {
  const { signals, isLive } = useLiveSignalStream();
  const [logs, setLogs] = useState<any[]>([]);
  const [stats, setStats] = useState({ waf_blocks: 0, rbac_denials: 0, auth_failures: 0 });

  useEffect(() => {
    import('../lib/api').then(({ default: api }) => {
      api.get('/api/v1/events/stats')
        .then(res => setStats(res.data))
        .catch(err => console.error(err));
    });

    // Filter signals to show only security events (Auth Failures, WAF, RBAC)
    // Or just show cyber/identity
    const secLogs = signals.filter(s => 
      s.domain === 'CYBER' || 
      s.domain === 'IDENTITY' || 
      s.message.includes('WAF') || 
      s.message.includes('Auth') || 
      s.message.includes('Denied')
    ).slice(0, 100);
    setLogs(secLogs);
  }, [signals]);

  return (
    <div className="space-y-4 h-[calc(100vh-6rem)] flex flex-col -mx-4 -mt-2">
      <div className="flex px-4 items-center justify-between border-b border-slate-700 pb-4">
        <h1 className="text-2xl font-bold font-mono text-slate-100 flex items-center gap-2">
          <Shield className="w-6 h-6 text-slate-200" />
          SIEM & Audit Logs
        </h1>
        <div className={`flex items-center gap-1 px-3 py-1 rounded-md text-xs font-bold border ${isLive ? 'bg-green-50 text-green-700 border-green-200' : 'bg-red-900/30 text-red-700 border-red-800'}`}>
          <span className={`w-2 h-2 rounded-full ${isLive ? 'bg-green-500 animate-pulse' : 'bg-red-900/300'}`}></span>
          {isLive ? 'STREAMING ACTIVE' : 'CONNECTION LOST'}
        </div>
      </div>

      <div className="px-4 flex-1 flex flex-col gap-4 overflow-hidden">
        <div className="grid grid-cols-3 gap-4 shrink-0">
           <div className="bg-slate-800 p-4 rounded-xl border border-slate-700 shadow-sm flex items-center gap-4">
             <div className="w-10 h-10 rounded-lg bg-red-900/40 flex items-center justify-center text-red-400"><ShieldAlert className="w-5 h-5" /></div>
             <div><div className="text-xs text-slate-500 uppercase font-bold">WAF Blocks (24h)</div><div className="text-2xl font-black text-slate-100">{stats.waf_blocks}</div></div>
           </div>
           <div className="bg-slate-800 p-4 rounded-xl border border-slate-700 shadow-sm flex items-center gap-4">
             <div className="w-10 h-10 rounded-lg bg-orange-100 flex items-center justify-center text-orange-600"><Lock className="w-5 h-5" /></div>
             <div><div className="text-xs text-slate-500 uppercase font-bold">RBAC Denials (24h)</div><div className="text-2xl font-black text-slate-100">{stats.rbac_denials}</div></div>
           </div>
           <div className="bg-slate-800 p-4 rounded-xl border border-slate-700 shadow-sm flex items-center gap-4">
             <div className="w-10 h-10 rounded-lg bg-blue-100 flex items-center justify-center text-blue-600"><Activity className="w-5 h-5" /></div>
             <div><div className="text-xs text-slate-500 uppercase font-bold">Failed Logins (24h)</div><div className="text-2xl font-black text-slate-100">{stats.auth_failures}</div></div>
           </div>
        </div>

        <div className="flex-1 bg-slate-800 rounded-xl border border-slate-700 flex flex-col shadow-sm overflow-hidden">
           <div className="p-4 border-b border-slate-700 bg-slate-900">
             <h3 className="text-sm font-semibold text-slate-300 uppercase tracking-wider">Live Security Event Stream</h3>
           </div>
           <div className="flex-1 overflow-y-auto p-4 space-y-2 font-mono text-slate-300 text-xs">
             {logs.length > 0 ? logs.map((log) => (
                <div key={log.id} className="animate-[slideInDown_0.3s_ease-out] flex items-center gap-4 p-3 bg-slate-900 rounded border border-slate-700">
                  <div className="text-slate-600 shrink-0 w-24">{log.timestamp.toLocaleTimeString()}</div>
                  <div className={`px-2 py-1 rounded text-[10px] font-bold shrink-0 w-24 text-center ${log.domain === 'CYBER' ? 'bg-blue-100 text-blue-800' : 'bg-purple-100 text-purple-800'}`}>
                    {log.domain}
                  </div>
                  <div className="text-slate-300 flex-1 truncate">{log.message}</div>
                </div>
             )) : (
                <div className="text-slate-500 text-center py-10">Waiting for security events...</div>
             )}
           </div>
        </div>
      </div>
    </div>
  );
};

export default SIEM;
