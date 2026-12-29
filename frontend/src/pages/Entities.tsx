import { useState, useEffect, useMemo } from 'react';
import api from '../lib/api';
import { Link } from 'react-router-dom';
import { Search, Filter, Database, Share2, ServerOff } from 'lucide-react';

const Entities = () => {
  const [entities, setEntities] = useState<any[]>([]);
  const [search, setSearch] = useState('');
  const [typeFilter, setTypeFilter] = useState('ALL');
  const [riskFilter, setRiskFilter] = useState('ALL');

  useEffect(() => {
    api.get(`/api/v1/entities/`)
      .then(res => setEntities(res.data))
      .catch(err => console.error(err));
  }, []);

  const filteredEntities = useMemo(() => {
    return entities.filter(e => {
      // Search
      if (search && !e.entity_value.toLowerCase().includes(search.toLowerCase()) && !e.id.toLowerCase().includes(search.toLowerCase())) return false;
      // Type
      if (typeFilter !== 'ALL' && e.entity_type !== typeFilter) return false;
      // Risk
      if (riskFilter === 'HIGH' && e.risk_score < 0.75) return false;
      if (riskFilter === 'MEDIUM' && (e.risk_score < 0.5 || e.risk_score >= 0.75)) return false;
      if (riskFilter === 'LOW' && e.risk_score >= 0.5) return false;
      return true;
    });
  }, [entities, search, typeFilter, riskFilter]);

  return (
    <div className="space-y-4 h-[calc(100vh-6rem)] flex flex-col -mx-4 -mt-2">
      <div className="flex px-4 items-center justify-between">
        <h1 className="text-2xl font-bold font-mono text-slate-100 flex items-center gap-2">
          <Database className="w-6 h-6 text-blue-500" />
          Entity Knowledge Graph
        </h1>
      </div>

      <div className="flex-1 flex flex-col px-4 gap-4 overflow-hidden">
        
        {/* Controls Bar */}
        <div className="bg-slate-800 p-4 rounded-xl border border-slate-700 flex flex-wrap gap-4 items-center shadow-sm shrink-0">
          <div className="relative flex-1 min-w-[250px]">
             <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-600" />
             <input 
               type="text" 
               placeholder="Filter by name, IP, Account ID, UUID..." 
               value={search}
               onChange={(e) => setSearch(e.target.value)}
               className="w-full bg-slate-900 border border-slate-700 rounded-lg pl-10 pr-4 py-2 text-sm text-slate-100 focus:outline-none focus:border-blue-500"
             />
          </div>
          
          <div className="flex items-center gap-2 text-sm">
            <Filter className="w-4 h-4 text-slate-600" />
            <select 
              value={typeFilter} 
              onChange={(e) => setTypeFilter(e.target.value)}
              className="bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-slate-100 focus:outline-none focus:border-blue-500 cursor-pointer"
            >
              <option value="ALL">All Types</option>
              <option value="USER">User Identity</option>
              <option value="IP_ADDRESS">IP Address</option>
              <option value="DEVICE">Device</option>
              <option value="ACCOUNT">Bank Account</option>
              <option value="BENEFICIARY">Beneficiary</option>
            </select>

            <select 
              value={riskFilter} 
              onChange={(e) => setRiskFilter(e.target.value)}
              className="bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-slate-100 focus:outline-none focus:border-blue-500 cursor-pointer"
            >
              <option value="ALL">All Risk Levels</option>
              <option value="HIGH">High Risk (0.7+)</option>
              <option value="MEDIUM">Medium Risk (0.3 - 0.7)</option>
              <option value="LOW">Low Risk (&lt; 0.3)</option>
            </select>
          </div>
        </div>

        {/* Table */}
        <div className="flex-1 bg-slate-800 rounded-xl border border-slate-700 flex flex-col overflow-hidden shadow-sm">
          <div className="overflow-auto flex-1">
            <table className="w-full text-left text-sm text-slate-600">
              <thead className="bg-slate-800 text-slate-300 sticky top-0 z-10 shadow-sm border-b border-slate-700">
                <tr>
                  <th className="px-6 py-4 font-semibold uppercase tracking-wider text-xs w-[40%]">Entity Label & ID</th>
                  <th className="px-6 py-4 font-semibold uppercase tracking-wider text-xs">Type</th>
                  <th className="px-6 py-4 font-semibold uppercase tracking-wider text-xs">Risk Score</th>
                  <th className="px-6 py-4 font-semibold uppercase tracking-wider text-xs">Event Volume</th>
                  <th className="px-6 py-4 font-semibold uppercase tracking-wider text-xs text-right">Topology</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-700/50">
                {filteredEntities.length === 0 ? (
                  <tr>
                    <td colSpan={5} className="px-6 py-8 text-center">
                      <div className="flex flex-col items-center justify-center py-16 text-slate-600">
                        <ServerOff className="w-12 h-12 mb-3 text-slate-400" />
                        <p className="text-lg font-medium">No Entities Found</p>
                        <p className="text-sm text-slate-400">The knowledge graph is currently empty or no entities match your filters.</p>
                      </div>
                    </td>
                  </tr>
                ) : (
                  filteredEntities.map((entity) => (
                    <tr key={entity.id} className="hover:bg-gray-700/40 transition-colors">
                      <td className="px-6 py-3">
                         <div className="flex flex-col items-start">
                            <div className="flex items-center gap-1.5">
                              <Database className="w-3.5 h-3.5 text-blue-400" />
                              <span className="font-bold text-slate-100">{entity.entity_value}</span>
                            </div>
                            <div className="flex items-center gap-1 mt-0.5 group">
                              <span className="font-mono text-slate-300 text-[10px] text-slate-600">{entity.id}</span>
                              <button 
                                onClick={() => navigator.clipboard.writeText(entity.id)} 
                                className="opacity-0 group-hover:opacity-100 transition-opacity p-0.5 hover:bg-gray-700 rounded text-slate-600"
                                title="Copy UUID"
                              >
                                <svg xmlns="http://www.w3.org/2000/svg" width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><rect x="9" y="9" width="13" height="13" rx="2" ry="2"></rect><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"></path></svg>
                              </button>
                            </div>
                         </div>
                      </td>
                      <td className="px-6 py-3">
                         <span className="bg-slate-900 border border-slate-700 px-2 py-1 rounded text-[10px] font-bold text-slate-300 uppercase tracking-wider">
                           {entity.entity_type}
                         </span>
                      </td>
                      <td className="px-6 py-3">
                        <span className={`px-2 py-1 rounded text-[10px] font-bold ${
                          entity.risk_score > 0.7 ? 'bg-red-900/40 text-red-800' :
                          entity.risk_score > 0.3 ? 'bg-orange-900/50 text-orange-600' :
                          'bg-green-900/50 text-green-600'
                        }`}>
                          {(entity.risk_score * 100).toFixed(0)} / 100
                        </span>
                      </td>
                      <td className="px-6 py-3 text-xs">
                         {entity.event_count} associated events
                      </td>
                      <td className="px-6 py-3 text-right">
                        <Link 
                          to={`/entities/${entity.id}/graph`} 
                          className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-blue-600/20 text-blue-600 hover:bg-blue-600 hover:text-slate-100 rounded-lg transition-colors font-medium text-xs border border-blue-900"
                        >
                          <Share2 className="w-3.5 h-3.5" />
                          View Graph
                        </Link>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>

      </div>
    </div>
  );
};

export default Entities;
