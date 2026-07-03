/**
 * Corenexus AI — Agent Chat Mode Component
 *
 * Direct chat interface with individual agents.
 * Users can interact with any agent outside of workflow context.
 */

import React, { useState, useRef, useEffect } from 'react';
import {
  Search, BarChart3, Mail, Code2, ShieldCheck, Send, Loader2
} from 'lucide-react';

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000';

const agentList = [
  { id: 'research', label: 'Research Agent', icon: Search, color: 'from-blue-500 to-cyan-500' },
  { id: 'analysis', label: 'Analysis Agent', icon: BarChart3, color: 'from-violet-500 to-purple-500' },
  { id: 'communication', label: 'Communication Agent', icon: Mail, color: 'from-emerald-500 to-teal-500' },
  { id: 'code', label: 'Code Agent', icon: Code2, color: 'from-orange-500 to-amber-500' },
  { id: 'quality', label: 'Quality Agent', icon: ShieldCheck, color: 'from-pink-500 to-rose-500' },
];

export default function ChatMode() {
  const [selectedAgent, setSelectedAgent] = useState('research');
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const chatEndRef = useRef(null);

  useEffect(() => {
    setMessages([]);
    setInput('');
  }, [selectedAgent]);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const sendMessage = async () => {
    if (!input.trim() || loading) return;

    const userMessage = input.trim();
    setInput('');

    setMessages((prev) => [...prev, { role: 'user', content: userMessage }]);
    setLoading(true);

    try {
      const response = await fetch(`${API_BASE}/api/chat/${selectedAgent}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: userMessage }),
      });

      const data = await response.json();
      setMessages((prev) => [...prev, { role: 'assistant', content: data.response }]);
    } catch (error) {
      setMessages((prev) => [...prev, { role: 'assistant', content: 'Sorry, I encountered an error. Please check the backend is running.' }]);
    } finally {
      setLoading(false);
    }
  };

  const currentAgent = agentList.find((a) => a.id === selectedAgent);
  const Icon = currentAgent?.icon || Search;

  return (
    <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
      {/* Agent Selection Sidebar */}
      <div className="glass-card p-4 space-y-2">
        <h3 className="text-sm font-semibold text-gray-300 mb-3 px-2">Select Agent</h3>
        {agentList.map((agent) => {
          const AgentIcon = agent.icon;
          return (
            <button
              key={agent.id}
              onClick={() => setSelectedAgent(agent.id)}
              className={`w-full flex items-center gap-3 p-3 rounded-xl transition-all ${
                selectedAgent === agent.id
                  ? 'bg-gray-800/80 border border-corenexus-500/30'
                  : 'hover:bg-gray-800/30 border border-transparent'
              }`}
            >
              <div className={`w-8 h-8 rounded-lg bg-gradient-to-br ${agent.color} flex items-center justify-center`}>
                <AgentIcon size={14} className="text-white" />
              </div>
              <span className="text-sm text-gray-300">{agent.label}</span>
            </button>
          );
        })}
      </div>

      {/* Chat Area */}
      <div className="lg:col-span-3 glass-card flex flex-col" style={{ height: '600px' }}>
        {/* Chat Header */}
        <div className="p-4 border-b border-gray-800/50 flex items-center gap-3">
          <div className={`w-10 h-10 rounded-xl bg-gradient-to-br ${currentAgent?.color} flex items-center justify-center`}>
            <Icon size={18} className="text-white" />
          </div>
          <div>
            <h3 className="text-sm font-semibold text-gray-200">{currentAgent?.label}</h3>
            <p className="text-xs text-gray-500">Direct chat mode — ask anything</p>
          </div>
        </div>

        {/* Messages */}
        <div className="flex-1 overflow-y-auto p-4 space-y-3">
          {messages.length === 0 ? (
            <div className="text-center py-16">
              <div className={`w-16 h-16 rounded-2xl bg-gradient-to-br ${currentAgent?.color} flex items-center justify-center mx-auto mb-4 opacity-50`}>
                <Icon size={24} className="text-white" />
              </div>
              <p className="text-gray-400 text-sm">Chat with the {currentAgent?.label}</p>
              <p className="text-gray-600 text-xs mt-1">
                Ask research questions, request analysis, draft content, or debug code
              </p>
            </div>
          ) : (
            messages.map((msg, i) => (
              <div key={i} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                <div className={`max-w-[80%] ${
                  msg.role === 'user' ? 'chat-bubble-user' : 'chat-bubble-agent'
                }`}>
                  <p className="text-sm whitespace-pre-wrap">{msg.content}</p>
                </div>
              </div>
            ))
          )}
          {loading && (
            <div className="flex justify-start">
              <div className="chat-bubble-agent flex items-center gap-2">
                <Loader2 size={14} className="animate-spin text-corenexus-400" />
                <span className="text-sm text-gray-400">Thinking...</span>
              </div>
            </div>
          )}
          <div ref={chatEndRef} />
        </div>

        {/* Input */}
        <div className="p-4 border-t border-gray-800/50">
          <form
            onSubmit={(e) => { e.preventDefault(); sendMessage(); }}
            className="flex items-center gap-3"
          >
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder={`Ask the ${currentAgent?.label}...`}
              disabled={loading}
              className="flex-1 bg-gray-800/50 border border-gray-700/50 rounded-xl px-4 py-2.5 text-sm text-gray-200 placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-corenexus-500/50 disabled:opacity-50 transition-all"
            />
            <button
              type="submit"
              disabled={!input.trim() || loading}
              className="px-4 py-2.5 rounded-xl bg-corenexus-600 hover:bg-corenexus-500 text-white disabled:opacity-50 transition-all"
            >
              <Send size={16} />
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
