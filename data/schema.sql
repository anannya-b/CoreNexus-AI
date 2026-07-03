-- SQL Schema for Corenexus AI
-- Run these queries in your Supabase SQL Editor to set up the database tables.

-- 1. Workflows table
CREATE TABLE IF NOT EXISTS workflows (
    id TEXT PRIMARY KEY,
    user_input TEXT NOT NULL,
    parsed_tasks JSONB DEFAULT '[]'::jsonb,
    agent_results JSONB DEFAULT '[]'::jsonb,
    quality_reports JSONB DEFAULT '[]'::jsonb,
    final_output JSONB DEFAULT '{}'::jsonb,
    status TEXT NOT NULL DEFAULT 'pending',
    total_execution_time DOUBLE PRECISION DEFAULT 0.0,
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    schedule_id TEXT
);

-- 2. Chats table
CREATE TABLE IF NOT EXISTS chat_history (
    id TEXT PRIMARY KEY,
    agent_role TEXT NOT NULL,
    role TEXT NOT NULL, -- 'user' or 'assistant'
    content TEXT NOT NULL,
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

-- 3. Enable Row Level Security (RLS) if needed, or disable for simple hackathon access
ALTER TABLE workflows ENABLE ROW LEVEL SECURITY;
ALTER TABLE chat_history ENABLE ROW LEVEL SECURITY;

-- Create policy to allow all actions for anonymous/authenticated access for simplicity during the hackathon
CREATE POLICY "Allow public access to workflows" ON workflows FOR ALL USING (true) WITH CHECK (true);
CREATE POLICY "Allow public access to chat_history" ON chat_history FOR ALL USING (true) WITH CHECK (true);
