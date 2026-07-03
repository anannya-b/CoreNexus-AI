/**
 * Corenexus AI — Main Application Component
 *
 * Root component that manages the dashboard layout.
 * Includes sidebar navigation, main content area,
 * WebSocket connection for real-time updates, and Supabase auth.
 */

import React, { useState } from 'react';
import { useWebSocket } from './hooks/useWebSocket';
import { useWorkflow } from './hooks/useWorkflow';
import { useAuth } from './hooks/useAuth';
import Dashboard from './components/Dashboard';
import Login from './components/Login';
import { LogOut, User as UserIcon } from 'lucide-react';

export default function App() {
  const [activeTab, setActiveTab] = useState('workflow');
  const auth = useAuth();
  const workflow = useWorkflow();
  const { connected } = useWebSocket(workflow.handleWSMessage);

  if (auth.loading) {
    return (
      <div className="min-h-screen bg-gray-950 flex items-center justify-center">
        <div className="flex flex-col items-center gap-4">
          <div className="w-12 h-12 border-4 border-corenexus-500/20 border-t-corenexus-500 rounded-full animate-spin" />
          <p className="text-gray-500 text-sm">Verifying session...</p>
        </div>
      </div>
    );
  }

  if (!auth.isAuthenticated) {
    return <Login onLogin={auth.login} />;
  }

  return (
    <div className="min-h-screen bg-gray-950">
      {/* Header */}
      <header className="border-b border-gray-800/50 bg-gray-950/80 backdrop-blur-xl sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-corenexus-500 to-corenexus-700 flex items-center justify-center text-xl shadow-lg shadow-corenexus-500/20">
              🤖
            </div>
            <div>
              <h1 className="text-lg font-bold gradient-text">Corenexus AI</h1>
              <p className="text-xs text-gray-500">Agentic Workflow Co-Pilot</p>
            </div>
          </div>

          <div className="flex items-center gap-6">
            {/* Connection Status */}
            <div className="flex items-center gap-2 text-sm">
              <div className={`w-2 h-2 rounded-full ${connected ? 'bg-emerald-500' : 'bg-red-500'} ${connected ? 'animate-pulse' : ''}`} />
              <span className="text-gray-400">{connected ? 'Live' : 'Disconnected'}</span>
            </div>

            {/* User Info & Logout */}
            <div className="flex items-center gap-3 border-l border-gray-800 pl-6">
              <div className="flex items-center gap-2 text-sm">
                <div className="w-8 h-8 rounded-full bg-gray-850 border border-gray-850 flex items-center justify-center text-gray-300">
                  <UserIcon size={14} />
                </div>
                <span className="text-gray-300 font-medium hidden md:inline">{auth.user?.name}</span>
              </div>
              <button
                onClick={auth.logout}
                title="Sign Out"
                className="p-2 text-gray-500 hover:text-red-400 transition-colors hover:bg-gray-900 rounded-lg"
              >
                <LogOut size={16} />
              </button>
            </div>

            {/* Hackathon Badge */}
            <div className="px-3 py-1 rounded-full bg-corenexus-500/10 border border-corenexus-500/20 text-corenexus-400 text-xs font-medium hidden sm:block">
              FlowZint AI Hackathon 2026
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-6 py-6">
        <Dashboard
          activeTab={activeTab}
          setActiveTab={setActiveTab}
          workflow={workflow}
          connected={connected}
        />
      </main>

      {/* Footer */}
      <footer className="border-t border-gray-800/50 mt-12">
        <div className="max-w-7xl mx-auto px-6 py-6 flex items-center justify-between text-sm text-gray-600">
          <p>Corenexus AI — Built for FlowZint AI Hackathon 2026 | Open Innovation Track</p>
          <p>Multi-Agent System with Self-Correction Loop</p>
        </div>
      </footer>
    </div>
  );
}

