/**
 * Corenexus AI — Output Viewer Component
 *
 * Displays workflow execution results with tabbed agent output views.
 * Supports markdown rendering and data visualization.
 */

import React, { useState } from 'react';
import ReactMarkdown from 'react-markdown';
import {
  Search, BarChart3, Mail, Code2, ShieldCheck,
  Clock, CheckCircle, AlertTriangle, ChevronDown, ChevronUp, Copy
} from 'lucide-react';

const agentIcons = {
  research: Search,
  analysis: BarChart3,
  communication: Mail,
  code: Code2,
  quality: ShieldCheck,
};

export default function OutputViewer({ result }) {
  const [expandedAgents, setExpandedAgents] = useState({});
  const [copied, setCopied] = useState(false);

  if (!result) return null;

  const { task_results, final_output, execution_time, status } = result;

  const toggleAgent = (agent) => {
    setExpandedAgents((prev) => ({ ...prev, [agent]: !prev[agent] }));
  };

  const copyOutput = () => {
    const text = JSON.stringify(final_output, null, 2);
    navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="glass-card overflow-hidden animate-slide-up">
      {/* Header */}
      <div className="p-4 border-b border-gray-800/50">
        <div className="flex items-center justify-between">
          <h3 className="text-sm font-semibold text-gray-200 flex items-center gap-2">
            {status === 'completed' ? (
              <CheckCircle size={16} className="text-emerald-400" />
            ) : (
              <AlertTriangle size={16} className="text-red-400" />
            )}
            Workflow Result
          </h3>
          <div className="flex items-center gap-3 text-xs text-gray-500">
            <span className="flex items-center gap-1">
              <Clock size={12} />
              {execution_time}s
            </span>
            <button
              onClick={copyOutput}
              className="flex items-center gap-1 hover:text-gray-300 transition-colors"
            >
              <Copy size={12} />
              {copied ? 'Copied!' : 'Copy'}
            </button>
          </div>
        </div>

        {/* Summary */}
        {final_output?.summary && (
          <p className="text-xs text-gray-400 mt-2">{final_output.summary}</p>
        )}

        {/* Stats Row */}
        <div className="flex items-center gap-4 mt-3">
          <div className="flex items-center gap-1 text-xs">
            <span className="text-gray-500">Agents:</span>
            <span className="text-gray-300">{final_output?.agents_used?.length || 0}</span>
          </div>
          <div className="flex items-center gap-1 text-xs">
            <span className="text-gray-500">Corrections:</span>
            <span className={final_output?.total_corrections > 0 ? 'text-yellow-400' : 'text-gray-300'}>
              {final_output?.total_corrections || 0}
            </span>
          </div>
          <div className="flex items-center gap-1 text-xs">
            <span className="text-gray-500">Confidence:</span>
            <span className="text-emerald-400">
              {Math.round((final_output?.confidence || 0) * 100)}%
            </span>
          </div>
        </div>
      </div>

      {/* Agent Results */}
      <div className="max-h-[500px] overflow-y-auto">
        {task_results?.map((task, i) => {
          const Icon = agentIcons[task.agent] || Code2;
          const expanded = expandedAgents[task.agent];

          return (
            <div key={i} className="border-b border-gray-800/30 last:border-0">
              <button
                onClick={() => toggleAgent(task.agent)}
                className="w-full flex items-center gap-3 p-3 hover:bg-gray-800/30 transition-all"
              >
                <div className={`w-7 h-7 rounded-lg flex items-center justify-center ${
                  task.status === 'done' ? 'bg-emerald-500/20' : 'bg-red-500/20'
                }`}>
                  <Icon size={14} className={task.status === 'done' ? 'text-emerald-400' : 'text-red-400'} />
                </div>
                <div className="flex-1 text-left">
                  <span className="text-sm font-medium text-gray-200 capitalize">{task.agent} Agent</span>
                  <span className="text-xs text-gray-500 ml-2">{task.execution_time}s</span>
                </div>
                {expanded ? (
                  <ChevronUp size={14} className="text-gray-500" />
                ) : (
                  <ChevronDown size={14} className="text-gray-500" />
                )}
              </button>

              {expanded && (
                <div className="px-4 pb-4 markdown-content text-xs text-gray-300">
                  {typeof task.output === 'object' ? (
                    <pre className="bg-gray-900/50 rounded-lg p-3 overflow-x-auto">
                      <code>{JSON.stringify(task.output, null, 2)}</code>
                    </pre>
                  ) : (
                    <ReactMarkdown>{task.output}</ReactMarkdown>
                  )}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
