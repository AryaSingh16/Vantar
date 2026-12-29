const Settings = () => {
  return (
    <div className="space-y-6">
      <h1 className="text-3xl font-bold font-mono text-slate-100">Settings</h1>
      <div className="bg-slate-800 p-8 rounded-xl border border-slate-700">
        <h2 className="text-xl text-slate-300 font-semibold mb-6">System Configuration</h2>
        
        <div className="space-y-4 max-w-xl">
          <div>
            <label className="block text-sm font-medium text-slate-600 mb-1" htmlFor="temp-window">Temporal Window (Minutes)</label>
            <input id="temp-window" type="number" min="1" max="1440" title="Time window for correlating events (1-1440 mins)" defaultValue={120} className="w-full bg-slate-900 border border-slate-700 rounded-lg px-4 py-2 text-slate-100 focus:outline-none focus:border-blue-500" />
          </div>
          
          <div>
            <label className="block text-sm font-medium text-slate-600 mb-1" htmlFor="risk-threshold">Risk Threshold for Chain Creation</label>
            <input id="risk-threshold" type="number" step="0.1" min="0.0" max="1.0" title="Minimum fusion score to create an alert (0.0 to 1.0)" defaultValue={0.5} className="w-full bg-slate-900 border border-slate-700 rounded-lg px-4 py-2 text-slate-100 focus:outline-none focus:border-blue-500" />
          </div>
          
          <div className="pt-4 border-t border-slate-700">
            <h3 className="text-lg font-medium text-slate-300 mb-4">ML Model Settings</h3>
            <div className="flex items-center space-x-3">
              <input type="checkbox" id="auto-retrain" title="Auto-retrain ML models on feedback" className="w-4 h-4 bg-slate-900 border-slate-700 rounded" defaultChecked />
              <label htmlFor="auto-retrain" className="text-slate-600">Enable automatic retraining on Analyst Feedback</label>
            </div>
          </div>
          
          <div className="pt-6">
            <button className="bg-blue-600 hover:bg-blue-700 text-slate-100 font-medium py-2 px-6 rounded-lg transition-colors">
              Save Configuration
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

export default Settings;
