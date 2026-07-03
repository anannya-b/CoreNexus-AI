/**
 * Corenexus AI — Agent Graph Component
 *
 * Visual representation of the parsed workflow pipeline
 * showing agent task dependencies and execution order.
 */

import React from 'react';
import { ArrowRight, ArrowDown, CheckCircle, Circle, Loader2, AlertCircle } from 'lucide-react';

export default function AgentGraph({ plan, agents }) {
  if (!plan || !plan.tasks) return null;

  const tasks = plan.tasks;

  return (
    <div className="glass-card p-6">
      <div className="flex items-center justify-between mb-5">
        <h2 className="text-base font-semibold text-gray-200">
          📊 Workflow Pipeline
        </h2>
        <span className="text-xs text-gray-500 font-mono">
          {tasks.length} tasks · {plan.estimated_time || ''}
        </span>
      </div>

      <div className="space-y-1">
        {tasks.map((task, index) => {
          const agent = agents[task.agent] || { status: 'idle' };
          const isLast = index === tasks.length - 1;

          return (
            <React.Fragment key={task.id}>
              <div className="flex items-start gap-3 p-3 rounded-lg bg-gray-800/30 hover:bg-gray-800/50 transition-all">
                {/* Step Number */}
                <div className={`w-8 h-8 rounded-full flex items-center justify-center shrink-0 text-xs font-bold ${
                  agent.status === 'done'
                    ? 'bg-emerald-500/20 text-emerald-400'
                    : agent.status === 'executing'
                    ? 'bg-corenexus-500/20 text-corenexus-400'
                    : agent.status === 'error'
                    ? 'bg-red-500/20 text-red-400'
                    : 'bg-gray-700/50 text-gray-500'
                }`}>
                  {agent.status === 'done' ? (
                    <CheckCircle size={16} />
                  ) : agent.status === 'executing' ? (
                    <Loader2 size={16} className="animate-spin" />
                  ) : agent.status === 'error' ? (
                    <AlertCircle size={16} />
                  ) : (
                    index + 1
                  )}
                </div>

                {/* Task Info */}
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 mb-1">
                    <span className="text-sm font-medium text-gray-200 capitalize">
                      {task.agent} Agent
                    </span>
                    {task.depends_on?.length > 0 && (
                      <span className="text-[10px] text-gray-500 bg-gray-800 px-1.5 py-0.5 rounded">
                        depends on: {task.depends_on.join(', ')}
                      </span>
                    )}
                  </div>
                  <p className="text-xs text-gray-400 truncate">{task.task}</p>
                </div>

                {/* Status */}
                <div className={`shrink-0 w-2 h-2 rounded-full ${agent.color}`} />
              </div>

              {/* Connector */}
              {!isLast && (
                <div className="flex justify-center">
                  <div className="w-0.5 h-4 bg-gradient-to-b from-gray-700 to-gray-600" />
                </div>
              )}
            </React.Fragment>
          );
        })}
      </div>
    </div>
  );
}
