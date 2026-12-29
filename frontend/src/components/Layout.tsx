import { Outlet, Link, useLocation, useNavigate } from 'react-router-dom';
import { Shield, LayoutDashboard, Bell, FileSearch, Network, Link2, Settings as SettingsIcon, LogOut, UserCircle } from 'lucide-react';

import { useAuth } from '../context/AuthContext';

const Layout = () => {
  const location = useLocation();
  const navigate = useNavigate();
  const { logout } = useAuth();
  
  const navItems = [
    { name: 'Dashboard', path: '/dashboard', icon: LayoutDashboard },
    { name: 'Alerts', path: '/alerts', icon: Bell },
    { name: 'Investigations', path: '/investigations', icon: FileSearch },
    { name: 'Entities', path: '/entities', icon: Network },
    { name: 'Attack Chains', path: '/attack-chains', icon: Link2 },
    { name: 'SIEM & Audit', path: '/siem', icon: Shield },
    { name: 'Settings', path: '/settings', icon: SettingsIcon },
  ];

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <div className="flex h-screen bg-slate-900 text-slate-100 font-sans">
      {/* Sidebar */}
      <aside className="w-64 bg-slate-800 border-r border-slate-700 flex flex-col shadow-sm z-10">
        <div className="p-4 flex items-center space-x-3 border-b border-slate-700">
          <Shield className="w-8 h-8 text-slate-200" />
          <span className="text-xl font-bold tracking-tight text-slate-100">VANTAR</span>
        </div>
        <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
          {navItems.map((item) => {
            const Icon = item.icon;
            const isActive = location.pathname.startsWith(item.path);
            return (
              <Link
                key={item.path}
                to={item.path}
                className={`flex items-center space-x-3 px-3 py-2 text-sm font-medium rounded-md transition-colors ${
                  isActive ? 'bg-slate-700 text-slate-200' : 'text-slate-300 hover:bg-slate-700'
                }`}
              >
                <Icon className={`w-5 h-5 ${isActive ? 'text-slate-200' : 'text-slate-600'}`} />
                <span>{item.name}</span>
              </Link>
            );
          })}
        </nav>
        
        {/* User Profile Section */}
        <div className="p-4 border-t border-slate-700 bg-slate-900">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <UserCircle className="w-8 h-8 text-slate-600" />
              <div className="flex flex-col">
                <span className="text-sm font-semibold text-slate-300">Admin User</span>
                <span className="text-xs text-slate-600">admin@vantar.io</span>
              </div>
            </div>
            <button 
              onClick={handleLogout} 
              className="p-2 text-slate-600 hover:text-slate-400 hover:bg-slate-600 rounded-md transition-colors"
              title="Logout"
            >
              <LogOut className="w-5 h-5" />
            </button>
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <main className="flex-1 overflow-hidden bg-slate-900">
        <div className="h-full p-6 overflow-y-auto">
          <Outlet />
        </div>
      </main>
    </div>
  );
};

export default Layout;
