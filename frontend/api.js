const API_URL = "http://localhost:8000";

const Auth = {
    setToken(token) { localStorage.setItem('attendx_token', token); },
    getToken() { return localStorage.getItem('attendx_token'); },
    removeToken() { localStorage.removeItem('attendx_token'); },
    parseJwt() {
        const token = this.getToken();
        if (!token) return null;
        try { return JSON.parse(atob(token.split('.')[1])); } catch (e) { return null; }
    }
};

async function apiCall(endpoint, options = {}) {
    const headers = {};
    const token = Auth.getToken();
    if (token) headers['Authorization'] = `Bearer ${token}`;

    if (!(options.body instanceof FormData)) {
        headers['Content-Type'] = 'application/json';
        if (options.body && typeof options.body !== 'string') {
            options.body = JSON.stringify(options.body);
        }
    }

    const res = await fetch(`${API_URL}${endpoint}`, {
        ...options,
        headers: { ...headers, ...(options.headers || {}) }
    });

    if (!res.ok) {
        let err;
        try { err = await res.json(); } catch (e) { err = { detail: "Network/Server error" }; }
        throw new Error(err.detail || "Server error");
    }
    return res.json();
}

// ---------------------------------------------------------
// AUTH ENDPOINTS
// ---------------------------------------------------------
const API = {
    auth: {
        adminRegister: (data) => apiCall('/auth/admin/register', { method: 'POST', body: data }),
        adminLogin: (data) => apiCall('/auth/admin/login', { method: 'POST', body: data }),
        teacherRegister: (formData) => apiCall('/auth/teacher/register', { method: 'POST', body: formData }),
        teacherLogin: (data) => apiCall('/auth/teacher/login', { method: 'POST', body: data }),
        studentRegister: (formData) => apiCall('/auth/student/register', { method: 'POST', body: formData }),
        studentLogin: (data) => apiCall('/auth/student/login', { method: 'POST', body: data })
    },
    admin: {
        getStats: () => apiCall('/admin/stats'),
        getClasses: () => apiCall('/admin/classes'),
        createClass: (name) => apiCall('/admin/classes', { method: 'POST', body: { name } }),
        deleteClass: (id) => apiCall(`/admin/classes/${id}`, { method: 'DELETE' }),
        getPendingTeachers: () => apiCall('/admin/teachers/pending'),
        approveTeacher: (id) => apiCall(`/admin/teachers/${id}/approve`, { method: 'PATCH' }),
        rejectTeacher: (id) => apiCall(`/admin/teachers/${id}/reject`, { method: 'PATCH' }),
        getHolidays: () => apiCall('/admin/holidays'),
        createHoliday: (data) => apiCall('/admin/holidays', { method: 'POST', body: data }),
        deleteHoliday: (id) => apiCall(`/admin/holidays/${id}`, { method: 'DELETE' }),
        getSettings: () => apiCall('/admin/settings'),
        updateSettings: (data) => apiCall('/admin/settings', { method: 'PATCH', body: data })
    },
    teacher: {
        getProfile: () => apiCall('/teacher/profile'),
        searchStudent: (roll) => apiCall(`/teacher/students/search?roll=${roll}`),
        enrollStudent: (roll) => apiCall('/teacher/enrollments', { method: 'POST', body: { student_roll: roll } }),
        getEnrollments: () => apiCall('/teacher/enrollments'),
        removeEnrollment: (id) => apiCall(`/teacher/enrollments/${id}`, { method: 'DELETE' }),
        checkCanTakeAttendance: () => apiCall('/teacher/attendance/can-take'),
        verifySelfie: (formData) => apiCall('/teacher/attendance/verify-selfie', { method: 'POST', body: formData }),
        recognizeAttendance: (formData) => apiCall('/teacher/attendance/recognize', { method: 'POST', body: formData }),
        saveSession: (data) => apiCall('/teacher/sessions', { method: 'POST', body: data }),
        getSessionHistory: () => apiCall('/teacher/sessions')
    },
    student: {
        getProfile: () => apiCall('/student/profile'),
        getSubjects: () => apiCall('/student/subjects'),
        getOverallAttendance: () => apiCall('/student/attendance/overall'),
        getSessionHistory: () => apiCall('/student/sessions')
    }
};
