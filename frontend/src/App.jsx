/**
 * Corenexus AI — Main Application Component
 *
 * Root component that manages the dashboard layout.
 * Includes sidebar navigation, main content area,
 * and WebSocket connection for real-time updates.
 */

import React, { useState } from 'react';
import { useWebSocket } from './hooks/useWebSocket';
import { useWorkflow } from './hooks/useWorkflow';
import Dashboard from './components/Dashboard';

export default function App() {
  const [activeTab, setActiveTab] = useState('workflow');
  const workflow = useWorkflow();
  const { connected } = useWebSocket(workflow.handleWSMessage);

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

          <div className="flex items-center gap-4">
            {/* Connection Status */}
            <div className="flex items-center gap-2 text-sm">
              <div className={`w-2 h-2 rounded-full ${connected ? 'bg-emerald-500' : 'bg-red-500'} ${connected ? 'animate-pulse' : ''}`} />
              <span className="text-gray-400">{connected ? 'Live' : 'Disconnected'}</span>
            </div>

            {/* Hackathon Badge */}
            <div className="px-3 py-1 rounded-full bg-corenexus-500/10 border border-corenexus-500/20 text-corenexus-400 text-xs font-medium">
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
