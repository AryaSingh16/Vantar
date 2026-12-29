import { useState, useEffect } from 'react';

export type Signal = {
  id: string;
  domain: 'CYBER' | 'FINANCIAL' | 'IDENTITY';
  message: string;
  timestamp: Date;
  severity: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
};

export function useLiveSignalStream() {
  const [signals, setSignals] = useState<Signal[]>([]);
  const [eventCount, setEventCount] = useState(0);
  const [sparklineData, setSparklineData] = useState(
    Array.from({ length: 40 }).map((_, i) => ({ time: i, riskVelocity: 0, cyberCount: 0, finCount: 0, incidentName: "" }))
  );
  const [isLive, setIsLive] = useState(false);

  useEffect(() => {
    const sse = new EventSource('/api/v1/stream/');
    
    sse.onopen = () => {
      setIsLive(true);
    };

    sse.onerror = () => {
      setIsLive(false);
    };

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

        setSignals(prev => [newSignal, ...prev].slice(0, 50));
        setEventCount(prev => prev + 1);

        setSparklineData(prev => {
          const last = prev[prev.length - 1];
          let nextVelocity = last.riskVelocity * 0.8;
          if (newSignal.domain === 'CYBER') nextVelocity += 15;
          if (newSignal.domain === 'FINANCIAL') nextVelocity += 25;
          nextVelocity = Math.min(100, Math.max(0, nextVelocity));
          
          return [...prev.slice(1), {
            time: last.time + 1,
            riskVelocity: nextVelocity,
            cyberCount: newSignal.domain === 'CYBER' ? 1 : 0,
            finCount: newSignal.domain === 'FINANCIAL' ? 1 : 0,
            incidentName: newSignal.message
          }];
        });
      } catch (err) {
        console.error('Error parsing SSE event', err);
      }
    };

    return () => {
      sse.close();
    };
  }, []);

  return { signals, eventCount, sparklineData, isLive };
}
