// frontend/src/app/api/shadow.js
import axios from 'axios';

const API_BASE = '/api';

const shadowApi = axios.create({
    baseURL: API_BASE,
    timeout: 300000,  // 增加到 300 秒（原来 30 秒 × 10）
});

export const getSkills = () => shadowApi.get('/skills');
export const runSkill = (skillName, args = {}) => shadowApi.post('/skills/run', { skill_name: skillName, args });
export const runDailyReview = (force = false) => shadowApi.post(`/reflector/daily?force=${force}`);
export const triggerIngest = () => shadowApi.post('/ingest');
export const planTasks = (content) => shadowApi.post('/tasks/plan', { content });
export const updateTask = (taskId, status, content = "") => shadowApi.post('/tasks/update', { task_id: taskId, status, content });
export const submitAgentTask = (task, sessionId) => shadowApi.post('/agent/submit-task', { task, session_id: sessionId });
export const getAgentLogs = (date) => shadowApi.get(`/agent/logs?date=${date}`);
export const getIngestStatus = () => shadowApi.post('/ingest/status');
export const toggleIngest = (enabled, interval = 300) => shadowApi.post('/ingest/toggle', null, { params: { enabled, interval } });
export const smartDistill = (content = null) => shadowApi.post('/archive', { content });

// Task Management APIs
export const getActiveTask = () => shadowApi.get('/tasks/active');
export const listTasks = () => shadowApi.get('/tasks/list');
export const getActivityTrace = (limit = 50) => shadowApi.get(`/tasks/activity-trace?limit=${limit}`);

// Screenshot APIs
export const captureScreenshot = (analyze = true) => shadowApi.post(`/screenshot?analyze=${analyze}`);
export const listScreenshots = (limit = 20) => shadowApi.get(`/screenshots?limit=${limit}`);
