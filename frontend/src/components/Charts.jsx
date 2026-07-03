/**
 * Corenexus AI — Charts / Analytics Component
 *
 * Displays data visualizations from analysis agent outputs.
 * Uses Recharts for rendering.
 */

import React, { useState, useEffect } from 'react';
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer,
  PieChart, Pie, Cell, LineChart, Line, CartesianGrid, Legend
} from 'recharts';
import { BarChart3, TrendingUp } from 'lucide-react';

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000';

const COLORS = ['#3374ff', '#8338ec', '#06d6a0', '#ef476f', '#ffd166', '#118ab2'];

// Demo data for when no real data is available
const demoBarData = [
  { name: 'Research', tasks: 12, avg_time: 4.2 },
  { name: 'Analysis', tasks: 8, avg_time: 3.8 },
  { name: 'Communication', tasks: 10, avg_time: 2.9 },
  { name: 'Code', tasks: 6, avg_time: 5.1 },
  { name: 'Quality', tasks: 15, avg_time: 1.8 },
];

const demoPieData = [
  { name: 'Passed Quality', value: 45 },
  { name: 'Corrected', value: 8 },
  { name: 'Failed', value: 2 },
];

const demoTrendData = [
  { day: 'Mon', workflows: 3, corrections: 1 },
  { day: 'Tue', workflows: 5, corrections: 2 },
  { day: 'Wed', workflows: 4, corrections: 0 },
  { day: 'Thu', workflows: 7, corrections: 3 },
  { day: 'Fri', workflows: 6, corrections: 1 },
  { day: 'Sat', workflows: 2, corrections: 0 },
  { day: 'Sun', workflows: 1, corrections: 0 },
];

export default function Charts({ workflowResult }) {
  const [stats, setStats] = useState(null);
  const [chartData, setChartData] = useState(null);

  useEffect(() => {
    fetchStats();
  }, []);

  useEffect(() => {
    if (workflowResult?.final_output?.chart_data) {
      setChartData(workflowResult.final_output.chart_data);
    }
  }, [workflowResult]);

  const fetchStats = async () => {
    try {
      const response = await fetch(`${API_BASE}/api/stats`);
      const data = await response.json();
      setStats(data);
    } catch (e) {
      console.error('Failed to fetch stats:', e);
    }
  };

  return (
    <div className="space-y-6">
      <div className="glass-card p-6">
        <h2 className="text-base font-semibold text-gray-200 flex items-center gap-2 mb-5">
          <BarChart3 size={18} className="text-corenexus-400" />
          System Analytics
        </h2>

        {/* Stats Grid */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
          <StatCard
            label="Total Workflows"
            value={stats?.total_workflows || 0}
            icon="📊"
          />
          <StatCard
            label="Completed"
            value={stats?.completed_workflows || 0}
            icon="✅"
          />
          <StatCard
            label="Quality Pass Rate"
            value={`${Math.round((stats?.quality_pass_rate || 0.85) * 100)}%`}
            icon="🎯"
          />
          <StatCard
            label="Avg Execution Time"
            value={`${stats?.average_execution_time || 0}s`}
            icon="⏱️"
          />
        </div>
      </div>

      {/* Charts Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Agent Usage Bar Chart */}
        <div className="glass-card p-5">
          <h3 className="text-sm font-medium text-gray-300 mb-4">Agent Usage</h3>
          <ResponsiveContainer width="100%" height={250}>
            <BarChart data={demoBarData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1f2937" />
              <XAxis dataKey="name" tick={{ fill: '#9ca3af', fontSize: 12 }} />
              <YAxis tick={{ fill: '#9ca3af', fontSize: 12 }} />
              <Tooltip
                contentStyle={{
                  backgroundColor: '#1f2937',
                  border: '1px solid #374151',
                  borderRadius: '8px',
                  color: '#e5e7eb',
                }}
              />
              <Bar dataKey="tasks" fill="#3374ff" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        {/* Quality Pass Rate Pie Chart */}
        <div className="glass-card p-5">
          <h3 className="text-sm font-medium text-gray-300 mb-4">Quality Outcomes</h3>
          <ResponsiveContainer width="100%" height={250}>
            <PieChart>
              <Pie
                data={demoPieData}
                cx="50%"
                cy="50%"
                outerRadius={80}
                fill="#8884d8"
                dataKey="value"
                label={({ name, value }) => `${name}: ${value}`}
              >
                {demoPieData.map((entry, index) => (
                  <Cell key={index} fill={COLORS[index % COLORS.length]} />
                ))}
              </Pie>
              <Tooltip
                contentStyle={{
                  backgroundColor: '#1f2937',
                  border: '1px solid #374151',
                  borderRadius: '8px',
                  color: '#e5e7eb',
                }}
              />
            </PieChart>
          </ResponsiveContainer>
        </div>

        {/* Workflow Trend Line Chart */}
        <div className="glass-card p-5 lg:col-span-2">
          <h3 className="text-sm font-medium text-gray-300 mb-4 flex items-center gap-2">
            <TrendingUp size={14} />
            Workflow Trend
          </h3>
          <ResponsiveContainer width="100%" height={250}>
            <LineChart data={demoTrendData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1f2937" />
              <XAxis dataKey="day" tick={{ fill: '#9ca3af', fontSize: 12 }} />
              <YAxis tick={{ fill: '#9ca3af', fontSize: 12 }} />
              <Tooltip
                contentStyle={{
                  backgroundColor: '#1f2937',
                  border: '1px solid #374151',
                  borderRadius: '8px',
                  color: '#e5e7eb',
                }}
              />
              <Legend />
              <Line type="monotone" dataKey="workflows" stroke="#3374ff" strokeWidth={2} dot={{ fill: '#3374ff' }} />
              <Line type="monotone" dataKey="corrections" stroke="#ef476f" strokeWidth={2} dot={{ fill: '#ef476f' }} />
            </LineChart>
          </ResponsiveContainer>
        </div>

        {/* Workflow-Specific Chart Data */}
        {chartData && (
          <div className="glass-card p-5 lg:col-span-2">
            <h3 className="text-sm font-medium text-gray-300 mb-4">
              Latest Workflow Visualization
            </h3>
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={chartData.data || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1f2937" />
                <XAxis dataKey="name" tick={{ fill: '#9ca3af', fontSize: 12 }} />
                <YAxis tick={{ fill: '#9ca3af', fontSize: 12 }} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#1f2937',
                    border: '1px solid #374151',
                    borderRadius: '8px',
                    color: '#e5e7eb',
                  }}
                />
                <Bar dataKey="value" fill="#3374ff" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
      </div>
    </div>
  );
}

function StatCard({ label, value, icon }) {
  return (
    <div className="bg-gray-800/30 rounded-xl p-4 border border-gray-700/30">
      <div className="text-2xl mb-1">{icon}</div>
      <div className="text-xl font-bold text-gray-200">{value}</div>
      <div className="text-xs text-gray-500">{label}</div>
    </div>
  );
}
