import request from '@/utils/request'

export const systemApi = {
  getStats: () => request.get('/system/stats'),
  getRecentRuns: (limit = 10) => request.get(`/system/recent-runs?limit=${limit}`),
  getHealth: () => request.get('/system/health')
}

export const taskApi = {
  list: (params) => request.get('/tasks', { params }),
  get: (id) => request.get(`/tasks/${id}`),
  create: (data) => request.post('/tasks', data),
  update: (id, data) => request.put(`/tasks/${id}`, data),
  delete: (id) => request.delete(`/tasks/${id}`),
  run: (id, data = {}) => request.post(`/tasks/${id}/run`, data),
  getRuns: (id, params) => request.get(`/tasks/${id}/runs`, { params }),
  getRun: (runId) => request.get(`/tasks/runs/${runId}`),
  cancelRun: (runId) => request.post(`/tasks/runs/${runId}/cancel`)
}

export const workflowApi = {
  list: (params) => request.get('/workflows', { params }),
  get: (id) => request.get(`/workflows/${id}`),
  create: (data) => request.post('/workflows', data),
  update: (id, data) => request.put(`/workflows/${id}`, data),
  delete: (id) => request.delete(`/workflows/${id}`),
  run: (id, data = {}) => request.post(`/workflows/${id}/run`, data),
  updateSteps: (id, steps) => request.put(`/workflows/${id}/steps`, steps),
  deleteStep: (workflowId, stepId) => request.delete(`/workflows/${workflowId}/steps/${stepId}`),
  getRuns: (id, params) => request.get(`/workflows/${id}/runs`, { params })
}

export const alertRuleApi = {
  list: (params) => request.get('/alert-rules', { params }),
  get: (id) => request.get(`/alert-rules/${id}`),
  create: (data) => request.post('/alert-rules', data),
  update: (id, data) => request.put(`/alert-rules/${id}`, data),
  delete: (id) => request.delete(`/alert-rules/${id}`),
  enable: (id) => request.post(`/alert-rules/${id}/enable`),
  disable: (id) => request.post(`/alert-rules/${id}/disable`),
  getHistory: (params) => request.get('/alert-rules/history/list', { params }),
  acknowledge: (historyId) => request.post(`/alert-rules/history/${historyId}/acknowledge`)
}

export const statsApi = {
  getDashboard: () => request.get('/stats/dashboard'),
  getTaskRunsTrend: (days) => request.get(`/stats/task-runs-trend?days=${days || 7}`),
  getTaskStatusDistribution: () => request.get('/stats/task-status-distribution'),
  getLogLevelDistribution: (hours) => request.get(`/stats/log-level-distribution?hours=${hours || 24}`),
  getAlertSeverityDistribution: () => request.get('/stats/alert-severity-distribution'),
  getRecentFailedTasks: (limit) => request.get(`/stats/recent-failed-tasks?limit=${limit || 10}`),
  getTopTasks: (limit) => request.get(`/stats/top-tasks?limit=${limit || 10}`),
  getHourlyDistribution: (hours) => request.get(`/stats/hourly-distribution?hours=${hours || 24}`)
}

export const scheduleApi = {
  list: (params) => request.get('/schedules', { params }),
  get: (id) => request.get(`/schedules/${id}`),
  create: (data) => request.post('/schedules', data),
  update: (id, data) => request.put(`/schedules/${id}`, data),
  delete: (id) => request.delete(`/schedules/${id}`),
  enable: (id) => request.post(`/schedules/${id}/enable`),
  disable: (id) => request.post(`/schedules/${id}/disable`)
}

export const scriptApi = {
  list: (params) => request.get('/scripts', { params }),
  get: (id) => request.get(`/scripts/${id}`),
  update: (id, data) => request.put(`/scripts/${id}`, data),
  delete: (id) => request.delete(`/scripts/${id}`),
  getVersions: (id) => request.get(`/scripts/${id}/versions`),
  getVersion: (scriptId, versionId) => request.get(`/scripts/${scriptId}/versions/${versionId}`),
  rollbackVersion: (scriptId, versionId) => request.post(`/scripts/${scriptId}/versions/${versionId}/rollback`),
  compareVersions: (scriptId, versionId1, versionId2) => 
    request.get(`/scripts/${scriptId}/versions/compare?version_id1=${versionId1}&version_id2=${versionId2}`)
}

export const logApi = {
  list: (params) => request.get('/logs', { params }),
  get: (id) => request.get(`/logs/${id}`),
  getByTaskRun: (taskRunId, params) => request.get(`/logs/task-run/${taskRunId}`, { params }),
  clean: (days) => request.delete('/logs/clean', { params: { days } })
}

export const notificationApi = {
  list: (params) => request.get('/notifications', { params }),
  get: (id) => request.get(`/notifications/${id}`),
  create: (data) => request.post('/notifications', data),
  delete: (id) => request.delete(`/notifications/${id}`),
  test: (data) => request.post('/notifications/test', data)
}
