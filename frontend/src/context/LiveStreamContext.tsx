import React, { createContext, useContext, useState, useEffect } from 'react';
import { useAuth } from './AuthContext';

export type Signal = {
  id: string;
  domain: 'CYBER' | 'FINANCIAL' | 'IDENTITY';
  message: string;
  timestamp: Date;
  severity: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
};

interface LiveStreamContextType {
  signals: Signal[];
  eventCount: number;
  sparklineData: any[];
  isLive: boolean;
}

const LiveStreamContext = createContext<LiveStreamContextType | null>(null);

export const LiveStreamProvider = ({ children }: { children: React.ReactNode }) => {
  const { isAuthenticated } = useAuth();
  const [signals, setSignals] = useState<Signal[]>([]);
  const [eventCount, setEventCount] = useState(0);
  const [sparklineData, setSparklineData] = useState(
    Array.from({ length: 40 }).map((_, i) => ({ time: i, rawWeight: 0, riskVelocity: 0, cyberCount: 0, finCount: 0, incidentName: "" }))
  );
  const [isLive, setIsLive] = useState(false);

  useEffect(() => {
    // Only connect if the user is logged in
    if (!isAuthenticated) return;

    const sse = new EventSource('/api/v1/stream/');
    
    sse.onopen = () => setIsLive(true);
    sse.onerror = () => setIsLive(false);

    sse.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        
        const newSignal: Signal = {
          id: data.id || crypto.randomUUID(),
          domain: data.domain || 'CYBER',
          message: data.message || 'Live Event',
          timestamp: new Date(data.timestamp || Date.now()),
          severity: data.severity || 'MEDIUM',
        };

        setSignals(prev => {
          const next = [newSignal, ...prev];
          const cyber = next.filter(s => s.domain === 'CYBER').slice(0, 150);
          const fin = next.filter(s => s.domain === 'FINANCIAL').slice(0, 150);
          const ident = next.filter(s => s.domain === 'IDENTITY').slice(0, 150);
          const other = next.filter(s => !['CYBER', 'FINANCIAL', 'IDENTITY'].includes(s.domain)).slice(0, 150);
          return [...cyber, ...fin, ...ident, ...other].sort((a, b) => b.timestamp.getTime() - a.timestamp.getTime());
        });
        setEventCount(prev => prev + 1);

        setSparklineData(prev => {
          const last = prev[prev.length - 1];
          let currentWeight = 0;
          if (newSignal.domain === 'CYBER') currentWeight += 15;
          if (newSignal.domain === 'FINANCIAL') currentWeight += 10;
          if (newSignal.severity === 'CRITICAL') currentWeight += 40;
          if (newSignal.severity === 'HIGH') currentWeight += 20;
          
          const newPoint = {
            time: last.time + 1,
            rawWeight: currentWeight,
            riskVelocity: data.fusion_velocity !== undefined ? data.fusion_velocity : 0,
            cyberCount: newSignal.domain === 'CYBER' ? 1 : 0,
            finCount: newSignal.domain === 'FINANCIAL' ? 1 : 0,
            incidentName: newSignal.message
          };
          
          const nextData = [...prev.slice(1), newPoint];
          
          // Apply a gentle moving average ONLY if we fall back to rawWeight calculation
          if (data.fusion_velocity === undefined) {
             const recentPoints = nextData.slice(-5);
             const avgWeight = recentPoints.reduce((sum, p) => sum + (p.rawWeight || 0), 0) / recentPoints.length;
             newPoint.riskVelocity = Math.min(100, Math.max(0, avgWeight));
          }
          
          return nextData;
        });
      } catch (err) {
        console.error('Error parsing SSE event', err);
      }
    };

    return () => {
      sse.close();
      setIsLive(false);
    };
  }, [isAuthenticated]);

  return (
    <LiveStreamContext.Provider value={{ signals, eventCount, sparklineData, isLive }}>
      {children}
    </LiveStreamContext.Provider>
  );
};

export const useLiveSignalStream = () => {
  const context = useContext(LiveStreamContext);
  if (!context) {
    throw new Error('useLiveSignalStream must be used within a LiveStreamProvider');
  }
  return context;
};
