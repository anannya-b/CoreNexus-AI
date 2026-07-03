/**
 * Corenexus AI — Agent Panel Component
 *
 * Displays real-time status of all 5 agents with animated indicators.
 * Visual representation of the agent swarm.
 */

import React from 'react';
import {
  Search, BarChart3, Mail, Code2, ShieldCheck, Bot
} from 'lucide-react';

const agentConfig = {
  research: {
    icon: Search,
    label: 'Research Agent',
    description: 'Gathers information from web and documents',
    gradient: 'from-blue-500 to-cyan-500',
  },
  analysis: {
    icon: BarChart3,
    label: 'Analysis Agent',
    description: 'Analyzes data and generates insights',
    gradient: 'from-violet-500 to-purple-500',
  },
  communication: {
    icon: Mail,
    label: 'Communication Agent',
    description: 'Drafts emails and professional content',
    gradient: 'from-emerald-500 to-teal-500',
  },
  code: {
    icon: Code2,
    label: 'Code Agent',
    description: 'Generates and debugs code',
    gradient: 'from-orange-500 to-amber-500',
  },
  quality: {
    icon: ShieldCheck,
    label: 'Quality Agent',
    description: 'Validates outputs and ensures quality',
    gradient: 'from-pink-500 to-rose-500',
  },
};

export default function AgentPanel({ agents }) {
  return (
    <div className="glass-card p-6">
      <div className="flex items-center justify-between mb-5">
        <h2 className="text-base font-semibold text-gray-200 flex items-center gap-2">
          <Bot size={18} className="text-corenexus-400" />
          Agent Swarm
        </h2>
        <span className="text-xs text-gray-500 font-mono">5 specialized agents</span>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
        {Object.entries(agentConfig).map(([key, config]) => {
          const Icon = config.icon;
          const agent = agents[key] || { status: 'idle', message: '' };

          return (
            <div
              key={key}
              className={`relative rounded-xl p-4 border transition-all duration-300 ${
                agent.status === 'executing'
                  ? 'bg-gray-800/80 border-corenexus-500/30 shadow-lg shadow-corenexus-500/10'
                  : agent.status === 'done'
                  ? 'bg-gray-800/50 border-emerald-500/20'
                  : agent.status === 'error'
                  ? 'bg-gray-800/50 border-red-500/20'
                  : 'bg-gray-800/30 border-gray-700/30'
              }`}
            >
              {/* Status Dot */}
              <div className={`absolute top-3 right-3 w-2 h-2 rounded-full ${agent.color}`} />

              {/* Agent Icon */}
              <div className={`w-10 h-10 rounded-lg bg-gradient-to-br ${config.gradient} flex items-center justify-center mb-3 opacity-80`}>
                <Icon size={18} className="text-white" />
              </div>

              {/* Agent Info */}
              <h3 className="text-sm font-medium text-gray-200 mb-1">{config.label}</h3>
              <p className="text-xs text-gray-500 mb-2">{config.description}</p>

              {/* Status Message */}
              {agent.message && agent.status !== 'idle' && (
                <p className="text-xs text-gray-400 truncate">{agent.message}</p>
              )}

              {/* Status Badge */}
              <div className={`mt-2 inline-block px-2 py-0.5 rounded-full text-[10px] font-medium ${
                agent.status === 'executing' ? 'bg-corenexus-500/20 text-corenexus-300' :
                agent.status === 'done' ? 'bg-emerald-500/20 text-emerald-300' :
                agent.status === 'error' ? 'bg-red-500/20 text-red-300' :
                agent.status === 'thinking' ? 'bg-yellow-500/20 text-yellow-300' :
                'bg-gray-700/20 text-gray-500'
              }`}>
                {agent.status}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
