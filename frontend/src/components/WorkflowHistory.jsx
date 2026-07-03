/**
 * Corenexus AI — Workflow History Component
 *
 * Displays past workflow executions with expandable details.
 */

import React, { useState } from 'react';
import {
  History, Clock, ChevronDown, ChevronUp, Bot, CheckCircle, XCircle, Loader2
} from 'lucide-react';

export default function WorkflowHistory({ history }) {
  const [expandedId, setExpandedId] = useState(null);

  return (
    <div className="glass-card p-6">
      <div className="flex items-center justify-between mb-5">
        <h2 className="text-base font-semibold text-gray-200 flex items-center gap-2">
          <History size={18} className="text-corenexus-400" />
          Workflow History
        </h2>
        <span className="text-xs text-gray-500 font-mono">
          {history.length} workflows
        </span>
      </div>

      {history.length === 0 ? (
        <div className="text-center py-16">
          <History size={40} className="mx-auto text-gray-700 mb-3" />
          <p className="text-gray-500 text-sm">No workflows executed yet</p>
          <p className="text-gray-600 text-xs mt-1">Execute a workflow to see it here</p>
        </div>
      ) : (
        <div className="space-y-2">
          {history.map((wf) => (
            <div
              key={wf.id}
              className="rounded-xl border border-gray-800/30 hover:border-gray-700/50 transition-all overflow-hidden"
            >
              <button
                onClick={() => setExpandedId(expandedId === wf.id ? null : wf.id)}
                className="w-full flex items-center gap-3 p-4 hover:bg-gray-800/20 transition-all"
              >
                <div className={`w-8 h-8 rounded-full flex items-center justify-center ${
                  wf.status === 'completed' ? 'bg-emerald-500/20' :
                  wf.status === 'failed' ? 'bg-red-500/20' :
                  'bg-gray-700/50'
                }`}>
                  {wf.status === 'completed' ? (
                    <CheckCircle size={14} className="text-emerald-400" />
                  ) : wf.status === 'failed' ? (
                    <XCircle size={14} className="text-red-400" />
                  ) : (
                    <Loader2 size={14} className="text-gray-400 animate-spin" />
                  )}
                </div>

                <div className="flex-1 text-left min-w-0">
                  <p className="text-sm text-gray-200 truncate">{wf.user_input}</p>
                  <div className="flex items-center gap-3 mt-1 text-xs text-gray-500">
                    <span className="flex items-center gap-1">
                      <Bot size={10} /> {wf.agent_count} agents
                    </span>
                    <span className="flex items-center gap-1">
                      <Clock size={10} /> {wf.total_execution_time}s
                    </span>
                    <span>{new Date(wf.created_at * 1000).toLocaleString()}</span>
                  </div>
                </div>

                {expandedId === wf.id ? (
                  <ChevronUp size={14} className="text-gray-500" />
                ) : (
                  <ChevronDown size={14} className="text-gray-500" />
                )}
              </button>

              {expandedId === wf.id && (
                <div className="px-4 pb-4 border-t border-gray-800/30 pt-3">
                  <pre className="text-xs text-gray-400 bg-gray-900/50 rounded-lg p-3 overflow-x-auto max-h-64">
                    {JSON.stringify(wf, null, 2)}
                  </pre>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
