import axios from "axios";

const api = axios.create({ baseURL: "/api" });

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("token");
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401) {
      localStorage.removeItem("token");
      localStorage.removeItem("role");
      window.location.href = "/login";
    }
    return Promise.reject(err);
  },
);

export const authApi = {
  login: (data) => api.post("/auth/login", data),
  register: (data) => api.post("/auth/register", data),
  verifycode: (data) => api.post("/auth/verify-code", data),
};

export const userApi = {
  getHome: () => api.get("/user/home"),
  getProfile: () => api.get("/user/profile"),
  updateProfile: (data) => api.patch("/user/profile", data),
  getTaskConfig: () => api.get("/user/task-config"),
  updateTaskConfig: (data) => api.patch("/user/task-config", data),
  updateTaskActive: (data) => api.patch("/user/task-active", data),
  triggerTask: () => api.get("/user/checktask"),
};

export const wpsApi = {
  getQrcode: () => api.get("/wps/qrcode"),
  checkLogin: () => api.get("/wps/check_login"),
};

export const adminApi = {
  getDashboard: () => api.get("/admin/dashboard"),
  getUsers: () => api.get("/admin/users"),
  updateUserTaskStatus: (userId, data) => api.patch(`/admin/users/${userId}/task-status`, data),
  updateUserTaskConfig: (userId, data) => api.patch(`/admin/users/${userId}/task-config`, data),
};

export default api;
