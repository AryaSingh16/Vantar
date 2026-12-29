import { useState, useEffect, useRef, useCallback } from 'react';
import { useParams, Link } from 'react-router-dom';
import api from '../lib/api';
import ForceGraph2D from 'react-force-graph-2d';
import { Globe, User, Monitor, Hash, FileCode2, Code, Zap } from 'lucide-react';

const EntityGraph = () => {
  const { id } = useParams();
  const [graphData, setGraphData] = useState({ nodes: [], links: [] });
  const [dimensions, setDimensions] = useState({ width: 800, height: 600 });
  const containerRef = useRef<HTMLDivElement>(null);
  
  const [selectedNode, setSelectedNode] = useState<any>(null);
  const [selectedLink, setSelectedLink] = useState<any>(null);

  useEffect(() => {
    if (containerRef.current) {
      setDimensions({
        width: containerRef.current.clientWidth,
        height: containerRef.current.clientHeight || 600
      });
    }

    api.get(`/api/v1/entities/${id}/graph`)
      .then(res => setGraphData(res.data))
      .catch(err => console.error(err));
      
    const handleResize = () => {
      if (containerRef.current) {
        setDimensions({
          width: containerRef.current.clientWidth,
          height: containerRef.current.clientHeight || 600
        });
      }
    };
    window.addEventListener('resize', handleResize);
    return () => window.removeEventListener('resize', handleResize);
  }, [id]);

  const handleNodeClick = useCallback((node: any) => {
    setSelectedLink(null);
    setSelectedNode(node);
  }, []);

  const handleLinkClick = useCallback((link: any) => {
    setSelectedNode(null);
    setSelectedLink(link);
  }, []);

  const getNodeColor = (node: any) => {
    if (node.type === 'USER') return '#a855f7';
    if (node.type === 'IP_ADDRESS') return '#3b82f6';
    if (node.type === 'DEVICE') return '#ec4899';
    if (node.type === 'ACCOUNT' || node.type === 'BENEFICIARY') return '#f97316';
    return '#10b981';
  };

  const drawNode = (node: any, ctx: any, globalScale: any) => {
    const rawLabel = `${node.type}: ${node.label || node.id}`;
    // Truncate if they look long
    const label = rawLabel.length > 25 ? `${rawLabel.substring(0, 22)}...` : rawLabel;
    
    const fontSize = 12 / globalScale;
    const size = 6;
    
    // Draw circle
    ctx.beginPath();
    ctx.arc(node.x, node.y, size, 0, 2 * Math.PI, false);
    ctx.fillStyle = getNodeColor(node);
    ctx.fill();
    
    // Draw Stroke if high risk
    if (node.risk_score > 0.7) {
       ctx.lineWidth = 2 / globalScale;
       ctx.strokeStyle = '#ef4444';
       ctx.stroke();
       
       // Pulse effect hack (static ring for now)
       ctx.beginPath();
       ctx.arc(node.x, node.y, size + 4, 0, 2 * Math.PI, false);
       ctx.strokeStyle = 'rgba(239, 68, 68, 0.3)';
       ctx.lineWidth = 1 / globalScale;
       ctx.stroke();
    } else {
       ctx.lineWidth = 1 / globalScale;
       ctx.strokeStyle = '#ffffff';
       ctx.stroke();
    }

    // Draw Label
    if (globalScale > 1.5) {
        ctx.font = `${fontSize}px Sans-Serif`;
        ctx.textAlign = 'center';
        ctx.textBaseline = 'top';
        ctx.fillStyle = 'rgba(255, 255, 255, 0.9)';
        ctx.fillText(label, node.x, node.y + size + 2);
    }
  };

  const getLinkColor = (link: any) => {
    if (['SUSPICIOUS_AUTH', 'UNUSUAL_TRANSFER', 'KNOWN_BAD_IP'].includes(link.relationship_type)) {
       return 'rgba(239, 68, 68, 0.8)'; // Red
    }
    return 'rgba(156, 163, 175, 0.6)'; // Lighter Gray for visibility
  };

  return (
    <div className="space-y-4 h-[calc(100vh-6rem)] flex flex-col -mx-4 -mt-2">
      <div className="flex px-4 items-center justify-between">
        <h1 className="text-2xl font-bold font-mono text-slate-100 flex items-center gap-2">
          <Globe className="w-6 h-6 text-blue-500" />
          Risk-Aware Topology
        </h1>
        <Link to="/entities" className="bg-slate-800 border border-slate-700 text-sm px-4 py-2 rounded-lg text-slate-300 hover:text-slate-100 transition-colors">
          &larr; Back to Entities
        </Link>
      </div>
      
      <div className="flex-1 flex gap-4 px-4 overflow-hidden">
        
        {/* Graph Canvas */}
        <div className="flex-1 bg-slate-800 rounded-xl border border-slate-700 flex flex-col overflow-hidden shadow-sm relative" ref={containerRef}>
          {/* Overlay Legend */}
          <div className="absolute top-4 left-4 bg-slate-900/90 border border-slate-700 p-3 rounded-lg z-10 flex flex-col gap-2">
             <div className="text-[10px] font-bold text-slate-600 uppercase mb-1">Entity Legend</div>
             <div className="flex items-center gap-2 text-xs text-slate-300"><span className="w-3 h-3 rounded-full bg-blue-500"></span> IP Address</div>
             <div className="flex items-center gap-2 text-xs text-slate-300"><span className="w-3 h-3 rounded-full bg-purple-500"></span> User Identity</div>
             <div className="flex items-center gap-2 text-xs text-slate-300"><span className="w-3 h-3 rounded-full bg-pink-500"></span> Device</div>
             <div className="flex items-center gap-2 text-xs text-slate-300"><span className="w-3 h-3 rounded-full bg-orange-500"></span> Account / Ben</div>
          </div>

          {graphData.nodes.length === 0 ? (
            <div className="text-center text-slate-600 py-8 m-auto">No graph edges found or loading...</div>
          ) : (
            <ForceGraph2D
              // ref={(fg) => ... } removed to fix TS typings
              width={dimensions.width}
              height={dimensions.height}
              graphData={graphData}
              dagMode="td"
              dagLevelDistance={120}
              warmupTicks={100}
              cooldownTicks={0}
              d3AlphaDecay={0.08}
              nodeCanvasObject={drawNode}
              nodeRelSize={6}
              linkColor={getLinkColor}
              linkWidth={(link: any) => selectedLink === link ? 4 : (['SUSPICIOUS_AUTH', 'UNUSUAL_TRANSFER'].includes(link.relationship_type) ? 3 : 2)}
              linkLineDash={(link: any) => ['SUSPICIOUS_AUTH', 'UNUSUAL_TRANSFER'].includes(link.relationship_type) ? [4, 4] : []}
              linkDirectionalArrowLength={6}
              linkDirectionalArrowRelPos={1}
              linkCanvasObjectMode={() => 'after'}
              linkCanvasObject={(link: any, ctx: any, globalScale: any) => {
                 if (globalScale > 1.5 && selectedLink === link) {
                   const MAX_FONT_SIZE = 4;
                   const start = link.source;
                   const end = link.target;
                   if (!start || !end || typeof start.x !== 'number' || typeof end.x !== 'number') return;
                   
                   const textPos = {
                     x: start.x + (end.x - start.x) / 2,
                     y: start.y + (end.y - start.y) / 2
                   };
                   const relLink = { x: end.x - start.x, y: end.y - start.y };
                   
                   let textAngle = Math.atan2(relLink.y, relLink.x);
                   if (textAngle > Math.PI / 2) textAngle = -(Math.PI - textAngle);
                   if (textAngle < -Math.PI / 2) textAngle = -(-Math.PI - textAngle);
                   
                   let label = link.relationship_type.replace(/_/g, ' ');
                   if (label.includes('OWNS')) label = 'OWNS';
                   if (label.includes('TRANSACTED') || label.includes('TRANSFER')) label = 'TRANSFERRED_TO';
                   if (label.includes('CONNECTED')) label = 'CONNECTED_TO';
                   
                   ctx.font = `${MAX_FONT_SIZE}px Sans-Serif`;
                   const textWidth = ctx.measureText(label).width;
                   const bckgDimensions = [textWidth, MAX_FONT_SIZE].map(n => n + MAX_FONT_SIZE * 0.2); // some padding
                   
                   ctx.save();
                   ctx.translate(textPos.x, textPos.y);
                   ctx.rotate(textAngle);
                   ctx.fillStyle = 'rgba(15, 23, 42, 0.9)';
                   ctx.fillRect(- bckgDimensions[0] / 2, - bckgDimensions[1] / 2, bckgDimensions[0], bckgDimensions[1]);
                   ctx.textAlign = 'center';
                   ctx.textBaseline = 'middle';
                   ctx.fillStyle = '#f8fafc';
                   ctx.fillText(label, 0, 0);
                   ctx.restore();
                 }
              }}
              onNodeClick={handleNodeClick}
              onLinkClick={handleLinkClick}
              onBackgroundClick={() => { setSelectedNode(null); setSelectedLink(null); }}
              backgroundColor="#0f172a" // slate-900
              d3VelocityDecay={0.3}
            />
          )}
        </div>

        {/* Right Inspector Panel */}
        <div className="w-80 flex-shrink-0 bg-slate-800 rounded-xl border border-slate-700 flex flex-col overflow-hidden shadow-sm">
          <div className="p-4 border-b border-slate-700 bg-slate-800 flex items-center gap-2">
             <Zap className="w-4 h-4 text-yellow-500" />
             <h2 className="text-slate-300 font-semibold uppercase text-xs tracking-wider">Topology Inspector</h2>
          </div>
          <div className="flex-1 overflow-y-auto p-4">
             {selectedNode && (
               <div className="animate-in fade-in duration-200">
                  <div className="mb-4">
                    <span className={`inline-block px-2 py-1 rounded text-[10px] font-bold bg-slate-900 border mb-2 ${selectedNode.type === 'USER' ? 'text-purple-600 border-purple-500/50' : selectedNode.type === 'IP_ADDRESS' ? 'text-blue-600 border-blue-500/50' : 'text-orange-600 border-orange-500/50'}`}>
                       {selectedNode.type}
                    </span>
                    <h3 className="text-xl font-bold text-slate-100 break-words">{selectedNode.label || selectedNode.id}</h3>
                  </div>
                  <div className="space-y-4">
                    <div className="bg-slate-900/60 p-3 rounded-lg border border-slate-700">
                       <div className="text-[10px] text-slate-600 uppercase font-semibold mb-1">Entity Risk Score</div>
                       <div className={`text-2xl font-black ${selectedNode.risk_score > 0.7 ? 'text-red-400' : 'text-green-500'}`}>
                         {(selectedNode.risk_score * 100).toFixed(0)}
                       </div>
                    </div>
                    <div className="bg-slate-900/60 p-3 rounded-lg border border-slate-700">
                       <div className="text-[10px] text-slate-600 uppercase font-semibold mb-1">Internal UUID</div>
                       <div className="font-mono text-slate-300 text-xs text-slate-600 break-all">{selectedNode.id}</div>
                    </div>
                  </div>
               </div>
             )}

             {selectedLink && (
                <div className="animate-in fade-in duration-200">
                  <div className="mb-4 text-center">
                    <span className={`inline-block px-3 py-1.5 rounded text-xs font-bold bg-slate-900 border ${['SUSPICIOUS_AUTH', 'UNUSUAL_TRANSFER'].includes(selectedLink.relationship_type) ? 'text-red-400 border-red-500/50' : 'text-slate-300 border-slate-700'}`}>
                       {selectedLink.relationship_type.replace(/_/g, ' ')}
                    </span>
                  </div>
                  <div className="space-y-2">
                    <div className="bg-slate-900/60 p-3 rounded-lg border border-slate-700 text-center">
                       <div className="text-[10px] text-slate-600 uppercase font-semibold mb-1">Source Node</div>
                       <div className="font-mono text-slate-300 text-xs text-blue-600 truncate">{selectedLink.source.label || selectedLink.source.id || selectedLink.source}</div>
                    </div>
                    <div className="flex justify-center text-slate-600">
                       &darr;
                    </div>
                    <div className="bg-slate-900/60 p-3 rounded-lg border border-slate-700 text-center">
                       <div className="text-[10px] text-slate-600 uppercase font-semibold mb-1">Target Node</div>
                       <div className="font-mono text-slate-300 text-xs text-orange-600 truncate">{selectedLink.target.label || selectedLink.target.id || selectedLink.target}</div>
                    </div>
                    
                    <div className="mt-6 bg-red-900/20 p-3 rounded-lg border border-red-900/30">
                       <div className="text-[10px] text-red-400 uppercase font-semibold mb-1">Connection Strength / Risk</div>
                       <div className="text-lg font-bold font-mono text-red-300">{(selectedLink.strength * 100).toFixed(0)}</div>
                    </div>
                  </div>
                </div>
             )}

             {!selectedNode && !selectedLink && (
               <div className="text-slate-600 text-sm text-center mt-10">
                 Click any node or edge in the graph to inspect its properties.
               </div>
             )}
          </div>
        </div>

      </div>
    </div>
  );
};

export default EntityGraph;
