/**
 * Corenexus AI — Dashboard Component
 *
 * Main dashboard layout with tab navigation and content panels.
 */

import React, { useEffect } from 'react';
import WorkflowInput from './WorkflowInput';
import AgentPanel from './AgentPanel';
import AgentGraph from './AgentGraph';
import OutputViewer from './OutputViewer';
import WorkflowHistory from './WorkflowHistory';
import ChatMode from './ChatMode';
import Charts from './Charts';
import ScheduleManager from './ScheduleManager';
import {
  Workflow, MessageSquare, History, BarChart3, Clock, Bot
} from 'lucide-react';

const tabs = [
  { id: 'workflow', label: 'Workflow', icon: Workflow },
  { id: 'chat', label: 'Agent Chat', icon: MessageSquare },
  { id: 'history', label: 'History', icon: History },
  { id: 'charts', label: 'Analytics', icon: BarChart3 },
  { id: 'schedule', label: 'Schedules', icon: Clock },
];

export default function Dashboard({ activeTab, setActiveTab, workflow, connected }) {
  useEffect(() => {
    workflow.fetchHistory();
  }, []);

  return (
    <div className="space-y-6">
      {/* Tab Navigation */}
      <div className="flex items-center gap-1 p-1 rounded-xl bg-gray-900/50 border border-gray-800/50 w-fit">
        {tabs.map((tab) => {
          const Icon = tab.icon;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`flex items-center gap-2 px-4 py-2.5 rounded-lg text-sm font-medium transition-all duration-200 ${
                activeTab === tab.id
                  ? 'bg-corenexus-600 text-white shadow-lg shadow-corenexus-600/20'
                  : 'text-gray-400 hover:text-gray-200 hover:bg-gray-800/50'
              }`}
            >
              <Icon size={16} />
              {tab.label}
            </button>
          );
        })}
      </div>

      {/* Tab Content */}
      <div className="animate-fade-in">
        {activeTab === 'workflow' && (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Left: Input + Agent Status */}
            <div className="lg:col-span-2 space-y-6">
              <WorkflowInput
                onSubmit={workflow.executeWorkflow}
                isRunning={workflow.workflowRunning}
              />

              {/* Agent Visualization */}
              <AgentPanel agents={workflow.agents} />

              {/* Agent Flow Graph */}
              {workflow.currentPlan && (
                <AgentGraph plan={workflow.currentPlan} agents={workflow.agents} />
              )}
            </div>

            {/* Right: Live Events + Output */}
            <div className="space-y-6">
              {/* Live Events Feed */}
              <div className="glass-card p-5">
                <div className="flex items-center justify-between mb-4">
                  <h3 className="text-sm font-semibold text-gray-300 flex items-center gap-2">
                    <Bot size={16} className="text-corenexus-400" />
                    Live Events
                  </h3>
                  {workflow.events.length > 0 && (
                    <button
                      onClick={workflow.clearEvents}
                      className="text-xs text-gray-500 hover:text-gray-300"
                    >
                      Clear
                    </button>
                  )}
                </div>
                <div className="space-y-2 max-h-64 overflow-y-auto">
                  {workflow.events.length === 0 ? (
                    <p className="text-gray-600 text-sm text-center py-8">
                      {workflow.workflowRunning
                        ? '🤖 Agents are working...'
                        : 'Execute a workflow to see live events'}
                    </p>
                  ) : (
                    workflow.events.map((event, i) => (
                      <div key={i} className="flex items-start gap-2 text-xs animate-slide-up">
                        <span className="text-gray-600 font-mono shrink-0">
                          {new Date(event.timestamp).toLocaleTimeString()}
                        </span>
                        <div className={`flex-1 ${
                          event.type === 'error' ? 'text-red-400' :
                          event.type === 'correction' ? 'text-yellow-400' :
                          event.type === 'workflow_complete' ? 'text-emerald-400' :
                          'text-gray-400'
                        }`}>
                          {event.type === 'agent_status' && (
                            <span>
                              <span className="font-medium capitalize">{event.agent}</span>
                              {' → '}
                              <span className="text-gray-500">{event.status}</span>
                            </span>
                          )}
                          {event.type === 'workflow_start' && (
                            <span className="text-corenexus-400">🚀 Workflow started</span>
                          )}
                          {event.type === 'workflow_parsed' && (
                            <span>📋 Parsed into {event.taskCount} tasks</span>
                          )}
                          {event.type === 'task_start' && (
                            <span>▶️ {event.agent}: {event.message}</span>
                          )}
                          {event.type === 'correction' && (
                            <span>🔄 Quality correction (attempt {event.attempt})</span>
                          )}
                          {event.type === 'workflow_complete' && (
                            <span>✅ Done in {event.time}s</span>
                          )}
                          {event.type === 'error' && (
                            <span>❌ {event.message}</span>
                          )}
                        </div>
                      </div>
                    ))
                  )}
                  <div ref={workflow.eventsEndRef} />
                </div>
              </div>

              {/* Output Viewer */}
              {workflow.workflowResult && (
                <OutputViewer result={workflow.workflowResult} />
              )}
            </div>
          </div>
        )}

        {activeTab === 'chat' && (
          <ChatMode />
        )}

        {activeTab === 'history' && (
          <WorkflowHistory history={workflow.workflowHistory} />
        )}

        {activeTab === 'charts' && (
          <Charts workflowResult={workflow.workflowResult} />
        )}

        {activeTab === 'schedule' && (
          <ScheduleManager />
        )}
      </div>
    </div>
  );
}
