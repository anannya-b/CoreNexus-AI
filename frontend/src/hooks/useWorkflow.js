/**
 * Corenexus AI — Workflow State Management Hook
 *
 * Manages workflow execution state, agent statuses,
 * and result data for the dashboard.
 */

import { useState, useCallback, useRef } from 'react';

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000';

const initialAgentStates = {
  research: { status: 'idle', message: '', color: 'bg-gray-600' },
  analysis: { status: 'idle', message: '', color: 'bg-gray-600' },
  communication: { status: 'idle', message: '', color: 'bg-gray-600' },
  code: { status: 'idle', message: '', color: 'bg-gray-600' },
  quality: { status: 'idle', message: '', color: 'bg-gray-600' },
};

const statusColorMap = {
  idle: 'bg-gray-600',
  thinking: 'bg-yellow-500 animate-pulse-slow',
  executing: 'bg-corenexus-500 animate-pulse',
  waiting: 'bg-orange-500 animate-pulse-slow',
  done: 'bg-emerald-500',
  error: 'bg-red-500',
};

export function useWorkflow() {
  const [agents, setAgents] = useState(initialAgentStates);
  const [workflowRunning, setWorkflowRunning] = useState(false);
  const [workflowResult, setWorkflowResult] = useState(null);
  const [workflowHistory, setWorkflowHistory] = useState([]);
  const [currentPlan, setCurrentPlan] = useState(null);
  const [events, setEvents] = useState([]);
  const [loading, setLoading] = useState(false);
  const eventsEndRef = useRef(null);

  const addEvent = useCallback((event) => {
    setEvents((prev) => [...prev, { ...event, timestamp: Date.now() }]);
  }, []);

  const handleWSMessage = useCallback((data) => {
    switch (data.type) {
      case 'agent_status':
        setAgents((prev) => ({
          ...prev,
          [data.agent_role]: {
            status: data.status,
            message: data.message,
            color: statusColorMap[data.status] || 'bg-gray-600',
          },
        }));
        addEvent({ type: 'agent_status', agent: data.agent_role, status: data.status, message: data.message });
        break;

      case 'workflow_start':
        setWorkflowRunning(true);
        setWorkflowResult(null);
        addEvent({ type: 'workflow_start', message: data.message });
        break;

      case 'workflow_parsed':
        setCurrentPlan(data.plan);
        addEvent({ type: 'workflow_parsed', message: data.message, taskCount: data.plan?.tasks?.length });
        break;

      case 'task_start':
        addEvent({ type: 'task_start', agent: data.agent, message: data.message });
        break;

      case 'task_complete':
        addEvent({ type: 'task_complete', agent: data.agent, status: data.status });
        break;

      case 'correction':
        addEvent({ type: 'correction', agent: data.agent, attempt: data.attempt, message: data.message });
        break;

      case 'workflow_complete':
        setWorkflowRunning(false);
        setAgents(initialAgentStates);
        addEvent({ type: 'workflow_complete', message: data.message, time: data.execution_time });
        break;

      case 'workflow_result':
        setWorkflowResult(data);
        break;

      default:
        break;
    }
  }, [addEvent]);

  const executeWorkflow = useCallback(async (input, context = '') => {
    setLoading(true);
    setWorkflowRunning(true);
    setWorkflowResult(null);
    setEvents([]);
    setAgents(initialAgentStates);

    try {
      const response = await fetch(`${API_BASE}/api/workflow/execute`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ input, context }),
      });

      const result = await response.json();
      setWorkflowResult(result);
      setWorkflowRunning(false);

      // Refresh history
      fetchHistory();
    } catch (error) {
      console.error('Workflow execution error:', error);
      setWorkflowRunning(false);
      addEvent({ type: 'error', message: 'Failed to execute workflow' });
    } finally {
      setLoading(false);
    }
  }, [addEvent]);

  const fetchHistory = useCallback(async () => {
    try {
      const response = await fetch(`${API_BASE}/api/workflow/history`);
      const data = await response.json();
      setWorkflowHistory(data);
    } catch (error) {
      console.error('Failed to fetch workflow history:', error);
    }
  }, []);

  const clearEvents = useCallback(() => {
    setEvents([]);
  }, []);

  return {
    agents,
    workflowRunning,
    workflowResult,
    workflowHistory,
    currentPlan,
    events,
    loading,
    handleWSMessage,
    executeWorkflow,
    fetchHistory,
    clearEvents,
    eventsEndRef,
  };
}
