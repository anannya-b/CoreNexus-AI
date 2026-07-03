/**
 * Corenexus AI — Workflow Input Component
 *
 * Natural language input for describing workflows.
 * Includes demo scenario quick-start buttons.
 */

import React, { useState } from 'react';
import { Send, Sparkles, Loader2 } from 'lucide-react';

const DEMO_SCENARIOS = [
  {
    id: 'competitor',
    label: '🏆 Competitor Analysis',
    input: 'Research the top 5 web development companies in India similar to FlowZint. Analyze their pricing tiers, service offerings, and market positioning. Then draft a professional email to potential clients comparing FlowZint with competitors.',
  },
  {
    id: 'project',
    label: '📋 Project Brief',
    input: 'A client wants an e-commerce website with: product catalog, Razorpay payment, user accounts, order tracking, admin dashboard, and mobile-responsive design. Generate a detailed project brief with timeline, tech stack, cost estimate, and client proposal email.',
  },
  {
    id: 'marketing',
    label: '📝 Marketing Strategy',
    input: 'Research the latest B2B content marketing trends for Indian IT companies in 2026. Analyze what content types work best. Generate a month-long content calendar and draft a blog post about "Why Startups Need Custom Web Development in 2026".',
  },
  {
    id: 'tech',
    label: '🔧 Tech Stack Eval',
    input: 'Compare Next.js vs Django vs FastAPI vs NestJS for building a SaaS platform. Analyze each for performance, developer experience, scalability, and cost. Generate a comparison report with a recommendation and code architecture examples.',
  },
];

export default function WorkflowInput({ onSubmit, isRunning }) {
  const [input, setInput] = useState('');
  const [context, setContext] = useState('');

  const handleSubmit = (e) => {
    e?.preventDefault();
    const workflowInput = input.trim();
    if (!workflowInput || isRunning) return;
    onSubmit(workflowInput, context.trim());
  };

  const handleDemo = (scenario) => {
    setInput(scenario.input);
  };

  return (
    <div className="glass-card p-6 space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="text-base font-semibold text-gray-200 flex items-center gap-2">
          <Sparkles size={18} className="text-corenexus-400" />
          Describe Your Workflow
        </h2>
        <span className="text-xs text-gray-500 font-mono">
          Natural Language → Agent Pipeline
        </span>
      </div>

      <form onSubmit={handleSubmit} className="space-y-4">
        <textarea
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Describe what you want the AI agents to do...&#10;&#10;Example: Research FlowZint's competitors, analyze their pricing, and draft a competitive analysis email for clients."
          rows={4}
          disabled={isRunning}
          className="w-full bg-gray-800/50 border border-gray-700/50 rounded-xl px-4 py-3 text-sm text-gray-200 placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-corenexus-500/50 focus:border-corenexus-500/50 resize-none disabled:opacity-50 disabled:cursor-not-allowed transition-all"
        />

        <input
          type="text"
          value={context}
          onChange={(e) => setContext(e.target.value)}
          placeholder="Additional context (optional)"
          disabled={isRunning}
          className="w-full bg-gray-800/50 border border-gray-700/50 rounded-xl px-4 py-2.5 text-sm text-gray-200 placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-corenexus-500/50 focus:border-corenexus-500/50 disabled:opacity-50 transition-all"
        />

        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <span className="text-xs text-gray-500">Quick start:</span>
            {DEMO_SCENARIOS.map((s) => (
              <button
                key={s.id}
                type="button"
                onClick={() => handleDemo(s)}
                disabled={isRunning}
                className="px-2.5 py-1 rounded-lg text-xs bg-gray-800/50 text-gray-400 hover:bg-gray-700/50 hover:text-gray-200 border border-gray-700/30 disabled:opacity-50 transition-all"
              >
                {s.label}
              </button>
            ))}
          </div>

          <button
            type="submit"
            disabled={!input.trim() || isRunning}
            className="flex items-center gap-2 px-5 py-2.5 rounded-xl bg-corenexus-600 hover:bg-corenexus-500 text-white text-sm font-medium shadow-lg shadow-corenexus-600/20 disabled:opacity-50 disabled:cursor-not-allowed transition-all"
          >
            {isRunning ? (
              <>
                <Loader2 size={16} className="animate-spin" />
                Running...
              </>
            ) : (
              <>
                <Send size={16} />
                Execute Workflow
              </>
            )}
          </button>
        </div>
      </form>
    </div>
  );
}
