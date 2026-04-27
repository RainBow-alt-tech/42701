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
  run: (id, data = {}) => request.post(`/workflows/${id}/run`, data)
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
  delete: (id) => request.delete(`/scripts/${id}`)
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
