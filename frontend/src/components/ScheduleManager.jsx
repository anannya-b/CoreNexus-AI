/**
 * Corenexus AI — Schedule Manager Component
 *
 * Create and manage scheduled/recurring workflows.
 */

import React, { useState, useEffect } from 'react';
import {
  Clock, Plus, Trash2, ToggleLeft, ToggleRight, Calendar
} from 'lucide-react';

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000';

const frequencies = [
  { value: 'daily', label: 'Daily' },
  { value: 'weekly', label: 'Weekly' },
  { value: 'monthly', label: 'Monthly' },
  { value: 'hourly', label: 'Hourly' },
  { value: 'once', label: 'One-time' },
];

export default function ScheduleManager() {
  const [schedules, setSchedules] = useState([]);
  const [showForm, setShowForm] = useState(false);
  const [name, setName] = useState('');
  const [input, setInput] = useState('');
  const [frequency, setFrequency] = useState('daily');
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    fetchSchedules();
  }, []);

  const fetchSchedules = async () => {
    try {
      const response = await fetch(`${API_BASE}/api/schedules`);
      const data = await response.json();
      setSchedules(data);
    } catch (e) {
      console.error('Failed to fetch schedules:', e);
    }
  };

  const createSchedule = async (e) => {
    e.preventDefault();
    if (!name.trim() || !input.trim()) return;

    setLoading(true);
    try {
      await fetch(`${API_BASE}/api/schedule`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name, workflow_input: input, frequency }),
      });
      setName('');
      setInput('');
      setFrequency('daily');
      setShowForm(false);
      fetchSchedules();
    } catch (e) {
      console.error('Failed to create schedule:', e);
    } finally {
      setLoading(false);
    }
  };

  const toggleSchedule = async (id, active) => {
    try {
      await fetch(`${API_BASE}/api/schedule/${id}?active=${!active}`, { method: 'PUT' });
      fetchSchedules();
    } catch (e) {
      console.error('Failed to toggle schedule:', e);
    }
  };

  const removeSchedule = async (id) => {
    try {
      await fetch(`${API_BASE}/api/schedule/${id}`, { method: 'DELETE' });
      fetchSchedules();
    } catch (e) {
      console.error('Failed to remove schedule:', e);
    }
  };

  return (
    <div className="glass-card p-6">
      <div className="flex items-center justify-between mb-5">
        <h2 className="text-base font-semibold text-gray-200 flex items-center gap-2">
          <Clock size={18} className="text-corenexus-400" />
          Scheduled Workflows
        </h2>
        <button
          onClick={() => setShowForm(!showForm)}
          className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs bg-corenexus-600 hover:bg-corenexus-500 text-white transition-all"
        >
          <Plus size={14} />
          New Schedule
        </button>
      </div>

      {/* Create Form */}
      {showForm && (
        <form onSubmit={createSchedule} className="mb-6 p-4 rounded-xl bg-gray-800/30 border border-gray-700/30 space-y-3 animate-slide-up">
          <input
            type="text"
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="Schedule name"
            required
            className="w-full bg-gray-900/50 border border-gray-700/50 rounded-lg px-3 py-2 text-sm text-gray-200 placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-corenexus-500/50"
          />
          <textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Workflow description"
            required
            rows={2}
            className="w-full bg-gray-900/50 border border-gray-700/50 rounded-lg px-3 py-2 text-sm text-gray-200 placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-corenexus-500/50 resize-none"
          />
          <div className="flex items-center gap-3">
            <select
              value={frequency}
              onChange={(e) => setFrequency(e.target.value)}
              className="bg-gray-900/50 border border-gray-700/50 rounded-lg px-3 py-2 text-sm text-gray-200 focus:outline-none focus:ring-2 focus:ring-corenexus-500/50"
            >
              {frequencies.map((f) => (
                <option key={f.value} value={f.value}>{f.label}</option>
              ))}
            </select>
            <button
              type="submit"
              disabled={loading}
              className="ml-auto px-4 py-2 rounded-lg bg-corenexus-600 hover:bg-corenexus-500 text-white text-sm disabled:opacity-50 transition-all"
            >
              Create
            </button>
          </div>
        </form>
      )}

      {/* Schedule List */}
      {schedules.length === 0 ? (
        <div className="text-center py-16">
          <Calendar size={40} className="mx-auto text-gray-700 mb-3" />
          <p className="text-gray-500 text-sm">No scheduled workflows</p>
          <p className="text-gray-600 text-xs mt-1">Create a schedule to automate recurring workflows</p>
        </div>
      ) : (
        <div className="space-y-2">
          {schedules.map((schedule) => (
            <div
              key={schedule.id}
              className={`flex items-center gap-3 p-4 rounded-xl border transition-all ${
                schedule.is_active
                  ? 'bg-gray-800/30 border-gray-700/30'
                  : 'bg-gray-800/10 border-gray-800/30 opacity-60'
              }`}
            >
              <button
                onClick={() => toggleSchedule(schedule.id, schedule.is_active)}
                className="shrink-0"
              >
                {schedule.is_active ? (
                  <ToggleRight size={24} className="text-corenexus-400" />
                ) : (
                  <ToggleLeft size={24} className="text-gray-600" />
                )}
              </button>

              <div className="flex-1 min-w-0">
                <h4 className="text-sm font-medium text-gray-200">{schedule.name}</h4>
                <p className="text-xs text-gray-500 truncate">{schedule.workflow_input}</p>
                <div className="flex items-center gap-3 mt-1 text-[10px] text-gray-600">
                  <span className="uppercase">{schedule.frequency}</span>
                  <span>Created: {new Date(schedule.created_at).toLocaleDateString()}</span>
                </div>
              </div>

              <button
                onClick={() => removeSchedule(schedule.id)}
                className="shrink-0 p-2 rounded-lg hover:bg-red-500/10 text-gray-500 hover:text-red-400 transition-all"
              >
                <Trash2 size={14} />
              </button>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
